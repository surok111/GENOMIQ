"""Versioned source-ingestion contracts and adapter boundary."""
from __future__ import annotations
import hashlib, json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any, Iterable, Mapping, Protocol
from uuid import UUID, uuid4

class IngestionValidationError(ValueError): pass
class IngestionStatus(StrEnum):
    CREATED="CREATED"; FETCHING="FETCHING"; STAGING="STAGING"; VALIDATING="VALIDATING"
    READY="READY"; REJECTED="REJECTED"; FAILED="FAILED"
_TRANSITIONS = {
    IngestionStatus.CREATED:{IngestionStatus.FETCHING,IngestionStatus.FAILED},
    IngestionStatus.FETCHING:{IngestionStatus.STAGING,IngestionStatus.FAILED},
    IngestionStatus.STAGING:{IngestionStatus.VALIDATING,IngestionStatus.FAILED},
    IngestionStatus.VALIDATING:{IngestionStatus.READY,IngestionStatus.REJECTED,IngestionStatus.FAILED},
}
def validate_transition(current: IngestionStatus,target: IngestionStatus)->None:
    if target not in _TRANSITIONS.get(current,set()):
        raise IngestionValidationError(f"invalid_ingestion_transition:{current.value}->{target.value}")
def _json_bytes(value: Mapping[str,Any])->bytes:
    try:return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
    except (TypeError,ValueError) as exc:raise IngestionValidationError("payload_must_be_finite_json") from exc
@dataclass(frozen=True,slots=True)
class SourceReleaseRef:
    dataset_id:UUID; release_id:UUID; rights_assessment_id:UUID; rights_policy_version:str
    def __post_init__(self):
        if not self.rights_policy_version.strip():raise IngestionValidationError("rights_policy_version_required")
@dataclass(frozen=True,slots=True)
class IngestionManifest:
    source:SourceReleaseRef; adapter_name:str; adapter_version:str; requested_by:str; purpose:str
    run_id:UUID=field(default_factory=uuid4)
    created_at:datetime=field(default_factory=lambda:datetime.now(timezone.utc))
    parameters:Mapping[str,Any]=field(default_factory=dict)
    def __post_init__(self):
        for k in ("adapter_name","adapter_version","requested_by","purpose"):
            if not getattr(self,k).strip():raise IngestionValidationError(f"{k}_required")
        if self.created_at.tzinfo is None:raise IngestionValidationError("created_at_must_be_timezone_aware")
        _json_bytes(self.parameters)
@dataclass(frozen=True,slots=True)
class ArtifactManifest:
    source_uri:str; media_type:str; byte_size:int; sha256:str; retrieved_at:datetime
    artifact_id:UUID=field(default_factory=uuid4)
    def __post_init__(self):
        if not self.source_uri.strip() or not self.media_type.strip():raise IngestionValidationError("artifact_source_and_media_type_required")
        if self.byte_size<0:raise IngestionValidationError("artifact_byte_size_negative")
        if len(self.sha256)!=64 or any(c not in "0123456789abcdef" for c in self.sha256):raise IngestionValidationError("artifact_sha256_invalid")
        if self.retrieved_at.tzinfo is None:raise IngestionValidationError("retrieved_at_must_be_timezone_aware")
@dataclass(frozen=True,slots=True)
class ParsedSourceRecord:
    source_identifier:str; payload:Mapping[str,Any]; ordinal:int; record_id:UUID=field(default_factory=uuid4)
    def __post_init__(self):
        if not self.source_identifier.strip():raise IngestionValidationError("source_identifier_required")
        if self.ordinal<1:raise IngestionValidationError("record_ordinal_must_be_positive")
        _json_bytes(self.payload)
    @property
    def payload_sha256(self)->str:return hashlib.sha256(_json_bytes(self.payload)).hexdigest()
class SourceAdapter(Protocol):
    name:str; version:str
    def parse(self,artifact:bytes)->Iterable[ParsedSourceRecord]:...
def artifact_manifest(*,source_uri:str,media_type:str,content:bytes,retrieved_at:datetime)->ArtifactManifest:
    return ArtifactManifest(source_uri,media_type,len(content),hashlib.sha256(content).hexdigest(),retrieved_at)
