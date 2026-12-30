"""Conformance tests for the typed genomic object domain contract."""
from dataclasses import FrozenInstanceError
import json
from pathlib import Path
from datetime import datetime, timezone
import unittest
from uuid import uuid4

from genomic_domain import (
    ANNOTATION_APPLICABILITY,
    Applicability,
    BreakendOrientation,
    CapabilityStatus,
    CNVRepresentation,
    DomainValidationError,
    GeneRepresentation,
    GenomicInterval,
    GenomicObject,
    GenomicRegionRepresentation,
    HaplotypeRepresentation,
    MNVRepresentation,
    ObjectRepresentation,
    ObjectState,
    ObjectType,
    ObjectRelationship,
    ProteinRepresentation,
    ReferenceContext,
    RelationshipType,
    RepeatExpansionRepresentation,
    SequenceEdit,
    SmallIndelRepresentation,
    SNVRepresentation,
    SVBreakend,
    SVEventType,
    SVRepresentation,
    TranscriptRepresentation,
    capability_status,
    relationship_allowed,
)


NOW = datetime(2026, 12, 31, tzinfo=timezone.utc)
REF = ReferenceContext(
    assembly_accession="GCF_000001405.40",
    assembly_name="GRCh38",
    sequence_accession="NC_000001.11",
    sequence_version="11",
)
SEQ = "NC_000001.11"


def representation(object_id, payload, reference_context=REF):
    return ObjectRepresentation(
        id=uuid4(), object_id=object_id, representation_type="test",
        schema_version="1", payload=payload, reference_context=reference_context,
        valid_from=NOW, created_at=NOW,
    )


class GenomicDomainTest(unittest.TestCase):
    def test_fixture_catalog_covers_every_declared_object_type(self):
        path = Path(__file__).parent / "fixtures" / "genomic_domain" / "representations.json"
        fixture = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(set(fixture["valid_payload_examples"]), {kind.value for kind in ObjectType})
        self.assertEqual(fixture["schema_version"], "1")
        self.assertTrue(fixture["invalid_examples"])

    def test_each_object_type_has_a_distinct_typed_payload(self):
        gene_id, transcript_id, component_id = uuid4(), uuid4(), uuid4()
        payloads = {
            ObjectType.SNV: SNVRepresentation(SequenceEdit(SEQ, 10, "A", "G")),
            ObjectType.SMALL_INDEL: SmallIndelRepresentation(SequenceEdit(SEQ, 10, "A", "AT")),
            ObjectType.MNV: MNVRepresentation(SequenceEdit(SEQ, 10, "AC", "GT")),
            ObjectType.SV: SVRepresentation(
                SVEventType.DELETION,
                (SVBreakend(SEQ, 10, BreakendOrientation.FORWARD),
                 SVBreakend(SEQ, 20, BreakendOrientation.REVERSE)),
            ),
            ObjectType.CNV: CNVRepresentation(GenomicInterval(SEQ, 10, 20), 2.5, "read_depth"),
            ObjectType.REPEAT_EXPANSION: RepeatExpansionRepresentation(
                GenomicInterval(SEQ, 10, 20), "CAG", "repeat_units"
            ),
            ObjectType.HAPLOTYPE: HaplotypeRepresentation((component_id,), "PHASED"),
            ObjectType.GENE: GeneRepresentation("HGNC:1100", "BRCA1"),
            ObjectType.GENOMIC_REGION: GenomicRegionRepresentation(
                GenomicInterval(SEQ, 10, 20), "enhancer"
            ),
            ObjectType.TRANSCRIPT: TranscriptRepresentation("NM_007294", "4", gene_id),
            ObjectType.PROTEIN: ProteinRepresentation("NP_009225", "3", transcript_id),
        }
        self.assertEqual(set(payloads), set(ObjectType))
        for kind, payload in payloads.items():
            context = None if kind in {
                ObjectType.GENE, ObjectType.TRANSCRIPT, ObjectType.PROTEIN, ObjectType.HAPLOTYPE
            } else REF
            rep = representation(uuid4(), payload, context)
            self.assertEqual(rep.object_type, kind)
            obj = GenomicObject(rep.object_id, kind, (rep,))
            self.assertEqual(obj.representations[0].object_type, kind)

    def test_object_and_representation_type_mismatch_rejected(self):
        oid = uuid4()
        rep = representation(oid, SNVRepresentation(SequenceEdit(SEQ, 2, "C", "T")))
        with self.assertRaisesRegex(DomainValidationError, "object_type_payload_mismatch"):
            GenomicObject(oid, ObjectType.MNV, (rep,))
        with self.assertRaisesRegex(DomainValidationError, "representation_object_id_mismatch"):
            GenomicObject(uuid4(), ObjectType.SNV, (rep,))

    def test_sequence_edit_and_small_variant_constraints(self):
        with self.assertRaisesRegex(DomainValidationError, "empty_edit"):
            SequenceEdit(SEQ, 0, "", "")
        with self.assertRaisesRegex(DomainValidationError, "invalid_nucleotide_alphabet"):
            SequenceEdit(SEQ, 0, "A", "<DEL>")
        with self.assertRaisesRegex(DomainValidationError, "snv_requires_single_base"):
            SNVRepresentation(SequenceEdit(SEQ, 0, "AC", "GT"))
        with self.assertRaisesRegex(DomainValidationError, "mnv_requires_equal_length"):
            MNVRepresentation(SequenceEdit(SEQ, 0, "AC", "G"))
        with self.assertRaisesRegex(DomainValidationError, "small_indel_requires_length_change"):
            SmallIndelRepresentation(SequenceEdit(SEQ, 0, "AC", "GT"))
        with self.assertRaisesRegex(DomainValidationError, "mnv_must_change"):
            MNVRepresentation(SequenceEdit(SEQ, 0, "AC", "AC"))

    def test_reference_context_is_mandatory_for_coordinate_payloads(self):
        with self.assertRaisesRegex(DomainValidationError, "reference_context_required"):
            representation(uuid4(), SNVRepresentation(SequenceEdit(SEQ, 1, "A", "G")), None)
        with self.assertRaisesRegex(DomainValidationError, "reference_sequence_identity_required"):
            ReferenceContext(assembly_name="GRCh38")
        with self.assertRaisesRegex(DomainValidationError, "sequence_digest_must_be_lowercase_sha256"):
            ReferenceContext(sequence_digest="A" * 64)

    def test_interval_and_breakend_bounds(self):
        with self.assertRaisesRegex(DomainValidationError, "interval_must_be_nonempty"):
            GenomicInterval(SEQ, 10, 10)
        with self.assertRaisesRegex(DomainValidationError, "uncertainty_bounds_must_be_paired"):
            SVBreakend(SEQ, 10, BreakendOrientation.UNKNOWN, 9, None)
        with self.assertRaisesRegex(DomainValidationError, "breakend_outside_uncertainty_interval"):
            SVBreakend(SEQ, 10, BreakendOrientation.UNKNOWN, 1, 9)

    def test_relationship_constraints_are_directional(self):
        gene, transcript = uuid4(), uuid4()
        rel = ObjectRelationship(
            uuid4(), transcript, RelationshipType.TRANSCRIPT_OF, gene,
            ObjectType.TRANSCRIPT, ObjectType.GENE, NOW,
        )
        self.assertEqual(rel.predicate, RelationshipType.TRANSCRIPT_OF)
        self.assertTrue(relationship_allowed(
            RelationshipType.TRANSCRIPT_OF, ObjectType.TRANSCRIPT, ObjectType.GENE
        ))
        self.assertFalse(relationship_allowed(
            RelationshipType.TRANSCRIPT_OF, ObjectType.GENE, ObjectType.TRANSCRIPT
        ))
        with self.assertRaisesRegex(DomainValidationError, "relationship_type_pair_not_allowed"):
            ObjectRelationship(
                uuid4(), gene, RelationshipType.TRANSCRIPT_OF, transcript,
                ObjectType.GENE, ObjectType.TRANSCRIPT, NOW,
            )
        with self.assertRaisesRegex(DomainValidationError, "self_relationship"):
            ObjectRelationship(
                uuid4(), gene, RelationshipType.LOCATED_IN, gene,
                ObjectType.GENE, ObjectType.GENOMIC_REGION, NOW,
            )

    def test_haplotype_and_protein_require_explicit_references(self):
        with self.assertRaisesRegex(DomainValidationError, "haplotype_requires_components"):
            HaplotypeRepresentation((), "UNPHASED")
        with self.assertRaisesRegex(DomainValidationError, "duplicate_haplotype_component"):
            HaplotypeRepresentation((uuid4(),) * 2, "PHASED")
        with self.assertRaisesRegex(DomainValidationError, "protein_parent_reference_required"):
            ProteinRepresentation("NP_1", "1")

    def test_applicability_is_complete_and_distinct_from_presence(self):
        self.assertTrue(ANNOTATION_APPLICABILITY)
        for category, values in ANNOTATION_APPLICABILITY.items():
            self.assertEqual(set(values), set(ObjectType), category)
        self.assertEqual(
            ANNOTATION_APPLICABILITY["population_frequency"][ObjectType.GENE],
            Applicability.NOT_APPLICABLE,
        )
        self.assertEqual(
            ANNOTATION_APPLICABILITY["source_assertion"][ObjectType.SNV],
            Applicability.CONDITIONAL,
        )

    def test_capability_status_is_not_object_type(self):
        statuses = capability_status()
        self.assertEqual(set(statuses), set(ObjectType))
        self.assertEqual(statuses[ObjectType.SNV], CapabilityStatus.SUPPORTED)
        self.assertEqual(statuses[ObjectType.MNV], CapabilityStatus.MODEL_ONLY)
        self.assertEqual(statuses[ObjectType.SV], CapabilityStatus.PLANNED)

    def test_representation_history_is_append_only_and_bounded_to_object(self):
        oid = uuid4()
        first = representation(oid, SNVRepresentation(SequenceEdit(SEQ, 1, "A", "G")))
        second = ObjectRepresentation(
            id=uuid4(), object_id=oid, representation_type="test", schema_version="2",
            payload=SNVRepresentation(SequenceEdit(SEQ, 1, "A", "G")),
            reference_context=REF, valid_from=NOW, created_at=NOW,
            supersedes_representation_id=first.id,
        )
        obj = GenomicObject(oid, ObjectType.SNV, (first, second), ObjectState.ACTIVE, NOW)
        self.assertEqual(len(obj.representations), 2)
        with self.assertRaisesRegex(DomainValidationError, "superseded_representation_not_in_object"):
            GenomicObject(oid, ObjectType.SNV, (second,))
        with self.assertRaises(FrozenInstanceError):
            first.schema_version = "changed"


    def test_reference_context_must_match_payload_sequence(self):
        payload = SNVRepresentation(SequenceEdit(SEQ, 1, "A", "G"))
        wrong = ReferenceContext(sequence_accession="NC_000002.12")
        with self.assertRaisesRegex(DomainValidationError, "reference_context_sequence_mismatch"):
            representation(uuid4(), payload, wrong)

    def test_cnv_copy_number_must_be_finite(self):
        interval = GenomicInterval(SEQ, 10, 20)
        for value in (float("nan"), float("inf"), float("-inf"), -1.0, True):
            with self.subTest(value=value):
                with self.assertRaisesRegex(DomainValidationError, "copy_number_must_be_nonnegative_number"):
                    CNVRepresentation(interval, value, "read_depth")

    def test_sv_breakend_cardinality_is_event_specific(self):
        first = SVBreakend(SEQ, 10, BreakendOrientation.FORWARD)
        with self.assertRaisesRegex(DomainValidationError, "sv_breakend_cardinality_invalid"):
            SVRepresentation(SVEventType.DELETION, (first,))
        with self.assertRaisesRegex(DomainValidationError, "sv_breakend_cardinality_invalid"):
            SVRepresentation(SVEventType.BREAKEND, (first, first))
        self.assertEqual(
            len(SVRepresentation(SVEventType.INSERTION, (first,)).breakends), 1
        )

    def test_haplotype_phase_and_order_are_explicit(self):
        phased = HaplotypeRepresentation((uuid4(),), "PARTIALLY_PHASED", "UNORDERED", "phase-set-1")
        self.assertEqual(phased.phase_status.value, "PARTIALLY_PHASED")
        self.assertEqual(phased.component_order_semantics.value, "UNORDERED")
        with self.assertRaisesRegex(DomainValidationError, "invalid_haplotype_phase_status"):
            HaplotypeRepresentation((uuid4(),), "MAYBE")

    def test_member_of_is_reserved_until_group_object_exists(self):
        with self.assertRaisesRegex(DomainValidationError, "relationship_type_pair_not_allowed"):
            ObjectRelationship(
                uuid4(), uuid4(), RelationshipType.MEMBER_OF, uuid4(),
                ObjectType.GENE, ObjectType.HAPLOTYPE, NOW,
            )


if __name__ == "__main__":
    unittest.main()
