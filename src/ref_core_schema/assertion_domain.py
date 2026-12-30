"""Typed immutable assertion, evidence and source-context domain."""
from __future__ import annotations
import hashlib, json
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any, Mapping
from uuid import UUID, uuid4

class AssertionValidationError(ValueError): pass
class AssertionKind(StrEnum):
    OBSERVED="OBSERVED"; COMPUTED="COMPUTED"; SOURCE_ASSERTION="SOURCE_ASSERTION"; CURATED="CURATED"
class AssertionValueState(StrEnum):
    PRESENT="PRESENT"; ZERO="ZERO"; UNKNOWN="UNKNOWN"; NOT_REPORTED="NOT_REPORTED"; NOT_APPLICABLE="NOT_APPLICABLE"; NOT_FOUND="NOT_FOUND"; NOT_ASSESSED="NOT_ASSESSED"; UNSUPPORTED="UNSUPPORTED"; AMBIGUOUS="AMBIGUOUS"; CONFLICTING="CONFLICTING"; ERROR="ERROR"
class AssertionApplicability(StrEnum):
    APPLICABLE="APPLICABLE"; CONDITIONAL="CONDITIONAL"; NOT_APPLICABLE="NOT_APPLICABLE"; UNRESOLVED="UNRESOLVED"
class EvidenceType(StrEnum):
    SOURCE_RECORD="SOURCE_RECORD"; SOURCE_EXCERPT="SOURCE_EXCERPT"; COMPUTED_ARTIFACT="COMPUTED_ARTIFACT"; CURATED_RATIONALE="CURATED_RATIONALE"; EXTERNAL_REFERENCE="EXTERNAL_REFERENCE"
class EvidenceRelation(StrEnum):
    SUPPORTS="SUPPORTS"; REFUTES="REFUTES"; QUALIFIES="QUALIFIES"; CONTEXTUALIZES="CONTEXTUALIZES"; DERIVED_FROM="DERIVED_FROM"
class EvidenceAvailability(StrEnum):
    STORED="STORED"; METADATA_ONLY="METADATA_ONLY"; NOT_CAPTURED="NOT_CAPTURED"; RESTRICTED="RESTRICTED"
class AssertionRelationType(StrEnum):
    SUPERSEDES="SUPERSEDES"; RETRACTS="RETRACTS"; DUPLICATES="DUPLICATES"; DERIVED_FROM="DERIVED_FROM"; CORRECTS="CORRECTS"

def _json(value: Any, path: str="payload") -> None:
    if value is None or isinstance(value,(str,int,bool)): return
    if isinstance(value,float): raise AssertionValidationError(f"binary_float_not_allowed:{path}")
    if isinstance(value,Mapping):
        if any(not isinstance(k,str) for k in value): raise AssertionValidationError(f"non_string_key:{path}")
        for k,v in value.items(): _json(v,f"{path}.{k}")
        return
    if isinstance(value,(list,tuple)):
        for i,v in enumerate(value): _json(v,f"{path}[{i}]")
        return
    raise AssertionValidationError(f"unsupported_json_value:{path}")
def _aware(value: datetime, field_name: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None: raise AssertionValidationError(f"{field_name}_must_be_timezone_aware")
def _nonempty(value: str, field_name: str) -> None:
    if not value.strip(): raise AssertionValidationError(f"{field_name}_required")

@dataclass(frozen=True,slots=True)
class SourceContext:
    ingestion_run_id: UUID
    artifact_id: UUID
    staged_record_id: UUID
    rights_assessment_id: UUID
    rights_policy_version: str
    provider: str
    dataset_release: str
    adapter_name: str
    adapter_version: str
    artifact_sha256: str
    artifact_uri: str
    source_namespace: str
    source_identifier: str
    record_payload_sha256: str
    parser_version: str
    parameters: Mapping[str,Any]=field(default_factory=dict)
    reference_context: Mapping[str,Any]|None=None
    rights_status: str="VERIFIED"
    context_id: UUID=field(default_factory=uuid4)
    captured_at: datetime=field(default_factory=lambda:__import__("datetime").datetime.now(__import__("datetime").timezone.utc))
    def __post_init__(self):
        for name in ("rights_policy_version","provider","dataset_release","adapter_name","adapter_version","artifact_uri","source_namespace","source_identifier","parser_version","rights_status"): _nonempty(getattr(self,name),name)
        for name in ("artifact_sha256","record_payload_sha256"):
            d=getattr(self,name)
            if len(d)!=64 or any(c not in "0123456789abcdef" for c in d): raise AssertionValidationError(f"invalid_{name}")
        _aware(self.captured_at,"captured_at"); _json(self.parameters); _json(self.reference_context)

@dataclass(frozen=True,slots=True)
class Assertion:
    assertion_type: str
    kind: AssertionKind
    applicability: AssertionApplicability
    value_state: AssertionValueState
    value: Mapping[str,Any]|None
    created_by: str
    object_id: UUID|None=None
    annotation_id: UUID|None=None
    source_context_id: UUID|None=None
    run_manifest_id: UUID|None=None
    reason_code: str|None=None
    taxonomy_version: str="genomiq-assertion-v1"
    assertion_id: UUID=field(default_factory=uuid4)
    created_at: datetime=field(default_factory=lambda:__import__("datetime").datetime.now(__import__("datetime").timezone.utc))
    def __post_init__(self):
        _nonempty(self.assertion_type,"assertion_type"); _nonempty(self.created_by,"created_by"); _nonempty(self.taxonomy_version,"taxonomy_version")
        if (self.object_id is None)==(self.annotation_id is None): raise AssertionValidationError("exactly_one_assertion_subject_required")
        if self.value_state in (AssertionValueState.PRESENT,AssertionValueState.ZERO):
            if self.value is None: raise AssertionValidationError("assertion_value_required")
        elif self.value is not None: raise AssertionValidationError("assertion_value_forbidden_for_empty_state")
        if self.value_state in (AssertionValueState.UNSUPPORTED,AssertionValueState.AMBIGUOUS,AssertionValueState.CONFLICTING,AssertionValueState.ERROR) and not (self.reason_code and self.reason_code.strip()): raise AssertionValidationError("assertion_reason_code_required")
        if self.kind is AssertionKind.SOURCE_ASSERTION and self.source_context_id is None: raise AssertionValidationError("source_assertion_requires_source_context")
        if self.kind is AssertionKind.COMPUTED and self.run_manifest_id is None: raise AssertionValidationError("computed_assertion_requires_run_manifest")
        if self.reason_code is not None: _nonempty(self.reason_code,"reason_code")
        _aware(self.created_at,"created_at"); _json(self.value)

@dataclass(frozen=True,slots=True)
class Evidence:
    evidence_type: EvidenceType
    availability: EvidenceAvailability
    media_type: str
    captured_by: str
    content_sha256: str|None=None
    content_locator: str|None=None
    payload: Mapping[str,Any]|None=None
    source_context_id: UUID|None=None
    evidence_id: UUID=field(default_factory=uuid4)
    captured_at: datetime=field(default_factory=lambda:__import__("datetime").datetime.now(__import__("datetime").timezone.utc))
    def __post_init__(self):
        _nonempty(self.media_type,"media_type"); _nonempty(self.captured_by,"captured_by"); _aware(self.captured_at,"captured_at")
        if self.content_sha256 is not None and (len(self.content_sha256)!=64 or any(c not in "0123456789abcdef" for c in self.content_sha256)): raise AssertionValidationError("invalid_evidence_sha256")
        if self.availability is EvidenceAvailability.STORED and not self.content_sha256: raise AssertionValidationError("stored_evidence_requires_digest")
        if self.availability is EvidenceAvailability.RESTRICTED and self.payload is not None: raise AssertionValidationError("restricted_evidence_cannot_store_payload")
        if self.availability is EvidenceAvailability.NOT_CAPTURED and (self.payload is not None or self.content_sha256 is not None): raise AssertionValidationError("not_captured_evidence_cannot_have_content")
        _json(self.payload)

@dataclass(frozen=True,slots=True)
class EvidenceLink:
    assertion_id: UUID
    evidence_id: UUID
    relation: EvidenceRelation
    ordinal: int=1
    note: str|None=None
    link_id: UUID=field(default_factory=uuid4)
    def __post_init__(self):
        if self.ordinal<1: raise AssertionValidationError("evidence_link_ordinal_must_be_positive")
        if self.note is not None: _nonempty(self.note,"evidence_link_note")

@dataclass(frozen=True,slots=True)
class AssertionRelation:
    subject_assertion_id: UUID
    object_assertion_id: UUID
    relation: AssertionRelationType
    created_by: str
    reason_code: str
    relation_id: UUID=field(default_factory=uuid4)
    created_at: datetime=field(default_factory=lambda:__import__("datetime").datetime.now(__import__("datetime").timezone.utc))
    def __post_init__(self):
        if self.subject_assertion_id==self.object_assertion_id: raise AssertionValidationError("self_assertion_relation_forbidden")
        _nonempty(self.created_by,"created_by"); _nonempty(self.reason_code,"reason_code"); _aware(self.created_at,"created_at")

def evidence_digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()
