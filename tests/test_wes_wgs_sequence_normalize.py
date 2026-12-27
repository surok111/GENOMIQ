"""Independent synthetic sequence fixtures for P2-02."""

import hashlib
import itertools
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wes_wgs_ingest.edit import (
    GenomicEdit, NormalizationOutcome, NormalizationStatus as Status,
    ReasonCode as Reason, SequenceContext, SourceAllele, SourceLocator, StepKind,
)
from wes_wgs_ingest.reference_resources import ResourceChanged, SequenceReadError
from wes_wgs_ingest.sequence_normalize import normalize, verify_equivalence


def sha(text):
    return hashlib.sha256(text.encode("ascii")).hexdigest()


class Reference:
    def __init__(self, bases):
        self.bases = bases
        self.ctx = SequenceContext("GRCh38", "release", sha("manifest"), "chr1",
                                   sha(bases), len(bases))
        self.reads = []
        self.fail_at = None

    def sequence_context(self, contig):
        assert contig == "chr1"
        return self.ctx

    def check_unchanged(self):
        pass

    def read(self, contig, start, end):
        assert contig == "chr1" and 0 <= start <= end <= len(self.bases)
        assert end - start <= 4096
        self.reads.append((start, end))
        if self.fail_at is not None and start < self.fail_at:
            raise SequenceReadError("missing context")
        return self.bases[start:end]

    def edit(self, start, ref, alt):
        return GenomicEdit(self.ctx, start, start + len(ref), ref, alt)

    def run(self, edit, **kwargs):
        return normalize(edit, self.ctx, reader=self, validation_id="validation", **kwargs)


def apply(bases, edit):
    assert bases[edit.start:edit.end] == edit.ref
    return bases[:edit.start] + edit.alt + bases[edit.end:]


class SequenceNormalizationTest(unittest.TestCase):
    def check_case(self, bases, start, ref, alt, expected, haplotype, kinds=None):
        reader = Reference(bases)
        original = reader.edit(start, ref, alt)
        result = reader.run(original)
        self.assertEqual(result.status, Status.NORMALIZED, result.reasons)
        out = result.result_edit
        self.assertEqual((out.start, out.end, out.ref, out.alt), expected)
        self.assertEqual(apply(bases, original), haplotype)
        self.assertEqual(apply(bases, out), haplotype)
        self.assertEqual(result.input_edit, original)
        self.assertEqual((original.start, original.ref, original.alt), (start, ref, alt))
        self.assertEqual(result.reference, reader.ctx)
        self.assertEqual(result.validation_id, "validation")
        self.assertEqual(NormalizationOutcome.from_json(result.to_json()), result)
        self.assertEqual(reader.run(out).result_edit, out)
        self.assertEqual(reader.run(original), result)
        if kinds is not None:
            self.assertEqual([s.kind for s in result.trace], kinds)
        return result

    def test_snv_boundaries(self):
        self.check_case("ACGT", 0, "A", "G", (0, 1, "A", "G"), "GCGT")
        self.check_case("ACGT", 3, "T", "C", (3, 4, "T", "C"), "ACGC")

    def test_trim_suffix_prefix_and_vcf_anchors(self):
        cases = [
            ("ACGT", 0, "ACG", "ATCG", (1, 1, "", "T"), "ATCGT",
             [StepKind.REF_CHECK, StepKind.TRIM_SUFFIX, StepKind.TRIM_PREFIX, StepKind.VERIFY_EQUIVALENCE]),
            ("ACGT", 0, "AC", "ATC", (1, 1, "", "T"), "ATCGT", None),
            ("ACGT", 0, "ACG", "AG", (1, 2, "C", ""), "AGT", None),
            ("ACGT", 0, "AC", "C", (0, 1, "A", ""), "CGT", None),
            ("ACGT", 0, "A", "TA", (0, 0, "", "T"), "TACGT", None),
            ("ACGT", 3, "T", "TA", (4, 4, "", "A"), "ACGTA", None),
        ]
        for case in cases:
            with self.subTest(case=case):
                self.check_case(*case)

    def test_homopolymer_and_tandem_rotations(self):
        cases = [
            ("CAAAAG", 3, "", "A", (1, 1, "", "A"), "CAAAAAG"),
            ("CAAAAG", 3, "A", "", (1, 2, "A", ""), "CAAAG"),
            ("CAAAAG", 1, "A", "", (1, 2, "A", ""), "CAAAG"),
            ("CATATATG", 4, "", "TA", (1, 1, "", "AT"), "CATATATATG"),
            ("CATATATG", 5, "AT", "", (1, 3, "AT", ""), "CATATG"),
            ("CATATATG", 2, "TA", "", (1, 3, "AT", ""), "CATATG"),
            ("AAAA", 4, "", "AA", (0, 0, "", "AA"), "AAAAAA"),
            ("AAAA", 2, "AA", "", (0, 2, "AA", ""), "AA"),
            ("ACGT", 4, "", "CC", (4, 4, "", "CC"), "ACGTCC"),
        ]
        for case in cases:
            with self.subTest(case=case):
                self.check_case(*case)

    def test_conformance_repeat_placements(self):
        self.check_case("CAAAAG", 3, "AA", "A", (1, 2, "A", ""), "CAAAG")
        self.check_case("CAAAAG", 0, "CA", "C", (1, 2, "A", ""), "CAAAG")
        self.check_case("CAAAAG", 2, "A", "AA", (1, 1, "", "A"), "CAAAAAG")
        self.check_case("CAAAAG", 0, "C", "CA", (1, 1, "", "A"), "CAAAAAG")
        self.check_case("CATATATG", 3, "ATA", "A", (1, 3, "AT", ""), "CATATG")

    def test_invalid_contract_and_unsupported(self):
        r = Reference("ACGT")
        for args in ((0, "A", "A"), (0, "", ""), (4, "A", "")):
            with self.assertRaises(ValueError):
                r.edit(*args)
        for edit in (r.edit(0, "AC", "GT"), r.edit(0, "AC", "G")):
            out = r.run(edit)
            self.assertEqual((out.status, out.reasons[0].code), (Status.UNSUPPORTED, Reason.UNSUPPORTED_CLASS))
            self.assertIsNone(out.result_edit)
        r = Reference("C" + "A" * 51)
        self.assertEqual(r.run(r.edit(1, "", "A" * 50)).status, Status.NORMALIZED)
        self.assertEqual(r.run(r.edit(1, "", "A" * 51)).status, Status.UNSUPPORTED)

    def test_reference_mismatch_and_identity(self):
        r = Reference("ACGT")
        edit = r.edit(1, "T", "G")
        out = r.run(edit)
        self.assertEqual((out.status, out.reasons[0].code), (Status.REFERENCE_MISMATCH, Reason.REF_MISMATCH))
        self.assertIsNone(out.result_edit)
        r.ctx = replace(r.ctx, manifest_sha256=sha("other"))
        self.assertEqual(r.run(edit).reasons[0].code, Reason.REFERENCE_CONFLICT)
        self.assertEqual(normalize(edit, r.ctx, reader=r, validation_id="v").reasons[0].code,
                         Reason.REFERENCE_CONFLICT)

    def test_ambiguity_and_missing_context(self):
        for bases, start, ref, alt in (("ANGT", 1, "N", "A"), ("ACGT", 1, "C", "N"),
                                       ("CNAA", 3, "", "A")):
            r = Reference(bases)
            out = r.run(r.edit(start, ref, alt))
            self.assertEqual((out.status, out.reasons[0].code), (Status.UNRESOLVED, Reason.AMBIGUOUS_BASE))
            self.assertIsNone(out.result_edit)
        r = Reference("CAAAAG")
        r.fail_at = 2
        out = r.run(r.edit(4, "A", ""))
        self.assertEqual(out.status, Status.REFERENCE_UNAVAILABLE)
        self.assertIsNone(out.result_edit)
        # A prefetched but unused N must not block a valid stopping base.
        self.check_case("NCAAA", 4, "", "A", (2, 2, "", "A"), "NCAAAA")

    def test_final_ref_and_equivalence_fail_closed(self):
        r = Reference("CATATATG")
        original = r.edit(5, "AT", "")
        self.assertTrue(verify_equivalence(r, original, r.edit(1, "AT", "")))
        self.assertFalse(verify_equivalence(r, original, r.edit(2, "TA", "G")))
        for wrong in (r.edit(1, "AA", ""), r.edit(1, "", "AT")):
            with patch("wes_wgs_ingest.sequence_normalize._shift_left", return_value=wrong):
                out = r.run(original)
            self.assertEqual((out.status, out.reasons[0].code), (Status.FAILED, Reason.INVARIANT_VIOLATION))
            self.assertIsNone(out.result_edit)

    def test_lineage_and_conservative_gates(self):
        r = Reference("CAAAAG")
        edit = r.edit(3, "A", "")
        a = SourceAllele(SourceLocator("artifact", "exec", "record1", "allele1", 1),
                         "GRCh38", "chr1", 4, "A", "A")
        # A VCF deletion uses an anchor.
        a = replace(a, position=3, ref="AA", alt="A")
        edit = a.to_edit(r.ctx)
        b = replace(a, locator=SourceLocator("artifact", "exec", "record2", "allele2", 1))
        first, second = r.run(edit, source=a), r.run(edit, source=b)
        self.assertEqual(first.result_edit, second.result_edit)
        self.assertNotEqual(first.source, second.source)
        self.assertEqual(normalize(edit, r.ctx, reader=r, validation_id=None).reasons[0].code,
                         Reason.MISSING_VALIDATION)
        self.assertEqual(normalize(edit, r.ctx, reader=r, validation_id="").reasons[0].code,
                         Reason.MISSING_VALIDATION)
        mito = replace(r.ctx, mitochondrial=True)
        self.assertEqual(normalize(replace(edit, reference=mito), mito, reader=r,
                                   validation_id="v").status, Status.UNSUPPORTED)

    def test_integrity_failure_and_short_reads(self):
        r = Reference("ACGT")
        with patch.object(r, "check_unchanged", side_effect=ResourceChanged("changed")):
            out = r.run(r.edit(1, "C", "G"))
        self.assertEqual((out.status, out.reasons[0].code), (Status.BLOCKED, Reason.RESOURCE_INTEGRITY))
        with patch.object(r, "read", return_value=""):
            out = r.run(r.edit(1, "C", "G"))
        self.assertEqual((out.status, out.reasons[0].code), (Status.REFERENCE_UNAVAILABLE, Reason.INCOMPLETE_CONTEXT))

    def test_long_repeat_bounded_reads_without_shift_cap(self):
        r = Reference("C" + "A" * 10000 + "G")
        out = r.run(r.edit(9999, "", "AA"))
        self.assertEqual((out.result_edit.start, out.result_edit.alt), (1, "AA"))
        self.assertLessEqual(max(end - start for start, end in r.reads), 4096)
        self.assertLess(len(r.reads), 30)

    def test_exhaustive_short_indels_against_haplotype_oracle(self):
        # Independently enumerate every placement producing the full haplotype.
        for size in range(1, 6):
            for letters in itertools.product("AC", repeat=size):
                bases = "".join(letters)
                reader = Reference(bases)
                for pos in range(size + 1):
                    for inserted in ("A", "C", "AC", "CA", "AA", "CC"):
                        target = bases[:pos] + inserted + bases[pos:]
                        candidates = [(i, target[i:i + len(inserted)])
                                      for i in range(size + 1)
                                      if bases[:i] + target[i:i + len(inserted)] + bases[i:] == target]
                        expected_pos, expected_alt = candidates[0]
                        out = reader.run(reader.edit(pos, "", inserted)).result_edit
                        self.assertEqual((out.start, out.end, out.ref, out.alt),
                                         (expected_pos, expected_pos, "", expected_alt))
                    for length in (1, 2):
                        if pos + length > size:
                            continue
                        target = bases[:pos] + bases[pos + length:]
                        candidates = [i for i in range(size - length + 1)
                                      if bases[:i] + bases[i + length:] == target]
                        expected_pos = candidates[0]
                        out = reader.run(reader.edit(pos, bases[pos:pos + length], "")).result_edit
                        self.assertEqual((out.start, out.end, out.ref, out.alt),
                                         (expected_pos, expected_pos + length,
                                          bases[expected_pos:expected_pos + length], ""))

    def test_verified_fasta_adapter(self):
        from tests.test_wes_wgs_reference_resources import _Registry, fixture_bytes, make_manifest
        from wes_wgs_ingest.reference_resources import open_registered_reference

        fasta, index = fixture_bytes()
        with tempfile.TemporaryDirectory() as directory:
            fa, fai = Path(directory) / "tiny.fa", Path(directory) / "tiny.fa.fai"
            fa.write_bytes(fasta)
            fai.write_bytes(index)
            registry = _Registry(make_manifest(fasta, index))
            with open_registered_reference(registry, "tiny-release", fasta_path=fa,
                                           index_path=fai, index_id="fai") as reader:
                ctx = reader.sequence_context("1")
                self.assertEqual((ctx.contig, ctx.release_id, ctx.sequence_sha256),
                                 ("chr1", "tiny-release", sha("ACGTACGTAA")))
                edit = GenomicEdit(ctx, 1, 2, "C", "G")
                out = normalize(edit, ctx, reader=reader, validation_id="validation")
                self.assertEqual(out.result_edit, edit)
            out = normalize(edit, ctx, reader=reader, validation_id="validation")
            self.assertEqual(out.status, Status.REFERENCE_UNAVAILABLE)


if __name__ == "__main__":
    unittest.main()
