"""Typed, non-clinical annotation contracts for GENOMIQ Reference Core."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum
from typing import Any, Mapping
from uuid import UUID, uuid4


TAXONOMY_VERSION = "genomiq-annotation-v1"


class AnnotationCategory(StrEnum):
    GENE_CONTEXT = "gene_context"
    TRANSCRIPT_CONTEXT = "transcript_context"
    FUNCTIONAL_CONSEQUENCE = "functional_consequence"
    PROTEIN_CONSEQUENCE = "protein_consequence"
    POPULATION_FREQUENCY = "population_frequency"
    POPULATION_SPECIFIC_FREQUENCY = "population_specific_frequency"
    DATABASE_ASSERTION = "database_assertion"
    RESEARCH_EVIDENCE = "research_evidence"
    PREDICTION = "prediction"
    GENOMIC_CONTEXT = "genomic_context"
    SOURCE_METADATA = "source_metadata"


class AnnotationKind(StrEnum):
    OBSERVED = "OBSERVED"
    COMPUTED = "COMPUTED"
    SOURCE_ASSERTION = "SOURCE_ASSERTION"
    CURATED = "CURATED"


class Applicability(StrEnum):
    APPLICABLE = "APPLICABLE"
    CONDITIONAL = "CONDITIONAL"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    UNRESOLVED = "UNRESOLVED"


class ValueState(StrEnum):
    PRESENT = "PRESENT"
    ZERO = "ZERO"
    UNKNOWN = "UNKNOWN"
    NOT_REPORTED = "NOT_REPORTED"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    NOT_FOUND = "NOT_FOUND"
    NOT_ASSESSED = "NOT_ASSESSED"
    UNSUPPORTED = "UNSUPPORTED"
    AMBIGUOUS = "AMBIGUOUS"
    CONFLICTING = "CONFLICTING"
    ERROR = "ERROR"


_VALUE_STATES = {ValueState.PRESENT, ValueState.ZERO}
_REASON_STATES = {
    ValueState.UNSUPPORTED, ValueState.AMBIGUOUS,
    ValueState.CONFLICTING, ValueState.ERROR,
}


@dataclass(frozen=True, slots=True)
class AnnotationProvenance:
    source_namespace: str | None = None
    source_release: str | None = None
    artifact_sha256: str | None = None
    method: str | None = None
    method_version: str | None = None
    parameters: Mapping[str, Any] | None = None
    reference_context: Mapping[str, Any] | None = None
    run_id: UUID | None = None

    def __post_init__(self) -> None:
        for name in ("source_namespace", "source_release", "method", "method_version"):
            value = getattr(self, name)
            if value is not None and not value.strip():
                raise ValueError(f"empty_provenance_{name}")
        if self.artifact_sha256 is not None:
            digest = self.artifact_sha256
            if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
                raise ValueError("invalid_artifact_sha256")


@dataclass(frozen=True, slots=True)
class AnnotationItem:
    object_id: UUID
    category: AnnotationCategory
    kind: AnnotationKind
    applicability: Applicability
    state: ValueState
    value: Mapping[str, Any] | None
    provenance: AnnotationProvenance
    reason_code: str | None = None
    taxonomy_version: str = TAXONOMY_VERSION
    annotation_id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        if not self.taxonomy_version.strip():
            raise ValueError("taxonomy_version_required")
        if self.state in _VALUE_STATES and (self.value is None or not self.value):
            raise ValueError("annotation_value_required_for_present_state")
        if self.state not in _VALUE_STATES and self.value is not None:
            raise ValueError("annotation_value_forbidden_for_non_present_state")
        if self.state is ValueState.ZERO:
            numeric = self.value.get("number") if self.value else None
            if isinstance(numeric, bool) or not isinstance(numeric, (int, Decimal)):
                raise ValueError("zero_state_requires_numeric_number")
            if numeric != 0:
                raise ValueError("zero_state_requires_exact_zero")
        if self.state in _REASON_STATES and not (self.reason_code and self.reason_code.strip()):
            raise ValueError("reason_code_required_for_state")
        if self.reason_code is not None and not self.reason_code.strip():
            raise ValueError("empty_reason_code")
        _validate_json_value(self.value)
        _validate_json_value(self.provenance.parameters)
        _validate_json_value(self.provenance.reference_context)


def _validate_json_value(value: Any) -> None:
    """Reject floats and non-JSON values; decimals are encoded as strings by callers."""
    if value is None or isinstance(value, (str, int, bool)):
        return
    if isinstance(value, float):
        raise ValueError("binary_float_not_allowed_in_annotation_payload")
    if isinstance(value, Decimal):
        raise ValueError("decimal_must_be_encoded_as_canonical_string")
    if isinstance(value, list) or isinstance(value, tuple):
        for item in value:
            _validate_json_value(item)
        return
    if isinstance(value, Mapping):
        if any(not isinstance(key, str) for key in value):
            raise ValueError("annotation_payload_keys_must_be_strings")
        for item in value.values():
            _validate_json_value(item)
        return
    raise ValueError("unsupported_annotation_payload_value")
