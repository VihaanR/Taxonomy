from types import SimpleNamespace

import anthropic
import httpx2 as httpx

from app.schemas import ClusterEngine, DiversityMetrics, OTU, PipelineStats, TaxonHit
from pipeline import report as report_mod
from pipeline.report import build_report

STATS = PipelineStats(total_reads=10, unique_sequences=2, otus=1, assigned_otus=1, engine=ClusterEngine.PYTHON, identity=0.97, duration_ms=1)
DIV = DiversityMetrics(observed=1, shannon=0.0, simpson=0.0, chao1=None, pielou=None)


def _otu(hit: TaxonHit) -> OTU:
    return OTU(id="OTU_1", centroid="ACGT", abundance=10, relative_abundance=1.0, size=1, hit=hit)


class _FakeClient:
    def __init__(self, response=None, error=None):
        self.calls = []
        self._response, self._error = response, error
        self.messages = SimpleNamespace(create=self._create)
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if self._error:
            raise self._error
        return self._response


def _reply(text="Rewritten.", stop="end_turn"):
    return SimpleNamespace(stop_reason=stop, model="claude-opus-5-5", content=[SimpleNamespace(type="text", text=text)])


def test_genus_level_relative_listed_as_possible_not_protected():
    hit = TaxonHit(taxon="Platanista", rank="genus", identity=0.95, closest_species="Platanista gangetica", closest_protected=True)
    rep = build_report("s", STATS, [_otu(hit)], DIV)
    assert rep.protected_species == [] and rep.threatened_species == []
    assert rep.possible_protected and "Platanista gangetica" in rep.possible_protected[0]
    assert "not estimable" in rep.summary


def test_llm_rewrite_uses_sdk_with_fallbacks(monkeypatch):
    fake = _FakeClient(response=_reply())
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.delenv("ANTHROPIC_MODEL", raising=False)
    monkeypatch.setattr(report_mod.anthropic, "Anthropic", lambda **_: fake)
    rep = build_report("s", STATS, [], DIV)
    assert rep.summary == "Rewritten." and rep.generated_by == "claude-opus-5-5"
    call = fake.calls[0]
    assert call["model"] == "claude-opus-5-5" and call["fallbacks"] == "default"
    assert call["betas"] == ["server-side-fallback-2026-07-01"]


def test_llm_refusal_or_error_keeps_template(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(report_mod.anthropic, "Anthropic", lambda **_: _FakeClient(response=_reply(stop="refusal")))
    assert build_report("s", STATS, [], DIV).generated_by == "template"
    err = anthropic.APIConnectionError(request=httpx.Request("POST", "https://api.anthropic.com/v1/messages"))
    monkeypatch.setattr(report_mod.anthropic, "Anthropic", lambda **_: _FakeClient(error=err))
    assert build_report("s", STATS, [], DIV).generated_by == "template"


def test_no_api_key_means_template(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert build_report("s", STATS, [], DIV).generated_by == "template"
