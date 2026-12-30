"""Immutable reference-release and reproducible-run domain (TIM-77)."""
from __future__ import annotations
import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any, Mapping
from uuid import UUID, uuid4

from ref_core_schema.identity import canonical_json_bytes, IdentityUnresolved

class ReleaseValidationError(ValueError): pass
class RunValidationError(ValueError): pass

class ReleaseStatus(StrEnum):
    DRAFT="DRAFT"; VALIDATING="VALIDATING"; VALIDATED="VALIDATED"; PUBLISHED="PUBLISHED"; REJECTED="REJECTED"
class RunStatus(StrEnum):
    CREATED="CREATED"; VALIDATING="VALIDATING"; READY="READY"; RUNNING="RUNNING"
    SUCCEEDED="SUCCEEDED"; PARTIAL="PARTIAL"; BLOCKED="BLOCKED"; FAILED="FAILED"; CANCELLED="CANCELLED"

_RELEASE_TRANSITIONS = {
    ReleaseStatus.DRAFT:{ReleaseStatus.VALIDATING},
    ReleaseStatus.VALIDATING:{ReleaseStatus.VALIDATED,ReleaseStatus.REJECTED},
    ReleaseStatus.VALIDATED:{ReleaseStatus.PUBLISHED},
}
_RUN_TRANSITIONS = {
    RunStatus.CREATED:{RunStatus.VALIDATING,RunStatus.BLOCKED,RunStatus.FAILED,RunStatus.CANCELLED},
    RunStatus.VALIDATING:{RunStatus.READY,RunStatus.BLOCKED,RunStatus.FAILED,RunStatus.CANCELLED},
    RunStatus.READY:{RunStatus.RUNNING,RunStatus.BLOCKED,RunStatus.CANCELLED},
    RunStatus.RUNNING:{RunStatus.SUCCEEDED,RunStatus.PARTIAL,RunStatus.FAILED,RunStatus.CANCELLED},
}
def validate_release_transition(current: ReleaseStatus, target: ReleaseStatus) -> None:
    if target not in _RELEASE_TRANSITIONS.get(current,set()):
        raise ReleaseValidationError(f"invalid_release_transition:{current.value}->{target.value}")
def validate_run_transition(current: RunStatus, target: RunStatus) -> None:
    if target not in _RUN_TRANSITIONS.get(current,set()):
        raise RunValidationError(f"invalid_run_transition:{current.value}->{target.value}")
def _nonempty(value: str, name: str) -> None:
    if not value.strip(): raise ValueError(f"{name}_required")
def _aware(value: datetime, name: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None: raise ValueError(f"{name}_must_be_timezone_aware")
def _digest(value: str, name: str) -> None:
    if len(value)!=64 or any(c not in "0123456789abcdef" for c in value): raise ValueError(f"{name}_invalid")
def _json_mapping(value: Mapping[str,Any], name: str) -> None:
    try: canonical_json_bytes(dict(value))
    except IdentityUnresolved as exc: raise ValueError(f"{name}:{exc}") from exc

@dataclass(frozen=True,slots=True)
class ReleaseMember:
    member_kind: str
    member_ref_id: UUID
    artifact_sha256: str
    byte_size: int
    rights_assessment_id: UUID
    rights_policy_version: str
    rights_status: str
    ordinal: int
    metadata: Mapping[str,Any]=field(default_factory=dict)
    member_id: UUID=field(default_factory=uuid4)
    def __post_init__(self):
        for v,n in ((self.member_kind,"member_kind"),(self.rights_policy_version,"rights_policy_version"),(self.rights_status,"rights_status")):_nonempty(v,n)
        _digest(self.artifact_sha256,"artifact_sha256")
        if self.byte_size<0 or self.ordinal<1: raise ValueError("invalid_release_member_size_or_ordinal")
        _json_mapping(self.metadata,"member_metadata")

@dataclass(frozen=True,slots=True)
class ReferenceRelease:
    release_key: str
    version: str
    purpose: str
    created_by: str
    release_id: UUID=field(default_factory=uuid4)
    parent_release_id: UUID|None=None
    created_at: datetime=field(default_factory=lambda:datetime.now(timezone.utc))
    metadata: Mapping[str,Any]=field(default_factory=dict)
    def __post_init__(self):
        for v,n in ((self.release_key,"release_key"),(self.version,"version"),(self.purpose,"purpose"),(self.created_by,"created_by")):_nonempty(v,n)
        _aware(self.created_at,"created_at"); _json_mapping(self.metadata,"release_metadata")

@dataclass(frozen=True,slots=True)
class RunManifest:
    operation: str
    engine_name: str
    engine_version: str
    build_digest: str
    parameters: Mapping[str,Any]
    requested_by: str
    reference_release_id: UUID|None=None
    run_id: UUID=field(default_factory=uuid4)
    schema_version: str="genomiq-run-manifest-v1"
    created_at: datetime=field(default_factory=lambda:datetime.now(timezone.utc))
    environment: Mapping[str,Any]=field(default_factory=dict)
    def __post_init__(self):
        for v,n in ((self.operation,"operation"),(self.engine_name,"engine_name"),(self.engine_version,"engine_version"),(self.schema_version,"schema_version"),(self.requested_by,"requested_by")):_nonempty(v,n)
        _digest(self.build_digest,"build_digest"); _aware(self.created_at,"created_at")
        _json_mapping(self.parameters,"run_parameters"); _json_mapping(self.environment,"run_environment")
    @property
    def canonical_payload(self)->dict[str,Any]:
        return {"schema_version":self.schema_version,"run_id":str(self.run_id),"operation":self.operation,
          "engine":{"name":self.engine_name,"version":self.engine_version,"build_digest":self.build_digest},
          "reference_release_id":str(self.reference_release_id) if self.reference_release_id else None,
          "parameters":dict(self.parameters),"environment":dict(self.environment),"requested_by":self.requested_by,
          "created_at":self.created_at.astimezone(timezone.utc).isoformat()}
    @property
    def manifest_digest(self)->str:
        return hashlib.sha256(b"GENOMIQ:RUN-MANIFEST:v1\0"+canonical_json_bytes(self.canonical_payload)).hexdigest()

@dataclass(frozen=True,slots=True)
class RunInput:
    input_kind: str
    input_id: UUID
    content_sha256: str
    ordinal: int
    metadata: Mapping[str,Any]=field(default_factory=dict)
    input_record_id: UUID=field(default_factory=uuid4)
    def __post_init__(self):
        _nonempty(self.input_kind,"input_kind"); _digest(self.content_sha256,"input_digest")
        if self.ordinal<1: raise ValueError("input_ordinal_must_be_positive")
        _json_mapping(self.metadata,"input_metadata")
@dataclass(frozen=True,slots=True)
class RunOutput:
    output_kind: str
    output_id: UUID
    content_sha256: str
    ordinal: int
    metadata: Mapping[str,Any]=field(default_factory=dict)
    output_record_id: UUID=field(default_factory=uuid4)
    def __post_init__(self):
        _nonempty(self.output_kind,"output_kind"); _digest(self.content_sha256,"output_digest")
        if self.ordinal<1: raise ValueError("output_ordinal_must_be_positive")
        _json_mapping(self.metadata,"output_metadata")
