"""Review queue: scoring, dedup, ingestion hooks, and reviewer decisions."""

from __future__ import annotations

import asyncio
import json
import sys
import threading
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from migrate_to_pg import SCHEMA_SQL
from review_queue.diff import build_diff
from review_queue.errors import ReviewConflict, ReviewNotFound
from review_queue.policy import disposition
from review_queue.queue import MemoryReviewStore, PostgresReviewStore, apply_decision, enqueue_change
from review_queue.risk import WEIGHTS, score_diff
from review_queue.schema import PENDING_CHANGES_SQL
from tests.postgres_isolation import test_database_url
from tests.schema_fixture import initialize_test_database

CLINVAR_ID = 880000000901
CPIC_GUIDELINE_ID = 880000901
CPIC_RECOMMENDATION_ID = 880000911
CPIC_DRUG = "review-queue-test-drug"
SECRET = "SUPER_SECRET_CLINICAL_TEXT"


def _score(diff, change_type="update", source=None):
    return score_diff(diff, change_type=change_type, source=source)


def _field(before, after, name="clinical_significance"):
    return {"fields": {name: {"before": before, "after": after}}, "conflict": False}


class RiskScoreTest(unittest.TestCase):
    def test_each_category_uses_its_weight(self):
        benign = _score(_field("Benign", "Pathogenic"))
        self.assertEqual(benign["categories"], ["benign_to_pathogenic"])
        self.assertEqual(benign["score"], 50)

        other = _score(_field("Pathogenic", "Benign"))
        self.assertEqual(other["categories"], ["clinical_classification"])
        self.assertEqual(other["score"], 50)

        text = _score(_field("Use 10 mg", "Use 5 mg", "recommendation_text"))
        self.assertEqual(text, {"score": 40, "categories": ["recommendation_text"]})

        drug = _score(_field("warfarin", "codeine", "drugname"), source="cpic")
        self.assertEqual(drug["score"], 40)
        self.assertEqual(drug["categories"], ["gene_drug"])

        evidence = _score(_field("1A", "1B", "evidence_level"))
        self.assertEqual(evidence["score"], 30)
        self.assertIn("evidence_level", evidence["categories"])

        conflict = _score({"fields": {}, "conflict": True}, change_type="conflict")
        self.assertEqual(conflict["score"], 30)
        self.assertEqual(conflict["categories"], ["conflict"])

        metadata = _score(_field("Label", "Label ", "formatting"))
        self.assertEqual(metadata, {"score": 5, "categories": ["metadata"]})

    def test_categories_sum_and_metadata_does_not_mask_clinical_changes(self):
        diff = {
            "fields": {
                "clinical_significance": {"before": "Benign", "after": "Pathogenic"},
                "recommendation_text": {"before": "old", "after": "new"},
                "formatting": {"before": "A", "after": "A "},
            },
            "conflict": False,
        }
        scored = _score(diff)
        self.assertEqual(scored["categories"], ["benign_to_pathogenic", "recommendation_text"])
        self.assertEqual(scored["score"], 90)
        self.assertNotIn("metadata", scored["categories"])

    def test_gene_drug_evidence_and_conflict_stack(self):
        diff = {
            "fields": {
                "drugname": {"before": "warfarin", "after": "clopidogrel"},
                "evidence_level": {"before": "3", "after": "1A"},
            },
            "conflict": True,
        }
        scored = _score(diff, change_type="conflict", source="cpic")
        self.assertEqual(scored["score"], 40 + 30 + 30)
        self.assertEqual(scored["categories"], ["gene_drug", "evidence_level", "conflict"])

    def test_malformed_and_unknown_fields_are_not_metadata(self):
        self.assertEqual(_score(None)["categories"], ["unclassified"])
        self.assertEqual(_score("not-a-diff")["score"], WEIGHTS["unclassified"])
        self.assertEqual(_score({"fields": ["bad"]})["categories"], ["unclassified"])
        unknown = _score(_field("a", "b", "some_new_clinical_field"))
        self.assertEqual(unknown["categories"], ["unclassified"])
        self.assertEqual(disposition(unknown, "update"), "pending")
        self.assertEqual(disposition(_score(None), "update"), "pending")

    def test_whitespace_in_recommendation_text_stays_clinical(self):
        scored = _score(_field("Take with food", "Take with food ", "recommendation_text"))
        self.assertEqual(scored["categories"], ["recommendation_text"])
        self.assertEqual(disposition(scored, "update"), "pending")

    def test_metadata_whitelist_is_auto_accepted_and_not_published(self):
        scored = _score(_field("colour", "color", "spelling"))
        self.assertLess(scored["score"], 10)
        self.assertEqual(disposition(scored, "update"), "auto_accepted")
        clinical = _score(_field("Benign", "Pathogenic"))
        self.assertEqual(disposition(clinical, "update"), "pending")
        self.assertEqual(disposition(_score({"fields": {}, "conflict": True}, change_type="conflict"), "conflict"), "pending")


class DecisionRuleTest(unittest.TestCase):
    def test_same_reviewer_can_repeat_and_cannot_reverse(self):
        now = datetime(2026, 11, 19, tzinfo=timezone.utc)
        current = {"review_status": "pending", "reviewer_id": None}
        approved = apply_decision(current, "approved", "reviewer-42", now)
        self.assertEqual(approved["review_status"], "approved")
        self.assertEqual(approved["reviewer_id"], "reviewer-42")
        again = apply_decision(approved, "approved", "reviewer-42", now + timedelta(hours=1))
        self.assertIs(again, approved)
        with self.assertRaises(ReviewConflict):
            apply_decision(approved, "rejected", "reviewer-42", now)
        with self.assertRaises(ReviewConflict):
            apply_decision(approved, "approved", "someone-else", now)
        with self.assertRaises(ReviewConflict):
            apply_decision(current, "approved", "  ", now)


class ReviewDatabaseTest(unittest.TestCase):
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
        self.kb_before = self._kb_counts()
        self._cleanup()

    def tearDown(self):
        self._cleanup()
        self.assertEqual(self._kb_counts(), self.kb_before)

    def _kb_counts(self) -> dict[str, int]:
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

    def _cleanup(self):
        source_ids = [
            str(CLINVAR_ID),
            f"guideline:{CPIC_GUIDELINE_ID}",
            f"recommendation:{CPIC_RECOMMENDATION_ID}",
            "review-unit-meta",
            "review-unit-clinical",
            "review-unit-conflict",
            "review-unit-repeat",
        ]
        from kb_version.cleanup import delete_versions_for_sources

        delete_versions_for_sources(self.conn, source_ids + [f"review-unit-{name}" for name in ("low", "high", "mid", "meta", "clinical", "conflict", "repeat")])
        with self.conn.cursor() as cur:
            cur.execute("SELECT to_regclass('public.pending_changes')")
            if cur.fetchone()[0] is not None:
                cur.execute(
                    """
                    DELETE FROM pending_changes
                    WHERE source_record_id = ANY(%s)
                       OR source_record_id LIKE 'review-unit-%%'
                    """,
                    (source_ids,),
                )
            cur.execute("SELECT to_regclass('public.clinvar_staging')")
            if cur.fetchone()[0] is not None:
                cur.execute(
                    "DELETE FROM clinvar_staging WHERE clinvar_variation_id = %s",
                    (CLINVAR_ID,),
                )
            cur.execute("SELECT to_regclass('public.cpic_recommendation')")
            if cur.fetchone()[0] is not None:
                cur.execute(
                    "DELETE FROM cpic_recommendation WHERE recommendationid = %s",
                    (CPIC_RECOMMENDATION_ID,),
                )
                cur.execute("DELETE FROM cpic_guideline WHERE id = %s", (CPIC_GUIDELINE_ID,))
                cur.execute("DELETE FROM cpic_drug_sync WHERE drugname = %s", (CPIC_DRUG,))
        self.conn.commit()

    def test_schema_is_in_the_migration_and_is_not_dropped(self):
        self.assertIn("CREATE TABLE IF NOT EXISTS pending_changes", SCHEMA_SQL)
        self.assertIn("CREATE TABLE IF NOT EXISTS pending_changes", PENDING_CHANGES_SQL)
        self.assertNotIn("DROP TABLE IF EXISTS pending_changes", SCHEMA_SQL)
        self.assertIn("pending_changes_review_status_idx", PENDING_CHANGES_SQL)
        self.assertIn("risk_score DESC", PENDING_CHANGES_SQL)
        self.assertNotIn("INSERT INTO kb_", PENDING_CHANGES_SQL)

    def test_clinvar_upsert_queues_a_change_once_and_keeps_the_snapshot(self):
        from clinvar_ingest.schema import CLINVAR_STAGING_SQL
        from clinvar_ingest.upsert import upsert_records

        self.conn.execute(CLINVAR_STAGING_SQL)
        self.conn.commit()
        when = datetime(2026, 11, 19, 12, 0, tzinfo=timezone.utc)
        record = {
            "VariationID": str(CLINVAR_ID),
            "RCVaccession": "RCV-REVIEW",
            "GeneSymbol": "CYP2C19",
            "GeneID": "1557",
            "ClinicalSignificance": "Pathogenic",
            "ReviewStatus": "criteria provided, single submitter",
            "Assembly": "GRCh38",
        }
        stats = upsert_records(self.conn, [record], when)
        self.conn.commit()
        self.assertEqual(stats.inserted, 1)
        first = self._pending("clinvar", str(CLINVAR_ID))
        self.assertEqual(len(first), 1)
        item = first[0]
        self.assertEqual(item["change_type"], "insert")
        self.assertIsNone(item["before_json"])
        self.assertEqual(item["after_json"]["clinical_significance"], "Pathogenic")
        self.assertEqual(item["after_json"]["raw_payload"]["GeneSymbol"], "CYP2C19")
        self.assertIn("clinical_significance", item["diff_json"]["fields"])
        self.assertGreaterEqual(item["risk_score"], 50)
        self.assertEqual(item["review_status"], "pending")

        again = upsert_records(self.conn, [record], when + timedelta(days=1))
        self.conn.commit()
        self.assertEqual(again.unchanged, 1)
        self.assertEqual(len(self._pending("clinvar", str(CLINVAR_ID))), 1)

        revised = dict(record)
        revised["ClinicalSignificance"] = "Likely pathogenic"
        updated = upsert_records(self.conn, [revised], when + timedelta(days=2))
        self.conn.commit()
        self.assertEqual(updated.updated, 1)
        queued = self._pending("clinvar", str(CLINVAR_ID))
        self.assertEqual(len(queued), 2)
        changed = next(row for row in queued if row["change_type"] == "update")
        self.assertEqual(changed["before_json"]["clinical_significance"], "Pathogenic")
        self.assertEqual(changed["after_json"]["clinical_significance"], "Likely pathogenic")

    def test_duplicate_enqueue_is_idempotent_until_the_item_is_final(self):
        before = {"recommendation_text": "old", "drugname": "warfarin"}
        after = {"recommendation_text": "new", "drugname": "warfarin"}
        first = enqueue_change(
            self.conn,
            source="cpic",
            source_record_id="review-unit-repeat",
            change_type="update",
            before=before,
            after=after,
        )
        second = enqueue_change(
            self.conn,
            source="cpic",
            source_record_id="review-unit-repeat",
            change_type="update",
            before=before,
            after=after,
        )
        self.conn.commit()
        self.assertIsNotNone(first)
        self.assertIsNone(second)
        self.assertEqual(len(self._pending("cpic", "review-unit-repeat")), 1)
        store = PostgresReviewStore(self.url)
        store.decide(first, "rejected", "reviewer-42")
        third = enqueue_change(
            self.conn,
            source="cpic",
            source_record_id="review-unit-repeat",
            change_type="update",
            before=before,
            after=after,
        )
        self.conn.commit()
        self.assertIsNotNone(third)
        self.assertNotEqual(third, first)

    def test_metadata_is_auto_accepted_and_clinical_stays_pending(self):
        meta = enqueue_change(
            self.conn,
            source="cpic",
            source_record_id="review-unit-meta",
            change_type="update",
            before={"formatting": "Label"},
            after={"formatting": "Label "},
        )
        clinical = enqueue_change(
            self.conn,
            source="clinvar",
            source_record_id="review-unit-clinical",
            change_type="update",
            before={"clinical_significance": "Benign", "formatting": "A"},
            after={"clinical_significance": "Pathogenic", "formatting": "A "},
        )
        conflict = enqueue_change(
            self.conn,
            source="cpic",
            source_record_id="review-unit-conflict",
            change_type="conflict",
            before={"recommendation_text": "alpha"},
            after={"recommendation_text": "beta"},
        )
        self.conn.commit()
        meta_row = self._by_id(meta)
        self.assertEqual(meta_row["review_status"], "auto_accepted")
        self.assertEqual(meta_row["risk_score"], 5)
        clinical_row = self._by_id(clinical)
        self.assertEqual(clinical_row["review_status"], "pending")
        self.assertEqual(clinical_row["risk_score"], 50)
        conflict_row = self._by_id(conflict)
        self.assertEqual(conflict_row["review_status"], "pending")
        self.assertGreaterEqual(conflict_row["risk_score"], 70)
        pending_ids = {row["id"] for row in PostgresReviewStore(self.url).list_pending(limit=200, offset=0)}
        self.assertNotIn(meta, pending_ids)
        self.assertIn(clinical, pending_ids)

    def test_cpic_ingest_queues_guideline_and_recommendation_without_touching_kb(self):
        from cpic_ingest.pipeline import ingest_cpic

        class FakeClient:
            def __init__(self, guidelines, recommendations):
                self.guidelines = guidelines
                self.recommendations = recommendations

            async def fetch_guidelines(self):
                return self.guidelines

            async def fetch_recommendations(self, drugname):
                return self.recommendations.get(drugname, [])

            async def __aenter__(self):
                return self

            async def __aexit__(self, *exc):
                return False

            async def aclose(self):
                return None

        guideline = {
            "id": CPIC_GUIDELINE_ID,
            "version": 1,
            "clinpgxid": "PA-REVIEW",
            "name": "Review queue guideline",
            "url": "https://example.test/guideline",
            "drugs": [CPIC_DRUG],
            "publication": {"title": "Paper", "pmid": "1", "year": 2020},
        }
        recommendation = {
            "recommendationid": CPIC_RECOMMENDATION_ID,
            "lookupkey": {"CYP2C19": "Poor Metabolizer"},
            "drugname": CPIC_DRUG,
            "guidelinename": "Review queue guideline",
            "guidelineurl": "https://example.test/guideline",
            "recommendation": SECRET,
        }
        client = FakeClient([guideline], {CPIC_DRUG: [recommendation]})
        asyncio.run(ingest_cpic(self.url, drugs=[CPIC_DRUG], client=client))
        guidelines = self._pending("cpic", f"guideline:{CPIC_GUIDELINE_ID}")
        recommendations = self._pending("cpic", f"recommendation:{CPIC_RECOMMENDATION_ID}")
        self.assertEqual(len(guidelines), 1)
        self.assertEqual(guidelines[0]["change_type"], "insert")
        self.assertEqual(guidelines[0]["review_status"], "pending")
        self.assertEqual(len(recommendations), 1)
        self.assertEqual(recommendations[0]["after_json"]["raw_payload"]["recommendation"], SECRET)
        self.assertIn("raw_payload.recommendation", recommendations[0]["diff_json"]["fields"])
        self.assertGreaterEqual(recommendations[0]["risk_score"], 40)

        asyncio.run(ingest_cpic(self.url, drugs=[CPIC_DRUG], client=client))
        self.assertEqual(len(self._pending("cpic", f"guideline:{CPIC_GUIDELINE_ID}")), 1)
        self.assertEqual(len(self._pending("cpic", f"recommendation:{CPIC_RECOMMENDATION_ID}")), 1)

    def test_approve_records_the_reviewer_and_does_not_change_the_knowledge_base(self):
        from clinvar_ingest.schema import CLINVAR_STAGING_SQL
        from clinvar_ingest.upsert import upsert_records

        self.conn.execute(CLINVAR_STAGING_SQL)
        self.conn.commit()
        record = {
            "VariationID": str(CLINVAR_ID),
            "GeneSymbol": "CYP2C19",
            "GeneID": "1557",
            "ClinicalSignificance": "Benign",
        }
        upsert_records(self.conn, [record], datetime(2026, 11, 19, tzinfo=timezone.utc))
        revised = dict(record)
        revised["ClinicalSignificance"] = "Pathogenic"
        upsert_records(self.conn, [revised], datetime(2026, 11, 20, tzinfo=timezone.utc))
        self.conn.commit()
        pending = [row for row in self._pending("clinvar", str(CLINVAR_ID)) if row["change_type"] == "update"]
        self.assertEqual(len(pending), 1)
        change_id = pending[0]["id"]
        before_snapshot = pending[0]["before_json"]
        after_snapshot = pending[0]["after_json"]
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT content_sha256 FROM clinvar_staging WHERE clinvar_variation_id = %s",
                (CLINVAR_ID,),
            )
            staged_hash = cur.fetchone()[0]
        store = PostgresReviewStore(self.url)
        with self.assertLogs("review_queue", level="INFO") as logs:
            approved = store.decide(change_id, "approved", "reviewer-42")
        self.assertEqual(approved["review_status"], "approved")
        self.assertEqual(approved["reviewer_id"], "reviewer-42")
        self.assertIsNotNone(approved["reviewed_at"])
        self.assertEqual(approved["before_json"], before_snapshot)
        self.assertEqual(approved["after_json"], after_snapshot)
        logged = "\n".join(logs.output)
        self.assertIn("reviewer-42", logged)
        self.assertNotIn("Pathogenic", logged)
        self.assertNotIn(SECRET, logged)
        repeated = store.decide(change_id, "approved", "reviewer-42")
        self.assertEqual(repeated["reviewed_at"], approved["reviewed_at"])
        with self.assertRaises(ReviewConflict):
            store.decide(change_id, "rejected", "reviewer-42")
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT content_sha256, clinical_significance FROM clinvar_staging WHERE clinvar_variation_id = %s",
                (CLINVAR_ID,),
            )
            stored_hash, significance = cur.fetchone()
        self.assertEqual(stored_hash, staged_hash)
        self.assertEqual(significance, "Pathogenic")
        self.assertEqual(self._kb_counts(), self.kb_before)
        with self.assertRaises(ReviewNotFound):
            store.decide(str(uuid.uuid4()), "approved", "reviewer-42")

    def test_concurrent_reviewers_keep_a_single_decision(self):
        change_id = enqueue_change(
            self.conn,
            source="cpic",
            source_record_id="review-unit-conflict",
            change_type="update",
            before={"evidence_level": "3"},
            after={"evidence_level": "1A"},
        )
        self.conn.commit()
        store = PostgresReviewStore(self.url)
        barrier = threading.Barrier(2)
        outcomes: list[tuple[str, str]] = []

        def worker(status, reviewer):
            barrier.wait(timeout=10)
            try:
                saved = store.decide(change_id, status, reviewer)
                outcomes.append(("ok", saved["review_status"]))
            except ReviewConflict:
                outcomes.append(("conflict", status))

        threads = [
            threading.Thread(target=worker, args=("approved", "reviewer-a")),
            threading.Thread(target=worker, args=("rejected", "reviewer-b")),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=20)
            self.assertFalse(thread.is_alive())
        self.assertEqual(sorted(kind for kind, _status in outcomes), ["conflict", "ok"])
        saved = store.get(change_id)
        self.assertIn(saved["review_status"], {"approved", "rejected"})
        self.assertIn(saved["reviewer_id"], {"reviewer-a", "reviewer-b"})
        self.assertEqual(saved["before_json"]["evidence_level"], "3")
        self.assertEqual(saved["after_json"]["evidence_level"], "1A")

    def test_queue_orders_by_risk_score(self):
        low = enqueue_change(
            self.conn,
            source="cpic",
            source_record_id="review-unit-low",
            change_type="update",
            before={"evidence_level": "4"},
            after={"evidence_level": "3"},
        )
        high = enqueue_change(
            self.conn,
            source="clinvar",
            source_record_id="review-unit-high",
            change_type="update",
            before={"clinical_significance": "Likely benign"},
            after={"clinical_significance": "Likely pathogenic"},
        )
        mid = enqueue_change(
            self.conn,
            source="cpic",
            source_record_id="review-unit-mid",
            change_type="update",
            before={"recommendation_text": "one"},
            after={"recommendation_text": "two"},
        )
        self.conn.commit()
        with self.conn.cursor() as cur:
            cur.execute(
                """
                SELECT id::text
                FROM pending_changes
                WHERE id = ANY(%s::uuid[])
                ORDER BY risk_score DESC, created_at ASC
                """,
                ([high, mid, low],),
            )
            ordered = [row[0] for row in cur.fetchall()]
        self.assertEqual(ordered, [high, mid, low])
        self.assertEqual(build_diff({"a": 1}, {"a": 1})["fields"], {})

    def _pending(self, source: str, source_record_id: str) -> list[dict]:
        with self.conn.cursor() as cur:
            cur.execute(
                """
                SELECT id::text, change_type, before_json, after_json, diff_json,
                       risk_score, review_status
                FROM pending_changes
                WHERE source = %s AND source_record_id = %s
                ORDER BY created_at ASC
                """,
                (source, source_record_id),
            )
            rows = []
            for row in cur.fetchall():
                rows.append(
                    {
                        "id": row[0],
                        "change_type": row[1],
                        "before_json": row[2],
                        "after_json": row[3],
                        "diff_json": row[4],
                        "risk_score": int(row[5]),
                        "review_status": row[6],
                    }
                )
            return rows

    def _by_id(self, change_id: str) -> dict:
        with self.conn.cursor() as cur:
            cur.execute(
                """
                SELECT review_status, risk_score
                FROM pending_changes
                WHERE id = %s
                """,
                (change_id,),
            )
            status, score = cur.fetchone()
        return {"review_status": status, "risk_score": int(score)}


class ReviewApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from fastapi import FastAPI
            from fastapi.testclient import TestClient
        except ImportError:
            raise unittest.SkipTest("fastapi is not installed") from None
        from review_queue.api import get_review_store, require_reviewer, router

        cls.FastAPI = FastAPI
        cls.TestClient = TestClient
        cls.get_review_store = get_review_store
        cls.require_reviewer = require_reviewer
        cls.router = router

    def setUp(self):
        self.store = MemoryReviewStore()
        now = datetime(2026, 11, 19, 12, 0, tzinfo=timezone.utc)
        self.low = self.store.add(self._item("low", 30, now))
        self.high = self.store.add(self._item("high", 90, now + timedelta(minutes=1)))
        self.mid = self.store.add(self._item("mid", 40, now + timedelta(minutes=2)))
        app = self.FastAPI()
        app.include_router(self.router)
        app.dependency_overrides[self.__class__.get_review_store] = lambda: self.store
        app.dependency_overrides[self.__class__.require_reviewer] = lambda: "reviewer-42"
        self.client = self.TestClient(app)

    def _item(self, name, score, created):
        return {
            "id": str(uuid.uuid4()),
            "source": "cpic",
            "source_record_id": f"review-api-{name}",
            "change_type": "update",
            "before_json": {"recommendation_text": "before"},
            "after_json": {"recommendation_text": SECRET},
            "diff_json": {"fields": {"recommendation_text": {"before": "before", "after": SECRET}}},
            "risk_score": score,
            "review_status": "pending",
            "content_sha256": "a" * 64,
            "created_at": created,
            "reviewer_id": None,
            "reviewed_at": None,
        }

    def test_queue_is_ordered_and_detail_shows_the_diff(self):
        listed = self.client.get("/v1/review/queue")
        self.assertEqual(listed.status_code, 200)
        ids = [item["id"] for item in listed.json()["items"]]
        self.assertEqual(ids, [self.high["id"], self.mid["id"], self.low["id"]])
        page = self.client.get("/v1/review/queue", params={"limit": 1, "offset": 1})
        self.assertEqual([item["id"] for item in page.json()["items"]], [self.mid["id"]])
        detail = self.client.get(f"/v1/review/queue/{self.high['id']}")
        self.assertEqual(detail.status_code, 200)
        body = detail.json()
        self.assertEqual(body["before_json"]["recommendation_text"], "before")
        self.assertEqual(body["after_json"]["recommendation_text"], SECRET)
        self.assertEqual(body["diff_json"]["fields"]["recommendation_text"]["after"], SECRET)
        self.assertEqual(body["risk_score"], 90)

    def test_approve_and_reject_use_the_authenticated_reviewer(self):
        approved = self.client.post(f"/v1/review/queue/{self.high['id']}/approve")
        self.assertEqual(approved.status_code, 200)
        self.assertEqual(approved.json()["review_status"], "approved")
        self.assertEqual(approved.json()["reviewer_id"], "reviewer-42")
        self.assertIsNotNone(approved.json()["reviewed_at"])
        self.assertNotIn("published", approved.json())
        repeat = self.client.post(f"/v1/review/queue/{self.high['id']}/approve")
        self.assertEqual(repeat.status_code, 200)
        self.assertEqual(repeat.json()["reviewed_at"], approved.json()["reviewed_at"])
        reverse = self.client.post(f"/v1/review/queue/{self.high['id']}/reject")
        self.assertEqual(reverse.status_code, 409)
        rejected = self.client.post(f"/v1/review/queue/{self.mid['id']}/reject")
        self.assertEqual(rejected.status_code, 200)
        self.assertEqual(rejected.json()["review_status"], "rejected")
        self.assertEqual(rejected.json()["reviewer_id"], "reviewer-42")
        self.assertEqual(rejected.json()["after_json"]["recommendation_text"], SECRET)
        missing = self.client.post(f"/v1/review/queue/{uuid.uuid4()}/approve")
        self.assertEqual(missing.status_code, 404)
        self.assertNotIn(SECRET, missing.text)

    def test_unknown_reviewer_is_rejected_and_database_errors_are_explicit(self):
        app = self.FastAPI()
        app.include_router(self.router)
        app.dependency_overrides[self.__class__.get_review_store] = lambda: self.store
        client = self.TestClient(app)
        with patch.dict("os.environ", {"REVIEWER_API_KEYS": json.dumps({"known-key": "reviewer-7"})}):
            missing = client.get("/v1/review/queue")
            wrong = client.get("/v1/review/queue", headers={"X-API-Key": "other-key"})
            allowed = client.get("/v1/review/queue", headers={"X-API-Key": "known-key"})
        self.assertEqual(missing.status_code, 401)
        self.assertEqual(wrong.status_code, 401)
        self.assertEqual(allowed.status_code, 200)
        self.assertNotIn("known-key", missing.text)
        with patch("review_queue.api.knowledge_database_url", return_value=""):
            unconfigured = self.FastAPI()
            unconfigured.include_router(self.router)
            unconfigured.dependency_overrides[self.__class__.require_reviewer] = lambda: "reviewer-42"
            bare = self.TestClient(unconfigured)
            response = bare.get("/v1/review/queue")
        self.assertEqual(response.status_code, 503)


class GatewayRouteTest(unittest.TestCase):
    def test_review_routes_are_mounted(self):
        gateway = str(ROOT / "gateway")
        sys.path.insert(0, gateway)
        previous_app = {name: module for name, module in sys.modules.items() if name == "app" or name.startswith("app.")}
        if "app" in sys.modules and not hasattr(sys.modules["app"], "__path__"):
            del sys.modules["app"]
        try:
            try:
                from app.main import create_app
            except ImportError:
                raise unittest.SkipTest("gateway dependencies are not installed") from None
            paths = set()
            for route in create_app().routes:
                original = getattr(route, "original_router", None)
                if original is None:
                    continue
                paths.update(getattr(child, "path", "") for child in original.routes)
        finally:
            if gateway in sys.path:
                sys.path.remove(gateway)
            for name in list(sys.modules):
                if name == "app" or name.startswith("app."):
                    del sys.modules[name]
            sys.modules.update(previous_app)
        self.assertIn("/v1/review/queue", paths)
        self.assertIn("/v1/review/queue/{change_id}/approve", paths)
        self.assertIn("/v1/review/queue/{change_id}/reject", paths)
        self.assertIn("/v1/knowledge_base/rollback/{version_id}", paths)


if __name__ == "__main__":
    unittest.main()
