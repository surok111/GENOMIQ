"""Conformance tests for TIM-71 typed annotation domain models."""

import sys
import unittest
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ref_core_schema.annotation_domain import (
    AnnotationCategory, AnnotationItem, AnnotationKind, AnnotationProvenance,
    Applicability, ValueState,
)


class AnnotationDomainTest(unittest.TestCase):
    def item(self, **changes):
        values = dict(
            object_id=uuid4(), category=AnnotationCategory.POPULATION_FREQUENCY,
            kind=AnnotationKind.OBSERVED, applicability=Applicability.APPLICABLE,
            state=ValueState.PRESENT, value={"number": "0.12", "unit": "fraction"},
            provenance=AnnotationProvenance(source_namespace="cohort-x", source_release="r1"),
        )
        values.update(changes)
        return AnnotationItem(**values)

    def test_zero_is_a_numeric_value_not_missing(self):
        item = self.item(state=ValueState.ZERO, value={"number": Decimal("0"), "unit": "fraction"})
        self.assertEqual(item.state, ValueState.ZERO)

    def test_zero_rejects_nonzero_or_boolean(self):
        for number in (1, True, "0"):
            with self.subTest(number=number), self.assertRaises(ValueError):
                self.item(state=ValueState.ZERO, value={"number": number})

    def test_non_present_states_cannot_carry_placeholder_values(self):
        for state in (ValueState.NOT_REPORTED, ValueState.NOT_FOUND, ValueState.NOT_ASSESSED):
            with self.subTest(state=state), self.assertRaises(ValueError):
                self.item(state=state, value={"placeholder": None})

    def test_present_requires_a_typed_payload(self):
        with self.assertRaises(ValueError):
            self.item(value=None)

    def test_error_and_ambiguity_require_reason_codes(self):
        for state in (ValueState.ERROR, ValueState.AMBIGUOUS, ValueState.UNSUPPORTED):
            with self.subTest(state=state), self.assertRaises(ValueError):
                self.item(state=state, value=None)

    def test_binary_floats_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "binary_float"):
            self.item(value={"score": 0.1})

    def test_decimal_payload_must_be_string_encoded(self):
        with self.assertRaisesRegex(ValueError, "decimal_must_be_encoded"):
            self.item(value={"number": Decimal("0.1")})

    def test_taxonomy_and_applicability_are_explicit(self):
        item = self.item(applicability=Applicability.UNRESOLVED)
        self.assertEqual(item.taxonomy_version, "genomiq-annotation-v1")
        self.assertEqual(item.applicability, Applicability.UNRESOLVED)

    def test_source_assertion_is_distinct_from_computed(self):
        item = self.item(kind=AnnotationKind.SOURCE_ASSERTION)
        self.assertNotEqual(item.kind, AnnotationKind.COMPUTED)


if __name__ == "__main__":
    unittest.main()
