"""Build deterministic synthetic MiFish eDNA demo samples from data/indotaxa.fasta.

Simulates one real assay: MiFish-U primers on a Ganga river water sample.
- amplicon = MiFish-U forward primer + the species' MiFish 12S region (marker
  "MiFish" records, cut by in-silico PCR in scripts/fetch_reference.py) + the
  reverse-primer site, exactly what this primer pair amplifies;
- only vertebrates with a MiFish reference can appear (MiFish does not amplify
  diatoms, cyanobacteria or invertebrates, and binds crocodilian 12S poorly);
- Illumina-like quality decay with errors drawn from the Phred scores;
- ~5% failed reads (low-quality tail), ~2% primer dimers, ~3% off-target reads.

Outputs (fixed seed, identical on every run):
- data/demo/sample.fastq                single-end full amplicons, ~10% on the reverse strand
- data/demo/sample_R1.fastq / _R2.fastq   2x150 paired-end reads of the same amplicons

Run it with the "MiFish-U" primer preset (marker MiFish).
Usage: python scripts/make_demo_sample.py [--amplicons 2000] [--seed 42]
"""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fetch_reference import MIFISH_F, MIFISH_R, parse_fasta, revcomp  # noqa: E402

# Ganga vertebrate community, ordered by intended abundance rank.
COMMUNITY = [
    "Labeo rohita",
    "Tor putitora",
    "Catla catla",
    "Platanista gangetica",
    "Tenualosa ilisha",
    "Wallago attu",
    "Channa striata",
    "Bagarius yarrelli",
    "Anguilla bengalensis",
    "Chitra indica",
    "Glyphis gangeticus",
    "Orcaella brevirostris",
]
READ_LEN = 150
FAILED_SHARE = 0.05
DIMER_SHARE = 0.02
OFFTARGET_SHARE = 0.03
REVERSE_STRAND_SHARE = 0.10


def sequence_read(template: str, rng: random.Random, failed: bool) -> tuple[str, str]:
    """Return (sequence, quality) with errors drawn from a decaying Phred profile."""
    n = len(template)
    seq, qual = [], []
    for i, base in enumerate(template):
        frac = i / max(1, n - 1)
        q = 38 - 10 * frac**2 + rng.gauss(0, 1.5)
        if failed and frac > 0.5:
            q = rng.uniform(4, 12)
        q = int(min(41, max(2, round(q))))
        if rng.random() < 10 ** (-q / 10):
            base = rng.choice([b for b in "ACGT" if b != base])
        seq.append(base)
        qual.append(chr(q + 33))
    return "".join(seq), "".join(qual)


def write_fastq(path: Path, records: list[tuple[str, str, str]]) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for name, seq, qual in records:
            f.write(f"@{name}\n{seq}\n+\n{qual}\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    root = Path(__file__).resolve().parent.parent
    ap.add_argument("--data-dir", default=str(root / "data"))
    ap.add_argument("--amplicons", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    data = Path(args.data_dir)
    fasta = data / "indotaxa.fasta"
    if not fasta.exists():
        print(f"{fasta} not found; run scripts/fetch_reference.py first", file=sys.stderr)
        return 1

    mifish: dict[str, str] = {}
    for header, seq in parse_fasta(fasta.read_text(encoding="utf-8")):
        name, _, marker = header.split(" ", 1)[1].rpartition("|")
        if marker == "MiFish":
            mifish.setdefault(name, seq)
    community = [n for n in COMMUNITY if n in mifish]
    skipped = [n for n in COMMUNITY if n not in mifish]
    if len(community) < 2:
        print("Too few community taxa have a MiFish reference", file=sys.stderr)
        return 1

    rng = random.Random(args.seed)
    n_dimer = round(args.amplicons * DIMER_SHARE)
    n_off = round(args.amplicons * OFFTARGET_SHARE)
    n_real = args.amplicons - n_dimer - n_off
    weights = [0.6**r for r in range(len(community))]
    counts = [max(1, round(n_real * w / sum(weights))) for w in weights]

    inserts: list[str] = []
    for name, c in zip(community, counts):
        inserts += [mifish[name]] * c
    inserts += ["".join(rng.choice("ACGT") for _ in range(170)) for _ in range(n_off)]
    amplicons = [MIFISH_F + ins + revcomp(MIFISH_R) for ins in inserts]
    amplicons += [MIFISH_F + revcomp(MIFISH_R)] * n_dimer
    rng.shuffle(amplicons)

    single, r1s, r2s = [], [], []
    for i, amp in enumerate(amplicons, 1):
        failed = rng.random() < FAILED_SHARE
        name = f"demo_{i:05d}"
        template = revcomp(amp) if rng.random() < REVERSE_STRAND_SHARE else amp
        single.append((name, *sequence_read(template, rng, failed)))
        r1s.append((f"{name}/1", *sequence_read(amp[:READ_LEN], rng, failed)))
        r2s.append((f"{name}/2", *sequence_read(revcomp(amp)[:READ_LEN], rng, failed)))

    out = data / "demo"
    out.mkdir(parents=True, exist_ok=True)
    write_fastq(out / "sample.fastq", single)
    write_fastq(out / "sample_R1.fastq", r1s)
    write_fastq(out / "sample_R2.fastq", r2s)

    for name, c in zip(community, counts):
        print(f"{name:<28} {c:>5}")
    print(f"{'(off-target)':<28} {n_off:>5}\n{'(primer dimers)':<28} {n_dimer:>5}")
    if skipped:
        print("No MiFish reference, left out:", ", ".join(skipped))
    print(f"{len(amplicons)} amplicons -> {out}/sample.fastq, sample_R1.fastq, sample_R2.fastq (MiFish-U)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
