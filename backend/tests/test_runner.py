from __future__ import annotations

import pytest
from app.schemas import ClusterEngine, RunRequest, RunStatus
from pipeline import run_pipeline
from sequences import DISTANT, GAVIALIS, MICROCYSTIS, NITZSCHIA, PLATANISTA, PLATANISTA_1MM


def _fastq(sequences: list[str]) -> bytes:
    lines: list[str] = []
    for index, sequence in enumerate(sequences, start=1):
        lines.extend([f"@read{index}", sequence, "+", "I" * len(sequence)])
    return ("\n".join(lines) + "\n").encode("ascii")


@pytest.fixture
def sample_path(tmp_path):
    sequences = (
        [PLATANISTA] * 2
        + [PLATANISTA_1MM]
        + [GAVIALIS] * 2
        + [NITZSCHIA] * 4
        + [MICROCYSTIS] * 3
        + [DISTANT] * 2
    )
    path = tmp_path / "sample.fastq"
    path.write_bytes(_fastq(sequences))
    return path


def test_full_pipeline(sample_path, fixture_data_dir, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "offline")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    result = run_pipeline(
        sample_path,
        RunRequest(identity=0.97, min_abundance=1, sample_name="Ganga survey", min_length=20),
        fixture_data_dir,
    )

    assert result.status is RunStatus.COMPLETED
    assert result.stats is not None
    assert result.stats.total_reads == 14
    assert result.stats.unique_sequences == 6
    assert result.stats.otus == 5
    assert result.stats.assigned_otus == 4
    assert result.stats.engine is ClusterEngine.PYTHON
    assert [otu.id for otu in result.otus] == [f"OTU_{i}" for i in range(1, 6)]
    assert [otu.abundance for otu in result.otus] == [4, 3, 3, 2, 2]

    assert result.diversity is not None
    assert result.diversity.observed == 5
    assert result.diversity.chao1 == 5.0
    assert sum(otu.relative_abundance for otu in result.otus) == pytest.approx(1.0)

    assert result.report is not None
    assert result.report.protected_species == ["Platanista gangetica", "Gavialis gangeticus"]
    assert result.report.threatened_species == ["Platanista gangetica", "Gavialis gangeticus"]
    assert any("Gavialis gangeticus" in alert for alert in result.report.alerts)
    assert any("Microcystis" in alert for alert in result.report.alerts)
    assert "Clean-water" in result.report.water_quality
    assert result.report.generated_by == "template"


def test_min_abundance_filters_low_count_clusters(sample_path, fixture_data_dir, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "offline")
    result = run_pipeline(
        sample_path,
        RunRequest(min_abundance=3, sample_name=None, min_length=20),
        fixture_data_dir,
    )
    assert result.stats is not None
    assert result.stats.otus == 2
    assert [otu.abundance for otu in result.otus] == [4, 3]


def test_pipeline_is_deterministic(sample_path, fixture_data_dir, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "offline")
    request = RunRequest(min_length=20)
    first = run_pipeline(sample_path, request, fixture_data_dir)
    second = run_pipeline(sample_path, request, fixture_data_dir)
    assert [otu.model_dump() for otu in first.otus] == [otu.model_dump() for otu in second.otus]


def test_missing_reference_data_still_completes(sample_path, tmp_path, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "offline")
    result = run_pipeline(sample_path, RunRequest(min_length=20), tmp_path)
    assert result.status is RunStatus.COMPLETED
    assert result.stats is not None
    assert result.stats.assigned_otus == 0
    assert all(otu.hit.taxon is None for otu in result.otus)


def test_chao1_not_estimable_when_singletons_filtered(fixture_data_dir, tmp_path):
    from pipeline.runner import run_pipeline
    from sequences import PLATANISTA, TOR

    sample = tmp_path / "s.fasta"
    sample.write_text("".join(f">r{i}\n{seq}\n" for i, seq in enumerate([PLATANISTA] * 3 + [TOR] * 2)))
    filtered = run_pipeline(sample, RunRequest(min_abundance=2, min_length=20), fixture_data_dir)
    kept = run_pipeline(sample, RunRequest(min_abundance=1, min_length=20), fixture_data_dir)
    assert filtered.diversity.chao1 is None
    assert kept.diversity.chao1 is not None
