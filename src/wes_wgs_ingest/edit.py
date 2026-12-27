"""Immutable contracts for the proposed GN-edit/1 boundary.

These values perform no reference I/O or normalization. SequenceContext is
evidence supplied by a verified resolver; constructing one does not verify it.
VCF source coordinates and interbase edit coordinates are deliberately distinct.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from enum import Enum
from types import MappingProxyType
from typing import ClassVar, Literal, Protocol

_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}\Z")
_DNA = re.compile(r"[ACGTN]*\Z")
_BUILDS = frozenset({"GRCh37", "GRCh38"})


def _identifier(value: str, label: str) -> None:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError(f"{label} must be an explicit identifier")


def _digest(value: str, label: str) -> None:
    if not isinstance(value, str) or not _SHA256.fullmatch(value):
        raise ValueError(f"{label} must be a lowercase SHA-256 digest")


def _integer(value: int, label: str, minimum: int = 0) -> None:
    if type(value) is not int or value < minimum:
        raise ValueError(f"{label} must be an integer >= {minimum}")


def _dna(value: str, label: str) -> None:
    if not isinstance(value, str) or not _DNA.fullmatch(value):
        raise ValueError(f"{label} must contain uppercase A, C, G, T or N")


def _value_hash(value) -> int:
    # Collection hashing includes all value fields, including release membership.
    # This is not a canonical allele key or a persisted identity.
    data = json.dumps(asdict(value), sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return int.from_bytes(hashlib.blake2b(data.encode("ascii"), digest_size=8).digest(),
                          "big", signed=True)


@dataclass(frozen=True, slots=True)
class SequenceContext:
    """One complete sequence in a particular registered release.

    The sequence digest identifies bases. Assembly, release, manifest and contig
    retain membership evidence. Aliases must come from the same verified release.
    """

    assembly: str
    release_id: str
    manifest_sha256: str
    contig: str
    sequence_sha256: str
    length: int
    aliases: tuple[str, ...] = ()
    accession: str | None = None
    mitochondrial: bool = False
    alphabet: ClassVar[str] = "DNA"

    def __hash__(self) -> int:
        return _value_hash(self)

    def __post_init__(self):
        if self.assembly not in _BUILDS:
            raise ValueError("assembly must be explicitly GRCh37 or GRCh38")
        for label in ("release_id", "contig"):
            _identifier(getattr(self, label), label)
        _digest(self.manifest_sha256, "manifest_sha256")
        _digest(self.sequence_sha256, "sequence_sha256")
        _integer(self.length, "length", 1)
        if type(self.aliases) is not tuple:
            raise ValueError("aliases must be an immutable tuple")
        for alias in self.aliases:
            _identifier(alias, "alias")
        if len(set(self.aliases)) != len(self.aliases) or self.contig in self.aliases:
            raise ValueError("contig and aliases must be distinct")
        object.__setattr__(self, "aliases", tuple(sorted(self.aliases)))
        if self.accession is not None:
            _identifier(self.accession, "accession")
        if type(self.mitochondrial) is not bool:
            raise ValueError("mitochondrial must be boolean")


class ReferenceSlices(Protocol):
    """Read-only slice interface supplied with an already verified context.

    The caller must bind the reader to the same release and sequence context.
    """

    def read(self, contig: str, start: int, end: int) -> str: ...


@dataclass(frozen=True, slots=True)
class GenomicEdit:
    """Replace reference [start, end) with alt, retaining the deleted ref.

    Coordinates are zero-based and half-open. Empty ref or alt represents an
    insertion or deletion respectively. This value does not claim normalization.
    """

    reference: SequenceContext
    start: int
    end: int
    ref: str
    alt: str

    def __hash__(self) -> int:
        return _value_hash(self)

    def __post_init__(self):
        if not isinstance(self.reference, SequenceContext):
            raise ValueError("an explicit sequence context is required")
        _integer(self.start, "start")
        _integer(self.end, "end")
        if not self.start <= self.end <= self.reference.length:
            raise ValueError("edit interval is outside the reference")
        _dna(self.ref, "ref")
        _dna(self.alt, "alt")
        if len(self.ref) != self.end - self.start:
            raise ValueError("ref length must equal end - start")
        if self.ref == self.alt:
            raise ValueError("an edit must change the sequence")


@dataclass(frozen=True, slots=True)
class SourceLocator:
    """Stable source lineage for one original ALT, with one-based ALT index."""

    artifact_id: str
    parser_execution_id: str
    record_id: str
    allele_id: str
    alt_index: int

    def __post_init__(self):
        for label in ("artifact_id", "parser_execution_id", "record_id", "allele_id"):
            _identifier(getattr(self, label), label)
        _integer(self.alt_index, "alt_index", 1)


@dataclass(frozen=True, slots=True)
class SourceAllele:
    """Original VCF spelling, including unsupported ALT tokens.

    Position is the original one-based VCF POS. A source may be invalid or
    unsupported; conversion to an edit explicitly checks the literal fields.
    """

    locator: SourceLocator
    declared_build: str | None
    contig: str
    position: int
    ref: str
    alt: str

    def __post_init__(self):
        if not isinstance(self.locator, SourceLocator):
            raise ValueError("source locator is required")
        if self.declared_build is not None:
            _identifier(self.declared_build, "declared_build")
        _identifier(self.contig, "source contig")
        if type(self.position) is not int:
            raise ValueError("VCF position must be an integer")
        if not isinstance(self.ref, str) or not self.ref or not isinstance(self.alt, str) or not self.alt:
            raise ValueError("source REF and ALT tokens are required")

    def to_edit(self, reference: SequenceContext) -> GenomicEdit:
        """Explicit VCF-to-interbase conversion without trimming or shifting."""
        if not isinstance(reference, SequenceContext):
            raise ValueError("an explicit sequence context is required")
        if self.declared_build != reference.assembly:
            raise ValueError("source build is missing or differs from reference")
        if self.contig not in (reference.contig, *reference.aliases):
            raise ValueError("source contig is not registered in this context")
        _integer(self.position, "VCF position", 1)
        ref, alt = self.ref.upper(), self.alt.upper()
        if not ref or not alt:
            raise ValueError("VCF REF and ALT must be nonempty")
        start = self.position - 1
        return GenomicEdit(reference, start, start + len(ref), ref, alt)


class NormalizationStatus(str, Enum):
    """Model states from D; legacy link statuses remain a separate projection."""

    NORMALIZED = "NORMALIZED"
    NORMALIZED_WITH_WARNINGS = "NORMALIZED_WITH_WARNINGS"
    UNSUPPORTED = "UNSUPPORTED"
    REFERENCE_UNAVAILABLE = "REFERENCE_UNAVAILABLE"
    REFERENCE_MISMATCH = "REFERENCE_MISMATCH"
    BLOCKED = "BLOCKED"
    UNRESOLVED = "UNRESOLVED"
    INVALID = "INVALID"
    FAILED = "FAILED"


class ReasonCode(str, Enum):
    NO_CHANGE = "NO_CHANGE"
    INVALID_POSITION = "INVALID_POSITION"
    INVALID_ALPHABET = "INVALID_ALPHABET"
    REFERENCE_CONFLICT = "REFERENCE_CONFLICT"
    REFERENCE_UNAVAILABLE = "REFERENCE_UNAVAILABLE"
    UNKNOWN_CONTIG = "UNKNOWN_CONTIG"
    REF_MISMATCH = "REF_MISMATCH"
    AMBIGUOUS_BASE = "AMBIGUOUS_BASE"
    INCOMPLETE_CONTEXT = "INCOMPLETE_CONTEXT"
    UNSUPPORTED_CLASS = "UNSUPPORTED_CLASS"
    RECORD_GATE = "RECORD_GATE"
    RESOURCE_INTEGRITY = "RESOURCE_INTEGRITY"
    MISSING_VALIDATION = "MISSING_VALIDATION"
    INVARIANT_VIOLATION = "INVARIANT_VIOLATION"
    ANNOTATION_UNPROJECTED = "ANNOTATION_UNPROJECTED"


@dataclass(frozen=True, slots=True)
class Diagnostic:
    code: ReasonCode

    def __post_init__(self):
        if not isinstance(self.code, ReasonCode):
            raise ValueError("diagnostic requires a structured reason code")


class StepKind(str, Enum):
    REF_CHECK = "REF_CHECK"
    TRIM_SUFFIX = "TRIM_SUFFIX"
    TRIM_PREFIX = "TRIM_PREFIX"
    SHIFT_LEFT = "SHIFT_LEFT"
    VERIFY_EQUIVALENCE = "VERIFY_EQUIVALENCE"
    VERIFY_LEFTMOST = "VERIFY_LEFTMOST"


@dataclass(frozen=True, slots=True)
class TransformationStep:
    kind: StepKind
    before: GenomicEdit
    after: GenomicEdit

    def __post_init__(self):
        if not isinstance(self.kind, StepKind):
            raise ValueError("step kind must be explicit")
        if not isinstance(self.before, GenomicEdit) or not isinstance(self.after, GenomicEdit):
            raise ValueError("step requires edits")
        if self.before.reference != self.after.reference:
            raise ValueError("a transformation cannot change reference context")


_SUCCESS = frozenset({NormalizationStatus.NORMALIZED, NormalizationStatus.NORMALIZED_WITH_WARNINGS})
_LEGACY = MappingProxyType({
    NormalizationStatus.NORMALIZED: "SUCCEEDED",
    NormalizationStatus.NORMALIZED_WITH_WARNINGS: "SUCCEEDED",
    NormalizationStatus.UNSUPPORTED: "BLOCKED",
    NormalizationStatus.REFERENCE_UNAVAILABLE: "NOT_ASSESSED",
    NormalizationStatus.UNRESOLVED: "NOT_ASSESSED",
    NormalizationStatus.REFERENCE_MISMATCH: "FAILED",
    NormalizationStatus.INVALID: "BLOCKED",
    NormalizationStatus.BLOCKED: "BLOCKED",
    NormalizationStatus.FAILED: "FAILED",
})


@dataclass(frozen=True, slots=True)
class NormalizationOutcome:
    """Pure result. No database ID or canonical key is generated here."""

    status: NormalizationStatus
    profile: str
    algorithm_version: str
    reference: SequenceContext | None
    input_edit: GenomicEdit | None
    result_edit: GenomicEdit | None = None
    source: SourceAllele | None = None
    validation_id: str | None = None
    reasons: tuple[Diagnostic, ...] = ()
    trace: tuple[TransformationStep, ...] = ()
    SCHEMA_VERSION: ClassVar[str] = "genomiq-normalization-outcome/1"

    def __post_init__(self):
        if not isinstance(self.status, NormalizationStatus):
            raise ValueError("status must be a model normalization state")
        for value in (self.profile, self.algorithm_version):
            if not isinstance(value, str) or not _VERSION.fullmatch(value):
                raise ValueError("profile and algorithm version must be explicit version identifiers")
        if self.validation_id is not None:
            _identifier(self.validation_id, "validation_id")
        if self.reference is not None and not isinstance(self.reference, SequenceContext):
            raise ValueError("invalid reference context")
        if self.source is not None and not isinstance(self.source, SourceAllele):
            raise ValueError("invalid source allele")
        if self.input_edit is None and self.source is None:
            raise ValueError("an input edit or original source is required")
        for edit in (self.input_edit, self.result_edit):
            if edit is not None and (not isinstance(edit, GenomicEdit) or edit.reference != self.reference):
                raise ValueError("edit must use the outcome reference context")
        if self.source is not None and self.input_edit is not None:
            if self.reference is None or self.source.to_edit(self.reference) != self.input_edit:
                raise ValueError("input edit differs from the original source representation")
        if type(self.reasons) is not tuple or not all(isinstance(r, Diagnostic) for r in self.reasons):
            raise ValueError("reasons must be an immutable tuple of diagnostics")
        if type(self.trace) is not tuple or not all(isinstance(s, TransformationStep) for s in self.trace):
            raise ValueError("trace must be an immutable tuple of steps")
        if self.status in _SUCCESS:
            if self.reference is None or self.input_edit is None or self.result_edit is None or not self.validation_id:
                raise ValueError("success requires reference, input, result and validation evidence")
            if self.reference.mitochondrial:
                raise ValueError("mitochondrial edits are outside the initial profile")
            for edit in (self.input_edit, self.result_edit):
                if "N" in edit.ref or "N" in edit.alt:
                    raise ValueError("ambiguous bases cannot establish success in the proposed profile")
            if len(self.input_edit.ref) == len(self.input_edit.alt) and len(self.input_edit.ref) > 1:
                raise ValueError("equal-length multi-base replacements are outside the initial profile")
            result = self.result_edit
            if not ((len(result.ref) == len(result.alt) == 1)
                    or (not result.ref and 1 <= len(result.alt) <= 50)
                    or (not result.alt and 1 <= len(result.ref) <= 50)):
                raise ValueError("successful result must be an SNV or simple 1–50 bp indel")
            if self.status == NormalizationStatus.NORMALIZED and self.reasons:
                raise ValueError("use NORMALIZED_WITH_WARNINGS for non-identity warnings")
            if self.status == NormalizationStatus.NORMALIZED_WITH_WARNINGS and (
                not self.reasons or any(r.code != ReasonCode.ANNOTATION_UNPROJECTED for r in self.reasons)
            ):
                raise ValueError("success warnings must be non-identity annotation warnings")
        elif self.result_edit is not None or not self.reasons:
            raise ValueError("non-success requires reasons and cannot carry a result edit")
        if self.trace:
            if self.input_edit is None or self.trace[0].before != self.input_edit:
                raise ValueError("trace must start at the input edit")
            if any(a.after != b.before for a, b in zip(self.trace, self.trace[1:])):
                raise ValueError("trace steps must be contiguous")
            if self.result_edit is not None and self.trace[-1].after != self.result_edit:
                raise ValueError("trace must end at the result edit")
        elif self.result_edit is not None and self.result_edit != self.input_edit:
            raise ValueError("a changed result requires a transformation trace")

    @property
    def legacy_link_status(self) -> Literal["SUCCEEDED", "BLOCKED", "FAILED", "NOT_ASSESSED"]:
        """Proposed L mapping only. No persistence or identity is performed."""
        return _LEGACY[self.status]

    def to_json(self) -> str:
        """Canonical ASCII JSON with explicit nulls and one trailing LF."""
        return json.dumps({"schema_version": self.SCHEMA_VERSION, "outcome": asdict(self)},
                          sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n"

    @classmethod
    def from_json(cls, text: str) -> NormalizationOutcome:
        """Read the versioned representation and reapply all invariants."""
        def unique(pairs):
            obj = {}
            for key, value in pairs:
                if key in obj:
                    raise ValueError(f"duplicate JSON key {key}")
                obj[key] = value
            return obj

        def context(data):
            if data is None:
                return None
            if type(data["aliases"]) is not list:
                raise ValueError("JSON aliases must be an array")
            return SequenceContext(**dict(data, aliases=tuple(data["aliases"])))

        def edit(data):
            return None if data is None else GenomicEdit(**dict(data, reference=context(data["reference"])))

        try:
            envelope = json.loads(text, object_pairs_hook=unique)
            if set(envelope) != {"schema_version", "outcome"} or envelope["schema_version"] != cls.SCHEMA_VERSION:
                raise ValueError("unsupported outcome schema version")
            data = envelope["outcome"]
            source = data["source"]
            if source is not None:
                source = SourceAllele(**dict(source, locator=SourceLocator(**source["locator"])))
            trace = tuple(TransformationStep(**dict(s, kind=StepKind(s["kind"]), before=edit(s["before"]),
                                                    after=edit(s["after"]))) for s in data["trace"])
            return cls(**dict(data, status=NormalizationStatus(data["status"]),
                              reference=context(data["reference"]), input_edit=edit(data["input_edit"]),
                              result_edit=edit(data["result_edit"]), source=source,
                              reasons=tuple(Diagnostic(**dict(r, code=ReasonCode(r["code"])))
                                            for r in data["reasons"]),
                              trace=trace))
        except (KeyError, TypeError, json.JSONDecodeError) as exc:
            raise ValueError("invalid outcome JSON") from exc
