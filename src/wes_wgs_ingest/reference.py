"""TIM-53 reference comparison. The ingestion entry point does not call this.

TIM-56 does not open a FASTA file and does not register a reference. These
functions exist so the comparison rules can be tested with an in-memory
sequence. They are not a FASTA reader.
"""

from __future__ import annotations

from dataclasses import dataclass

from wes_wgs_ingest.classify import is_sequence, vcf_integer
from wes_wgs_ingest.model import Finding


@dataclass(frozen=True)
class RegisteredContig:
    length: int
    sequence: str
    mitochondrial: bool = False


@dataclass(frozen=True)
class RegisteredReference:
    """Contig names are original spellings. No ``chr`` prefix is added."""

    build: str
    contigs: dict[str, RegisteredContig]


def reference_gate(confirmed_build: str | None, registry: RegisteredReference | None) -> Finding | None:
    """The file-level reference gate. Ingestion does not apply it."""
    if not confirmed_build:
        return None
    if registry is None:
        return Finding(
            code="VCF_REFERENCE_NOT_CONFIGURED",
            severity="error",
            scope="file",
            message="The confirmed build has no registered reference sequence.",
            rule="TIM-53 §3.8",
        )
    if registry.build != confirmed_build:
        return Finding(
            code="VCF_REFERENCE_BUILD_MISMATCH",
            severity="error",
            scope="file",
            message="The registered sequence is labeled with the other build. Liftover is not performed.",
            rule="TIM-53 §3.8",
        )
    return None


@dataclass(frozen=True)
class ReferenceRecordResult:
    findings: tuple[Finding, ...]
    comparable: bool
    mismatched: bool
    blocks_record: bool


def compare_ref(
    *,
    chrom: str,
    pos_text: str,
    ref: str,
    alt: str,
    registry: RegisteredReference | None,
    line_number: int | None = None,
) -> ReferenceRecordResult:
    """Run §3.2 rules 2, 4, 5, and 9 when a reference is registered.

    ``registry is None`` records nothing. That is the TIM-56 ingestion path.
    """
    if registry is None:
        return ReferenceRecordResult((), False, False, False)
    if chrom == "" or not is_sequence(ref) or vcf_integer(pos_text) is None:
        return ReferenceRecordResult((), False, False, False)
    contig = registry.contigs.get(chrom)
    if contig is None:
        return ReferenceRecordResult(
            (
                _record(
                    "REC_CONTIG_UNKNOWN",
                    "error",
                    "The contig is not on the registered reference.",
                    line_number,
                    "CHROM",
                    chrom,
                ),
            ),
            False,
            False,
            True,
        )
    findings: list[Finding] = []
    blocks = False
    if contig.mitochondrial:
        findings.append(
            _record(
                "REC_CONTIG_MITO",
                "warning",
                "The registered reference marks this contig as mitochondrial.",
                line_number,
                "CHROM",
                chrom,
            )
        )
        blocks = True
    pos = vcf_integer(pos_text)
    assert pos is not None
    if pos < 0 or pos > contig.length + 1:
        findings.append(
            _record(
                "REC_POS_OUT_OF_RANGE",
                "error",
                "POS is outside 0 through N+1 for the registered contig.",
                line_number,
                "POS",
                pos_text,
            )
        )
        return ReferenceRecordResult(tuple(findings), False, False, True)
    if pos == 0 or pos == contig.length + 1:
        return ReferenceRecordResult(tuple(findings), False, False, True)
    end = pos + len(ref) - 1
    if end > contig.length:
        findings.append(
            _record(
                "REC_REF_INTERVAL_OUT_OF_RANGE",
                "error",
                "The REF interval passes the end of the registered contig. Bases are not compared.",
                line_number,
                "REF",
                ref,
            )
        )
        return ReferenceRecordResult(tuple(findings), False, False, True)
    if blocks:
        return ReferenceRecordResult(tuple(findings), False, False, True)
    if alt == ".":
        return ReferenceRecordResult(tuple(findings), False, False, False)
    expected = contig.sequence[pos - 1 : pos - 1 + len(ref)]
    if expected.upper() != ref.upper():
        findings.append(
            _record(
                "REC_REF_MISMATCH",
                "error",
                "REF does not match the registered sequence. The build is not changed.",
                line_number,
                "REF",
                ref,
            )
        )
        return ReferenceRecordResult(tuple(findings), True, True, True)
    return ReferenceRecordResult(tuple(findings), True, False, False)


def mismatch_blocks_file(eligible_total: int, eligible_on_mismatch: int) -> bool:
    """True only when the otherwise-eligible set is non-empty and entirely mismatched."""
    return eligible_total > 0 and eligible_on_mismatch == eligible_total


def _record(
    code: str,
    severity: str,
    message: str,
    line_number: int | None,
    field: str,
    value: str,
) -> Finding:
    return Finding(
        code=code,
        severity=severity,
        scope="record",
        message=message,
        line_number=line_number,
        field=field,
        value=value,
        rule="TIM-53 §3.2 reference comparison",
    )
