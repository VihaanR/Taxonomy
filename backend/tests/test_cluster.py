from __future__ import annotations

from pipeline.cluster import cluster_python, identity
from pipeline.derep import DerepRecord

BASE = "ACGT" * 10  # 40 bp
ONE_MISMATCH = BASE[:20] + "T" + BASE[21:]  # base[20] == "A"
DISTANT = "GGGG" * 10


def test_identity_values():
    assert identity(BASE, BASE) == 1.0
    assert identity(BASE, ONE_MISMATCH) == 1 - 1 / 40
    assert identity(BASE, "") == 0.0


def test_near_identical_reads_group_together():
    records = [
        DerepRecord(ONE_MISMATCH, 5, "r1"),
        DerepRecord(BASE, 3, "r2"),
        DerepRecord(DISTANT, 2, "r3"),
    ]
    clusters = cluster_python(records, 0.97)
    assert len(clusters) == 2
    assert clusters[0].centroid == ONE_MISMATCH
    assert clusters[0].abundance == 8
    assert clusters[0].size == 2
    assert set(clusters[0].members) == {ONE_MISMATCH, BASE}
    assert clusters[1].abundance == 2


def test_clusterer_is_deterministic():
    records = [
        DerepRecord(ONE_MISMATCH, 5, "r1"),
        DerepRecord(BASE, 3, "r2"),
        DerepRecord(DISTANT, 2, "r3"),
        DerepRecord(BASE[:10], 1, "r4"),
    ]
    first = cluster_python(records, 0.97)
    second = cluster_python(records, 0.97)
    assert first == second


def test_threshold_is_respected():
    assert len(cluster_python([DerepRecord(BASE, 2, "a"), DerepRecord(ONE_MISMATCH, 1, "b")], 0.99)) == 2
