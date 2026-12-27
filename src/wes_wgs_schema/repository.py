"""Repository reads and writes for the TIM-56 analysis store.

Callers own the transaction. These functions do not commit and do not roll back
the caller's transaction. They do not implement the extraction, parser-execution,
normalization, or adoption workflows.
``lock_source_artifact``, ``find_extraction_profile``, and
``find_sealed_source_extraction`` are reads for that workflow. PostgreSQL
constraints and triggers remain the authority for immutability, ownership, and
provenance.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

import psycopg
from psycopg.pq import TransactionStatus


class RepositoryError(RuntimeError):
    """A repository statement did not affect the row it was given."""


@dataclass(frozen=True)
class AnalysisPointers:
    analysis_id: str
    selected_source_extraction_id: str | None
    latest_parser_execution_id: str | None
    current_evaluation_id: str | None
    file_outcome: str | None
    next_execution_sequence: int


@dataclass(frozen=True)
class ExtractionProfile:
    extraction_profile_id: str
    extractor_implementation: str
    extractor_version: str
    extraction_contract_id: str
    extraction_contract_version: str
    configuration_sha256: str


@dataclass(frozen=True)
class SourceExtraction:
    source_extraction_id: str
    extraction_profile_id: str
    source_artifact_id: str
    extraction_status: str
    started_at: datetime
    finished_at: datetime | None


@dataclass(frozen=True)
class SourceRecord:
    source_record_id: str
    source_artifact_id: str
    source_extraction_id: str
    line_number: int
    retention: str
    retained_line: str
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


@dataclass(frozen=True)
class SourceAllele:
    source_allele_id: str
    source_record_id: str
    alt_index: int
    alt_token: str


@dataclass(frozen=True)
class ParserExecution:
    parser_execution_id: str
    analysis_id: str
    source_artifact_id: str
    source_extraction_id: str
    parser_implementation: str
    parser_version: str
    parser_profile: str
    contract_id: str
    contract_version: str
    ingestion_profile_version: str
    content_sha256: str
    byte_size: int
    header_shape: str
    build_result: str
    execution_status: str
    stream_finished: bool
    started_at: datetime
    completed_at: datetime | None
    failure_reason: str | None
    execution_sequence: int


@dataclass(frozen=True)
class RecordInterpretation:
    parser_execution_id: str
    source_record_id: str
    analysis_id: str
    source_artifact_id: str
    source_extraction_id: str
    structural_disposition: str
    record_state: str
    gt_key_disposition: str
    genotype_state: str
    genotype_text: str | None
    blocking_svtype: bool
    finding_codes: tuple[str, ...] = ()


@dataclass(frozen=True)
class AlleleInterpretation:
    parser_execution_id: str
    source_allele_id: str
    source_record_id: str
    analysis_id: str
    source_artifact_id: str
    source_extraction_id: str
    allele_state: str
    primary_class: str
    allele_reasons: tuple[str, ...] = ()
    finding_codes: tuple[str, ...] = ()


@dataclass(frozen=True)
class ReferenceValidation:
    reference_validation_id: str
    parser_execution_id: str
    analysis_id: str
    source_artifact_id: str
    reference_sequence_id: str
    execution_status: str
    comparison_profile: str
    software_version: str


@dataclass(frozen=True)
class NormalizedVariant:
    normalized_variant_id: str
    reference_build: str
    contig: str
    position: int
    ref_allele: str
    alt_allele: str


@dataclass(frozen=True)
class NormalizationLink:
    normalization_link_id: str
    source_allele_id: str
    analysis_id: str
    parser_execution_id: str
    method_name: str
    method_version: str
    normalization_status: str
    normalized_variant_id: str | None = None
    reference_build: str | None = None
    reference_validation_id: str | None = None


@dataclass(frozen=True)
class NormalizationRequest:
    analysis_id: str
    normalization_request_id: str
    payload_sha256: str
    normalization_link_id: str


@dataclass(frozen=True)
class Observation:
    observation_id: str
    analysis_id: str
    source_allele_id: str
    normalized_variant_id: str
    normalization_link_id: str
    parser_execution_id: str


@dataclass(frozen=True)
class AcceptanceEvaluation:
    analysis_acceptance_evaluation_id: str
    analysis_id: str
    parser_execution_id: str | None
    source_artifact_id: str
    decision: str
    contract_id: str
    contract_version: str
    reference_validation_id: str | None = None
    file_level_rejection_id: str | None = None


@dataclass(frozen=True)
class FileLevelRejection:
    file_level_rejection_id: str
    source_artifact_id: str
    extraction_profile_id: str
    rejection_code: str
    derivation: str
    suffix_class: str


@dataclass(frozen=True)
class AdoptionRequest:
    analysis_id: str
    adoption_request_id: str
    payload_sha256: str
    evaluation_id: str


def insert_subject(conn, subject_id: str) -> None:
    conn.execute(
        "INSERT INTO wes_wgs.subject (subject_id) VALUES (%s)",
        (subject_id,),
    )


def insert_analysis(
    conn,
    analysis_id: str,
    subject_id: str,
    *,
    contract_version: str,
    germline_assertion: str,
    contract_id: str = "genomiq-wes-wgs-vcf-input",
) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.analysis (
            analysis_id, subject_id, contract_id, contract_version, germline_assertion
        ) VALUES (%s, %s, %s, %s, %s)
        """,
        (analysis_id, subject_id, contract_id, contract_version, germline_assertion),
    )


def insert_source_artifact(
    conn,
    source_artifact_id: str,
    *,
    content_sha256: str,
    byte_size: int,
    ingestion_profile_version: str,
    vcf_version: str | None = None,
    declared_build: str | None = None,
) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.source_artifact (
            source_artifact_id, content_sha256, byte_size, vcf_version,
            declared_build, ingestion_profile_version
        ) VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            source_artifact_id,
            content_sha256,
            byte_size,
            vcf_version,
            declared_build,
            ingestion_profile_version,
        ),
    )


def insert_analysis_source(
    conn,
    analysis_id: str,
    source_artifact_id: str,
    *,
    original_filename: str | None = None,
) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.analysis_source (
            analysis_id, source_artifact_id, original_filename
        ) VALUES (%s, %s, %s)
        """,
        (analysis_id, source_artifact_id, original_filename),
    )


def get_analysis_pointers(conn, analysis_id: str) -> AnalysisPointers | None:
    row = conn.execute(
        """
        SELECT analysis_id, selected_source_extraction_id, latest_parser_execution_id,
               current_evaluation_id, file_outcome, next_execution_sequence
        FROM wes_wgs.analysis
        WHERE analysis_id = %s
        """,
        (analysis_id,),
    ).fetchone()
    if row is None:
        return None
    return AnalysisPointers(
        _text(row[0]),
        _optional(row[1]),
        _optional(row[2]),
        _optional(row[3]),
        row[4],
        int(row[5]),
    )


def set_selected_source_extraction(conn, analysis_id: str, source_extraction_id: str) -> None:
    _require_update(
        conn,
        """
        UPDATE wes_wgs.analysis
           SET selected_source_extraction_id = %s
         WHERE analysis_id = %s
        """,
        (source_extraction_id, analysis_id),
    )


def set_latest_parser_execution(conn, analysis_id: str, parser_execution_id: str) -> None:
    _require_update(
        conn,
        """
        UPDATE wes_wgs.analysis
           SET latest_parser_execution_id = %s
         WHERE analysis_id = %s
        """,
        (parser_execution_id, analysis_id),
    )


def set_current_evaluation(conn, analysis_id: str, evaluation_id: str, file_outcome: str) -> None:
    _require_update(
        conn,
        """
        UPDATE wes_wgs.analysis
           SET current_evaluation_id = %s,
               file_outcome = %s
         WHERE analysis_id = %s
        """,
        (evaluation_id, file_outcome, analysis_id),
    )


def insert_extraction_profile(conn, profile: ExtractionProfile) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.extraction_profile (
            extraction_profile_id, extractor_implementation, extractor_version,
            extraction_contract_id, extraction_contract_version, configuration_sha256
        ) VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            profile.extraction_profile_id,
            profile.extractor_implementation,
            profile.extractor_version,
            profile.extraction_contract_id,
            profile.extraction_contract_version,
            profile.configuration_sha256,
        ),
    )


def get_extraction_profile(conn, extraction_profile_id: str) -> ExtractionProfile | None:
    row = conn.execute(
        """
        SELECT extraction_profile_id, extractor_implementation, extractor_version,
               extraction_contract_id, extraction_contract_version, configuration_sha256
        FROM wes_wgs.extraction_profile
        WHERE extraction_profile_id = %s
        """,
        (extraction_profile_id,),
    ).fetchone()
    if row is None:
        return None
    return ExtractionProfile(_text(row[0]), row[1], row[2], row[3], row[4], _text(row[5]).strip())


def insert_source_extraction(
    conn,
    source_extraction_id: str,
    extraction_profile_id: str,
    source_artifact_id: str,
) -> SourceExtraction:
    row = conn.execute(
        """
        INSERT INTO wes_wgs.source_extraction (
            source_extraction_id, extraction_profile_id, source_artifact_id, extraction_status
        ) VALUES (%s, %s, %s, 'running')
        RETURNING source_extraction_id, extraction_profile_id, source_artifact_id,
                  extraction_status, started_at, finished_at
        """,
        (source_extraction_id, extraction_profile_id, source_artifact_id),
    ).fetchone()
    return _extraction(row)


def finish_source_extraction(conn, source_extraction_id: str, extraction_status: str) -> None:
    _require_update(
        conn,
        """
        UPDATE wes_wgs.source_extraction
           SET extraction_status = %s,
               finished_at = clock_timestamp()
         WHERE source_extraction_id = %s
        """,
        (extraction_status, source_extraction_id),
    )


def get_source_extraction(conn, source_extraction_id: str) -> SourceExtraction | None:
    row = conn.execute(
        """
        SELECT source_extraction_id, extraction_profile_id, source_artifact_id,
               extraction_status, started_at, finished_at
        FROM wes_wgs.source_extraction
        WHERE source_extraction_id = %s
        """,
        (source_extraction_id,),
    ).fetchone()
    if row is None:
        return None
    return _extraction(row)


def lock_source_artifact(conn, source_artifact_id: str) -> None:
    """Lock one artifact row. The caller keeps the lock until it commits."""
    row = conn.execute(
        """
        SELECT source_artifact_id
        FROM wes_wgs.source_artifact
        WHERE source_artifact_id = %s
        FOR UPDATE
        """,
        (source_artifact_id,),
    ).fetchone()
    if row is None:
        raise RepositoryError("the repository update did not match one row")


def find_extraction_profile(
    conn,
    extractor_implementation: str,
    extractor_version: str,
    extraction_contract_id: str,
    extraction_contract_version: str,
    configuration_sha256: str,
) -> ExtractionProfile | None:
    row = conn.execute(
        """
        SELECT extraction_profile_id, extractor_implementation, extractor_version,
               extraction_contract_id, extraction_contract_version, configuration_sha256
        FROM wes_wgs.extraction_profile
        WHERE extractor_implementation = %s
          AND extractor_version = %s
          AND extraction_contract_id = %s
          AND extraction_contract_version = %s
          AND configuration_sha256 = %s
        """,
        (
            extractor_implementation,
            extractor_version,
            extraction_contract_id,
            extraction_contract_version,
            configuration_sha256,
        ),
    ).fetchone()
    if row is None:
        return None
    return ExtractionProfile(_text(row[0]), row[1], row[2], row[3], row[4], _text(row[5]).strip())


def find_sealed_source_extraction(
    conn,
    source_artifact_id: str,
    extraction_profile_id: str,
) -> SourceExtraction | None:
    row = conn.execute(
        """
        SELECT source_extraction_id, extraction_profile_id, source_artifact_id,
               extraction_status, started_at, finished_at
        FROM wes_wgs.source_extraction
        WHERE source_artifact_id = %s
          AND extraction_profile_id = %s
          AND extraction_status = 'sealed'
        """,
        (source_artifact_id, extraction_profile_id),
    ).fetchone()
    if row is None:
        return None
    return _extraction(row)


def insert_source_record(conn, record: SourceRecord) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.source_record (
            source_record_id, source_artifact_id, source_extraction_id, line_number,
            retention, chrom, pos_text, id_text, ref_text, alt_text, qual_text,
            filter_text, info_text, format_text, sample_text, retained_line
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            record.source_record_id,
            record.source_artifact_id,
            record.source_extraction_id,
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
        ),
    )


def get_source_record(conn, source_record_id: str) -> SourceRecord | None:
    row = conn.execute(
        """
        SELECT source_record_id, source_artifact_id, source_extraction_id, line_number,
               retention, retained_line, chrom, pos_text, id_text, ref_text, alt_text,
               qual_text, filter_text, info_text, format_text, sample_text
        FROM wes_wgs.source_record
        WHERE source_record_id = %s
        """,
        (source_record_id,),
    ).fetchone()
    if row is None:
        return None
    return SourceRecord(
        _text(row[0]),
        _text(row[1]),
        _text(row[2]),
        int(row[3]),
        row[4],
        row[5],
        row[6],
        row[7],
        row[8],
        row[9],
        row[10],
        row[11],
        row[12],
        row[13],
        row[14],
        row[15],
    )


def insert_source_allele(conn, allele: SourceAllele) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.source_allele (
            source_allele_id, source_record_id, alt_index, alt_token
        ) VALUES (%s, %s, %s, %s)
        """,
        (allele.source_allele_id, allele.source_record_id, allele.alt_index, allele.alt_token),
    )


def get_source_allele(conn, source_allele_id: str) -> SourceAllele | None:
    row = conn.execute(
        """
        SELECT source_allele_id, source_record_id, alt_index, alt_token
        FROM wes_wgs.source_allele
        WHERE source_allele_id = %s
        """,
        (source_allele_id,),
    ).fetchone()
    if row is None:
        return None
    return SourceAllele(_text(row[0]), _text(row[1]), int(row[2]), row[3])


def read_reference_release_manifest(conn, release_id: str) -> tuple | None:
    """Read the immutable approved release envelope without locking it."""
    return conn.execute(
        """
        SELECT reference_sequence_id, manifest_text, content_sha256, approval_policy_id
        FROM wes_wgs.reference_release_manifest
        WHERE release_id = %s
        """,
        (release_id,),
    ).fetchone()


def get_reference_release_manifest(conn, release_id: str) -> tuple | None:
    """Return the immutable release binding while holding a shared row lock."""
    return conn.execute(
        """
        SELECT reference_sequence_id, manifest_text, content_sha256
        FROM wes_wgs.reference_release_manifest
        WHERE release_id = %s
        FOR SHARE
        """,
        (release_id,),
    ).fetchone()


def insert_reference_release_manifest(
    conn, *, release_id: str, reference_sequence_id: str, schema_version: str,
    manifest_text: str, content_sha256: str, approval_policy_id: str,
) -> None:
    """Insert a verified release envelope in the caller's transaction."""
    conn.execute(
        """
        INSERT INTO wes_wgs.reference_release_manifest
            (release_id, reference_sequence_id, schema_version, manifest_text,
             content_sha256, approval_policy_id)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (release_id, reference_sequence_id, schema_version, manifest_text,
         content_sha256, approval_policy_id),
    )


def insert_reference_sequence(
    conn,
    reference_sequence_id: str,
    *,
    assembly: str,
    dataset_name: str,
    dataset_version: str,
    contig_count: int,
    manifest_text: str,
    content_sha256: str,
) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.reference_sequence (
            reference_sequence_id, assembly, dataset_name, dataset_version,
            contig_count, manifest_text, content_sha256
        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (
            reference_sequence_id,
            assembly,
            dataset_name,
            dataset_version,
            contig_count,
            manifest_text,
            content_sha256,
        ),
    )


def insert_reference_contig(
    conn,
    reference_sequence_id: str,
    *,
    contig_name: str,
    contig_length: int,
    mitochondrial: bool,
    sequence_sha256: str,
    alias_count: int,
) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.reference_contig (
            reference_sequence_id, contig_name, contig_length, mitochondrial,
            sequence_sha256, alias_count
        ) VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            reference_sequence_id,
            contig_name,
            contig_length,
            mitochondrial,
            sequence_sha256,
            alias_count,
        ),
    )


def insert_parser_execution(
    conn,
    parser_execution_id: str,
    analysis_id: str,
    source_artifact_id: str,
    source_extraction_id: str,
    *,
    parser_implementation: str,
    parser_version: str,
    parser_profile: str,
    contract_id: str,
    contract_version: str,
    ingestion_profile_version: str,
    content_sha256: str,
    byte_size: int,
    header_shape: str,
    build_result: str,
) -> ParserExecution:
    conn.execute(
        """
        INSERT INTO wes_wgs.parser_execution (
            parser_execution_id, analysis_id, source_artifact_id, source_extraction_id,
            parser_implementation, parser_version, parser_profile, contract_id, contract_version,
            ingestion_profile_version, content_sha256, byte_size, header_shape, build_result,
            execution_status, stream_finished
        ) VALUES (
            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'running', false
        )
        """,
        (
            parser_execution_id,
            analysis_id,
            source_artifact_id,
            source_extraction_id,
            parser_implementation,
            parser_version,
            parser_profile,
            contract_id,
            contract_version,
            ingestion_profile_version,
            content_sha256,
            byte_size,
            header_shape,
            build_result,
        ),
    )
    stored = get_parser_execution(conn, parser_execution_id)
    if stored is None:
        raise RepositoryError(f"parser execution {parser_execution_id} was not stored")
    return stored


def complete_parser_execution(conn, parser_execution_id: str) -> None:
    _require_update(
        conn,
        """
        UPDATE wes_wgs.parser_execution
           SET execution_status = 'completed',
               stream_finished = true,
               completed_at = clock_timestamp()
         WHERE parser_execution_id = %s
        """,
        (parser_execution_id,),
    )


def fail_parser_execution(conn, parser_execution_id: str, failure_reason: str) -> None:
    _require_update(
        conn,
        """
        UPDATE wes_wgs.parser_execution
           SET execution_status = 'failed',
               stream_finished = false,
               completed_at = clock_timestamp(),
               failure_reason = %s
         WHERE parser_execution_id = %s
        """,
        (failure_reason, parser_execution_id),
    )


def get_parser_execution(conn, parser_execution_id: str) -> ParserExecution | None:
    row = conn.execute(
        """
        SELECT parser_execution_id, analysis_id, source_artifact_id, source_extraction_id,
               parser_implementation, parser_version, parser_profile, contract_id, contract_version,
               ingestion_profile_version, content_sha256, byte_size, header_shape, build_result,
               execution_status, stream_finished, started_at, completed_at, failure_reason,
               execution_sequence
        FROM wes_wgs.parser_execution
        WHERE parser_execution_id = %s
        """,
        (parser_execution_id,),
    ).fetchone()
    if row is None:
        return None
    return ParserExecution(
        _text(row[0]),
        _text(row[1]),
        _text(row[2]),
        _text(row[3]),
        row[4],
        row[5],
        row[6],
        row[7],
        row[8],
        row[9],
        _text(row[10]).strip(),
        int(row[11]),
        row[12],
        row[13],
        row[14],
        bool(row[15]),
        row[16],
        row[17],
        row[18],
        int(row[19]),
    )


def insert_record_interpretation(conn, interpretation: RecordInterpretation) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.parser_record_interpretation (
            parser_execution_id, source_record_id, analysis_id, source_artifact_id,
            source_extraction_id, structural_disposition, record_state, gt_key_disposition,
            genotype_state, genotype_text, blocking_svtype, finding_codes
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            interpretation.parser_execution_id,
            interpretation.source_record_id,
            interpretation.analysis_id,
            interpretation.source_artifact_id,
            interpretation.source_extraction_id,
            interpretation.structural_disposition,
            interpretation.record_state,
            interpretation.gt_key_disposition,
            interpretation.genotype_state,
            interpretation.genotype_text,
            interpretation.blocking_svtype,
            list(interpretation.finding_codes),
        ),
    )


def get_record_interpretation(
    conn, parser_execution_id: str, source_record_id: str
) -> RecordInterpretation | None:
    row = conn.execute(
        """
        SELECT parser_execution_id, source_record_id, analysis_id, source_artifact_id,
               source_extraction_id, structural_disposition, record_state, gt_key_disposition,
               genotype_state, genotype_text, blocking_svtype, finding_codes
        FROM wes_wgs.parser_record_interpretation
        WHERE parser_execution_id = %s AND source_record_id = %s
        """,
        (parser_execution_id, source_record_id),
    ).fetchone()
    if row is None:
        return None
    return RecordInterpretation(
        *(_text(row[i]) for i in range(5)),
        row[5],
        row[6],
        row[7],
        row[8],
        row[9],
        bool(row[10]),
        tuple(row[11] or ()),
    )


def insert_allele_interpretation(conn, interpretation: AlleleInterpretation) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.parser_allele_interpretation (
            parser_execution_id, source_allele_id, source_record_id, analysis_id,
            source_artifact_id, source_extraction_id, allele_state, primary_class,
            allele_reasons, finding_codes
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            interpretation.parser_execution_id,
            interpretation.source_allele_id,
            interpretation.source_record_id,
            interpretation.analysis_id,
            interpretation.source_artifact_id,
            interpretation.source_extraction_id,
            interpretation.allele_state,
            interpretation.primary_class,
            list(interpretation.allele_reasons),
            list(interpretation.finding_codes),
        ),
    )


def get_allele_interpretation(
    conn, parser_execution_id: str, source_allele_id: str
) -> AlleleInterpretation | None:
    row = conn.execute(
        """
        SELECT parser_execution_id, source_allele_id, source_record_id, analysis_id,
               source_artifact_id, source_extraction_id, allele_state, primary_class,
               allele_reasons, finding_codes
        FROM wes_wgs.parser_allele_interpretation
        WHERE parser_execution_id = %s AND source_allele_id = %s
        """,
        (parser_execution_id, source_allele_id),
    ).fetchone()
    if row is None:
        return None
    return AlleleInterpretation(
        *(_text(row[i]) for i in range(6)),
        row[6],
        row[7],
        tuple(row[8] or ()),
        tuple(row[9] or ()),
    )


def insert_reference_validation(conn, validation: ReferenceValidation) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.reference_validation (
            reference_validation_id, parser_execution_id, analysis_id, source_artifact_id,
            reference_sequence_id, execution_status, comparison_profile, software_version
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            validation.reference_validation_id,
            validation.parser_execution_id,
            validation.analysis_id,
            validation.source_artifact_id,
            validation.reference_sequence_id,
            validation.execution_status,
            validation.comparison_profile,
            validation.software_version,
        ),
    )


def insert_reference_contig_alias(
    conn,
    reference_sequence_id: str,
    contig_name: str,
    alias: str,
) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.reference_contig_alias (
            reference_sequence_id, contig_name, alias
        ) VALUES (%s, %s, %s)
        """,
        (reference_sequence_id, contig_name, alias),
    )


def insert_reference_validation_record(
    conn,
    reference_validation_id: str,
    source_record_id: str,
    *,
    result: str,
    mitochondrial: bool,
    internal_disposition: str | None = None,
    finding_codes: tuple[str, ...] = (),
) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.reference_validation_record (
            reference_validation_id, source_record_id, result, mitochondrial,
            internal_disposition, finding_codes
        ) VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            reference_validation_id,
            source_record_id,
            result,
            mitochondrial,
            internal_disposition,
            list(finding_codes),
        ),
    )


def insert_reference_validation_allele(
    conn,
    reference_validation_id: str,
    source_allele_id: str,
    *,
    result: str,
) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.reference_validation_allele (
            reference_validation_id, source_allele_id, result
        ) VALUES (%s, %s, %s)
        """,
        (reference_validation_id, source_allele_id, result),
    )


def complete_reference_validation(conn, reference_validation_id: str) -> None:
    _require_update(
        conn,
        """
        UPDATE wes_wgs.reference_validation
           SET execution_status = 'completed'
         WHERE reference_validation_id = %s
        """,
        (reference_validation_id,),
    )


def fail_reference_validation(conn, reference_validation_id: str) -> None:
    _require_update(
        conn,
        """
        UPDATE wes_wgs.reference_validation
           SET execution_status = 'failed'
         WHERE reference_validation_id = %s
           AND execution_status = 'running'
        """,
        (reference_validation_id,),
    )


def get_reference_validation(conn, reference_validation_id: str) -> ReferenceValidation | None:
    row = conn.execute(
        """
        SELECT reference_validation_id, parser_execution_id, analysis_id, source_artifact_id,
               reference_sequence_id, execution_status, comparison_profile, software_version
        FROM wes_wgs.reference_validation
        WHERE reference_validation_id = %s
        """,
        (reference_validation_id,),
    ).fetchone()
    if row is None:
        return None
    return ReferenceValidation(*(_text(row[i]) for i in range(5)), *row[5:])


def insert_normalized_variant(conn, variant: NormalizedVariant) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.normalized_variant (
            normalized_variant_id, reference_build, contig, position, ref_allele, alt_allele
        ) VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            variant.normalized_variant_id,
            variant.reference_build,
            variant.contig,
            variant.position,
            variant.ref_allele,
            variant.alt_allele,
        ),
    )


def insert_normalization_request(conn, request: NormalizationRequest) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.normalization_request (
            analysis_id, normalization_request_id, payload_sha256, normalization_link_id
        ) VALUES (%s, %s, %s, %s)
        """,
        (
            request.analysis_id,
            request.normalization_request_id,
            request.payload_sha256,
            request.normalization_link_id,
        ),
    )


def insert_normalization_link(conn, link: NormalizationLink) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.normalization_link (
            normalization_link_id, source_allele_id, normalized_variant_id, reference_build,
            method_name, method_version, normalization_status, analysis_id,
            parser_execution_id, reference_validation_id
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            link.normalization_link_id,
            link.source_allele_id,
            link.normalized_variant_id,
            link.reference_build,
            link.method_name,
            link.method_version,
            link.normalization_status,
            link.analysis_id,
            link.parser_execution_id,
            link.reference_validation_id,
        ),
    )


def supersede_normalization_link(conn, normalization_link_id: str) -> None:
    """Change one ``SUCCEEDED`` link to ``SUPERSEDED`` and leave every other column."""
    _require_update(
        conn,
        """
        UPDATE wes_wgs.normalization_link
           SET normalization_status = 'SUPERSEDED'
         WHERE normalization_link_id = %s
           AND normalization_status = 'SUCCEEDED'
        """,
        (normalization_link_id,),
    )


def store_normalization(
    conn,
    request: NormalizationRequest,
    link: NormalizationLink,
    variant: NormalizedVariant | None = None,
) -> None:
    """Insert a request, its optional variant, and its link in the caller's transaction.

    The request is inserted first. Its foreign key to the link is deferred, so the
    link may follow in the same transaction. A failure aborts that transaction and
    leaves neither row. This function does not decide idempotency or supersession.
    """
    insert_normalization_request(conn, request)
    if variant is not None:
        insert_normalized_variant(conn, variant)
    insert_normalization_link(conn, link)


def get_normalization_request(
    conn, analysis_id: str, normalization_request_id: str
) -> NormalizationRequest | None:
    row = conn.execute(
        """
        SELECT analysis_id, normalization_request_id, payload_sha256, normalization_link_id
        FROM wes_wgs.normalization_request
        WHERE analysis_id = %s AND normalization_request_id = %s
        """,
        (analysis_id, normalization_request_id),
    ).fetchone()
    if row is None:
        return None
    return NormalizationRequest(_text(row[0]), row[1], _text(row[2]).strip(), _text(row[3]))


def get_normalization_link(conn, normalization_link_id: str) -> NormalizationLink | None:
    row = conn.execute(
        """
        SELECT normalization_link_id, source_allele_id, analysis_id, parser_execution_id,
               method_name, method_version, normalization_status, normalized_variant_id,
               reference_build, reference_validation_id
        FROM wes_wgs.normalization_link
        WHERE normalization_link_id = %s
        """,
        (normalization_link_id,),
    ).fetchone()
    if row is None:
        return None
    return NormalizationLink(
        _text(row[0]),
        _text(row[1]),
        _text(row[2]),
        _text(row[3]),
        row[4],
        row[5],
        row[6],
        _optional(row[7]),
        row[8],
        _optional(row[9]),
    )


def insert_observation(conn, observation: Observation) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.observation (
            observation_id, analysis_id, source_allele_id, normalized_variant_id,
            normalization_link_id, parser_execution_id
        ) VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            observation.observation_id,
            observation.analysis_id,
            observation.source_allele_id,
            observation.normalized_variant_id,
            observation.normalization_link_id,
            observation.parser_execution_id,
        ),
    )


def get_observation(conn, observation_id: str) -> Observation | None:
    row = conn.execute(
        """
        SELECT observation_id, analysis_id, source_allele_id, normalized_variant_id,
               normalization_link_id, parser_execution_id
        FROM wes_wgs.observation
        WHERE observation_id = %s
        """,
        (observation_id,),
    ).fetchone()
    if row is None:
        return None
    return Observation(*(_text(value) for value in row))


def insert_acceptance_evaluation(conn, evaluation: AcceptanceEvaluation) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.analysis_acceptance_evaluation (
            analysis_acceptance_evaluation_id, analysis_id, parser_execution_id,
            source_artifact_id, reference_validation_id, decision, contract_id,
            contract_version, file_level_rejection_id
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            evaluation.analysis_acceptance_evaluation_id,
            evaluation.analysis_id,
            evaluation.parser_execution_id,
            evaluation.source_artifact_id,
            evaluation.reference_validation_id,
            evaluation.decision,
            evaluation.contract_id,
            evaluation.contract_version,
            evaluation.file_level_rejection_id,
        ),
    )


def get_acceptance_evaluation(conn, evaluation_id: str) -> AcceptanceEvaluation | None:
    row = conn.execute(
        """
        SELECT analysis_acceptance_evaluation_id, analysis_id, parser_execution_id,
               source_artifact_id, decision, contract_id, contract_version,
               reference_validation_id, file_level_rejection_id
        FROM wes_wgs.analysis_acceptance_evaluation
        WHERE analysis_acceptance_evaluation_id = %s
        """,
        (evaluation_id,),
    ).fetchone()
    if row is None:
        return None
    return AcceptanceEvaluation(
        _text(row[0]),
        _text(row[1]),
        _optional(row[2]),
        _text(row[3]),
        row[4],
        row[5],
        row[6],
        _optional(row[7]),
        _optional(row[8]),
    )


_REJECTION_CONFLICT = "file-level rejection code conflicts with the stored rejection"
_REJECTION_ABSENT = "file-level rejection was not stored"
_REJECTION_TRANSACTION = (
    "file-level rejection persistence joins the caller's transaction and does not start or commit one"
)


def record_file_level_rejection(
    conn,
    *,
    file_level_rejection_id: str,
    source_artifact_id: str,
    extraction_profile_id: str,
    rejection_code: str,
    derivation: str,
    suffix_class: str = "",
    content_sha256: str | None = None,
    byte_size: int | None = None,
    ingestion_profile_version: str | None = None,
    vcf_version: str | None = None,
    declared_build: str | None = None,
    _before_savepoint: Callable | None = None,
    _inside_savepoint: Callable | None = None,
) -> str:
    """Insert one rejection or return the stored id for the same code.

    The caller owns the transaction. This function does not commit it and does
    not roll it back. The artifact row is locked before the rejection is read
    or inserted. The insert runs in a savepoint taken after that lock.
    ``_before_savepoint`` and ``_inside_savepoint`` exist so tests can place an
    unexpected conflicting row; production callers omit them.
    """
    if conn.info.transaction_status != TransactionStatus.INTRANS:
        raise RepositoryError(_REJECTION_TRANSACTION)
    artifact_id = _resolve_source_artifact(
        conn,
        source_artifact_id,
        content_sha256=content_sha256,
        byte_size=byte_size,
        ingestion_profile_version=ingestion_profile_version,
        vcf_version=vcf_version,
        declared_build=declared_build,
    )
    lock_source_artifact(conn, artifact_id)
    existing = _read_file_level_rejection(
        conn, artifact_id, extraction_profile_id, derivation, suffix_class
    )
    if existing is not None:
        return _same_rejection_code(existing, rejection_code)
    if _before_savepoint is not None:
        _before_savepoint(conn)
    try:
        with conn.transaction():
            if _inside_savepoint is not None:
                _inside_savepoint(conn)
            _insert_file_level_rejection(
                conn,
                file_level_rejection_id=file_level_rejection_id,
                source_artifact_id=artifact_id,
                extraction_profile_id=extraction_profile_id,
                rejection_code=rejection_code,
                derivation=derivation,
                suffix_class=suffix_class,
            )
    except psycopg.errors.UniqueViolation as exc:
        existing = _read_file_level_rejection(
            conn, artifact_id, extraction_profile_id, derivation, suffix_class
        )
        if existing is None:
            raise RepositoryError(_REJECTION_ABSENT) from exc
        return _same_rejection_code(existing, rejection_code)
    return file_level_rejection_id


def get_file_level_rejection(conn, file_level_rejection_id: str) -> FileLevelRejection | None:
    row = conn.execute(
        """
        SELECT file_level_rejection_id, source_artifact_id, extraction_profile_id,
               rejection_code, derivation, suffix_class
        FROM wes_wgs.file_level_rejection
        WHERE file_level_rejection_id = %s
        """,
        (file_level_rejection_id,),
    ).fetchone()
    if row is None:
        return None
    return _rejection(row)


def insert_acceptance_finding(conn, finding_id: str, evaluation_id: str, finding_code: str) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.analysis_acceptance_finding (
            analysis_acceptance_finding_id, analysis_acceptance_evaluation_id, finding_code
        ) VALUES (%s, %s, %s)
        """,
        (finding_id, evaluation_id, finding_code),
    )


def insert_adoption_request(conn, request: AdoptionRequest) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.adoption_request (
            analysis_id, adoption_request_id, payload_sha256, evaluation_id
        ) VALUES (%s, %s, %s, %s)
        """,
        (
            request.analysis_id,
            request.adoption_request_id,
            request.payload_sha256,
            request.evaluation_id,
        ),
    )


def get_adoption_request(conn, analysis_id: str, adoption_request_id: str) -> AdoptionRequest | None:
    row = conn.execute(
        """
        SELECT analysis_id, adoption_request_id, payload_sha256, evaluation_id
        FROM wes_wgs.adoption_request
        WHERE analysis_id = %s AND adoption_request_id = %s
        """,
        (analysis_id, adoption_request_id),
    ).fetchone()
    if row is None:
        return None
    return AdoptionRequest(_text(row[0]), row[1], _text(row[2]).strip(), _text(row[3]))


def _require_update(conn, sql: str, params: tuple) -> None:
    cursor = conn.execute(sql, params)
    if cursor.rowcount != 1:
        raise RepositoryError("the repository update did not match one row")


def _extraction(row) -> SourceExtraction:
    return SourceExtraction(
        _text(row[0]),
        _text(row[1]),
        _text(row[2]),
        row[3],
        row[4],
        row[5],
    )


def _resolve_source_artifact(
    conn,
    source_artifact_id: str,
    *,
    content_sha256: str | None,
    byte_size: int | None,
    ingestion_profile_version: str | None,
    vcf_version: str | None,
    declared_build: str | None,
) -> str:
    existing = conn.execute(
        """
        SELECT source_artifact_id
        FROM wes_wgs.source_artifact
        WHERE source_artifact_id = %s
        """,
        (source_artifact_id,),
    ).fetchone()
    if existing is not None:
        return _text(existing[0])
    if content_sha256 is None or byte_size is None or ingestion_profile_version is None:
        raise RepositoryError("source artifact was not stored")
    for _attempt in range(2):
        conn.execute(
            """
            INSERT INTO wes_wgs.source_artifact (
                source_artifact_id, content_sha256, byte_size, vcf_version,
                declared_build, ingestion_profile_version
            ) VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (content_sha256) DO NOTHING
            """,
            (
                source_artifact_id,
                content_sha256,
                byte_size,
                vcf_version,
                declared_build,
                ingestion_profile_version,
            ),
        )
        stored = conn.execute(
            """
            SELECT source_artifact_id
            FROM wes_wgs.source_artifact
            WHERE content_sha256 = %s
            FOR UPDATE
            """,
            (content_sha256,),
        ).fetchone()
        if stored is not None:
            return _text(stored[0])
    raise RepositoryError("source artifact was not stored")


def _read_file_level_rejection(
    conn,
    source_artifact_id: str,
    extraction_profile_id: str,
    derivation: str,
    suffix_class: str,
) -> FileLevelRejection | None:
    row = conn.execute(
        """
        SELECT file_level_rejection_id, source_artifact_id, extraction_profile_id,
               rejection_code, derivation, suffix_class
        FROM wes_wgs.file_level_rejection
        WHERE source_artifact_id = %s
          AND extraction_profile_id = %s
          AND derivation = %s
          AND suffix_class = %s
        """,
        (source_artifact_id, extraction_profile_id, derivation, suffix_class),
    ).fetchone()
    if row is None:
        return None
    return _rejection(row)


def _insert_file_level_rejection(
    conn,
    *,
    file_level_rejection_id: str,
    source_artifact_id: str,
    extraction_profile_id: str,
    rejection_code: str,
    derivation: str,
    suffix_class: str,
) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.file_level_rejection (
            file_level_rejection_id, source_artifact_id, extraction_profile_id,
            rejection_code, derivation, suffix_class
        ) VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            file_level_rejection_id,
            source_artifact_id,
            extraction_profile_id,
            rejection_code,
            derivation,
            suffix_class,
        ),
    )


def _same_rejection_code(existing: FileLevelRejection, rejection_code: str) -> str:
    if existing.rejection_code != rejection_code:
        raise RepositoryError(_REJECTION_CONFLICT)
    return existing.file_level_rejection_id


def _rejection(row) -> FileLevelRejection:
    return FileLevelRejection(
        _text(row[0]),
        _text(row[1]),
        _text(row[2]),
        row[3],
        row[4],
        row[5],
    )


def _text(value) -> str:
    return str(value)


def _optional(value) -> str | None:
    if value is None:
        return None
    return str(value)
