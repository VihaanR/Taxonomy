from __future__ import annotations

from app.schemas import Bioindicator, IUCNStatus, WPASchedule
from sequences import DISTANT, NITZSCHIA, PLATANISTA, PLATANISTA_1MM, TOR
from pipeline.reference import ReferenceDB, ReferenceSequence, annotate_centroid, load_reference


def test_exact_match_attaches_pass2_metadata(fixture_data_dir):
    db = load_reference(fixture_data_dir)
    hit = annotate_centroid(PLATANISTA, db)

    assert hit.taxon == "Platanista gangetica"
    assert hit.common_name == "Ganges river dolphin"
    assert hit.group == "mammal"
    assert hit.identity == 1.0
    assert hit.reference_id == "REF001"
    assert hit.region == "River Ganga"
    assert hit.endemic is True
    assert hit.wpa_schedule is WPASchedule.I
    assert hit.iucn is IUCNStatus.EN
    assert hit.lineage[-1] == "Platanista gangetica"


def test_single_mismatch_still_assigned(fixture_data_dir):
    db = load_reference(fixture_data_dir)
    hit = annotate_centroid(PLATANISTA_1MM, db)

    assert hit.taxon == "Platanista gangetica"
    assert hit.identity == 0.975


def test_distant_sequence_is_unassigned(fixture_data_dir):
    db = load_reference(fixture_data_dir)
    hit = annotate_centroid(DISTANT, db)

    assert hit.taxon is None
    assert hit.wpa_schedule is WPASchedule.NONE
    assert hit.iucn is IUCNStatus.NE


def test_clean_water_bioindicator(fixture_data_dir):
    db = load_reference(fixture_data_dir)
    hit = annotate_centroid(NITZSCHIA, db)
    assert hit.bioindicator is Bioindicator.CLEAN_WATER
    assert hit.endemic is False


def test_missing_reference_files_leave_everything_unassigned(tmp_path):
    db = load_reference(tmp_path)  # empty directory
    hit = annotate_centroid(PLATANISTA, db)
    assert hit.taxon is None
    assert hit.wpa_schedule is WPASchedule.NONE


def test_header_only_csv_keeps_taxon_but_no_metadata(tmp_path, fixture_data_dir):
    (tmp_path / "taxa.csv").write_text(
        "scientific_name,common_name,group,lineage,marker,wpa_schedule,iucn,endemic_region,bioindicator\n",
        encoding="utf-8",
    )
    (tmp_path / "indotaxa.fasta").write_bytes(
        (fixture_data_dir / "indotaxa.fasta").read_bytes()
    )
    db = load_reference(tmp_path)
    hit = annotate_centroid(PLATANISTA, db)
    assert hit.taxon == "Platanista gangetica"
    assert hit.wpa_schedule is WPASchedule.NONE
    assert hit.iucn is IUCNStatus.NE


def _mutate(seq: str, positions: list[int]) -> str:
    s = list(seq)
    for p in positions:
        s[p] = "A" if s[p] != "A" else "C"
    return "".join(s)


def test_relative_below_species_cutoff_gets_genus_without_legal_tags(fixture_data_dir):
    db = load_reference(fixture_data_dir)
    relative = _mutate(PLATANISTA, [5, 25])  # 2/40 mismatches = 95% identity
    hit = annotate_centroid(relative, db)

    assert hit.rank == "genus" and hit.taxon == "Platanista"
    assert hit.closest_species == "Platanista gangetica" and hit.closest_protected is True
    assert hit.wpa_schedule is WPASchedule.NONE and hit.iucn is IUCNStatus.NE
    assert hit.endemic is False and hit.common_name is None


def test_distant_relative_named_at_family_or_order_only(fixture_data_dir):
    db = load_reference(fixture_data_dir)
    hit = annotate_centroid(_mutate(PLATANISTA, [3, 13, 23]), db)  # 92.5%
    assert hit.rank == "family" and hit.taxon == "Platanistidae"
    hit = annotate_centroid(_mutate(PLATANISTA, [3, 9, 15, 21, 27]), db)  # 87.5%
    assert hit.rank == "order" and hit.taxon == "Cetartiodactyla"
    assert hit.wpa_schedule is WPASchedule.NONE


def test_species_cutoff_is_configurable(fixture_data_dir):
    db = load_reference(fixture_data_dir)
    assert annotate_centroid(PLATANISTA_1MM, db, species_identity=0.99).rank == "genus"
    assert annotate_centroid(PLATANISTA_1MM, db, species_identity=0.97).rank == "species"


def test_marker_filter_only_matches_that_region(fixture_data_dir):
    db = load_reference(fixture_data_dir)  # Platanista reference is 12S, Tor is COI
    assert annotate_centroid(PLATANISTA, db, marker="12S").taxon == "Platanista gangetica"
    assert annotate_centroid(PLATANISTA, db, marker="COI").taxon is None


def test_undetectable_lists_taxa_without_reference_for_marker(fixture_data_dir):
    db = load_reference(fixture_data_dir)
    missing_12s = db.undetectable("12S")
    assert "Platanista gangetica" not in missing_12s
    assert "Tor putitora" in missing_12s
    assert db.undetectable(None) == []


def _db_with(*refs: tuple[str, str, str, str]) -> ReferenceDB:
    return ReferenceDB(sequences=[ReferenceSequence(rid, name, marker, seq) for rid, name, marker, seq in refs])


def test_mifish_default_species_cutoff_is_stricter():
    db = _db_with(("M1", "Platanista gangetica", "MiFish", PLATANISTA))  # PLATANISTA_1MM = 97.5% identity
    assert annotate_centroid(PLATANISTA_1MM, db, marker="MiFish").rank == "genus"
    assert annotate_centroid(PLATANISTA_1MM, db, marker="MiFish", species_identity=0.97).rank == "species"


def test_tie_between_species_is_named_at_genus_not_species():
    db = _db_with(
        ("T1", "Tor putitora", "COI", TOR),
        ("T2", "Tor tor", "COI", TOR),  # identical sequence, different species
    )
    hit = annotate_centroid(TOR, db, marker="COI")
    assert hit.identity == 1.0
    assert hit.rank == "genus" and hit.taxon == "Tor"
    assert hit.wpa_schedule is WPASchedule.NONE and hit.endemic is False


def test_unverified_status_is_carried_to_the_hit(tmp_path, fixture_data_dir):
    (tmp_path / "taxa.csv").write_text(
        "scientific_name,common_name,group,lineage,markers,wpa_schedule,iucn,endemic_region,bioindicator,status_verified\n"
        "Platanista gangetica,Ganges River Dolphin,mammal,"
        "Animalia|Chordata|Mammalia|Artiodactyla|Platanistidae|Platanista|Platanista gangetica,12S,I,EN,,none,no\n",
        encoding="utf-8",
    )
    (tmp_path / "indotaxa.fasta").write_bytes((fixture_data_dir / "indotaxa.fasta").read_bytes())
    db = load_reference(tmp_path)
    hit = annotate_centroid(PLATANISTA, db)
    assert hit.taxon == "Platanista gangetica" and hit.rank == "species"
    assert hit.status_verified is False


def test_mifish_fallback_uses_12s_record_spanning_the_region():
    import random

    from pipeline.reference import MIFISH_F, MIFISH_R, _revcomp
    from app.schemas import ReferenceTaxon

    rng = random.Random(5)
    insert = "".join(rng.choice("ACGT") for _ in range(170))
    full_12s = "ACGTTGCA" * 10 + MIFISH_F + insert + _revcomp(MIFISH_R) + "TTGACCAG" * 10
    db = _db_with(("ACC1", "Gavialis gangeticus", "12S", full_12s))
    db.taxa["Gavialis gangeticus"] = ReferenceTaxon(
        scientific_name="Gavialis gangeticus", group="reptile", markers=["12S"], wpa_schedule=WPASchedule.I, iucn=IUCNStatus.CR
    )

    assert "Gavialis gangeticus" not in db.undetectable("MiFish")
    hit = annotate_centroid(insert, db, marker="MiFish")
    assert hit.taxon == "Gavialis gangeticus" and hit.rank == "species"
    assert hit.reference_id == "ACC1_MiFishQ"
    # Without the fallback record the taxon stays undetectable for a non-spanning 12S record.
    short = _db_with(("ACC2", "Gavialis gangeticus", "12S", "ACGTTGCA" * 20))
    short.taxa.update(db.taxa)
    assert short.undetectable("MiFish") == ["Gavialis gangeticus"]
