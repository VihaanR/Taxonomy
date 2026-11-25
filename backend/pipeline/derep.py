"""Full-length dereplication preserving exact read counts."""

from __future__ import annotations

from dataclasses import dataclass

from .io import Read


@dataclass(frozen=True)
class DerepRecord:
    sequence: str
    count: int
    label: str


def dereplicate(reads: list[Read]) -> list[DerepRecord]:
    """Collapse identical sequences, summing their read counts.

    Output is deterministic: descending count, then ascending sequence, so the
    same input always produces the same dereplication order (and thus the same
    clustering seeds).
    """
    counts: dict[str, int] = {}
    first_label: dict[str, str] = {}
    for read in reads:
        counts[read.sequence] = counts.get(read.sequence, 0) + 1
        first_label.setdefault(read.sequence, read.header)

    ordering = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return [
        DerepRecord(sequence=sequence, count=count, label=first_label[sequence])
        for sequence, count in ordering
    ]
