import random

from pipeline.align import bounded_levenshtein, semiglobal_distance
from pipeline.cluster import levenshtein
from pipeline.reference import ReferenceDB, ReferenceSequence, query_identity


def _rand_seq(rng: random.Random, n: int) -> str:
    return "".join(rng.choice("ACGT") for _ in range(n))


def _mutate(rng: random.Random, seq: str, edits: int) -> str:
    s = list(seq)
    for _ in range(edits):
        op, pos = rng.randrange(3), rng.randrange(len(s))
        if op == 0:
            s[pos] = rng.choice("ACGT")
        elif op == 1:
            s.insert(pos, rng.choice("ACGT"))
        elif len(s) > 1:
            del s[pos]
    return "".join(s)


def test_bounded_levenshtein_matches_full_levenshtein():
    rng = random.Random(7)
    for _ in range(200):
        a = _rand_seq(rng, rng.randrange(1, 40))
        b = _mutate(rng, a, rng.randrange(0, 6))
        d = levenshtein(a, b)
        for cap in range(0, 8):
            got = bounded_levenshtein(a, b, cap)
            assert got == (d if d <= cap else None)


def test_semiglobal_finds_read_inside_long_reference():
    rng = random.Random(11)
    ref = _rand_seq(rng, 1200)
    read = ref[400:700]
    assert semiglobal_distance(read, ref, diag=400, band=20) == 0
    mutated = read[:100] + ("A" if read[100] != "A" else "C") + read[101:]
    assert semiglobal_distance(mutated, ref, diag=400, band=20) == 1


def test_query_identity_assigns_fragment_of_longer_reference():
    rng = random.Random(3)
    target, decoy = _rand_seq(rng, 1500), _rand_seq(rng, 1500)
    db = ReferenceDB(
        sequences=[
            ReferenceSequence("DECOY1", "Decoy species", "COI", decoy),
            ReferenceSequence("TARGET1", "Target species", "COI", target),
        ]
    )
    read = _mutate(rng, target[200:500], 3)
    identity, best, _ = query_identity(read, db)
    assert best is not None and best.reference_id == "TARGET1"
    assert identity >= 0.98

    identity, _, _ = query_identity(_rand_seq(rng, 300), db)
    assert identity < 0.85


def test_identity_properties():
    rng = random.Random(123)
    seqs = [_rand_seq(rng, rng.randrange(20, 61)) for _ in range(50)]
    for a, b in zip(seqs, seqs[1:]):
        assert levenshtein(a, b) == levenshtein(b, a)
        assert 0.0 <= 1 - levenshtein(a, b) / max(len(a), len(b)) <= 1.0

    ref = _rand_seq(rng, 300)
    read = ref[100:200]
    assert semiglobal_distance(read, ref, diag=100, band=20) == 0
