import gzip
import random

import pytest

from pipeline import io as pio
from pipeline.io import ParseError, Read, parse_reads
from pipeline.preprocess import (
    PreprocessOptions,
    expected_errors,
    merge_pairs,
    preprocess,
    PreprocessReport,
    revcomp,
    trim_primers,
)

FWD = "GTCAGTCGGAACTTCGAGTC"
REV = "TCCGAAGGTTACGCATAGAC"


def _seq(rng: random.Random, n: int) -> str:
    return "".join(rng.choice("ACGT") for _ in range(n))


def test_expected_errors_from_phred():
    assert expected_errors("I" * 10) == pytest.approx(10 * 10**-4.0)  # Q40
    assert expected_errors("+") == pytest.approx(0.1)  # Q10


def test_merge_pairs_reconstructs_amplicon():
    rng = random.Random(1)
    amplicon = _seq(rng, 300)
    r1 = Read("p1", amplicon[:200], "I" * 200)
    r2_seq = revcomp(amplicon)[:200]
    r2 = Read("p1", r2_seq, "I" * 200)
    report = PreprocessReport()
    merged = merge_pairs([r1], [r2], PreprocessOptions(), report)
    assert [m.sequence for m in merged] == [amplicon]
    assert report.merged_pairs == 1 and report.unmerged_pairs == 0


def test_merge_prefers_higher_quality_base_in_overlap():
    rng = random.Random(2)
    amplicon = _seq(rng, 300)
    bad = list(amplicon[:200])
    bad[150] = "A" if bad[150] != "A" else "C"  # error inside the overlap, low quality in R1
    q1 = "I" * 150 + "#" + "I" * 49
    merged = merge_pairs(
        [Read("p", "".join(bad), q1)], [Read("p", revcomp(amplicon)[:200], "I" * 200)], PreprocessOptions(), PreprocessReport()
    )
    assert merged[0].sequence == amplicon


def test_unrelated_pairs_do_not_merge():
    rng = random.Random(3)
    report = PreprocessReport()
    merged = merge_pairs([Read("a", _seq(rng, 150), "I" * 150)], [Read("a", _seq(rng, 150), "I" * 150)], PreprocessOptions(), report)
    assert merged == [] and report.unmerged_pairs == 1


def test_merge_rejects_mismatched_file_lengths():
    with pytest.raises(ParseError):
        merge_pairs([Read("a", "ACGT")], [], PreprocessOptions(), PreprocessReport())


def test_primer_trim_with_iupac_and_reorientation():
    rng = random.Random(4)
    insert = _seq(rng, 120)
    forward_read = Read("f", FWD + insert + revcomp(REV))
    reverse_read = Read("r", revcomp(FWD + insert + revcomp(REV)))
    degenerate_fwd = "GTCAGTCGGAACTTCGAGTN"  # N matches anything
    opts = PreprocessOptions(forward_primer=degenerate_fwd, reverse_primer=REV)
    report = PreprocessReport()
    out = trim_primers([forward_read, reverse_read], opts, report)
    assert [r.sequence for r in out] == [insert, insert]
    assert report.primers_trimmed == 2 and report.reoriented == 1


def test_require_primers_discards_reads_without_primer():
    rng = random.Random(5)
    opts = PreprocessOptions(forward_primer=FWD, require_primers=True)
    report = PreprocessReport()
    assert trim_primers([Read("x", _seq(rng, 100))], opts, report) == []
    assert report.primer_missing_discarded == 1


def test_quality_and_length_filters():
    reads = [
        Read("good", "A" * 100, "I" * 100),
        Read("bad", "A" * 100, "+" * 100),  # EE = 10
        Read("short", "A" * 10, "I" * 10),
        Read("ns", "A" * 99 + "N", "I" * 100),
    ]
    out, report = preprocess(reads, PreprocessOptions(max_ee=1.0, min_length=50))
    assert [r.header for r in out] == ["good"]
    assert report.quality_discarded == 1 and report.length_discarded == 2 and report.passed == 1


def test_no_surviving_reads_is_a_parse_error():
    with pytest.raises(ParseError):
        preprocess([Read("bad", "A" * 100, "+" * 100)], PreprocessOptions(max_ee=1.0))


def test_gzip_bomb_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(pio, "MAX_DECOMPRESSED_BYTES", 1024)
    path = tmp_path / "bomb.gz"
    path.write_bytes(gzip.compress(b">x\n" + b"A" * 10_000))
    with pytest.raises(ParseError, match="limit"):
        parse_reads(path)


def test_utf8_bom_is_accepted(tmp_path):
    path = tmp_path / "bom.fasta"
    path.write_bytes(b"\xef\xbb\xbf>r1\nACGT\n")
    assert [r.sequence for r in parse_reads(path)] == ["ACGT"]
