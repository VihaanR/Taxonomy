"""IndoTaxa-DB loading and dual-pass OTU annotation.

Pass 1 matches OTU centroids (k-mer seeded, banded semi-global alignment) against ``data/indotaxa.fasta``.
Pass 2 attaches conservation and ecological metadata from ``data/taxa.csv``.

Both files are optional: a missing FASTA or a header-only CSV simply leaves
everything unassigned, so the API still starts and runs.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field
from pathlib import Path

from app.schemas import Bioindicator, IUCNStatus, ReferenceTaxon, TaxonHit, WPASchedule

from .align import KmerIndex, semiglobal_distance

UNASSIGNED_IDENTITY = 0.85
ALIGN_BAND_IDENTITY = 0.85  # alignment band covers matches down to this identity; keep <= UNASSIGNED_IDENTITY


@dataclass(frozen=True)
class ReferenceSequence:
    reference_id: str
    scientific_name: str
    marker: str
    sequence: str


@dataclass
class ReferenceDB:
    sequences: list[ReferenceSequence] = field(default_factory=list)
    taxa: dict[str, ReferenceTaxon] = field(default_factory=dict)
    lineages: dict[str, list[str]] = field(default_factory=dict)
    # One k-mer index per marker filter (None = all markers), built lazily.
    indexes: dict[str | None, tuple[KmerIndex, list[ReferenceSequence]]] = field(default_factory=dict, repr=False)
    # MiFish inserts cut from other 12S records; built lazily by mifish_fallback().
    mifish_extra: list[ReferenceSequence] | None = field(default=None, repr=False)

    def markers_of(self, name: str) -> set[str]:
        markers = {s.marker for s in self.sequences if s.scientific_name == name}
        if "MiFish" not in markers and any(s.scientific_name == name for s in mifish_fallback(self)):
            markers.add("MiFish")
        return markers

    def undetectable(self, marker: str | None) -> list[str]:
        """Curated taxa with no reference sequence for ``marker`` (any marker when None)."""
        return sorted(n for n in self.taxa if not (self.markers_of(n) & {marker} if marker else self.markers_of(n)))

    def taxon_list(self) -> list[ReferenceTaxon]:
        return list(self.taxa.values())


def _enum(enum_type, value: str | None, default):
    if not value:
        return default
    try:
        return enum_type(value.strip())
    except ValueError:
        return default


def _parse_fasta_header(header: str) -> tuple[str, str, str] | None:
    """Parse ``{reference_id} {scientific_name}|{marker}`` header text."""
    parts = header.strip().split(None, 1)
    if len(parts) != 2:
        return None
    reference_id, rest = parts
    name, _, marker = rest.partition("|")
    name = name.strip()
    if not reference_id or not name:
        return None
    return reference_id, name, marker.strip()


def load_reference(data_dir: Path) -> ReferenceDB:
    db = ReferenceDB()

    csv_path = data_dir / "taxa.csv"
    if csv_path.exists():
        with csv_path.open(newline="", encoding="utf-8-sig") as handle:
            for row in csv.DictReader(handle):
                name = (row.get("scientific_name") or "").strip()
                if not name:
                    continue
                lineage = [rank for rank in (row.get("lineage") or "").split("|") if rank.strip()]
                db.taxa[name] = ReferenceTaxon(
                    scientific_name=name,
                    common_name=(row.get("common_name") or "").strip() or None,
                    group=(row.get("group") or "").strip() or "unknown",
                    markers=[m.strip() for m in (row.get("markers") or row.get("marker") or "").split(";") if m.strip()],
                    wpa_schedule=_enum(WPASchedule, row.get("wpa_schedule"), WPASchedule.NONE),
                    iucn=_enum(IUCNStatus, row.get("iucn"), IUCNStatus.NE),
                    endemic_region=(row.get("endemic_region") or "").strip() or None,
                    bioindicator=_enum(Bioindicator, row.get("bioindicator"), Bioindicator.NONE),
                    status_verified=(row.get("status_verified") or "yes").strip().lower() != "no",
                )
                # Lineage is not a ReferenceTaxon field; keep it for annotation.
                db.lineages[name] = lineage

    fasta_path = data_dir / "indotaxa.fasta"
    if fasta_path.exists():
        header: str | None = None
        chunks: list[str] = []
        for raw_line in fasta_path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith(">"):
                _append_sequence(db, header, chunks)
                header, chunks = line[1:].strip(), []
            elif header is not None:
                chunks.append(line)
        _append_sequence(db, header, chunks)

    return db


def _append_sequence(db: ReferenceDB, header: str | None, chunks: list[str]) -> None:
    if header is None or not chunks:
        return
    parsed = _parse_fasta_header(header)
    if parsed is None:
        return
    reference_id, name, marker = parsed
    db.sequences.append(
        ReferenceSequence(
            reference_id=reference_id,
            scientific_name=name,
            marker=marker,
            sequence="".join(chunks).upper(),
        )
    )


# MiFish-U primers (Miya et al. 2015), 5'->3'. Logic copied from scripts/fetch_reference.py.
MIFISH_F = "GTCGGTAAAACTCGTGCCAGC"
MIFISH_R = "CATAGTGGGGTATCTAATCCCAGTTTG"
_COMP = str.maketrans("ACGTN", "TGCAN")


def _revcomp(seq: str) -> str:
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


def _extract_mifish(seq: str, min_insert: int = 100, max_insert: int = 300) -> str | None:
    """In-silico PCR: the insert between the MiFish-U primer sites (primers excluded), either strand."""
    for s in (seq, _revcomp(seq)):
        f = _best_site(s, MIFISH_F, 5)
        if f is None:
            continue
        start = f + len(MIFISH_F)
        window = s[start : start + max_insert + len(MIFISH_R)]
        r = _best_site(window, _revcomp(MIFISH_R), 6)
        if r is not None and r >= min_insert:
            return s[start : start + r]
    return None


def mifish_fallback(db: ReferenceDB) -> list[ReferenceSequence]:
    """MiFish inserts cut from 12S records of taxa that have no ``MiFish`` record.

    A full 12S record (or mitogenome) can still span the MiFish-U region, so this
    gives such a taxon a second chance. Cached on ``db``.
    """
    if db.mifish_extra is None:
        have = {s.scientific_name for s in db.sequences if s.marker == "MiFish"}
        extra: list[ReferenceSequence] = []
        for s in db.sequences:
            if s.marker != "12S" or s.scientific_name in have:
                continue
            insert = _extract_mifish(s.sequence)
            if insert:
                extra.append(ReferenceSequence(f"{s.reference_id}_MiFishQ", s.scientific_name, "MiFish", insert))
        db.mifish_extra = extra
    return db.mifish_extra


def query_identity(
    centroid: str, db: ReferenceDB, marker: str | None = None
) -> tuple[float, ReferenceSequence | None, float]:
    """Best identity of the whole centroid vs any stretch of a reference sequence.

    Returns ``(best_identity, best, runner_up_identity)``; the runner-up is the best
    identity among references of a *different* species (0.0 when there is none),
    so callers can tell a unique match from a tie between species.

    Identity = 1 - edit_distance / len(centroid), with free end gaps in the
    reference (amplicon reads are fragments of longer reference records).
    Candidates and their alignment diagonal come from k-mer voting. With a
    ``marker``, only references for that marker region are considered: a 12S
    read must never be scored against COI or cytb records.
    """
    if marker not in db.indexes:
        subset = [r for r in db.sequences if marker is None or r.marker == marker]
        if marker == "MiFish":
            subset = subset + mifish_fallback(db)
        db.indexes[marker] = (KmerIndex([r.sequence for r in subset]), subset)
    index, subset = db.indexes[marker]
    if not centroid or not subset:
        return 0.0, None, 0.0
    band = max(8, math.ceil(len(centroid) * (1.0 - ALIGN_BAND_IDENTITY)) + 5)
    best_identity, best = 0.0, None
    best_by_species: dict[str, float] = {}
    for ref_idx, diag in index.candidates(centroid):
        reference = subset[ref_idx]
        distance = semiglobal_distance(centroid, reference.sequence, diag, band)
        score = max(0.0, 1.0 - distance / len(centroid))
        name = reference.scientific_name
        if score > best_by_species.get(name, 0.0):
            best_by_species[name] = score
        if score > best_identity:
            best_identity, best = score, reference
    runner_up = max((s for n, s in best_by_species.items() if best is None or n != best.scientific_name), default=0.0)
    return best_identity, best, runner_up


# Barcoding identity needed to name a match at each rank. Below the species cut-off a
# match only says "a relative of X": legal and ecological tags are species facts
# and are never attached to a genus/family/order-level name.
SPECIES_IDENTITY_DEFAULT = 0.97
SPECIES_IDENTITY_BY_MARKER = {"MiFish": 0.985, "12S": 0.98, "COI": 0.97, "16S": 0.97, "rbcL": 0.98, "cytb": 0.97}
RANK_CUTOFFS: list[tuple[str, float]] = [  # (rank, min identity)
    ("genus", 0.95),
    ("family", 0.90),
    ("order", UNASSIGNED_IDENTITY),
]


def _is_protected(taxon: ReferenceTaxon) -> bool:
    return taxon.wpa_schedule in (WPASchedule.I, WPASchedule.II) or taxon.iucn in (
        IUCNStatus.CR,
        IUCNStatus.EN,
        IUCNStatus.VU,
    )


def annotate_centroid(
    centroid: str,
    db: ReferenceDB,
    species_identity: float | None = None,
    marker: str | None = None,
) -> TaxonHit:
    """Dual-pass, rank-aware annotation for one OTU centroid."""
    if species_identity is None:
        species_identity = SPECIES_IDENTITY_BY_MARKER.get(marker or "", SPECIES_IDENTITY_DEFAULT)
    best_identity, best, runner_up_identity = query_identity(centroid, db, marker)
    identity = round(max(best_identity, 0.0), 6)
    if best is None:
        return TaxonHit(taxon=None, identity=identity)

    name = best.scientific_name
    taxon = db.taxa.get(name)
    lineage = db.lineages.get(name) or ([name.split()[0], name] if " " in name else [name])
    closest = {
        "closest_species": name,
        "closest_protected": bool(taxon and _is_protected(taxon)),
        "reference_id": best.reference_id,
    }

    if best_identity >= species_identity and best_identity - runner_up_identity >= 0.005:
        if taxon is None:
            return TaxonHit(taxon=name, rank="species", identity=identity, lineage=lineage, **closest)
        return TaxonHit(
            taxon=name,
            rank="species",
            common_name=taxon.common_name,
            group=taxon.group,
            lineage=list(lineage),
            identity=identity,
            region=taxon.endemic_region,
            endemic=taxon.endemic_region is not None,
            wpa_schedule=taxon.wpa_schedule,
            iucn=taxon.iucn,
            bioindicator=taxon.bioindicator,
            status_verified=taxon.status_verified,
            **closest,
        )

    for rank, cutoff in RANK_CUTOFFS:
        if best_identity < cutoff:
            continue
        ranked = _lineage_to(rank, name, lineage)
        if ranked is None:
            continue  # rank not recoverable from this lineage; try a coarser one
        return TaxonHit(
            taxon=ranked[-1],
            rank=rank,
            group=taxon.group if taxon else None,
            lineage=ranked,
            identity=identity,
            **closest,
        )
    return TaxonHit(taxon=None, identity=identity, **closest)


def _lineage_to(rank: str, species: str, lineage: list[str]) -> list[str] | None:
    """Lineage truncated at ``rank``. Genus comes from the binomial; the family is
    the rank ending in -idae (zoological) or -aceae (botanical/bacterial), and the
    order is the rank just before it. None when the lineage cannot support it."""
    family_at = next((i for i, r in enumerate(lineage) if r.endswith(("idae", "aceae"))), None)
    if rank == "genus":
        genus = species.split()[0]
        head = lineage[: family_at + 1] if family_at is not None else []
        return head + [genus]
    if family_at is None:
        return None
    if rank == "family":
        return lineage[: family_at + 1]
    if rank == "order" and family_at >= 1:
        return lineage[:family_at]
    return None


_CACHE: dict[Path, tuple[tuple[int, int], ReferenceDB]] = {}


def cached_reference(data_dir: Path) -> ReferenceDB:
    """load_reference, reused until taxa.csv or indotaxa.fasta change on disk.

    Keeps the parsed reference and its k-mer index across runs instead of
    re-reading and re-indexing the FASTA on every request.
    """
    def mtime(name: str) -> int:
        path = data_dir / name
        return path.stat().st_mtime_ns if path.exists() else 0

    key = data_dir.resolve()
    stamp = (mtime("taxa.csv"), mtime("indotaxa.fasta"))
    hit = _CACHE.get(key)
    if hit is None or hit[0] != stamp:
        hit = (stamp, load_reference(data_dir))
        _CACHE[key] = hit
    return hit[1]
