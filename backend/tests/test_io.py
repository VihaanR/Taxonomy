from __future__ import annotations

import gzip

import pytest

from pipeline.io import ParseError, detect_format, parse_fasta, parse_fastq, parse_reads


def test_parse_fasta_multiline(tmp_path):
    path = tmp_path / "reads.fasta"
    path.write_text(">r1 first\nACGT\nACGT\n>r2 second\nTTTT\n", encoding="ascii")
    reads = parse_reads(path)
    assert [read.header for read in reads] == ["r1 first", "r2 second"]
    assert [read.sequence for read in reads] == ["ACGTACGT", "TTTT"]


def test_parse_fastq(tmp_path):
    path = tmp_path / "reads.fastq"
    path.write_text("@r1\nACGT\n+\nIIII\n@r2\nGGGG\n+\nJJJJ\n", encoding="ascii")
    reads = parse_reads(path)
    assert len(reads) == 2
    assert reads[0].header == "r1"
    assert reads[1].sequence == "GGGG"


def test_parse_gzipped_fastq(tmp_path):
    path = tmp_path / "reads.fastq.gz"
    path.write_bytes(gzip.compress(b"@r1\nACGT\n+\nIIII\n"))
    reads = parse_reads(path)
    assert len(reads) == 1
    assert reads[0].sequence == "ACGT"


def test_fastq_quality_length_mismatch():
    with pytest.raises(ParseError, match="quality length"):
        parse_fastq("@r1\nACGT\n+\nIII\n")


def test_empty_and_unknown_input(tmp_path):
    empty = tmp_path / "empty.txt"
    empty.write_text("  \n", encoding="ascii")
    with pytest.raises(ParseError):
        parse_reads(empty)

    unknown = tmp_path / "unknown.txt"
    unknown.write_text("hello world\n", encoding="ascii")
    with pytest.raises(ParseError):
        parse_reads(unknown)


def test_format_detection():
    assert detect_format(b">r1\nACGT\n") == "fasta"
    assert detect_format(b"\n@r1\nACGT\n+\nIIII\n") == "fastq"
    with pytest.raises(ParseError):
        parse_fasta("ACGT\n")
