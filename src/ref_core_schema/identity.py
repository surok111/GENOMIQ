"""Canonical typed representation identity for GENOMIQ (TIM-69 implementation).

Canonical keys identify typed representations under a versioned profile. They
are not registry UUIDs, payload-integrity digests, source IDs, or clinical
assertions. Composite identity requires recursively resolved component keys.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import hashlib
import json
import unicodedata
from typing import Any, Callable
from uuid import UUID

from genomic_domain import (
    CNVRepresentation, GeneRepresentation, GenomicRegionRepresentation,
    HaplotypeRepresentation, MNVRepresentation, ObjectRepresentation,
    ProteinRepresentation, RepeatExpansionRepresentation, SNVRepresentation,
    SmallIndelRepresentation, SVRepresentation, TranscriptRepresentation,
)

PROFILE = "genomiq-c14n-json-v1"
_DOMAIN = b"GENOMIQ:CANONICAL-REPRESENTATION:v1\0"
_PREFIX = "genomiq:c14n:v1:sha256:"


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
        expected = _PREFIX + hashlib.sha256(
            _DOMAIN + self.object_type.encode("ascii") + b"\0"
            + self.profile.encode("ascii") + b"\0" + self.canonical_bytes
        ).hexdigest()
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
    """The selected profile cannot establish semantic identity."""


def canonical_json_bytes(value: Any) -> bytes:
    """Serialize a JSON data model with NFC strings and deterministic JSON rules."""
    def normalize(item: Any) -> Any:
        if isinstance(item, str):
            return unicodedata.normalize("NFC", item)
        if isinstance(item, list):
            return [normalize(part) for part in item]
        if isinstance(item, tuple):
            return [normalize(part) for part in item]
        if isinstance(item, dict):
            if not all(isinstance(key, str) for key in item):
                raise IdentityUnresolved("canonical_object_keys_must_be_strings")
            normalized_items = {}
            for key, val in item.items():
                normalized_key = unicodedata.normalize("NFC", key)
                if normalized_key in normalized_items:
                    raise IdentityUnresolved("canonical_key_collision_after_unicode_normalization")
                normalized_items[normalized_key] = normalize(val)
            return normalized_items
        if isinstance(item, float):
            raise IdentityUnresolved("binary_float_not_allowed_in_canonical_payload")
        if item is None or isinstance(item, (bool, int)):
            return item
        raise IdentityUnresolved("unsupported_canonical_json_value")

    normalized = normalize(value)
    try:
        return (json.dumps(normalized, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise IdentityUnresolved("invalid_canonical_json_value") from exc


def _sequence_identity(rep: ObjectRepresentation, sequence_accession: str) -> dict[str, Any]:
    context = rep.reference_context
    if context is None:
        raise IdentityUnresolved("reference_context_missing")
    if context.sequence_accession not in (None, sequence_accession):
        raise IdentityUnresolved("reference_sequence_conflict")
    if context.sequence_accession is not None and context.sequence_accession != sequence_accession:
        raise IdentityUnresolved("reference_sequence_conflict")
    if context.sequence_digest is not None:
        sequence = {
            "kind": "sha256",
            "algorithm": "sha256",
            "value": context.sequence_digest,
            "accession": context.sequence_accession,
            "version": context.sequence_version,
        }
    elif context.sequence_accession and context.sequence_version:
        sequence = {
            "kind": "accession_version",
            "accession": context.sequence_accession,
            "version": context.sequence_version,
        }
    else:
        raise IdentityUnresolved("versioned_sequence_identity_required")
    return {
        "sequence": sequence,
        "assembly_accession": context.assembly_accession,
        "coordinate_system": "0-based-interbase",
    }


def _interval(interval, rep: ObjectRepresentation) -> dict[str, Any]:
    return {
        **_sequence_identity(rep, interval.sequence_accession),
        "start0": interval.start0,
        "end0": interval.end0,
    }


def _payload(
    rep: ObjectRepresentation,
    component_resolver: Callable[[UUID], CanonicalIdentity | ObjectRepresentation] | None,
) -> dict[str, Any]:
    payload = rep.payload
    if isinstance(payload, (SNVRepresentation, SmallIndelRepresentation, MNVRepresentation)):
        edit = payload.edit
        return {
            **_sequence_identity(rep, edit.sequence_accession),
            "start0": edit.start0,
            "deleted": edit.deleted_sequence,
            "inserted": edit.inserted_sequence,
        }
    if isinstance(payload, SVRepresentation):
        interval = _interval(payload.interval, rep) if payload.interval is not None else None
        breakends = [{
            **_sequence_identity(rep, item.sequence_accession),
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
        if component_resolver is None:
            raise IdentityUnresolved("component_canonical_keys_required")
        component_bytes: list[bytes] = []
        for component_id in payload.component_object_ids:
            try:
                resolved = component_resolver(component_id)
            except (KeyError, LookupError) as exc:
                raise IdentityUnresolved("haplotype_component_unresolved") from exc
            identity = resolved if isinstance(resolved, CanonicalIdentity) else canonical_identity(
                resolved, component_resolver=component_resolver
            )
            component_bytes.append(identity.canonical_bytes)
        if payload.component_order_semantics.value == "UNORDERED":
            component_bytes.sort()
        return {
            "phase_status": payload.phase_status.value,
            "component_order_semantics": payload.component_order_semantics.value,
            "components": [item.decode("utf-8") for item in component_bytes],
        }
    if isinstance(payload, GeneRepresentation):
        return {"accession": payload.accession}
    if isinstance(payload, GenomicRegionRepresentation):
        return {"interval": _interval(payload.interval, rep), "region_kind": payload.region_kind}
    if isinstance(payload, TranscriptRepresentation):
        return {"accession": payload.accession, "version": payload.version}
    if isinstance(payload, ProteinRepresentation):
        return {"accession": payload.accession, "version": payload.version}
    raise IdentityUnresolved("unsupported_representation_type")


def canonical_identity(
    rep: ObjectRepresentation,
    *,
    component_resolver: Callable[[UUID], CanonicalIdentity | ObjectRepresentation] | None = None,
) -> CanonicalIdentity:
    """Return deterministic canonical bytes and a domain-separated SHA-256 key."""
    if not isinstance(rep, ObjectRepresentation):
        raise TypeError("ObjectRepresentation_required")
    document = {
        "profile": PROFILE,
        "object_type": rep.object_type.value,
        "representation_type": rep.representation_type,
        "schema_version": rep.schema_version,
        "payload": _payload(rep, component_resolver),
    }
    canonical_bytes = canonical_json_bytes(document)
    digest = hashlib.sha256(
        _DOMAIN + rep.object_type.value.encode("ascii") + b"\0"
        + PROFILE.encode("ascii") + b"\0" + canonical_bytes
    ).hexdigest()
    return CanonicalIdentity(PROFILE, rep.object_type.value, canonical_bytes, _PREFIX + digest)


def compare_representations(
    left: ObjectRepresentation,
    right: ObjectRepresentation,
    *,
    component_resolver: Callable[[UUID], CanonicalIdentity | ObjectRepresentation] | None = None,
) -> IdentityResult:
    if left.object_type != right.object_type:
        return IdentityResult(IdentityStatus.DIFFERENT, reason="object_type_mismatch")
    try:
        a = canonical_identity(left, component_resolver=component_resolver)
        b = canonical_identity(right, component_resolver=component_resolver)
    except IdentityUnresolved as exc:
        return IdentityResult(IdentityStatus.UNRESOLVED, reason=str(exc))
    if a.key == b.key and a.canonical_bytes == b.canonical_bytes:
        return IdentityResult(IdentityStatus.EXACT, a.key, b.key)
    return IdentityResult(IdentityStatus.DIFFERENT, a.key, b.key, "canonical_payload_mismatch")


def match_candidates(
    query: ObjectRepresentation,
    candidates: tuple[ObjectRepresentation, ...],
    *,
    component_resolver: Callable[[UUID], CanonicalIdentity | ObjectRepresentation] | None = None,
) -> MatchResult:
    """Resolve exact identity only; never guess equivalence or choose among duplicates."""
    try:
        identity = canonical_identity(query, component_resolver=component_resolver)
    except IdentityUnresolved as exc:
        return MatchResult(MatchStatus.UNSUPPORTED, reason=str(exc))
    exact: list[ObjectRepresentation] = []
    unsupported = False
    for candidate in candidates:
        if candidate.object_type != query.object_type:
            continue
        try:
            other = canonical_identity(candidate, component_resolver=component_resolver)
        except IdentityUnresolved:
            unsupported = True
            continue
        if other.key == identity.key and other.canonical_bytes == identity.canonical_bytes:
            exact.append(candidate)
    if len(exact) > 1:
        return MatchResult(MatchStatus.AMBIGUOUS, tuple(x.object_id for x in exact),
                           identity.key, "multiple_registry_objects_share_canonical_identity")
    if len(exact) == 1:
        return MatchResult(MatchStatus.EXACT, (exact[0].object_id,), identity.key)
    if unsupported:
        return MatchResult(MatchStatus.UNSUPPORTED, canonical_key=identity.key,
                           reason="candidate_identity_not_supported_by_profile")
    return MatchResult(MatchStatus.NOT_FOUND, canonical_key=identity.key)
