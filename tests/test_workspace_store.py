"""Conformance tests for local-first Workspace persistence."""
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from workspace_store import WorkspaceError, WorkspaceStore


class WorkspaceStoreTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "workspace.sqlite3"
        self.store = WorkspaceStore(self.database)

    def test_project_file_import_and_history_survive_reopen(self):
        project = self.store.create_project("Research cohort")
        file_id = self.store.register_file(
            project, str(Path(self.temp.name) / "sample.vcf"),
            media_type="text/vcf", byte_size=123, sha256="a" * 64)
        self.assertEqual(file_id, self.store.register_file(
            project, str(Path(self.temp.name) / "sample.vcf"),
            media_type="text/vcf", byte_size=123, sha256="a" * 64))
        import_id = self.store.create_import(project, file_id)
        self.store.transition_import(import_id, "VALIDATING")
        self.store.transition_import(import_id, "READY", report={"records": 3})

        reopened = WorkspaceStore(self.database)
        events = reopened.list_history(project)
        self.assertGreaterEqual(len(events), 4)
        self.assertEqual(events[0]["event_type"], "ready")
        self.assertTrue(any(event["entity_id"] == import_id for event in events))

    def test_import_transition_graph_and_failure_reason(self):
        project = self.store.create_project("P")
        file_id = self.store.register_file(
            project, str(Path(self.temp.name) / "x.vcf"),
            media_type="text/vcf", byte_size=0, sha256="b" * 64)
        import_id = self.store.create_import(project, file_id)
        with self.assertRaises(WorkspaceError):
            self.store.transition_import(import_id, "READY")
        with self.assertRaises(WorkspaceError):
            self.store.transition_import(import_id, "FAILED")
        self.store.transition_import(import_id, "FAILED", reason_code="PARSER_ERROR")
        with self.assertRaises(WorkspaceError):
            self.store.transition_import(import_id, "VALIDATING")

    def test_run_result_provenance_and_exports(self):
        project = self.store.create_project("P")
        operation = self.store.create_operation(
            "vcf-normalize", "2.1.0", {"left_align": True, "reference": "GRCh38"})
        run = self.store.create_run(
            project, operation, reference_release_id="11111111-1111-4111-8111-111111111111",
            run_manifest_id="22222222-2222-4222-8222-222222222222")
        with self.assertRaises(WorkspaceError):
            self.store.create_result_set(run)
        self.store.transition_run(run, "READY")
        self.store.transition_run(run, "RUNNING")
        result_set = self.store.create_result_set(run, schema_version="genomiq-result-v1")
        item = self.store.add_result_item(
            result_set, 0, {"normalized": True, "count": 0},
            subject_object_id="33333333-3333-4333-8333-333333333333",
            provenance={"assertion_ids": ["44444444-4444-4444-8444-444444444444"],
                        "source": "fixture"}, warnings=["REFERENCE_LIMITED"])
        self.store.transition_run(run, "SUCCEEDED")

        restored = self.store.get_result_set(result_set)
        self.assertEqual(restored["items"][0]["result_item_id"], item)
        self.assertEqual(restored["items"][0]["value"]["count"], 0)
        self.assertEqual(restored["items"][0]["warnings"], ["REFERENCE_LIMITED"])
        exported = json.loads(self.store.export_json(result_set))
        self.assertEqual(exported["reference_release_id"],
                         "11111111-1111-4111-8111-111111111111")
        tsv = self.store.export_tsv(result_set)
        self.assertIn("provenance_json", tsv.splitlines()[0])
        self.assertIn("REFERENCE_LIMITED", tsv)

    def test_run_state_machine_requires_reason_for_blocked_or_failed(self):
        project = self.store.create_project("P")
        operation = self.store.create_operation("annotate", "1", {})
        run = self.store.create_run(project, operation)
        with self.assertRaises(WorkspaceError):
            self.store.transition_run(run, "BLOCKED")
        self.store.transition_run(run, "BLOCKED", reason_code="RELEASE_UNAVAILABLE")
        with self.assertRaises(WorkspaceError):
            self.store.transition_run(run, "RUNNING")

    def test_result_items_and_history_are_append_only(self):
        project = self.store.create_project("P")
        operation = self.store.create_operation("tool", "1", {})
        run = self.store.create_run(project, operation)
        self.store.transition_run(run, "READY")
        self.store.transition_run(run, "RUNNING")
        result_set = self.store.create_result_set(run)
        item = self.store.add_result_item(result_set, 0, {"value": 1})
        with sqlite3.connect(self.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE workspace_result_item SET value_json='{}' WHERE result_item_id=?",
                           (item,))
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM workspace_result_item WHERE result_item_id=?", (item,))
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM workspace_history_event")

    def test_invalid_digest_and_non_json_values_are_rejected(self):
        project = self.store.create_project("P")
        with self.assertRaises(WorkspaceError):
            self.store.register_file(project, "/tmp/x", media_type="text/plain",
                                     byte_size=1, sha256="not-a-digest")
        with self.assertRaises(WorkspaceError):
            self.store.create_operation("tool", "1", {"bad": float("nan")})


if __name__ == "__main__":
    unittest.main()
