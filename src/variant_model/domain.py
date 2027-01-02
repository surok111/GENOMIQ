"""Immutable source-level VCF model values.

This package models parsed source data. It does not decode files, normalize
alleles, annotate variants, or replace the canonical genomic-object registry.
The parser adapter is intentionally implemented elsewhere.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from hashlib import sha256
from math import comb, isfinite
from typing import TypeAlias
from uuid import UUID

from genomic_domain import ReferenceContext


class ModelValidationError(ValueError):
    """A source-model value violates a structural invariant."""


class RecordStatus(StrEnum):
    VALID = "VALID"
    PARTIAL = "PARTIAL"
    INVALID = "INVALID"
    UNRESOLVED = "UNRESOLVED"
    UNSUPPORTED = "UNSUPPORTED"
    NOT_ASSESSED = "NOT_ASSESSED"
    ERROR = "ERROR"


class ValueState(StrEnum):
    PRESENT = "PRESENT"
    MISSING = "MISSING"
    UNKNOWN = "UNKNOWN"
    NOT_REPORTED = "NOT_REPORTED"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    NOT_ASSESSED = "NOT_ASSESSED"
    UNSUPPORTED = "UNSUPPORTED"
    AMBIGUOUS = "AMBIGUOUS"
    ERROR = "ERROR"


class DiagnosticSeverity(StrEnum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


class DiagnosticScope(StrEnum):
    FILE = "FILE"
    HEADER = "HEADER"
    RECORD = "RECORD"
    ALLELE = "ALLELE"
    SAMPLE = "SAMPLE"
    FIELD = "FIELD"


class HeaderFieldKind(StrEnum):
    INFO = "INFO"
    FORMAT = "FORMAT"
    FILTER = "FILTER"
    ALT = "ALT"
    CONTIG = "contig"


class NumberKind(StrEnum):
    FIXED = "FIXED"
    A = "A"
    R = "R"
    G = "G"
    LA = "LA"
    LR = "LR"
    LG = "LG"
    P = "P"
    M = "M"
    VARIABLE = "VARIABLE"
    UNKNOWN = "UNKNOWN"


Scalar: TypeAlias = str | int | float | bool | None
TypedValue: TypeAlias = Scalar | tuple[Scalar, ...]


def _nonempty(value: str, name: str) -> None:
    if not isinstance(value, str) or not value:
        raise ModelValidationError(f"{name}_required")


def _nonnegative(value: int, name: str, *, minimum: int = 0) -> None:
    if type(value) is not int or value < minimum:
        raise ModelValidationError(f"{name}_must_be_integer_gte_{minimum}")


def _utc(value: datetime, name: str) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ModelValidationError(f"{name}_must_be_timezone_aware")


def _tuple(value: object, name: str) -> None:
    if not isinstance(value, tuple):
        raise ModelValidationError(f"{name}_must_be_immutable_tuple")


def _value_count(value: "VCFFieldValue") -> int | None:
    if value.observed_count is not None:
        return value.observed_count
    if value.state != ValueState.PRESENT:
        return None
    if isinstance(value.typed_value, tuple):
        return len(value.typed_value)
    return 1


@dataclass(frozen=True, slots=True)
class SourceArtifact:
    """Identity metadata for original bytes; storage is a separate boundary, not implemented here."""

    artifact_id: UUID
    sha256_hex: str
    byte_size: int
    format_name: str = "VCF"
    compression: str | None = None
    original_filename: str | None = None
    imported_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        if not isinstance(self.artifact_id, UUID):
            raise ModelValidationError("artifact_id_must_be_uuid")
        if not isinstance(self.sha256_hex, str) or len(self.sha256_hex) != 64 or any(c not in "0123456789abcdef" for c in self.sha256_hex):
            raise ModelValidationError("artifact_sha256_must_be_lowercase_sha256")
        _nonnegative(self.byte_size, "byte_size")
        _nonempty(self.format_name, "format_name")
        if self.compression is not None and not isinstance(self.compression, str):
            raise ModelValidationError("artifact_compression_must_be_string")
        if self.original_filename is not None and not isinstance(self.original_filename, str):
            raise ModelValidationError("artifact_filename_must_be_string")
        _utc(self.imported_at, "imported_at")

    @property
    def digest(self) -> str:
        return self.sha256_hex


@dataclass(frozen=True, slots=True)
class NumberSpec:
    """VCF Number declaration, retaining its exact source token."""

    raw: str
    kind: NumberKind
    count: int | None = None

    def __post_init__(self) -> None:
        _nonempty(self.raw, "number_raw")
        if not isinstance(self.kind, NumberKind):
            raise ModelValidationError("number_kind_invalid")
        if self.kind == NumberKind.FIXED:
            _nonnegative(self.count, "number_count")
            if self.raw != str(self.count):
                raise ModelValidationError("number_fixed_token_mismatch")
        elif self.count is not None:
            raise ModelValidationError("number_count_only_valid_for_fixed")
        symbolic_tokens = {
            NumberKind.A: "A",
            NumberKind.R: "R",
            NumberKind.G: "G",
            NumberKind.LA: "LA",
            NumberKind.LR: "LR",
            NumberKind.LG: "LG",
            NumberKind.P: "P",
            NumberKind.M: "M",
            NumberKind.VARIABLE: ".",
        }
        expected_token = symbolic_tokens.get(self.kind)
        if expected_token is not None and self.raw != expected_token:
            raise ModelValidationError("number_symbolic_token_mismatch")
        if self.kind == NumberKind.UNKNOWN and (
            self.raw in symbolic_tokens.values()
            or (self.raw.isascii() and self.raw.isdecimal())
        ):
            raise ModelValidationError("number_unknown_token_is_recognized")

    @classmethod
    def from_token(cls, token: str) -> "NumberSpec":
        if not isinstance(token, str) or not token:
            return cls(str(token), NumberKind.UNKNOWN)
        if token.isascii() and token.isdecimal():
            return cls(token, NumberKind.FIXED, int(token))
        kinds = {
            "A": NumberKind.A,
            "R": NumberKind.R,
            "G": NumberKind.G,
            "LA": NumberKind.LA,
            "LR": NumberKind.LR,
            "LG": NumberKind.LG,
            "P": NumberKind.P,
            "M": NumberKind.M,
            ".": NumberKind.VARIABLE,
        }
        return cls(token, kinds.get(token, NumberKind.UNKNOWN))

    def expected_count(self, *, alt_count: int, ploidy: int | None = None) -> int | None:
        """Return expected value count when VCF metadata makes it computable."""
        _nonnegative(alt_count, "alt_count")
        if self.kind == NumberKind.FIXED:
            return self.count
        if self.kind == NumberKind.A:
            return alt_count
        if self.kind == NumberKind.R:
            return alt_count + 1
        if self.kind == NumberKind.G:
            if ploidy is None:
                return None
            _nonnegative(ploidy, "ploidy", minimum=1)
            allele_count = alt_count + 1
            return comb(allele_count + ploidy - 1, ploidy)
        return None


@dataclass(frozen=True, slots=True)
class HeaderFieldDefinition:
    """One typed header declaration plus its exact original declaration line."""

    kind: HeaderFieldKind
    field_id: str
    raw_declaration: bytes
    number: NumberSpec | None = None
    type_token: str | None = None
    description: str | None = None
    source_order: int = 0
    attributes: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.kind, HeaderFieldKind):
            raise ModelValidationError("header_field_kind_invalid")
        _nonempty(self.field_id, "header_field_id")
        if not isinstance(self.raw_declaration, bytes):
            raise ModelValidationError("raw_declaration_must_be_bytes")
        if self.number is not None and not isinstance(self.number, NumberSpec):
            raise ModelValidationError("header_number_must_be_number_spec")
        if self.type_token is not None and not isinstance(self.type_token, str):
            raise ModelValidationError("header_type_token_must_be_string")
        if self.description is not None and not isinstance(self.description, str):
            raise ModelValidationError("header_description_must_be_string")
        _nonnegative(self.source_order, "source_order")
        _tuple(self.attributes, "header_attributes")
        if any(not isinstance(item, tuple) or len(item) != 2
               or not isinstance(item[0], str) or not isinstance(item[1], str)
               for item in self.attributes):
            raise ModelValidationError("header_attributes_must_be_string_pairs")
        keys = [key for key, _ in self.attributes]
        if len(keys) != len(set(keys)):
            raise ModelValidationError("duplicate_header_attribute_key")


@dataclass(frozen=True, slots=True)
class VCFHeader:
    """Immutable parsed header; raw lines preserve source order and spelling."""

    fileformat: str
    raw_lines: tuple[bytes, ...]
    columns: tuple[str, ...]
    sample_ids: tuple[str, ...] = ()
    definitions: tuple[HeaderFieldDefinition, ...] = ()

    def __post_init__(self) -> None:
        _nonempty(self.fileformat, "fileformat")
        for value, name in ((self.raw_lines, "header_raw_lines"),
                            (self.columns, "header_columns"),
                            (self.sample_ids, "header_sample_ids"),
                            (self.definitions, "header_definitions")):
            _tuple(value, name)
        if not self.raw_lines or any(not isinstance(line, bytes) for line in self.raw_lines):
            raise ModelValidationError("header_raw_lines_required_as_bytes")
        if len(self.columns) < 8:
            raise ModelValidationError("vcf_header_requires_eight_fixed_columns")
        fixed = ("#CHROM", "POS", "ID", "REF", "ALT", "QUAL", "FILTER", "INFO")
        if self.columns[:8] != fixed:
            raise ModelValidationError("vcf_fixed_header_columns_mismatch")
        if len(self.columns) == 8:
            expected_samples: tuple[str, ...] = ()
        else:
            if self.columns[8] != "FORMAT":
                raise ModelValidationError("vcf_format_column_missing")
            expected_samples = self.columns[9:]
            if not expected_samples:
                raise ModelValidationError("vcf_format_column_requires_at_least_one_sample")
        if any(not isinstance(sample_id, str) or not sample_id for sample_id in expected_samples):
            raise ModelValidationError("sample_ids_must_be_nonempty_strings")
        if tuple(self.sample_ids) != tuple(expected_samples):
            raise ModelValidationError("sample_ids_must_match_header_column_order")
        if any(not isinstance(column, str) or not column for column in self.columns[:8]):
            raise ModelValidationError("vcf_header_columns_must_be_nonempty_strings")
        if len(set(self.sample_ids)) != len(self.sample_ids):
            raise ModelValidationError("duplicate_sample_id")
        if any(not isinstance(item, HeaderFieldDefinition) for item in self.definitions):
            raise ModelValidationError("header_definitions_must_be_header_field_definitions")

    @property
    def sample_count(self) -> int:
        return len(self.sample_ids)

    @property
    def digest(self) -> str:
        return sha256(b"".join(self.raw_lines)).hexdigest()

    def definitions_for(self, kind: HeaderFieldKind, field_id: str) -> tuple[HeaderFieldDefinition, ...]:
        return tuple(
            item for item in self.definitions
            if item.kind == kind and item.field_id == field_id
        )


@dataclass(frozen=True, slots=True)
class Diagnostic:
    code: str
    severity: DiagnosticSeverity
    scope: DiagnosticScope
    message: str
    record_index: int | None = None
    line_number: int | None = None
    sample_id: str | None = None
    field_id: str | None = None
    alt_index: int | None = None
    raw_value: str | None = None
    processing_impact: str | None = None

    def __post_init__(self) -> None:
        _nonempty(self.code, "diagnostic_code")
        _nonempty(self.message, "diagnostic_message")
        if not isinstance(self.severity, DiagnosticSeverity) or not isinstance(self.scope, DiagnosticScope):
            raise ModelValidationError("diagnostic_classification_invalid")
        if self.record_index is not None:
            _nonnegative(self.record_index, "record_index", minimum=1)
        if self.line_number is not None:
            _nonnegative(self.line_number, "line_number", minimum=1)
        if self.alt_index is not None:
            _nonnegative(self.alt_index, "alt_index", minimum=1)
        for value, name in (
            (self.sample_id, "diagnostic_sample_id"),
            (self.field_id, "diagnostic_field_id"),
        ):
            if value is not None:
                _nonempty(value, name)
        for value, name in (
            (self.raw_value, "diagnostic_raw_value"),
            (self.processing_impact, "diagnostic_processing_impact"),
        ):
            if value is not None and not isinstance(value, str):
                raise ModelValidationError(f"{name}_must_be_string")


@dataclass(frozen=True, slots=True)
class VCFFieldValue:
    """A parsed value never discards the raw source token or its state."""

    field_id: str
    raw_value: str | None
    state: ValueState
    typed_value: TypedValue = None
    observed_count: int | None = None

    def __post_init__(self) -> None:
        _nonempty(self.field_id, "field_id")
        if not isinstance(self.state, ValueState):
            raise ModelValidationError("field_value_state_invalid")
        if self.state == ValueState.PRESENT and self.raw_value is None:
            raise ModelValidationError("present_field_requires_raw_value")
        if self.raw_value is not None and not isinstance(self.raw_value, str):
            raise ModelValidationError("raw_field_value_must_be_string")
        if self.observed_count is not None:
            _nonnegative(self.observed_count, "observed_count")
        if self.state == ValueState.PRESENT and isinstance(self.typed_value, tuple):
            if self.observed_count is not None and self.observed_count != len(self.typed_value):
                raise ModelValidationError("observed_count_must_match_typed_tuple_length")
        if self.state != ValueState.PRESENT and self.typed_value is not None:
            raise ModelValidationError("non_present_field_cannot_have_typed_value")
        values = self.typed_value if isinstance(self.typed_value, tuple) else (self.typed_value,)
        if any(isinstance(item, float) and not isfinite(item) for item in values):
            raise ModelValidationError("non_finite_typed_value_not_allowed")
        if any(item is not None and type(item) not in (str, int, float, bool) for item in values):
            raise ModelValidationError("typed_value_must_be_scalar_or_tuple_of_scalars")


@dataclass(frozen=True, slots=True)
class GenotypeCall:
    """One sample's GT; allele indexes always refer to the original ALT order."""

    sample_id: str
    raw_gt: str | None
    allele_indices: tuple[int | None, ...] = ()
    separators: tuple[str, ...] = ()
    phase_set: str | None = None

    def __post_init__(self) -> None:
        _nonempty(self.sample_id, "sample_id")
        _tuple(self.allele_indices, "gt_allele_indices")
        _tuple(self.separators, "gt_separators")
        if self.phase_set is not None:
            _nonempty(self.phase_set, "phase_set")
        if self.raw_gt is not None and not isinstance(self.raw_gt, str):
            raise ModelValidationError("raw_gt_must_be_string_or_none")
        if self.raw_gt == "":
            raise ModelValidationError("raw_gt_must_not_be_empty")
        if self.raw_gt is None:
            if self.allele_indices or self.separators:
                raise ModelValidationError("missing_gt_cannot_have_allele_indexes")
            return
        if not self.allele_indices:
            raise ModelValidationError("present_gt_requires_allele_indexes")
        if len(self.separators) != len(self.allele_indices) - 1:
            raise ModelValidationError("gt_separator_count_mismatch")
        if any(separator not in {"/", "|"} for separator in self.separators):
            raise ModelValidationError("invalid_gt_separator")
        if any(index is not None and (type(index) is not int or index < 0)
               for index in self.allele_indices):
            raise ModelValidationError("gt_allele_index_must_be_nonnegative_or_missing")
        rendered = ("." if self.allele_indices[0] is None else str(self.allele_indices[0]))
        for separator, index in zip(self.separators, self.allele_indices[1:]):
            rendered += separator + ("." if index is None else str(index))
        if rendered != self.raw_gt:
            raise ModelValidationError("gt_raw_and_parsed_values_disagree")

    @property
    def ploidy(self) -> int:
        return len(self.allele_indices)

    @property
    def phased(self) -> bool | None:
        if not self.separators:
            return None
        if all(item == "|" for item in self.separators):
            return True
        if all(item == "/" for item in self.separators):
            return False
        return None

    def validate_alt_count(self, alt_count: int) -> tuple[Diagnostic, ...]:
        _nonnegative(alt_count, "alt_count")
        bad = tuple(index for index in self.allele_indices
                    if index is not None and index > alt_count)
        if not bad:
            return ()
        return (Diagnostic(
            code="GT_ALLELE_INDEX_OUT_OF_RANGE",
            severity=DiagnosticSeverity.ERROR,
            scope=DiagnosticScope.SAMPLE,
            message="GT references an allele index outside the original REF/ALT list.",
            sample_id=self.sample_id,
            raw_value=self.raw_gt,
            processing_impact="This sample genotype cannot be interpreted; sibling records may remain processable.",
        ),)


@dataclass(frozen=True, slots=True)
class SampleCall:
    sample_id: str
    raw_column: str
    format_values: tuple[VCFFieldValue, ...] = ()
    genotype: GenotypeCall | None = None

    def __post_init__(self) -> None:
        _nonempty(self.sample_id, "sample_id")
        if not isinstance(self.raw_column, str):
            raise ModelValidationError("raw_sample_column_must_be_string")
        _tuple(self.format_values, "sample_format_values")
        if self.genotype is not None and not isinstance(self.genotype, GenotypeCall):
            raise ModelValidationError("sample_genotype_must_be_genotype_call")
        if self.genotype is not None and self.genotype.sample_id != self.sample_id:
            raise ModelValidationError("sample_genotype_identity_mismatch")
        if any(not isinstance(item, VCFFieldValue) for item in self.format_values):
            raise ModelValidationError("sample_format_values_must_be_vcf_field_values")
        keys = [item.field_id for item in self.format_values]
        if len(keys) != len(set(keys)):
            raise ModelValidationError("duplicate_sample_format_field")
        gt_value = next((item for item in self.format_values if item.field_id == "GT"), None)
        if (
            gt_value is not None
            and gt_value.state == ValueState.PRESENT
            and self.genotype is not None
            and gt_value.raw_value != self.genotype.raw_gt
        ):
            raise ModelValidationError("sample_gt_raw_value_must_match_genotype")


@dataclass(frozen=True, slots=True)
class VariantAllele:
    """One ALT projection; alt_index is one-based and never renumbered."""

    record_id: UUID
    alt_index: int
    alt: str
    state: RecordStatus = RecordStatus.NOT_ASSESSED
    allele_class: str | None = None

    def __post_init__(self) -> None:
        _nonnegative(self.alt_index, "alt_index", minimum=1)
        _nonempty(self.alt, "alt")
        if not isinstance(self.record_id, UUID):
            raise ModelValidationError("allele_record_id_must_be_uuid")
        if not isinstance(self.state, RecordStatus):
            raise ModelValidationError("allele_state_invalid")
        if self.allele_class is not None and not isinstance(self.allele_class, str):
            raise ModelValidationError("allele_class_must_be_string_or_none")


@dataclass(frozen=True, slots=True)
class SourceVariantRecord:
    """One immutable source record and its typed, potentially partial projection."""

    record_id: UUID
    artifact_id: UUID
    record_index: int
    line_number: int
    raw_line: bytes
    raw_fields: tuple[str, ...]
    chrom: str | None = None
    pos1: int | None = None
    ref: str | None = None
    alt_raw: str | None = None
    alt_tokens: tuple[str, ...] = ()
    info_values: tuple[VCFFieldValue, ...] = ()
    format_keys: tuple[str, ...] = ()
    sample_calls: tuple[SampleCall, ...] = ()
    status: RecordStatus = RecordStatus.NOT_ASSESSED
    diagnostics: tuple[Diagnostic, ...] = ()
    reference_context: ReferenceContext | None = None

    def __post_init__(self) -> None:
        _nonnegative(self.record_index, "record_index", minimum=1)
        _nonnegative(self.line_number, "line_number", minimum=1)
        for value, name in ((self.raw_fields, "record_raw_fields"),
                            (self.alt_tokens, "record_alt_tokens"),
                            (self.info_values, "record_info_values"),
                            (self.format_keys, "record_format_keys"),
                            (self.sample_calls, "record_sample_calls"),
                            (self.diagnostics, "record_diagnostics")):
            _tuple(value, name)
        if not isinstance(self.record_id, UUID) or not isinstance(self.artifact_id, UUID):
            raise ModelValidationError("record_and_artifact_ids_must_be_uuid")
        if not isinstance(self.raw_line, bytes):
            raise ModelValidationError("raw_line_must_be_bytes")
        if len(self.raw_fields) < 8:
            raise ModelValidationError("vcf_source_record_requires_eight_fixed_fields")
        if any(not isinstance(item, str) for item in self.raw_fields):
            raise ModelValidationError("raw_fields_must_be_strings")
        if self.alt_raw is not None and not isinstance(self.alt_raw, str):
            raise ModelValidationError("raw_alt_must_be_string_or_none")
        if self.pos1 is not None:
            _nonnegative(self.pos1, "pos1", minimum=1)
        if self.chrom is not None:
            _nonempty(self.chrom, "chrom")
        if self.ref is not None:
            _nonempty(self.ref, "ref")
        if self.alt_raw is None and self.alt_tokens:
            raise ModelValidationError("alt_tokens_require_raw_alt")
        if self.alt_raw == "." and self.alt_tokens:
            raise ModelValidationError("reference_block_or_sites_only_alt_has_no_alt_projection")
        if self.alt_raw not in (None, ".") and tuple(self.alt_raw.split(",")) != self.alt_tokens:
            raise ModelValidationError("alt_tokens_must_match_original_alt_field")
        if not isinstance(self.status, RecordStatus):
            raise ModelValidationError("record_status_invalid")
        if any(not isinstance(item, str) or not item for item in self.format_keys):
            raise ModelValidationError("format_keys_must_be_nonempty_strings")
        if any(not isinstance(item, VCFFieldValue) for item in self.info_values):
            raise ModelValidationError("record_info_values_must_be_vcf_field_values")
        if any(not isinstance(item, SampleCall) for item in self.sample_calls):
            raise ModelValidationError("record_sample_calls_must_be_sample_calls")
        if any(not isinstance(item, Diagnostic) for item in self.diagnostics):
            raise ModelValidationError("record_diagnostics_must_be_diagnostics")
        if self.reference_context is not None and not isinstance(self.reference_context, ReferenceContext):
            raise ModelValidationError("record_reference_context_must_be_reference_context")
        if len(set(self.format_keys)) != len(self.format_keys):
            raise ModelValidationError("duplicate_format_key")
        if len({item.sample_id for item in self.sample_calls}) != len(self.sample_calls):
            raise ModelValidationError("duplicate_sample_call")
        if len({item.field_id for item in self.info_values}) != len(self.info_values):
            raise ModelValidationError("duplicate_info_field")

    def allele_projections(
        self, states: tuple[RecordStatus, ...] | None = None
    ) -> tuple[VariantAllele, ...]:
        """Create linked ALT projections without inheriting record-wide failure."""
        if self.alt_raw == ".":
            return ()
        _states = states if states is not None else (RecordStatus.NOT_ASSESSED,) * len(self.alt_tokens)
        _tuple(_states, "allele_projection_states")
        if len(_states) != len(self.alt_tokens):
            raise ModelValidationError("allele_projection_state_count_mismatch")
        return tuple(
            VariantAllele(
                record_id=self.record_id,
                alt_index=index,
                alt=alt,
                state=_states[index - 1],
            )
            for index, alt in enumerate(self.alt_tokens, start=1)
        )

    def validate_against_header(self, header: VCFHeader) -> tuple[Diagnostic, ...]:
        """Return binding diagnostics; never repair the record or header."""
        findings: list[Diagnostic] = []
        if len(self.raw_fields) != len(header.columns):
            findings.append(Diagnostic(
                code="HEADER_RECORD_COLUMN_COUNT_MISMATCH",
                severity=DiagnosticSeverity.ERROR,
                scope=DiagnosticScope.RECORD,
                message="Record column count does not match the VCF header.",
                record_index=self.record_index,
                line_number=self.line_number,
                processing_impact="The record must not be interpreted as schema-conformant.",
            ))
        actual_samples = tuple(item.sample_id for item in self.sample_calls)
        if actual_samples != header.sample_ids:
            findings.append(Diagnostic(
                code="HEADER_RECORD_SAMPLE_MISMATCH",
                severity=DiagnosticSeverity.ERROR,
                scope=DiagnosticScope.RECORD,
                message="Record sample columns do not match the header sample list and order.",
                record_index=self.record_index,
                line_number=self.line_number,
                processing_impact="Sample-specific values cannot be safely bound to header identities.",
            ))
        format_definitions = {
            item.field_id: header.definitions_for(HeaderFieldKind.FORMAT, item.field_id)
            for item in header.definitions if item.kind == HeaderFieldKind.FORMAT
        }
        declared_format = set(format_definitions)
        for field_id in self.format_keys:
            if field_id not in declared_format:
                findings.append(Diagnostic(
                    code="FORMAT_FIELD_UNDECLARED",
                    severity=DiagnosticSeverity.WARNING,
                    scope=DiagnosticScope.FIELD,
                    message="FORMAT field is not declared in the header.",
                    record_index=self.record_index,
                    line_number=self.line_number,
                    field_id=field_id,
                    processing_impact="Field is preserved but must not receive invented semantics.",
                ))
        info_definitions = {
            item.field_id: header.definitions_for(HeaderFieldKind.INFO, item.field_id)
            for item in header.definitions if item.kind == HeaderFieldKind.INFO
        }
        declared_info = set(info_definitions)
        for value in self.info_values:
            if value.field_id not in declared_info:
                findings.append(Diagnostic(
                    code="INFO_FIELD_UNDECLARED",
                    severity=DiagnosticSeverity.WARNING,
                    scope=DiagnosticScope.FIELD,
                    message="INFO field is not declared in the header.",
                    record_index=self.record_index,
                    line_number=self.line_number,
                    field_id=value.field_id,
                    raw_value=value.raw_value,
                    processing_impact="Field is preserved but must not receive invented semantics.",
                ))
                continue
            definitions = info_definitions[value.field_id]
            if len(definitions) > 1:
                findings.append(Diagnostic(
                    code="HEADER_INFO_DEFINITION_AMBIGUOUS",
                    severity=DiagnosticSeverity.ERROR,
                    scope=DiagnosticScope.FIELD,
                    message="INFO field has multiple header declarations.",
                    record_index=self.record_index,
                    line_number=self.line_number,
                    field_id=value.field_id,
                    processing_impact="The field declaration cannot be selected safely.",
                ))
                continue
            number = definitions[0].number
            observed = _value_count(value)
            expected = number.expected_count(alt_count=len(self.alt_tokens)) if number else None
            if expected is not None and observed is not None and expected != observed:
                findings.append(Diagnostic(
                    code="INFO_CARDINALITY_MISMATCH",
                    severity=DiagnosticSeverity.ERROR,
                    scope=DiagnosticScope.FIELD,
                    message="INFO value count does not match its declared Number.",
                    record_index=self.record_index,
                    line_number=self.line_number,
                    field_id=value.field_id,
                    raw_value=value.raw_value,
                    processing_impact="This field must not be projected or interpreted as schema-conformant.",
                ))
        for sample in self.sample_calls:
            sample_format_keys = tuple(value.field_id for value in sample.format_values)
            if sample_format_keys != self.format_keys:
                findings.append(Diagnostic(
                    code="SAMPLE_FORMAT_KEYS_MISMATCH",
                    severity=DiagnosticSeverity.ERROR,
                    scope=DiagnosticScope.SAMPLE,
                    message="Sample FORMAT values do not match the record FORMAT keys in count and order.",
                    record_index=self.record_index,
                    line_number=self.line_number,
                    sample_id=sample.sample_id,
                    raw_value=sample.raw_column,
                    processing_impact="Sample FORMAT values must not be bound to record keys or interpreted positionally.",
                ))
            if sample.genotype is not None:
                findings.extend(sample.genotype.validate_alt_count(len(self.alt_tokens)))
            for value in sample.format_values:
                definitions = header.definitions_for(HeaderFieldKind.FORMAT, value.field_id)
                if not definitions:
                    continue
                if len(definitions) > 1:
                    findings.append(Diagnostic(
                        code="HEADER_FORMAT_DEFINITION_AMBIGUOUS",
                        severity=DiagnosticSeverity.ERROR,
                        scope=DiagnosticScope.FIELD,
                        message="FORMAT field has multiple header declarations.",
                        record_index=self.record_index,
                        line_number=self.line_number,
                        sample_id=sample.sample_id,
                        field_id=value.field_id,
                        processing_impact="The field declaration cannot be selected safely.",
                    ))
                    continue
                number = definitions[0].number
                observed = _value_count(value)
                ploidy = sample.genotype.ploidy if sample.genotype is not None else None
                expected = number.expected_count(alt_count=len(self.alt_tokens), ploidy=ploidy) if number else None
                if expected is not None and observed is not None and expected != observed:
                    findings.append(Diagnostic(
                        code="FORMAT_CARDINALITY_MISMATCH",
                        severity=DiagnosticSeverity.ERROR,
                        scope=DiagnosticScope.FIELD,
                        message="FORMAT value count does not match its declared Number and genotype ploidy.",
                        record_index=self.record_index,
                        line_number=self.line_number,
                        sample_id=sample.sample_id,
                        field_id=value.field_id,
                        raw_value=value.raw_value,
                        processing_impact="This sample field must not be projected or interpreted as schema-conformant.",
                    ))
        return tuple(findings)


@dataclass(frozen=True, slots=True)
class ParsedVariantDocument:
    """A lightweight artifact/header envelope; records remain streamable."""

    artifact: SourceArtifact
    header: VCFHeader
    reference_context: ReferenceContext | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.artifact, SourceArtifact):
            raise ModelValidationError("parsed_variant_document_artifact_must_be_source_artifact")
        if not isinstance(self.header, VCFHeader):
            raise ModelValidationError("parsed_variant_document_header_must_be_vcf_header")
        if self.reference_context is not None and not isinstance(self.reference_context, ReferenceContext):
            raise ModelValidationError("document_reference_context_must_be_reference_context")
        if self.artifact.format_name.upper() not in {"VCF", "BCF"}:
            raise ModelValidationError("parsed_variant_document_requires_vcf_or_bcf_artifact")
