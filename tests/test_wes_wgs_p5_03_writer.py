"""P5-03 trusted writer acceptance tests against real PostgreSQL lineage."""

from __future__ import annotations

import hashlib
import json
import sys
import threading
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse, urlunparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from tests.postgres_isolation import database_identity, test_database_url
from tests.test_wes_wgs_migration_0002 import (
    ANALYSIS_A, ARTIFACT, CHECKSUM, EXEC_A, EXTRACTION, PROFILE, RECORD,
    ALLELE, REFERENCE, VALIDATION_A, _execution, _prepare_source,
)
from wes_wgs_schema.migrate import upgrade


def _db_url(url: str, name: str) -> str:
    return urlunparse(urlparse(url)._replace(path="/" + name))


def _json_bytes(value: dict) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()


class TrustedWriterAcceptanceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.admin_url = test_database_url()
        host, port, database = database_identity(cls.admin_url)
        if host != "loopback" or port == "5432" or database == "postgres":
            raise AssertionError("P5-03 tests require a disposable loopback PostgreSQL database")
        cls.db_name = "genomiq_p503_" + uuid.uuid4().hex
        cls.url = _db_url(cls.admin_url, cls.db_name)
        import psycopg
        from psycopg import sql
        with psycopg.connect(cls.admin_url, autocommit=True) as admin:
            admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(cls.db_name)))
        def cleanup():
            with psycopg.connect(cls.admin_url, autocommit=True) as admin:
                admin.execute("SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname=%s AND pid<>pg_backend_pid()", (cls.db_name,))
                admin.execute(sql.SQL("DROP DATABASE IF EXISTS {}").format(sql.Identifier(cls.db_name)))
        cls.addClassCleanup(cleanup)

    def setUp(self):
        import psycopg
        from psycopg import sql
        with psycopg.connect(self.admin_url, autocommit=True) as admin:
            admin.execute("SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname=%s AND pid<>pg_backend_pid()", (self.db_name,))
            admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(self.db_name)))
            admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(self.db_name)))
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            _prepare_source(conn)
            _execution(conn, ANALYSIS_A, EXEC_A, VALIDATION_A)
            self._register_release(conn)
            conn.commit()
        self.semantic, self.context, self.request, self.attempt = self._payload()

    def _register_release(self, conn):
        base_digest = "ab" * 32
        manifest = {
            "schema_version": "genomiq-reference-release/1",
            "release_id": "test",
            "assembly": "GRCh37",
            "source_version": "1",
            "contigs": [{
                "name": "chr1", "length": 1000, "sha256": base_digest,
                "checksum_algorithm": "sha256", "mitochondrial": False, "aliases": [],
            }],
        }
        text = json.dumps(manifest, sort_keys=True, separators=(",", ":"))
        conn.execute("""
            INSERT INTO wes_wgs.reference_release_manifest
                (release_id, reference_sequence_id, schema_version, manifest_text, content_sha256, approval_policy_id)
            VALUES ('test', %s, 'genomiq-reference-release/1', %s, %s, 'test-policy')
        """, (REFERENCE, text, hashlib.sha256(text.encode()).hexdigest()))

    def _payload(self, request_id="request-p503", attempt_id="attempt-p503", request_note=None):
        base_digest = "ab" * 32
        reference = {
            "release_id": "test", "contig": "chr1",
            "manifest_sha256": self._release_digest(),
            "assembly": "GRCh37", "sequence_sha256": base_digest,
            "length": 1000, "mitochondrial": False, "aliases": [],
        }
        request_doc = {
            "schema": "genomiq-request/1",
            "request": {
                "analysis_id": str(ANALYSIS_A), "source_extraction_id": str(EXTRACTION),
                "source": {
                    "locator": {
                        "artifact_id": str(ARTIFACT), "parser_execution_id": str(EXEC_A),
                        "record_id": str(RECORD), "allele_id": str(ALLELE), "alt_index": 1,
                    },
                    "declared_build": "GRCh37", "contig": "chr1",
                    "position": 100, "ref": "A", "alt": "G",
                },
                "reference": reference, "validation_id": str(VALIDATION_A),
                "profile": "GN-edit/1", "algorithm_version": "1",
                "operation": "normalize", "supersedes_link_id": None,
            },
        }
        if request_note is not None:
            request_doc["request"]["note"] = request_note
        request_bytes = _json_bytes(request_doc)
        sequence_sha = base_digest
        edit_bytes = f"GN-edit/1\nsha256:{sequence_sha}\n0\n1\nG\n".encode()
        semantic_key = "genomiq:edit1:sha256:" + hashlib.sha256(edit_bytes).hexdigest()
        outcome = {
            "schema_version": "genomiq-normalization-outcome/1",
            "outcome": {
                "status": "NORMALIZED", "profile": "GN-edit/1",
                "algorithm_version": "1", "validation_id": str(VALIDATION_A),
                "source": {
                    "locator": {
                        "artifact_id": str(ARTIFACT), "parser_execution_id": str(EXEC_A),
                        "record_id": str(RECORD), "allele_id": str(ALLELE), "alt_index": 1,
                    },
                    "declared_build": "GRCh37", "contig": "chr1",
                    "position": 100, "ref": "A", "alt": "G",
                },
                "reference": reference,
                "result_edit": {"reference": reference, "start": 0, "end": 1, "alt": "G"},
            },
        }
        outcome_text = json.dumps(outcome, sort_keys=True, separators=(",", ":"))
        return (
            {
                "semantic_key": semantic_key, "profile": "GN-edit/1",
                "sequence_sha256": sequence_sha, "start_interbase": 0,
                "end_interbase": 1, "replacement": "G",
            },
            {
                "semantic_key": semantic_key, "reference_sequence_id": str(REFERENCE),
                "release_id": "test", "contig_name": "chr1",
            },
            {
                "analysis_id": str(ANALYSIS_A), "request_id": request_id,
                "request_bytes": request_bytes.hex(),
                "request_sha256": hashlib.sha256(request_bytes).hexdigest(),
                "profile": "GN-edit/1", "algorithm_version": "1", "operation": "normalize",
                "source_extraction_id": str(EXTRACTION), "source_artifact_id": str(ARTIFACT),
                "parser_execution_id": str(EXEC_A), "source_record_id": str(RECORD),
                "source_allele_id": str(ALLELE), "alt_index": 1, "declared_build": "GRCh37",
                "source_contig": "chr1", "source_position": 100, "source_ref": "A", "source_alt": "G",
                "reference_sequence_id": str(REFERENCE), "release_id": "test",
                "reference_contig_name": "chr1", "reference_validation_id": str(VALIDATION_A),
            },
            {
                "attempt_id": attempt_id, "analysis_id": str(ANALYSIS_A),
                "request_id": request_id, "outcome_schema": "genomiq-normalization-outcome/1",
                "outcome_text": outcome_text,
                "outcome_sha256": hashlib.sha256(outcome_text.encode()).hexdigest(),
                "status": "NORMALIZED", "semantic_key": semantic_key,
                "reference_sequence_id": str(REFERENCE), "release_id": "test", "contig_name": "chr1",
            },
        )

    def _release_digest(self):
        row = None
        import psycopg
        with psycopg.connect(self.url) as conn:
            row = conn.execute("SELECT content_sha256 FROM wes_wgs.reference_release_manifest WHERE release_id='test'").fetchone()
        return row[0]

    def _call_writer(self, conn, payload=None):
        semantic, context, request, attempt = payload or (self.semantic, self.context, self.request, self.attempt)
        request = dict(request)
        request["request_bytes"] = bytes.fromhex(request["request_bytes"]) if isinstance(request["request_bytes"], str) else request["request_bytes"]
        return conn.execute("""
            SELECT * FROM wes_wgs.persist_normalization_v2(
                jsonb_populate_record(NULL::wes_wgs.semantic_edit_v1, %s::jsonb),
                jsonb_populate_record(NULL::wes_wgs.edit_context_v1, %s::jsonb),
                jsonb_populate_record(NULL::wes_wgs.normalization_request_v2, %s::jsonb),
                jsonb_populate_record(NULL::wes_wgs.normalization_attempt_v2, %s::jsonb)
            )
        """, tuple(json.dumps(v, default=lambda x: "\\\\x" + x.hex() if isinstance(x, bytes) else str(x)) for v in (semantic, context, request, attempt))).fetchone()

    def test_valid_parser_source_reference_lineage_and_replay(self):
        import psycopg
        with psycopg.connect(self.url) as conn:
            first = self._call_writer(conn)
            conn.commit()
            self.assertFalse(first[-1])
            with conn.transaction():
                replay = self._call_writer(conn)
            self.assertTrue(replay[-1])
            self.assertEqual(conn.execute("SELECT count(*) FROM wes_wgs.semantic_edit_v1").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT count(*) FROM wes_wgs.normalization_request_v2").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT count(*) FROM wes_wgs.normalization_attempt_v2").fetchone()[0], 1)

    def test_same_request_id_with_different_payload_is_rejected_atomically(self):
        import psycopg
        with psycopg.connect(self.url) as conn:
            self._call_writer(conn)
            conn.commit()
            conflict = self._payload(request_note="different payload")
            with self.assertRaises(psycopg.errors.RaiseException):
                with conn.transaction():
                    self._call_writer(conn, conflict)
            self.assertEqual(conn.execute("SELECT count(*) FROM wes_wgs.normalization_request_v2").fetchone()[0], 1)

    def test_failure_after_semantic_insert_rolls_back_entire_writer_call(self):
        import psycopg
        invalid = (self.semantic, self.context, self.request, dict(self.attempt, attempt_id="attempt-rollback", outcome_sha256="0" * 64))
        with psycopg.connect(self.url) as conn:
            with self.assertRaises(psycopg.errors.CheckViolation):
                with conn.transaction():
                    self._call_writer(conn, invalid)
            self.assertEqual(conn.execute("SELECT count(*) FROM wes_wgs.semantic_edit_v1").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT count(*) FROM wes_wgs.edit_context_v1").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT count(*) FROM wes_wgs.normalization_request_v2").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT count(*) FROM wes_wgs.normalization_attempt_v2").fetchone()[0], 0)

    def test_two_independent_connections_concurrently_persist_same_edit(self):
        import psycopg
        barrier = threading.Barrier(2)
        def run(_):
            with psycopg.connect(self.url) as conn:
                barrier.wait(timeout=15)
                result = self._call_writer(conn)
                conn.commit()
                return result
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(run, range(2)))
        self.assertEqual(sorted(bool(row[-1]) for row in results), [False, True])
        with psycopg.connect(self.url) as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM wes_wgs.semantic_edit_v1").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT count(*) FROM wes_wgs.normalization_request_v2").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT count(*) FROM wes_wgs.normalization_attempt_v2").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
