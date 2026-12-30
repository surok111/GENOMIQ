"""Cross-object relationship graph validation."""
from __future__ import annotations

from uuid import UUID

from . import (
    DomainValidationError,
    GenomicObject,
    ObjectRelationship,
    RelationshipType,
)

_ACYCLIC = frozenset({
    RelationshipType.PART_OF,
    RelationshipType.LOCATED_IN,
    RelationshipType.TRANSCRIPT_OF,
    RelationshipType.PROTEIN_PRODUCT_OF,
    RelationshipType.COMPONENT_OF,
    RelationshipType.MEMBER_OF,
})


def validate_relationship_graph(
    objects: tuple[GenomicObject, ...] | list[GenomicObject],
    relationships: tuple[ObjectRelationship, ...] | list[ObjectRelationship],
) -> None:
    """Validate endpoint identity/type, duplicate edges and cycles per predicate."""
    by_id = {item.id: item for item in objects}
    if len(by_id) != len(objects):
        raise DomainValidationError("duplicate_object_id")

    seen_ids: set[UUID] = set()
    seen_edges: set[tuple[UUID, RelationshipType, UUID]] = set()
    graphs: dict[RelationshipType, dict[UUID, set[UUID]]] = {}
    for relation in relationships:
        if relation.id in seen_ids:
            raise DomainValidationError("duplicate_relationship_id")
        seen_ids.add(relation.id)
        subject = by_id.get(relation.subject_object_id)
        target = by_id.get(relation.object_object_id)
        if subject is None or target is None:
            raise DomainValidationError("relationship_endpoint_not_found")
        if subject.object_type != relation.subject_type or target.object_type != relation.object_type:
            raise DomainValidationError("relationship_endpoint_type_mismatch")
        edge = (relation.subject_object_id, relation.predicate, relation.object_object_id)
        if edge in seen_edges:
            raise DomainValidationError("duplicate_relationship_edge")
        seen_edges.add(edge)
        if relation.predicate in _ACYCLIC:
            adjacency = graphs.setdefault(relation.predicate, {})
            adjacency.setdefault(relation.subject_object_id, set()).add(relation.object_object_id)

    for predicate, adjacency in graphs.items():
        visiting: set[UUID] = set()
        visited: set[UUID] = set()

        def visit(node: UUID) -> None:
            if node in visiting:
                raise DomainValidationError(f"relationship_cycle:{predicate.value}")
            if node in visited:
                return
            visiting.add(node)
            for child in adjacency.get(node, ()):
                visit(child)
            visiting.remove(node)
            visited.add(node)

        for node in tuple(adjacency):
            visit(node)
