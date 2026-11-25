from __future__ import annotations

from pipeline.derep import dereplicate
from pipeline.io import Read


def test_dereplication_preserves_counts_and_order():
    reads = [
        Read("r1", "ACGT"),
        Read("r2", "ACGT"),
        Read("r3", "TTTT"),
        Read("r4", "ACGT"),
    ]
    records = dereplicate(reads)
    assert [(record.sequence, record.count) for record in records] == [
        ("ACGT", 3),
        ("TTTT", 1),
    ]
    assert records[0].label == "r1"


def test_dereplication_ties_are_deterministic():
    reads = [Read("b", "TTTT"), Read("a", "AAAA")]
    first = dereplicate(reads)
    second = dereplicate(list(reversed(reads)))
    assert [record.sequence for record in first] == ["AAAA", "TTTT"]
    assert [record.sequence for record in second] == ["AAAA", "TTTT"]
