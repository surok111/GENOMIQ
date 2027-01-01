"""Relationship graph invariants for the genomic object domain."""
import unittest
from datetime import datetime, timezone
from uuid import uuid4

from genomic_domain import (
    DomainValidationError,
    GeneRepresentation,
    GenomicObject,
    HaplotypeRepresentation,
    ObjectRelationship,
    ObjectRepresentation,
    ObjectType,
    RelationshipType,
    ReferenceContext,
    SVBreakend,
    BreakendOrientation,
    SVEventType,
    SVRepresentation,
)
from genomic_domain.relationships import validate_relationship_graph

NOW = datetime(2026, 12, 31, tzinfo=timezone.utc)


def gene():
    oid = uuid4()
    rep = ObjectRepresentation(
        uuid4(), oid, "gene", "1", GeneRepresentation("HGNC:1"),
        valid_from=NOW, created_at=NOW,
    )
    return GenomicObject(oid, ObjectType.GENE, (rep,), created_at=NOW)


def haplotype():
    oid = uuid4()
    rep = ObjectRepresentation(
        uuid4(), oid, "haplotype", "1",
        HaplotypeRepresentation((uuid4(),), "PHASED"),
        valid_from=NOW, created_at=NOW,
    )
    return GenomicObject(oid, ObjectType.HAPLOTYPE, (rep,), created_at=NOW)


def structural_variant():
    oid = uuid4()
    ref = ReferenceContext(sequence_accession="NC_000001.11")
    payload = SVRepresentation(
        SVEventType.OTHER,
        (SVBreakend("NC_000001.11", 1, BreakendOrientation.UNKNOWN),),
    )
    rep = ObjectRepresentation(
        uuid4(), oid, "sv", "1", payload, ref, NOW, None, NOW,
    )
    return GenomicObject(oid, ObjectType.SV, (rep,), created_at=NOW)


class RelationshipGraphTest(unittest.TestCase):
    def relation(self, subject, target, predicate=RelationshipType.COMPONENT_OF):
        return ObjectRelationship(
            uuid4(), subject.id, predicate, target.id,
            subject.object_type, target.object_type, NOW,
        )

    def test_endpoints_must_exist(self):
        left, right = structural_variant(), structural_variant()
        rel = self.relation(left, right)
        with self.assertRaisesRegex(DomainValidationError, "relationship_endpoint_not_found"):
            validate_relationship_graph([left], [rel])

    def test_endpoint_types_must_match_declared_types(self):
        left, right = gene(), gene()
        rel = ObjectRelationship(
            uuid4(), left.id, RelationshipType.COMPONENT_OF, right.id,
            ObjectType.SV, ObjectType.SV, NOW,
        )
        with self.assertRaisesRegex(DomainValidationError, "relationship_endpoint_type_mismatch"):
            validate_relationship_graph([left, right], [rel])

    def test_acyclic_predicates_reject_cycles(self):
        a, b = structural_variant(), structural_variant()
        first = self.relation(a, b, RelationshipType.COMPONENT_OF)
        second = self.relation(b, a, RelationshipType.COMPONENT_OF)
        with self.assertRaisesRegex(DomainValidationError, "relationship_cycle"):
            validate_relationship_graph([a, b], [first, second])

    def test_duplicate_edges_are_rejected(self):
        left, right = structural_variant(), structural_variant()
        one = self.relation(left, right)
        two = ObjectRelationship(
            uuid4(), one.subject_object_id, one.predicate, one.object_object_id,
            one.subject_type, one.object_type, NOW,
        )
        with self.assertRaisesRegex(DomainValidationError, "duplicate_relationship_edge"):
            validate_relationship_graph([left, right], [one, two])


if __name__ == "__main__":
    unittest.main()
