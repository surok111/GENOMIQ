"""Atomic publication tests against the dedicated PostgreSQL database.

Set ``TEST_DATABASE_URL`` to a database that is not ``DATABASE_URL``.
These tests create version tables, write only inside that database, and drop
those tables afterwards. A missing URL, or one that identifies the primary
database, fails before a connection is opened.
"""

from __future__ import annotations

import json
import os
import sys
import threading
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from kb_version.errors import PublicationConflict
from review_queue.errors import ReviewConflict
from tests.postgres_isolation import test_database_url


class IsolatedPublicationTest(unittest.TestCase):
    url = ""
    created_tables = False

    @classmethod
    def setUpClass(cls):
        cls.url = test_database_url()
        import psycopg

        from kb_version.schema import ensure_version_schema
        from review_queue.schema import ensure_review_schema

        with psycopg.connect(cls.url) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT to_regclass('public.kb_version')")
                if cur.fetchone()[0] is not None:
                    raise unittest.SkipTest(
                        "The disposable database already has kb_version. Refusing to write over it."
                    )
            ensure_review_schema(conn)
            ensure_version_schema(conn)
            conn.commit()
        cls.created_tables = True

    @classmethod
    def tearDownClass(cls):
        if not cls.created_tables:
            return
        import psycopg

        with psycopg.connect(cls.url) as conn:
            conn.execute(
                """
                DROP TABLE IF EXISTS
                    kb_current,
                    kb_audit,
                    kb_published_record,
                    kb_snapshot_entity,
                    kb_version,
                    pending_changes
                CASCADE
                """
            )
            conn.commit()

    def setUp(self):
        import psycopg

        self.conn = psycopg.connect(self.url)
        self._wipe(self.conn)
        self.baseline_id = str(uuid.uuid4())
        self._seed_baseline(self.conn, self.baseline_id)
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def _wipe(self, conn) -> None:
        with conn.cursor() as cur:
            for table in (
                "kb_current",
                "kb_audit",
                "kb_published_record",
                "kb_snapshot_entity",
                "kb_version",
                "pending_changes",
            ):
                cur.execute(f"DELETE FROM {table}")

    def _seed_baseline(self, conn, version_id: str) -> None:
        from psycopg.types.json import Json

        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO kb_version (
                    id, version_number, snapshot_version_id, kind, source, source_record_id
                ) VALUES (%s, 1, %s, 'baseline', 'baseline', 'kb')
                """,
                (version_id, version_id),
            )
            cur.execute(
                """
                INSERT INTO kb_snapshot_entity (version_id, entity_type, entity_id, payload)
                VALUES
                    (%s, 'group', '1', %s),
                    (%s, 'gene', '1', %s),
                    (%s, 'section', '1', %s)
                """,
                (
                    version_id,
                    Json({"id": 1, "ord": 0, "group_name": "Isolated", "source_file": "test", "intro": "", "interactions": []}),
                    version_id,
                    Json({"id": 1, "group_id": 1, "ord": 0, "gene_num": 1, "gene_name": "ISOGENE", "header": "ISOGENE", "intro": ""}),
                    version_id,
                    Json({"id": 1, "gene_id": 1, "ord": 0, "code": "", "title": "Notes", "body_text": ""}),
                ),
            )
            cur.execute(
                "INSERT INTO kb_current (singleton, version_id) VALUES (1, %s)",
                (version_id,),
            )

    def _enqueue(self, source_record_id: str, after: dict | None = None) -> str:
        from review_queue.queue import enqueue_change

        change_id = enqueue_change(
            self.conn,
            source="cpic",
            source_record_id=source_record_id,
            change_type="update",
            before={"recommendation_text": "before"},
            after=after or {"recommendation_text": "after"},
        )
        self.conn.commit()
        self.assertIsNotNone(change_id)
        return str(change_id)

    def _current(self) -> str:
        with self.conn.cursor() as cur:
            cur.execute("SELECT version_id::text FROM kb_current WHERE singleton = 1")
            return str(cur.fetchone()[0])

    def _counts(self) -> dict[str, int]:
        counts = {}
        with self.conn.cursor() as cur:
            for table in (
                "kb_version",
                "kb_snapshot_entity",
                "kb_published_record",
                "kb_audit",
            ):
                cur.execute(f"SELECT COUNT(*) FROM {table}")
                counts[table] = int(cur.fetchone()[0])
        return counts

    def _pending_row(self, change_id: str) -> tuple:
        with self.conn.cursor() as cur:
            cur.execute(
                """
                SELECT review_status, reviewer_id, reviewed_at
                FROM pending_changes WHERE id = %s
                """,
                (change_id,),
            )
            return cur.fetchone()

    def test_stale_approval_returns_409_and_leaves_current_unchanged(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        from review_queue.api import router
        from review_queue.queue import PostgresReviewStore

        first = self._enqueue("pub-http-first")
        second = self._enqueue("pub-http-second")
        PostgresReviewStore(self.url).decide(first, "approved", "reviewer-42")
        current_after_first = self._current()
        self.assertNotEqual(current_after_first, self.baseline_id)
        previous = {
            "KNOWLEDGE_DATABASE_URL": os.environ.get("KNOWLEDGE_DATABASE_URL"),
            "REVIEWER_API_KEYS": os.environ.get("REVIEWER_API_KEYS"),
        }
        os.environ["KNOWLEDGE_DATABASE_URL"] = self.url
        os.environ["REVIEWER_API_KEYS"] = json.dumps({"isolated-test-key": "reviewer-42"})
        try:
            app = FastAPI()
            app.include_router(router)
            response = TestClient(app).post(
                f"/v1/review/queue/{second}/approve",
                headers={"X-API-Key": "isolated-test-key"},
            )
        finally:
            for name, value in previous.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
        self.assertEqual(response.status_code, 409)
        self.assertIn("stale", response.json()["detail"].lower())
        status, reviewer_id, reviewed_at = self._pending_row(second)
        self.assertEqual(status, "pending")
        self.assertIsNone(reviewer_id)
        self.assertIsNone(reviewed_at)
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM kb_version WHERE pending_change_id = %s",
                (second,),
            )
            self.assertEqual(int(cur.fetchone()[0]), 0)
        self.assertEqual(self._current(), current_after_first)

    def test_failure_after_snapshot_writes_rolls_the_transaction_back(self):
        from review_queue.queue import PostgresReviewStore

        change_id = self._enqueue(
            "pub-fail",
            after={
                "recommendation_text": "edited",
                "kb_entity": {
                    "entity_type": "recommendation",
                    "entity_id": "pub-fail-rec",
                    "op": "insert",
                    "payload": {"section_id": 1, "ord": 0, "body": "should roll back"},
                },
            },
        )
        before = self._counts()
        current_before = self._current()

        from kb_version.publish import _set_current as update_current

        def fail_after_writes(conn, version_id):
            update_current(conn, version_id)
            raise RuntimeError("injected after version, snapshot, and current-pointer writes")

        with patch("kb_version.publish._set_current", side_effect=fail_after_writes):
            with self.assertRaises(RuntimeError):
                PostgresReviewStore(self.url).decide(change_id, "approved", "reviewer-42")
        status, reviewer_id, reviewed_at = self._pending_row(change_id)
        self.assertEqual(status, "pending")
        self.assertIsNone(reviewer_id)
        self.assertIsNone(reviewed_at)
        self.assertEqual(self._counts(), before)
        self.assertEqual(self._current(), current_before)
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM kb_version WHERE pending_change_id = %s",
                (change_id,),
            )
            self.assertEqual(int(cur.fetchone()[0]), 0)
            cur.execute(
                """
                SELECT COUNT(*) FROM kb_snapshot_entity
                WHERE payload->>'body' = 'should roll back'
                """
            )
            self.assertEqual(int(cur.fetchone()[0]), 0)

    def test_concurrent_approvals_publish_only_one_version(self):
        from review_queue.queue import PostgresReviewStore

        first = self._enqueue("pub-concurrent-a")
        second = self._enqueue("pub-concurrent-b")
        before_snapshots = self._counts()["kb_snapshot_entity"]
        store = PostgresReviewStore(self.url)
        barrier = threading.Barrier(2)
        outcomes: list[tuple[str, str | None]] = []

        def worker(change_id: str) -> None:
            barrier.wait(timeout=10)
            try:
                saved = store.decide(change_id, "approved", "reviewer-42")
                outcomes.append(("ok", saved["knowledge_base_version_id"]))
            except (PublicationConflict, ReviewConflict):
                outcomes.append(("conflict", None))

        threads = [
            threading.Thread(target=worker, args=(first,)),
            threading.Thread(target=worker, args=(second,)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=30)
            self.assertFalse(thread.is_alive())
        self.assertEqual(sorted(kind for kind, _version in outcomes), ["conflict", "ok"])
        published = next(version for kind, version in outcomes if kind == "ok")
        self.assertEqual(self._current(), published)
        self.assertEqual(self._counts()["kb_version"], 2)
        self.assertEqual(self._counts()["kb_snapshot_entity"], before_snapshots)
        self.assertEqual(self._counts()["kb_published_record"], 1)
        self.assertEqual(self._counts()["kb_audit"], 1)
        failed_id = second if self._pending_row(first)[0] == "approved" else first
        status, reviewer_id, reviewed_at = self._pending_row(failed_id)
        self.assertEqual(status, "pending")
        self.assertIsNone(reviewer_id)
        self.assertIsNone(reviewed_at)
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM kb_version WHERE pending_change_id = %s",
                (failed_id,),
            )
            self.assertEqual(int(cur.fetchone()[0]), 0)

    def test_source_only_publication_reuses_the_parent_snapshot(self):
        from kb_version.snapshot import get_version, published_records
        from review_queue.queue import PostgresReviewStore

        change_id = self._enqueue("pub-source-only")
        saved = PostgresReviewStore(self.url).decide(change_id, "approved", "reviewer-42")
        version = get_version(self.conn, saved["knowledge_base_version_id"])
        self.assertEqual(version["snapshot_version_id"], self.baseline_id)
        self.assertNotEqual(version["id"], version["snapshot_version_id"])
        records = published_records(self.conn, version["id"])
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["source_record_id"], "pub-source-only")
        self.assertTrue(records[0]["present"])
        self.assertEqual(records[0]["payload"]["recommendation_text"], "after")
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM kb_snapshot_entity WHERE version_id = %s",
                (version["id"],),
            )
            self.assertEqual(int(cur.fetchone()[0]), 0)
            for table in (
                "kb_groups",
                "kb_genes",
                "kb_sections",
                "kb_genotypes",
                "kb_pgx",
                "kb_recommendations",
            ):
                cur.execute("SELECT to_regclass(%s)", (f"public.{table}",))
                self.assertIsNone(cur.fetchone()[0])
