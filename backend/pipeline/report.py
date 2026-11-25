"""Ecological report synthesis: template first, optional LLM rewrite.

The template is always built and is the only source of structured fields.
When ``ANTHROPIC_API_KEY`` is set, the free-text summary is rewritten by Claude
(``ANTHROPIC_MODEL`` overrides the model); any failure is logged and the
template summary is kept.
"""

from __future__ import annotations

import logging
import os

import anthropic

from app.schemas import (
    Bioindicator,
    DiversityMetrics,
    IUCNStatus,
    OTU,
    PipelineStats,
    Report,
    WPASchedule,
)

THREATENED = {IUCNStatus.CR, IUCNStatus.EN, IUCNStatus.VU}
PROTECTED = {WPASchedule.I, WPASchedule.II}

_TEMPLATE_LABEL = "template"
_DEFAULT_MODEL = "claude-opus-5-5"
_log = logging.getLogger(__name__)
# Models that accept the server-side `fallbacks` parameter.
_SERVER_FALLBACK_MODELS = {"claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5", "claude-fable-5-2", "claude-fable-5-1"}


def _unique(names: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for name in names:
        if name not in seen:
            seen.add(name)
            ordered.append(name)
    return ordered


def _indicator_shares(otus: list[OTU]) -> tuple[float, float, int]:
    """Return (clean_water share, eutrophic share, indicator read total)."""
    clean = sum(otu.abundance for otu in otus if otu.hit.bioindicator is Bioindicator.CLEAN_WATER)
    eutrophic = sum(
        otu.abundance for otu in otus if otu.hit.bioindicator is Bioindicator.EUTROPHIC
    )
    indicator_total = clean + eutrophic
    if indicator_total == 0:
        return 0.0, 0.0, 0
    return clean / indicator_total, eutrophic / indicator_total, indicator_total


def water_quality_statement(otus: list[OTU]) -> str:
    clean_share, eutrophic_share, indicator_total = _indicator_shares(otus)
    if indicator_total == 0:
        return "No bioindicator taxa detected; water quality cannot be inferred from this sample."
    if eutrophic_share >= 0.5:
        return (
            f"Eutrophic conditions indicated: {eutrophic_share:.0%} of bioindicator reads belong to "
            "bloom-forming / nutrient-tolerant taxa."
        )
    if clean_share >= 0.5:
        return (
            f"Clean-water (oligotrophic) conditions indicated: {clean_share:.0%} of bioindicator reads "
            "belong to oligotrophic taxa."
        )
    return (
        f"Mixed bioindicator signal ({clean_share:.0%} clean-water vs {eutrophic_share:.0%} eutrophic reads); "
        "further sampling is advised."
    )


def _template_summary(
    sample_name: str | None,
    stats: PipelineStats,
    diversity: DiversityMetrics,
    protected: list[str],
    threatened: list[str],
    water_quality: str,
) -> str:
    label = sample_name or "Untitled sample"
    return (
        f"{label}: {stats.total_reads} reads collapsed into {stats.unique_sequences} unique sequences "
        f"and {stats.otus} OTUs at {stats.identity:.0%} identity ({stats.engine.value} engine); "
        f"{stats.assigned_otus} OTUs assigned to IndoTaxa-DB. "
        f"Observed richness {diversity.observed} "
        f"({'Chao1 ' + format(diversity.chao1, '.1f') if diversity.chao1 is not None else 'Chao1 not estimable: singletons filtered'}), "
        f"Shannon H' {diversity.shannon:.2f}, Simpson 1-D {diversity.simpson:.3f}. "
        f"{len(protected)} protected (WPA I/II) and {len(threatened)} threatened (IUCN CR/EN/VU) "
        f"taxa detected. {water_quality}"
    )


def _llm_rewrite(summary: str, facts: str) -> tuple[str | None, str | None]:
    """Return (rewritten summary, model id) or (None, None) on any failure."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None, None
    model = os.environ.get("ANTHROPIC_MODEL", _DEFAULT_MODEL)
    prompt = (
        "Rewrite the following eDNA biodiversity report summary for an environmental officer. "
        "Keep every number and taxon name accurate, stay under 120 words, and do not invent facts. "
        "Reply with the summary text only.\n\n"
        f"Summary:\n{summary}\n\nKey facts:\n{facts}"
    )
    # The rewrite runs inside the upload request, so keep it bounded.
    client = anthropic.Anthropic(api_key=api_key, timeout=30.0, max_retries=1)
    request = {
        "model": model,
        "max_tokens": 4096,  # room for thinking (always on for current models) plus ~120 words
        "output_config": {"effort": "low"},  # simple rewrite
        "messages": [{"role": "user", "content": prompt}],
    }
    try:
        if model in _SERVER_FALLBACK_MODELS:
            # Server-side fallback: a safety refusal is retried on a fallback model in the same call.
            response = client.beta.messages.create(
                **request, betas=["server-side-fallback-2026-07-01"], fallbacks="default"
            )
        else:
            response = client.messages.create(**request)
    except anthropic.APIConnectionError as exc:
        _log.warning("LLM report rewrite skipped: cannot reach the API (%s)", exc)
        return None, None
    except anthropic.APIStatusError as exc:
        _log.warning("LLM report rewrite skipped: API returned %s (%s)", exc.status_code, exc.message)
        return None, None

    if response.stop_reason == "refusal":
        _log.warning("LLM report rewrite skipped: request was refused")
        return None, None
    text = "".join(block.text for block in response.content if block.type == "text").strip()
    if not text or response.stop_reason == "max_tokens":
        _log.warning("LLM report rewrite skipped: empty or truncated reply (stop_reason=%s)", response.stop_reason)
        return None, None
    return text, response.model


def build_report(
    sample_name: str | None,
    stats: PipelineStats,
    otus: list[OTU],
    diversity: DiversityMetrics,
) -> Report:
    protected = _unique(
        [
            otu.hit.taxon
            for otu in otus
            if otu.hit.taxon and otu.hit.wpa_schedule in PROTECTED
        ]
    )
    threatened = _unique(
        [otu.hit.taxon for otu in otus if otu.hit.taxon and otu.hit.iucn in THREATENED]
    )
    # Below species level the legal tags are withheld, but a near match to a
    # protected species must not vanish silently: list it for confirmation.
    possible = _unique(
        [
            f"{otu.hit.taxon} ({otu.hit.rank}; closest: {otu.hit.closest_species}, {otu.hit.identity:.1%} identity)"
            for otu in otus
            if otu.hit.taxon and otu.hit.rank != "species" and otu.hit.closest_protected
        ]
    )
    water_quality = water_quality_statement(otus)
    summary = _template_summary(
        sample_name, stats, diversity, protected, threatened, water_quality
    )
    if possible:
        summary += f" {len(possible)} possible protected/threatened relative(s) need confirmation."

    alerts: list[str] = []
    for otu in otus:
        name = otu.hit.taxon
        if not name:
            continue
        if otu.hit.iucn is IUCNStatus.CR:
            alerts.append(f"Critically endangered taxon detected: {name}")
        if otu.hit.bioindicator is Bioindicator.EUTROPHIC:
            alerts.append(f"Eutrophic indicator detected: {name}")

    facts = (
        f"protected={protected}; threatened={threatened}; water_quality={water_quality}; "
        f"alerts={_unique(alerts)}"
    )
    rewritten, model_id = _llm_rewrite(summary, facts)

    return Report(
        summary=rewritten or summary,
        protected_species=protected,
        threatened_species=threatened,
        possible_protected=possible,
        water_quality=water_quality,
        alerts=_unique(alerts),
        generated_by=model_id if rewritten else _TEMPLATE_LABEL,
    )
