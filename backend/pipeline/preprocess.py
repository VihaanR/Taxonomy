"""Read clean-up that real sequencer output needs before dereplication.

Order (as in standard amplicon workflows):
1. merge paired-end reads (R1 + reverse-complemented R2) by their overlap;
2. find primers, re-orient reverse-strand reads, trim primer sites;
3. quality-filter by expected errors (sum of per-base error probabilities),
   minimum length and ambiguous bases.

Pure Python, deterministic. FASTA input has no qualities, so the expected-error
filter only applies to FASTQ; length/N filters apply to both.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .io import ParseError, Read

_COMPLEMENT = str.maketrans("ACGTNRYSWKMBDHVI", "TGCANYRSWMKVHDBN")
_IUPAC = {
    "A": "A", "C": "C", "G": "G", "T": "T", "U": "T",
    "R": "AG", "Y": "CT", "S": "CG", "W": "AT", "K": "GT", "M": "AC",
    "B": "CGT", "D": "AGT", "H": "ACT", "V": "ACG", "N": "ACGT", "I": "ACGT",
}
SEED = 12
PRIMER_SEARCH_SLACK = 12  # primer may start this far into the read


@dataclass
class PreprocessOptions:
    max_ee: float | None = 1.0
    min_length: int = 50
    max_n: int = 0
    forward_primer: str | None = None
    reverse_primer: str | None = None
    require_primers: bool = False
    min_overlap: int = 16
    max_overlap_mismatch: float = 0.1


@dataclass
class PreprocessReport:
    input_reads: int = 0
    paired: bool = False
    merged_pairs: int = 0
    unmerged_pairs: int = 0
    primers_trimmed: int = 0
    reoriented: int = 0
    primer_missing_discarded: int = 0
    quality_discarded: int = 0
    length_discarded: int = 0
    passed: int = 0
    notes: list[str] = field(default_factory=list)


def revcomp(seq: str) -> str:
    return seq.translate(_COMPLEMENT)[::-1]


def _phred(q: str) -> list[int]:
    return [ord(c) - 33 for c in q]


def expected_errors(quality: str) -> float:
    return sum(10 ** (-q / 10) for q in _phred(quality))


# ---- 1. pair merging ---------------------------------------------------------


def _merge_one(r1: Read, r2: Read, opts: PreprocessOptions) -> Read | None:
    a, qa = r1.sequence, r1.quality or "I" * len(r1.sequence)
    b, qb = revcomp(r2.sequence), (r2.quality or "I" * len(r2.sequence))[::-1]
    # Candidate overlaps: where b's start seed occurs in a (b's left part overlaps a's right part).
    offsets: set[int] = set()
    for seed_pos in (0, SEED, 2 * SEED):
        seed = b[seed_pos : seed_pos + SEED]
        if len(seed) < SEED:
            continue
        start = a.find(seed)
        while start != -1:
            offsets.add(start - seed_pos)
            start = a.find(seed, start + 1)
    best: tuple[float, int, int] | None = None  # (mismatch rate, -overlap, offset)
    for off in sorted(offsets):
        if off < 0:
            continue
        overlap = min(len(a) - off, len(b))
        if overlap < opts.min_overlap:
            continue
        mism = sum(1 for i in range(overlap) if a[off + i] != b[i])
        key = (mism / overlap, -overlap, off)
        if key[0] <= opts.max_overlap_mismatch and (best is None or key < best):
            best = key
    if best is None:
        return None
    off = best[2]
    overlap = min(len(a) - off, len(b))
    seq, qual = [a[:off]], [qa[:off]]
    for i in range(overlap):
        # Consensus: keep the base with the higher quality score.
        if qa[off + i] >= qb[i]:
            seq.append(a[off + i])
            qual.append(qa[off + i])
        else:
            seq.append(b[i])
            qual.append(qb[i])
    seq.append(b[overlap:])
    qual.append(qb[overlap:])
    return Read(header=r1.header, sequence="".join(seq), quality="".join(qual))


def merge_pairs(r1s: list[Read], r2s: list[Read], opts: PreprocessOptions, report: PreprocessReport) -> list[Read]:
    if len(r1s) != len(r2s):
        raise ParseError(f"paired files differ in read count: R1 has {len(r1s)}, R2 has {len(r2s)}")
    merged: list[Read] = []
    for r1, r2 in zip(r1s, r2s):
        m = _merge_one(r1, r2, opts)
        if m is None:
            report.unmerged_pairs += 1
        else:
            merged.append(m)
    report.merged_pairs = len(merged)
    return merged


# ---- 2. primers --------------------------------------------------------------


def normalize_primer(primer: str | None) -> str | None:
    if primer is None:
        return None
    p = primer.strip().upper().replace("U", "T")
    if not p:
        return None
    bad = sorted({c for c in p if c not in _IUPAC})
    if bad:
        raise ValueError(f"primer contains non-IUPAC characters: {''.join(bad)}")
    return p


def _find_primer(seq: str, primer: str, window: range) -> int | None:
    """Start index of the best primer match in ``window`` (Hamming, IUPAC-aware), or None."""
    max_mism = max(1, len(primer) // 10)
    best: tuple[int, int] | None = None
    for start in window:
        if start < 0 or start + len(primer) > len(seq):
            continue
        mism = 0
        for i, p in enumerate(primer):
            if seq[start + i] not in _IUPAC[p]:
                mism += 1
                if mism > max_mism:
                    break
        if mism <= max_mism and (best is None or mism < best[0]):
            best = (mism, start)
            if mism == 0:
                break
    return None if best is None else best[1]


def _trim_one(read: Read, fwd: str | None, rev_rc: str | None) -> tuple[Read, bool] | None:
    seq, qual = read.sequence, read.quality
    if fwd is None:
        return read, False
    start = _find_primer(seq, fwd, range(0, PRIMER_SEARCH_SLACK + 1))
    if start is None:
        return None
    cut = start + len(fwd)
    seq, qual = seq[cut:], (qual[cut:] if qual else None)
    if rev_rc is not None:
        lo = len(seq) - len(rev_rc) - PRIMER_SEARCH_SLACK
        end = _find_primer(seq, rev_rc, range(len(seq) - len(rev_rc), lo - 1, -1))
        if end is not None:
            seq, qual = seq[:end], (qual[:end] if qual else None)
    return Read(header=read.header, sequence=seq, quality=qual), True


def trim_primers(reads: list[Read], opts: PreprocessOptions, report: PreprocessReport) -> list[Read]:
    fwd = normalize_primer(opts.forward_primer)
    rev = normalize_primer(opts.reverse_primer)
    if fwd is None:
        return reads
    rev_rc = revcomp(rev) if rev else None
    out: list[Read] = []
    for read in reads:
        res = _trim_one(read, fwd, rev_rc)
        if res is None:
            # Try the other strand: reverse-strand reads start with the reverse primer.
            flipped = Read(read.header, revcomp(read.sequence), read.quality[::-1] if read.quality else None)
            res = _trim_one(flipped, fwd, rev_rc)
            if res is not None:
                report.reoriented += 1
        if res is None:
            if opts.require_primers:
                report.primer_missing_discarded += 1
                continue
            out.append(read)
            continue
        report.primers_trimmed += 1
        out.append(res[0])
    return out


# ---- 3. quality filter -------------------------------------------------------


def quality_filter(reads: list[Read], opts: PreprocessOptions, report: PreprocessReport) -> list[Read]:
    out: list[Read] = []
    for read in reads:
        if len(read.sequence) < opts.min_length or read.sequence.count("N") > opts.max_n:
            report.length_discarded += 1
            continue
        if opts.max_ee is not None and read.quality and expected_errors(read.quality) > opts.max_ee:
            report.quality_discarded += 1
            continue
        out.append(read)
    return out


def preprocess(reads: list[Read], opts: PreprocessOptions, mates: list[Read] | None = None) -> tuple[list[Read], PreprocessReport]:
    report = PreprocessReport(input_reads=len(reads), paired=mates is not None)
    if mates is not None:
        reads = merge_pairs(reads, mates, opts, report)
    reads = trim_primers(reads, opts, report)
    reads = quality_filter(reads, opts, report)
    report.passed = len(reads)
    if opts.forward_primer and report.primers_trimmed == 0:
        report.notes.append("Forward primer not found in any read; check the primer sequence.")
    if report.paired and report.merged_pairs == 0:
        report.notes.append("No read pairs merged; check that R1 and R2 belong together and overlap.")
    if not reads:
        raise ParseError("no reads passed clean-up (pair merging, primer trimming, quality filtering)")
    return reads, report
