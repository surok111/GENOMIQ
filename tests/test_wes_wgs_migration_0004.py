"""Migration 0004 on a disposable PostgreSQL database.

The admin connection is TEST_DATABASE_URL. These tests create
``genomiq_wes_wgs_m0004`` from that connection. They refuse port 5432 and
refuse a database named postgres. Migrations 0001 through 0003 are applied
unchanged. The head, including 0004, rejects UPDATE and DELETE of an acceptance finding.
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
    ANALYSIS_A,
    ARTIFACT,
    EXEC_A,
    FOUNDATION,
    SCOPE,
    SQL_DIR,
    VALIDATION_A,
    _checksums,
    _execution,
    _prepare_source,
    _recreate_database,
    _replace_database,
)
from wes_wgs_schema.migrate import upgrade

SCHEMA_DATABASE = "genomiq_wes_wgs_m0004"
ADOPTION = "0003_normalization_before_adoption"
FINDINGS = "0004_acceptance_finding_immutable"
PROVENANCE = "0005_file_level_rejection"
EVALUATION = "00000000-0000-4000-8000-000000000701"
FINDING = "00000000-0000-4000-8000-000000000702"
SECOND_FINDING = "00000000-0000-4000-8000-000000000703"


class Migration0004Test(unittest.TestCase):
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

    def test_upgrade_from_0003_rejects_finding_update_and_delete(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            applied = upgrade(conn, target=ADOPTION)
            before = _checksums(conn)
            self.assertEqual(applied, [FOUNDATION, SCOPE, ADOPTION])
            self.assertEqual(set(before), {FOUNDATION, SCOPE, ADOPTION})
            conn.rollback()

        with psycopg.connect(self.schema_url) as conn:
            applied = upgrade(conn, target=PROVENANCE)
            after = _checksums(conn)
            self.assertEqual(applied, [FINDINGS, PROVENANCE])
            self.assertEqual(after[FOUNDATION], before[FOUNDATION])
            self.assertEqual(after[SCOPE], before[SCOPE])
            self.assertEqual(after[ADOPTION], before[ADOPTION])
            self.assertEqual(
                after[FINDINGS],
                hashlib.sha256((SQL_DIR / f"{FINDINGS}.sql").read_bytes()).hexdigest(),
            )
            self.assertEqual(upgrade(conn, target=PROVENANCE), [])
            conn.rollback()
            with conn.transaction():
                _prepare_source(conn)
                _execution(conn, ANALYSIS_A, EXEC_A, VALIDATION_A)
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO wes_wgs.analysis_acceptance_evaluation (
                            analysis_acceptance_evaluation_id, analysis_id, parser_execution_id,
                            source_artifact_id, reference_validation_id, decision,
                            contract_id, contract_version
                        ) VALUES (
                            %s, %s, %s, %s, %s, 'BLOCKED',
                            'genomiq-wes-wgs-vcf-input', '1.9'
                        )
                        """,
                        (EVALUATION, ANALYSIS_A, EXEC_A, ARTIFACT, VALIDATION_A),
                    )
                    cur.execute(
                        """
                        INSERT INTO wes_wgs.analysis_acceptance_finding (
                            analysis_acceptance_finding_id, analysis_acceptance_evaluation_id, finding_code
                        ) VALUES (%s, %s, 'VCF_BUILD_MISSING')
                        """,
                        (FINDING, EVALUATION),
                    )
            with self.assertRaises(psycopg.errors.RaiseException) as updated:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            UPDATE wes_wgs.analysis_acceptance_finding
                               SET finding_code = 'VCF_SITES_ONLY'
                             WHERE analysis_acceptance_finding_id = %s
                            """,
                            (FINDING,),
                        )
            self.assertIn("an acceptance finding is immutable", str(updated.exception))
            with self.assertRaises(psycopg.errors.RaiseException) as deleted:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            DELETE FROM wes_wgs.analysis_acceptance_finding
                            WHERE analysis_acceptance_finding_id = %s
                            """,
                            (FINDING,),
                        )
            self.assertIn("an acceptance finding is immutable", str(deleted.exception))
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT analysis_acceptance_finding_id::text,
                           analysis_acceptance_evaluation_id::text,
                           finding_code
                    FROM wes_wgs.analysis_acceptance_finding
                    WHERE analysis_acceptance_finding_id = %s
                    """,
                    (FINDING,),
                )
                stored = cur.fetchone()
            self.assertEqual(stored, (FINDING, EVALUATION, "VCF_BUILD_MISSING"))
            with conn.transaction():
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO wes_wgs.analysis_acceptance_finding (
                            analysis_acceptance_finding_id, analysis_acceptance_evaluation_id, finding_code
                        ) VALUES (%s, %s, 'VCF_SITES_ONLY')
                        """,
                        (SECOND_FINDING, EVALUATION),
                    )
            with self.assertRaises(psycopg.errors.CheckViolation):
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            INSERT INTO wes_wgs.analysis_acceptance_finding (
                                analysis_acceptance_finding_id,
                                analysis_acceptance_evaluation_id,
                                finding_code
                            ) VALUES (%s, %s, 'NOT_A_CODE')
                            """,
                            ("00000000-0000-4000-8000-000000000704", EVALUATION),
                        )
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT finding_code
                    FROM wes_wgs.analysis_acceptance_finding
                    ORDER BY finding_code
                    """
                )
                codes = [row[0] for row in cur.fetchall()]
            self.assertEqual(codes, ["VCF_BUILD_MISSING", "VCF_SITES_ONLY"])


if __name__ == "__main__":
    unittest.main()
