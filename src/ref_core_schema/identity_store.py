"""Persistence for canonical identity keys and external cross-references."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID, uuid4

from psycopg.types.json import Jsonb

from genomic_domain import ObjectRepresentation
from ref_core_schema.identity import CanonicalIdentity, MatchResult, MatchStatus


class CanonicalDigestCollision(RuntimeError):
    """One canonical digest key was observed with different canonical bytes."""


class IdentityPersistenceConflict(RuntimeError):
    """A representation already has a different persisted canonical identity."""


@dataclass(frozen=True, slots=True)
class ExternalCrossReference:
    cross_reference_id: UUID
    object_id: UUID
    source_namespace: str
    supplied_identifier: str
    normalized_identifier: str | None = None
    source_release: str | None = None
    mapping_status: str = "PENDING"
    evidence: dict | None = None
    retrieved_at: datetime | None = None


def persist_canonical_identity(conn, representation: ObjectRepresentation,
                               identity: CanonicalIdentity) -> UUID:
    """Persist a canonical key atomically, retaining bytes for collision checks.

    The advisory lock serializes writes for one profile/type/key. A digest match
    is never treated as sufficient: all existing rows under the key are checked
    against the complete canonical byte sequence before the row is inserted.
    """
    if representation.object_type.value != identity.object_type:
        raise ValueError("canonical_identity_object_type_mismatch")
    identity_id = uuid4()
    with conn.transaction():
        # Always lock the representation first, then its digest key. This
        # stable order prevents a same-representation/different-key deadlock.
        conn.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
            (f"representation:{identity.profile}:{representation.id}",),
        )
        conn.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
            (f"{identity.profile}:{identity.object_type}:{identity.key}",),
        )
        existing_representation = conn.execute(
            "SELECT identity_id, object_id, object_type, canonical_key, canonical_bytes "
            "FROM ref_core.canonical_identity "
            "WHERE representation_id = %s AND profile_id = %s FOR UPDATE",
            (representation.id, identity.profile),
        ).fetchone()
        if existing_representation is not None:
            if (
                existing_representation[1] != representation.object_id
                or existing_representation[2] != identity.object_type
                or existing_representation[3] != identity.key
                or bytes(existing_representation[4]) != identity.canonical_bytes
            ):
                raise IdentityPersistenceConflict("representation_identity_content_conflict")
            return existing_representation[0]
        rows = conn.execute(
            "SELECT canonical_bytes FROM ref_core.canonical_identity "
            "WHERE profile_id = %s AND object_type = %s AND canonical_key = %s "
            "FOR UPDATE",
            (identity.profile, identity.object_type, identity.key),
        ).fetchall()
        if any(bytes(row[0]) != identity.canonical_bytes for row in rows):
            raise CanonicalDigestCollision("canonical_digest_collision_full_bytes_differ")
        conn.execute(
            "INSERT INTO ref_core.canonical_identity("
            "identity_id, representation_id, object_id, object_type, profile_id, "
            "canonical_key, canonical_bytes) VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (identity_id, representation.id, representation.object_id,
             identity.object_type, identity.profile, identity.key,
             identity.canonical_bytes),
        )
    return identity_id


def lookup_canonical_identity(conn, identity: CanonicalIdentity) -> MatchResult:
    """Look up exact canonical bytes; return ambiguous when multiple objects map."""
    rows = conn.execute(
        "SELECT object_id, canonical_bytes FROM ref_core.canonical_identity "
        "WHERE profile_id = %s AND object_type = %s AND canonical_key = %s "
        "ORDER BY object_id",
        (identity.profile, identity.object_type, identity.key),
    ).fetchall()
    if any(bytes(row[1]) != identity.canonical_bytes for row in rows):
        raise CanonicalDigestCollision("canonical_digest_collision_full_bytes_differ")
    object_ids = tuple(sorted({row[0] for row in rows}, key=str))
    if not object_ids:
        return MatchResult(MatchStatus.NOT_FOUND, canonical_key=identity.key)
    if len(object_ids) > 1:
        return MatchResult(
            MatchStatus.AMBIGUOUS, object_ids, identity.key,
            "multiple_registry_objects_share_canonical_identity",
        )
    return MatchResult(MatchStatus.EXACT, object_ids, identity.key)


def add_external_cross_reference(conn, reference: ExternalCrossReference) -> UUID:
    """Append a namespaced external mapping without imposing global uniqueness."""
    if not reference.source_namespace.strip() or not reference.supplied_identifier.strip():
        raise ValueError("external_cross_reference_namespace_and_identifier_required")
    if reference.mapping_status not in {"CONFIRMED", "PENDING", "AMBIGUOUS", "REJECTED", "UNRESOLVED"}:
        raise ValueError("invalid_external_cross_reference_status")
    conn.execute(
        "INSERT INTO ref_core.external_cross_reference("
        "cross_reference_id, object_id, source_namespace, supplied_identifier, "
        "normalized_identifier, source_release, mapping_status, evidence, retrieved_at"
        ") VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (reference.cross_reference_id, reference.object_id, reference.source_namespace,
         reference.supplied_identifier, reference.normalized_identifier,
         reference.source_release, reference.mapping_status,
         Jsonb(reference.evidence or {}), reference.retrieved_at),
    )
    return reference.cross_reference_id


def find_external_cross_references(conn, source_namespace: str,
                                   supplied_identifier: str,
                                   source_release: str | None = None) -> tuple[dict, ...]:
    """Return every mapping in the requested namespace/release, including ambiguity."""
    rows = conn.execute(
        "SELECT cross_reference_id, object_id, source_namespace, supplied_identifier, "
        "normalized_identifier, source_release, mapping_status, evidence, retrieved_at, created_at "
        "FROM ref_core.external_cross_reference "
        "WHERE source_namespace = %s AND supplied_identifier = %s "
        "AND source_release IS NOT DISTINCT FROM %s "
        "ORDER BY created_at, cross_reference_id",
        (source_namespace, supplied_identifier, source_release),
    ).fetchall()
    return tuple({
        "cross_reference_id": row[0], "object_id": row[1],
        "source_namespace": row[2], "supplied_identifier": row[3],
        "normalized_identifier": row[4], "source_release": row[5],
        "mapping_status": row[6], "evidence": row[7],
        "retrieved_at": row[8], "created_at": row[9],
    } for row in rows)


def get_representation_history(conn, object_id: UUID) -> tuple[dict, ...]:
    """Read immutable representation versions and their explicit supersession links."""
    rows = conn.execute(
        "SELECT representation_id, representation_type, schema_version, payload_sha256, "
        "reference_context, valid_from, supersedes_representation_id, created_at "
        "FROM ref_core.object_representation WHERE object_id = %s "
        "ORDER BY valid_from, created_at, representation_id",
        (object_id,),
    ).fetchall()
    return tuple({
        "representation_id": row[0], "representation_type": row[1],
        "schema_version": row[2], "payload_sha256": row[3],
        "reference_context": row[4], "valid_from": row[5],
        "supersedes_representation_id": row[6], "created_at": row[7],
    } for row in rows)
