"""Relationship graph invariants for the genomic object domain."""
import unittest
from datetime import datetime, timezone
from uuid import uuid4

from genomic_domain import (
    DomainValidationError,
    GeneRepresentation,
    GenomicObject,
    ObjectRelationship,
    ObjectType,
    RelationshipType,
)
from genomic_domain.relationships import validate_relationship_graph


NOW = datetime(2026, 12, 31, tzinfo=timezone.utc)


def gene():
    oid = uuid4()
    rep = __import__("genomic_domain").ObjectRepresentation(
        uuid4(), oid, "gene", "1", GeneRepresentation("HGNC:1"), created_at=NOW,
        valid_from=NOW,
    )
    return GenomicObject(oid, ObjectType.GENE, (rep,), created_at=NOW)


class RelationshipGraphTest(unittest.TestCase):
    def relation(self, subject, target, predicate=RelationshipType.MEMBER_OF):
        return ObjectRelationship(
            uuid4(), subject.id, predicate, target.id,
            subject.object_type, target.object_type, NOW,
        )

    def test_endpoints_must_exist(self):
        left, right = gene(), gene()
        rel = self.relation(left, right)
        with self.assertRaisesRegex(DomainValidationError, "relationship_endpoint_not_found"):
            validate_relationship_graph([left], [rel])

    def test_endpoint_types_must_match_declared_types(self):
        left, right = gene(), gene()
        rel = ObjectRelationship(
            uuid4(), left.id, RelationshipType.MEMBER_OF, right.id,
            ObjectType.HAPLOTYPE, ObjectType.GENE, NOW,
        )
        with self.assertRaisesRegex(DomainValidationError, "relationship_endpoint_type_mismatch"):
            validate_relationship_graph([left, right], [rel])

    def test_acyclic_predicates_reject_cycles(self):
        left, right = gene(), gene()
        # MEMBER_OF is deliberately directional: haplotype -> gene. Build
        # the cycle with LOCATED_IN using two region-like nodes instead.
        from genomic_domain import GenomicInterval, GenomicRegionRepresentation, ReferenceContext
        from genomic_domain import ObjectRepresentation

        ref = ReferenceContext(sequence_accession="NC_000001.11")

        def region():
            oid = uuid4()
            rep = ObjectRepresentation(
                uuid4(), oid, "region", "1",
                GenomicRegionRepresentation(GenomicInterval("NC_000001.11", 1, 5)),
                ref, NOW, None, NOW,
            )
            return GenomicObject(oid, ObjectType.GENOMIC_REGION, (rep,), created_at=NOW)

        a, b = region(), region()
        first = self.relation(a, b, RelationshipType.LOCATED_IN)
        second = self.relation(b, a, RelationshipType.LOCATED_IN)
        with self.assertRaisesRegex(DomainValidationError, "relationship_cycle"):
            validate_relationship_graph([a, b], [first, second])

    def test_duplicate_edges_are_rejected(self):
        left, right = gene(), gene()
        one = self.relation(left, right)
        two = ObjectRelationship(
            uuid4(), one.subject_object_id, one.predicate, one.object_object_id,
            one.subject_type, one.object_type, NOW,
        )
        with self.assertRaisesRegex(DomainValidationError, "duplicate_relationship_edge"):
            validate_relationship_graph([left, right], [one, two])


if __name__ == "__main__":
    unittest.main()
