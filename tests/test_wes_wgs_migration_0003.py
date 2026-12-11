"""Migration 0003 on a disposable PostgreSQL database.

The admin connection is TEST_DATABASE_URL. These tests create
``genomiq_wes_wgs_m0003`` from that connection. They refuse port 5432 and
refuse a database named postgres. Migration 0002 is applied unchanged.
"""

from __future__ import annotations

import hashlib
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from tests.postgres_isolation import database_identity, test_database_url
from tests.test_wes_wgs_migration_0002 import (
    ALLELE,
    ANALYSIS_A,
    ANALYSIS_B,
    ARTIFACT,
    EVAL_A,
    EVAL_B,
    EXEC_A,
    EXEC_B,
    FOUNDATION,
    LINK_A,
    LINK_B,
    SCOPE,
    SQL_DIR,
    VALIDATION_A,
    VALIDATION_B,
    VARIANT,
    _checksums,
    _execution,
    _prepare_source,
    _recreate_database,
    _replace_database,
)
from wes_wgs_schema.migrate import upgrade

SCHEMA_DATABASE = "genomiq_wes_wgs_m0003"
ADOPTION = "0003_normalization_before_adoption"


class Migration0003Test(unittest.TestCase):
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

    def test_upgrade_from_0002_keeps_its_checksum_and_commits_null_outcome_success(self):
        import psycopg

        file_checksum = hashlib.sha256((SQL_DIR / f"{SCOPE}.sql").read_bytes()).hexdigest()
        with psycopg.connect(self.schema_url) as conn:
            applied = upgrade(conn, target=SCOPE)
            recorded = _checksums(conn)
            self.assertEqual(applied, [FOUNDATION, SCOPE])
            self.assertEqual(recorded[SCOPE], file_checksum)
            conn.rollback()
            with self.assertRaises(psycopg.errors.RaiseException) as caught:
                with conn.transaction():
                    _prepare_source(conn)
                    _execution(conn, ANALYSIS_A, EXEC_A, VALIDATION_A)
                    _succeeded_without_adoption(conn)
            self.assertIn("file_outcome is null", str(caught.exception))

        with psycopg.connect(self.schema_url) as conn:
            applied = upgrade(conn, target=ADOPTION)
            recorded = _checksums(conn)
            self.assertEqual(applied, [ADOPTION])
            self.assertEqual(recorded[SCOPE], file_checksum)
            self.assertNotEqual(recorded[ADOPTION], file_checksum)
            self.assertEqual(upgrade(conn, target=ADOPTION), [])
            conn.rollback()
            with conn.transaction():
                _prepare_source(conn, second_analysis=True)
                _execution(conn, ANALYSIS_A, EXEC_A, VALIDATION_A)
                _execution(conn, ANALYSIS_B, EXEC_B, VALIDATION_B)
                _succeeded_without_adoption(conn)

        with psycopg.connect(self.schema_url) as fresh:
            with fresh.cursor() as cur:
                cur.execute(
                    """
                    SELECT link.normalization_status, analysis.current_evaluation_id, analysis.file_outcome
                    FROM wes_wgs.normalization_link AS link
                    JOIN wes_wgs.analysis AS analysis
                      ON analysis.analysis_id = link.analysis_id
                    WHERE link.normalization_link_id = %s
                    """,
                    (LINK_A,),
                )
                stored = cur.fetchone()
        self.assertEqual(stored, ("SUCCEEDED", None, None))

        with psycopg.connect(self.schema_url) as conn:
            with self.assertRaises(psycopg.errors.RaiseException) as caught:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            UPDATE wes_wgs.analysis
                               SET file_outcome = 'BLOCKED'
                             WHERE analysis_id = %s
                            """,
                            (ANALYSIS_A,),
                        )
            self.assertIn("file_outcome requires a current evaluation", str(caught.exception))
            conn.rollback()
            with self.assertRaises(psycopg.errors.RaiseException) as caught:
                with conn.transaction():
                    _clinical(conn, ANALYSIS_B, EXEC_B, VALIDATION_B, EVAL_A, "ACCEPTED", None)
            self.assertIn("ACCEPTED requires a SUCCEEDED link of the cited execution", str(caught.exception))
            conn.rollback()
            with self.assertRaises(psycopg.errors.RaiseException) as caught:
                with conn.transaction():
                    _clinical(conn, ANALYSIS_B, EXEC_B, VALIDATION_B, EVAL_B, "BLOCKED", LINK_B)
            self.assertIn("BLOCKED", str(caught.exception))
            conn.rollback()
            with self.assertRaises(psycopg.errors.RaiseException) as caught:
                with conn.transaction():
                    _clinical(conn, ANALYSIS_B, EXEC_B, VALIDATION_B, EVAL_B, "REJECTED", LINK_B)
            self.assertIn("REJECTED", str(caught.exception))
            conn.rollback()


def _succeeded_without_adoption(conn) -> None:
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
            (LINK_A, ALLELE, VARIANT, ANALYSIS_A, EXEC_A, VALIDATION_A),
        )
        cur.execute(
            """
            UPDATE wes_wgs.analysis
               SET latest_parser_execution_id = %s
             WHERE analysis_id = %s
            """,
            (EXEC_A, ANALYSIS_A),
        )


def _clinical(conn, analysis_id, execution_id, validation_id, evaluation_id, decision, link_id) -> None:
    with conn.cursor() as cur:
        if link_id is not None:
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
        cur.execute(
            """
            INSERT INTO wes_wgs.analysis_acceptance_evaluation (
                analysis_acceptance_evaluation_id, analysis_id, parser_execution_id,
                source_artifact_id, reference_validation_id, decision, contract_id, contract_version
            ) VALUES (
                %s, %s, %s, %s, %s, %s, 'genomiq-wes-wgs-vcf-input', '1.9'
            )
            """,
            (evaluation_id, analysis_id, execution_id, ARTIFACT, validation_id, decision),
        )
        cur.execute(
            """
            UPDATE wes_wgs.analysis
               SET current_evaluation_id = %s, file_outcome = %s
             WHERE analysis_id = %s
            """,
            (evaluation_id, decision, analysis_id),
        )


if __name__ == "__main__":
    unittest.main()
