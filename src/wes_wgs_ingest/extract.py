"""Publish one source extraction of a VCF artifact.

The caller owns the transaction. ``publish_extraction`` and
``discard_uncited_failed_extraction`` do not commit. They require a
transaction that is already open, and the write portion of a publication
runs in a savepoint. An exception rolls that savepoint back, so a failed
publication cannot leave source rows behind if the caller then commits.

Profile identity is the approved tuple: implementation, version, contract
id, contract version, and ``configuration_sha256``. The digest is SHA-256
of ``CONFIGURATION_TEXT``. That text is the mechanical configuration this
code applies. It is not an extra schema column.

A sealed extraction for the same artifact and profile is returned. A failed
attempt stays. The next publication inserts a new attempt id and the same
profile. One running attempt per artifact is the partial unique index,
taken while the artifact row is locked. Source rows store file line
numbers and raw fields. They do not store parser classifications.
"""

from __future__ import annotations

import hashlib
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from psycopg.pq import TransactionStatus

from wes_wgs_ingest.model import RecordView
from wes_wgs_ingest.parse import (
    CONTRACT_ID,
    CONTRACT_VERSION,
    ParseSession,
    classify_germline_assertion,
)
from wes_wgs_schema.repository import (
    ExtractionProfile,
    find_extraction_profile,
    find_sealed_source_extraction,
    finish_source_extraction,
    insert_source_allele,
    insert_source_extraction,
    insert_source_record,
    lock_source_artifact,
    SourceAllele,
    SourceRecord,
)

EXTRACTOR_IMPLEMENTATION = "wes_wgs_extract"
EXTRACTOR_VERSION = "2"
INGESTION_PROFILE_VERSION = "wes_wgs_extract/2"
CONFIGURATION_TEXT = (
    "alt-whole-dot=no-allele\n"
    "alt-split=comma\n"
    "alt-index=1-based-token-order\n"
    "empty-token=index-gap\n"
    "dot-token=index-gap\n"
    "line-number=file-line\n"
    "classifications=not-stored\n"
    "unsupported-header=preserve-only\n"
    "header-lines=immutable-source\n"
)
CONFIGURATION_SHA256 = hashlib.sha256(CONFIGURATION_TEXT.encode("utf-8")).hexdigest()

_VCF_VERSIONS = {"4.1", "4.2", "4.3", "4.4", "4.5"}
_BUILDS = {"GRCh37", "GRCh38"}
_FIELD_NAMES = (
    "chrom",
    "pos_text",
    "id_text",
    "ref_text",
    "alt_text",
    "qual_text",
    "filter_text",
    "info_text",
    "format_text",
    "sample_text",
)


class ExtractionError(RuntimeError):
    """The extraction workflow refused to publish or delete."""


class ExtractionInterrupted(ExtractionError):
    """A progress callback interrupted an extraction before sealing."""

    def __init__(self, records: int, alleles: int):
        super().__init__("extraction progress callback interrupted")
        self.records = records
        self.alleles = alleles


@dataclass(frozen=True)
class ExtractionResult:
    source_extraction_id: str
    extraction_profile_id: str
    source_artifact_id: str
    extraction_status: str
    reused: bool
    record_count: int
    allele_count: int
    content_sha256: str
    byte_size: int
    germline_assertion: str
    germline_text: str | None


def publish_extraction(
    conn,
    path: Path | str,
    *,
    germline_assertion: str | None = None,
    outcome: str = "sealed",
    after_records: Callable[[str], None] | None = None,
    progress: Callable[[int, bool], None] | None = None,
    retain_interrupted: bool = False,
) -> ExtractionResult:
    """Insert source identity for ``path`` and finish the attempt.

    ``germline_assertion`` is the external assertion supplied with the
    upload. ``None`` and ``absent`` store ``absent``. Only the exact
    strings ``germline=true`` and ``germline=false`` store those classes.
    Bare ``true``, bare ``false``, and every other supplied string store
    ``malformed`` with the original text. Source rows do not change with
    this assertion.
    The result carries the stored class and the retained text. This function
    does not create an analysis and does not write a parser finding.

    ``outcome`` is ``sealed`` or ``failed``. ``failed`` keeps the source
    rows and does not occupy the sealed pair. ``after_records`` runs after
    the identity locks and before the status change, while the artifact
    lock is still held. The VCF bytes are not written to PostgreSQL.
    """
    if outcome not in {"sealed", "failed"}:
        raise ExtractionError("extraction outcome must be sealed or failed")
    _require_open_transaction(conn)
    stored_germline, supplied_text = classify_germline_assertion(germline_assertion)
    session = ParseSession(
        Path(path),
        germline=stored_germline,
        germline_text=supplied_text,
    )
    try:
        session.set_retain_records(False)
        with conn.transaction():
            artifact_id = _ensure_artifact(conn, session)
            profile = _ensure_profile(conn)
            sealed = find_sealed_source_extraction(
                conn, artifact_id, profile.extraction_profile_id
            )
            if sealed is not None:
                records, alleles = _counts(conn, sealed.source_extraction_id)
                return ExtractionResult(
                    sealed.source_extraction_id,
                    profile.extraction_profile_id,
                    artifact_id,
                    sealed.extraction_status,
                    True,
                    records,
                    alleles,
                    session.content_sha256,
                    session.byte_size,
                    session.germline,
                    session.germline_text,
                )
            extraction = insert_source_extraction(
                conn,
                str(uuid.uuid4()),
                profile.extraction_profile_id,
                artifact_id,
            )
            _write_header_lines(conn, session, extraction.source_extraction_id, artifact_id)
            final_status = outcome
            interrupted = False
            try:
                record_count, allele_count = _write_records(
                    conn, session, extraction.source_extraction_id, artifact_id, progress
                )
            except ExtractionInterrupted as exc:
                if not retain_interrupted:
                    raise
                record_count, allele_count = exc.records, exc.alleles
                final_status = "failed"
                interrupted = True
            if not interrupted and not session.header.shape_ok:
                raise ExtractionError(
                    "the VCF reader stopped before every record was split"
                )
            if not interrupted and not session.finish().source_identity_matches:
                raise ExtractionError("the VCF bytes changed during extraction")
            _lock_extraction_identity(conn, extraction.source_extraction_id)
            if after_records is not None:
                after_records(extraction.source_extraction_id)
            finish_source_extraction(conn, extraction.source_extraction_id, final_status)
            return ExtractionResult(
                extraction.source_extraction_id,
                profile.extraction_profile_id,
                artifact_id,
                final_status,
                False,
                record_count,
                allele_count,
                session.content_sha256,
                session.byte_size,
                session.germline,
                session.germline_text,
            )
    finally:
        session.close()


def publish_rejection(conn, session: ParseSession, code: str) -> tuple[str, str]:
    """Record an inspected durable rejection on the current extraction profile."""
    from wes_wgs_ingest.reject import persist_file_level_rejection

    _require_open_transaction(conn)
    artifact_id = _ensure_artifact(conn, session)
    profile = _ensure_profile(conn)
    rejection_id = persist_file_level_rejection(
        conn, path=session.path, rejection_code=code,
        file_level_rejection_id=str(uuid.uuid4()),
        source_artifact_id=artifact_id,
        extraction_profile_id=profile.extraction_profile_id,
    )
    return artifact_id, rejection_id


def discard_uncited_failed_extraction(conn, source_extraction_id: str) -> None:
    """Delete one failed attempt that no later row cites.

    A running or sealed attempt is left in place. An attempt cited by a
    parser execution, an interpretation, a normalization link, or an
    analysis selection is left in place. An interpretation cannot be
    inserted until the extraction is sealed; a parser execution can still
    name a failed attempt, and that foreign key is a citation.

    Commit the failed attempt before deleting it. The deferred allele
    trigger rechecks the parsed parent at commit, so inserting alleles
    and deleting them in one transaction does not commit.
    """
    _require_open_transaction(conn)
    row = conn.execute(
        """
        SELECT source_artifact_id, extraction_status
        FROM wes_wgs.source_extraction
        WHERE source_extraction_id = %s
        """,
        (source_extraction_id,),
    ).fetchone()
    if row is None:
        raise ExtractionError("extraction does not exist")
    artifact_id = str(row[0])
    lock_source_artifact(conn, artifact_id)
    held = conn.execute(
        """
        SELECT extraction_status
        FROM wes_wgs.source_extraction
        WHERE source_extraction_id = %s
        FOR UPDATE
        """,
        (source_extraction_id,),
    ).fetchone()
    if held is None or held[0] != "failed":
        raise ExtractionError("only an uncited failed extraction can be deleted")
    if _extraction_is_cited(conn, source_extraction_id):
        raise ExtractionError("a cited failed extraction is retained")
    _lock_extraction_identity(conn, source_extraction_id)
    conn.execute(
        """
        DELETE FROM wes_wgs.source_allele
        WHERE source_record_id IN (
            SELECT source_record_id
            FROM wes_wgs.source_record
            WHERE source_extraction_id = %s
        )
        """,
        (source_extraction_id,),
    )
    conn.execute(
        """
        DELETE FROM wes_wgs.source_record
        WHERE source_extraction_id = %s
        """,
        (source_extraction_id,),
    )
    deleted = conn.execute(
        """
        DELETE FROM wes_wgs.source_extraction
        WHERE source_extraction_id = %s
          AND extraction_status = 'failed'
        """,
        (source_extraction_id,),
    )
    if deleted.rowcount != 1:
        raise ExtractionError("only an uncited failed extraction can be deleted")


def _require_open_transaction(conn) -> None:
    if conn.info.transaction_status != TransactionStatus.INTRANS:
        raise ExtractionError(
            "the extraction workflow joins the caller's transaction and does not start or commit one"
        )


def _ensure_artifact(conn, session: ParseSession) -> str:
    version = session.header.version if session.header.version in _VCF_VERSIONS else None
    build = session.header.declared_build if session.header.declared_build in _BUILDS else None
    conn.execute(
        """
        INSERT INTO wes_wgs.source_artifact (
            source_artifact_id, content_sha256, byte_size, vcf_version,
            declared_build, ingestion_profile_version
        ) VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (content_sha256) DO NOTHING
        """,
        (
            str(uuid.uuid4()),
            session.content_sha256,
            session.byte_size,
            version,
            build,
            INGESTION_PROFILE_VERSION,
        ),
    )
    row = conn.execute(
        """
        SELECT source_artifact_id
        FROM wes_wgs.source_artifact
        WHERE content_sha256 = %s
        FOR UPDATE
        """,
        (session.content_sha256,),
    ).fetchone()
    if row is None:
        raise ExtractionError("source artifact was not stored")
    return str(row[0])


def _ensure_profile(conn) -> ExtractionProfile:
    conn.execute(
        """
        INSERT INTO wes_wgs.extraction_profile (
            extraction_profile_id, extractor_implementation, extractor_version,
            extraction_contract_id, extraction_contract_version, configuration_sha256
        ) VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (
            extractor_implementation, extractor_version, extraction_contract_id,
            extraction_contract_version, configuration_sha256
        ) DO NOTHING
        """,
        (
            str(uuid.uuid4()),
            EXTRACTOR_IMPLEMENTATION,
            EXTRACTOR_VERSION,
            CONTRACT_ID,
            CONTRACT_VERSION,
            CONFIGURATION_SHA256,
        ),
    )
    profile = find_extraction_profile(
        conn,
        EXTRACTOR_IMPLEMENTATION,
        EXTRACTOR_VERSION,
        CONTRACT_ID,
        CONTRACT_VERSION,
        CONFIGURATION_SHA256,
    )
    if profile is None:
        raise ExtractionError("extraction profile was not stored")
    return profile


def _write_header_lines(conn, session: ParseSession, source_extraction_id: str, source_artifact_id: str) -> None:
    for line_number, line_text in session.header_records():
        conn.execute(
            """
            INSERT INTO wes_wgs.source_header_line (
                source_header_line_id, source_artifact_id, source_extraction_id,
                line_number, line_text
            ) VALUES (%s, %s, %s, %s, %s)
            """,
            (str(uuid.uuid4()), source_artifact_id, source_extraction_id, line_number, line_text),
        )


def _write_records(
    conn,
    session: ParseSession,
    source_extraction_id: str,
    source_artifact_id: str,
    progress: Callable[[int, bool], None] | None = None,
) -> tuple[int, int]:
    record_count = 0
    allele_count = 0
    for view in session.records():
        record_id = str(uuid.uuid4())
        fields = _record_fields(view)
        insert_source_record(
            conn,
            SourceRecord(
                source_record_id=record_id,
                source_artifact_id=source_artifact_id,
                source_extraction_id=source_extraction_id,
                line_number=view.line_number,
                retention="parsed" if view.retention == "parsed" else "unparsed",
                retained_line=view.retained_line,
                chrom=fields["chrom"],
                pos_text=fields["pos_text"],
                id_text=fields["id_text"],
                ref_text=fields["ref_text"],
                alt_text=fields["alt_text"],
                qual_text=fields["qual_text"],
                filter_text=fields["filter_text"],
                info_text=fields["info_text"],
                format_text=fields["format_text"],
                sample_text=fields["sample_text"],
            ),
        )
        record_count += 1
        for allele in view.alleles if view.retention == "parsed" else ():
            if not allele.storable:
                continue
            insert_source_allele(
                conn,
                SourceAllele(
                    str(uuid.uuid4()),
                    record_id,
                    allele.alt_index,
                    allele.token,
                ),
            )
            allele_count += 1
        if progress is not None:
            try:
                progress(record_count, False)
            except Exception as exc:
                raise ExtractionInterrupted(record_count, allele_count) from exc
    if progress is not None:
        try:
            progress(record_count, True)
        except Exception as exc:
            raise ExtractionInterrupted(record_count, allele_count) from exc
    return record_count, allele_count


def _record_fields(view: RecordView) -> dict[str, str | None]:
    if view.retention != "parsed":
        return {name: None for name in _FIELD_NAMES}
    return {name: getattr(view, name) for name in _FIELD_NAMES}


def _lock_extraction_identity(conn, source_extraction_id: str) -> None:
    """Lock the attempt, then its records and alleles in ascending id order."""
    conn.execute(
        """
        SELECT source_extraction_id
        FROM wes_wgs.source_extraction
        WHERE source_extraction_id = %s
        FOR UPDATE
        """,
        (source_extraction_id,),
    ).fetchall()
    conn.execute(
        """
        SELECT source_record_id
        FROM wes_wgs.source_record
        WHERE source_extraction_id = %s
        ORDER BY source_record_id
        FOR UPDATE
        """,
        (source_extraction_id,),
    ).fetchall()
    conn.execute(
        """
        SELECT allele.source_allele_id
        FROM wes_wgs.source_allele AS allele
        JOIN wes_wgs.source_record AS record
          ON record.source_record_id = allele.source_record_id
        WHERE record.source_extraction_id = %s
        ORDER BY allele.source_allele_id
        FOR UPDATE
        """,
        (source_extraction_id,),
    ).fetchall()


def _counts(conn, source_extraction_id: str) -> tuple[int, int]:
    records = conn.execute(
        """
        SELECT count(*)
        FROM wes_wgs.source_record
        WHERE source_extraction_id = %s
        """,
        (source_extraction_id,),
    ).fetchone()[0]
    alleles = conn.execute(
        """
        SELECT count(*)
        FROM wes_wgs.source_allele AS allele
        JOIN wes_wgs.source_record AS record
          ON record.source_record_id = allele.source_record_id
        WHERE record.source_extraction_id = %s
        """,
        (source_extraction_id,),
    ).fetchone()[0]
    return int(records), int(alleles)


def _extraction_is_cited(conn, source_extraction_id: str) -> bool:
    row = conn.execute(
        """
        SELECT
          EXISTS (
              SELECT 1
              FROM wes_wgs.parser_execution
              WHERE source_extraction_id = %s
          )
          OR EXISTS (
              SELECT 1
              FROM wes_wgs.parser_record_interpretation
              WHERE source_extraction_id = %s
          )
          OR EXISTS (
              SELECT 1
              FROM wes_wgs.parser_allele_interpretation
              WHERE source_extraction_id = %s
          )
          OR EXISTS (
              SELECT 1
              FROM wes_wgs.normalization_link AS link
              JOIN wes_wgs.source_allele AS allele
                ON allele.source_allele_id = link.source_allele_id
              JOIN wes_wgs.source_record AS record
                ON record.source_record_id = allele.source_record_id
              WHERE record.source_extraction_id = %s
          )
          OR EXISTS (
              SELECT 1
              FROM wes_wgs.analysis
              WHERE selected_source_extraction_id = %s
          )
        """,
        (
            source_extraction_id,
            source_extraction_id,
            source_extraction_id,
            source_extraction_id,
            source_extraction_id,
        ),
    ).fetchone()
    return bool(row[0])
