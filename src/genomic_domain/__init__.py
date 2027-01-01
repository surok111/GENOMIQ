"""Typed, non-clinical genomic object domain primitives.

This module deliberately models domain objects independently of provider IDs,
annotation assertions, sample observations, and engine execution capability.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
import math
from typing import TypeAlias
from uuid import UUID


class DomainValidationError(ValueError):
    """A typed domain value violates its declared contract."""


class ObjectType(StrEnum):
    SNV = "SNV"
    SMALL_INDEL = "SMALL_INDEL"
    MNV = "MNV"
    SV = "SV"
    CNV = "CNV"
    REPEAT_EXPANSION = "REPEAT_EXPANSION"
    HAPLOTYPE = "HAPLOTYPE"
    GENE = "GENE"
    GENOMIC_REGION = "GENOMIC_REGION"
    TRANSCRIPT = "TRANSCRIPT"
    PROTEIN = "PROTEIN"


class ObjectState(StrEnum):
    ACTIVE = "ACTIVE"
    DEPRECATED = "DEPRECATED"
    MERGED = "MERGED"
    SPLIT = "SPLIT"


class CapabilityStatus(StrEnum):
    SUPPORTED = "SUPPORTED"
    MODEL_ONLY = "MODEL_ONLY"
    PLANNED = "PLANNED"


class Applicability(StrEnum):
    APPLICABLE = "APPLICABLE"
    CONDITIONAL = "CONDITIONAL"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class RelationshipType(StrEnum):
    PART_OF = "PART_OF"
    LOCATED_IN = "LOCATED_IN"
    TRANSCRIPT_OF = "TRANSCRIPT_OF"
    PROTEIN_PRODUCT_OF = "PROTEIN_PRODUCT_OF"
    COMPONENT_OF = "COMPONENT_OF"
    MEMBER_OF = "MEMBER_OF"
    OVERLAPS = "OVERLAPS"


def _nonempty(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise DomainValidationError(f"{name}_required")


def _nonnegative(value: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise DomainValidationError(f"{name}_must_be_nonnegative_integer")


def _utc(value: datetime, name: str) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise DomainValidationError(f"{name}_must_be_timezone_aware")


@dataclass(frozen=True, slots=True)
class ReferenceContext:
    assembly_accession: str | None = None
    assembly_name: str | None = None
    sequence_accession: str | None = None
    sequence_version: str | None = None
    sequence_digest: str | None = None

    def __post_init__(self) -> None:
        for name in ("assembly_accession", "assembly_name", "sequence_accession",
                     "sequence_version", "sequence_digest"):
            value = getattr(self, name)
            if value is not None:
                _nonempty(value, name)
        if self.sequence_digest is not None and (
            len(self.sequence_digest) != 64
            or any(c not in "0123456789abcdef" for c in self.sequence_digest)
        ):
            raise DomainValidationError("sequence_digest_must_be_lowercase_sha256")
        if not self.sequence_accession and not self.sequence_digest:
            raise DomainValidationError("reference_sequence_identity_required")


@dataclass(frozen=True, slots=True)
class SequenceEdit:
    sequence_accession: str
    start0: int
    deleted_sequence: str
    inserted_sequence: str
    sequence_version: str | None = None

    def __post_init__(self) -> None:
        _nonempty(self.sequence_accession, "sequence_accession")
        _nonnegative(self.start0, "start0")
        if self.sequence_version is not None:
            _nonempty(self.sequence_version, "sequence_version")
        if not isinstance(self.deleted_sequence, str) or not isinstance(self.inserted_sequence, str):
            raise DomainValidationError("edit_alleles_must_be_strings")
        if not self.deleted_sequence and not self.inserted_sequence:
            raise DomainValidationError("empty_edit")
        for allele in (self.deleted_sequence, self.inserted_sequence):
            if any(base not in "ACGTN" for base in allele.upper()):
                raise DomainValidationError("invalid_nucleotide_alphabet")
            if allele != allele.upper():
                raise DomainValidationError("nucleotide_alleles_must_be_uppercase")

    @property
    def end0(self) -> int:
        return self.start0 + len(self.deleted_sequence)


@dataclass(frozen=True, slots=True)
class SNVRepresentation:
    edit: SequenceEdit

    def __post_init__(self) -> None:
        if len(self.edit.deleted_sequence) != 1 or len(self.edit.inserted_sequence) != 1:
            raise DomainValidationError("snv_requires_single_base_substitution")
        if self.edit.deleted_sequence == self.edit.inserted_sequence:
            raise DomainValidationError("snv_must_change_base")


@dataclass(frozen=True, slots=True)
class SmallIndelRepresentation:
    edit: SequenceEdit

    def __post_init__(self) -> None:
        if len(self.edit.deleted_sequence) == len(self.edit.inserted_sequence):
            raise DomainValidationError("small_indel_requires_length_change")


@dataclass(frozen=True, slots=True)
class MNVRepresentation:
    edit: SequenceEdit

    def __post_init__(self) -> None:
        if not self.edit.deleted_sequence or not self.edit.inserted_sequence:
            raise DomainValidationError("mnv_requires_two_nonempty_alleles")
        if len(self.edit.deleted_sequence) != len(self.edit.inserted_sequence):
            raise DomainValidationError("mnv_requires_equal_length_alleles")
        if len(self.edit.deleted_sequence) < 2:
            raise DomainValidationError("mnv_requires_at_least_two_bases")
        if self.edit.deleted_sequence == self.edit.inserted_sequence:
            raise DomainValidationError("mnv_must_change_sequence")


@dataclass(frozen=True, slots=True)
class GenomicInterval:
    sequence_accession: str
    start0: int
    end0: int

    def __post_init__(self) -> None:
        _nonempty(self.sequence_accession, "sequence_accession")
        _nonnegative(self.start0, "start0")
        _nonnegative(self.end0, "end0")
        if self.end0 <= self.start0:
            raise DomainValidationError("interval_must_be_nonempty")


class SVEventType(StrEnum):
    DELETION = "DELETION"
    DUPLICATION = "DUPLICATION"
    INSERTION = "INSERTION"
    INVERSION = "INVERSION"
    TRANSLOCATION = "TRANSLOCATION"
    BREAKEND = "BREAKEND"
    OTHER = "OTHER"


class BreakendOrientation(StrEnum):
    FORWARD = "FORWARD"
    REVERSE = "REVERSE"
    UNKNOWN = "UNKNOWN"


class PhaseStatus(StrEnum):
    PHASED = "PHASED"
    PARTIALLY_PHASED = "PARTIALLY_PHASED"
    UNPHASED = "UNPHASED"
    UNKNOWN = "UNKNOWN"


class ComponentOrderSemantics(StrEnum):
    UNORDERED = "UNORDERED"
    SOURCE_ORDERED = "SOURCE_ORDERED"
    METHOD_ORDERED = "METHOD_ORDERED"


@dataclass(frozen=True, slots=True)
class SVBreakend:
    sequence_accession: str
    position0: int
    orientation: BreakendOrientation
    uncertainty_start0: int | None = None
    uncertainty_end0: int | None = None

    def __post_init__(self) -> None:
        _nonempty(self.sequence_accession, "sequence_accession")
        _nonnegative(self.position0, "position0")
        if (self.uncertainty_start0 is None) != (self.uncertainty_end0 is None):
            raise DomainValidationError("uncertainty_bounds_must_be_paired")
        if self.uncertainty_start0 is not None:
            _nonnegative(self.uncertainty_start0, "uncertainty_start0")
            _nonnegative(self.uncertainty_end0, "uncertainty_end0")
            if self.uncertainty_end0 < self.uncertainty_start0:
                raise DomainValidationError("invalid_uncertainty_interval")
            if not self.uncertainty_start0 <= self.position0 <= self.uncertainty_end0:
                raise DomainValidationError("breakend_outside_uncertainty_interval")


@dataclass(frozen=True, slots=True)
class SVRepresentation:
    event_type: SVEventType
    breakends: tuple[SVBreakend, ...] = ()
    interval: GenomicInterval | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.event_type, SVEventType):
            raise DomainValidationError("invalid_sv_event_type")
        if not self.breakends and self.interval is None:
            raise DomainValidationError("sv_requires_breakend_or_interval")
        if self.breakends:
            expected_counts = {
                SVEventType.DELETION: {2},
                SVEventType.DUPLICATION: {2},
                SVEventType.INSERTION: {1, 2},
                SVEventType.INVERSION: {2},
                SVEventType.TRANSLOCATION: {2},
                SVEventType.BREAKEND: {1},
            }
            allowed = expected_counts.get(self.event_type)
            if (allowed is not None and len(self.breakends) not in allowed) or (
                self.event_type == SVEventType.OTHER and len(self.breakends) < 1
            ):
                raise DomainValidationError("sv_breakend_cardinality_invalid")


@dataclass(frozen=True, slots=True)
class CNVRepresentation:
    interval: GenomicInterval
    copy_number: float | None = None
    method: str | None = None

    def __post_init__(self) -> None:
        if self.copy_number is not None and (
            isinstance(self.copy_number, bool)
            or not isinstance(self.copy_number, (int, float))
            or not math.isfinite(self.copy_number)
            or self.copy_number < 0
        ):
            raise DomainValidationError("copy_number_must_be_nonnegative_number")
        if self.method is not None:
            _nonempty(self.method, "method")


@dataclass(frozen=True, slots=True)
class RepeatExpansionRepresentation:
    locus: GenomicInterval
    motif: str
    count_semantics: str

    def __post_init__(self) -> None:
        _nonempty(self.motif, "motif")
        _nonempty(self.count_semantics, "count_semantics")
        if any(base not in "ACGTN" for base in self.motif.upper()) or self.motif != self.motif.upper():
            raise DomainValidationError("invalid_repeat_motif")


@dataclass(frozen=True, slots=True)
class HaplotypeRepresentation:
    component_object_ids: tuple[UUID, ...]
    phase_status: PhaseStatus | str
    component_order_semantics: ComponentOrderSemantics = ComponentOrderSemantics.UNORDERED
    phase_set_id: str | None = None

    def __post_init__(self) -> None:
        try:
            phase = PhaseStatus(self.phase_status)
        except (TypeError, ValueError) as exc:
            raise DomainValidationError("invalid_haplotype_phase_status") from exc
        object.__setattr__(self, "phase_status", phase)
        try:
            order = ComponentOrderSemantics(self.component_order_semantics)
        except (TypeError, ValueError) as exc:
            raise DomainValidationError("invalid_component_order_semantics") from exc
        object.__setattr__(self, "component_order_semantics", order)
        if self.phase_set_id is not None:
            _nonempty(self.phase_set_id, "phase_set_id")
        if not self.component_object_ids:
            raise DomainValidationError("haplotype_requires_components")
        if len(set(self.component_object_ids)) != len(self.component_object_ids):
            raise DomainValidationError("duplicate_haplotype_component")


@dataclass(frozen=True, slots=True)
class GeneRepresentation:
    accession: str
    symbol: str | None = None

    def __post_init__(self) -> None:
        _nonempty(self.accession, "accession")
        if self.symbol is not None:
            _nonempty(self.symbol, "symbol")


@dataclass(frozen=True, slots=True)
class GenomicRegionRepresentation:
    interval: GenomicInterval
    region_kind: str | None = None

    def __post_init__(self) -> None:
        if self.region_kind is not None:
            _nonempty(self.region_kind, "region_kind")


@dataclass(frozen=True, slots=True)
class TranscriptRepresentation:
    accession: str
    version: str
    gene_object_id: UUID

    def __post_init__(self) -> None:
        _nonempty(self.accession, "accession")
        _nonempty(self.version, "version")


@dataclass(frozen=True, slots=True)
class ProteinRepresentation:
    accession: str
    version: str
    transcript_object_id: UUID | None = None
    gene_object_id: UUID | None = None

    def __post_init__(self) -> None:
        _nonempty(self.accession, "accession")
        _nonempty(self.version, "version")
        if self.transcript_object_id is None and self.gene_object_id is None:
            raise DomainValidationError("protein_parent_reference_required")


TypedRepresentation: TypeAlias = (
    SNVRepresentation | SmallIndelRepresentation | MNVRepresentation | SVRepresentation
    | CNVRepresentation | RepeatExpansionRepresentation | HaplotypeRepresentation
    | GeneRepresentation | GenomicRegionRepresentation | TranscriptRepresentation
    | ProteinRepresentation
)

_PAYLOAD_TYPES: dict[ObjectType, type] = {
    ObjectType.SNV: SNVRepresentation,
    ObjectType.SMALL_INDEL: SmallIndelRepresentation,
    ObjectType.MNV: MNVRepresentation,
    ObjectType.SV: SVRepresentation,
    ObjectType.CNV: CNVRepresentation,
    ObjectType.REPEAT_EXPANSION: RepeatExpansionRepresentation,
    ObjectType.HAPLOTYPE: HaplotypeRepresentation,
    ObjectType.GENE: GeneRepresentation,
    ObjectType.GENOMIC_REGION: GenomicRegionRepresentation,
    ObjectType.TRANSCRIPT: TranscriptRepresentation,
    ObjectType.PROTEIN: ProteinRepresentation,
}


@dataclass(frozen=True, slots=True)
class ObjectRepresentation:
    id: UUID
    object_id: UUID
    representation_type: str
    schema_version: str
    payload: TypedRepresentation
    reference_context: ReferenceContext | None = None
    valid_from: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    supersedes_representation_id: UUID | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        _nonempty(self.representation_type, "representation_type")
        _nonempty(self.schema_version, "schema_version")
        _utc(self.valid_from, "valid_from")
        _utc(self.created_at, "created_at")
        if not isinstance(self.payload, tuple(_PAYLOAD_TYPES.values())):
            raise DomainValidationError("unsupported_representation_payload")
        expected = next((kind for kind, cls in _PAYLOAD_TYPES.items()
                         if isinstance(self.payload, cls)), None)
        if expected is None:
            raise DomainValidationError("unsupported_representation_payload")
        coordinate_types = {
            ObjectType.SNV, ObjectType.SMALL_INDEL, ObjectType.MNV, ObjectType.SV,
            ObjectType.CNV, ObjectType.REPEAT_EXPANSION, ObjectType.GENOMIC_REGION,
        }
        if expected in coordinate_types and self.reference_context is None:
            raise DomainValidationError("reference_context_required")
        if expected in coordinate_types and self.reference_context is not None:
            payload_sequences: set[str] = set()
            payload_versions: set[str] = set()
            if isinstance(self.payload, (SNVRepresentation, SmallIndelRepresentation, MNVRepresentation)):
                payload_sequences.add(self.payload.edit.sequence_accession)
                if self.payload.edit.sequence_version is not None:
                    payload_versions.add(self.payload.edit.sequence_version)
            elif isinstance(self.payload, (CNVRepresentation, RepeatExpansionRepresentation, GenomicRegionRepresentation)):
                interval = self.payload.interval if isinstance(self.payload, (CNVRepresentation, GenomicRegionRepresentation)) else self.payload.locus
                payload_sequences.add(interval.sequence_accession)
            elif isinstance(self.payload, SVRepresentation):
                payload_sequences.update(item.sequence_accession for item in self.payload.breakends)
                if self.payload.interval is not None:
                    payload_sequences.add(self.payload.interval.sequence_accession)
            if self.reference_context.sequence_accession is not None and payload_sequences and payload_sequences != {self.reference_context.sequence_accession}:
                raise DomainValidationError("reference_context_sequence_mismatch")
            if self.reference_context.sequence_version is not None and payload_versions and payload_versions != {self.reference_context.sequence_version}:
                raise DomainValidationError("reference_context_version_mismatch")
        if expected not in coordinate_types and self.reference_context is not None:
            # Non-coordinate payloads may still carry sequence context only when
            # a future schema explicitly defines that relationship.
            raise DomainValidationError("unexpected_reference_context")
    @property
    def object_type(self) -> ObjectType:
        for kind, cls in _PAYLOAD_TYPES.items():
            if isinstance(self.payload, cls):
                return kind
        raise DomainValidationError("unsupported_representation_payload")


@dataclass(frozen=True, slots=True)
class GenomicObject:
    id: UUID
    object_type: ObjectType
    representations: tuple[ObjectRepresentation, ...]
    lifecycle_state: ObjectState = ObjectState.ACTIVE
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        _utc(self.created_at, "created_at")
        if not self.representations:
            raise DomainValidationError("object_requires_representation")
        if any(rep.object_id != self.id for rep in self.representations):
            raise DomainValidationError("representation_object_id_mismatch")
        if any(rep.object_type != self.object_type for rep in self.representations):
            raise DomainValidationError("object_type_payload_mismatch")
        ids = [rep.id for rep in self.representations]
        if len(ids) != len(set(ids)):
            raise DomainValidationError("duplicate_representation_id")
        superseded = [rep.supersedes_representation_id for rep in self.representations
                      if rep.supersedes_representation_id is not None]
        if len(superseded) != len(set(superseded)):
            raise DomainValidationError("representation_superseded_more_than_once")
        if any(parent not in set(ids) for parent in superseded):
            raise DomainValidationError("superseded_representation_not_in_object")


# Predicate constraints are directional (subject type -> object type).
_RELATIONSHIP_PAIRS: dict[RelationshipType, frozenset[tuple[ObjectType, ObjectType]]] = {
    RelationshipType.PART_OF: frozenset({
        (ObjectType.SNV, ObjectType.HAPLOTYPE), (ObjectType.SMALL_INDEL, ObjectType.HAPLOTYPE),
        (ObjectType.MNV, ObjectType.HAPLOTYPE), (ObjectType.SV, ObjectType.HAPLOTYPE),
        (ObjectType.CNV, ObjectType.HAPLOTYPE), (ObjectType.REPEAT_EXPANSION, ObjectType.HAPLOTYPE),
    }),
    RelationshipType.LOCATED_IN: frozenset((kind, ObjectType.GENOMIC_REGION) for kind in ObjectType
                                           if kind != ObjectType.GENOMIC_REGION),
    RelationshipType.TRANSCRIPT_OF: frozenset({(ObjectType.TRANSCRIPT, ObjectType.GENE)}),
    RelationshipType.PROTEIN_PRODUCT_OF: frozenset({
        (ObjectType.PROTEIN, ObjectType.TRANSCRIPT), (ObjectType.PROTEIN, ObjectType.GENE),
    }),
    RelationshipType.COMPONENT_OF: frozenset({
        (ObjectType.SNV, ObjectType.SV), (ObjectType.SMALL_INDEL, ObjectType.SV),
        (ObjectType.MNV, ObjectType.SV), (ObjectType.SV, ObjectType.SV),
        (ObjectType.CNV, ObjectType.SV),
    }),
    # Reserved until the domain introduces a typed collection/group object.
    # Transcript -> gene is represented only by TRANSCRIPT_OF; haplotype
    # components use PART_OF. Do not overload MEMBER_OF for either relation.
    RelationshipType.MEMBER_OF: frozenset(),
    RelationshipType.OVERLAPS: frozenset((kind, kind) for kind in (
        ObjectType.SV, ObjectType.CNV, ObjectType.REPEAT_EXPANSION, ObjectType.GENOMIC_REGION
    )),
}


@dataclass(frozen=True, slots=True)
class ObjectRelationship:
    id: UUID
    subject_object_id: UUID
    predicate: RelationshipType
    object_object_id: UUID
    subject_type: ObjectType
    object_type: ObjectType
    valid_from: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    context: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        _utc(self.valid_from, "valid_from")
        if self.subject_object_id == self.object_object_id:
            raise DomainValidationError("self_relationship_not_allowed")
        if (self.subject_type, self.object_type) not in _RELATIONSHIP_PAIRS[self.predicate]:
            raise DomainValidationError("relationship_type_pair_not_allowed")


def relationship_allowed(predicate: RelationshipType, subject: ObjectType,
                         target: ObjectType) -> bool:
    """Return whether the directed predicate permits this pair of object types."""
    return (subject, target) in _RELATIONSHIP_PAIRS[predicate]


ANNOTATION_APPLICABILITY: dict[str, dict[ObjectType, Applicability]] = {
    "functional_consequence": {
        **{kind: Applicability.APPLICABLE for kind in (
            ObjectType.SNV, ObjectType.SMALL_INDEL, ObjectType.MNV, ObjectType.SV,
            ObjectType.CNV, ObjectType.REPEAT_EXPANSION, ObjectType.TRANSCRIPT,
            ObjectType.PROTEIN,
        )},
        ObjectType.HAPLOTYPE: Applicability.CONDITIONAL,
        ObjectType.GENE: Applicability.CONDITIONAL,
        ObjectType.GENOMIC_REGION: Applicability.CONDITIONAL,
    },
    "population_frequency": {
        **{kind: Applicability.APPLICABLE for kind in (
            ObjectType.SNV, ObjectType.SMALL_INDEL, ObjectType.MNV, ObjectType.SV,
            ObjectType.CNV,
        )},
        **{kind: Applicability.CONDITIONAL for kind in (
            ObjectType.REPEAT_EXPANSION, ObjectType.HAPLOTYPE,
        )},
        **{kind: Applicability.NOT_APPLICABLE for kind in (
            ObjectType.GENE, ObjectType.GENOMIC_REGION, ObjectType.TRANSCRIPT, ObjectType.PROTEIN,
        )},
    },
    "gene_context": {kind: Applicability.APPLICABLE for kind in ObjectType},
    "transcript_protein_consequence": {
        **{kind: Applicability.APPLICABLE for kind in (
            ObjectType.SNV, ObjectType.SMALL_INDEL, ObjectType.MNV,
            ObjectType.TRANSCRIPT, ObjectType.PROTEIN,
        )},
        **{kind: Applicability.CONDITIONAL for kind in (
            ObjectType.SV, ObjectType.CNV, ObjectType.REPEAT_EXPANSION, ObjectType.HAPLOTYPE,
        )},
        **{kind: Applicability.NOT_APPLICABLE for kind in (ObjectType.GENE, ObjectType.GENOMIC_REGION)},
    },
    "structural_attributes": {
        **{kind: Applicability.APPLICABLE for kind in (
            ObjectType.SV, ObjectType.CNV, ObjectType.GENOMIC_REGION,
            ObjectType.TRANSCRIPT, ObjectType.PROTEIN,
        )},
        ObjectType.REPEAT_EXPANSION: Applicability.CONDITIONAL,
        ObjectType.HAPLOTYPE: Applicability.CONDITIONAL,
        **{kind: Applicability.NOT_APPLICABLE for kind in (
            ObjectType.SNV, ObjectType.SMALL_INDEL, ObjectType.MNV, ObjectType.GENE,
        )},
    },
    "repeat_attributes": {
        **{kind: Applicability.APPLICABLE for kind in (ObjectType.REPEAT_EXPANSION,)},
        **{kind: Applicability.CONDITIONAL for kind in (
            ObjectType.GENOMIC_REGION, ObjectType.TRANSCRIPT, ObjectType.HAPLOTYPE,
        )},
        **{kind: Applicability.NOT_APPLICABLE for kind in (
            ObjectType.SNV, ObjectType.SMALL_INDEL, ObjectType.MNV, ObjectType.SV,
            ObjectType.CNV, ObjectType.GENE, ObjectType.PROTEIN,
        )},
    },
    "haplotype_phase": {
        **{kind: Applicability.APPLICABLE for kind in (ObjectType.HAPLOTYPE,)},
        **{kind: Applicability.CONDITIONAL for kind in (
            ObjectType.SNV, ObjectType.SMALL_INDEL, ObjectType.MNV, ObjectType.SV,
            ObjectType.CNV, ObjectType.REPEAT_EXPANSION,
        )},
        **{kind: Applicability.NOT_APPLICABLE for kind in (
            ObjectType.GENE, ObjectType.GENOMIC_REGION, ObjectType.TRANSCRIPT, ObjectType.PROTEIN,
        )},
    },
    "source_assertion": {kind: Applicability.CONDITIONAL for kind in ObjectType},
    "research_evidence": {kind: Applicability.CONDITIONAL for kind in ObjectType},
}


def capability_status() -> dict[ObjectType, CapabilityStatus]:
    """Domain existence is not evidence of engine support."""
    return {
        ObjectType.SNV: CapabilityStatus.SUPPORTED,
        ObjectType.SMALL_INDEL: CapabilityStatus.SUPPORTED,
        ObjectType.MNV: CapabilityStatus.MODEL_ONLY,
        ObjectType.SV: CapabilityStatus.PLANNED,
        ObjectType.CNV: CapabilityStatus.PLANNED,
        ObjectType.REPEAT_EXPANSION: CapabilityStatus.PLANNED,
        ObjectType.HAPLOTYPE: CapabilityStatus.PLANNED,
        ObjectType.GENE: CapabilityStatus.MODEL_ONLY,
        ObjectType.GENOMIC_REGION: CapabilityStatus.MODEL_ONLY,
        ObjectType.TRANSCRIPT: CapabilityStatus.MODEL_ONLY,
        ObjectType.PROTEIN: CapabilityStatus.MODEL_ONLY,
    }
