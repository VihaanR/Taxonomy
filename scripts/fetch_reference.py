"""Fetch IndoTaxa-DB reference sequences from NCBI (BOLD fallback) into data/indotaxa.fasta.

Stdlib only. Idempotent: taxa already present in the FASTA are skipped.
Usage: python scripts/fetch_reference.py [--per-taxon 3] [--data-dir data]
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
BOLD = "https://v4.boldsystems.org/index.php/API_Public/sequence"
TOOL = "indobio-taxonomy"
MIN_LEN, MAX_LEN = 150, 2000
REQUEST_GAP_S = 0.4  # NCBI allows 3 req/s without an API key
TIMEOUT_S = 30

MARKER_TERMS = {
    "COI": '(COI[Gene] OR COX1[Gene] OR CO1[Gene] OR "cytochrome oxidase subunit I"[Title] OR "cytochrome c oxidase subunit I"[Title])',
    "cytb": '(CYTB[Gene] OR "cytochrome b"[Title])',
    "16S": '("16S"[Title])',
    "12S": '("12S"[Title] OR "12S ribosomal"[Title] OR "12S rRNA"[Title])',
    "18S": '("18S"[Title])',
    "rbcL": '(rbcL[Gene] OR rbcL[Title])',
}

_last_request = 0.0


def _get(url: str) -> str:
    global _last_request
    wait = REQUEST_GAP_S - (time.monotonic() - _last_request)
    if wait > 0:
        time.sleep(wait)
    _last_request = time.monotonic()
    req = urllib.request.Request(url, headers={"User-Agent": TOOL})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse_fasta(text: str) -> list[tuple[str, str]]:
    records, header, seq = [], None, []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith(">"):
            if header is not None:
                records.append((header, "".join(seq)))
            header, seq = line[1:], []
        else:
            seq.append(line)
    if header is not None:
        records.append((header, "".join(seq)))
    return records


def clean_seq(seq: str) -> str:
    return "".join(c for c in seq.upper() if c in "ACGTN")


def fetch_ncbi(name: str, marker: str, n: int) -> list[tuple[str, str]]:
    term = f'"{name}"[Organism] AND {MARKER_TERMS[marker]} AND {MIN_LEN}:{MAX_LEN}[SLEN]'
    q = urllib.parse.urlencode({"db": "nuccore", "term": term, "retmax": n, "retmode": "json", "tool": TOOL})

    ids = json.loads(_get(f"{EUTILS}/esearch.fcgi?{q}"))["esearchresult"].get("idlist", [])
    if not ids:
        return []
    q = urllib.parse.urlencode({"db": "nuccore", "id": ",".join(ids), "rettype": "fasta", "retmode": "text", "tool": TOOL})
    out = []
    for header, seq in parse_fasta(_get(f"{EUTILS}/efetch.fcgi?{q}")):
        accession = header.split()[0]
        seq = clean_seq(seq)
        if MIN_LEN <= len(seq) <= MAX_LEN:
            out.append((accession, seq))
    return out[:n]


def fetch_bold(name: str, n: int) -> list[tuple[str, str]]:
    q = urllib.parse.urlencode({"taxon": name, "marker": "COI-5P"})
    out = []
    for header, seq in parse_fasta(_get(f"{BOLD}?{q}")):
        parts = header.split("|")
        if len(parts) >= 2 and parts[1].strip() != name:
            continue
        seq = clean_seq(seq.replace("-", ""))
        if MIN_LEN <= len(seq) <= MAX_LEN:
            out.append((parts[0].strip(), seq))
        if len(out) >= n:
            break
    return out


# MiFish-U primers (Miya et al. 2015), 5'->3'. Their amplicon (~170 bp of 12S)
# is the region a real MiFish eDNA sample reads; partial 12S records often miss it.
MIFISH_F = "GTCGGTAAAACTCGTGCCAGC"
MIFISH_R = "CATAGTGGGGTATCTAATCCCAGTTTG"
_COMP = str.maketrans("ACGTN", "TGCAN")


def revcomp(seq: str) -> str:
    return seq.translate(_COMP)[::-1]


def _best_site(seq: str, primer: str, max_mm: int) -> int | None:
    best = None
    for i in range(len(seq) - len(primer) + 1):
        mm = 0
        for a, b in zip(seq[i : i + len(primer)], primer):
            if a != b:
                mm += 1
                if mm > max_mm:
                    break
        if mm <= max_mm and (best is None or mm < best[0]):
            best = (mm, i)
    return None if best is None else best[1]


def extract_amplicon(seq: str, fwd: str = MIFISH_F, rev: str = MIFISH_R, min_insert: int = 100, max_insert: int = 300) -> str | None:
    """In-silico PCR: the insert between the primer sites (primers excluded), either strand."""
    for s in (seq, revcomp(seq)):
        f = _best_site(s, fwd, 5)
        if f is None:
            continue
        start = f + len(fwd)
        window = s[start : start + max_insert + len(rev)]
        r = _best_site(window, revcomp(rev), 6)
        if r is not None and r >= min_insert:
            return s[start : start + r]
    return None


def fetch_mitogenome(name: str) -> tuple[str, str] | None:
    """(accession, sequence) of one complete mitochondrial genome, or None."""
    term = f'"{name}"[Organism] AND mitochondrion[Filter] AND "complete genome"[Title] AND 14000:20000[SLEN]'
    q = urllib.parse.urlencode({"db": "nuccore", "term": term, "retmax": 1, "retmode": "json", "tool": TOOL})
    ids = json.loads(_get(f"{EUTILS}/esearch.fcgi?{q}"))["esearchresult"].get("idlist", [])
    if not ids:
        return None
    q = urllib.parse.urlencode({"db": "nuccore", "id": ids[0], "rettype": "fasta", "retmode": "text", "tool": TOOL})
    recs = parse_fasta(_get(f"{EUTILS}/efetch.fcgi?{q}"))
    return (recs[0][0].split()[0], clean_seq(recs[0][1])) if recs else None


def add_mifish_regions(fasta_path: Path, taxa: list[dict]) -> list[tuple[str, str]]:
    """Build marker "MiFish" records: the exact MiFish-U insert per 12S taxon.

    In-silico PCR on the taxon's partial 12S records first, then on one complete
    mitogenome. A MiFish run is matched only against these, so a taxon without
    one is reported as undetectable with MiFish instead of silently missing.
    """
    records = parse_fasta(fasta_path.read_text(encoding="utf-8"))
    have, partial_12s = set(), {}
    for header, seq in records:
        name, _, marker = header.split(" ", 1)[1].rpartition("|")
        if marker == "MiFish":
            have.add(name)
        elif marker == "12S":
            partial_12s.setdefault(name, []).append((header.split()[0], seq))
    report = []
    with open(fasta_path, "a", encoding="utf-8", newline="\n") as out:
        for t in taxa:
            name = t["scientific_name"]
            if "12S" not in (t.get("markers") or "").split(";") or name in have:
                continue
            source = next(((acc, ins) for acc, seq in partial_12s.get(name, []) if (ins := extract_amplicon(seq))), None)
            origin = "partial 12S record"
            if source is None:
                origin = "mitogenome"
                try:
                    mito = fetch_mitogenome(name)
                except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as e:
                    report.append((name, f"error: {e}"))
                    continue
                insert = extract_amplicon(mito[1]) if mito else None
                source = (mito[0], insert) if insert else None
            if source is None:
                report.append((name, "NO MiFish region (no record or primer sites too divergent)"))
                continue
            out.write(f">{source[0]}_MiFish {name}|MiFish\n{source[1]}\n")
            report.append((name, f"{len(source[1])} bp from {origin} {source[0]}"))
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-dir", default=str(Path(__file__).resolve().parent.parent / "data"))
    ap.add_argument("--per-taxon", type=int, default=3)
    args = ap.parse_args()

    data = Path(args.data_dir)
    fasta_path = data / "indotaxa.fasta"
    with open(data / "taxa.csv", newline="", encoding="utf-8") as f:
        taxa = list(csv.DictReader(f))

    present: set[tuple[str, str]] = set()  # (scientific name, marker)
    if fasta_path.exists():
        for header, _ in parse_fasta(fasta_path.read_text(encoding="utf-8")):
            name, _, marker = header.split(" ", 1)[1].rpartition("|")
            present.add((name, marker))

    # Every taxon is fetched for each marker in its `markers` column, e.g. "12S;COI".
    jobs = [(t["scientific_name"], m) for t in taxa for m in (t.get("markers") or t.get("marker", "")).split(";") if m]
    rows = []
    with open(fasta_path, "a", encoding="utf-8", newline="\n") as out:
        for name, marker in jobs:
            if (name, marker) in present:
                rows.append((name, marker, "skip", "already present"))
                continue
            source, recs = "ncbi", []
            try:
                recs = fetch_ncbi(name, marker, args.per_taxon)
            except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as e:
                rows.append((name, marker, "error", f"ncbi: {e}"))
            if not recs and marker == "COI":
                source = "bold"
                try:
                    recs = fetch_bold(name, args.per_taxon)
                except (urllib.error.URLError, TimeoutError, ValueError) as e:
                    rows.append((name, marker, "error", f"bold: {e}"))
            for acc, seq in recs:
                out.write(f">{acc} {name}|{marker}\n")
                for i in range(0, len(seq), 80):
                    out.write(seq[i : i + 80] + "\n")
            out.flush()
            rows.append((name, marker, "found" if recs else "missing", f"{len(recs)} from {source}" if recs else ""))

    width = max(len(r[0]) for r in rows)
    for name, marker, status, note in rows:
        print(f"{name:<{width}}  {marker:<5}  {status:<7}  {note}")
    missing = sum(1 for r in rows if r[2] == "missing")
    print(f"\n{len(taxa)} taxa, {len(jobs)} taxon-marker pairs, {missing} missing -> {fasta_path}")
    print("\nMiFish region (in-silico PCR on partial 12S records, else on a mitogenome):")
    for name, note in add_mifish_regions(fasta_path, taxa):
        print(f"  {name:<{width}}  {note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
