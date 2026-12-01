"""Persist a streamed VCF into the TIM-54 ``wes_wgs`` schema.

Batches commit provisional rows whose allele state is ``NOT_ASSESSED`` and
whose analysis outcome is null. Those rows cannot take a successful
normalization link. One later transaction publishes the structural states and
the file outcome together.

An interrupted import is replaced on retry. The artifact checksum is not
updated. Independent batch commits are not one atomic load of the file.
``normalized_variant``, ``normalization_link``, and ``observation`` are not
written.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from pathlib import Path

from dbconfig import database_identity, wes_wgs_database_url
from wes_wgs_ingest.model import Finding, IngestError
from wes_wgs_ingest.parse import CONTRACT_ID, CONTRACT_VERSION, ParseSession
from wes_wgs_schema.migrate import upgrade

PROFILE_VERSION = "tim-56/1.8"
_BATCH = 200
_PROVISIONAL = "NOT_ASSESSED"


@dataclass
class IngestResult:
    analysis_id: str
    source_artifact_id: str
    subject_id: str
    file_outcome: str
    structural_outcome: str | None
    complete: bool
    findings: tuple[Finding, ...]
    content_sha256: str
    byte_size: int
    parsed_records: int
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
    """Stream ``path`` into the WES/WGS database named by ``database_url``.

    ``database_url`` defaults to ``WES_WGS_DATABASE_URL``. There is no fallback
    to the knowledge database, ``DATABASE_URL``, or the gateway database.
    ``cleanup_on_interrupt`` removes an unpublished import after a handled
    failure. A crash before that cleanup leaves a null outcome; the next call
    for the same checksum replaces those rows instead of appending.
    """
    url = _require_url(database_url)
    if batch_size < 1:
        raise IngestError("INGEST_BATCH", "batch_size must be at least 1")
    session = ParseSession(Path(path), germline=germline, identity_hook=identity_hook)
    session.set_retain_records(False)
    import psycopg

    analysis_id = str(uuid.uuid4())
    subject = subject_id or str(uuid.uuid4())
    try:
        with psycopg.connect(url) as conn:
            upgrade(conn)
            lock_key = _lock_key(session.content_sha256)
            conn.execute("SELECT pg_advisory_lock(%s)", (lock_key,))
            try:
                return _ingest_connection(
                    conn,
                    session,
                    analysis_id=analysis_id,
                    subject_id=subject,
                    filename=Path(path).name,
                    batch_size=batch_size,
                    on_batch=on_batch,
                    cleanup_on_interrupt=cleanup_on_interrupt,
                )
            finally:
                conn.rollback()
                conn.execute("SELECT pg_advisory_unlock(%s)", (lock_key,))
    except IngestError:
        raise
    except Exception as exc:
        raise IngestError(
            "INGEST_INTERRUPTED",
            f"Ingestion stopped before a terminal file outcome ({type(exc).__name__}).",
            analysis_id=analysis_id,
        ) from exc
    finally:
        session.close()


def _ingest_connection(
    conn,
    session: ParseSession,
    *,
    analysis_id,
    subject_id,
    filename,
    batch_size,
    on_batch,
    cleanup_on_interrupt,
):
    artifact_id, mode = _prepare_artifact(conn, session, analysis_id, subject_id, filename)
    try:
        if mode == "reuse":
            for _view in session.records():
                pass
            inspection = session.finish()
            if not inspection.source_identity_matches or inspection.file_outcome is None:
                _drop_null_analyses(conn, artifact_id)
                conn.commit()
                raise IngestError(
                    "INGEST_SOURCE_CHANGED",
                    "The file bytes changed between the checksum read and the parse read. "
                    "The completed artifact was left unchanged.",
                    analysis_id=analysis_id,
                )
            conn.execute(
                "UPDATE wes_wgs.analysis SET file_outcome = %s WHERE analysis_id = %s",
                (inspection.file_outcome, analysis_id),
            )
            conn.commit()
            return _result(session, inspection, analysis_id, artifact_id, subject_id, reused=True)
        batch = []
        for view in session.records():
            batch.append(view)
            if len(batch) >= batch_size:
                _insert_records(conn, artifact_id, batch)
                conn.commit()
                batch.clear()
                if on_batch is not None:
                    on_batch(session.parsed_records)
        if batch:
            _insert_records(conn, artifact_id, batch)
            conn.commit()
            batch.clear()
            if on_batch is not None:
                on_batch(session.parsed_records)
        inspection = session.finish()
        if not inspection.source_identity_matches or inspection.file_outcome is None:
            _discard_unpublished(conn, artifact_id)
            conn.commit()
            raise IngestError(
                "INGEST_SOURCE_CHANGED",
                "The file bytes changed between the checksum read and the parse read. "
                "The unpublished rows were removed.",
                analysis_id=analysis_id,
            )
        _publish(conn, artifact_id, session.publication_plan(), inspection.file_outcome, analysis_id)
        conn.commit()
    except IngestError:
        conn.rollback()
        raise
    except Exception as exc:
        conn.rollback()
        if cleanup_on_interrupt:
            try:
                if mode == "reuse":
                    _drop_null_analyses(conn, artifact_id)
                else:
                    _discard_unpublished(conn, artifact_id)
                conn.commit()
            except Exception:
                conn.rollback()
        raise IngestError(
            "INGEST_INTERRUPTED",
            f"Ingestion stopped before a terminal file outcome ({type(exc).__name__}).",
            analysis_id=analysis_id,
        ) from exc
    return _result(session, inspection, analysis_id, artifact_id, subject_id, reused=mode != "fresh")


def _prepare_artifact(conn, session: ParseSession, analysis_id: str, subject_id: str, filename: str):
    existing = conn.execute(
        """
        SELECT source_artifact_id
        FROM wes_wgs.source_artifact
        WHERE content_sha256 = %s
        """,
        (session.content_sha256,),
    ).fetchone()
    if existing is None:
        artifact_id = str(uuid.uuid4())
        _insert_subject(conn, subject_id)
        _insert_analysis(conn, analysis_id, subject_id, session.germline)
        conn.execute(
            """
            INSERT INTO wes_wgs.source_artifact (
                source_artifact_id, content_sha256, byte_size, vcf_version,
                declared_build, ingestion_profile_version
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                artifact_id,
                session.content_sha256,
                session.byte_size,
                session.header.version,
                session.header.declared_build,
                PROFILE_VERSION,
            ),
        )
        _insert_link(conn, analysis_id, artifact_id, filename)
        conn.commit()
        return artifact_id, "fresh"

    artifact_id = str(existing[0])
    _refuse_downstream(conn, artifact_id)
    completed = conn.execute(
        """
        SELECT 1
        FROM wes_wgs.analysis_source AS link
        JOIN wes_wgs.analysis AS analysis ON analysis.analysis_id = link.analysis_id
        WHERE link.source_artifact_id = %s
          AND analysis.file_outcome IS NOT NULL
        """,
        (artifact_id,),
    ).fetchone()
    if completed is not None:
        _drop_null_analyses(conn, artifact_id)
        _insert_subject(conn, subject_id)
        _insert_analysis(conn, analysis_id, subject_id, session.germline)
        _insert_link(conn, analysis_id, artifact_id, filename)
        conn.commit()
        return artifact_id, "reuse"
    _wipe_children(conn, artifact_id)
    _insert_subject(conn, subject_id)
    _insert_analysis(conn, analysis_id, subject_id, session.germline)
    _insert_link(conn, analysis_id, artifact_id, filename)
    conn.commit()
    return artifact_id, "reload"


def _refuse_downstream(conn, artifact_id: str) -> None:
    linked = conn.execute(
        """
        SELECT 1
        FROM wes_wgs.normalization_link AS link
        JOIN wes_wgs.source_allele AS allele
          ON allele.source_allele_id = link.source_allele_id
        JOIN wes_wgs.source_record AS record
          ON record.source_record_id = allele.source_record_id
        WHERE record.source_artifact_id = %s
        UNION ALL
        SELECT 1
        FROM wes_wgs.observation AS observation
        JOIN wes_wgs.source_allele AS allele
          ON allele.source_allele_id = observation.source_allele_id
        JOIN wes_wgs.source_record AS record
          ON record.source_record_id = allele.source_record_id
        WHERE record.source_artifact_id = %s
        """,
        (artifact_id, artifact_id),
    ).fetchone()
    if linked is not None:
        raise IngestError(
            "INGEST_RECOVERY_BLOCKED",
            "This artifact already has a normalization link or an observation. "
            "The unpublished rows were not changed.",
        )


def _drop_null_analyses(conn, artifact_id: str) -> None:
    """Remove analyses that never received a file outcome. Records stay."""
    rows = conn.execute(
        """
        SELECT link.analysis_id
        FROM wes_wgs.analysis_source AS link
        JOIN wes_wgs.analysis AS analysis ON analysis.analysis_id = link.analysis_id
        WHERE link.source_artifact_id = %s
          AND analysis.file_outcome IS NULL
        """,
        (artifact_id,),
    ).fetchall()
    ids = [row[0] for row in rows]
    if not ids:
        return
    conn.execute("DELETE FROM wes_wgs.analysis_source WHERE analysis_id = ANY(%s)", (ids,))
    conn.execute("DELETE FROM wes_wgs.analysis WHERE analysis_id = ANY(%s)", (ids,))


def _discard_unpublished(conn, artifact_id: str) -> None:
    _wipe_children(conn, artifact_id)
    remaining = conn.execute(
        "SELECT 1 FROM wes_wgs.analysis_source WHERE source_artifact_id = %s",
        (artifact_id,),
    ).fetchone()
    if remaining is None:
        conn.execute(
            "DELETE FROM wes_wgs.source_artifact WHERE source_artifact_id = %s",
            (artifact_id,),
        )


def _wipe_children(conn, artifact_id: str) -> None:
    _refuse_downstream(conn, artifact_id)
    completed = conn.execute(
        """
        SELECT 1
        FROM wes_wgs.analysis_source AS link
        JOIN wes_wgs.analysis AS analysis ON analysis.analysis_id = link.analysis_id
        WHERE link.source_artifact_id = %s
          AND analysis.file_outcome IS NOT NULL
        """,
        (artifact_id,),
    ).fetchone()
    if completed is not None:
        raise IngestError(
            "INGEST_RECOVERY_BLOCKED",
            "A completed analysis already uses this artifact. Its records were not removed.",
        )
    conn.execute(
        """
        DELETE FROM wes_wgs.source_allele
        WHERE source_record_id IN (
            SELECT source_record_id
            FROM wes_wgs.source_record
            WHERE source_artifact_id = %s
        )
        """,
        (artifact_id,),
    )
    conn.execute(
        "DELETE FROM wes_wgs.source_record WHERE source_artifact_id = %s",
        (artifact_id,),
    )
    incomplete = conn.execute(
        """
        SELECT link.analysis_id
        FROM wes_wgs.analysis_source AS link
        JOIN wes_wgs.analysis AS analysis ON analysis.analysis_id = link.analysis_id
        WHERE link.source_artifact_id = %s
          AND analysis.file_outcome IS NULL
        """,
        (artifact_id,),
    ).fetchall()
    ids = [row[0] for row in incomplete]
    if ids:
        conn.execute(
            "DELETE FROM wes_wgs.analysis_source WHERE analysis_id = ANY(%s)",
            (ids,),
        )
        conn.execute("DELETE FROM wes_wgs.analysis WHERE analysis_id = ANY(%s)", (ids,))


def _publish(conn, artifact_id: str, plan, file_outcome: str, analysis_id: str) -> None:
    record_rows = [(state, artifact_id, line_number) for line_number, state, _alleles in plan]
    allele_rows = [
        (state, artifact_id, line_number, index)
        for line_number, _record_state, alleles in plan
        for index, state in alleles
    ]
    if record_rows:
        conn.cursor().executemany(
            """
            UPDATE wes_wgs.source_record
            SET record_state = %s
            WHERE source_artifact_id = %s
              AND line_number = %s
            """,
            record_rows,
        )
    if allele_rows:
        conn.cursor().executemany(
            """
            UPDATE wes_wgs.source_allele AS allele
            SET allele_state = %s
            FROM wes_wgs.source_record AS record
            WHERE record.source_record_id = allele.source_record_id
              AND record.source_artifact_id = %s
              AND record.line_number = %s
              AND allele.alt_index = %s
            """,
            allele_rows,
        )
    conn.execute(
        "UPDATE wes_wgs.analysis SET file_outcome = %s WHERE analysis_id = %s",
        (file_outcome, analysis_id),
    )


def _insert_records(conn, artifact_id: str, records) -> None:
    record_rows = []
    allele_rows = []
    for record in records:
        record_id = str(uuid.uuid4())
        record_rows.append(
            (
                record_id,
                artifact_id,
                record.line_number,
                record.retention,
                record.chrom,
                record.pos_text,
                record.id_text,
                record.ref_text,
                record.alt_text,
                record.qual_text,
                record.filter_text,
                record.info_text,
                record.format_text,
                record.sample_text,
                record.retained_line,
                _PROVISIONAL,
                record.gt_key_disposition,
                record.genotype_state,
                record.genotype_text,
            )
        )
        for allele in record.alleles:
            if not allele.storable:
                continue
            allele_rows.append(
                (str(uuid.uuid4()), record_id, allele.alt_index, allele.token, _PROVISIONAL)
            )
    conn.cursor().executemany(
        """
        INSERT INTO wes_wgs.source_record (
            source_record_id, source_artifact_id, line_number, retention,
            chrom, pos_text, id_text, ref_text, alt_text, qual_text, filter_text,
            info_text, format_text, sample_text, retained_line, record_state,
            gt_key_disposition, genotype_state, genotype_text
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        record_rows,
    )
    if allele_rows:
        conn.cursor().executemany(
            """
            INSERT INTO wes_wgs.source_allele (
                source_allele_id, source_record_id, alt_index, alt_token, allele_state
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            allele_rows,
        )


def _insert_subject(conn, subject_id: str) -> None:
    conn.execute(
        "INSERT INTO wes_wgs.subject (subject_id) VALUES (%s) ON CONFLICT DO NOTHING",
        (subject_id,),
    )


def _insert_analysis(conn, analysis_id: str, subject_id: str, germline: str) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.analysis (
            analysis_id, subject_id, contract_id, contract_version,
            germline_assertion, file_outcome
        )
        VALUES (%s, %s, %s, %s, %s, NULL)
        """,
        (analysis_id, subject_id, CONTRACT_ID, CONTRACT_VERSION, germline),
    )


def _insert_link(conn, analysis_id: str, artifact_id: str, filename: str) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.analysis_source (analysis_id, source_artifact_id, original_filename)
        VALUES (%s, %s, %s)
        """,
        (analysis_id, artifact_id, filename),
    )


def _result(session, inspection, analysis_id, artifact_id, subject_id, *, reused: bool) -> IngestResult:
    return IngestResult(
        analysis_id=analysis_id,
        source_artifact_id=artifact_id,
        subject_id=subject_id,
        file_outcome=inspection.file_outcome,
        structural_outcome=inspection.structural_outcome,
        complete=inspection.complete,
        findings=inspection.findings,
        content_sha256=session.content_sha256,
        byte_size=session.byte_size,
        parsed_records=inspection.parsed_records,
        allele_count=inspection.allele_count,
        vcf_version=inspection.vcf_version,
        declared_build=inspection.declared_build,
        reused_artifact=reused,
        max_buffer=inspection.max_buffer,
        reference_status=inspection.reference_status,
        normalization_status=inspection.normalization_status,
        analysis_ready=inspection.analysis_ready,
        source_identity_matches=inspection.source_identity_matches,
    )


def _lock_key(checksum: str) -> int:
    value = int(checksum[:16], 16)
    if value >= 2**63:
        value -= 2**64
    return value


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
