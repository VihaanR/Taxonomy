import time
from pathlib import Path

from app.schemas import RunRequest
from pipeline.runner import run_pipeline

DATA = Path(__file__).resolve().parents[2] / "data"
F = "GTCGGTAAAACTCGTGCCAGC"
R = "CATAGTGGGGTATCTAATCCCAGTTTG"


def test_mifish_demo_golden():
    start = time.perf_counter()
    result = run_pipeline(
        DATA / "demo" / "sample_R1.fastq",
        RunRequest(forward_primer=F, reverse_primer=R, min_abundance=2, min_length=100, marker="MiFish"),
        DATA,
        DATA / "demo" / "sample_R2.fastq",
    )
    elapsed = time.perf_counter() - start
    assert elapsed < 15, f"demo took {elapsed:.1f}s"
    assert result.stats.otus == 12
    assert result.stats.assigned_otus == 12
    assert sorted(result.report.protected_species) == ["Glyphis gangeticus", "Orcaella brevirostris", "Platanista gangetica"]
    assert len(result.stats.undetectable_taxa) == 18
    assert "Gavialis gangeticus" in result.stats.undetectable_taxa
