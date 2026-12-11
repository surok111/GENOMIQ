"""Repository operations on migration 0002.

The admin connection is TEST_DATABASE_URL. These tests create
``genomiq_wes_wgs_repo`` from that connection. They refuse port 5432 and
refuse a database named postgres.
"""

from __future__ import annotations

import hashlib
import sys
import unittest
from pathlib import Path
from urllib.parse import urlparse, urlunparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from tests.postgres_isolation import database_identity, test_database_url
from wes_wgs_schema.migrate import upgrade
from wes_wgs_schema.repository import (
    AcceptanceEvaluation,
    AdoptionRequest,
    AlleleInterpretation,
    ExtractionProfile,
    NormalizationLink,
    NormalizationRequest,
    NormalizedVariant,
    Observation,
    RecordInterpretation,
    ReferenceValidation,
    SourceAllele,
    SourceRecord,
    complete_parser_execution,
    complete_reference_validation,
    fail_parser_execution,
    finish_source_extraction,
    get_acceptance_evaluation,
    get_adoption_request,
    get_allele_interpretation,
    get_analysis_pointers,
    get_extraction_profile,
    get_normalization_link,
    get_normalization_request,
    get_observation,
    get_parser_execution,
    get_source_allele,
    get_source_extraction,
    get_source_record,
    insert_acceptance_evaluation,
    insert_acceptance_finding,
    insert_adoption_request,
    insert_allele_interpretation,
    insert_analysis,
    insert_analysis_source,
    insert_extraction_profile,
    insert_observation,
    insert_parser_execution,
    insert_record_interpretation,
    insert_reference_contig,
    insert_reference_sequence,
    insert_reference_validation,
    insert_reference_validation_allele,
    insert_reference_validation_record,
    insert_source_allele,
    insert_source_artifact,
    insert_source_extraction,
    insert_source_record,
    insert_subject,
    set_current_evaluation,
    set_latest_parser_execution,
    set_selected_source_extraction,
    store_normalization,
)

SCHEMA_DATABASE = "genomiq_wes_wgs_repo"
SUBJECT = "00000000-0000-4000-8000-000000000701"
ANALYSIS = "00000000-0000-4000-8000-000000000702"
ANALYSIS_B = "00000000-0000-4000-8000-000000000703"
ARTIFACT = "00000000-0000-4000-8000-000000000704"
ARTIFACT_B = "00000000-0000-4000-8000-000000000705"
PROFILE = "00000000-0000-4000-8000-000000000706"
EXTRACTION = "00000000-0000-4000-8000-000000000707"
EXTRACTION_B = "00000000-0000-4000-8000-000000000708"
RECORD = "00000000-0000-4000-8000-000000000709"
ALLELE = "00000000-0000-4000-8000-00000000070a"
REFERENCE = "00000000-0000-4000-8000-00000000070b"
EXECUTION = "00000000-0000-4000-8000-00000000070c"
VALIDATION = "00000000-0000-4000-8000-00000000070d"
VARIANT = "00000000-0000-4000-8000-00000000070e"
LINK = "00000000-0000-4000-8000-00000000070f"
OBSERVATION = "00000000-0000-4000-8000-000000000710"
EVALUATION = "00000000-0000-4000-8000-000000000711"
FINDING = "00000000-0000-4000-8000-000000000712"
CHECKSUM = "c" * 64
CONFIG = "e" * 64
PAYLOAD = "f" * 64
BASES = "ab" * 32
CONTRACT = "genomiq-wes-wgs-vcf-input"


def _replace_database(url: str, database: str) -> str:
    parsed = urlparse(url)
    return urlunparse(parsed._replace(path="/" + database))


def _recreate_database(admin_url: str, name: str) -> None:
    import psycopg

    host, port, database = database_identity(admin_url)
    if port == "5432":
        raise AssertionError("refusing repository tests on port 5432")
    if database == "postgres" or name == "postgres":
        raise AssertionError("refusing the database named postgres")
    if database == name:
        raise AssertionError("refusing to drop the admin database")
    if host != "loopback":
        raise AssertionError(f"refusing repository tests on host {host}")
    admin = psycopg.connect(admin_url, autocommit=True)
    try:
        admin.execute(
            """
            SELECT pg_terminate_backend(pid)
            FROM pg_stat_activity
            WHERE datname = %s AND pid <> pg_backend_pid()
            """,
            (name,),
        )
        admin.execute(f'DROP DATABASE IF EXISTS "{name}"')
        admin.execute(f'CREATE DATABASE "{name}"')
    finally:
        admin.close()


def _manifest() -> tuple[str, str]:
    text = (
        "genomiq-reference-manifest/1\n"
        "assembly=GRCh37\n"
        "dataset_name=test\n"
        "dataset_version=1\n"
        "contig_count=1\n"
        "contigs:\n"
        f"contig\tchr1\t1000\t0\t{BASES}\t0\n"
    )
    return text, hashlib.sha256(text.encode("utf-8")).hexdigest()


class RepositoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = test_database_url()
        host, port, database = database_identity(source)
        if port == "5432":
            raise AssertionError("refusing repository tests on port 5432")
        if database in {"postgres", SCHEMA_DATABASE}:
            raise AssertionError(f"refusing repository tests on database {database}")
        if host != "loopback":
            raise AssertionError(f"refusing repository tests on host {host}")
        cls.admin_url = source
        cls.schema_url = _replace_database(source, SCHEMA_DATABASE)

    def setUp(self):
        _recreate_database(self.admin_url, SCHEMA_DATABASE)

    def test_repository_writes_and_reads_the_new_columns(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _sealed_source(conn)
            pointers = get_analysis_pointers(conn, ANALYSIS)
            self.assertEqual(pointers.selected_source_extraction_id, EXTRACTION)
            self.assertIsNone(pointers.latest_parser_execution_id)
            self.assertIsNone(pointers.current_evaluation_id)
            self.assertIsNone(pointers.file_outcome)
            execution = _completed_execution(conn)
            self.assertGreaterEqual(execution.execution_sequence, 1)
            self.assertIsNotNone(execution.started_at)
            with conn.transaction():
                _store_success(conn)
                insert_observation(
                    conn,
                    Observation(
                        OBSERVATION, ANALYSIS, ALLELE, VARIANT, LINK, EXECUTION
                    ),
                )
                insert_acceptance_finding(conn, FINDING, EVALUATION, "REC_COLUMNS")
                insert_adoption_request(
                    conn,
                    AdoptionRequest(ANALYSIS, "adopt-1", PAYLOAD, EVALUATION),
                )
            link = get_normalization_link(conn, LINK)
            observation = get_observation(conn, OBSERVATION)
            request = get_normalization_request(conn, ANALYSIS, "norm-1")
            evaluation = get_acceptance_evaluation(conn, EVALUATION)
            adoption = get_adoption_request(conn, ANALYSIS, "adopt-1")
            record = get_source_record(conn, RECORD)
            allele = get_source_allele(conn, ALLELE)
            self.assertEqual(link.analysis_id, ANALYSIS)
            self.assertEqual(link.parser_execution_id, EXECUTION)
            self.assertEqual(link.normalization_status, "SUCCEEDED")
            self.assertEqual(observation.normalization_link_id, LINK)
            self.assertEqual(observation.parser_execution_id, EXECUTION)
            self.assertEqual(request.normalization_link_id, LINK)
            self.assertEqual(evaluation.decision, "ACCEPTED")
            self.assertEqual(adoption.evaluation_id, EVALUATION)
            self.assertIsNone(record.sample_text)
            self.assertEqual(allele.alt_token, "G")
            columns = conn.execute(
                """
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'wes_wgs'
                  AND table_name IN ('source_record', 'source_allele')
                """
            ).fetchall()
            names = {row[0] for row in columns}
            self.assertNotIn("record_state", names)
            self.assertNotIn("genotype_text", names)
            self.assertNotIn("allele_state", names)
            stored = get_analysis_pointers(conn, ANALYSIS)
            self.assertEqual(stored.current_evaluation_id, EVALUATION)
            self.assertEqual(stored.file_outcome, "ACCEPTED")
            self.assertEqual(stored.latest_parser_execution_id, EXECUTION)

    def test_incompatible_pointers_are_rejected(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _sealed_source(conn, second_analysis=True)
            _completed_execution(conn)
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                with conn.transaction():
                    set_latest_parser_execution(conn, ANALYSIS_B, EXECUTION)
            with self.assertRaises(psycopg.Error) as caught:
                with conn.transaction():
                    insert_source_artifact(
                        conn,
                        ARTIFACT_B,
                        content_sha256="d" * 64,
                        byte_size=50,
                        ingestion_profile_version="1.9",
                        vcf_version="4.2",
                        declared_build="GRCh37",
                    )
                    insert_source_extraction(conn, EXTRACTION_B, PROFILE, ARTIFACT_B)
                    finish_source_extraction(conn, EXTRACTION_B, "sealed")
                    set_selected_source_extraction(conn, ANALYSIS_B, EXTRACTION_B)
            self.assertIn("selected extraction", str(caught.exception))

    def test_cross_analysis_link_is_rejected(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _sealed_source(conn, second_analysis=True)
            _completed_execution(conn)
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                with conn.transaction():
                    store_normalization(
                        conn,
                        NormalizationRequest(ANALYSIS_B, "norm-b", PAYLOAD, LINK),
                        NormalizationLink(
                            LINK,
                            ALLELE,
                            ANALYSIS_B,
                            EXECUTION,
                            "same-method",
                            "1",
                            "FAILED",
                        ),
                    )

    def test_identity_interpretation_and_observation_updates_are_rejected(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _sealed_source(conn)
            _completed_execution(conn)
            with conn.transaction():
                _store_success(conn)
                insert_observation(
                    conn,
                    Observation(OBSERVATION, ANALYSIS, ALLELE, VARIANT, LINK, EXECUTION),
                )
            with self.assertRaises(psycopg.Error) as identity:
                with conn.transaction():
                    conn.execute(
                        "UPDATE wes_wgs.source_allele SET alt_token = 'C' WHERE source_allele_id = %s",
                        (ALLELE,),
                    )
            self.assertIn("immutable", str(identity.exception))
            with self.assertRaises(psycopg.Error) as interpretation:
                with conn.transaction():
                    conn.execute(
                        """
                        UPDATE wes_wgs.parser_allele_interpretation
                           SET primary_class = 'snv'
                         WHERE parser_execution_id = %s
                        """,
                        (EXECUTION,),
                    )
            self.assertIn("interpretation", str(interpretation.exception))
            with self.assertRaises(psycopg.Error) as observation:
                with conn.transaction():
                    conn.execute(
                        """
                        UPDATE wes_wgs.observation
                           SET parser_execution_id = parser_execution_id
                         WHERE observation_id = %s
                        """,
                        (OBSERVATION,),
                    )
            self.assertIn("observation is immutable", str(observation.exception))
            self.assertEqual(get_source_allele(conn, ALLELE).alt_token, "G")
            self.assertEqual(
                get_allele_interpretation(conn, EXECUTION, ALLELE).primary_class,
                "snv",
            )
            self.assertEqual(get_observation(conn, OBSERVATION).normalization_link_id, LINK)

    def test_earlier_execution_does_not_replace_the_latest_pointer(self):
        import psycopg

        early = "00000000-0000-4000-8000-000000000721"
        middle = "00000000-0000-4000-8000-000000000722"
        later = "00000000-0000-4000-8000-000000000723"
        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _sealed_source(conn)
            first = _failed_execution(conn, early)
            second = _failed_execution(conn, middle)
            third = _failed_execution(conn, later)
            self.assertLess(
                (first.started_at, first.execution_sequence),
                (second.started_at, second.execution_sequence),
            )
            self.assertLess(
                (second.started_at, second.execution_sequence),
                (third.started_at, third.execution_sequence),
            )
            with conn.transaction():
                set_latest_parser_execution(conn, ANALYSIS, middle)
            self.assertEqual(get_analysis_pointers(conn, ANALYSIS).latest_parser_execution_id, middle)
            conn.commit()
            with conn.transaction():
                set_latest_parser_execution(conn, ANALYSIS, early)
            self.assertEqual(get_analysis_pointers(conn, ANALYSIS).latest_parser_execution_id, middle)
            conn.commit()
            with conn.transaction():
                set_latest_parser_execution(conn, ANALYSIS, later)
            self.assertEqual(get_analysis_pointers(conn, ANALYSIS).latest_parser_execution_id, later)
            conn.commit()

    def test_failed_normalization_store_rolls_back(self):
        import psycopg

        missing = "00000000-0000-4000-8000-000000000799"
        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _sealed_source(conn)
            _completed_execution(conn)
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                with conn.transaction():
                    store_normalization(
                        conn,
                        NormalizationRequest(ANALYSIS, "norm-missing", PAYLOAD, LINK),
                        NormalizationLink(
                            LINK,
                            ALLELE,
                            ANALYSIS,
                            missing,
                            "same-method",
                            "1",
                            "FAILED",
                        ),
                        NormalizedVariant(VARIANT, "GRCh37", "chr1", 100, "A", "G"),
                    )
            self.assertIsNone(get_normalization_request(conn, ANALYSIS, "norm-missing"))
            self.assertIsNone(get_normalization_link(conn, LINK))
            present = conn.execute(
                "SELECT count(*) FROM wes_wgs.normalized_variant WHERE normalized_variant_id = %s",
                (VARIANT,),
            ).fetchone()
            self.assertEqual(present[0], 0)


def _sealed_source(conn, second_analysis: bool = False) -> None:
    with conn.transaction():
        insert_subject(conn, SUBJECT)
        insert_analysis(
            conn,
            ANALYSIS,
            SUBJECT,
            contract_version="1.9",
            germline_assertion="true",
        )
        if second_analysis:
            insert_analysis(
                conn,
                ANALYSIS_B,
                SUBJECT,
                contract_version="1.9",
                germline_assertion="absent",
            )
        insert_source_artifact(
            conn,
            ARTIFACT,
            content_sha256=CHECKSUM,
            byte_size=100,
            ingestion_profile_version="1.9",
            vcf_version="4.2",
            declared_build="GRCh37",
        )
        insert_analysis_source(conn, ANALYSIS, ARTIFACT, original_filename="sample.vcf")
        if second_analysis:
            insert_analysis_source(conn, ANALYSIS_B, ARTIFACT)
        profile = ExtractionProfile(
            PROFILE,
            "wes_wgs_extract",
            "1",
            CONTRACT,
            "1.9",
            CONFIG,
        )
        insert_extraction_profile(conn, profile)
        insert_source_extraction(conn, EXTRACTION, PROFILE, ARTIFACT)
        insert_source_record(
            conn,
            SourceRecord(
                RECORD,
                ARTIFACT,
                EXTRACTION,
                1,
                "parsed",
                "chr1 100 . A G",
                chrom="chr1",
                pos_text="100",
                ref_text="A",
                alt_text="G",
            ),
        )
        insert_source_allele(conn, SourceAllele(ALLELE, RECORD, 1, "G"))
        finish_source_extraction(conn, EXTRACTION, "sealed")
        set_selected_source_extraction(conn, ANALYSIS, EXTRACTION)
        if second_analysis:
            set_selected_source_extraction(conn, ANALYSIS_B, EXTRACTION)
        text, digest = _manifest()
        insert_reference_sequence(
            conn,
            REFERENCE,
            assembly="GRCh37",
            dataset_name="test",
            dataset_version="1",
            contig_count=1,
            manifest_text=text,
            content_sha256=digest,
        )
        insert_reference_contig(
            conn,
            REFERENCE,
            contig_name="chr1",
            contig_length=1000,
            mitochondrial=False,
            sequence_sha256=BASES,
            alias_count=0,
        )
        stored = get_extraction_profile(conn, PROFILE)
        extraction = get_source_extraction(conn, EXTRACTION)
    assert stored.configuration_sha256 == CONFIG
    assert extraction.extraction_status == "sealed"


def _failed_execution(conn, execution_id: str):
    with conn.transaction():
        insert_parser_execution(
            conn,
            execution_id,
            ANALYSIS,
            ARTIFACT,
            EXTRACTION,
            parser_implementation="wes_wgs_ingest",
            parser_version="1",
            parser_profile="wes_wgs_ingest/1",
            contract_id=CONTRACT,
            contract_version="1.9",
            ingestion_profile_version="1.9",
            content_sha256=CHECKSUM,
            byte_size=100,
            header_shape="single_sample",
            build_result="confirmed",
        )
        fail_parser_execution(conn, execution_id, "interrupted")
        return get_parser_execution(conn, execution_id)


def _completed_execution(conn):
    with conn.transaction():
        execution = insert_parser_execution(
            conn,
            EXECUTION,
            ANALYSIS,
            ARTIFACT,
            EXTRACTION,
            parser_implementation="wes_wgs_ingest",
            parser_version="1",
            parser_profile="wes_wgs_ingest/1",
            contract_id=CONTRACT,
            contract_version="1.9",
            ingestion_profile_version="1.9",
            content_sha256=CHECKSUM,
            byte_size=100,
            header_shape="single_sample",
            build_result="confirmed",
        )
        insert_record_interpretation(
            conn,
            RecordInterpretation(
                EXECUTION,
                RECORD,
                ANALYSIS,
                ARTIFACT,
                EXTRACTION,
                "parsed",
                "USABLE",
                "single",
                "PRESENT",
                "0/1",
                False,
            ),
        )
        insert_allele_interpretation(
            conn,
            AlleleInterpretation(
                EXECUTION,
                ALLELE,
                RECORD,
                ANALYSIS,
                ARTIFACT,
                EXTRACTION,
                "USABLE",
                "snv",
            ),
        )
        insert_reference_validation(
            conn,
            ReferenceValidation(
                VALIDATION,
                EXECUTION,
                ANALYSIS,
                ARTIFACT,
                REFERENCE,
                "running",
                "genomiq-ref-compare/1.8",
                "1",
            ),
        )
        insert_reference_validation_record(
            conn, VALIDATION, RECORD, result="passed", mitochondrial=False
        )
        insert_reference_validation_allele(conn, VALIDATION, ALLELE, result="passed")
        complete_reference_validation(conn, VALIDATION)
        complete_parser_execution(conn, EXECUTION)
        set_latest_parser_execution(conn, ANALYSIS, EXECUTION)
        return get_parser_execution(conn, execution.parser_execution_id)


def _store_success(conn) -> None:
    store_normalization(
        conn,
        NormalizationRequest(ANALYSIS, "norm-1", PAYLOAD, LINK),
        NormalizationLink(
            LINK,
            ALLELE,
            ANALYSIS,
            EXECUTION,
            "same-method",
            "1",
            "SUCCEEDED",
            VARIANT,
            "GRCh37",
            VALIDATION,
        ),
        NormalizedVariant(VARIANT, "GRCh37", "chr1", 100, "A", "G"),
    )
    insert_acceptance_evaluation(
        conn,
        AcceptanceEvaluation(
            EVALUATION,
            ANALYSIS,
            EXECUTION,
            ARTIFACT,
            "ACCEPTED",
            CONTRACT,
            "1.9",
            VALIDATION,
        ),
    )
    set_current_evaluation(conn, ANALYSIS, EVALUATION, "ACCEPTED")


if __name__ == "__main__":
    unittest.main()
