"""OTU clustering with a VSEARCH backend and a deterministic Python fallback.

The Python fallback is a greedy, abundance-ordered clusterer. Identity is
computed as ``1 - levenshtein(a, b) / max(len(a), len(b))``, which is a
deterministic edit-distance identity in the spirit of VSEARCH's ``--iddef 2``.
Identical input always yields identical clusters.

The VSEARCH backend is only used when the binary is on ``PATH``, ``DEMO_MODE``
is not ``offline`` and the invocation succeeds; otherwise the fallback runs.
"""

from __future__ import annotations

import math
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .align import K, bounded_levenshtein, kmers
from .derep import DerepRecord


@dataclass(frozen=True)
class Cluster:
    centroid: str
    abundance: int
    size: int
    members: tuple[str, ...]


def identity(a: str, b: str) -> float:
    """Edit-distance identity in [0, 1], normalized by the longer sequence."""
    if not a and not b:
        return 1.0
    longest = max(len(a), len(b))
    if longest == 0:
        return 1.0
    return 1.0 - levenshtein(a, b) / longest


def levenshtein(a: str, b: str) -> int:
    """Two-row Levenshtein distance (unit costs)."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    if len(a) < len(b):
        a, b = b, a  # iterate over the longer string, store the shorter row
    previous = list(range(len(b) + 1))
    for i, char_a in enumerate(a, start=1):
        current = [i]
        for j, char_b in enumerate(b, start=1):
            insert = previous[j] + 1
            delete = current[j - 1] + 1
            substitute = previous[j - 1] + (char_a != char_b)
            current.append(min(insert, delete, substitute))
        previous = current
    return previous[-1]


def cluster_python(records: list[DerepRecord], threshold: float = 0.97) -> list[Cluster]:
    """Greedy abundance-ordered clustering. Records must be in derep order.

    Membership is exactly ``identity(seed, candidate) >= threshold``, computed
    fast: identity >= t  <=>  edit distance <= floor((1 - t) * max_len), so a
    banded, early-exit edit distance suffices. A k-mer filter (q-gram lemma:
    each edit destroys at most K distinct k-mers, so shared >= |kmers| - K*d)
    rejects hopeless pairs first without changing the result.
    """
    kmer_sets = [kmers(record.sequence) for record in records]
    assigned: set[int] = set()
    clusters: list[Cluster] = []
    for seed_index, seed in enumerate(records):
        if seed_index in assigned:
            continue
        members = [seed.sequence]
        abundance = seed.count
        assigned.add(seed_index)
        seed_kmers = kmer_sets[seed_index]
        for index in range(seed_index + 1, len(records)):
            if index in assigned:
                continue
            candidate = records[index]
            longest = max(len(seed.sequence), len(candidate.sequence))
            max_dist = math.floor((1.0 - threshold) * longest + 1e-9)
            cand_kmers = kmer_sets[index]
            if len(seed_kmers & cand_kmers) < max(len(seed_kmers), len(cand_kmers)) - K * max_dist:
                continue
            if bounded_levenshtein(seed.sequence, candidate.sequence, max_dist) is not None:
                assigned.add(index)
                members.append(candidate.sequence)
                abundance += candidate.count
        clusters.append(
            Cluster(
                centroid=seed.sequence,
                abundance=abundance,
                size=len(members),
                members=tuple(members),
            )
        )
    return clusters


def vsearch_available() -> bool:
    return shutil.which("vsearch") is not None


def cluster_vsearch(
    records: list[DerepRecord], threshold: float, workdir: Path
) -> list[Cluster] | None:
    """Cluster via ``vsearch --cluster_fast``. Returns None if it cannot run."""
    if not records:
        return []
    binary = shutil.which("vsearch")
    if binary is None:
        return None

    fasta = workdir / "derep.fasta"
    uc_file = workdir / "clusters.uc"
    labels: dict[str, DerepRecord] = {}
    with fasta.open("w", encoding="ascii") as handle:
        for index, record in enumerate(records):
            label = f"seq{index};size={record.count}"
            labels[label] = record
            handle.write(f">{label}\n{record.sequence}\n")

    try:
        completed = subprocess.run(
            [
                binary,
                "--cluster_fast",
                str(fasta),
                "--id",
                f"{threshold:.4f}",
                "--uc",
                str(uc_file),
                "--quiet",
            ],
            capture_output=True,
            text=True,
            timeout=300,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if completed.returncode != 0 or not uc_file.exists():
        return None

    members: dict[str, list[DerepRecord]] = {}
    order: list[str] = []
    for line in uc_file.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line or line.startswith("#"):
            continue
        fields = line.split("\t")
        if fields[0] not in {"S", "H"} or len(fields) < 10:
            continue
        if fields[0] == "S":
            centroid_label = fields[8]
            order.append(centroid_label)
            members.setdefault(centroid_label, [])
        else:
            centroid_label = fields[9]
            members.setdefault(centroid_label, []).append(labels.get(fields[8], None))
            if centroid_label not in order:
                order.append(centroid_label)

    clusters: list[Cluster] = []
    for centroid_label in order:
        centroid = labels.get(centroid_label)
        if centroid is None:
            continue
        group = [centroid]
        group.extend(record for record in members.get(centroid_label, []) if record is not None)
        if not group:
            continue
        clusters.append(
            Cluster(
                centroid=centroid.sequence,
                abundance=sum(record.count for record in group),
                size=len(group),
                members=tuple(record.sequence for record in group),
            )
        )
    if not clusters:
        return None
    return clusters


def cluster(
    records: list[DerepRecord],
    threshold: float = 0.97,
    *,
    allow_vsearch: bool = True,
) -> tuple[list[Cluster], str]:
    """Cluster records and report the engine actually used ("vsearch"/"python")."""
    if allow_vsearch and vsearch_available():
        with tempfile.TemporaryDirectory(prefix="indobio-vsearch-") as tmp:
            clusters = cluster_vsearch(records, threshold, Path(tmp))
        if clusters is not None:
            return clusters, "vsearch"
    return cluster_python(records, threshold), "python"
