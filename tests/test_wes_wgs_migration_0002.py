"""Migration 0002 on a disposable PostgreSQL database.

The admin connection is TEST_DATABASE_URL. These tests create
``genomiq_wes_wgs_m0002`` from that connection. They refuse port 5432 and
refuse a database named postgres.
"""

from __future__ import annotations

import hashlib
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlparse, urlunparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from tests.postgres_isolation import database_identity, test_database_url
from wes_wgs_schema.migrate import MigrationError, upgrade

SCHEMA_DATABASE = "genomiq_wes_wgs_m0002"
FOUNDATION = "0001_wes_wgs_foundation"
SCOPE = "0002_reference_validation_and_analysis_scope"
SQL_DIR = ROOT / "src" / "wes_wgs_schema" / "sql"
BASES = "ab" * 32

SUBJECT = "00000000-0000-4000-8000-000000000601"
ANALYSIS_A = "00000000-0000-4000-8000-000000000602"
ANALYSIS_B = "00000000-0000-4000-8000-000000000603"
ARTIFACT = "00000000-0000-4000-8000-000000000604"
ARTIFACT_B = "00000000-0000-4000-8000-000000000605"
PROFILE = "00000000-0000-4000-8000-000000000606"
EXTRACTION = "00000000-0000-4000-8000-000000000607"
EXTRACTION_B = "00000000-0000-4000-8000-000000000608"
RECORD = "00000000-0000-4000-8000-000000000609"
ALLELE = "00000000-0000-4000-8000-00000000060a"
REFERENCE = "00000000-0000-4000-8000-00000000060b"
EXEC_A = "00000000-0000-4000-8000-00000000060c"
EXEC_B = "00000000-0000-4000-8000-00000000060d"
VALIDATION_A = "00000000-0000-4000-8000-00000000060e"
VALIDATION_B = "00000000-0000-4000-8000-00000000060f"
VARIANT = "00000000-0000-4000-8000-000000000610"
LINK_A = "00000000-0000-4000-8000-000000000611"
LINK_B = "00000000-0000-4000-8000-000000000612"
LINK_FAIL_1 = "00000000-0000-4000-8000-000000000613"
LINK_FAIL_2 = "00000000-0000-4000-8000-000000000614"
OBSERVATION = "00000000-0000-4000-8000-000000000615"
OBSERVATION_B = "00000000-0000-4000-8000-000000000616"
EVAL_A = "00000000-0000-4000-8000-000000000617"
EVAL_B = "00000000-0000-4000-8000-000000000618"
CHECKSUM = "c" * 64


def _replace_database(url: str, database: str) -> str:
    parsed = urlparse(url)
    return urlunparse(parsed._replace(path="/" + database))


def _recreate_database(admin_url: str, name: str) -> None:
    import psycopg

    host, port, database = database_identity(admin_url)
    if port == "5432":
        raise AssertionError("refusing migration tests on port 5432")
    if database == "postgres" or name == "postgres":
        raise AssertionError("refusing the database named postgres")
    if database == name:
        raise AssertionError("refusing to drop the admin database")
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


class Migration0002Test(unittest.TestCase):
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
        cls.identity = (host, port, database)

    def setUp(self):
        _recreate_database(self.admin_url, SCHEMA_DATABASE)

    def test_fresh_database_applies_0001_then_0002(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            applied = upgrade(conn, target=SCOPE)
            recorded = _checksums(conn)
        self.assertEqual(applied, [FOUNDATION, SCOPE])
        foundation = (SQL_DIR / f"{FOUNDATION}.sql").read_bytes()
        self.assertEqual(recorded[FOUNDATION], hashlib.sha256(foundation).hexdigest())
        self.assertEqual(recorded[SCOPE], hashlib.sha256((SQL_DIR / f"{SCOPE}.sql").read_bytes()).hexdigest())

    def test_precondition_fails_when_a_source_record_exists(self):
        self._expect_precondition("source_record is not empty", _insert_source_record)

    def test_precondition_fails_when_a_normalization_link_exists(self):
        self._expect_precondition("normalization_link is not empty", _insert_0001_success)

    def test_precondition_fails_when_an_observation_exists(self):
        self._expect_precondition("observation is not empty", _insert_0001_observation)

    def test_precondition_fails_when_a_normalized_variant_exists(self):
        self._expect_precondition("normalized_variant is not empty", _insert_0001_success)

    def test_precondition_fails_when_file_outcome_is_set(self):
        self._expect_precondition("analysis.file_outcome is not null", _set_file_outcome)

    def test_failed_migration_leaves_no_partial_schema_or_checksum(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn, target=FOUNDATION)
            _insert_source_record(conn)
            with self.assertRaises(Exception) as caught:
                upgrade(conn)
            self.assertIn("migration 0002 precondition failed", str(caught.exception))
            recorded = _checksums(conn)
            tables = _tables(conn)
            with conn.cursor() as cur:
                cur.execute("SELECT count(*) FROM wes_wgs.source_record")
                remaining = cur.fetchone()[0]
        self.assertNotIn(SCOPE, recorded)
        self.assertIn(FOUNDATION, recorded)
        self.assertNotIn("parser_execution", tables)
        self.assertNotIn("source_extraction", tables)
        self.assertEqual(remaining, 1)

    def test_rebuilding_empty_allows_a_clean_retry(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn, target=FOUNDATION)
            _insert_source_record(conn)
            with self.assertRaises(Exception):
                upgrade(conn)
        _recreate_database(self.admin_url, SCHEMA_DATABASE)
        with psycopg.connect(self.schema_url) as conn:
            applied = upgrade(conn, target=SCOPE)
            self.assertEqual(applied, [FOUNDATION, SCOPE])
            self.assertIn(SCOPE, _checksums(conn))

    def test_reapplying_the_same_checksum_is_safe(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            first = upgrade(conn, target=SCOPE)
            second = upgrade(conn, target=SCOPE)
        self.assertEqual(first, [FOUNDATION, SCOPE])
        self.assertEqual(second, [])

    def test_changed_migration_content_is_rejected(self):
        import psycopg

        with tempfile.TemporaryDirectory() as directory:
            copied = Path(directory)
            for path in SQL_DIR.glob("*.sql"):
                shutil.copy(path, copied / path.name)
            with psycopg.connect(self.schema_url) as conn:
                upgrade(conn, directory=copied)
                target = copied / f"{SCOPE}.sql"
                target.write_text(target.read_text(encoding="utf-8") + "\n-- changed\n", encoding="utf-8")
                with self.assertRaises(MigrationError) as caught:
                    upgrade(conn, directory=copied)
        self.assertIn("does not match the file on disk", str(caught.exception))

    def test_malformed_germline_is_accepted_and_invalid_values_are_rejected(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.transaction():
                with conn.cursor() as cur:
                    cur.execute("INSERT INTO wes_wgs.subject (subject_id) VALUES (%s)", (SUBJECT,))
                    cur.execute(
                        """
                        INSERT INTO wes_wgs.analysis (
                            analysis_id, subject_id, contract_version, germline_assertion
                        ) VALUES (%s, %s, '1.9', 'malformed')
                        """,
                        (ANALYSIS_A, SUBJECT),
                    )
            with self.assertRaises(psycopg.Error):
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            INSERT INTO wes_wgs.analysis (
                                analysis_id, subject_id, contract_version, germline_assertion
                            ) VALUES (%s, %s, '1.9', 'nope')
                            """,
                            (ANALYSIS_B, SUBJECT),
                        )
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT germline_assertion FROM wes_wgs.analysis WHERE analysis_id = %s",
                    (ANALYSIS_A,),
                )
                self.assertEqual(cur.fetchone()[0], "malformed")

    def test_old_success_index_is_absent_and_the_analysis_scoped_index_enforces_success(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT c.relname
                    FROM pg_class AS c
                    JOIN pg_namespace AS n ON n.oid = c.relnamespace
                    WHERE n.nspname = 'wes_wgs'
                      AND c.relname = 'wes_wgs_normalization_one_current_success_idx'
                    """
                )
                self.assertIsNone(cur.fetchone())
                cur.execute(
                    """
                    SELECT pg_get_indexdef(c.oid)
                    FROM pg_class AS c
                    JOIN pg_namespace AS n ON n.oid = c.relnamespace
                    WHERE n.nspname = 'wes_wgs'
                      AND c.relname = 'wes_wgs_normalization_one_current_success_per_analysis_idx'
                    """
                )
                indexdef = cur.fetchone()[0]
            _prepare_source(conn)
            _execution(conn, ANALYSIS_A, EXEC_A, VALIDATION_A)
            _success_link(conn, ANALYSIS_A, EXEC_A, VALIDATION_A, LINK_A, EVAL_A)
            with self.assertRaises(psycopg.errors.UniqueViolation):
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            INSERT INTO wes_wgs.normalization_link (
                                normalization_link_id, source_allele_id, normalized_variant_id,
                                reference_build, method_name, method_version, normalization_status,
                                analysis_id, parser_execution_id, reference_validation_id
                            ) VALUES (
                                %s, %s, %s, 'GRCh37', 'other-method', '1', 'SUCCEEDED',
                                %s, %s, %s
                            )
                            """,
                            (LINK_B, ALLELE, VARIANT, ANALYSIS_A, EXEC_A, VALIDATION_A),
                        )
        self.assertIn("analysis_id", indexdef)
        self.assertIn("source_allele_id", indexdef)
        self.assertIn("SUCCEEDED", indexdef)

    def test_method_unique_is_absent_and_failed_attempts_can_share_a_method_version(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT pg_get_constraintdef(oid)
                    FROM pg_constraint
                    WHERE conrelid = 'wes_wgs.normalization_link'::regclass
                      AND contype = 'u'
                    """
                )
                definitions = [row[0] for row in cur.fetchall()]
            _prepare_source(conn)
            _execution(conn, ANALYSIS_A, EXEC_A, VALIDATION_A, complete_validation=False)
            with conn.transaction():
                with conn.cursor() as cur:
                    for link_id, request_id in ((LINK_FAIL_1, "req-1"), (LINK_FAIL_2, "req-2")):
                        cur.execute(
                            """
                            INSERT INTO wes_wgs.normalization_link (
                                normalization_link_id, source_allele_id, method_name, method_version,
                                normalization_status, analysis_id, parser_execution_id
                            ) VALUES (%s, %s, 'same-method', '1', 'FAILED', %s, %s)
                            """,
                            (link_id, ALLELE, ANALYSIS_A, EXEC_A),
                        )
                        cur.execute(
                            """
                            INSERT INTO wes_wgs.normalization_request (
                                analysis_id, normalization_request_id, payload_sha256, normalization_link_id
                            ) VALUES (%s, %s, %s, %s)
                            """,
                            (ANALYSIS_A, request_id, CHECKSUM, link_id),
                        )
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT count(*)
                    FROM wes_wgs.normalization_link
                    WHERE method_name = 'same-method' AND method_version = '1'
                    """
                )
                self.assertEqual(cur.fetchone()[0], 2)
        self.assertFalse(any("method_name" in item for item in definitions))

    def test_separate_analyses_can_each_have_a_current_success(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _prepare_source(conn, second_analysis=True)
            _execution(conn, ANALYSIS_A, EXEC_A, VALIDATION_A)
            _execution(conn, ANALYSIS_B, EXEC_B, VALIDATION_B)
            _success_link(conn, ANALYSIS_A, EXEC_A, VALIDATION_A, LINK_A, EVAL_A)
            _success_link(conn, ANALYSIS_B, EXEC_B, VALIDATION_B, LINK_B, EVAL_B)
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT count(*)
                    FROM wes_wgs.normalization_link
                    WHERE source_allele_id = %s AND normalization_status = 'SUCCEEDED'
                    """,
                    (ALLELE,),
                )
                self.assertEqual(cur.fetchone()[0], 2)

    def test_one_analysis_cannot_have_two_current_successes_for_one_allele(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _prepare_source(conn)
            _execution(conn, ANALYSIS_A, EXEC_A, VALIDATION_A)
            _success_link(conn, ANALYSIS_A, EXEC_A, VALIDATION_A, LINK_A, EVAL_A)
            with self.assertRaises(psycopg.errors.UniqueViolation):
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            INSERT INTO wes_wgs.normalization_link (
                                normalization_link_id, source_allele_id, normalized_variant_id,
                                reference_build, method_name, method_version, normalization_status,
                                analysis_id, parser_execution_id, reference_validation_id
                            ) VALUES (
                                %s, %s, %s, 'GRCh37', 'same-method', '1', 'SUCCEEDED',
                                %s, %s, %s
                            )
                            """,
                            (LINK_B, ALLELE, VARIANT, ANALYSIS_A, EXEC_A, VALIDATION_A),
                        )

    def test_observation_is_immutable_and_remains_after_supersession(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _prepare_source(conn)
            _execution(conn, ANALYSIS_A, EXEC_A, VALIDATION_A)
            _success_link(conn, ANALYSIS_A, EXEC_A, VALIDATION_A, LINK_A, EVAL_A, observation_id=OBSERVATION)
            with self.assertRaises(psycopg.Error) as caught:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            "UPDATE wes_wgs.observation SET source_allele_id = source_allele_id WHERE observation_id = %s",
                            (OBSERVATION,),
                        )
            self.assertIn("observation is immutable", str(caught.exception))
            with conn.transaction():
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE wes_wgs.normalization_link
                           SET normalization_status = 'SUPERSEDED'
                         WHERE normalization_link_id = %s
                        """,
                        (LINK_A,),
                    )
                    cur.execute(
                        """
                        INSERT INTO wes_wgs.normalization_link (
                            normalization_link_id, source_allele_id, normalized_variant_id,
                            reference_build, method_name, method_version, normalization_status,
                            analysis_id, parser_execution_id, reference_validation_id
                        ) VALUES (
                            %s, %s, %s, 'GRCh37', 'same-method', '2', 'SUCCEEDED',
                            %s, %s, %s
                        )
                        """,
                        (LINK_B, ALLELE, VARIANT, ANALYSIS_A, EXEC_A, VALIDATION_A),
                    )
                    cur.execute(
                        """
                        INSERT INTO wes_wgs.observation (
                            observation_id, analysis_id, source_allele_id, normalized_variant_id,
                            normalization_link_id, parser_execution_id
                        ) VALUES (%s, %s, %s, %s, %s, %s)
                        """,
                        (OBSERVATION_B, ANALYSIS_A, ALLELE, VARIANT, LINK_B, EXEC_A),
                    )
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT link.normalization_status
                    FROM wes_wgs.observation AS observation
                    JOIN wes_wgs.normalization_link AS link
                      ON link.normalization_link_id = observation.normalization_link_id
                    WHERE observation.observation_id = %s
                    """,
                    (OBSERVATION,),
                )
                self.assertEqual(cur.fetchone()[0], "SUPERSEDED")

    def test_cross_analysis_and_cross_execution_links_are_rejected(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _prepare_source(conn, second_analysis=True)
            _execution(conn, ANALYSIS_A, EXEC_A, VALIDATION_A)
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            INSERT INTO wes_wgs.normalization_link (
                                normalization_link_id, source_allele_id, method_name, method_version,
                                normalization_status, analysis_id, parser_execution_id
                            ) VALUES (%s, %s, 'same-method', '1', 'FAILED', %s, %s)
                            """,
                            (LINK_FAIL_1, ALLELE, ANALYSIS_B, EXEC_A),
                        )

    def test_analysis_pointers_reject_incompatible_ownership(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _prepare_source(conn, second_analysis=True)
            _execution(conn, ANALYSIS_A, EXEC_A, VALIDATION_A)
            _artifact(conn, ARTIFACT_B, "d" * 64)
            _profile_and_extraction(conn, ARTIFACT_B, EXTRACTION_B)
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            UPDATE wes_wgs.analysis
                               SET latest_parser_execution_id = %s
                             WHERE analysis_id = %s
                            """,
                            (EXEC_A, ANALYSIS_B),
                        )
            with self.assertRaises(psycopg.Error) as caught:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            UPDATE wes_wgs.analysis
                               SET selected_source_extraction_id = %s
                             WHERE analysis_id = %s
                            """,
                            (EXTRACTION_B, ANALYSIS_A),
                        )
            self.assertIn("selected extraction", str(caught.exception))
            _success_link(conn, ANALYSIS_A, EXEC_A, VALIDATION_A, LINK_A, EVAL_A)
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            UPDATE wes_wgs.analysis
                               SET current_evaluation_id = %s,
                                   file_outcome = 'ACCEPTED'
                             WHERE analysis_id = %s
                            """,
                            (EVAL_A, ANALYSIS_B),
                        )

    def _expect_precondition(self, phrase: str, prepare) -> None:
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn, target=FOUNDATION)
            prepare(conn)
            with self.assertRaises(Exception) as caught:
                upgrade(conn)
            self.assertIn("migration 0002 precondition failed", str(caught.exception))
            self.assertIn(phrase, str(caught.exception))
            self.assertNotIn(SCOPE, _checksums(conn))


def _checksums(conn) -> dict[str, str]:
    with conn.cursor() as cur:
        cur.execute("SELECT version, checksum FROM wes_wgs.schema_migration")
        return {version: checksum for version, checksum in cur.fetchall()}


def _tables(conn) -> set[str]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'wes_wgs' AND table_type = 'BASE TABLE'
            """
        )
        return {row[0] for row in cur.fetchall()}


def _subject(conn, second_analysis: bool = False) -> None:
    with conn.cursor() as cur:
        cur.execute("INSERT INTO wes_wgs.subject (subject_id) VALUES (%s)", (SUBJECT,))
        cur.execute(
            """
            INSERT INTO wes_wgs.analysis (
                analysis_id, subject_id, contract_version, germline_assertion
            ) VALUES (%s, %s, '1.9', 'true')
            """,
            (ANALYSIS_A, SUBJECT),
        )
        if second_analysis:
            cur.execute(
                """
                INSERT INTO wes_wgs.analysis (
                    analysis_id, subject_id, contract_version, germline_assertion
                ) VALUES (%s, %s, '1.9', 'true')
                """,
                (ANALYSIS_B, SUBJECT),
            )


def _artifact(conn, artifact_id: str, checksum: str) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO wes_wgs.source_artifact (
                source_artifact_id, content_sha256, byte_size, vcf_version,
                declared_build, ingestion_profile_version
            ) VALUES (%s, %s, 100, '4.2', 'GRCh37', '1.9')
            """,
            (artifact_id, checksum),
        )


def _insert_source_record(conn) -> None:
    with conn.transaction():
        _subject(conn)
        _artifact(conn, ARTIFACT, CHECKSUM)
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO wes_wgs.source_record (
                    source_record_id, source_artifact_id, line_number, retention,
                    chrom, pos_text, ref_text, alt_text, retained_line,
                    record_state, gt_key_disposition, genotype_state, genotype_text
                ) VALUES (
                    %s, %s, 1, 'parsed', 'chr1', '100', 'A', 'G', 'chr1 100 . A G',
                    'USABLE', 'single', 'PRESENT', '0/1'
                )
                """,
                (RECORD, ARTIFACT),
            )


def _insert_0001_success(conn) -> None:
    with conn.transaction():
        _subject(conn)
        _artifact(conn, ARTIFACT, CHECKSUM)
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO wes_wgs.analysis_source (analysis_id, source_artifact_id)
                VALUES (%s, %s)
                """,
                (ANALYSIS_A, ARTIFACT),
            )
            cur.execute(
                """
                INSERT INTO wes_wgs.source_record (
                    source_record_id, source_artifact_id, line_number, retention,
                    chrom, pos_text, ref_text, alt_text, retained_line,
                    record_state, gt_key_disposition, genotype_state, genotype_text
                ) VALUES (
                    %s, %s, 1, 'parsed', 'chr1', '100', 'A', 'G', 'chr1 100 . A G',
                    'USABLE', 'single', 'PRESENT', '0/1'
                )
                """,
                (RECORD, ARTIFACT),
            )
            cur.execute(
                """
                INSERT INTO wes_wgs.source_allele (
                    source_allele_id, source_record_id, alt_index, alt_token, allele_state
                ) VALUES (%s, %s, 1, 'G', 'USABLE')
                """,
                (ALLELE, RECORD),
            )
            cur.execute(
                """
                INSERT INTO wes_wgs.normalized_variant (
                    normalized_variant_id, reference_build, contig, position, ref_allele, alt_allele
                ) VALUES (%s, 'GRCh37', 'chr1', 100, 'A', 'G')
                """,
                (VARIANT,),
            )
            cur.execute(
                """
                INSERT INTO wes_wgs.normalization_link (
                    normalization_link_id, source_allele_id, normalized_variant_id, reference_build,
                    method_name, method_version, normalization_status
                ) VALUES (%s, %s, %s, 'GRCh37', 'not-a-normalizer', '0', 'SUCCEEDED')
                """,
                (LINK_A, ALLELE, VARIANT),
            )


def _insert_0001_observation(conn) -> None:
    _insert_0001_success(conn)
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO wes_wgs.observation (
                    observation_id, analysis_id, source_allele_id,
                    normalized_variant_id, normalization_link_id
                ) VALUES (%s, %s, %s, %s, %s)
                """,
                (OBSERVATION, ANALYSIS_A, ALLELE, VARIANT, LINK_A),
            )


def _set_file_outcome(conn) -> None:
    with conn.transaction():
        _subject(conn)
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE wes_wgs.analysis SET file_outcome = 'BLOCKED' WHERE analysis_id = %s",
                (ANALYSIS_A,),
            )


def _prepare_source(conn, second_analysis: bool = False) -> None:
    with conn.transaction():
        _subject(conn, second_analysis=second_analysis)
        _artifact(conn, ARTIFACT, CHECKSUM)
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO wes_wgs.analysis_source (analysis_id, source_artifact_id)
                VALUES (%s, %s)
                """,
                (ANALYSIS_A, ARTIFACT),
            )
            if second_analysis:
                cur.execute(
                    """
                    INSERT INTO wes_wgs.analysis_source (analysis_id, source_artifact_id)
                    VALUES (%s, %s)
                    """,
                    (ANALYSIS_B, ARTIFACT),
                )
        _profile_and_extraction(conn, ARTIFACT, EXTRACTION)
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO wes_wgs.source_record (
                    source_record_id, source_artifact_id, source_extraction_id, line_number,
                    retention, chrom, pos_text, ref_text, alt_text, retained_line
                ) VALUES (%s, %s, %s, 1, 'parsed', 'chr1', '100', 'A', 'G', 'chr1 100 . A G')
                """,
                (RECORD, ARTIFACT, EXTRACTION),
            )
            cur.execute(
                """
                INSERT INTO wes_wgs.source_allele (
                    source_allele_id, source_record_id, alt_index, alt_token
                ) VALUES (%s, %s, 1, 'G')
                """,
                (ALLELE, RECORD),
            )
            cur.execute(
                """
                UPDATE wes_wgs.source_extraction
                   SET extraction_status = 'sealed', finished_at = clock_timestamp()
                 WHERE source_extraction_id = %s
                """,
                (EXTRACTION,),
            )
            cur.execute(
                """
                UPDATE wes_wgs.analysis
                   SET selected_source_extraction_id = %s
                 WHERE analysis_id IN (%s, %s)
                """,
                (EXTRACTION, ANALYSIS_A, ANALYSIS_B),
            )
            text, digest = _manifest()
            cur.execute(
                """
                INSERT INTO wes_wgs.reference_sequence (
                    reference_sequence_id, assembly, dataset_name, dataset_version,
                    contig_count, manifest_text, content_sha256
                ) VALUES (%s, 'GRCh37', 'test', '1', 1, %s, %s)
                """,
                (REFERENCE, text, digest),
            )
            cur.execute(
                """
                INSERT INTO wes_wgs.reference_contig (
                    reference_sequence_id, contig_name, contig_length, mitochondrial,
                    sequence_sha256, alias_count
                ) VALUES (%s, 'chr1', 1000, false, %s, 0)
                """,
                (REFERENCE, BASES),
            )


def _profile_and_extraction(conn, artifact_id: str, extraction_id: str) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO wes_wgs.extraction_profile (
                extraction_profile_id, extractor_implementation, extractor_version,
                extraction_contract_id, extraction_contract_version, configuration_sha256
            ) VALUES (%s, 'wes_wgs_extract', '1', 'genomiq-wes-wgs-vcf-input', '1.9', %s)
            ON CONFLICT DO NOTHING
            """,
            (PROFILE, "e" * 64),
        )
        cur.execute(
            """
            INSERT INTO wes_wgs.source_extraction (
                source_extraction_id, extraction_profile_id, source_artifact_id, extraction_status
            ) VALUES (%s, %s, %s, 'running')
            """,
            (extraction_id, PROFILE, artifact_id),
        )


def _execution(conn, analysis_id: str, execution_id: str, validation_id: str, complete_validation: bool = True) -> None:
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO wes_wgs.parser_execution (
                    parser_execution_id, analysis_id, source_artifact_id, source_extraction_id,
                    parser_implementation, parser_version, parser_profile, contract_id, contract_version,
                    ingestion_profile_version, content_sha256, byte_size, header_shape, build_result,
                    execution_status, stream_finished
                ) VALUES (
                    %s, %s, %s, %s, 'wes_wgs_ingest', '1', 'wes_wgs_ingest/1',
                    'genomiq-wes-wgs-vcf-input', '1.9', '1.9', %s, 100,
                    'single_sample', 'confirmed', 'running', false
                )
                """,
                (execution_id, analysis_id, ARTIFACT, EXTRACTION, CHECKSUM),
            )
            cur.execute(
                """
                INSERT INTO wes_wgs.parser_record_interpretation (
                    parser_execution_id, source_record_id, analysis_id, source_artifact_id,
                    source_extraction_id, structural_disposition, record_state, gt_key_disposition,
                    genotype_state, genotype_text, blocking_svtype
                ) VALUES (
                    %s, %s, %s, %s, %s, 'parsed', 'USABLE', 'single', 'PRESENT', '0/1', false
                )
                """,
                (execution_id, RECORD, analysis_id, ARTIFACT, EXTRACTION),
            )
            cur.execute(
                """
                INSERT INTO wes_wgs.parser_allele_interpretation (
                    parser_execution_id, source_allele_id, source_record_id, analysis_id,
                    source_artifact_id, source_extraction_id, allele_state, primary_class
                ) VALUES (%s, %s, %s, %s, %s, %s, 'USABLE', 'snv')
                """,
                (execution_id, ALLELE, RECORD, analysis_id, ARTIFACT, EXTRACTION),
            )
            if complete_validation:
                cur.execute(
                    """
                    INSERT INTO wes_wgs.reference_validation (
                        reference_validation_id, parser_execution_id, analysis_id, source_artifact_id,
                        reference_sequence_id, execution_status, comparison_profile, software_version
                    ) VALUES (%s, %s, %s, %s, %s, 'running', 'genomiq-ref-compare/1.8', '1')
                    """,
                    (validation_id, execution_id, analysis_id, ARTIFACT, REFERENCE),
                )
                cur.execute(
                    """
                    INSERT INTO wes_wgs.reference_validation_record (
                        reference_validation_id, source_record_id, result, mitochondrial
                    ) VALUES (%s, %s, 'passed', false)
                    """,
                    (validation_id, RECORD),
                )
                cur.execute(
                    """
                    INSERT INTO wes_wgs.reference_validation_allele (
                        reference_validation_id, source_allele_id, result
                    ) VALUES (%s, %s, 'passed')
                    """,
                    (validation_id, ALLELE),
                )
                cur.execute(
                    """
                    UPDATE wes_wgs.reference_validation
                       SET execution_status = 'completed'
                     WHERE reference_validation_id = %s
                    """,
                    (validation_id,),
                )
            cur.execute(
                """
                UPDATE wes_wgs.parser_execution
                   SET execution_status = 'completed',
                       stream_finished = true,
                       completed_at = clock_timestamp()
                 WHERE parser_execution_id = %s
                """,
                (execution_id,),
            )


def _success_link(conn, analysis_id, execution_id, validation_id, link_id, evaluation_id, observation_id=None) -> None:
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO wes_wgs.normalized_variant (
                    normalized_variant_id, reference_build, contig, position, ref_allele, alt_allele
                ) VALUES (%s, 'GRCh37', 'chr1', 100, 'A', 'G')
                ON CONFLICT DO NOTHING
                """,
                (VARIANT,),
            )
            cur.execute(
                """
                INSERT INTO wes_wgs.normalization_link (
                    normalization_link_id, source_allele_id, normalized_variant_id, reference_build,
                    method_name, method_version, normalization_status, analysis_id,
                    parser_execution_id, reference_validation_id
                ) VALUES (
                    %s, %s, %s, 'GRCh37', 'same-method', '1', 'SUCCEEDED', %s, %s, %s
                )
                """,
                (link_id, ALLELE, VARIANT, analysis_id, execution_id, validation_id),
            )
            if observation_id is not None:
                cur.execute(
                    """
                    INSERT INTO wes_wgs.observation (
                        observation_id, analysis_id, source_allele_id, normalized_variant_id,
                        normalization_link_id, parser_execution_id
                    ) VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (observation_id, analysis_id, ALLELE, VARIANT, link_id, execution_id),
                )
            cur.execute(
                """
                INSERT INTO wes_wgs.analysis_acceptance_evaluation (
                    analysis_acceptance_evaluation_id, analysis_id, parser_execution_id,
                    source_artifact_id, reference_validation_id, decision, contract_id, contract_version
                ) VALUES (
                    %s, %s, %s, %s, %s, 'ACCEPTED', 'genomiq-wes-wgs-vcf-input', '1.9'
                )
                """,
                (evaluation_id, analysis_id, execution_id, ARTIFACT, validation_id),
            )
            cur.execute(
                """
                UPDATE wes_wgs.analysis
                   SET selected_source_extraction_id = %s
                 WHERE analysis_id = %s AND selected_source_extraction_id IS NULL
                """,
                (EXTRACTION, analysis_id),
            )
            cur.execute(
                """
                UPDATE wes_wgs.analysis
                   SET current_evaluation_id = %s, file_outcome = 'ACCEPTED'
                 WHERE analysis_id = %s
                """,
                (evaluation_id, analysis_id),
            )


if __name__ == "__main__":
    unittest.main()
