"""FASTA/FASTQ reading, optionally gzip-compressed.

Format is detected from content (first non-blank character), never from the
user-supplied filename, so uploaded names cannot influence file handling.
"""

from __future__ import annotations

import zlib
from dataclasses import dataclass
from pathlib import Path

_GZIP_MAGIC = b"\x1f\x8b"
_UTF8_BOM = b"\xef\xbb\xbf"
MAX_DECOMPRESSED_BYTES = 500 * 1024 * 1024  # guards against gzip bombs


class ParseError(ValueError):
    """Raised when input cannot be read or is not valid FASTA/FASTQ."""


@dataclass(frozen=True)
class Read:
    header: str
    sequence: str
    quality: str | None = None  # Phred+33 string for FASTQ, None for FASTA


def read_bytes(path: Path) -> bytes:
    data = path.read_bytes()
    if not data.strip():
        raise ParseError("input file is empty")
    if data[:2] == _GZIP_MAGIC:
        data = _gunzip_capped(data)
        if not data.strip():
            raise ParseError("input file is empty after decompression")
    return data.removeprefix(_UTF8_BOM)


def _gunzip_capped(data: bytes) -> bytes:
    """Decompress (multi-member) gzip in bounded steps; refuse output above the cap."""
    out: list[bytes] = []
    size = 0
    try:
        while data:
            d = zlib.decompressobj(wbits=31)
            buf = data
            while buf:
                chunk = d.decompress(buf, 1024 * 1024)
                size += len(chunk)
                if size > MAX_DECOMPRESSED_BYTES:
                    raise ParseError("decompressed input exceeds the 500 MB limit")
                out.append(chunk)
                buf = d.unconsumed_tail
                if d.eof:
                    break
            if not d.eof:
                raise ParseError("could not decompress gzip input: truncated stream")
            data = d.unused_data.lstrip(b"\x00")
    except zlib.error as exc:
        raise ParseError(f"could not decompress gzip input: {exc}") from exc
    return b"".join(out)


def detect_format(data: bytes) -> str:
    for raw_line in data.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith(b">"):
            return "fasta"
        if line.startswith(b"@"):
            return "fastq"
        raise ParseError("input is neither FASTA ('>') nor FASTQ ('@')")
    raise ParseError("input file is empty")


def _decode(data: bytes) -> str:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ParseError(f"input is not valid text: {exc}") from exc


def parse_fasta(text: str) -> list[Read]:
    reads: list[Read] = []
    header: str | None = None
    chunks: list[str] = []

    def flush() -> None:
        if header is None:
            return
        sequence = "".join(chunks).upper()
        if not sequence:
            raise ParseError(f"FASTA record '{header}' has no sequence")
        reads.append(Read(header=header, sequence=sequence))

    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith(">"):
            flush()
            header = line[1:].strip()
            if not header:
                raise ParseError(f"empty FASTA header at line {lineno}")
            chunks = []
        else:
            if header is None:
                raise ParseError(f"sequence data before first FASTA header at line {lineno}")
            chunks.append(line)
    flush()
    if not reads:
        raise ParseError("no FASTA records found")
    return reads


def parse_fastq(text: str) -> list[Read]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        raise ParseError("no FASTQ records found")
    if len(lines) % 4 != 0:
        raise ParseError("malformed FASTQ: record is not 4 lines (header, sequence, '+', quality)")

    reads: list[Read] = []
    for offset in range(0, len(lines), 4):
        header_line, sequence, separator, quality = lines[offset : offset + 4]
        if not header_line.startswith("@"):
            raise ParseError(f"malformed FASTQ header at record {offset // 4 + 1}")
        if not separator.startswith("+"):
            raise ParseError(f"malformed FASTQ separator at record {offset // 4 + 1}")
        if not sequence:
            raise ParseError(f"FASTQ record {offset // 4 + 1} has no sequence")
        if len(quality) != len(sequence):
            raise ParseError(f"FASTQ record {offset // 4 + 1}: quality length differs from sequence length")
        reads.append(Read(header=header_line[1:].strip(), sequence=sequence.upper(), quality=quality))
    return reads


def parse_reads(path: Path) -> list[Read]:
    """Read a FASTA/FASTQ file (optionally gzipped) into records."""
    data = read_bytes(path)
    text = _decode(data)
    fmt = detect_format(data)
    return parse_fasta(text) if fmt == "fasta" else parse_fastq(text)
