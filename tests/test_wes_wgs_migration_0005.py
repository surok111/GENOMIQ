"""Migration 0005 on a disposable PostgreSQL database.

The admin connection is TEST_DATABASE_URL. These tests create
``genomiq_wes_wgs_m0005`` from that connection. They refuse port 5432 and
refuse a database named postgres. Migrations 0001 through 0004 are applied
unchanged.
"""

from __future__ import annotations

import hashlib
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from tests.postgres_isolation import database_identity, test_database_url
from tests.test_wes_wgs_migration_0002 import (
    ANALYSIS_A,
    ARTIFACT,
    CHECKSUM,
    EXEC_A,
    EXTRACTION,
    FOUNDATION,
    PROFILE,
    SCOPE,
    SQL_DIR,
    VALIDATION_A,
    _artifact,
    _checksums,
    _execution,
    _prepare_source,
    _recreate_database,
    _replace_database,
    _subject,
    _tables,
)
from wes_wgs_schema.migrate import upgrade

SCHEMA_DATABASE = "genomiq_wes_wgs_m0005"
ADOPTION = "0003_normalization_before_adoption"
FINDINGS = "0004_acceptance_finding_immutable"
PROVENANCE = "0005_file_level_rejection"
PRIOR = (FOUNDATION, SCOPE, ADOPTION, FINDINGS)
CHAIN = (*PRIOR, PROVENANCE)

REJECTION = "00000000-0000-4000-8000-000000000801"
REJECTION_B = "00000000-0000-4000-8000-000000000802"
EMPTY_EXTRACTION = "00000000-0000-4000-8000-000000000803"
EMPTY_EXECUTION = "00000000-0000-4000-8000-000000000804"
EVALUATION = "00000000-0000-4000-8000-000000000805"
FINDING = "00000000-0000-4000-8000-000000000806"
PROFILE_B = "00000000-0000-4000-8000-000000000807"
EXTRACTION_B = "00000000-0000-4000-8000-000000000808"
ARTIFACT_B = "00000000-0000-4000-8000-000000000809"
CHECKSUM_B = "d" * 64
RECORD_B = "00000000-0000-4000-8000-00000000080a"
FINDING_B = "00000000-0000-4000-8000-00000000080b"


def _file_checksum(version: str) -> str:
    return hashlib.sha256((SQL_DIR / f"{version}.sql").read_bytes()).hexdigest()


def _identity(conn) -> None:
    _subject(conn)
    _artifact(conn, ARTIFACT, CHECKSUM)
    conn.execute(
        """
        INSERT INTO wes_wgs.analysis_source (analysis_id, source_artifact_id)
        VALUES (%s, %s)
        """,
        (ANALYSIS_A, ARTIFACT),
    )
    conn.execute(
        """
        INSERT INTO wes_wgs.extraction_profile (
            extraction_profile_id, extractor_implementation, extractor_version,
            extraction_contract_id, extraction_contract_version, configuration_sha256
        ) VALUES (%s, 'wes_wgs_extract', '1', 'genomiq-wes-wgs-vcf-input', '1.9', %s)
        """,
        (PROFILE, "e" * 64),
    )


def _profile_b(conn) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.extraction_profile (
            extraction_profile_id, extractor_implementation, extractor_version,
            extraction_contract_id, extraction_contract_version, configuration_sha256
        ) VALUES (%s, 'wes_wgs_extract', '1', 'genomiq-wes-wgs-vcf-input', '1.9', %s)
        """,
        (PROFILE_B, "f" * 64),
    )


def _rejection(conn, rejection_id: str, code: str, derivation: str, suffix: str, artifact: str = ARTIFACT, profile: str = PROFILE) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.file_level_rejection (
            file_level_rejection_id, source_artifact_id, extraction_profile_id,
            rejection_code, derivation, suffix_class
        ) VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (rejection_id, artifact, profile, code, derivation, suffix),
    )


def _running(conn, extraction_id: str, profile: str = PROFILE, artifact: str = ARTIFACT) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.source_extraction (
            source_extraction_id, extraction_profile_id, source_artifact_id, extraction_status
        ) VALUES (%s, %s, %s, 'running')
        """,
        (extraction_id, profile, artifact),
    )


def _seal(conn, extraction_id: str) -> None:
    conn.execute(
        """
        UPDATE wes_wgs.source_extraction
           SET extraction_status = 'sealed', finished_at = clock_timestamp()
         WHERE source_extraction_id = %s
        """,
        (extraction_id,),
    )


def _not_mvp_execution(conn, extraction_id: str = EMPTY_EXTRACTION) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.parser_execution (
            parser_execution_id, analysis_id, source_artifact_id, source_extraction_id,
            parser_implementation, parser_version, parser_profile, contract_id, contract_version,
            ingestion_profile_version, content_sha256, byte_size, header_shape, build_result,
            execution_status, stream_finished
        ) VALUES (
            %s, %s, %s, %s, 'wes_wgs_parse', '1', 'profile',
            'genomiq-wes-wgs-vcf-input', '1.9', '1.9', %s, 100,
            'not_mvp', 'not_applicable', 'running', false
        )
        """,
        (EMPTY_EXECUTION, ANALYSIS_A, ARTIFACT, extraction_id, CHECKSUM),
    )
    conn.execute(
        """
        UPDATE wes_wgs.parser_execution
           SET execution_status = 'completed',
               stream_finished = true,
               completed_at = clock_timestamp()
         WHERE parser_execution_id = %s
        """,
        (EMPTY_EXECUTION,),
    )


def _evaluation(
    conn,
    *,
    execution: str | None,
    rejection: str | None,
    decision: str = "REJECTED",
    validation: str | None = None,
    artifact: str = ARTIFACT,
    evaluation_id: str = EVALUATION,
) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.analysis_acceptance_evaluation (
            analysis_acceptance_evaluation_id, analysis_id, parser_execution_id,
            source_artifact_id, reference_validation_id, decision, contract_id,
            contract_version, file_level_rejection_id
        ) VALUES (%s, %s, %s, %s, %s, %s, 'genomiq-wes-wgs-vcf-input', '1.9', %s)
        """,
        (evaluation_id, ANALYSIS_A, execution, artifact, validation, decision, rejection),
    )


def _finding(conn, finding_id: str, code: str, evaluation_id: str = EVALUATION) -> None:
    conn.execute(
        """
        INSERT INTO wes_wgs.analysis_acceptance_finding (
            analysis_acceptance_finding_id, analysis_acceptance_evaluation_id, finding_code
        ) VALUES (%s, %s, %s)
        """,
        (finding_id, evaluation_id, code),
    )


class Migration0005Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = test_database_url()
        host, port, database = database_identity(source)
        if port == "5432":
            raise AssertionError("refusing migration tests on port 5432")
        if database in {"postgres", SCHEMA_DATABASE}:
            raise AssertionError(f"refusing migration tests on database {database}")
        if host != "loopback":
            raise AssertionError(f"refusing migration tests on host {host}")
        cls.admin_url = source
        cls.schema_url = _replace_database(source, SCHEMA_DATABASE)

    def setUp(self):
        _recreate_database(self.admin_url, SCHEMA_DATABASE)

    def test_fresh_chain_through_0005(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            applied = upgrade(conn, target=PROVENANCE)
            recorded = _checksums(conn)
        self.assertEqual(applied, list(CHAIN))
        self.assertEqual(list(recorded), list(CHAIN))
        for version in CHAIN:
            self.assertEqual(recorded[version], _file_checksum(version))

    def test_upgrade_from_0004_keeps_prior_checksums(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn, target=FINDINGS)
            before = _checksums(conn)
            applied = upgrade(conn, target=PROVENANCE)
            after = _checksums(conn)
        self.assertEqual(set(before), set(PRIOR))
        self.assertEqual(applied, [PROVENANCE])
        for version in PRIOR:
            self.assertEqual(after[version], before[version])
            self.assertEqual(after[version], _file_checksum(version))
        self.assertEqual(after[PROVENANCE], _file_checksum(PROVENANCE))
        with psycopg.connect(self.schema_url) as conn:
            self.assertEqual(upgrade(conn, target=PROVENANCE), [])

    def test_failed_migration_is_atomic(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn, target=FINDINGS)
        with tempfile.TemporaryDirectory() as directory:
            copied = Path(directory)
            for path in SQL_DIR.glob("*.sql"):
                shutil.copy(path, copied / path.name)
            target = copied / f"{PROVENANCE}.sql"
            target.write_text(target.read_text(encoding="utf-8") + "\nSELECT 1/0;\n", encoding="utf-8")
            with psycopg.connect(self.schema_url) as conn:
                with self.assertRaises(psycopg.Error):
                    upgrade(conn, directory=copied)
                recorded = _checksums(conn)
                tables = _tables(conn)
        self.assertEqual(set(recorded), set(PRIOR))
        self.assertNotIn("file_level_rejection", tables)
        for version in PRIOR:
            self.assertEqual(recorded[version], _file_checksum(version))

    def test_rejection_rows_are_immutable_and_constraints_reject_invalid_rows(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.transaction():
                _identity(conn)
                _rejection(conn, REJECTION, "VCF_NOT_VCF", "content", "")
            with self.assertRaises(psycopg.errors.RaiseException) as updated:
                with conn.transaction():
                    conn.execute(
                        """
                        UPDATE wes_wgs.file_level_rejection
                           SET rejection_code = 'VCF_HEADER_COLUMNS'
                         WHERE file_level_rejection_id = %s
                        """,
                        (REJECTION,),
                    )
            self.assertIn("a file-level rejection is immutable", str(updated.exception))
            with self.assertRaises(psycopg.errors.RaiseException) as deleted:
                with conn.transaction():
                    conn.execute(
                        "DELETE FROM wes_wgs.file_level_rejection WHERE file_level_rejection_id = %s",
                        (REJECTION,),
                    )
            self.assertIn("a file-level rejection is immutable", str(deleted.exception))
            stored = conn.execute(
                """
                SELECT rejection_code, derivation, suffix_class
                FROM wes_wgs.file_level_rejection
                WHERE file_level_rejection_id = %s
                """,
                (REJECTION,),
            ).fetchone()
            self.assertEqual(stored, ("VCF_NOT_VCF", "content", ""))
            invalid = (
                (REJECTION_B, ARTIFACT, PROFILE, "VCF_BUILD_MISSING", "content", ""),
                (REJECTION_B, ARTIFACT, PROFILE, "VCF_HEADER_COLUMNS", "suffix", "fastq"),
                (REJECTION_B, ARTIFACT, PROFILE, "VCF_NO_DATA_RECORDS", "suffix", "bam"),
                (REJECTION_B, ARTIFACT, PROFILE, "VCF_NOT_VCF", "content", "vcf"),
                (REJECTION_B, ARTIFACT, PROFILE, "VCF_NOT_VCF", "suffix", "vcf"),
                (REJECTION_B, ARTIFACT, PROFILE, "VCF_NOT_VCF", "name", ""),
            )
            for values in invalid:
                with self.subTest(values=values):
                    with self.assertRaises(psycopg.Error):
                        with conn.transaction():
                            conn.execute(
                                """
                                INSERT INTO wes_wgs.file_level_rejection (
                                    file_level_rejection_id, source_artifact_id, extraction_profile_id,
                                    rejection_code, derivation, suffix_class
                                ) VALUES (%s, %s, %s, %s, %s, %s)
                                """,
                                values,
                            )
            with self.assertRaises(psycopg.errors.NotNullViolation):
                with conn.transaction():
                    conn.execute(
                        """
                        INSERT INTO wes_wgs.file_level_rejection (
                            file_level_rejection_id, source_artifact_id, extraction_profile_id,
                            rejection_code, derivation, suffix_class
                        ) VALUES (%s, %s, %s, 'VCF_NOT_VCF', 'content', NULL)
                        """,
                        (REJECTION_B, ARTIFACT, PROFILE),
                    )
            with self.assertRaises(psycopg.errors.RaiseException) as missing_artifact:
                with conn.transaction():
                    _rejection(conn, REJECTION_B, "VCF_NOT_VCF", "content", "", artifact=ARTIFACT_B)
            self.assertIn("file-level rejection does not match the sealed extraction", str(missing_artifact.exception))
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                with conn.transaction():
                    _rejection(conn, REJECTION_B, "VCF_NOT_VCF", "content", "", profile=PROFILE_B)
            constraints = {
                row[0]
                for row in conn.execute(
                    """
                    SELECT conname
                    FROM pg_constraint
                    WHERE conrelid = 'wes_wgs.file_level_rejection'::regclass
                      AND contype = 'f'
                    """
                ).fetchall()
            }
            self.assertTrue(any("source_artifact" in name for name in constraints))
            self.assertTrue(any("extraction_profile" in name for name in constraints))
            columns = conn.execute(
                """
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'wes_wgs' AND table_name = 'file_level_rejection'
                ORDER BY column_name
                """
            ).fetchall()
            self.assertEqual(
                [row[0] for row in columns],
                [
                    "derivation",
                    "extraction_profile_id",
                    "file_level_rejection_id",
                    "rejection_code",
                    "source_artifact_id",
                    "suffix_class",
                ],
            )
            artifact_columns = {
                row[0]
                for row in conn.execute(
                    """
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE table_schema = 'wes_wgs' AND table_name = 'source_artifact'
                    """
                ).fetchall()
            }
            self.assertNotIn("original_filename", artifact_columns)
            self.assertNotIn("filename", artifact_columns)

    def test_content_early_rejection_blocks_sealing_and_suffix_does_not(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.transaction():
                _identity(conn)
                _rejection(conn, REJECTION, "VCF_HEADER_COLUMNS", "content", "")
                _rejection(conn, REJECTION_B, "VCF_NOT_VCF", "suffix", "fastq")
            rows = conn.execute(
                """
                SELECT derivation, suffix_class, rejection_code
                FROM wes_wgs.file_level_rejection
                ORDER BY derivation
                """
            ).fetchall()
            self.assertEqual(
                rows,
                [("content", "", "VCF_HEADER_COLUMNS"), ("suffix", "fastq", "VCF_NOT_VCF")],
            )
            with self.assertRaises(psycopg.errors.RaiseException) as sealed:
                with conn.transaction():
                    _running(conn, EMPTY_EXTRACTION)
                    _seal(conn, EMPTY_EXTRACTION)
            self.assertIn("a sealed extraction contradicts an early file-level rejection", str(sealed.exception))

        _recreate_database(self.admin_url, SCHEMA_DATABASE)
        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.transaction():
                _identity(conn)
                _rejection(conn, REJECTION, "VCF_NOT_VCF", "suffix", "bam")
                _running(conn, EMPTY_EXTRACTION)
                _seal(conn, EMPTY_EXTRACTION)
                status = conn.execute(
                    "SELECT extraction_status FROM wes_wgs.source_extraction WHERE source_extraction_id = %s",
                    (EMPTY_EXTRACTION,),
                ).fetchone()[0]
            self.assertEqual(status, "sealed")

    def test_no_data_rejection_requires_a_sealed_empty_extraction(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.transaction():
                _identity(conn)
            with self.assertRaises(psycopg.errors.RaiseException) as missing:
                with conn.transaction():
                    _rejection(conn, REJECTION, "VCF_NO_DATA_RECORDS", "content", "")
            self.assertIn("file-level rejection does not match the sealed extraction", str(missing.exception))
            with conn.transaction():
                _running(conn, EMPTY_EXTRACTION)
                _seal(conn, EMPTY_EXTRACTION)
                _rejection(conn, REJECTION, "VCF_NO_DATA_RECORDS", "content", "")
            with self.assertRaises(psycopg.errors.RaiseException) as early:
                with conn.transaction():
                    _rejection(conn, REJECTION_B, "VCF_NOT_VCF", "content", "")
            self.assertIn("file-level rejection does not match the sealed extraction", str(early.exception))

        _recreate_database(self.admin_url, SCHEMA_DATABASE)
        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.transaction():
                _identity(conn)
                _running(conn, EMPTY_EXTRACTION)
                conn.execute(
                    """
                    INSERT INTO wes_wgs.source_record (
                        source_record_id, source_artifact_id, source_extraction_id, line_number,
                        retention, chrom, pos_text, ref_text, alt_text, retained_line
                    ) VALUES (%s, %s, %s, 1, 'parsed', 'chr1', '100', 'A', 'G', 'chr1 100 . A G')
                    """,
                    (RECORD_B, ARTIFACT, EMPTY_EXTRACTION),
                )
                _seal(conn, EMPTY_EXTRACTION)
            with self.assertRaises(psycopg.errors.RaiseException) as occupied:
                with conn.transaction():
                    _rejection(conn, REJECTION, "VCF_NO_DATA_RECORDS", "content", "")
            self.assertIn("file-level rejection does not match the sealed extraction", str(occupied.exception))

    def test_rejection_evaluation_provenance_and_one_finding(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.transaction():
                _identity(conn)
                _rejection(conn, REJECTION, "VCF_NOT_VCF", "content", "")
                _evaluation(conn, execution=None, rejection=REJECTION)
                _finding(conn, FINDING, "VCF_NOT_VCF")
            with self.assertRaises(psycopg.errors.RaiseException) as second:
                with conn.transaction():
                    _finding(conn, FINDING_B, "VCF_NOT_VCF")
            self.assertIn("acceptance finding does not match the file-level rejection", str(second.exception))
            with self.assertRaises(psycopg.errors.RaiseException) as mismatch:
                with conn.transaction():
                    _finding(conn, FINDING_B, "VCF_HEADER_COLUMNS")
            self.assertIn("acceptance finding does not match the file-level rejection", str(mismatch.exception))
            with self.assertRaises(psycopg.errors.RaiseException) as none:
                with conn.transaction():
                    _evaluation(conn, execution=None, rejection=REJECTION, evaluation_id=REJECTION_B)
            self.assertIn("a rejection evaluation cites one matching finding", str(none.exception))
            with self.assertRaises(psycopg.Error):
                with conn.transaction():
                    _evaluation(conn, execution=None, rejection=REJECTION, decision="ACCEPTED", evaluation_id=REJECTION_B)
            with self.assertRaises(psycopg.Error):
                with conn.transaction():
                    _evaluation(
                        conn,
                        execution=None,
                        rejection=REJECTION,
                        validation=VALIDATION_A,
                        evaluation_id=REJECTION_B,
                    )
            stored = conn.execute(
                """
                SELECT parser_execution_id, decision, file_level_rejection_id::text
                FROM wes_wgs.analysis_acceptance_evaluation
                """
            ).fetchall()
            self.assertEqual(stored, [(None, "REJECTED", REJECTION)])

    def test_not_mvp_without_durable_rejection_fails_closed(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.transaction():
                _identity(conn)
                _running(conn, EMPTY_EXTRACTION)
                _seal(conn, EMPTY_EXTRACTION)
                _not_mvp_execution(conn)
            with self.assertRaises(psycopg.errors.RaiseException) as missing:
                with conn.transaction():
                    _evaluation(conn, execution=EMPTY_EXECUTION, rejection=None)
            self.assertIn("the execution does not store the file-level rejection code", str(missing.exception))
            with conn.transaction():
                _rejection(conn, REJECTION, "VCF_NO_DATA_RECORDS", "content", "")
                _evaluation(conn, execution=EMPTY_EXECUTION, rejection=REJECTION)
                _finding(conn, FINDING, "VCF_NO_DATA_RECORDS")
            with self.assertRaises(psycopg.errors.RaiseException) as early:
                with conn.transaction():
                    _evaluation(
                        conn,
                        execution=EMPTY_EXECUTION,
                        rejection=None,
                        evaluation_id=REJECTION_B,
                    )
            self.assertIn("the execution does not store the file-level rejection code", str(early.exception))

    def test_mismatched_provenance_is_rejected(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.transaction():
                _identity(conn)
                _artifact(conn, ARTIFACT_B, CHECKSUM_B)
                _profile_b(conn)
                _running(conn, EMPTY_EXTRACTION)
                _seal(conn, EMPTY_EXTRACTION)
                _running(conn, EXTRACTION_B, profile=PROFILE_B)
                _seal(conn, EXTRACTION_B)
                _rejection(conn, REJECTION, "VCF_NO_DATA_RECORDS", "content", "", profile=PROFILE_B)
                _not_mvp_execution(conn, EMPTY_EXTRACTION)
            with self.assertRaises(psycopg.errors.RaiseException) as profile:
                with conn.transaction():
                    _evaluation(conn, execution=EMPTY_EXECUTION, rejection=REJECTION)
                    _finding(conn, FINDING, "VCF_NO_DATA_RECORDS")
            self.assertIn("file-level rejection provenance does not match the evaluation", str(profile.exception))
            with conn.transaction():
                _rejection(conn, REJECTION_B, "VCF_NOT_VCF", "content", "", artifact=ARTIFACT_B)
            with self.assertRaises(psycopg.errors.RaiseException) as artifact:
                with conn.transaction():
                    _evaluation(conn, execution=None, rejection=REJECTION_B)
                    _finding(conn, FINDING, "VCF_NOT_VCF")
            self.assertIn("file-level rejection provenance does not match the evaluation", str(artifact.exception))
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                with conn.transaction():
                    _evaluation(
                        conn,
                        execution=None,
                        rejection=REJECTION_B,
                        artifact=ARTIFACT_B,
                        evaluation_id=FINDING_B,
                    )
                    _finding(conn, FINDING, "VCF_NOT_VCF", evaluation_id=FINDING_B)

        _recreate_database(self.admin_url, SCHEMA_DATABASE)
        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.transaction():
                _identity(conn)
                _prepare_mismatch_execution(conn)
                _rejection(conn, REJECTION, "VCF_NOT_VCF", "suffix", "sam")
            with self.assertRaises(psycopg.errors.RaiseException) as attached:
                with conn.transaction():
                    _evaluation(conn, execution=EXEC_A, rejection=REJECTION, decision="REJECTED")
                    _finding(conn, FINDING, "VCF_NOT_VCF")
            self.assertIn("file-level rejection provenance does not match the evaluation", str(attached.exception))

    def test_ordinary_execution_evaluation_still_commits(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.transaction():
                _prepare_source(conn)
                _execution(conn, ANALYSIS_A, EXEC_A, VALIDATION_A)
                _evaluation(
                    conn,
                    execution=EXEC_A,
                    rejection=None,
                    decision="BLOCKED",
                    validation=VALIDATION_A,
                )
                _finding(conn, FINDING, "VCF_BUILD_MISSING")
                _finding(conn, FINDING_B, "VCF_SITES_ONLY")
            codes = [
                row[0]
                for row in conn.execute(
                    """
                    SELECT finding_code
                    FROM wes_wgs.analysis_acceptance_finding
                    ORDER BY finding_code
                    """
                ).fetchall()
            ]
            pointers = conn.execute(
                """
                SELECT current_evaluation_id, file_outcome
                FROM wes_wgs.analysis
                WHERE analysis_id = %s
                """,
                (ANALYSIS_A,),
            ).fetchone()
        self.assertEqual(codes, ["VCF_BUILD_MISSING", "VCF_SITES_ONLY"])
        self.assertEqual(pointers, (None, None))

    def test_new_functions_and_triggers_exist(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            functions = {
                row[0]
                for row in conn.execute(
                    """
                    SELECT proname
                    FROM pg_proc
                    JOIN pg_namespace ON pg_namespace.oid = pg_proc.pronamespace
                    WHERE nspname = 'wes_wgs'
                    """
                ).fetchall()
            }
            triggers = {
                row[0]
                for row in conn.execute(
                    """
                    SELECT tgname
                    FROM pg_trigger
                    WHERE NOT tgisinternal
                    """
                ).fetchall()
            }
            seal_body = conn.execute(
                """
                SELECT pg_get_functiondef(
                    'wes_wgs.source_extraction_sealed_respects_early_rejection'::regproc
                )
                """
            ).fetchone()[0]
            insert_body = conn.execute(
                """
                SELECT pg_get_functiondef(
                    'wes_wgs.file_level_rejection_matches_extraction'::regproc
                )
                """
            ).fetchone()[0]
            deferred = {
                row[0]: (row[1], row[2])
                for row in conn.execute(
                    """
                    SELECT tgname, tgdeferrable, tginitdeferred
                    FROM pg_trigger
                    WHERE tgname IN (
                        'source_extraction_sealed_rejection_at_commit',
                        'file_level_rejection_sealed_at_commit'
                    )
                    """
                ).fetchall()
            }
        self.assertNotIn("FOR UPDATE", seal_body)
        self.assertIn("FOR UPDATE", insert_body)
        self.assertEqual(
            deferred["source_extraction_sealed_rejection_at_commit"],
            (True, True),
        )
        self.assertEqual(deferred["file_level_rejection_sealed_at_commit"], (True, True))
        for name in (
            "reject_file_level_rejection_update",
            "file_level_rejection_matches_extraction",
            "source_extraction_sealed_respects_early_rejection",
            "source_extraction_sealed_rejection_at_commit",
            "file_level_rejection_sealed_at_commit",
            "reject_evaluation_update",
            "acceptance_finding_matches_file_rejection",
            "evaluation_has_one_rejection_finding",
        ):
            self.assertIn(name, functions)
        for name in (
            "file_level_rejection_immutable",
            "file_level_rejection_matches_extraction",
            "source_extraction_sealed_respects_early_rejection",
            "source_extraction_sealed_rejection_at_commit",
            "file_level_rejection_sealed_at_commit",
            "acceptance_finding_matches_file_rejection",
            "evaluation_has_one_rejection_finding",
            "analysis_acceptance_evaluation_immutable",
            "analysis_acceptance_finding_immutable",
        ):
            self.assertIn(name, triggers)

    def test_publish_order_and_seal_update_do_not_deadlock(self):
        self._race_publish_order(extraction_first=True)
        self._rearm_running(EXTRACTION_B, PROFILE_B)
        self._race_publish_order(extraction_first=False, extraction_id=EXTRACTION_B)

    def test_independent_extraction_updates_do_not_deadlock(self):
        self._race_terminal_updates(seal_holds_row_first=True)
        self._rearm_running(EXTRACTION_B, PROFILE_B)
        self._race_terminal_updates(seal_holds_row_first=False, extraction_id=EXTRACTION_B)

    def test_seal_and_early_rejection_cannot_both_commit(self):
        import psycopg

        self._prepare_running()
        rejection_error, seal_error = self._race_rejection(rejection_commits_first=False)
        self.assertIsNone(rejection_error)
        self.assertIn(
            "a sealed extraction contradicts an early file-level rejection",
            str(seal_error),
        )
        with psycopg.connect(self.schema_url) as conn:
            status = conn.execute(
                "SELECT extraction_status FROM wes_wgs.source_extraction WHERE source_extraction_id = %s",
                (EXTRACTION,),
            ).fetchone()[0]
            count = conn.execute("SELECT count(*) FROM wes_wgs.file_level_rejection").fetchone()[0]
        self.assertEqual(status, "running")
        self.assertEqual(count, 1)

        self._finish_failed(EXTRACTION)
        self._rearm_running(EXTRACTION_B, PROFILE_B)
        rejection_error, seal_error = self._race_rejection(
            rejection_commits_first=True,
            extraction_id=EXTRACTION_B,
            profile=PROFILE_B,
            rejection_id=REJECTION_B,
        )
        self.assertIsNone(seal_error)
        self.assertIn(
            "file-level rejection does not match the sealed extraction",
            str(rejection_error),
        )
        with psycopg.connect(self.schema_url) as conn:
            status = conn.execute(
                "SELECT extraction_status FROM wes_wgs.source_extraction WHERE source_extraction_id = %s",
                (EXTRACTION_B,),
            ).fetchone()[0]
            count = conn.execute(
                "SELECT count(*) FROM wes_wgs.file_level_rejection WHERE extraction_profile_id = %s",
                (PROFILE_B,),
            ).fetchone()[0]
        self.assertEqual(status, "sealed")
        self.assertEqual(count, 0)

    def test_rejection_insert_locks_the_artifact_and_not_the_extraction(self):
        import psycopg
        import threading

        self._prepare_running()
        inserted = threading.Event()
        release = threading.Event()
        errors: list[BaseException] = []

        def hold_rejection() -> None:
            try:
                with psycopg.connect(self.schema_url) as conn:
                    with conn.transaction():
                        _rejection(conn, REJECTION, "VCF_NOT_VCF", "content", "")
                        inserted.set()
                        if not release.wait(15):
                            raise TimeoutError("lock observation did not finish")
            except BaseException as exc:
                errors.append(exc)
                inserted.set()

        thread = threading.Thread(target=hold_rejection)
        thread.start()
        self.assertTrue(inserted.wait(15))
        self.assertEqual(errors, [])
        try:
            with psycopg.connect(self.schema_url) as conn:
                conn.execute("SET lock_timeout = '500ms'")
                with self.assertRaises(psycopg.errors.LockNotAvailable):
                    with conn.transaction():
                        conn.execute(
                            """
                            SELECT source_artifact_id
                            FROM wes_wgs.source_artifact
                            WHERE source_artifact_id = %s
                            FOR UPDATE
                            """,
                            (ARTIFACT,),
                        )
                with conn.transaction():
                    conn.execute(
                        """
                        SELECT source_extraction_id
                        FROM wes_wgs.source_extraction
                        WHERE source_extraction_id = %s
                        FOR UPDATE
                        """,
                        (EXTRACTION,),
                    )
        finally:
            release.set()
            thread.join(15)
        self.assertEqual(errors, [])
        self.assertFalse(thread.is_alive())

    def _prepare_running(self) -> None:
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.transaction():
                _identity(conn)
                _running(conn, EXTRACTION)

    def _finish_failed(self, extraction_id: str) -> None:
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                conn.execute(
                    """
                    UPDATE wes_wgs.source_extraction
                       SET extraction_status = 'failed',
                           finished_at = clock_timestamp()
                     WHERE source_extraction_id = %s
                    """,
                    (extraction_id,),
                )

    def _rearm_running(self, extraction_id: str, profile: str) -> None:
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                _profile_b(conn)
                _running(conn, extraction_id, profile)

    def _race_publish_order(self, extraction_first: bool, extraction_id: str = EXTRACTION) -> None:
        import psycopg
        import threading
        import time

        if extraction_id == EXTRACTION:
            self._prepare_running()
        extraction_ready = threading.Event()
        artifact_ready = threading.Event()
        errors: list[BaseException] = []

        def publish_order() -> None:
            try:
                with psycopg.connect(self.schema_url) as conn:
                    conn.execute("SET deadlock_timeout = '200ms'")
                    conn.execute("SET lock_timeout = '15s'")
                    with conn.transaction():
                        if extraction_first:
                            if not extraction_ready.wait(15):
                                raise TimeoutError("extraction lock was not taken")
                        conn.execute(
                            """
                            SELECT source_artifact_id
                            FROM wes_wgs.source_artifact
                            WHERE source_artifact_id = %s
                            FOR UPDATE
                            """,
                            (ARTIFACT,),
                        )
                        artifact_ready.set()
                        if not extraction_first and not extraction_ready.wait(15):
                            raise TimeoutError("extraction lock was not taken")
                        conn.execute(
                            """
                            SELECT source_extraction_id
                            FROM wes_wgs.source_extraction
                            WHERE source_extraction_id = %s
                            FOR UPDATE
                            """,
                            (extraction_id,),
                        )
            except BaseException as exc:
                errors.append(exc)
                artifact_ready.set()

        def seal_update() -> None:
            try:
                with psycopg.connect(self.schema_url) as conn:
                    conn.execute("SET deadlock_timeout = '200ms'")
                    conn.execute("SET lock_timeout = '15s'")
                    with conn.transaction():
                        if not extraction_first:
                            if not artifact_ready.wait(15):
                                raise TimeoutError("artifact lock was not taken")
                        conn.execute(
                            """
                            SELECT source_extraction_id
                            FROM wes_wgs.source_extraction
                            WHERE source_extraction_id = %s
                            FOR UPDATE
                            """,
                            (extraction_id,),
                        )
                        extraction_ready.set()
                        if extraction_first and not artifact_ready.wait(15):
                            raise TimeoutError("artifact lock was not taken")
                        time.sleep(0.4)
                        _seal(conn, extraction_id)
            except BaseException as exc:
                errors.append(exc)
                extraction_ready.set()

        threads = [threading.Thread(target=publish_order), threading.Thread(target=seal_update)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(20)
        self.assertFalse(any(thread.is_alive() for thread in threads))
        self.assertEqual(errors, [])
        with psycopg.connect(self.schema_url) as conn:
            status = conn.execute(
                "SELECT extraction_status FROM wes_wgs.source_extraction WHERE source_extraction_id = %s",
                (extraction_id,),
            ).fetchone()[0]
        self.assertEqual(status, "sealed")

    def _race_terminal_updates(self, seal_holds_row_first: bool, extraction_id: str = EXTRACTION) -> None:
        import psycopg
        import threading

        if extraction_id == EXTRACTION:
            self._prepare_running()
        holder_ready = threading.Event()
        errors: list[BaseException] = []
        outcomes: list[str] = []

        def finish(status: str, wait_first: bool) -> None:
            try:
                with psycopg.connect(self.schema_url) as conn:
                    conn.execute("SET deadlock_timeout = '200ms'")
                    conn.execute("SET lock_timeout = '15s'")
                    with conn.transaction():
                        if wait_first and not holder_ready.wait(15):
                            raise TimeoutError("row lock was not taken")
                        if not wait_first:
                            conn.execute(
                                """
                                SELECT source_extraction_id
                                FROM wes_wgs.source_extraction
                                WHERE source_extraction_id = %s
                                FOR UPDATE
                                """,
                                (extraction_id,),
                            )
                            holder_ready.set()
                        conn.execute(
                            """
                            UPDATE wes_wgs.source_extraction
                               SET extraction_status = %s,
                                   finished_at = clock_timestamp()
                             WHERE source_extraction_id = %s
                            """,
                            (status, extraction_id),
                        )
                outcomes.append(status)
            except BaseException as exc:
                errors.append(exc)
                holder_ready.set()

        first = "sealed" if seal_holds_row_first else "failed"
        second = "failed" if seal_holds_row_first else "sealed"
        threads = [
            threading.Thread(target=finish, args=(first, False)),
            threading.Thread(target=finish, args=(second, True)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(20)
        self.assertFalse(any(thread.is_alive() for thread in threads))
        self.assertEqual(outcomes, [first])
        self.assertEqual(len(errors), 1)
        self.assertIn("source extraction status can only leave running", str(errors[0]))
        self.assertNotIsInstance(errors[0], psycopg.errors.DeadlockDetected)
        with psycopg.connect(self.schema_url) as conn:
            status = conn.execute(
                "SELECT extraction_status FROM wes_wgs.source_extraction WHERE source_extraction_id = %s",
                (extraction_id,),
            ).fetchone()[0]
        self.assertEqual(status, first)

    def _race_rejection(
        self,
        rejection_commits_first: bool,
        extraction_id: str = EXTRACTION,
        profile: str = PROFILE,
        rejection_id: str = REJECTION,
    ) -> tuple[BaseException | None, BaseException | None]:
        import psycopg
        import threading

        started = threading.Event()
        peer_committed = threading.Event()
        rejection_error: list[BaseException] = []
        seal_error: list[BaseException] = []
        connections = []

        def insert_rejection() -> None:
            try:
                with psycopg.connect(self.schema_url) as conn:
                    connections.append(conn)
                    # Check deferred constraints inside the connection lifetime.
                    with conn.transaction():
                        conn.execute("SET LOCAL deadlock_timeout = '200ms'")
                        if not rejection_commits_first:
                            if not started.wait(15):
                                raise TimeoutError("seal did not start")
                        _rejection(conn, rejection_id, "VCF_NOT_VCF", "content", "", profile=profile)
                        if rejection_commits_first:
                            started.set()
                            if not peer_committed.wait(15):
                                raise TimeoutError("seal did not commit")
            except BaseException as exc:
                rejection_error.append(exc)
                started.set()

        def seal() -> None:
            try:
                with psycopg.connect(self.schema_url) as conn:
                    connections.append(conn)
                    with conn.transaction():
                        conn.execute("SET LOCAL deadlock_timeout = '200ms'")
                        if rejection_commits_first:
                            if not started.wait(15):
                                raise TimeoutError("rejection did not start")
                        _seal(conn, extraction_id)
                        if not rejection_commits_first:
                            started.set()
                            if not peer_committed.wait(15):
                                raise TimeoutError("rejection did not commit")
            except BaseException as exc:
                seal_error.append(exc)
                started.set()

        first = threading.Thread(target=insert_rejection if rejection_commits_first else seal)
        second = threading.Thread(target=seal if rejection_commits_first else insert_rejection)
        first.start()
        second.start()
        self.assertTrue(started.wait(15))
        second.join(20)
        peer_committed.set()
        first.join(20)
        self.assertFalse(first.is_alive() or second.is_alive())
        self.assertEqual(len(connections), 2)
        self.assertTrue(all(conn.closed for conn in connections), "race leaked a connection")
        return (
            rejection_error[0] if rejection_error else None,
            seal_error[0] if seal_error else None,
        )


def _prepare_mismatch_execution(conn) -> None:
    """Seal the shared prepared extraction path used by an ordinary execution.

    The caller has already created the artifact and profile. This adds the
    record-backed extraction ``EXTRACTION`` and a completed single-sample
    execution without going through ``_prepare_source``, which inserts its
    own subject.
    """
    from tests.test_wes_wgs_migration_0002 import ALLELE, RECORD

    conn.execute(
        """
        INSERT INTO wes_wgs.source_extraction (
            source_extraction_id, extraction_profile_id, source_artifact_id, extraction_status
        ) VALUES (%s, %s, %s, 'running')
        """,
        (EXTRACTION, PROFILE, ARTIFACT),
    )
    conn.execute(
        """
        INSERT INTO wes_wgs.source_record (
            source_record_id, source_artifact_id, source_extraction_id, line_number,
            retention, chrom, pos_text, ref_text, alt_text, retained_line
        ) VALUES (%s, %s, %s, 1, 'parsed', 'chr1', '100', 'A', 'G', 'chr1 100 . A G')
        """,
        (RECORD, ARTIFACT, EXTRACTION),
    )
    conn.execute(
        """
        INSERT INTO wes_wgs.source_allele (
            source_allele_id, source_record_id, alt_index, alt_token
        ) VALUES (%s, %s, 1, 'G')
        """,
        (ALLELE, RECORD),
    )
    _seal(conn, EXTRACTION)
    _execution(conn, ANALYSIS_A, EXEC_A, VALIDATION_A, complete_validation=False)
