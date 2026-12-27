"""Source-preserving, indexed VCF projections (P4).

Views retain the joint record. They never assert independent genotypes or
recalculate likelihoods, quality or depth.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import Enum

from .model import AlleleView, RecordView
from .parse import _structured

_NUMBER = re.compile(r"(?:0|[1-9][0-9]*|A|R|G|\.)\Z")


@dataclass(frozen=True, slots=True)
class FieldDefinition:
    namespace: str
    name: str
    number: str
    type: str
    raw: str
    scope: str | None = None

    def __post_init__(self):
        if (self.namespace not in ("INFO", "FORMAT") or not self.name or not self.type
                or not _NUMBER.fullmatch(self.number) or self.scope not in (None, "record", "sample")):
            raise ValueError("invalid VCF field definition")


def field_definitions(lines: Iterable[str], *,
                      fixed_scopes: Mapping[tuple[str, str], str] | None = None) -> tuple[FieldDefinition, ...]:
    """Read INFO/FORMAT declarations. Fixed-field scope requires explicit evidence."""
    definitions, seen = [], set()
    scopes = fixed_scopes or {}
    for line in lines:
        line = line.rstrip("\r\n")
        if not line.startswith(("##INFO=", "##FORMAT=")):
            continue
        parsed = _structured(line)
        if parsed is None:
            raise ValueError("malformed field declaration")
        namespace, attributes = parsed
        fields = dict(attributes)
        if len(fields) != len(attributes) or not all(k in fields for k in ("ID", "Number", "Type")):
            raise ValueError("incomplete or duplicate field declaration")
        key = namespace, fields["ID"]
        if key in seen:
            raise ValueError("duplicate field declaration")
        seen.add(key)
        definitions.append(FieldDefinition(namespace, fields["ID"], fields["Number"],
                                           fields["Type"], line, scopes.get(key)))
    return tuple(definitions)


class SlotKind(str, Enum):
    REF = "REF"
    SELECTED = "SELECTED"
    OTHER = "OTHER"
    MISSING = "MISSING"


@dataclass(frozen=True, slots=True)
class GenotypeSlot:
    kind: SlotKind
    original_index: int | None


@dataclass(frozen=True, slots=True)
class GenotypeProjection:
    original: str
    selected_index: int
    alt_count: int
    slots: tuple[GenotypeSlot, ...]
    separators: tuple[str, ...]
    leading: str

    @property
    def ploidy(self) -> int | None:
        # A lone missing GT does not establish ploidy.
        return None if self.original in (".", "|.", "/.") else len(self.slots)

    def biallelic_display(self, *, allow_lossy: bool = False) -> tuple[str, bool]:
        """Return display and loss flag. Other alleles require explicit opt-in."""
        lossy = any(s.kind == SlotKind.OTHER for s in self.slots)
        if lossy and not allow_lossy:
            raise ValueError("other ALT cannot be represented losslessly")
        values = {SlotKind.REF: "0", SlotKind.SELECTED: "1",
                  SlotKind.OTHER: ".", SlotKind.MISSING: "."}
        text = self.leading + values[self.slots[0].kind]
        for separator, slot in zip(self.separators, self.slots[1:]):
            text += separator + values[slot.kind]
        return text, lossy


def project_genotype(text: str, selected: int, alt_count: int) -> GenotypeProjection:
    if type(selected) is not int or type(alt_count) is not int or not 1 <= selected <= alt_count:
        raise ValueError("invalid ALT index")
    if not isinstance(text, str) or not text:
        raise ValueError("invalid genotype")
    leading = text[0] if text[0] in "/|" else ""
    parts = re.split(r"([/|])", text[len(leading):])
    slots = []
    for token in parts[::2]:
        if token == ".":
            slots.append(GenotypeSlot(SlotKind.MISSING, None))
        elif re.fullmatch(r"0|[1-9][0-9]*", token) and int(token) <= alt_count:
            index = int(token)
            kind = SlotKind.REF if index == 0 else SlotKind.SELECTED if index == selected else SlotKind.OTHER
            slots.append(GenotypeSlot(kind, index))
        else:
            raise ValueError("invalid genotype allele index")
    return GenotypeProjection(text, selected, alt_count, tuple(slots), tuple(parts[1::2]), leading)


@dataclass(frozen=True, slots=True)
class SourceRecord:
    record_id: str
    line_number: int
    retained_line: str
    record_state: str
    chrom: str | None
    position: str | None
    id_text: str | None
    ref: str
    alts: tuple[str, ...]
    qual: str | None
    filter: str | None
    info: str | None
    format: str | None
    sample: str | None
    definitions: tuple[FieldDefinition, ...]
    alleles: tuple[AlleleView, ...]


def snapshot_record(record: RecordView, *, record_id: str,
                    definitions: tuple[FieldDefinition, ...]) -> SourceRecord:
    """Freeze the parser's single-sample record and its supplied header evidence."""
    if not isinstance(record, RecordView) or not isinstance(record_id, str) or not record_id:
        raise ValueError("a parsed record and stable record ID are required")
    if type(definitions) is not tuple or not all(isinstance(d, FieldDefinition) for d in definitions):
        raise ValueError("immutable field definitions are required")
    if len({(d.namespace, d.name) for d in definitions}) != len(definitions):
        raise ValueError("duplicate field definitions")
    if not record.ref_text or not record.alt_text or record.alt_text == ".":
        raise ValueError("record has no projectable ALT list")
    alts = tuple(record.alt_text.split(","))
    if tuple((a.alt_index, a.token) for a in record.alleles) != tuple(enumerate(alts, 1)):
        raise ValueError("parser ALT indices disagree with source")
    return SourceRecord(record_id, record.line_number, record.retained_line, record.record_state,
                        record.chrom, record.pos_text, record.id_text, record.ref_text, alts,
                        record.qual_text, record.filter_text, record.info_text, record.format_text,
                        record.sample_text, definitions, tuple(record.alleles))


@dataclass(frozen=True, slots=True)
class AlleleProjection:
    source: SourceRecord
    alt_index: int
    allele: AlleleView
    genotype: GenotypeProjection | None
    issues: tuple[str, ...] = ()
    operation: str = "indexed-alt-projection/1"


def project_alleles(source: SourceRecord) -> tuple[AlleleProjection, ...]:
    """Return all siblings, including unsupported ones, in source order."""
    gt = None
    issues = ()
    if source.format is not None and source.sample is not None:
        keys, values = source.format.split(":"), source.sample.split(":")
        if len(set(keys)) != len(keys) or len(values) > len(keys):
            issues = ("INVALID_FORMAT",)
        elif "GT" in keys and keys.index("GT") < len(values):
            gt = values[keys.index("GT")]
    result = []
    for allele in source.alleles:
        genotype, problems = None, issues
        if gt is not None:
            try:
                genotype = project_genotype(gt, allele.alt_index, len(source.alts))
            except ValueError:
                problems += ("INVALID_GT",)
        result.append(AlleleProjection(source, allele.alt_index, allele, genotype, problems))
    return tuple(result)


class FieldState(str, Enum):
    PROJECTED = "PROJECTED"
    SOURCE_ONLY = "SOURCE_ONLY"
    INVALID = "INVALID"


@dataclass(frozen=True, slots=True)
class FieldProjection:
    record_id: str
    alt_index: int
    namespace: str
    name: str
    raw: str
    definition: FieldDefinition | None
    state: FieldState
    values: tuple[str, ...] | None
    reason: str | None = None
    operation: str = "field-projection/1"


def project_fields(view: AlleleProjection) -> tuple[FieldProjection, ...]:
    """Project declared A/R fields; retain G and unscoped values at source scope.

    PL and GQ remain source-scoped even if a header incorrectly declares
    them allele-scoped. No likelihood, depth or quality is recomputed.
    """
    source, k = view.source, view.alt_index
    if not 1 <= k <= len(source.alts) or source.alleles[k - 1] != view.allele:
        raise ValueError("projection does not match source ALT")
    definitions = {(d.namespace, d.name): d for d in source.definitions}
    fields = []
    if source.info not in (None, ".", ""):
        for token in source.info.split(";"):
            name, sep, value = token.partition("=")
            fields.append(("INFO", name, token, value if sep else None))
    if source.format is not None and source.sample is not None:
        keys, values = source.format.split(":"), source.sample.split(":")
        if len(values) > len(keys):
            raise ValueError("sample has more values than FORMAT keys")
        for i, name in enumerate(keys):
            fields.append(("FORMAT", name, values[i] if i < len(values) else "",
                           values[i] if i < len(values) else None))
    counts = {}
    for namespace, name, _, _ in fields:
        counts[namespace, name] = counts.get((namespace, name), 0) + 1
    result = []
    for namespace, name, raw, value in fields:
        definition = definitions.get((namespace, name))
        def emit(state, values=None, reason=None):
            result.append(FieldProjection(source.record_id, k, namespace, name, raw,
                                          definition, state, values, reason))

        if not name or counts[namespace, name] != 1:
            emit(FieldState.INVALID, reason="DUPLICATE_OR_EMPTY_FIELD")
            continue
        if definition is None:
            emit(FieldState.SOURCE_ONLY, reason="UNDECLARED_FIELD")
            continue
        if value is None and namespace == "FORMAT" or value == ".":
            emit(FieldState.SOURCE_ONLY, reason="MISSING_VALUE")
            continue
        number = definition.number
        parts = tuple(value.split(",")) if value is not None else ()
        if any(part == "" for part in parts):
            emit(FieldState.INVALID, reason="EMPTY_VALUE")
            continue
        expected = None
        if number == "A":
            expected = len(source.alts)
        elif number == "R":
            expected = len(source.alts) + 1
        elif number == "G":
            if view.genotype is None or view.genotype.ploidy is None or namespace == "INFO":
                emit(FieldState.SOURCE_ONLY, reason="UNKNOWN_PLOIDY")
                continue
            expected = math.comb(len(source.alts) + view.genotype.ploidy, view.genotype.ploidy)
        elif number != ".":
            expected = int(number)
        if expected is not None and len(parts) != expected:
            emit(FieldState.INVALID, reason="CARDINALITY_MISMATCH")
            continue
        if namespace == "FORMAT" and name in ("GT", "PL", "GQ"):
            emit(FieldState.SOURCE_ONLY, reason="JOINT_GENOTYPE_FIELD")
        elif number == "G":
            emit(FieldState.SOURCE_ONLY, reason="JOINT_GENOTYPE_FIELD")
        elif number == "A":
            emit(FieldState.PROJECTED, (parts[k - 1],))
        elif number == "R":
            emit(FieldState.PROJECTED, (parts[0], parts[k]))
        elif number != "." and definition.scope == ("record" if namespace == "INFO" else "sample"):
            emit(FieldState.PROJECTED, parts)
        else:
            emit(FieldState.SOURCE_ONLY, reason="UNKNOWN_SCOPE")
    return tuple(result)


def require_lossless_projection(view: AlleleProjection) -> None:
    """Reject a claim of lossless biallelic export when joint data would be lost."""
    if len(view.source.alts) != 1 or view.issues:
        raise ValueError("joint or invalid source cannot be exported losslessly")
    for field in project_fields(view):
        if field.state == FieldState.PROJECTED:
            continue
        # With one ALT these joint FORMAT fields can be carried unchanged.
        if (field.namespace == "FORMAT" and field.state == FieldState.SOURCE_ONLY
                and field.reason == "JOINT_GENOTYPE_FIELD" and field.name in ("GT", "PL", "GQ")
                and view.genotype is not None):
            continue
        raise ValueError("source-only or invalid fields prevent lossless export")
