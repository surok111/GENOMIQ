"""P2-03 semantic and VCF adapter conformance on synthetic references."""

import json
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tests.test_wes_wgs_sequence_normalize import Reference, apply
from wes_wgs_ingest.edit import (
    Diagnostic, NormalizationOutcome, NormalizationStatus as Status, ReasonCode as Reason,
    SourceAllele, SourceLocator, StepKind, TransformationStep,
)
from wes_wgs_ingest.sequence_normalize import normalize, verify_normalized
from wes_wgs_ingest.vcf_edit import VcfEdit, from_vcf, to_vcf


class SemanticInvariantTest(unittest.TestCase):
    def test_vcf_round_trips_and_coordinates(self):
        cases = [
            ("ACGT", 1, "C", "G", (2, "C", "G")),
            ("ACGT", 0, "", "T", (1, "A", "TA")),
            ("ACGT", 4, "", "A", (4, "T", "TA")),
            ("ACGT", 0, "A", "", (1, "AC", "C")),
            ("ACGT", 2, "G", "", (2, "CG", "C")),
        ]
        for bases, start, ref, alt, expected in cases:
            with self.subTest(expected=expected):
                r = Reference(bases)
                edit = r.edit(start, ref, alt)
                view = to_vcf(edit, reader=r)
                self.assertEqual((view.position, view.ref, view.alt), expected)
                decoded = from_vcf(view, reader=r)
                self.assertEqual(apply(bases, decoded), apply(bases, edit))
                self.assertEqual(r.run(decoded).result_edit, r.run(edit).result_edit)
                self.assertEqual(to_vcf(decoded, reader=r), view)
                self.assertTrue(verify_normalized(r.run(decoded), r))

    def test_reject_invalid_anchors_and_missing_reference(self):
        r = Reference("ACGT")
        for args in ((0, "A", "G"), (1, "", "A"), (1, "A", "A"), (5, "A", "G")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                VcfEdit(r.ctx, *args)
        with self.assertRaises(ValueError):
            to_vcf(r.edit(0, "ACGT", ""), reader=r)
        with self.assertRaises(ValueError):
            from_vcf(VcfEdit(r.ctx, 2, "T", "G"), reader=r)
        with self.assertRaises(ValueError):
            from_vcf(VcfEdit(r.ctx, 2, "C", "G"), reader=None)
        with self.assertRaises(ValueError):
            to_vcf(r.edit(1, "C", "N"), reader=r)
        other = replace(r.ctx, release_id="other")
        with self.assertRaises(ValueError):
            from_vcf(VcfEdit(other, 2, "C", "G"), reader=r)

    def test_leftmost_and_equivalence_are_independent_requirements(self):
        r = Reference("CAAAAG")
        original, shifted = r.edit(4, "A", ""), r.edit(3, "A", "")
        out = r.run(original)
        self.assertTrue(verify_normalized(out, r))
        nonleft = replace(out, result_edit=shifted, trace=(
            TransformationStep(StepKind.SHIFT_LEFT, original, shifted),))
        self.assertFalse(verify_normalized(nonleft, r))
        wrong = r.edit(0, "C", "")
        non_equivalent = replace(out, result_edit=wrong, trace=(
            TransformationStep(StepKind.SHIFT_LEFT, original, wrong),))
        self.assertFalse(verify_normalized(non_equivalent, r))
        self.assertFalse(verify_normalized(out, Reference("GAAAAG")))
        self.assertFalse(verify_normalized(out, None))

    def test_source_siblings_and_deterministic_history(self):
        r = Reference("CAAAAG")
        source = SourceAllele(SourceLocator("artifact", "parser", "record", "allele1", 1),
                              "GRCh38", "chr1", 3, "A", "AA")
        sibling = replace(source, locator=SourceLocator("artifact", "parser", "record", "allele2", 2),
                          alt="T")
        outcomes = [r.run(s.to_edit(r.ctx), source=s) for s in (source, sibling)]
        for s, out in zip((source, sibling), outcomes):
            restored = NormalizationOutcome.from_json(out.to_json())
            self.assertEqual(restored.source, s)
            self.assertEqual(restored.validation_id, "validation")
            self.assertEqual(restored.reference, r.ctx)
            self.assertEqual(restored.to_json(), out.to_json())
            self.assertEqual(r.run(s.to_edit(r.ctx), source=s).trace, out.trace)
            self.assertTrue(verify_normalized(restored, r))
        self.assertNotEqual(outcomes[0].source.locator.alt_index, outcomes[1].source.locator.alt_index)

    def test_non_success_status_and_diagnostics_survive_round_trip(self):
        r = Reference("ACGT")
        for edit in (r.edit(1, "T", "G"), r.edit(1, "C", "N"), r.edit(0, "AC", "GT")):
            out = r.run(edit)
            restored = NormalizationOutcome.from_json(out.to_json())
            self.assertEqual((restored.status, restored.reasons, restored.legacy_link_status),
                             (out.status, out.reasons, out.legacy_link_status))
            self.assertIsNone(restored.result_edit)
            self.assertFalse(verify_normalized(restored, r))
            data = json.loads(out.to_json())
            data["outcome"]["status"] = "NORMALIZED"
            with self.assertRaises(ValueError):
                NormalizationOutcome.from_json(json.dumps(data))
        missing = normalize(r.edit(1, "C", "G"), None, reader=r, validation_id="v")
        self.assertEqual(missing.reasons, (Diagnostic(Reason.REFERENCE_CONFLICT),))
        self.assertEqual(NormalizationOutcome.from_json(missing.to_json()), missing)
        unavailable = normalize(r.edit(1, "C", "G"), r.ctx, reader=None, validation_id="v")
        self.assertEqual(unavailable.status, Status.REFERENCE_UNAVAILABLE)

    def test_legacy_vcf_adapter_agrees_on_representable_repeat(self):
        from wes_wgs_ingest.normalize import left_align

        r = Reference("CAAAAG")
        old = left_align(4, "AA", "A", r.bases)
        out = r.run(from_vcf(VcfEdit(r.ctx, 4, "AA", "A"), reader=r))
        pos, ref, alt = old
        self.assertEqual(r.run(from_vcf(VcfEdit(r.ctx, pos, ref, alt), reader=r)).result_edit,
                         out.result_edit)
