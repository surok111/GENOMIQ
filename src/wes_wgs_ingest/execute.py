"""Run one parser execution against an analysis's selected sealed extraction.

The caller owns the transaction. ``select_sealed_extraction`` and
``run_parser`` do not commit. They require a transaction that is already
open. The execution row is inserted in that transaction. Interpretation
writes, completion, and the latest-pointer update run in a savepoint. If
that work raises ``ParserError``, the savepoint removes the interpretation
rows and the same execution is marked failed with ``interrupted``. Its id
and sequence stay. A later run inserts a new execution id. If the caller
rolls back the outer transaction, the failed row disappears with it because
it was never committed.

Profile identity is the approved tuple stored on ``parser_execution``:
implementation, version, contract, and ``parser_profile``. The profile value
is the SHA-256 of ``CONFIGURATION_TEXT``. There is no parser-profile table.
``execution_sequence`` is left for the database trigger. This module does not
calculate it and does not write ``current_evaluation_id`` or ``file_outcome``.
The structural TIM-53 outcome is returned to the caller.

A gVCF allele is a file rejection. ``parser_allele_interpretation.primary_class``
has no ``gvcf`` value, so the interpretation stores ``invalid`` and
``NOT_ASSESSED``. The source allele token is unchanged.
"""

from __future__ import annotations

import hashlib
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from psycopg.pq import TransactionStatus

from wes_wgs_ingest.model import Inspection, RecordView
from wes_wgs_ingest.parse import (
    CONTRACT_ID,
    CONTRACT_VERSION,
    ParseSession,
    fingerprint,
    vcf_integer,
)
from wes_wgs_schema.repository import (
    AlleleInterpretation,
    ParserExecution,
    RecordInterpretation,
    complete_parser_execution,
    fail_parser_execution,
    get_parser_execution,
    insert_allele_interpretation,
    insert_parser_execution,
    insert_record_interpretation,
    set_latest_parser_execution,
    set_selected_source_extraction,
)

PARSER_IMPLEMENTATION = "wes_wgs_parse"
PARSER_VERSION = "2"
CONFIGURATION_TEXT = (
    "classifications=interpretation-rows\n"
    "source-rows=immutable\n"
    "germline=stored-class\n"
    "reference-validation=not-run\n"
    "normalization=not-run\n"
    "structural-outcome=returned\n"
    "clinical-file-outcome=not-written\n"
    "gvcf-primary-class=invalid\n"
    "sites-only-unparsed=not-assessed\n"
    "unsupported-header=preserve-only\n"
    "preservation-only-row-validation=columns-chrom-pos-ref-alt-nonempty\n"
)
PARSER_PROFILE = hashlib.sha256(CONFIGURATION_TEXT.encode("utf-8")).hexdigest()
ALTERNATE_PARSER_VERSION = "2"
ALTERNATE_CONFIGURATION_TEXT = CONFIGURATION_TEXT + "profile=alternate\n"
ALTERNATE_PARSER_PROFILE = hashlib.sha256(
    ALTERNATE_CONFIGURATION_TEXT.encode("utf-8")
).hexdigest()

_FINDING_CODES = frozenset(
    {
        "VCF_NOT_VCF",
        "VCF_BCF_UNSUPPORTED",
        "VCF_PEDIGREE_UNSUPPORTED",
        "VCF_FILEFORMAT_MISSING",
        "VCF_VERSION_UNSUPPORTED",
        "VCF_GVCF_UNSUPPORTED",
        "VCF_MULTISAMPLE",
        "VCF_NOT_GERMLINE",
        "VCF_GERMLINE_NOT_DECLARED",
        "VCF_GERMLINE_MALFORMED",
        "VCF_SITES_ONLY",
        "VCF_NO_DATA_RECORDS",
        "VCF_HEADER_COLUMNS",
        "VCF_BUILD_MISSING",
        "VCF_BUILD_AMBIGUOUS",
        "VCF_BUILD_NOT_CONFIRMED",
        "VCF_REFERENCE_NOT_CONFIGURED",
        "VCF_REFERENCE_BUILD_MISMATCH",
        "VCF_LIFTOVER_FORBIDDEN",
        "REC_COLUMNS",
        "REC_NO_ALTERNATE",
        "REC_ALLELE_INVALID",
        "REC_GT_INVALID",
        "REC_GT_MISSING",
        "REC_GT_PLOIDY_UNSUPPORTED",
        "REC_GT_PHASE_UNSUPPORTED",
        "REC_GT_CALLS_INVALID",
        "REC_GT_CALLS_UNSUPPORTED",
        "REC_REF_MISMATCH",
        "REC_POS_OUT_OF_RANGE",
        "REC_REF_INTERVAL_OUT_OF_RANGE",
        "REC_CONTIG_UNKNOWN",
        "REC_IDENTICAL_SOURCE",
        "REC_REPEATED_CALL",
        "REC_CONFLICT",
        "REC_UNSUPPORTED",
        "REC_CONTIG_MITO",
        "REC_FORMAT_UNDECLARED",
        "REC_FIELD_TYPE",
        "REC_ALLELE_DECOMPOSED",
        "REC_NORMALIZED_EQUIVALENT",
    }
)
_ALLELE_REASONS = frozenset(
    {
        "spanning_deletion",
        "symbolic",
        "complex",
        "long_indel",
        "structural_variant",
        "cnv",
        "repeat_expansion",
    }
)
_PRIMARY_CLASSES = frozenset(
    {
        "snv",
        "small_indel",
        "long_indel",
        "complex",
        "symbolic",
        "breakend",
        "spanning_deletion",
        "invalid",
    }
)
_BUILDS = frozenset({"GRCh37", "GRCh38"})


class ParserError(RuntimeError):
    """The parser workflow refused the execution or abandoned a partial write."""


@dataclass(frozen=True)
class ParserRun:
    parser_execution_id: str
    analysis_id: str
    source_extraction_id: str
    execution_status: str
    execution_sequence: int
    reused: bool
    structural_outcome: str | None
    finding_codes: tuple[str, ...]
    findings: tuple[tuple[str, str | None], ...]
    record_count: int
    allele_count: int
    failure_reason: str | None


@dataclass(frozen=True)
class _AnalysisLock:
    analysis_id: str
    contract_id: str
    contract_version: str
    germline_assertion: str
    selected_source_extraction_id: str | None
    source_artifact_id: str | None


@dataclass(frozen=True)
class _ExtractionLock:
    source_extraction_id: str
    source_artifact_id: str
    extraction_status: str


@dataclass(frozen=True)
class _Artifact:
    content_sha256: str
    byte_size: int
    ingestion_profile_version: str
    declared_build: str | None


def select_sealed_extraction(conn, analysis_id: str, source_extraction_id: str) -> None:
    """Point the analysis at a sealed extraction of its artifact.

    The selected extraction may change only while the analysis has no parser
    execution, acceptance evaluation, or observation. Selecting the current
    extraction again does not write.
    """
    _require_open_transaction(conn)
    analysis = _lock_analysis(conn, analysis_id)
    extraction = _lock_extraction(conn, source_extraction_id)
    if extraction.extraction_status != "sealed":
        raise ParserError("selected extraction must be sealed")
    if extraction.source_artifact_id != analysis.source_artifact_id:
        raise ParserError("selected extraction must be an attempt of the analysis artifact")
    if analysis.selected_source_extraction_id == source_extraction_id:
        return
    if analysis.selected_source_extraction_id is not None and _selection_is_frozen(
        conn, analysis_id
    ):
        raise ParserError(
            "selected extraction is immutable once an execution, evaluation, or observation exists"
        )
    set_selected_source_extraction(conn, analysis_id, source_extraction_id)


def run_parser(
    conn,
    analysis_id: str,
    path,
    *,
    rerun: bool = False,
    parser_profile: str | None = None,
    parser_version: str | None = None,
    germline_text: str | None = None,
    after_interpretations: Callable[[str], None] | None = None,
) -> ParserRun:
    """Interpret the selected sealed extraction and finish the execution.

    A running execution for the same analysis, extraction, and parser profile
    is returned. A completed one is returned unless ``rerun`` is set. A failed
    execution does not block a new id. ``germline_text`` is the original
    supplied assertion and is attached only when the analysis stored
    ``malformed``. ``after_interpretations`` runs after the interpretation
    rows and before completion, while the analysis lock is still held.
    """
    _require_open_transaction(conn)
    profile = parser_profile or PARSER_PROFILE
    version = parser_version or PARSER_VERSION
    if not profile or not version:
        raise ParserError("parser profile and version are required")
    source = Path(path)
    analysis = _lock_analysis(conn, analysis_id)
    if analysis.contract_id != CONTRACT_ID or analysis.contract_version != CONTRACT_VERSION:
        raise ParserError("analysis contract does not match the parser contract")
    if analysis.selected_source_extraction_id is None:
        raise ParserError(
            "an execution starts only for the analysis's selected sealed extraction"
        )
    extraction = _lock_extraction(conn, analysis.selected_source_extraction_id)
    if extraction.extraction_status != "sealed":
        raise ParserError("an execution starts only for a sealed extraction")
    if extraction.source_artifact_id != analysis.source_artifact_id:
        raise ParserError("selected extraction must be an attempt of the analysis artifact")
    artifact = _load_artifact(conn, extraction.source_artifact_id)
    digest, size = fingerprint(source)
    if digest != artifact.content_sha256 or size != artifact.byte_size:
        raise ParserError("the VCF bytes do not match the selected extraction")
    existing = _profile_executions(
        conn, analysis_id, extraction.source_extraction_id, profile
    )
    inspection = _inspect(source, analysis.germline_assertion, germline_text)
    if not inspection.source_identity_matches or (
        inspection.content_sha256, inspection.byte_size
    ) != (digest, size):
        raise ParserError("the VCF bytes changed during parsing")
    running = next((row for row in existing if row[1] == "running"), None)
    if running is not None:
        return _run_from_stored(conn, str(running[0]), inspection, reused=True)
    completed = [row for row in existing if row[1] == "completed"]
    if completed and not rerun:
        chosen = max(completed, key=lambda row: (row[2], row[3]))
        return _run_from_stored(conn, str(chosen[0]), inspection, reused=True)
    header_shape = _header_shape(conn, extraction.source_extraction_id, inspection)
    build_result = _build_result(header_shape, artifact.declared_build, inspection)
    execution = _insert_execution(
        conn,
        analysis,
        extraction,
        artifact,
        profile,
        version,
        header_shape,
        build_result,
    )
    try:
        with conn.transaction():
            record_count, allele_count = _write_interpretations(
                conn,
                execution,
                inspection,
            )
            if after_interpretations is not None:
                after_interpretations(execution.parser_execution_id)
            complete_parser_execution(conn, execution.parser_execution_id)
            set_latest_parser_execution(
                conn, analysis.analysis_id, execution.parser_execution_id
            )
    except ParserError:
        fail_parser_execution(conn, execution.parser_execution_id, "interrupted")
        failed = get_parser_execution(conn, execution.parser_execution_id)
        if failed is None:
            raise ParserError("parser execution was not stored")
        return _run_from_values(
            failed.parser_execution_id,
            failed.analysis_id,
            failed.source_extraction_id,
            failed.execution_status,
            failed.execution_sequence,
            False,
            inspection,
            0,
            0,
            failed.failure_reason,
        )
    stored = get_parser_execution(conn, execution.parser_execution_id)
    if stored is None:
        raise ParserError("parser execution was not stored")
    return _run_from_values(
        stored.parser_execution_id,
        stored.analysis_id,
        stored.source_extraction_id,
        stored.execution_status,
        stored.execution_sequence,
        False,
        inspection,
        record_count,
        allele_count,
        stored.failure_reason,
    )


def _require_open_transaction(conn) -> None:
    if conn.info.transaction_status != TransactionStatus.INTRANS:
        raise ParserError(
            "the parser workflow joins the caller's transaction and does not start or commit one"
        )


def _lock_analysis(conn, analysis_id: str) -> _AnalysisLock:
    row = conn.execute(
        """
        SELECT analysis.contract_id, analysis.contract_version, analysis.germline_assertion,
               analysis.selected_source_extraction_id, source.source_artifact_id
        FROM wes_wgs.analysis AS analysis
        LEFT JOIN wes_wgs.analysis_source AS source
          ON source.analysis_id = analysis.analysis_id
        WHERE analysis.analysis_id = %s
        FOR UPDATE OF analysis
        """,
        (analysis_id,),
    ).fetchone()
    if row is None:
        raise ParserError("analysis does not exist")
    return _AnalysisLock(
        analysis_id,
        row[0],
        row[1],
        row[2],
        None if row[3] is None else str(row[3]),
        None if row[4] is None else str(row[4]),
    )


def _lock_extraction(conn, source_extraction_id: str) -> _ExtractionLock:
    row = conn.execute(
        """
        SELECT source_artifact_id, extraction_status
        FROM wes_wgs.source_extraction
        WHERE source_extraction_id = %s
        FOR SHARE
        """,
        (source_extraction_id,),
    ).fetchone()
    if row is None:
        raise ParserError("source extraction does not exist")
    return _ExtractionLock(source_extraction_id, str(row[0]), row[1])


def _load_artifact(conn, source_artifact_id: str) -> _Artifact:
    row = conn.execute(
        """
        SELECT content_sha256, byte_size, ingestion_profile_version, declared_build
        FROM wes_wgs.source_artifact
        WHERE source_artifact_id = %s
        """,
        (source_artifact_id,),
    ).fetchone()
    if row is None:
        raise ParserError("source artifact does not exist")
    return _Artifact(str(row[0]).strip(), int(row[1]), row[2], row[3])


def _selection_is_frozen(conn, analysis_id: str) -> bool:
    row = conn.execute(
        """
        SELECT
            EXISTS (SELECT 1 FROM wes_wgs.parser_execution WHERE analysis_id = %s)
            OR EXISTS (
                SELECT 1 FROM wes_wgs.analysis_acceptance_evaluation WHERE analysis_id = %s
            )
            OR EXISTS (SELECT 1 FROM wes_wgs.observation WHERE analysis_id = %s)
        """,
        (analysis_id, analysis_id, analysis_id),
    ).fetchone()
    return bool(row[0])


def _profile_executions(conn, analysis_id: str, source_extraction_id: str, parser_profile: str):
    return conn.execute(
        """
        SELECT parser_execution_id, execution_status, started_at, execution_sequence
        FROM wes_wgs.parser_execution
        WHERE analysis_id = %s
          AND source_extraction_id = %s
          AND parser_profile = %s
        FOR UPDATE
        """,
        (analysis_id, source_extraction_id, parser_profile),
    ).fetchall()


def _inspect(path, germline_assertion: str, germline_text: str | None) -> Inspection:
    if germline_assertion not in {"true", "false", "absent", "malformed"}:
        raise ParserError("analysis germline assertion is not a stored class")
    session = ParseSession(
        path,
        germline=germline_assertion,
        germline_text=germline_text if germline_assertion == "malformed" else None,
    )
    session.set_retain_records(not session.header.preservation_only)
    return session.finish()


def _header_shape(conn, source_extraction_id: str, inspection: Inspection) -> str:
    count = conn.execute(
        """
        SELECT count(*)
        FROM wes_wgs.source_record
        WHERE source_extraction_id = %s
        """,
        (source_extraction_id,),
    ).fetchone()[0]
    if count == 0:
        return "not_mvp"
    if inspection.preservation_only:
        return "unassessed"
    if inspection.sites_only:
        return "sites_only"
    return "single_sample"


def _build_result(header_shape: str, declared_build: str | None, inspection: Inspection) -> str:
    if header_shape == "not_mvp":
        return "not_applicable"
    if declared_build in _BUILDS:
        return "confirmed"
    codes = set(inspection.codes())
    if "VCF_BUILD_AMBIGUOUS" in codes:
        return "ambiguous"
    if "VCF_BUILD_NOT_CONFIRMED" in codes:
        return "not_confirmed"
    return "missing"


def _insert_execution(
    conn,
    analysis: _AnalysisLock,
    extraction: _ExtractionLock,
    artifact: _Artifact,
    parser_profile: str,
    parser_version: str,
    header_shape: str,
    build_result: str,
) -> ParserExecution:
    if analysis.contract_id != CONTRACT_ID or analysis.contract_version != CONTRACT_VERSION:
        raise ParserError("analysis contract does not match the parser contract")
    return insert_parser_execution(
        conn,
        str(uuid.uuid4()),
        analysis.analysis_id,
        extraction.source_artifact_id,
        extraction.source_extraction_id,
        parser_implementation=PARSER_IMPLEMENTATION,
        parser_version=parser_version,
        parser_profile=parser_profile,
        contract_id=analysis.contract_id,
        contract_version=analysis.contract_version,
        ingestion_profile_version=artifact.ingestion_profile_version,
        content_sha256=artifact.content_sha256,
        byte_size=artifact.byte_size,
        header_shape=header_shape,
        build_result=build_result,
    )


def _write_interpretations(conn, execution: ParserExecution, inspection: Inspection) -> tuple[int, int]:
    if inspection.preservation_only:
        if conn.execute(
            "SELECT count(*) FROM wes_wgs.source_allele AS allele "
            "JOIN wes_wgs.source_record AS record USING (source_record_id) "
            "WHERE record.source_extraction_id = %s",
            (execution.source_extraction_id,),
        ).fetchone()[0]:
            raise ParserError("preservation-only extraction must not create source alleles")
        header = conn.execute(
            """
            SELECT line_text
            FROM wes_wgs.source_header_line
            WHERE source_extraction_id = %s AND left(line_text, 6) = '#CHROM'
            """,
            (execution.source_extraction_id,),
        ).fetchone()
        if header is None:
            raise ParserError("preservation-only extraction has no retained #CHROM header")
        expected_columns = len(header[0].split("\t"))
        if expected_columns < 8:
            raise ParserError("preservation-only extraction has an invalid #CHROM header")
        record_count = 0
        with conn.cursor(name="preserved_source_records") as cursor:
            cursor.execute(
                """
                SELECT source_record_id, retained_line
                FROM wes_wgs.source_record
                WHERE source_extraction_id = %s AND retention = 'unparsed'
                ORDER BY line_number
                """,
                (execution.source_extraction_id,),
            )
            for row in cursor:
                fields = row[1].split("\t")
                state = "NOT_ASSESSED"
                finding_codes: tuple[str, ...] = ()
                if len(fields) != expected_columns or row[1].endswith("\t"):
                    state = "INVALID"
                    finding_codes = ("REC_COLUMNS",)
                else:
                    invalid_fields = (
                        fields[0] == ""
                        or vcf_integer(fields[1]) is None
                        or vcf_integer(fields[1]) < 1
                        or fields[3] == ""
                        or fields[4] == ""
                    )
                    if invalid_fields:
                        state = "INVALID"
                        finding_codes = ("REC_FIELD_TYPE",)
                insert_record_interpretation(
                    conn,
                    RecordInterpretation(
                        execution.parser_execution_id,
                        str(row[0]),
                        execution.analysis_id,
                        execution.source_artifact_id,
                        execution.source_extraction_id,
                        "unparsed",
                        state,
                        "absent",
                        "MISSING",
                        None,
                        False,
                        finding_codes,
                    ),
                )
                record_count += 1
        source_count = conn.execute(
            "SELECT count(*) FROM wes_wgs.source_record WHERE source_extraction_id = %s",
            (execution.source_extraction_id,),
        ).fetchone()[0]
        if record_count != source_count:
            raise ParserError("preservation-only source records are not all unparsed")
        return record_count, 0
    records = conn.execute(
        """
        SELECT source_record_id, line_number, retention
        FROM wes_wgs.source_record
        WHERE source_extraction_id = %s
        ORDER BY line_number
        """,
        (execution.source_extraction_id,),
    ).fetchall()
    alleles = conn.execute(
        """
        SELECT allele.source_allele_id, allele.source_record_id, allele.alt_index, allele.alt_token
        FROM wes_wgs.source_allele AS allele
        JOIN wes_wgs.source_record AS record
          ON record.source_record_id = allele.source_record_id
        WHERE record.source_extraction_id = %s
        ORDER BY record.line_number, allele.alt_index
        """,
        (execution.source_extraction_id,),
    ).fetchall()
    views = {view.line_number: view for view in inspection.records}
    if set(views) != {int(row[1]) for row in records}:
        raise ParserError("the sealed extraction records do not match the parsed line numbers")
    alleles_by_record: dict[str, list[tuple]] = {}
    for row in alleles:
        alleles_by_record.setdefault(str(row[1]), []).append(row)
    record_count = 0
    allele_count = 0
    for row in records:
        record_id = str(row[0])
        view = views[int(row[1])]
        retention = row[2]
        if view.retention != retention:
            raise ParserError("parsed retention does not match the sealed source record")
        disposition, genotype_state, genotype_text = _genotype(inspection, view)
        insert_record_interpretation(
            conn,
            RecordInterpretation(
                execution.parser_execution_id,
                record_id,
                execution.analysis_id,
                execution.source_artifact_id,
                execution.source_extraction_id,
                retention,
                view.record_state,
                disposition,
                genotype_state,
                genotype_text,
                bool(view.attributes),
                _record_codes(view),
            ),
        )
        record_count += 1
        stored = alleles_by_record.get(record_id, [])
        parsed = [allele for allele in view.alleles if allele.storable]
        if {allele.alt_index for allele in parsed} != {int(item[2]) for item in stored}:
            raise ParserError("the sealed alleles do not match the parsed ALT indexes")
        parsed_by_index = {allele.alt_index: allele for allele in parsed}
        for item in stored:
            allele = parsed_by_index[int(item[2])]
            if allele.token != item[3]:
                raise ParserError("the sealed allele token does not match the parsed ALT token")
            insert_allele_interpretation(
                conn,
                AlleleInterpretation(
                    execution.parser_execution_id,
                    str(item[0]),
                    record_id,
                    execution.analysis_id,
                    execution.source_artifact_id,
                    execution.source_extraction_id,
                    allele.state,
                    _primary_class(allele.primary_class),
                    _reasons(allele.reasons),
                    _allele_codes(view, allele.token),
                ),
            )
            allele_count += 1
    return record_count, allele_count


def _genotype(inspection: Inspection, view: RecordView) -> tuple[str, str, str | None]:
    if inspection.sites_only and view.retention == "unparsed":
        return "sites_only", "NOT_ASSESSED", None
    return view.gt_key_disposition, view.genotype_state, view.genotype_text


def _primary_class(primary: str) -> str:
    if primary == "gvcf":
        return "invalid"
    if primary not in _PRIMARY_CLASSES:
        raise ParserError(f"allele primary class {primary} cannot be stored")
    return primary


def _reasons(reasons: tuple[str, ...]) -> tuple[str, ...]:
    unknown = [reason for reason in reasons if reason not in _ALLELE_REASONS]
    if unknown:
        raise ParserError(f"allele reason {unknown[0]} is not in the catalog")
    return tuple(dict.fromkeys(reasons))


def _record_codes(view: RecordView) -> tuple[str, ...]:
    return tuple(
        dict.fromkeys(
            finding.code
            for finding in view.findings
            if finding.scope != "allele" and finding.code in _FINDING_CODES
        )
    )


def _allele_codes(view: RecordView, token: str) -> tuple[str, ...]:
    return tuple(
        dict.fromkeys(
            finding.code
            for finding in view.findings
            if finding.scope == "allele"
            and finding.code in _FINDING_CODES
            and _finding_matches_token(finding.value, token)
        )
    )


def _finding_matches_token(value: str | None, token: str) -> bool:
    if value is None:
        return True
    return value == token or token.startswith(value)


def _run_from_stored(conn, parser_execution_id: str, inspection: Inspection, *, reused: bool) -> ParserRun:
    stored = get_parser_execution(conn, parser_execution_id)
    if stored is None:
        raise ParserError("parser execution was not stored")
    records = conn.execute(
        """
        SELECT count(*)
        FROM wes_wgs.parser_record_interpretation
        WHERE parser_execution_id = %s
        """,
        (parser_execution_id,),
    ).fetchone()[0]
    alleles = conn.execute(
        """
        SELECT count(*)
        FROM wes_wgs.parser_allele_interpretation
        WHERE parser_execution_id = %s
        """,
        (parser_execution_id,),
    ).fetchone()[0]
    return _run_from_values(
        stored.parser_execution_id,
        stored.analysis_id,
        stored.source_extraction_id,
        stored.execution_status,
        stored.execution_sequence,
        reused,
        inspection,
        int(records),
        int(alleles),
        stored.failure_reason,
    )


def _run_from_values(
    parser_execution_id: str,
    analysis_id: str,
    source_extraction_id: str,
    execution_status: str,
    execution_sequence: int,
    reused: bool,
    inspection: Inspection,
    record_count: int,
    allele_count: int,
    failure_reason: str | None,
) -> ParserRun:
    return ParserRun(
        parser_execution_id,
        analysis_id,
        source_extraction_id,
        execution_status,
        execution_sequence,
        reused,
        inspection.structural_outcome,
        tuple(inspection.codes()),
        tuple((finding.code, finding.value) for finding in inspection.findings),
        record_count,
        allele_count,
        failure_reason,
    )
