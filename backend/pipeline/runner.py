"""Pipeline orchestration: uploaded file -> RunResult."""

from __future__ import annotations

import os
import time
from datetime import datetime, timezone
from pathlib import Path

from app.schemas import (
    ClusterEngine,
    DiversityMetrics,
    OTU,
    PipelineStats,
    PreprocessStats,
    RunRequest,
    RunResult,
    RunStatus,
)

from .cluster import cluster
from .derep import dereplicate
from .diversity import chao1, observed_richness, pielou, shannon, simpson
from .io import ParseError, parse_reads
from .preprocess import PreprocessOptions, preprocess
from .reference import annotate_centroid, cached_reference
from .report import build_report

__all__ = ["ParseError", "run_pipeline"]


def _diversity(abundances: list[int], singletons_kept: bool) -> DiversityMetrics:
    shannon_value = shannon(abundances)
    return DiversityMetrics(
        observed=observed_richness(abundances),
        shannon=shannon_value,
        simpson=simpson(abundances),
        chao1=chao1(abundances) if singletons_kept else None,
        pielou=pielou(abundances, shannon_value),
    )


def run_pipeline(
    path: Path, request: RunRequest, data_dir: Path, mate_path: Path | None = None
) -> RunResult:
    """Parse, clean up, dereplicate, cluster, annotate and report.

    ``mate_path`` is the R2 file of a paired-end upload. Raises ParseError for bad input.
    """
    started = time.perf_counter()
    raw = parse_reads(path)
    mates = parse_reads(mate_path) if mate_path is not None else None
    try:
        reads, prep = preprocess(
            raw,
            PreprocessOptions(
                max_ee=request.max_ee,
                min_length=request.min_length,
                forward_primer=request.forward_primer or None,
                reverse_primer=request.reverse_primer or None,
                require_primers=request.require_primers,
            ),
            mates,
        )
    except ValueError as exc:  # bad primer sequence
        raise ParseError(str(exc)) from exc

    dereplicated = dereplicate(reads)
    unique_sequences = len(dereplicated)
    kept = [record for record in dereplicated if record.count >= request.min_abundance]

    demo_mode = os.environ.get("DEMO_MODE", "").strip().lower()
    clusters, engine = cluster(
        kept, request.identity, allow_vsearch=demo_mode != "offline"
    )

    reference = cached_reference(data_dir)
    clusters = sorted(clusters, key=lambda item: (-item.abundance, item.centroid))

    otus: list[OTU] = []
    total_otu_reads = sum(item.abundance for item in clusters)
    for index, item in enumerate(clusters, start=1):
        hit = annotate_centroid(item.centroid, reference, request.species_identity, request.marker)
        otus.append(
            OTU(
                id=f"OTU_{index}",
                centroid=item.centroid,
                abundance=item.abundance,
                relative_abundance=item.abundance / total_otu_reads if total_otu_reads else 0.0,
                size=item.size,
                hit=hit,
            )
        )

    stats = PipelineStats(
        total_reads=len(raw),
        unique_sequences=unique_sequences,
        otus=len(otus),
        assigned_otus=sum(1 for otu in otus if otu.hit.taxon is not None),
        engine=ClusterEngine(engine),
        identity=request.identity,
        duration_ms=max(int(round((time.perf_counter() - started) * 1000)), 0),
        preprocessing=PreprocessStats(**vars(prep)),
        marker=request.marker,
        undetectable_taxa=reference.undetectable(request.marker),
    )
    diversity = _diversity([otu.abundance for otu in otus], singletons_kept=request.min_abundance == 1)
    report = build_report(request.sample_name, stats, otus, diversity)

    return RunResult(
        id="",
        sample_name=request.sample_name,
        status=RunStatus.COMPLETED,
        created_at=datetime.now(timezone.utc),
        stats=stats,
        otus=otus,
        diversity=diversity,
        report=report,
    )
