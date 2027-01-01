"""Result objects for one TIM-53 inspection. These are not database rows."""

from __future__ import annotations

from dataclasses import dataclass, field


def safe_text(value: str | None, limit: int = 64) -> str | None:
    """A short single-line form of one field. Not a VCF record."""
    if value is None:
        return None
    text = value.replace("\r", "\\r").replace("\n", "\\n").replace("\t", "\\t")
    if len(text) > limit:
        return text[:limit] + "..."
    return text


@dataclass(frozen=True)
class Finding:
    """One contract finding. ``value`` is a single field, never a whole record."""

    code: str
    severity: str
    scope: str
    message: str
    line_number: int | None = None
    field: str | None = None
    value: str | None = None
    rule: str = ""

    def as_dict(self) -> dict[str, object]:
        return {
            "code": self.code,
            "severity": self.severity,
            "scope": self.scope,
            "line_number": self.line_number,
            "field": self.field,
            "value": self.value,
            "rule": self.rule,
            "message": self.message,
        }


class IngestError(Exception):
    """Ingestion did not store a terminal file outcome."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        line_number: int | None = None,
        field: str | None = None,
        value: str | None = None,
        analysis_id: str | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.line_number = line_number
        self.field = field
        self.value = safe_text(value)
        self.analysis_id = analysis_id

    def as_dict(self) -> dict[str, object]:
        return {
            "code": self.code,
            "message": self.message,
            "line_number": self.line_number,
            "field": self.field,
            "value": self.value,
            "analysis_id": self.analysis_id,
        }


@dataclass(frozen=True)
class AlleleView:
    alt_index: int
    token: str
    primary_class: str
    reasons: tuple[str, ...]
    state: str
    storable: bool


@dataclass
class RecordView:
    line_number: int
    retention: str
    retained_line: str
    record_state: str
    gt_key_disposition: str
    genotype_state: str
    genotype_text: str | None
    alleles: tuple[AlleleView, ...]
    chrom: str | None = None
    pos_text: str | None = None
    id_text: str | None = None
    ref_text: str | None = None
    alt_text: str | None = None
    qual_text: str | None = None
    filter_text: str | None = None
    info_text: str | None = None
    format_text: str | None = None
    sample_text: str | None = None
    unterminated: bool = False
    findings: tuple[Finding, ...] = ()
    locus: tuple[str, str, str] | None = None
    call_key: str | None = None
    content_hash: str | None = None
    eligible_count: int = 0
    mvp_diploid: bool = False
    attributes: tuple[str, ...] = ()


@dataclass
class Inspection:
    """One parse. ``file_outcome`` is the TIM-53 outcome this issue may store.

    ``structural_outcome`` is the result before the reference-registration
    gate. TIM-56 does not normalize, so ``analysis_ready`` stays false.
    """

    file_outcome: str | None
    findings: tuple[Finding, ...]
    records: tuple[RecordView, ...]
    vcf_version: str | None
    declared_build: str | None
    sites_only: bool
    germline: str
    content_sha256: str
    byte_size: int
    parsed_records: int
    source_record_count: int = 0
    allele_count: int = 0
    max_buffer: int
    structural_outcome: str | None = None
    reference_status: str = "not_configured"
    normalization_status: str = "not_run"
    analysis_ready: bool = False
    source_identity_matches: bool = True
    reference_checked: bool = False
    normalized_allele_count: int = 0
    complete: bool = True
    contract_id: str = "genomiq-wes-wgs-vcf-input"
    contract_version: str = "1.9"
    reader_notes: dict[str, int] = field(default_factory=dict)
    preservation_only: bool = False
    sample_count: int = 0

    def codes(self) -> list[str]:
        return [item.code for item in self.findings]
