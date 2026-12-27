"""Pure P2-01 contract tests. No database or reference files are used."""

import hashlib
import json
import os
import subprocess
import sys
import unittest
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wes_wgs_ingest.edit import (
    Diagnostic, GenomicEdit, NormalizationOutcome, NormalizationStatus as Status,
    ReasonCode as Reason, SequenceContext, SourceAllele, SourceLocator,
    StepKind, TransformationStep,
)


def digest(text):
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def context():
    return SequenceContext("GRCh38", "release-1", digest("manifest"), "chr1",
                           digest("ACGT"), 4, ("1",), "NC_1.1")


def source(**changes):
    base = SourceAllele(SourceLocator("artifact", "execution", "record", "allele", 2),
                        "GRCh38", "1", 2, "c", "g")
    return replace(base, **changes)


def success(edit, **changes):
    values = dict(status=Status.NORMALIZED, profile="GN-edit/1", algorithm_version="algorithm/1",
                  reference=edit.reference, input_edit=edit, result_edit=edit, validation_id="validation")
    values.update(changes)
    return NormalizationOutcome(**values)


class EditContractTest(unittest.TestCase):
    def setUp(self):
        self.ctx = context()

    def test_snv_insertion_deletion(self):
        for start, end, ref, alt in ((1, 2, "C", "G"), (2, 2, "", "AA"), (1, 3, "CG", "")):
            with self.subTest(ref=ref, alt=alt):
                edit = GenomicEdit(self.ctx, start, end, ref, alt)
                self.assertEqual(edit.ref, ref)
                self.assertEqual(edit.alt, alt)

    def test_coordinate_boundaries_and_lengths(self):
        GenomicEdit(self.ctx, 0, 1, "A", "T")
        GenomicEdit(self.ctx, 4, 4, "", "A")
        for args in ((-1, 0, "A", "T"), (3, 5, "TA", "A"), (2, 1, "", "A"),
                     (0, 2, "A", "T"), (True, 2, "A", "T")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                GenomicEdit(self.ctx, *args)

    def test_noop_alphabet_and_empty_states(self):
        for ref, alt in (("A", "A"), ("", ""), ("A", "X"), ("A", "g"), ("A", "-")):
            with self.subTest(ref=ref, alt=alt), self.assertRaises(ValueError):
                GenomicEdit(self.ctx, 0, len(ref), ref, alt)
        # N is representable as literal evidence, never a wildcard.
        self.assertEqual(GenomicEdit(self.ctx, 0, 1, "N", "A").ref, "N")

    def test_explicit_context_and_no_inferred_build(self):
        for changes in ({"assembly": None}, {"assembly": "unknown"}, {"release_id": ""},
                        {"sequence_sha256": "abc"}, {"manifest_sha256": "A" * 64},
                        {"aliases": ["1"]}, {"aliases": ("chr1",)}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                replace(self.ctx, **changes)
        with self.assertRaises(ValueError):
            source(declared_build=None).to_edit(self.ctx)
        with self.assertRaises(ValueError):
            source(declared_build="GRCh37").to_edit(self.ctx)

    def test_vcf_conversion_is_explicit_and_preserves_source(self):
        original = source()
        edit = original.to_edit(self.ctx)
        self.assertEqual((edit.start, edit.end, edit.ref, edit.alt), (1, 2, "C", "G"))
        self.assertEqual((original.contig, original.position, original.ref, original.alt), ("1", 2, "c", "g"))
        self.assertEqual(original.locator.alt_index, 2)
        with self.assertRaises(ValueError):
            source(contig="CHR1").to_edit(self.ctx)
        with self.assertRaises(ValueError):
            source(position=0).to_edit(self.ctx)

    def test_padded_vcf_is_not_normalized(self):
        edit = source(position=1, ref="AC", alt="A").to_edit(self.ctx)
        self.assertEqual((edit.start, edit.end, edit.ref, edit.alt), (0, 2, "AC", "A"))

    def test_unsupported_source_tokens_are_retained(self):
        for alt in ("<DEL>", "A]chr2:3]", "*", "."):
            raw = source(alt=alt)
            self.assertEqual(raw.alt, alt)
            with self.assertRaises(ValueError):
                raw.to_edit(self.ctx)

    def test_immutable_equality_and_hash(self):
        edit = source().to_edit(self.ctx)
        self.assertEqual(edit, source().to_edit(context()))
        self.assertEqual(hash(edit), hash(source().to_edit(context())))
        with self.assertRaises(FrozenInstanceError):
            edit.start = 3
        with self.assertRaises(FrozenInstanceError):
            self.ctx.contig = "1"
        self.assertNotEqual(edit, replace(edit, reference=replace(self.ctx, release_id="release-2")))

    def test_edit_hash_is_stable_across_hash_seeds(self):
        script = (
            "from wes_wgs_ingest.edit import SequenceContext, GenomicEdit;"
            "c=SequenceContext('GRCh38','release','a'*64,'chr1','b'*64,4);"
            "print(hash(GenomicEdit(c,0,1,'A','T')))"
        )
        values = []
        for seed in ("1", "42"):
            env = dict(os.environ, PYTHONHASHSEED=seed, PYTHONPATH=str(Path(__file__).resolve().parents[1] / "src"))
            values.append(subprocess.check_output([sys.executable, "-c", script], env=env, text=True).strip())
        self.assertEqual(values[0], values[1])

    def test_locator_preserves_individual_alt_identity(self):
        one = source()
        two = replace(one, locator=replace(one.locator, allele_id="allele-2", alt_index=3))
        self.assertNotEqual(one, two)
        self.assertEqual(one.locator.record_id, two.locator.record_id)
        with self.assertRaises(ValueError):
            replace(one.locator, alt_index=0)


class OutcomeContractTest(unittest.TestCase):
    def setUp(self):
        self.ctx = context()
        self.edit = source().to_edit(self.ctx)

    def test_success_requires_result_and_validation(self):
        for changes in ({"result_edit": None}, {"validation_id": None}, {"reference": None},
                        {"input_edit": None}, {"reference": replace(self.ctx, release_id="other")}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                success(self.edit, **changes)

    def test_non_success_preserves_input_and_has_no_result(self):
        for status in Status:
            if status in (Status.NORMALIZED, Status.NORMALIZED_WITH_WARNINGS):
                continue
            with self.subTest(status=status):
                outcome = NormalizationOutcome(status, "GN-edit/1", "algorithm/1", self.ctx,
                                              self.edit, reasons=(Diagnostic(Reason.RECORD_GATE),))
                self.assertEqual(outcome.input_edit, self.edit)
                self.assertIsNone(outcome.result_edit)
                with self.assertRaises(ValueError):
                    replace(outcome, result_edit=self.edit)
                with self.assertRaises(ValueError):
                    replace(outcome, reasons=())

    def test_status_mapping_keeps_not_assessed_distinct(self):
        expected = {Status.REFERENCE_UNAVAILABLE: "NOT_ASSESSED", Status.UNRESOLVED: "NOT_ASSESSED",
                    Status.REFERENCE_MISMATCH: "FAILED", Status.BLOCKED: "BLOCKED",
                    Status.UNSUPPORTED: "BLOCKED", Status.INVALID: "BLOCKED", Status.FAILED: "FAILED"}
        for status, link in expected.items():
            outcome = NormalizationOutcome(status, "GN-edit/1", "algorithm/1", self.ctx, self.edit,
                                           reasons=(Diagnostic(Reason.INVARIANT_VIOLATION),))
            self.assertEqual(outcome.legacy_link_status, link)
        self.assertEqual(success(self.edit).legacy_link_status, "SUCCEEDED")

    def test_ambiguous_and_mitochondrial_success_rejected(self):
        ambiguous = GenomicEdit(self.ctx, 0, 1, "N", "A")
        with self.assertRaises(ValueError):
            success(ambiguous)
        mito = replace(self.ctx, mitochondrial=True)
        with self.assertRaises(ValueError):
            success(replace(self.edit, reference=mito))

    def test_success_shape_and_warning_invariants(self):
        complex_edit = GenomicEdit(self.ctx, 0, 2, "AC", "GT")
        with self.assertRaises(ValueError):
            success(complex_edit)
        with self.assertRaises(ValueError):
            success(self.edit, reasons=(Diagnostic(Reason.ANNOTATION_UNPROJECTED),))
        warning = success(self.edit, status=Status.NORMALIZED_WITH_WARNINGS,
                          reasons=(Diagnostic(Reason.ANNOTATION_UNPROJECTED),))
        self.assertEqual(warning.legacy_link_status, "SUCCEEDED")
        with self.assertRaises(ValueError):
            replace(warning, reasons=(Diagnostic(Reason.REF_MISMATCH),))

    def test_source_and_reference_provenance(self):
        outcome = success(self.edit, source=source())
        self.assertEqual(outcome.source.locator.alt_index, 2)
        self.assertEqual(outcome.reference.sequence_sha256, digest("ACGT"))
        self.assertEqual(outcome.validation_id, "validation")
        with self.assertRaises(ValueError):
            replace(outcome, source=source(alt="T"))
        raw = source(alt="<DEL>")
        unsupported = NormalizationOutcome(Status.UNSUPPORTED, "GN-edit/1", "algorithm/1",
                                           None, None, source=raw,
                                           reasons=(Diagnostic(Reason.UNSUPPORTED_CLASS),))
        self.assertEqual(unsupported.source.alt, "<DEL>")

    def test_trace_distinguishes_input_and_result(self):
        before = GenomicEdit(self.ctx, 0, 2, "AC", "A")
        after = GenomicEdit(self.ctx, 1, 2, "C", "")
        step = TransformationStep(StepKind.TRIM_PREFIX, before, after)
        outcome = success(before, result_edit=after, trace=(step,))
        self.assertNotEqual(outcome.input_edit, outcome.result_edit)
        with self.assertRaises(ValueError):
            replace(outcome, trace=())
        with self.assertRaises(ValueError):
            replace(outcome, trace=(TransformationStep(StepKind.SHIFT_LEFT, after, before),))

    def test_deterministic_json_round_trip(self):
        outcome = success(self.edit, source=source())
        encoded = outcome.to_json()
        self.assertEqual(encoded, outcome.to_json())
        self.assertTrue(encoded.endswith("\n"))
        self.assertEqual(NormalizationOutcome.from_json(encoded), outcome)
        self.assertEqual(NormalizationOutcome.from_json(encoded).to_json(), encoded)
        self.assertIn('"trace":[]', encoded)
        self.assertIn('"schema_version":"genomiq-normalization-outcome/1"', encoded)

    def test_json_rejects_unknown_versions_and_duplicate_keys(self):
        encoded = json.loads(success(self.edit).to_json())
        encoded["schema_version"] = "future"
        with self.assertRaises(ValueError):
            NormalizationOutcome.from_json(json.dumps(encoded))
        with self.assertRaises(ValueError):
            NormalizationOutcome.from_json('{"schema_version":"x","schema_version":"y"}')
        with self.assertRaises(ValueError):
            Diagnostic("REF_MISMATCH")
