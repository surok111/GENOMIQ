from datetime import datetime, timezone
import unittest
from uuid import uuid4

from genomic_domain import (
    BreakendOrientation, CNVRepresentation, ComponentOrderSemantics, GeneRepresentation,
    GenomicInterval, GenomicRegionRepresentation, HaplotypeRepresentation,
    MNVRepresentation, ObjectRepresentation, PhaseStatus, ProteinRepresentation,
    ReferenceContext, RepeatExpansionRepresentation, SequenceEdit, SmallIndelRepresentation,
    SNVRepresentation, SVBreakend, SVEventType, SVRepresentation, TranscriptRepresentation,
)
from ref_core_schema.identity import (
    IdentityStatus, IdentityUnresolved, MatchStatus, canonical_identity,
    canonical_json_bytes, compare_representations, match_candidates,
)

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)
DIGEST = "a" * 64


def _snv(*, digest=DIGEST, assembly_accession="GCF_000001405.40",
         assembly_name="GRCh38", schema_version="1", start0=100):
    edit = SequenceEdit("NC_000001", start0, "A", "G", "11")
    return ObjectRepresentation(
        id=uuid4(), object_id=uuid4(), representation_type="sequence_edit",
        schema_version=schema_version, payload=SNVRepresentation(edit),
        reference_context=ReferenceContext(
            assembly_accession=assembly_accession, assembly_name=assembly_name,
            sequence_accession="NC_000001", sequence_version="11",
            sequence_digest=digest,
        ),
        valid_from=NOW, created_at=NOW,
    )


class CanonicalIdentityTests(unittest.TestCase):
    def test_canonical_json_is_key_order_and_unicode_nfc_stable(self):
        composed = {"label": "caf\u00e9", "nested": {"z": 2, "a": 1}}
        decomposed = {"nested": {"a": 1, "z": 2}, "label": "cafe\u0301"}
        self.assertEqual(canonical_json_bytes(composed), canonical_json_bytes(decomposed))

    def test_canonical_json_rejects_binary_float_and_normalized_key_collision(self):
        with self.assertRaisesRegex(IdentityUnresolved, "binary_float_not_allowed"):
            canonical_json_bytes({"copy_number": 2.0})
        with self.assertRaisesRegex(IdentityUnresolved, "key_collision_after_unicode"):
            canonical_json_bytes({"é": 1, "e\u0301": 2})

    def test_canonical_identity_ignores_registry_uuids_and_display_aliases(self):
        left = canonical_identity(_snv(assembly_name="GRCh38"))
        right = canonical_identity(_snv(assembly_name="hg38"))
        self.assertEqual(left.key, right.key)
        self.assertEqual(left.canonical_bytes, right.canonical_bytes)

    def test_canonical_identity_changes_with_sequence_or_assembly_release(self):
        baseline = canonical_identity(_snv())
        self.assertNotEqual(canonical_identity(_snv(digest="b" * 64)).key, baseline.key)
        self.assertNotEqual(
            canonical_identity(_snv(assembly_accession="GCF_000001405.39")).key,
            baseline.key,
        )

    def test_canonical_identity_changes_with_coordinate_or_schema_version(self):
        baseline = canonical_identity(_snv())
        self.assertNotEqual(canonical_identity(_snv(start0=101)).key, baseline.key)
        self.assertNotEqual(canonical_identity(_snv(schema_version="2")).key, baseline.key)

    def test_pair_comparison_exact_and_different(self):
        left = _snv()
        self.assertEqual(compare_representations(left, _snv()).status, IdentityStatus.EXACT)
        self.assertEqual(
            compare_representations(left, _snv(start0=101)).status,
            IdentityStatus.DIFFERENT,
        )

    def test_unversioned_accession_without_digest_is_unresolved(self):
        rep = ObjectRepresentation(
            id=uuid4(), object_id=uuid4(), representation_type="sequence_edit",
            schema_version="1",
            payload=SNVRepresentation(SequenceEdit("NC_000001", 100, "A", "G")),
            reference_context=ReferenceContext(sequence_accession="NC_000001"),
            valid_from=NOW, created_at=NOW,
        )
        with self.assertRaisesRegex(IdentityUnresolved, "versioned_sequence_identity_required"):
            canonical_identity(rep)

    def test_haplotype_requires_resolved_component_canonical_keys(self):
        component_a = _snv()
        component_b = _snv(start0=101)
        haplotype = ObjectRepresentation(
            id=uuid4(), object_id=uuid4(), representation_type="haplotype",
            schema_version="1",
            payload=HaplotypeRepresentation(
                (component_a.object_id, component_b.object_id), "PHASED"
            ),
            valid_from=NOW, created_at=NOW,
        )
        with self.assertRaisesRegex(IdentityUnresolved, "component_canonical_keys_required"):
            canonical_identity(haplotype)
        components = {component_a.object_id: component_a, component_b.object_id: component_b}
        identity = canonical_identity(haplotype, component_resolver=components.__getitem__)
        self.assertTrue(identity.key.startswith("genomiq:c14n:v1:sha256:"))

    def test_unordered_haplotype_components_are_canonicalized_by_component_bytes(self):
        a, b = _snv(), _snv(start0=101)
        first = ObjectRepresentation(
            id=uuid4(), object_id=uuid4(), representation_type="haplotype", schema_version="1",
            payload=HaplotypeRepresentation((a.object_id, b.object_id), "UNPHASED"),
            valid_from=NOW, created_at=NOW,
        )
        second = ObjectRepresentation(
            id=uuid4(), object_id=uuid4(), representation_type="haplotype", schema_version="1",
            payload=HaplotypeRepresentation((b.object_id, a.object_id), "UNPHASED"),
            valid_from=NOW, created_at=NOW,
        )
        components = {a.object_id: a, b.object_id: b}
        resolver = components.__getitem__
        self.assertEqual(
            canonical_identity(first, component_resolver=resolver).key,
            canonical_identity(second, component_resolver=resolver).key,
        )

    def test_cnv_copy_number_and_method_are_not_locus_identity(self):
        context = ReferenceContext(
            sequence_accession="NC_000001", sequence_version="11", sequence_digest=DIGEST
        )

        def cnv(copy_number, method):
            return ObjectRepresentation(
                id=uuid4(), object_id=uuid4(), representation_type="cnv", schema_version="1",
                payload=CNVRepresentation(
                    GenomicInterval("NC_000001", 10, 20), copy_number, method
                ),
                reference_context=context, valid_from=NOW, created_at=NOW,
            )

        self.assertEqual(
            canonical_identity(cnv(2, "method-a")).key,
            canonical_identity(cnv(3, "method-b")).key,
        )

    def test_candidate_lookup_returns_exact_not_found_and_ambiguous(self):
        query = _snv()
        self.assertEqual(match_candidates(query, ()).status, MatchStatus.NOT_FOUND)
        one = _snv()
        result = match_candidates(query, (one,))
        self.assertEqual(result.status, MatchStatus.EXACT)
        self.assertEqual(result.object_ids, (one.object_id,))
        two = _snv()
        result = match_candidates(query, (one, two))
        self.assertEqual(result.status, MatchStatus.AMBIGUOUS)
        self.assertEqual(set(result.object_ids), {one.object_id, two.object_id})

    def test_candidate_lookup_does_not_infer_cross_reference_equivalence(self):
        self.assertEqual(
            match_candidates(_snv(), (_snv(digest="b" * 64),)).status,
            MatchStatus.NOT_FOUND,
        )


    def test_every_typed_payload_has_deterministic_canonical_identity(self):
        context = ReferenceContext(
            assembly_accession="GCF_000001405.40",
            sequence_accession="NC_000001",
            sequence_version="11",
            sequence_digest=DIGEST,
        )
        interval = GenomicInterval("NC_000001", 10, 30)
        edit = SequenceEdit("NC_000001", 10, "AC", "GT", "11")
        component = _snv(start0=10)
        component_map = {component.object_id: component}
        fixtures = (
            (SNVRepresentation(SequenceEdit("NC_000001", 10, "A", "G", "11")), "sequence_edit", "SNV", context, None),
            (SmallIndelRepresentation(SequenceEdit("NC_000001", 10, "A", "AT", "11")), "sequence_edit", "SMALL_INDEL", context, None),
            (MNVRepresentation(edit), "sequence_edit", "MNV", context, None),
            (SVRepresentation(SVEventType.DELETION, (
                SVBreakend("NC_000001", 10, BreakendOrientation.FORWARD),
                SVBreakend("NC_000001", 30, BreakendOrientation.REVERSE),
            ), interval), "sv", "SV", context, None),
            (CNVRepresentation(interval, 3, "array"), "cnv", "CNV", context, None),
            (RepeatExpansionRepresentation(interval, "CAG", "repeat_units"), "repeat_expansion", "REPEAT_EXPANSION", context, None),
            (HaplotypeRepresentation((component.object_id,), PhaseStatus.PHASED, ComponentOrderSemantics.UNORDERED), "haplotype", "HAPLOTYPE", None, component_map.__getitem__),
            (GeneRepresentation("HGNC:5", "A1BG"), "gene", "GENE", None, None),
            (GenomicRegionRepresentation(interval, "regulatory"), "genomic_region", "GENOMIC_REGION", context, None),
            (TranscriptRepresentation("NM_000001", "2", uuid4()), "transcript", "TRANSCRIPT", None, None),
            (ProteinRepresentation("NP_000001", "3", transcript_object_id=uuid4()), "protein", "PROTEIN", None, None),
        )
        self.assertEqual(len(fixtures), 11)
        for payload, representation_type, expected_type, ref_context, resolver in fixtures:
            with self.subTest(object_type=expected_type):
                rep = ObjectRepresentation(
                    id=uuid4(), object_id=uuid4(), representation_type=representation_type,
                    schema_version="1", payload=payload, reference_context=ref_context,
                    valid_from=NOW, created_at=NOW,
                )
                identity = canonical_identity(rep, component_resolver=resolver)
                repeated = canonical_identity(rep, component_resolver=resolver)
                self.assertEqual(rep.object_type.value, expected_type)
                self.assertEqual(identity.key, repeated.key)
                self.assertEqual(identity.canonical_bytes, repeated.canonical_bytes)
                self.assertTrue(identity.key.startswith("genomiq:c14n:v1:sha256:"))

    def test_typed_payload_semantics_and_boundary_values_are_explicit(self):
        context = ReferenceContext(
            sequence_accession="NC_000001", sequence_version="11", sequence_digest=DIGEST
        )
        def make(payload, kind="sequence_edit", ref_context=context):
            return ObjectRepresentation(
                id=uuid4(), object_id=uuid4(), representation_type=kind,
                schema_version="1", payload=payload, reference_context=ref_context,
                valid_from=NOW, created_at=NOW,
            )
        # Zero-based origin and the largest supported integer remain exact integers.
        first = make(SNVRepresentation(SequenceEdit("NC_000001", 0, "A", "G", "11")))
        far = make(SNVRepresentation(SequenceEdit("NC_000001", 2**63 - 1, "A", "G", "11")))
        self.assertNotEqual(canonical_identity(first).key, canonical_identity(far).key)
        # Case and Unicode normalization are deterministic for textual payload fields.
        gene_a = make(GeneRepresentation("HGNC:5", "CAF\u00c9"), "gene", None)
        gene_b = make(GeneRepresentation("HGNC:5", "CAFE\u0301"), "gene", None)
        self.assertEqual(canonical_identity(gene_a).key, canonical_identity(gene_b).key)
        # Empty/unknown SV interval is represented distinctly from a concrete interval.
        bnd = SVRepresentation(SVEventType.BREAKEND, (
            SVBreakend("NC_000001", 0, BreakendOrientation.UNKNOWN, 0, 0),
        ))
        sv = make(bnd, "sv")
        self.assertNotEqual(canonical_identity(sv).key, canonical_identity(
            make(SVRepresentation(SVEventType.OTHER, interval=GenomicInterval("NC_000001", 0, 1)), "sv")
        ).key)

    def test_haplotype_order_semantics_are_respected_and_phase_set_is_not_identity(self):
        a, b = _snv(start0=100), _snv(start0=101)
        components = {a.object_id: a, b.object_id: b}
        resolver = components.__getitem__
        def hap(ids, order, phase_set=None):
            return ObjectRepresentation(
                id=uuid4(), object_id=uuid4(), representation_type="haplotype",
                schema_version="1",
                payload=HaplotypeRepresentation(ids, PhaseStatus.PHASED, order, phase_set),
                valid_from=NOW, created_at=NOW,
            )
        unordered_ab = hap((a.object_id, b.object_id), ComponentOrderSemantics.UNORDERED, "set-1")
        unordered_ba = hap((b.object_id, a.object_id), ComponentOrderSemantics.UNORDERED, "set-2")
        self.assertEqual(
            canonical_identity(unordered_ab, component_resolver=resolver).key,
            canonical_identity(unordered_ba, component_resolver=resolver).key,
        )
        ordered_ab = hap((a.object_id, b.object_id), ComponentOrderSemantics.SOURCE_ORDERED)
        ordered_ba = hap((b.object_id, a.object_id), ComponentOrderSemantics.SOURCE_ORDERED)
        self.assertNotEqual(
            canonical_identity(ordered_ab, component_resolver=resolver).key,
            canonical_identity(ordered_ba, component_resolver=resolver).key,
        )

    def test_coordinate_context_and_sv_breakend_uncertainty_change_identity(self):
        context = ReferenceContext(
            sequence_accession="NC_000001", sequence_version="11", sequence_digest=DIGEST
        )
        def sv(uncertainty):
            breakend = SVBreakend(
                "NC_000001", 10, BreakendOrientation.FORWARD,
                uncertainty[0], uncertainty[1],
            )
            return ObjectRepresentation(
                id=uuid4(), object_id=uuid4(), representation_type="sv", schema_version="1",
                payload=SVRepresentation(SVEventType.BREAKEND, (breakend,)),
                reference_context=context, valid_from=NOW, created_at=NOW,
            )
        self.assertNotEqual(canonical_identity(sv((9, 11))).key, canonical_identity(sv((8, 12))).key)

    def test_canonical_json_rejects_non_string_keys_nested_floats_and_unsupported_values(self):
        cases = (
            ({1: "not-a-string-key"}, "canonical_object_keys_must_be_strings"),
            ({"nested": [1, 1.5]}, "binary_float_not_allowed"),
            ({"nested": object()}, "unsupported_canonical_json_value"),
        )
        for value, reason in cases:
            with self.subTest(reason=reason):
                with self.assertRaisesRegex(IdentityUnresolved, reason):
                    canonical_json_bytes(value)

    def test_canonical_json_preserves_boolean_integer_and_null_distinctions(self):
        self.assertNotEqual(canonical_json_bytes({"v": True}), canonical_json_bytes({"v": 1}))
        self.assertNotEqual(canonical_json_bytes({"v": None}), canonical_json_bytes({"v": 0}))
        self.assertEqual(canonical_json_bytes({"v": -1}), b'{"v":-1}\\n')


if __name__ == "__main__":
    unittest.main()
