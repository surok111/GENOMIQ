"""Compatibility entry point for source extraction and parser execution.

Source rows are immutable. Parser states belong to an analysis-scoped
execution. The returned file_outcome is the inspection, not an adopted
clinical outcome; validation, evaluation and adoption remain separate.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from pathlib import Path

from dbconfig import database_identity, wes_wgs_database_url
from wes_wgs_ingest.execute import run_parser, select_sealed_extraction
from wes_wgs_ingest.extract import publish_extraction, publish_rejection
from wes_wgs_ingest.model import Finding, IngestError
from wes_wgs_ingest.parse import (
    CONTRACT_ID, CONTRACT_VERSION, ParseSession, classify_germline_assertion, fingerprint,
)
from wes_wgs_schema.migrate import upgrade
from wes_wgs_schema.repository import insert_analysis, insert_analysis_source

_BATCH = 200


@dataclass
class IngestResult:
    analysis_id: str
    source_artifact_id: str
    subject_id: str
    file_outcome: str | None
    structural_outcome: str | None
    complete: bool
    findings: tuple[Finding, ...]
    content_sha256: str
    byte_size: int
    parsed_records: int
    source_record_count: int
    allele_count: int
    vcf_version: str | None
    declared_build: str | None
    reused_artifact: bool
    max_buffer: int
    reference_status: str
    normalization_status: str = "not_run"
    analysis_ready: bool = False
    reference_checked: bool = False
    source_identity_matches: bool = True
    normalized_allele_count: int = 0
    contract_id: str = CONTRACT_ID
    contract_version: str = CONTRACT_VERSION
    source_extraction_id: str | None = None
    parser_execution_id: str | None = None
    file_level_rejection_id: str | None = None
    preservation_only: bool = False
    sample_count: int = 0

    def codes(self) -> list[str]:
        return [item.code for item in self.findings]


def ingest_vcf(
    path: Path | str,
    *,
    germline: str,
    database_url: str | None = None,
    subject_id: str | None = None,
    batch_size: int = _BATCH,
    on_batch=None,
    cleanup_on_interrupt: bool = True,
    identity_hook=None,
) -> IngestResult:
    """Import source identity then parse one fresh analysis on the current schema.

    The legacy true/false argument is translated to the external assertion.
    An interrupted extraction rolls back unless cleanup_on_interrupt is false;
    in that case a failed, unselected extraction is retained for audit. Batches
    are progress notifications, not commits of provisional interpretations.
    A retry may share the artifact or sealed extraction, never the analysis.
    """
    url = _require_url(database_url)
    if batch_size < 1:
        raise IngestError("INGEST_BATCH", "batch_size must be at least 1")
    path = Path(path)
    assertion = f"germline={germline}" if germline in {"true", "false"} else germline
    germline_class, germline_text = classify_germline_assertion(assertion)
    import psycopg

    session = ParseSession(
        path, germline=germline_class, germline_text=germline_text,
        identity_hook=identity_hook,
    )
    analysis_id = str(uuid.uuid4())
    subject = subject_id or str(uuid.uuid4())
    try:
        session.set_retain_records(False)
        inspection = session.finish()
        _check_identity(path, inspection)
        last_notified = 0

        def progress(count: int, finished: bool) -> None:
            nonlocal last_notified
            if on_batch is not None and count > last_notified and (
                finished or count % batch_size == 0
            ):
                last_notified = count
                on_batch(count)

        interrupted = False
        extraction_id = execution_id = rejection_id = None
        with psycopg.connect(url) as conn:
            upgrade(conn)
            with conn.transaction():
                # Serialize legacy calls for the same content; the extraction
                # writer also locks the artifact against other writers.
                key = int(inspection.content_sha256[:16], 16)
                if key >= 2**63:
                    key -= 2**64
                conn.execute("SELECT pg_advisory_xact_lock(%s)", (key,))
                previous = conn.execute(
                    "SELECT 1 FROM wes_wgs.source_artifact WHERE content_sha256 = %s",
                    (inspection.content_sha256,),
                ).fetchone()
                reused = previous is not None

                if not session.header.shape_ok:
                    # Only the durable rejection catalog may be recorded.
                    code = next((code for code in inspection.codes() if code in {
                        "VCF_NOT_VCF", "VCF_HEADER_COLUMNS",
                    }), None)
                    if code is None:
                        raise IngestError(
                            "INGEST_UNSUPPORTED_REJECTION",
                            "The current schema cannot persist this early rejection.",
                        )
                    artifact_id, rejection_id = publish_rejection(conn, session, code)
                else:
                    extraction = publish_extraction(
                        conn, path, germline_assertion=assertion,
                        progress=progress if on_batch is not None else None,
                        retain_interrupted=not cleanup_on_interrupt,
                    )
                    artifact_id = extraction.source_artifact_id
                    if (extraction.content_sha256, extraction.byte_size) != (
                        inspection.content_sha256, inspection.byte_size
                    ):
                        raise _source_changed()
                    reused = reused or extraction.reused
                    extraction_id = extraction.source_extraction_id
                    interrupted = extraction.extraction_status == "failed"
                    if not interrupted and extraction.record_count != inspection.source_record_count:
                        raise IngestError(
                            "INGEST_SOURCE_RECORD_MISMATCH",
                            "The extracted source record count does not match the inspected file.",
                        )
                    if not interrupted and extraction.record_count == 0 and (
                        "VCF_NO_DATA_RECORDS" in inspection.codes()
                    ):
                        _, rejection_id = publish_rejection(
                            conn, session, "VCF_NO_DATA_RECORDS"
                        )
                _check_identity(path, inspection)
                if not interrupted:
                    conn.execute(
                        "INSERT INTO wes_wgs.subject (subject_id) VALUES (%s) ON CONFLICT DO NOTHING",
                        (subject,),
                    )
                    insert_analysis(
                        conn, analysis_id, subject, contract_id=CONTRACT_ID,
                        contract_version=CONTRACT_VERSION, germline_assertion=germline_class,
                    )
                    insert_analysis_source(conn, analysis_id, artifact_id, original_filename=path.name)
                    if extraction_id is not None:
                        select_sealed_extraction(conn, analysis_id, extraction_id)
                        parsed = run_parser(conn, analysis_id, path, germline_text=germline_text)
                        if parsed.execution_status != "completed":
                            raise IngestError(
                                "INGEST_INTERRUPTED", "The parser execution did not complete."
                            )
                        execution_id = parsed.parser_execution_id
                    _check_identity(path, inspection)
            # If retention was requested, commit the failed extraction alone.
        if interrupted:
            raise IngestError("INGEST_INTERRUPTED", "Extraction interrupted before sealing.")
        return IngestResult(
            analysis_id=analysis_id, source_artifact_id=artifact_id, subject_id=subject,
            file_outcome=inspection.file_outcome, structural_outcome=inspection.structural_outcome,
            complete=inspection.complete, findings=inspection.findings,
            content_sha256=inspection.content_sha256, byte_size=inspection.byte_size,
            parsed_records=inspection.parsed_records, source_record_count=inspection.source_record_count,
            allele_count=inspection.allele_count,
            vcf_version=inspection.vcf_version, declared_build=inspection.declared_build,
            reused_artifact=reused, max_buffer=inspection.max_buffer,
            reference_status=inspection.reference_status,
            normalization_status=inspection.normalization_status,
            analysis_ready=inspection.analysis_ready,
            reference_checked=inspection.reference_checked,
            source_identity_matches=inspection.source_identity_matches,
            normalized_allele_count=inspection.normalized_allele_count,
            source_extraction_id=extraction_id, parser_execution_id=execution_id,
            file_level_rejection_id=rejection_id,
            preservation_only=inspection.preservation_only,
            sample_count=inspection.sample_count,
        )
    except IngestError:
        raise
    except Exception as exc:
        # Never publish raw VCF or connection data in the CLI error.
        raise IngestError(
            "INGEST_INTERRUPTED",
            f"Ingestion stopped before a complete import ({type(exc).__name__}).",
        ) from exc
    finally:
        session.close()


def _check_identity(path, inspection) -> None:
    if not inspection.source_identity_matches or fingerprint(path) != (
        inspection.content_sha256, inspection.byte_size
    ):
        raise _source_changed()


def _source_changed() -> IngestError:
    return IngestError(
        "INGEST_SOURCE_CHANGED",
        "The file bytes changed during import. Uncommitted rows were removed.",
    )


def _require_url(database_url: str | None) -> str:
    url = (database_url if database_url is not None else wes_wgs_database_url()).strip()
    if not url:
        raise IngestError(
            "INGEST_DATABASE_URL",
            "WES_WGS_DATABASE_URL is not set. The knowledge database is not used.",
        )
    if not url.startswith("postgres"):
        raise IngestError(
            "INGEST_DATABASE_URL",
            "WES/WGS ingestion requires the PostgreSQL URL in WES_WGS_DATABASE_URL.",
        )
    if database_identity(url)[2] == "postgres":
        raise IngestError(
            "INGEST_DATABASE_URL",
            "WES/WGS ingestion refuses the database named postgres.",
        )
    return url
