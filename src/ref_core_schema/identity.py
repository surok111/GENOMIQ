"""Versioned canonical representation identity for the GENOMIQ object registry.

This module identifies typed representations, not samples, observations, source
records, registry UUIDs, or clinical assertions. Unsupported composite identity
is explicit; UUIDs are never used as a substitute for semantic component keys.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import hashlib
import json
from typing import Any
from uuid import UUID

from genomic_domain import (
    CNVRepresentation, GeneRepresentation, GenomicRegionRepresentation,
    HaplotypeRepresentation, MNVRepresentation, ObjectRepresentation,
    ProteinRepresentation, RepeatExpansionRepresentation, SNVRepresentation,
    SmallIndelRepresentation, SVRepresentation, TranscriptRepresentation,
)

PROFILE = "genomiq-object/1"
_PREFIX = "genomiq:object1:sha256:"


class IdentityStatus(StrEnum):
    EXACT = "EXACT"
    DIFFERENT = "DIFFERENT"
    UNRESOLVED = "UNRESOLVED"


class MatchStatus(StrEnum):
    EXACT = "EXACT"
    EQUIVALENT = "EQUIVALENT"
    AMBIGUOUS = "AMBIGUOUS"
    UNSUPPORTED = "UNSUPPORTED"
    NOT_FOUND = "NOT_FOUND"


@dataclass(frozen=True, slots=True)
class CanonicalIdentity:
    profile: str
    object_type: str
    canonical_bytes: bytes
    key: str

    def __post_init__(self) -> None:
        if self.profile != PROFILE:
            raise ValueError("unsupported_identity_profile")
        expected = _PREFIX + hashlib.sha256(self.canonical_bytes).hexdigest()
        if self.key != expected:
            raise ValueError("canonical_key_payload_mismatch")


@dataclass(frozen=True, slots=True)
class IdentityResult:
    status: IdentityStatus
    left_key: str | None = None
    right_key: str | None = None
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class MatchResult:
    status: MatchStatus
    object_ids: tuple[UUID, ...] = ()
    canonical_key: str | None = None
    reason: str | None = None


class IdentityUnresolved(ValueError):
    """The current profile cannot establish semantic identity."""


def _sequence_identity(rep: ObjectRepresentation, sequence_accession: str) -> dict[str, str]:
    context = rep.reference_context
    if context is None:
        raise IdentityUnresolved("reference_context_missing")
    if context.sequence_accession not in (None, sequence_accession):
        raise IdentityUnresolved("reference_sequence_conflict")
    if context.sequence_digest is not None:
        return {"kind": "sha256", "value": context.sequence_digest}
    if context.sequence_accession is None or context.sequence_version is None:
        raise IdentityUnresolved("versioned_sequence_identity_required")
    if context.sequence_accession != sequence_accession:
        raise IdentityUnresolved("reference_sequence_conflict")
    return {
        "kind": "accession_version",
        "accession": context.sequence_accession,
        "version": context.sequence_version,
    }


def _interval(interval, rep: ObjectRepresentation) -> dict[str, Any]:
    return {
        "sequence": _sequence_identity(rep, interval.sequence_accession),
        "start0": interval.start0,
        "end0": interval.end0,
    }


def _payload(rep: ObjectRepresentation) -> dict[str, Any]:
    payload = rep.payload
    if isinstance(payload, (SNVRepresentation, SmallIndelRepresentation, MNVRepresentation)):
        edit = payload.edit
        return {
            "sequence": _sequence_identity(rep, edit.sequence_accession),
            "start0": edit.start0,
            "deleted": edit.deleted_sequence,
            "inserted": edit.inserted_sequence,
        }
    if isinstance(payload, SVRepresentation):
        interval = _interval(payload.interval, rep) if payload.interval is not None else None
        breakends = [{
            "sequence": _sequence_identity(rep, item.sequence_accession),
            "position0": item.position0,
            "orientation": item.orientation.value,
            "uncertainty_start0": item.uncertainty_start0,
            "uncertainty_end0": item.uncertainty_end0,
        } for item in payload.breakends]
        return {"event_type": payload.event_type.value, "interval": interval, "breakends": breakends}
    if isinstance(payload, CNVRepresentation):
        # Copy number and method are observation/method attributes, not locus identity.
        return {"interval": _interval(payload.interval, rep)}
    if isinstance(payload, RepeatExpansionRepresentation):
        return {
            "locus": _interval(payload.locus, rep),
            "motif": payload.motif,
            "count_semantics": payload.count_semantics,
        }
    if isinstance(payload, HaplotypeRepresentation):
        raise IdentityUnresolved("component_canonical_keys_required")
    if isinstance(payload, GeneRepresentation):
        return {"accession": payload.accession}
    if isinstance(payload, GenomicRegionRepresentation):
        return {"interval": _interval(payload.interval, rep), "region_kind": payload.region_kind}
    if isinstance(payload, TranscriptRepresentation):
        return {"accession": payload.accession, "version": payload.version}
    if isinstance(payload, ProteinRepresentation):
        return {"accession": payload.accession, "version": payload.version}
    raise IdentityUnresolved("unsupported_representation_type")


def canonical_identity(rep: ObjectRepresentation) -> CanonicalIdentity:
    """Serialize inherent typed representation fields under a fixed JSON profile."""
    if not isinstance(rep, ObjectRepresentation):
        raise TypeError("ObjectRepresentation_required")
    document = {
        "profile": PROFILE,
        "object_type": rep.object_type.value,
        "representation_type": rep.representation_type,
        "schema_version": rep.schema_version,
        "payload": _payload(rep),
    }
    canonical_bytes = (
        json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                   allow_nan=False) + "\n"
    ).encode("utf-8")
    key = _PREFIX + hashlib.sha256(canonical_bytes).hexdigest()
    return CanonicalIdentity(PROFILE, rep.object_type.value, canonical_bytes, key)


def compare_representations(left: ObjectRepresentation,
                            right: ObjectRepresentation) -> IdentityResult:
    """Compare only identities provable by this profile; never infer cross-build equivalence."""
    if left.object_type != right.object_type:
        return IdentityResult(IdentityStatus.DIFFERENT, reason="object_type_mismatch")
    try:
        a = canonical_identity(left)
        b = canonical_identity(right)
    except IdentityUnresolved as exc:
        return IdentityResult(IdentityStatus.UNRESOLVED, reason=str(exc))
    if a.key == b.key and a.canonical_bytes == b.canonical_bytes:
        return IdentityResult(IdentityStatus.EXACT, a.key, b.key)
    return IdentityResult(IdentityStatus.DIFFERENT, a.key, b.key, "canonical_payload_mismatch")


def match_candidates(query: ObjectRepresentation,
                     candidates: tuple[ObjectRepresentation, ...]) -> MatchResult:
    """Resolve an exact canonical-key lookup without guessing equivalence or a winner."""
    try:
        identity = canonical_identity(query)
    except IdentityUnresolved as exc:
        return MatchResult(MatchStatus.UNSUPPORTED, reason=str(exc))
    exact: list[ObjectRepresentation] = []
    unsupported = False
    for candidate in candidates:
        if candidate.object_type != query.object_type:
            continue
        try:
            other = canonical_identity(candidate)
        except IdentityUnresolved:
            unsupported = True
            continue
        if other.key == identity.key and other.canonical_bytes == identity.canonical_bytes:
            exact.append(candidate)
    if len(exact) > 1:
        return MatchResult(
            MatchStatus.AMBIGUOUS,
            tuple(item.object_id for item in exact),
            identity.key,
            "multiple_registry_objects_share_canonical_identity",
        )
    if len(exact) == 1:
        return MatchResult(MatchStatus.EXACT, (exact[0].object_id,), identity.key)
    if unsupported:
        return MatchResult(MatchStatus.UNSUPPORTED, canonical_key=identity.key,
                           reason="candidate_identity_not_supported_by_profile")
    return MatchResult(MatchStatus.NOT_FOUND, canonical_key=identity.key)
