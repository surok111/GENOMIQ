"""Knowledge-base versions, publication, rollback, and report pinning."""

from __future__ import annotations

import sys
import tempfile
import unittest
import uuid
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from kb_version.cleanup import delete_versions_for_sources
from kb_version.errors import PublicationConflict, VersionNotFound
from kb_version.publish import publish_approved, published_version_for_change, rollback_to
from kb_version.report import resolve_report_base
from kb_version.snapshot import current_version_id, ensure_baseline, get_version, load_base_for_version, published_records
from review_queue.errors import ReviewConflict
from tests.postgres_isolation import test_database_url
from tests.schema_fixture import initialize_test_database
from review_queue.queue import PostgresReviewStore, enqueue_change

SECRET_PENDING = "PENDING_SECRET_NOT_IN_REPORT"
SECRET_STAGING = "STAGING_SECRET_NOT_IN_REPORT"


def _change(source_record_id: str, **extra) -> dict:
    body = {
        "source": "cpic",
        "source_record_id": source_record_id,
        "change_type": "update",
        "before": {"recommendation_text": "before"},
        "after": {"recommendation_text": "after"},
    }
    body.update(extra)
    return body


class VersionDatabaseTest(unittest.TestCase):
    conn = None

    @classmethod
    def setUpClass(cls):
        cls.url = test_database_url()
        cls.conn = initialize_test_database()

    @classmethod
    def tearDownClass(cls):
        if cls.conn is not None:
            cls.conn.close()

    def setUp(self):
        self.kb_before = self._counts()
        self.current_before = self._current()
        self.sources = []

    def tearDown(self):
        delete_versions_for_sources(self.conn, self.sources)
        with self.conn.cursor() as cur:
            cur.execute("SELECT to_regclass('public.pending_changes')")
            if cur.fetchone()[0] is not None and self.sources:
                cur.execute(
                    "DELETE FROM pending_changes WHERE source_record_id = ANY(%s)",
                    (self.sources,),
                )
            cur.execute("SELECT to_regclass('public.clinvar_staging')")
            if cur.fetchone()[0] is not None:
                cur.execute(
                    "DELETE FROM clinvar_staging WHERE clinvar_variation_id = ANY(%s)",
                    ([880000009901, 880000000777],),
                )
        self._restore_current()
        self.conn.commit()
        self.assertEqual(self._counts(), self.kb_before)

    def _counts(self) -> dict[str, int]:
        counts = {}
        with self.conn.cursor() as cur:
            for table in (
                "kb_groups",
                "kb_genes",
                "kb_sections",
                "kb_genotypes",
                "kb_pgx",
                "kb_recommendations",
            ):
                cur.execute(f"SELECT COUNT(*) FROM {table}")
                counts[table] = int(cur.fetchone()[0])
        return counts

    def _current(self) -> str | None:
        with self.conn.cursor() as cur:
            cur.execute("SELECT to_regclass('public.kb_current')")
            if cur.fetchone()[0] is None:
                return None
        return current_version_id(self.conn)

    def _restore_current(self) -> None:
        if not self.current_before:
            return
        with self.conn.cursor() as cur:
            cur.execute("SELECT to_regclass('public.kb_current')")
            if cur.fetchone()[0] is None:
                return
            cur.execute(
                """
                INSERT INTO kb_current (singleton, version_id)
                VALUES (1, %s)
                ON CONFLICT (singleton) DO UPDATE SET version_id = EXCLUDED.version_id
                """,
                (self.current_before,),
            )

    def _enqueue(self, source_record_id: str, **extra) -> str:
        self.sources.append(source_record_id)
        spec = _change(source_record_id, **extra)
        change_id = enqueue_change(
            self.conn,
            source=spec["source"],
            source_record_id=source_record_id,
            change_type=spec["change_type"],
            before=spec["before"],
            after=spec["after"],
        )
        self.conn.commit()
        self.assertIsNotNone(change_id)
        return change_id

    def test_baseline_is_idempotent_and_does_not_rewrite_live_rows(self):
        first = ensure_baseline(self.conn, reviewer_id="reviewer-baseline")
        second = ensure_baseline(self.conn, reviewer_id="reviewer-baseline")
        self.conn.commit()
        self.assertEqual(first, second)
        version = get_version(self.conn, first)
        self.assertEqual(version["kind"], "baseline")
        loaded = load_base_for_version(self.conn, first)
        self.assertGreater(len(loaded), 0)

    def test_approved_change_publishes_once_and_pending_does_not(self):
        change_id = self._enqueue("kbver-publish")
        pending = {"id": change_id, "review_status": "pending", "source": "cpic", "source_record_id": "kbver-publish", "change_type": "update", "content_sha256": "a" * 64}
        with self.assertRaises(PublicationConflict):
            publish_approved(self.conn, pending, "reviewer-42")
        self.conn.rollback()
        store = PostgresReviewStore(self.url)
        approved = store.decide(change_id, "approved", "reviewer-42")
        self.assertEqual(approved["review_status"], "approved")
        self.assertEqual(approved["reviewer_id"], "reviewer-42")
        version_id = approved["knowledge_base_version_id"]
        version = get_version(self.conn, version_id)
        self.assertEqual(version["pending_change_id"], change_id)
        self.assertEqual(version["reviewer_id"], "reviewer-42")
        self.assertEqual(version["source"], "cpic")
        self.assertEqual(version["source_record_id"], "kbver-publish")
        records = published_records(self.conn, version_id)
        self.assertTrue(any(row["source_record_id"] == "kbver-publish" and row["present"] for row in records))
        again = store.decide(change_id, "approved", "reviewer-42")
        self.assertEqual(again["knowledge_base_version_id"], version_id)
        self.assertEqual(published_version_for_change(self.conn, change_id)["id"], version_id)

        rejected_id = self._enqueue("kbver-rejected")
        rejected = store.decide(rejected_id, "rejected", "reviewer-42")
        self.assertEqual(rejected["review_status"], "rejected")
        self.assertIsNone(published_version_for_change(self.conn, rejected_id))
        self.assertNotIn("knowledge_base_version_id", rejected)

    def test_stale_approval_and_failed_publication_leave_the_change_pending(self):
        ensure_baseline(self.conn)
        self.conn.commit()
        first = self._enqueue("kbver-stale-a")
        second = self._enqueue("kbver-stale-b")
        store = PostgresReviewStore(self.url)
        store.decide(first, "approved", "reviewer-42")
        with self.assertRaises(PublicationConflict):
            store.decide(second, "approved", "reviewer-42")
        with self.conn.cursor() as cur:
            cur.execute("SELECT review_status FROM pending_changes WHERE id = %s", (second,))
            self.assertEqual(cur.fetchone()[0], "pending")
        self.assertIsNone(published_version_for_change(self.conn, second))
        fresh = self._enqueue("kbver-expected")
        item = store.get(fresh)
        item["review_status"] = "approved"
        with self.assertRaises(PublicationConflict):
            publish_approved(self.conn, item, "reviewer-42", expected_version_id=str(uuid.uuid4()))
        self.conn.rollback()

        meta = self._enqueue(
            "kbver-meta",
            before={"spelling": "recieve"},
            after={"spelling": "receive"},
        )
        with self.conn.cursor() as cur:
            cur.execute("SELECT review_status FROM pending_changes WHERE id = %s", (meta,))
            self.assertEqual(cur.fetchone()[0], "auto_accepted")
        self.assertIsNone(published_version_for_change(self.conn, meta))

        failing = self._enqueue("kbver-fail")
        with patch("kb_version.publish.publish_approved", side_effect=RuntimeError("publication failed")):
            with self.assertRaises(RuntimeError):
                store.decide(failing, "approved", "reviewer-42")
        with self.conn.cursor() as cur:
            cur.execute("SELECT review_status FROM pending_changes WHERE id = %s", (failing,))
            self.assertEqual(cur.fetchone()[0], "pending")
        self.assertIsNone(published_version_for_change(self.conn, failing))

    def test_entity_edit_is_immutable_and_live_tables_stay_put(self):
        with self.conn.cursor() as cur:
            cur.execute("SELECT id FROM kb_sections ORDER BY id LIMIT 1")
            section_id = int(cur.fetchone()[0])
        change_id = self._enqueue(
            "kbver-entity",
            after={
                "recommendation_text": "edited",
                "kb_entity": {
                    "entity_type": "recommendation",
                    "entity_id": "kbver-entity-1",
                    "op": "insert",
                    "payload": {"section_id": section_id, "ord": 0, "body": "versioned recommendation"},
                },
            },
        )
        store = PostgresReviewStore(self.url)
        approved = store.decide(change_id, "approved", "reviewer-42")
        version = get_version(self.conn, approved["knowledge_base_version_id"])
        self.assertEqual(version["snapshot_version_id"], version["id"])
        base = load_base_for_version(self.conn, version["id"])
        bodies = [
            bullet
            for group in base
            for gene in group["genes"]
            for section in gene["sections"]
            for bullet in section["bullets"]
        ]
        self.assertIn("versioned recommendation", bodies)
        parent = load_base_for_version(self.conn, version["parent_version_id"])
        parent_bodies = [
            bullet
            for group in parent
            for gene in group["genes"]
            for section in gene["sections"]
            for bullet in section["bullets"]
        ]
        self.assertNotIn("versioned recommendation", parent_bodies)

    def test_rollback_creates_a_new_version_and_keeps_history(self):
        change_id = self._enqueue("kbver-rollback")
        store = PostgresReviewStore(self.url)
        approved = store.decide(change_id, "approved", "reviewer-42")
        published_id = approved["knowledge_base_version_id"]
        parent_id = get_version(self.conn, published_id)["parent_version_id"]
        with self.conn.transaction():
            rolled = rollback_to(self.conn, parent_id, "reviewer-42")
        self.sources.append(parent_id)
        self.assertEqual(rolled["kind"], "rollback")
        self.assertEqual(rolled["rolled_back_to"], parent_id)
        self.assertNotEqual(rolled["id"], published_id)
        self.assertIsNotNone(get_version(self.conn, published_id))
        self.assertIsNotNone(get_version(self.conn, parent_id))
        self.assertEqual(current_version_id(self.conn), rolled["id"])
        self.assertFalse(
            any(row["source_record_id"] == "kbver-rollback" and row["present"] for row in published_records(self.conn, rolled["id"]))
        )
        self.assertTrue(
            any(row["source_record_id"] == "kbver-rollback" for row in published_records(self.conn, published_id))
        )
        with self.assertRaises(VersionNotFound):
            rollback_to(self.conn, str(uuid.uuid4()), "reviewer-42")
        self.conn.rollback()

    def test_clinical_change_lifecycle_publishes_reports_and_rolls_back(self):
        from clinvar_ingest.upsert import upsert_records
        from html_report import generate_html_report

        variation_id = 880000000777
        source_id = str(variation_id)
        self.sources.append(source_id)
        current_before = self._current()
        record = {
            "VariationID": source_id,
            "GeneSymbol": "TIM49GENE",
            "GeneID": "1",
            "ClinicalSignificance": "Pathogenic",
            "ReviewStatus": "criteria provided, single submitter",
            "Assembly": "GRCh38",
        }
        stats = upsert_records(self.conn, [record], datetime(2026, 11, 19, 12, 0, tzinfo=timezone.utc))
        self.conn.commit()
        self.assertEqual(stats.inserted, 1)
        with self.conn.cursor() as cur:
            cur.execute(
                """
                SELECT clinical_significance
                FROM clinvar_staging
                WHERE clinvar_variation_id = %s
                """,
                (variation_id,),
            )
            self.assertEqual(cur.fetchone()[0], "Pathogenic")
            cur.execute(
                """
                SELECT id::text, review_status
                FROM pending_changes
                WHERE source = 'clinvar' AND source_record_id = %s
                """,
                (source_id,),
            )
            change_id, status = cur.fetchone()
            cur.execute(
                "SELECT COUNT(*) FROM kb_version WHERE pending_change_id = %s",
                (change_id,),
            )
            versions_before = int(cur.fetchone()[0])
        self.assertEqual(status, "pending")
        self.assertEqual(versions_before, 0)
        self.assertEqual(self._current(), current_before)

        approved = PostgresReviewStore(self.url).decide(change_id, "approved", "reviewer-42")
        published_id = approved["knowledge_base_version_id"]
        version = get_version(self.conn, published_id)
        parent_id = version["parent_version_id"]
        self.sources.append(parent_id)
        self.assertEqual(approved["review_status"], "approved")
        self.assertEqual(self._current(), published_id)
        self.assertEqual(version["kind"], "publication")
        self.assertEqual(version["snapshot_version_id"], get_version(self.conn, parent_id)["snapshot_version_id"])
        published = published_records(self.conn, published_id)
        self.assertTrue(
            any(
                row["source"] == "clinvar"
                and row["source_record_id"] == source_id
                and row["present"]
                and row["payload"]["clinical_significance"] == "Pathogenic"
                for row in published
            )
        )
        self.assertEqual(self._counts(), self.kb_before)

        base, pinned, snapshot_id, generated_at, _snapshot_hash = resolve_report_base(
            published_id, database_url=self.url
        )
        self.assertEqual(pinned, published_id)
        self.assertEqual(snapshot_id, version["snapshot_version_id"])
        headers = [gene["header"] for group in base for gene in group["genes"]]
        self.assertIn("TIM49GENE", headers)
        rep = {
            "file": "lifecycle.txt",
            "stats": {},
            "results": [],
            "knowledge_base": base,
            "knowledge_base_version_id": pinned,
            "knowledge_base_snapshot_id": snapshot_id,
            "generated_at": generated_at,
        }
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "report.html"
            generate_html_report(rep, str(out))
            html = out.read_text(encoding="utf-8")
        self.assertIn(published_id, html)
        self.assertIn(snapshot_id, html)
        self.assertIn("TIM49GENE", html)

        with self.conn.transaction():
            rolled = rollback_to(self.conn, parent_id, "reviewer-42")
        self.assertEqual(rolled["kind"], "rollback")
        self.assertNotEqual(rolled["id"], published_id)
        self.assertNotEqual(rolled["id"], parent_id)
        self.assertIsNotNone(get_version(self.conn, published_id))
        self.assertIsNotNone(get_version(self.conn, parent_id))
        self.assertEqual(self._current(), rolled["id"])
        self.assertEqual(rolled["snapshot_version_id"], version["snapshot_version_id"])
        self.assertFalse(
            any(
                row["source_record_id"] == source_id and row["present"]
                for row in published_records(self.conn, rolled["id"])
            )
        )
        self.assertTrue(
            any(row["source_record_id"] == source_id and row["present"] for row in published_records(self.conn, published_id))
        )
        with self.conn.cursor() as cur:
            cur.execute(
                """
                SELECT version_id::text, action, reviewer_id
                FROM kb_audit
                WHERE version_id = ANY(%s::uuid[])
                """,
                ([published_id, rolled["id"]],),
            )
            audit = {(row[0], row[1], row[2]) for row in cur.fetchall()}
        self.assertIn((published_id, "publish", "reviewer-42"), audit)
        self.assertIn((rolled["id"], "rollback", "reviewer-42"), audit)

    def test_historical_report_uses_one_snapshot_and_ignores_the_queue(self):
        from html_report import generate_html_report

        older = str(uuid.uuid4())
        newer = str(uuid.uuid4())
        self._insert_min_version(older, "GENE_V1")
        self._insert_min_version(newer, "GENE_V2", parent=older)
        self.conn.commit()
        self.sources.extend([older, newer, "kbver-pending-secret"])
        with self.conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO pending_changes (
                    source, source_record_id, change_type, before_json, after_json, diff_json,
                    risk_score, review_status, content_sha256
                ) VALUES ('cpic', 'kbver-pending-secret', 'insert', NULL, %s::jsonb, '{}'::jsonb, 40, 'pending', %s)
                """,
                ('{"recommendation_text": "%s"}' % SECRET_PENDING, "b" * 64),
            )
            cur.execute("SELECT to_regclass('public.clinvar_staging')")
            if cur.fetchone()[0] is not None:
                cur.execute(
                    """
                    INSERT INTO clinvar_staging (
                        clinvar_variation_id, gene_symbol, clinical_significance, content_sha256, raw_payload
                    ) VALUES (880000009901, 'GENE_V1', 'Pathogenic', %s, %s::jsonb)
                    ON CONFLICT (clinvar_variation_id) DO NOTHING
                    """,
                    ("c" * 64, '{"note": "%s"}' % SECRET_STAGING),
                )
        self.conn.commit()

        base, pinned, snapshot_id, generated_at, _snapshot_hash = resolve_report_base(
            older, database_url=self.url
        )
        self.assertEqual(pinned, older)
        self.assertEqual(snapshot_id, older)
        self.assertIn("GENE_V1", base[0]["genes"][0]["header"])
        rep = {
            "file": "historical.txt",
            "stats": {},
            "results": [],
            "knowledge_base": base,
            "knowledge_base_version_id": pinned,
            "generated_at": generated_at,
        }
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "report.html"
            generate_html_report(rep, str(out))
            html = out.read_text(encoding="utf-8")
        self.assertIn(older, html)
        self.assertIn("GENE_V1", html)
        self.assertNotIn("GENE_V2", html)
        self.assertNotIn(SECRET_PENDING, html)
        self.assertNotIn(SECRET_STAGING, html)
        self.assertIn(generated_at, html)
        again, _, _, _, _ = resolve_report_base(older, database_url=self.url)
        self.assertEqual(again[0]["genes"][0]["header"], base[0]["genes"][0]["header"])

        with self.conn.cursor() as cur:
            cur.execute("DELETE FROM pending_changes WHERE source_record_id = 'kbver-pending-secret'")
            cur.execute("SELECT to_regclass('public.clinvar_staging')")
            if cur.fetchone()[0] is not None:
                cur.execute("DELETE FROM clinvar_staging WHERE clinvar_variation_id = 880000009901")
        self.conn.commit()

    def _insert_min_version(self, version_id: str, gene_name: str, parent: str | None = None) -> None:
        from kb_version.schema import ensure_version_schema

        ensure_version_schema(self.conn)
        with self.conn.cursor() as cur:
            cur.execute("SELECT COALESCE(MAX(version_number), 0) + 1 FROM kb_version")
            number = int(cur.fetchone()[0])
            cur.execute(
                """
                INSERT INTO kb_version (
                    id, version_number, parent_version_id, snapshot_version_id,
                    reviewer_id, kind, source, source_record_id
                ) VALUES (%s, %s, %s, %s, 'reviewer-42', 'publication', 'cpic', %s)
                """,
                (version_id, number, parent, version_id, version_id),
            )
            cur.execute(
                """
                INSERT INTO kb_snapshot_entity (version_id, entity_type, entity_id, payload)
                VALUES
                    (%s, 'group', '1', %s::jsonb),
                    (%s, 'gene', '1', %s::jsonb)
                """,
                (
                    version_id,
                    '{"id": 1, "ord": 0, "group_name": "Synthetic", "source_file": "test", "intro": "", "interactions": []}',
                    version_id,
                    '{"id": 1, "group_id": 1, "ord": 0, "gene_num": 1, "gene_name": "%s", "header": "%s", "intro": ""}'
                    % (gene_name, gene_name),
                ),
            )


class ReportMetadataTest(unittest.TestCase):
    def test_default_report_keeps_a_version_field(self):
        from html_report import generate_html_report

        rep = {
            "file": "plain.txt",
            "stats": {"not_in_knowledge_base": 1, "matched": 0, "matched_annotation_only": 0, "no_genotype_match": 0},
            "results": [{"gene": "FAKEGENE1", "patient_result": "CT", "status": "not_in_knowledge_base"}],
        }
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "report.html"
            generate_html_report(rep, str(out))
            html = out.read_text(encoding="utf-8")
        self.assertIn('name="knowledge_base_version_id"', html)
        self.assertIn("unversioned", html)
        self.assertIn("missing_genes", html)
        self.assertIn("FAKEGENE1", html)


class RollbackAuthTest(unittest.TestCase):
    def test_rollback_requires_a_reviewer(self):
        try:
            from fastapi import FastAPI
            from fastapi.testclient import TestClient
        except ImportError:
            raise unittest.SkipTest("fastapi is not installed") from None
        from kb_version.api import get_rollback_service, router
        from review_queue.api import require_reviewer

        calls = []

        class Fake:
            def rollback(self, version_id, reviewer_id):
                calls.append((version_id, reviewer_id))
                return {
                    "knowledge_base_version_id": "new-version",
                    "rolled_back_to": version_id,
                    "parent_version_id": "old-version",
                    "version_number": 4,
                    "reviewer_id": reviewer_id,
                    "kind": "rollback",
                }

        app = FastAPI()
        app.include_router(router)
        client = TestClient(app)
        denied = client.post("/v1/knowledge_base/rollback/not-a-real-version")
        self.assertEqual(denied.status_code, 401)
        self.assertEqual(calls, [])
        app.dependency_overrides[require_reviewer] = lambda: "reviewer-7"
        app.dependency_overrides[get_rollback_service] = lambda: Fake()
        allowed = client.post("/v1/knowledge_base/rollback/version-1")
        self.assertEqual(allowed.status_code, 200)
        self.assertEqual(allowed.json()["reviewer_id"], "reviewer-7")
        self.assertEqual(allowed.json()["rolled_back_to"], "version-1")
        self.assertEqual(calls, [("version-1", "reviewer-7")])
        self.assertIsInstance(datetime.now(timezone.utc), datetime)
