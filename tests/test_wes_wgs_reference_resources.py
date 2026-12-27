"""Synthetic, offline tests for verified FASTA access."""

import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from wes_wgs_ingest import reference_resources as rr
from wes_wgs_ingest.reference_manifest import SCHEMA_VERSION, canonical_manifest, manifest_sha256

FIXTURES = ROOT / "tests" / "fixtures" / "wes_wgs" / "reference"


def fixture_bytes():
    # Keep byte offsets stable even with Git's Windows line-ending conversion.
    return tuple((FIXTURES / name).read_bytes().replace(b"\r\n", b"\n")
                 for name in ("tiny.fa", "tiny.fa.fai"))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def make_manifest(fasta, index, sequences=None):
    if sequences is None:
        sequences = {"chr1": "ACGTACGTAA", "chrM": "TTAA"}
    return {
        "schema_version": SCHEMA_VERSION, "release_id": "tiny-release",
        "assembly": "GRCh38", "species": "NCBITaxon:9606",
        "provider": "synthetic", "source_version": "v1",
        "provenance": {"source": "synthetic fixture", "method": "hand-authored"},
        "resources": [
            {"id": "genome", "kind": "fasta", "size": len(fasta), "sha256": sha(fasta)},
            {"id": "fai", "kind": "index", "size": len(index), "sha256": sha(index)},
        ],
        "contigs": [
            {"name": name, "accession": None, "length": len(bases),
             "checksum_algorithm": "sha256", "sha256": sha(bases.encode()),
             "aliases": ["1"] if name == "chr1" else [], "mitochondrial": name == "chrM"}
            for name, bases in sequences.items()
        ],
    }


class _Result:
    def __init__(self, row):
        self.row = row

    def fetchone(self):
        return self.row


class _Registry:
    """Read-only repository stub; real PostgreSQL integration is tested separately."""
    def __init__(self, manifest):
        self.row = ( "reference-id", canonical_manifest(manifest), manifest_sha256(manifest), "test-policy")

    def execute(self, query, params):
        assert "reference_release_manifest" in query
        return _Result(self.row if self.row and params == ("tiny-release",) else None)


class ReferenceResourcesTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.fa = Path(self.temp.name) / "genome.fa"
        self.fai = Path(self.temp.name) / "genome.fa.fai"
        self.fasta, self.index = fixture_bytes()
        self.configure(self.fasta, self.index)

    def configure(self, fasta, index, sequences=None):
        self.fa.write_bytes(fasta)
        self.fai.write_bytes(index)
        self.manifest = make_manifest(fasta, index, sequences)
        self.registry = _Registry(self.manifest)

    def open(self, release="tiny-release", index_id="fai"):
        return rr.open_registered_reference(self.registry, release, fasta_path=self.fa,
                                            index_path=self.fai, index_id=index_id)

    def test_reads_aliases_boundaries_and_repeat(self):
        with self.open() as ref:
            self.assertEqual(ref.resolve("1"), "chr1")
            self.assertEqual(ref.length("chr1"), 10)
            for name, start, end, expected in (
                ("chr1", 0, 10, "ACGTACGTAA"), ("1", 1, 4, "CGT"),
                ("chr1", 2, 9, "GTACGTA"), ("chr1", 8, 10, "AA"),
                ("chr1", 10, 10, ""), ("chr1", 0, 0, ""),
                ("chrM", 0, 4, "TTAA"), ("1", 1, 4, "CGT"),
            ):
                with self.subTest(name=name, start=start, end=end):
                    self.assertEqual(ref.read(name, start, end), expected)
        with self.assertRaises(rr.SequenceReadError):
            ref.read("chr1", 0, 1)

    def test_invalid_coordinates_and_contigs(self):
        with self.open() as ref:
            for start, end in ((-1, 0), (0, 11), (4, 3), (0, -1), (False, 1), (0, 1.0)):
                with self.subTest(start=start, end=end), self.assertRaises(rr.InvalidInterval):
                    ref.read("chr1", start, end)
            for name in ("missing", "CHR1", None, []):
                with self.subTest(name=name), self.assertRaises(rr.UnknownContig):
                    ref.length(name)

    def test_registration_is_required_and_checked(self):
        with self.assertRaises(rr.ReferenceNotRegistered):
            self.open("absent")
        with self.assertRaises(rr.InvalidIndex):
            self.open(index_id="genome")
        row = self.registry.row
        self.registry.row = (row[0], row[1], "0" * 64, row[3])
        with self.assertRaises(rr.ReferenceNotRegistered):
            self.open()

    def test_missing_files_and_changed_contents(self):
        self.fai.unlink()
        with self.assertRaises(rr.IndexMissing):
            self.open()
        self.fai.write_bytes(self.index + b"x")
        with self.assertRaises(rr.IndexContentMismatch):
            self.open()
        self.fai.write_bytes(self.index)
        self.fa.write_bytes(self.fasta.replace(b"ACGT", b"TCGT", 1))
        with self.assertRaises(rr.FastaContentMismatch):
            self.open()
        self.fa.write_bytes(self.fasta[:-3])
        with self.assertRaises(rr.FastaContentMismatch):
            self.open()
        self.fa.unlink()
        with self.assertRaises(rr.FastaMissing):
            self.open()

    def test_invalid_registered_indexes(self):
        for index in (
            b"not a fai\n", self.index + b"chr1\t10\t6\t4\t5\n",
            self.index.replace(b"chr1\t10", b"chr1\t9"),
            self.index.replace(b"\t6\t4\t5", b"\t6\t0\t5"),
            self.index.replace(b"\t6\t4\t5", b"\t6\t4\t3"),
            self.index.replace(b"\t6\t4\t5", b"\t999\t4\t5"),
            self.index.replace(b"chrM", b"chrZ"),
            self.index.replace(b"\t6\t4\t5", b"\t6\t4\t8"),
            self.index.splitlines(keepends=True)[0],
        ):
            with self.subTest(index=index):
                self.configure(self.fasta, index)
                with self.assertRaises(rr.InvalidIndex):
                    self.open()

    def test_index_from_another_fasta(self):
        other = self.index.replace(b"chr1\t10\t6", b"chr1\t10\t7")
        self.configure(self.fasta, other)
        with self.assertRaisesRegex(rr.InvalidIndex, "do not match"):
            self.open()

    def test_invalid_fasta_even_if_file_digest_matches(self):
        for fasta in (
            self.fasta.replace(b">chrM\nTTAA\n", b""),
            self.fasta + b">chr1\nACGT\n",
            self.fasta.replace(b"ACGT\nACGT", b"ACG\nTACGT"),
            self.fasta.replace(b"ACGT", b"ACGX", 1),
            self.fasta.replace(b"TTAA", b"TTAT"),
        ):
            with self.subTest(fasta=fasta):
                self.configure(fasta, self.index)
                with self.assertRaises(rr.FastaContentMismatch):
                    self.open()

    def test_modified_files_invalidate_open_handle(self):
        for path, data in ((self.fa, self.fasta), (self.fai, self.index)):
            self.configure(self.fasta, self.index)
            with self.subTest(path=path), self.open() as ref:
                path.write_bytes(data + b"x")
                with self.assertRaises(rr.ResourceChanged):
                    ref.read("chr1", 0, 1)
                path.write_bytes(data)
                with self.assertRaises(rr.ResourceChanged):
                    ref.read("chr1", 0, 1)

    def test_replacement_at_same_path(self):
        with self.open() as ref:
            replacement = self.fa.with_suffix(".replacement")
            replacement.write_bytes(self.fasta)
            try:
                os.replace(replacement, self.fa)
            except PermissionError:
                # Windows may deny replacement while the descriptor is open.
                self.assertEqual(ref.read("chr1", 0, 1), "A")
            else:
                with self.assertRaises(rr.ResourceChanged):
                    ref.read("chr1", 0, 1)

    def test_change_during_read_is_rejected(self):
        with self.open() as ref:
            original = ref._fasta.file.read

            def mutate_after_read(size):
                data = original(size)
                self.fa.write_bytes(self.fasta + b"x")
                return data

            with patch.object(ref._fasta.file, "read", side_effect=mutate_after_read):
                with self.assertRaises(rr.ResourceChanged):
                    ref.read("chr1", 0, 1)

    def test_block_hash_detects_change_even_if_stat_check_is_bypassed(self):
        with self.open() as ref:
            self.fa.write_bytes(self.fasta.replace(b"ACGT", b"TCGT", 1))
            with patch.object(rr._PinnedFile, "check", return_value=None):
                with self.assertRaises(rr.ResourceChanged):
                    ref.read("chr1", 0, 1)

    def test_index_hash_detects_change_even_if_stat_check_is_bypassed(self):
        with self.open() as ref:
            self.fai.write_bytes(self.index.replace(b"chr1", b"chr2"))
            with patch.object(rr._PinnedFile, "check", return_value=None):
                with self.assertRaises(rr.ResourceChanged):
                    ref.read("chr1", 0, 0)

    def test_read_only_and_io_failure(self):
        before = (self.fa.read_bytes(), self.fai.read_bytes())
        with self.open() as ref:
            self.assertFalse(ref._fasta.file.writable())
            self.assertFalse(ref._index.file.writable())
            with patch.object(ref._fasta.file, "read", side_effect=OSError("test I/O failure")):
                with self.assertRaisesRegex(rr.SequenceReadError, "test I/O failure"):
                    ref.read("chr1", 0, 1)
        self.assertEqual(before, (self.fa.read_bytes(), self.fai.read_bytes()))

    def test_bounded_io_and_long_unwrapped_line(self):
        bases = "ACGT" * (rr.BLOCK * 5)
        fasta = b">chr1\n" + bases.encode() + b"\n"
        index = f"chr1\t{len(bases)}\t6\t{len(bases)}\t{len(bases)+1}\n".encode()
        self.configure(fasta, index, {"chr1": bases})
        sizes = []
        original = rr._PinnedFile

        class FileSpy:
            def __init__(self, file):
                self.file = file

            def __getattr__(self, key):
                return getattr(self.file, key)

            def read(self, size=-1):
                sizes.append(size)
                return self.file.read(size)

        class PinnedSpy(original):
            def __init__(self, *args):
                super().__init__(*args)
                self.file = FileSpy(self.file)

        with patch.object(rr, "_PinnedFile", PinnedSpy), self.open() as ref:
            self.assertTrue(sizes)
            self.assertTrue(all(0 < size <= rr.BLOCK for size in sizes))
            sizes.clear()
            self.assertEqual(ref.read("chr1", rr.BLOCK - 8, rr.BLOCK + 8),
                             bases[rr.BLOCK - 8:rr.BLOCK + 8])
            self.assertTrue(sizes)
            self.assertTrue(all(0 < size <= rr.BLOCK for size in sizes))
            with self.assertRaises(rr.InvalidInterval):
                ref.read("chr1", 0, rr.MAX_SLICE + 1)

    def test_crlf_and_unterminated_final_line(self):
        fasta = b">chr1\r\nACGT\r\nACGT\r\nAA"
        index = b"chr1\t10\t7\t4\t6\n"
        self.configure(fasta, index, {"chr1": "ACGTACGTAA"})
        with self.open() as ref:
            self.assertEqual(ref.read("1", 3, 10), "TACGTAA")
