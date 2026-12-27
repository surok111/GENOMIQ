"""Read-only, verified access to registered, uncompressed FASTA and .fai files.

Coordinates are zero-based, half-open. Sequences are returned uppercase.
Files are opened once. Verification streams the complete files at open time;
reads verify the SHA-256 of every physical block they touch against hashes
captured during that verification. No files are created or modified.
"""

from __future__ import annotations

import hashlib
import io
import os
import re
import stat
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from wes_wgs_ingest.reference_manifest import (
    ManifestError, canonical_manifest, manifest_sha256, parse_manifest,
)

BLOCK = 64 * 1024
MAX_BLOCKS = 2 ** 21  # 128 GiB, at most 64 MiB of block hashes
MAX_INDEX_LINE = 4096
MAX_INDEX_BYTES = 16 * 1024 * 1024
MAX_SLICE = 1024 * 1024
_DECIMAL = re.compile(rb"[0-9]+\Z")
_BASES = b"ACGTNacgtn"


class ReferenceResourceError(RuntimeError):
    """Base class for verified reference access failures."""


class ReferenceNotRegistered(ReferenceResourceError):
    pass


class FastaMissing(ReferenceResourceError):
    pass


class IndexMissing(ReferenceResourceError):
    pass


class FastaContentMismatch(ReferenceResourceError):
    pass


class IndexContentMismatch(ReferenceResourceError):
    pass


class InvalidIndex(ReferenceResourceError):
    pass


class UnknownContig(ReferenceResourceError):
    pass


class InvalidInterval(ReferenceResourceError):
    pass


class SequenceReadError(ReferenceResourceError):
    pass


class ResourceChanged(ReferenceResourceError):
    pass


@dataclass(frozen=True)
class FaiEntry:
    name: str
    length: int
    offset: int
    line_bases: int
    line_width: int

    def byte_offset(self, position: int) -> int:
        return self.offset + (position // self.line_bases) * self.line_width + position % self.line_bases


def _identity(st: os.stat_result) -> tuple:
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


class _PinnedFile:
    def __init__(self, path: str | Path, missing: type[ReferenceResourceError]):
        self.path = Path(path).absolute()
        try:
            # Avoid stale buffered bytes when checking an in-place mutation.
            self.file = self.path.open("rb", buffering=0)
        except FileNotFoundError as exc:
            raise missing(f"missing resource: {self.path}") from exc
        except OSError as exc:
            raise SequenceReadError(f"cannot open {self.path}: {exc}") from exc
        try:
            st = os.fstat(self.file.fileno())
            if not stat.S_ISREG(st.st_mode):
                raise SequenceReadError(f"resource is not a regular file: {self.path}")
            self.identity = _identity(st)
            self.path_identity = _identity(self.path.stat())
            # Windows may report different creation times for fstat and stat.
            if self.identity[:3] != self.path_identity[:3]:
                raise ResourceChanged(f"resource replaced while opening: {self.path}")
            self.check()
        except BaseException:
            self.file.close()
            raise

    def check(self) -> None:
        try:
            unchanged = (_identity(os.fstat(self.file.fileno())) == self.identity
                         and _identity(self.path.stat()) == self.path_identity)
        except OSError as exc:
            raise ResourceChanged(f"resource disappeared or became inaccessible: {self.path}") from exc
        if not unchanged:
            raise ResourceChanged(f"resource changed after opening: {self.path}")

    def close(self) -> None:
        self.file.close()


def _read_block(file: BinaryIO) -> bytes:
    """Read one physical block, tolerating short regular-file reads."""
    data = file.read(BLOCK)
    if not data or len(data) == BLOCK:
        return data
    result = bytearray(data)
    while len(result) < BLOCK:
        part = file.read(BLOCK - len(result))
        if not part:
            break
        result.extend(part)
    return bytes(result)


def _verify_file(pinned: _PinnedFile, resource: dict, mismatch: type[ReferenceResourceError],
                 *, blocks: bool = False) -> bytes:
    """Hash exact bytes, optionally recording fixed-size block digests."""
    if pinned.identity[2] != resource["size"]:
        raise mismatch(f"size mismatch for resource {resource['id']}")
    if blocks and (resource["size"] + BLOCK - 1) // BLOCK > MAX_BLOCKS:
        raise SequenceReadError("FASTA exceeds the supported 128 GiB verification limit")
    digest = hashlib.sha256()
    hashes = bytearray()
    pinned.file.seek(0)
    while True:
        chunk = _read_block(pinned.file)
        if not chunk:
            break
        digest.update(chunk)
        if blocks:
            hashes.extend(hashlib.sha256(chunk).digest())
    pinned.check()
    if digest.hexdigest() != resource["sha256"]:
        raise mismatch(f"SHA-256 mismatch for resource {resource['id']}")
    pinned.file.seek(0)
    return bytes(hashes)


def _parse_fai(file: BinaryIO, max_entries: int) -> dict[str, FaiEntry]:
    entries = {}
    while True:
        line = file.readline(MAX_INDEX_LINE + 1)
        if not line:
            break
        if len(line) > MAX_INDEX_LINE:
            raise InvalidIndex("FAI line exceeds the supported length")
        fields = line.removesuffix(b"\n").removesuffix(b"\r").split(b"\t")
        if len(fields) != 5 or not all(_DECIMAL.fullmatch(x) for x in fields[1:]):
            raise InvalidIndex("FAI requires five tab-separated name/length/offset/line-bases/line-width fields")
        try:
            name = fields[0].decode("ascii")
            length, offset, bases, width = map(int, fields[1:])
        except (UnicodeDecodeError, ValueError) as exc:
            raise InvalidIndex("invalid FAI name or integer") from exc
        if not name or any(ord(c) < 33 or ord(c) > 126 for c in name) or name in entries:
            raise InvalidIndex(f"invalid or duplicate FAI contig: {name!r}")
        if length < 1 or bases < 1 or bases > length or width - bases not in (0, 1, 2):
            raise InvalidIndex(f"impossible FAI line geometry for {name}")
        if length > bases and width == bases:
            raise InvalidIndex(f"missing FAI line separator for {name}")
        entries[name] = FaiEntry(name, length, offset, bases, width)
        if len(entries) > max_entries:
            raise InvalidIndex("FAI contains more contigs than the release")
    if len(entries) != max_entries:
        raise InvalidIndex("FAI contig count differs from the release")
    return entries


def _verified_chunks(pinned: _PinnedFile, hashes: bytes):
    """Read from the pinned descriptor and authenticate each physical block."""
    pinned.file.seek(0)
    for pos in range(0, len(hashes), 32):
        chunk = _read_block(pinned.file)
        if hashlib.sha256(chunk).digest() != hashes[pos:pos + 32]:
            raise ResourceChanged(f"resource block changed: {pinned.path}")
        yield chunk
    if pinned.file.read(1):
        raise ResourceChanged(f"resource grew: {pinned.path}")
    pinned.check()


def _line_parts(chunks):
    """Yield (content, terminator); None means the physical line continues.

    Hold a trailing CR across block boundaries to support CRLF without
    buffering an entire (possibly chromosome-sized) sequence line.
    """
    carry = b""
    active = False
    for chunk in chunks:
        parts = (carry + chunk).split(b"\n")
        carry = b""
        for part in parts[:-1]:
            newline = b"\r\n" if part.endswith(b"\r") else b"\n"
            yield part[:-1] if newline == b"\r\n" else part, newline
            active = False
        tail = parts[-1]
        if tail.endswith(b"\r"):
            carry, tail = b"\r", tail[:-1]
        if tail:
            yield tail, None
            active = True
    if active or carry:
        yield carry, b""


def _scan_fasta(chunks, contigs: list[dict]) -> dict[str, FaiEntry]:
    """Derive FAI geometry from authenticated bytes and check sequence digests."""
    expected = {c["name"]: c for c in contigs}
    entries: dict[str, FaiEntry] = {}
    name = None
    digest = None
    length = 0
    offset = 0
    line_size = 0
    mode = None
    header = bytearray()
    first_bases = first_newline = first_offset = None
    previous = None

    def finish_record():
        if name is None:
            return
        if first_bases is None or length != expected[name]["length"]:
            raise FastaContentMismatch(f"FASTA length mismatch for {name}")
        if digest.hexdigest() != expected[name]["sha256"]:
            raise FastaContentMismatch(f"FASTA sequence checksum mismatch for {name}")
        entries[name] = FaiEntry(name, length, first_offset, first_bases,
                                 first_bases + len(first_newline))

    for part, newline in _line_parts(chunks):
        if mode is None:
            mode = "header" if part.startswith(b">") else "sequence"
        if mode == "header":
            header.extend(part)
            if len(header) > MAX_INDEX_LINE:
                raise FastaContentMismatch("FASTA header exceeds supported length")
        else:
            if name is None or part.translate(None, _BASES):
                raise FastaContentMismatch("invalid FASTA sequence or missing header")
            digest.update(part.upper())
            line_size += len(part)
        if newline is None:
            continue
        physical_size = len(header) if mode == "header" else line_size
        if mode == "header":
            finish_record()
            tokens = bytes(header)[1:].split()
            try:
                name = tokens[0].decode("ascii") if tokens else ""
            except UnicodeDecodeError as exc:
                raise FastaContentMismatch("non-ASCII FASTA identifier") from exc
            if name not in expected or name in entries:
                raise FastaContentMismatch(f"unexpected or duplicate FASTA contig: {name!r}")
            digest = hashlib.sha256()
            length = 0
            first_bases = first_newline = first_offset = previous = None
            header.clear()
        else:
            if not line_size:
                raise FastaContentMismatch("empty FASTA sequence line")
            if first_bases is None:
                first_bases, first_newline, first_offset = line_size, newline, offset
            else:
                if previous != (first_bases, first_newline):
                    raise FastaContentMismatch(f"inconsistent FASTA wrapping for {name}")
                if line_size > first_bases or newline not in (first_newline, b""):
                    raise FastaContentMismatch(f"inconsistent FASTA line geometry for {name}")
            previous = (line_size, newline)
            length += line_size
        offset += physical_size + len(newline)
        mode = None
        line_size = 0
    finish_record()
    if set(entries) != set(expected):
        raise FastaContentMismatch("FASTA contig inventory differs from the release")
    return entries


class VerifiedReference:
    """A pinned, read-only registered release. Use as a context manager.

    read(contig, start, end) uses zero-based half-open coordinates and returns
    uppercase ASCII bases. Empty intervals are valid at any boundary. Each
    request is limited to MAX_SLICE bases. Names and aliases are case-sensitive.
    """

    def __init__(self, release_id: str, fasta: _PinnedFile, index: _PinnedFile,
                 entries: dict[str, FaiEntry], aliases: dict[str, str], hashes: bytes,
                 index_hashes: bytes, reference_id: str, digest: str, assembly: str, index_id: str,
                 contigs: list[dict]):
        self.release_id = release_id
        self.reference_sequence_id = reference_id
        self.manifest_sha256 = digest
        self.assembly = assembly
        self.index_id = index_id
        self._fasta, self._index = fasta, index
        self._entries, self._aliases, self._hashes = entries, aliases, hashes
        self._contigs = {c["name"]: (c["sha256"], tuple(c["aliases"]), c["accession"],
                                    c["mitochondrial"]) for c in contigs}
        self._index_hashes = index_hashes
        self._lock = threading.RLock()
        self._closed = False
        self._invalid = False

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._fasta.close()
                self._index.close()
                self._closed = True

    def _check(self) -> None:
        if self._closed:
            raise SequenceReadError("reference handle is closed")
        if self._invalid:
            raise ResourceChanged("reference handle was invalidated; reopen and verify")
        try:
            self._fasta.check()
            self._index.check()
        except ResourceChanged:
            self._invalid = True
            raise

    def resolve(self, contig: str) -> str:
        with self._lock:
            self._check()
            if not isinstance(contig, str):
                raise UnknownContig("contig must be a registered identifier")
            name = self._aliases.get(contig, contig)
            if name not in self._entries:
                raise UnknownContig(f"unknown contig {contig!r} in {self.release_id}")
            return name

    def length(self, contig: str) -> int:
        return self._entries[self.resolve(contig)].length

    def sequence_context(self, contig: str):
        """Return the sequence identity from the verified release manifest."""
        from .edit import SequenceContext

        name = self.resolve(contig)
        digest, aliases, accession, mitochondrial = self._contigs[name]
        return SequenceContext(self.assembly, self.release_id, self.manifest_sha256, name,
                               digest, self.length(name), aliases, accession, mitochondrial)

    def check_unchanged(self) -> None:
        """Check pinned file metadata and index bytes before publishing results."""
        with self._lock:
            self._check()
            try:
                for _ in _verified_chunks(self._index, self._index_hashes):
                    pass
                self._check()
            except ResourceChanged:
                self._invalid = True
                raise
            except OSError as exc:
                raise SequenceReadError(f"cannot verify FAI: {exc}") from exc

    def read(self, contig: str, start: int, end: int) -> str:
        with self._lock:
            entry = self._entries[self.resolve(contig)]
            if (type(start) is not int or type(end) is not int
                    or not 0 <= start <= end <= entry.length):
                raise InvalidInterval(f"expected 0 <= start <= end <= {entry.length}")
            if end - start > MAX_SLICE:
                raise InvalidInterval(f"requested interval exceeds {MAX_SLICE} bases")
            try:
                # The parsed index is immutable in memory. Recheck its pinned
                # bytes so same-size changes with preserved timestamps also fail.
                for _ in _verified_chunks(self._index, self._index_hashes):
                    pass
            except ResourceChanged:
                self._invalid = True
                raise
            except OSError as exc:
                raise SequenceReadError(f"cannot verify FAI: {exc}") from exc
            if start == end:
                self._check()
                return ""
            first = entry.byte_offset(start)
            stop = entry.byte_offset(end - 1) + 1
            result = bytearray()
            try:
                for block in range(first // BLOCK, (stop - 1) // BLOCK + 1):
                    self._fasta.file.seek(block * BLOCK)
                    chunk = _read_block(self._fasta.file)
                    if hashlib.sha256(chunk).digest() != self._hashes[block * 32:(block + 1) * 32]:
                        self._invalid = True
                        raise ResourceChanged("FASTA block differs from the verified release")
                    lo = max(first - block * BLOCK, 0)
                    hi = min(stop - block * BLOCK, len(chunk))
                    result.extend(chunk[lo:hi].replace(b"\r", b"").replace(b"\n", b""))
                self._check()
            except OSError as exc:
                raise SequenceReadError(f"cannot read FASTA for {entry.name}: {exc}") from exc
            if len(result) != end - start or result.translate(None, _BASES):
                raise SequenceReadError(f"unexpected sequence bytes for {entry.name}")
            return result.upper().decode("ascii")


def open_registered_reference(conn, release_id: str, *, fasta_path: str | Path,
                              index_path: str | Path, index_id: str) -> VerifiedReference:
    """Open files only against an approved, immutable P1-01 database release.

    The caller owns the database connection and transaction. The index ID must
    explicitly identify a registered index resource. Paths are locations only.
    """
    from wes_wgs_schema.repository import read_reference_release_manifest

    row = read_reference_release_manifest(conn, release_id)
    if row is None:
        raise ReferenceNotRegistered(f"no approved reference release {release_id!r}")
    reference_id, text, digest, policy_id = row
    try:
        manifest = parse_manifest(text)
        valid = (canonical_manifest(manifest) == text and manifest_sha256(manifest) == digest
                 and manifest["release_id"] == release_id and bool(policy_id))
    except ManifestError as exc:
        raise ReferenceNotRegistered("registered release manifest is invalid") from exc
    if not valid:
        raise ReferenceNotRegistered("registered release manifest identity is inconsistent")
    resources = {r["id"]: r for r in manifest["resources"]}
    if index_id not in resources or resources[index_id]["kind"] != "index":
        raise InvalidIndex(f"index {index_id!r} is not registered for release {release_id}")
    fasta_resource = next(r for r in resources.values() if r["kind"] == "fasta")
    if resources[index_id]["size"] > MAX_INDEX_BYTES:
        raise InvalidIndex("registered FAI exceeds the supported 16 MiB limit")
    fasta = index = None
    try:
        fasta = _PinnedFile(fasta_path, FastaMissing)
        index = _PinnedFile(index_path, IndexMissing)
        hashes = _verify_file(fasta, fasta_resource, FastaContentMismatch, blocks=True)
        index_hashes = _verify_file(index, resources[index_id], IndexContentMismatch, blocks=True)
        fai_bytes = b"".join(_verified_chunks(index, index_hashes))
        declared = _parse_fai(io.BytesIO(fai_bytes), len(manifest["contigs"]))
        actual = _scan_fasta(_verified_chunks(fasta, hashes), manifest["contigs"])
        if declared != actual:
            raise InvalidIndex("FAI names, lengths, offsets or line geometry do not match the registered FASTA")
        fasta.check()
        index.check()
        aliases = {alias: c["name"] for c in manifest["contigs"] for alias in c["aliases"]}
        return VerifiedReference(release_id, fasta, index, declared, aliases, hashes,
                                 index_hashes, str(reference_id), digest, manifest["assembly"], index_id,
                                 manifest["contigs"])
    except BaseException as exc:
        if fasta is not None:
            fasta.close()
        if index is not None:
            index.close()
        if isinstance(exc, OSError):
            raise SequenceReadError(f"cannot verify reference files: {exc}") from exc
        raise
