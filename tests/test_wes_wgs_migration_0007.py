"""P5-02 PostgreSQL evidence for additive GN-edit persistence tables."""

import hashlib
import json
import sys
import unittest
import uuid
from pathlib import Path
from urllib.parse import urlparse, urlunparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tests.postgres_isolation import database_identity, test_database_url
from wes_wgs_schema.migrate import head_version, status, upgrade


class NormalizationV2MigrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.admin_url = test_database_url()
        host, port, database = database_identity(cls.admin_url)
        if host != "loopback" or port == "5432" or database == "postgres":
            raise AssertionError("P5-02 tests require a dedicated loopback test server")
        cls.name = "genomiq_p502_" + uuid.uuid4().hex
        cls.url = urlunparse(urlparse(cls.admin_url)._replace(path="/" + cls.name))
        with psycopg.connect(cls.admin_url, autocommit=True) as admin:
            admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(cls.name)))

        def cleanup():
            with psycopg.connect(cls.admin_url, autocommit=True) as admin:
                admin.execute(sql.SQL("DROP DATABASE IF EXISTS {}").format(sql.Identifier(cls.name)))

        cls.addClassCleanup(cleanup)

    def setUp(self):
        import psycopg
        from psycopg import sql

        with psycopg.connect(self.admin_url, autocommit=True) as admin:
            admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(self.name)))
            admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(self.name)))

    def test_forward_migration_is_additive_and_repeatable(self):
        import psycopg

        with psycopg.connect(self.url) as conn:
            applied = upgrade(conn)
            self.assertEqual(applied[-3:], ["0009_annotation", "0010_annotation_requests",
                                           "0011_preserve_unassessed_vcf"])
            writer = conn.execute("""
                SELECT p.prosecdef, p.proconfig
                FROM pg_proc AS p
                WHERE p.oid = 'wes_wgs.persist_normalization_v2(wes_wgs.semantic_edit_v1,wes_wgs.edit_context_v1,wes_wgs.normalization_request_v2,wes_wgs.normalization_attempt_v2)'::regprocedure
            """).fetchone()
            self.assertTrue(writer[0])
            self.assertIn("search_path=pg_catalog, wes_wgs", writer[1])
            self.assertEqual(upgrade(conn), [])
            self.assertEqual(status(conn)["head"], head_version())
            tables = {
                row[0]
                for row in conn.execute("""
                    SELECT table_name FROM information_schema.tables
                    WHERE table_schema = 'wes_wgs'
                """).fetchall()
            }
            self.assertTrue({
                "semantic_edit_v1", "edit_context_v1",
                "normalization_request_v2", "normalization_attempt_v2",
            }.issubset(tables))
            self.assertTrue(conn.execute("""
                SELECT to_regclass('wes_wgs.normalization_request')
            """).fetchone()[0])
            self.assertTrue(conn.execute("""
                SELECT to_regclass('wes_wgs.normalization_link')
            """).fetchone()[0])

    def test_semantic_key_is_recomputed_from_exact_gn_edit_bytes(self):
        import psycopg

        sequence_sha = hashlib.sha256(b"A").hexdigest()
        encoded = f"GN-edit/1\nsha256:{sequence_sha}\n0\n1\nG\n".encode()
        semantic_key = "genomiq:edit1:sha256:" + hashlib.sha256(encoded).hexdigest()
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            with self.assertRaises(psycopg.errors.CheckViolation):
                with conn.transaction():
                    conn.execute("""
                        INSERT INTO wes_wgs.semantic_edit_v1
                            (semantic_key, profile, sequence_sha256, start_interbase,
                             end_interbase, replacement)
                        VALUES (%s, 'GN-edit/1', %s, 0, 1, 'G')
                    """, ("genomiq:edit1:sha256:" + "0" * 64, sequence_sha))
            conn.rollback()
            conn.execute("""
                INSERT INTO wes_wgs.semantic_edit_v1
                    (semantic_key, profile, sequence_sha256, start_interbase,
                     end_interbase, replacement)
                VALUES (%s, 'GN-edit/1', %s, 0, 1, 'G')
            """, (semantic_key, sequence_sha))
            with self.assertRaises(psycopg.errors.RaiseException):
                with conn.transaction():
                    conn.execute("""
                        UPDATE wes_wgs.semantic_edit_v1
                           SET replacement = 'T'
                         WHERE semantic_key = %s
                    """, (semantic_key,))

    def test_request_requires_full_existing_parser_and_source_lineage(self):
        import psycopg

        analysis_id = str(uuid.uuid4())
        extraction_id = str(uuid.uuid4())
        artifact_id = str(uuid.uuid4())
        parser_id = str(uuid.uuid4())
        record_id = str(uuid.uuid4())
        allele_id = str(uuid.uuid4())
        request_data = {
            "schema": "genomiq-request/1",
            "request": {
                "analysis_id": analysis_id,
                "source_extraction_id": extraction_id,
                "source": {
                    "locator": {
                        "artifact_id": artifact_id,
                        "parser_execution_id": parser_id,
                        "record_id": record_id,
                        "allele_id": allele_id,
                        "alt_index": 1,
                    },
                    "declared_build": None,
                    "contig": "chr1",
                    "position": 1,
                    "ref": "A",
                    "alt": "G",
                },
                "reference": None,
                "validation_id": None,
                "profile": "GN-edit/1",
                "algorithm_version": "1",
                "operation": "normalize",
                "supersedes_link_id": None,
            },
        }
        request_bytes = (
            json.dumps(request_data, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n"
        ).encode()
        request_sha = hashlib.sha256(request_bytes).hexdigest()
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                with conn.transaction():
                    conn.execute("""
                        INSERT INTO wes_wgs.normalization_request_v2 (
                            analysis_id, request_id, request_bytes, request_sha256,
                            profile, algorithm_version, operation, source_extraction_id,
                            source_artifact_id, parser_execution_id, source_record_id,
                            source_allele_id, alt_index, source_contig, source_position,
                            source_ref, source_alt
                        ) VALUES (
                            %s, 'request-1', %s, %s, 'GN-edit/1', '1', 'normalize',
                            %s, %s, %s, %s, %s, 1, 'chr1', 1, 'A', 'G'
                        )
                    """, (
                        analysis_id, request_bytes, request_sha,
                        extraction_id, artifact_id, parser_id, record_id, allele_id,
                    ))

    def test_runtime_group_cannot_bypass_trusted_writer(self):
        import psycopg
        from psycopg import sql

        role = "genomiq_test_runtime_" + uuid.uuid4().hex[:12]
        bootstrap = (ROOT / "ops" / "postgres" / "wes_wgs_roles.sql").read_text(encoding="utf-8")
        bootstrap = bootstrap.replace("genomiq_wes_wgs_runtime", role)
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            conn.execute(bootstrap)
            conn.commit()
            conn.execute(sql.SQL("SET ROLE {}").format(sql.Identifier(role)))
            self.assertTrue(conn.execute("""
                SELECT has_function_privilege(
                    current_user,
                    'wes_wgs.persist_normalization_v2(wes_wgs.semantic_edit_v1,wes_wgs.edit_context_v1,wes_wgs.normalization_request_v2,wes_wgs.normalization_attempt_v2)',
                    'EXECUTE'
                )
            """).fetchone()[0])
            self.assertFalse(conn.execute("""
                SELECT has_table_privilege(current_user, 'wes_wgs.semantic_edit_v1', 'INSERT')
            """).fetchone()[0])
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                with conn.transaction():
                    conn.execute("""
                        INSERT INTO wes_wgs.semantic_edit_v1
                            (semantic_key, profile, sequence_sha256, start_interbase,
                             end_interbase, replacement)
                        VALUES (%s, 'GN-edit/1', %s, 0, 1, 'G')
                    """, ("genomiq:edit1:sha256:" + "0" * 64, hashlib.sha256(b"A").hexdigest()))
            conn.execute("RESET ROLE")
            conn.commit()
            conn.execute(sql.SQL("REVOKE USAGE ON SCHEMA wes_wgs FROM {}").format(sql.Identifier(role)))
            conn.execute(sql.SQL("""
                REVOKE EXECUTE ON FUNCTION wes_wgs.persist_normalization_v2(
                    wes_wgs.semantic_edit_v1, wes_wgs.edit_context_v1,
                    wes_wgs.normalization_request_v2, wes_wgs.normalization_attempt_v2
                ) FROM {}
            """).format(sql.Identifier(role)))
            conn.commit()
            conn.execute(sql.SQL("DROP ROLE {}").format(sql.Identifier(role)))
            conn.commit()

    def test_public_role_has_no_direct_write_privilege(self):
        import psycopg

        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            for table in (
                "semantic_edit_v1", "edit_context_v1",
                "normalization_request_v2", "normalization_attempt_v2",
            ):
                granted = conn.execute("""
                    SELECT EXISTS (
                        SELECT 1
                        FROM pg_class AS c,
                             LATERAL aclexplode(
                                 COALESCE(c.relacl, acldefault('r', c.relowner))
                             ) AS acl
                        WHERE c.oid = %s::regclass
                          AND acl.grantee = 0
                          AND acl.privilege_type IN ('INSERT', 'UPDATE', 'DELETE', 'TRUNCATE')
                    )
                """, (f"wes_wgs.{table}",)).fetchone()[0]
                self.assertFalse(granted, table)
