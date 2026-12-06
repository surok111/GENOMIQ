"""Record one immutable acceptance evaluation.

``record_evaluation`` cites one completed execution. A ``not_mvp`` execution
is ``REJECTED`` only when a durable content ``VCF_NO_DATA_RECORDS`` rejection
is already stored for that execution's artifact and extraction profile.
``header_shape`` alone is not a rejection code. ``record_rejection_evaluation``
cites an early file-level rejection and no parser execution.

The caller owns the transaction. Neither function commits or rolls it back.
They do not set ``current_evaluation_id`` or ``file_outcome``, and they do
not write an adoption request or an observation.

The decision is TIM-53 section 3.5, which the approved design adopts.
Gate codes are taken from the execution's interpretation rows, the cited
validation rows, and the execution columns that already store a file gate.
A supplied decision, finding set, or count that disagrees is rejected
before any row is inserted. Info codes are not closed gates.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Mapping

from psycopg.pq import TransactionStatus

from wes_wgs_schema.repository import (
    AcceptanceEvaluation,
    get_acceptance_evaluation,
    get_file_level_rejection,
    insert_acceptance_evaluation,
    insert_acceptance_finding,
)

_CATALOG = frozenset(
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
_FILE_REJECTION = frozenset(
    {
        "VCF_NOT_VCF",
        "VCF_BCF_UNSUPPORTED",
        "VCF_PEDIGREE_UNSUPPORTED",
        "VCF_FILEFORMAT_MISSING",
        "VCF_VERSION_UNSUPPORTED",
        "VCF_GVCF_UNSUPPORTED",
        "VCF_MULTISAMPLE",
        "VCF_NOT_GERMLINE",
        "VCF_NO_DATA_RECORDS",
        "VCF_HEADER_COLUMNS",
    }
)
_FILE_BLOCK = frozenset(
    {
        "VCF_GERMLINE_NOT_DECLARED",
        "VCF_GERMLINE_MALFORMED",
        "VCF_BUILD_MISSING",
        "VCF_BUILD_AMBIGUOUS",
        "VCF_BUILD_NOT_CONFIRMED",
        "VCF_REFERENCE_NOT_CONFIGURED",
        "VCF_REFERENCE_BUILD_MISMATCH",
    }
)
_WARNINGS = frozenset(
    {
        "VCF_SITES_ONLY",
        "REC_GT_MISSING",
        "REC_GT_PLOIDY_UNSUPPORTED",
        "REC_GT_PHASE_UNSUPPORTED",
        "REC_GT_CALLS_INVALID",
        "REC_GT_CALLS_UNSUPPORTED",
        "REC_REPEATED_CALL",
        "REC_UNSUPPORTED",
        "REC_CONTIG_MITO",
        "REC_FORMAT_UNDECLARED",
    }
)
_RECORD_ERRORS = frozenset(
    {
        "REC_COLUMNS",
        "REC_ALLELE_INVALID",
        "REC_GT_INVALID",
        "REC_POS_OUT_OF_RANGE",
        "REC_REF_INTERVAL_OUT_OF_RANGE",
        "REC_CONTIG_UNKNOWN",
        "REC_CONFLICT",
        "REC_FIELD_TYPE",
        "REC_REF_MISMATCH",
    }
)
_NOT_ELIGIBLE = frozenset(
    {
        "REC_POS_OUT_OF_RANGE",
        "REC_REF_INTERVAL_OUT_OF_RANGE",
        "REC_CONTIG_UNKNOWN",
        "REC_FIELD_TYPE",
    }
)
_BUILD_CODES = {
    "missing": "VCF_BUILD_MISSING",
    "ambiguous": "VCF_BUILD_AMBIGUOUS",
    "not_confirmed": "VCF_BUILD_NOT_CONFIRMED",
}
_GERMLINE_CODES = {
    "false": "VCF_NOT_GERMLINE",
    "absent": "VCF_GERMLINE_NOT_DECLARED",
    "malformed": "VCF_GERMLINE_MALFORMED",
}
_ELIGIBLE_CLASSES = frozenset({"snv", "small_indel"})
_DIPLOID = re.compile(r"^[0-9]+[/|][0-9]+$")
_COMPLETED = "an evaluation cites a completed execution of its analysis contract"
_VALIDATION = "an accepted evaluation cites a completed validation of its execution"


class EvaluationError(RuntimeError):
    """The evaluation workflow refused the request or wrote nothing."""


def record_evaluation(
    conn,
    *,
    analysis_acceptance_evaluation_id: str,
    parser_execution_id: str,
    decision: str,
    finding_ids: Mapping[str, str],
    reference_validation_id: str | None = None,
    record_count: int | None = None,
    allele_count: int | None = None,
    validation_record_count: int | None = None,
    validation_allele_count: int | None = None,
) -> AcceptanceEvaluation:
    """Insert the computed evaluation and one finding per closed gate.

    ``decision`` and ``finding_ids`` must equal the gates computed from the
    execution. ``finding_ids`` maps each closed-gate code to a caller-supplied
    finding id. Counts, when supplied, must equal the stored interpretation
    and validation rows. Info codes are not findings of this evaluation.
    """
    _require_open_transaction(conn)
    evaluation_id = _uuid_text(analysis_acceptance_evaluation_id, "analysis_acceptance_evaluation_id")
    execution_id = _uuid_text(parser_execution_id, "parser_execution_id")
    validation_id = (
        None
        if reference_validation_id is None
        else _uuid_text(reference_validation_id, "reference_validation_id")
    )
    supplied = _supplied_findings(finding_ids)
    if get_acceptance_evaluation(conn, evaluation_id) is not None:
        raise EvaluationError("an acceptance evaluation is immutable")
    execution = _lock_execution(conn, execution_id)
    if execution["execution_status"] != "completed" or not _contract_matches(execution):
        raise EvaluationError(_COMPLETED)
    evidence = _evidence(conn, execution_id)
    _reject_count(record_count, evidence["record_count"])
    _reject_count(allele_count, evidence["allele_count"])
    outcome, cited = _outcome(conn, execution, execution_id, evidence, validation_id)
    if cited is not None:
        _reject_count(
            validation_record_count,
            _validation_count(conn, cited, "reference_validation_record"),
        )
        _reject_count(
            validation_allele_count,
            _validation_count(conn, cited, "reference_validation_allele"),
        )
    elif validation_record_count is not None or validation_allele_count is not None:
        raise EvaluationError("application-supplied count does not match the execution")
    if decision != outcome["decision"]:
        raise EvaluationError("acceptance decision does not match the execution gates")
    if set(supplied) != outcome["findings"]:
        raise EvaluationError("acceptance findings do not match the closed gates")
    insert_acceptance_evaluation(
        conn,
        AcceptanceEvaluation(
            evaluation_id,
            execution["analysis_id"],
            execution_id,
            execution["source_artifact_id"],
            outcome["decision"],
            execution["contract_id"],
            execution["contract_version"],
            cited,
            outcome.get("file_level_rejection_id"),
        ),
    )
    for code in sorted(outcome["findings"]):
        insert_acceptance_finding(conn, supplied[code], evaluation_id, code)
    stored = get_acceptance_evaluation(conn, evaluation_id)
    if stored is None:
        raise EvaluationError(_COMPLETED)
    return stored


def record_rejection_evaluation(
    conn,
    *,
    analysis_acceptance_evaluation_id: str,
    analysis_id: str,
    file_level_rejection_id: str,
    decision: str,
    finding_ids: Mapping[str, str],
) -> AcceptanceEvaluation:
    """Insert a rejection-only evaluation for an early file-level rejection.

    The cited rejection must be ``VCF_NOT_VCF`` or ``VCF_HEADER_COLUMNS``.
    ``VCF_NO_DATA_RECORDS`` stays on ``record_evaluation`` with its execution.
    """
    _require_open_transaction(conn)
    evaluation_id = _uuid_text(analysis_acceptance_evaluation_id, "analysis_acceptance_evaluation_id")
    analysis = _uuid_text(analysis_id, "analysis_id")
    rejection_id = _uuid_text(file_level_rejection_id, "file_level_rejection_id")
    if decision != "REJECTED":
        raise EvaluationError("file-level rejection provenance does not match the evaluation")
    supplied = _supplied_findings(finding_ids)
    if get_acceptance_evaluation(conn, evaluation_id) is not None:
        raise EvaluationError("an acceptance evaluation is immutable")
    rejection = get_file_level_rejection(conn, rejection_id)
    if rejection is None or rejection.rejection_code not in {"VCF_NOT_VCF", "VCF_HEADER_COLUMNS"}:
        raise EvaluationError("file-level rejection provenance does not match the evaluation")
    if rejection.derivation == "suffix" and rejection.rejection_code != "VCF_NOT_VCF":
        raise EvaluationError("file-level rejection provenance does not match the evaluation")
    if set(supplied) != {rejection.rejection_code}:
        raise EvaluationError("acceptance findings do not match the closed gates")
    row = conn.execute(
        """
        SELECT analysis.contract_id, analysis.contract_version, source.source_artifact_id
        FROM wes_wgs.analysis AS analysis
        JOIN wes_wgs.analysis_source AS source
          ON source.analysis_id = analysis.analysis_id
        WHERE analysis.analysis_id = %s
        """,
        (analysis,),
    ).fetchone()
    if row is None or str(row[2]) != rejection.source_artifact_id:
        raise EvaluationError("file-level rejection provenance does not match the evaluation")
    insert_acceptance_evaluation(
        conn,
        AcceptanceEvaluation(
            evaluation_id,
            analysis,
            None,
            rejection.source_artifact_id,
            "REJECTED",
            row[0],
            row[1],
            None,
            rejection.file_level_rejection_id,
        ),
    )
    insert_acceptance_finding(conn, supplied[rejection.rejection_code], evaluation_id, rejection.rejection_code)
    stored = get_acceptance_evaluation(conn, evaluation_id)
    if stored is None:
        raise EvaluationError("file-level rejection provenance does not match the evaluation")
    return stored


def _require_open_transaction(conn) -> None:
    if conn.info.transaction_status != TransactionStatus.INTRANS:
        raise EvaluationError(
            "evaluation persistence joins the caller's transaction and does not start or commit one"
        )


def _uuid_text(value: str, label: str) -> str:
    try:
        return str(uuid.UUID(str(value)))
    except (TypeError, ValueError, AttributeError) as exc:
        raise EvaluationError(f"{label} is not a UUID") from exc


def _supplied_findings(finding_ids: Mapping[str, str]) -> dict[str, str]:
    supplied: dict[str, str] = {}
    seen: set[str] = set()
    for code, finding_id in finding_ids.items():
        if code not in _CATALOG:
            raise EvaluationError("finding code is not in the catalog")
        text = _uuid_text(finding_id, "analysis_acceptance_finding_id")
        if text in seen:
            raise EvaluationError("acceptance findings do not match the closed gates")
        seen.add(text)
        supplied[code] = text
    return supplied


def _lock_execution(conn, parser_execution_id: str) -> dict[str, str | None]:
    row = conn.execute(
        """
        SELECT execution.analysis_id, execution.source_artifact_id, execution.execution_status,
               execution.contract_id, execution.contract_version, execution.header_shape,
               execution.build_result, analysis.contract_id, analysis.contract_version,
               analysis.germline_assertion, artifact.declared_build, execution.source_extraction_id
        FROM wes_wgs.parser_execution AS execution
        JOIN wes_wgs.analysis AS analysis
          ON analysis.analysis_id = execution.analysis_id
        JOIN wes_wgs.source_artifact AS artifact
          ON artifact.source_artifact_id = execution.source_artifact_id
        WHERE execution.parser_execution_id = %s
        FOR SHARE OF execution
        """,
        (parser_execution_id,),
    ).fetchone()
    if row is None:
        raise EvaluationError(_COMPLETED)
    return {
        "analysis_id": str(row[0]),
        "source_artifact_id": str(row[1]),
        "execution_status": row[2],
        "contract_id": row[3],
        "contract_version": row[4],
        "header_shape": row[5],
        "build_result": row[6],
        "analysis_contract_id": row[7],
        "analysis_contract_version": row[8],
        "germline_assertion": row[9],
        "declared_build": row[10],
        "source_extraction_id": str(row[11]),
    }


def _durable_no_data_rejection(conn, execution: dict[str, str | None]) -> str | None:
    row = conn.execute(
        """
        SELECT rejection.file_level_rejection_id, rejection.rejection_code
        FROM wes_wgs.file_level_rejection AS rejection
        JOIN wes_wgs.source_extraction AS extraction
          ON extraction.source_artifact_id = rejection.source_artifact_id
         AND extraction.extraction_profile_id = rejection.extraction_profile_id
        WHERE extraction.source_extraction_id = %s
          AND rejection.source_artifact_id = %s
          AND rejection.derivation = 'content'
          AND rejection.suffix_class = ''
        """,
        (execution["source_extraction_id"], execution["source_artifact_id"]),
    ).fetchone()
    if row is None or row[1] != "VCF_NO_DATA_RECORDS":
        return None
    return str(row[0])


def _contract_matches(execution: dict[str, str | None]) -> bool:
    return (
        execution["contract_id"] == execution["analysis_contract_id"]
        and execution["contract_version"] == execution["analysis_contract_version"]
    )


def _evidence(conn, parser_execution_id: str) -> dict:
    records = conn.execute(
        """
        SELECT source_record_id, structural_disposition, genotype_state, gt_key_disposition,
               genotype_text, blocking_svtype, finding_codes
        FROM wes_wgs.parser_record_interpretation
        WHERE parser_execution_id = %s
        """,
        (parser_execution_id,),
    ).fetchall()
    alleles = conn.execute(
        """
        SELECT source_allele_id, source_record_id, allele_state, primary_class,
               allele_reasons, finding_codes
        FROM wes_wgs.parser_allele_interpretation
        WHERE parser_execution_id = %s
        """,
        (parser_execution_id,),
    ).fetchall()
    codes: set[str] = set()
    for row in records:
        codes.update(row[6] or ())
    for row in alleles:
        codes.update(row[5] or ())
    return {
        "records": records,
        "alleles": alleles,
        "codes": codes,
        "record_count": len(records),
        "allele_count": len(alleles),
    }


def _outcome(conn, execution, parser_execution_id: str, evidence: dict, validation_id: str | None):
    codes = set(evidence["codes"])
    shape = execution["header_shape"]
    if shape == "sites_only":
        codes.add("VCF_SITES_ONLY")
    if shape != "not_mvp":
        build_code = _BUILD_CODES.get(execution["build_result"] or "")
        if build_code:
            codes.add(build_code)
        if "VCF_GVCF_UNSUPPORTED" not in codes and _FILE_REJECTION.isdisjoint(codes):
            germline_code = _GERMLINE_CODES.get(execution["germline_assertion"] or "")
            if germline_code:
                codes.add(germline_code)
    if _all_lines_are_columns(evidence["records"]):
        codes.add("REC_COLUMNS")
    rejection = set(codes & _FILE_REJECTION)
    if _all_lines_are_columns(evidence["records"]):
        rejection.add("REC_COLUMNS")
    if shape == "not_mvp":
        stored = _durable_no_data_rejection(conn, execution)
        if stored is None:
            raise EvaluationError("the execution does not store the file-level rejection code")
        return {
            "decision": "REJECTED",
            "findings": {"VCF_NO_DATA_RECORDS"},
            "file_level_rejection_id": stored,
        }, _optional_validation(conn, parser_execution_id, validation_id)
    if rejection:
        return {"decision": "REJECTED", "findings": rejection}, _optional_validation(
            conn, parser_execution_id, validation_id
        )
    blocking = set(codes & _FILE_BLOCK)
    if _reference_is_unconfigured(conn, execution):
        blocking.add("VCF_REFERENCE_NOT_CONFIGURED")
    if blocking:
        return {"decision": "BLOCKED", "findings": blocking}, _optional_validation(
            conn, parser_execution_id, validation_id
        )
    cited = _required_validation(conn, parser_execution_id, validation_id)
    validation_codes = _validation_codes(conn, cited)
    codes.update(validation_codes)
    blocking = set(codes & _FILE_BLOCK)
    if _mismatch_blocks(conn, parser_execution_id, cited, evidence):
        blocking.add("REC_REF_MISMATCH")
    if blocking:
        return {"decision": "BLOCKED", "findings": blocking}, cited
    warnings = set(codes & _WARNINGS)
    record_errors = set(codes & _RECORD_ERRORS)
    normalized = _normalized_records(conn, execution["analysis_id"], parser_execution_id)
    if (
        normalized
        and _eligible_count(conn, parser_execution_id, cited, evidence) > 0
        and not warnings
        and not record_errors
        and _normalized_records_are_diploid(conn, cited, evidence, normalized)
    ):
        return {"decision": "ACCEPTED", "findings": set()}, cited
    return {"decision": "ACCEPTED_WITH_WARNINGS", "findings": warnings | record_errors}, cited


def _all_lines_are_columns(records) -> bool:
    if not records:
        return False
    return all(row[1] == "unparsed" and "REC_COLUMNS" in (row[6] or ()) for row in records)


def _reference_is_unconfigured(conn, execution) -> bool:
    build = execution["declared_build"]
    if execution["build_result"] != "confirmed" or build not in {"GRCh37", "GRCh38"}:
        return False
    row = conn.execute(
        """
        SELECT 1
        FROM wes_wgs.reference_sequence
        WHERE assembly = %s
        LIMIT 1
        """,
        (build,),
    ).fetchone()
    return row is None


def _optional_validation(conn, parser_execution_id: str, validation_id: str | None) -> str | None:
    if validation_id is None:
        return None
    return _required_validation(conn, parser_execution_id, validation_id)


def _required_validation(conn, parser_execution_id: str, validation_id: str | None) -> str:
    if validation_id is None:
        raise EvaluationError(_VALIDATION)
    row = conn.execute(
        """
        SELECT execution_status
        FROM wes_wgs.reference_validation
        WHERE reference_validation_id = %s
          AND parser_execution_id = %s
        """,
        (validation_id, parser_execution_id),
    ).fetchone()
    if row is None or row[0] != "completed":
        raise EvaluationError(_VALIDATION)
    return validation_id


def _validation_codes(conn, validation_id: str) -> set[str]:
    rows = conn.execute(
        """
        SELECT finding_codes
        FROM wes_wgs.reference_validation_record
        WHERE reference_validation_id = %s
        """,
        (validation_id,),
    ).fetchall()
    codes: set[str] = set()
    for row in rows:
        codes.update(row[0] or ())
    return codes


def _mismatch_blocks(conn, parser_execution_id: str, validation_id: str, evidence: dict) -> bool:
    eligible = _eligible_rows(conn, parser_execution_id, validation_id, evidence)
    return bool(eligible) and all("REC_REF_MISMATCH" in (row["validation_codes"]) for row in eligible)


def _eligible_count(conn, parser_execution_id: str, validation_id: str, evidence: dict) -> int:
    return len(_eligible_rows(conn, parser_execution_id, validation_id, evidence))


def _eligible_rows(conn, parser_execution_id: str, validation_id: str, evidence: dict) -> list[dict]:
    validation = {
        str(row[0]): row
        for row in conn.execute(
            """
            SELECT source_record_id, mitochondrial, internal_disposition, finding_codes
            FROM wes_wgs.reference_validation_record
            WHERE reference_validation_id = %s
            """,
            (validation_id,),
        ).fetchall()
    }
    records = {str(row[0]): row for row in evidence["records"]}
    sources = {
        str(row[0]): row
        for row in conn.execute(
            """
            SELECT record.source_record_id, record.chrom, record.pos_text, record.ref_text
            FROM wes_wgs.source_record AS record
            JOIN wes_wgs.parser_record_interpretation AS interpretation
              ON interpretation.source_record_id = record.source_record_id
            WHERE interpretation.parser_execution_id = %s
            """,
            (parser_execution_id,),
        ).fetchall()
    }
    eligible = []
    for allele in evidence["alleles"]:
        record_id = str(allele[1])
        record = records.get(record_id)
        source = sources.get(record_id)
        checked = validation.get(record_id)
        reasons = tuple(allele[4] or ())
        allele_codes = set(allele[5] or ())
        if (
            record is None
            or source is None
            or checked is None
            or allele[2] != "USABLE"
            or allele[3] not in _ELIGIBLE_CLASSES
            or reasons
            or record[5]
            or "REC_ALLELE_INVALID" in allele_codes
            or not source[1]
            or not source[2]
            or not source[3]
            or checked[1]
            or checked[2] is not None
            or _NOT_ELIGIBLE.intersection(checked[3] or ())
        ):
            continue
        eligible.append({"validation_codes": set(checked[3] or ())})
    return eligible


def _normalized_records(conn, analysis_id: str | None, parser_execution_id: str) -> set[str]:
    rows = conn.execute(
        """
        SELECT allele.source_record_id
        FROM wes_wgs.normalization_link AS link
        JOIN wes_wgs.source_allele AS allele
          ON allele.source_allele_id = link.source_allele_id
        WHERE link.analysis_id = %s
          AND link.parser_execution_id = %s
          AND link.normalization_status = 'SUCCEEDED'
        """,
        (analysis_id, parser_execution_id),
    ).fetchall()
    return {str(row[0]) for row in rows}


def _normalized_records_are_diploid(conn, validation_id: str, evidence: dict, normalized: set[str]) -> bool:
    validation = {
        str(row[0]): row
        for row in conn.execute(
            """
            SELECT source_record_id, mitochondrial, internal_disposition
            FROM wes_wgs.reference_validation_record
            WHERE reference_validation_id = %s
            """,
            (validation_id,),
        ).fetchall()
    }
    records = {str(row[0]): row for row in evidence["records"]}
    for record_id in normalized:
        record = records.get(record_id)
        checked = validation.get(record_id)
        if record is None or checked is None:
            return False
        text = record[4]
        codes = set(record[6] or ())
        if (
            record[2] != "PRESENT"
            or record[3] != "single"
            or text is None
            or _DIPLOID.fullmatch(text) is None
            or record[5]
            or checked[1]
            or checked[2] is not None
            or codes.intersection(_WARNINGS | _RECORD_ERRORS)
        ):
            return False
    return True


def _reject_count(supplied: int | None, actual: int) -> None:
    if supplied is not None and supplied != actual:
        raise EvaluationError("application-supplied count does not match the execution")


def _validation_count(conn, validation_id: str, table: str) -> int:
    if table not in {"reference_validation_record", "reference_validation_allele"}:
        raise EvaluationError("application-supplied count does not match the execution")
    return conn.execute(f"SELECT count(*) FROM wes_wgs.{table} WHERE reference_validation_id = %s", (validation_id,)).fetchone()[0]
