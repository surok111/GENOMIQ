"""Historical reports stay on one snapshot and do not read the live gene store."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import run
from kb_version.errors import InvalidVersionId, SnapshotIntegrityError, VersionNotFound
from kb_version.report import canonical_version_id, resolve_report_base
from kb_version.snapshot import load_versioned_base, validate_snapshot_entities


def _empty_grouped() -> dict[str, list]:
    return {name: [] for name in ("group", "gene", "section", "genotype", "pgx", "recommendation")}


def _linked_snapshot() -> dict[str, list]:
    grouped = _empty_grouped()
    grouped["group"] = [{"id": 1, "group_name": "Synthetic", "source_file": "test", "intro": "", "interactions": []}]
    grouped["gene"] = [{"id": 7, "group_id": 1, "header": "FAKEGENE1 — test", "intro": ""}]
    grouped["section"] = [{"id": 3, "gene_id": 7, "code": "", "title": "Notes", "body_text": ""}]
    grouped["genotype"] = [{"id": 4, "section_id": 3, "table_ord": 0, "row_ord": 0, "headers": [], "genotype": "CT"}]
    grouped["pgx"] = [{"id": 5, "section_id": 3, "table_ord": 0, "row_ord": 0, "headers": [], "row_data": {}}]
    grouped["recommendation"] = [{"id": 6, "section_id": 3, "ord": 0, "body": "Monitor therapy"}]
    return grouped


def _report_base() -> list[dict]:
    return [{
        "group": "Synthetic",
        "file": "test",
        "intro": "",
        "genes": [{"num": 1, "header": "FAKEGENE1 — test", "intro": "", "sections": []}],
        "interactions": [],
    }]


class SnapshotValidationTest(unittest.TestCase):
    def test_blank_version_is_rejected_without_a_database_call(self):
        self.assertIsNone(canonical_version_id(None))
        with patch("psycopg.connect") as connect:
            for value in ("", "   ", "\t"):
                with self.assertRaises(InvalidVersionId):
                    resolve_report_base(value, database_url="postgresql://user:local-test@localhost/kb")
            with self.assertRaises(InvalidVersionId):
                canonical_version_id("not-a-uuid")
            connect.assert_not_called()

    def test_unknown_version_fails_before_assembly(self):
        with patch("kb_version.snapshot.get_version", return_value=None), \
             patch("kb_version.snapshot.load_entities") as load:
            with self.assertRaises(VersionNotFound):
                load_versioned_base(object(), str(uuid.uuid4()))
        load.assert_not_called()

    def test_orphaned_records_fail_and_a_linked_snapshot_loads(self):
        grouped = _linked_snapshot()
        validate_snapshot_entities(grouped)
        grouped["gene"].append({"id": 8, "group_id": 99, "header": "ORPHAN"})
        with self.assertRaises(SnapshotIntegrityError):
            validate_snapshot_entities(grouped)

        for entity_type, row in (
            ("section", {"id": 9, "gene_id": 99}),
            ("genotype", {"id": 10, "section_id": 99}),
            ("pgx", {"id": 11, "section_id": 99}),
            ("recommendation", {"id": 12, "section_id": 99}),
        ):
            broken = _linked_snapshot()
            broken[entity_type].append(row)
            with self.assertRaises(SnapshotIntegrityError):
                validate_snapshot_entities(broken)

        mismatched = _linked_snapshot()
        mismatched["gene"][0]["group_id"] = "1"
        with self.assertRaises(SnapshotIntegrityError):
            validate_snapshot_entities(mismatched)

        logical = str(uuid.uuid4())
        physical = str(uuid.uuid4())
        version = {"id": logical, "snapshot_version_id": physical}
        with patch("kb_version.snapshot.get_version", return_value=version), \
             patch("kb_version.snapshot.load_entities", return_value=_linked_snapshot()) as load:
            base, loaded = load_versioned_base(object(), logical)
        self.assertEqual(load.call_args.args[1], physical)
        self.assertNotEqual(physical, logical)
        self.assertEqual(loaded["id"], logical)
        self.assertEqual(loaded["snapshot_version_id"], physical)
        self.assertEqual(base[0]["genes"][0]["header"], "FAKEGENE1 — test")
        self.assertIn("Monitor therapy", base[0]["genes"][0]["sections"][0]["bullets"])

    def test_whitespace_ids_survive_assembly_and_unrelated_types_do_not(self):
        grouped = _empty_grouped()
        grouped["group"] = [{
            "id": " 1 ",
            "group_name": "Synthetic",
            "source_file": "test",
            "intro": "",
            "interactions": [],
        }]
        grouped["gene"] = [{
            "id": " 7 ",
            "group_id": "1",
            "header": "PADDEDGENE — test",
            "intro": "",
        }]
        grouped["section"] = [{"id": " 3 ", "gene_id": "7", "code": "", "title": "Notes", "body_text": ""}]
        grouped["recommendation"] = [{"id": " 6 ", "section_id": "3", "ord": 0, "body": "Keep this recommendation"}]
        logical = str(uuid.uuid4())
        version = {"id": logical, "snapshot_version_id": logical}
        with patch("kb_version.snapshot.get_version", return_value=version), \
             patch("kb_version.snapshot.load_entities", return_value=grouped):
            base, _loaded = load_versioned_base(object(), logical)
        self.assertEqual(base[0]["genes"][0]["header"], "PADDEDGENE — test")
        self.assertEqual(base[0]["genes"][0]["sections"][0]["bullets"], ["Keep this recommendation"])

        incompatible = _linked_snapshot()
        incompatible["group"][0]["id"] = 1
        incompatible["gene"][0]["group_id"] = "1"
        with patch("kb_version.snapshot.get_version", return_value=version), \
             patch("kb_version.snapshot.load_entities", return_value=incompatible):
            with self.assertRaises(SnapshotIntegrityError):
                load_versioned_base(object(), logical)

    def test_empty_child_collections_are_accepted_and_an_empty_snapshot_is_missing(self):
        grouped = _empty_grouped()
        grouped["group"] = [{
            "id": 1,
            "group_name": "Only",
            "source_file": "test",
            "intro": "",
            "interactions": [],
        }]
        grouped["gene"] = [{"id": 2, "group_id": 1, "header": "ONLYGENE — test", "intro": ""}]
        validate_snapshot_entities(grouped)
        logical = str(uuid.uuid4())
        version = {"id": logical, "snapshot_version_id": logical}
        with patch("kb_version.snapshot.get_version", return_value=version), \
             patch("kb_version.snapshot.load_entities", return_value=grouped):
            base, _loaded = load_versioned_base(object(), logical)
        self.assertEqual(base[0]["genes"][0]["header"], "ONLYGENE — test")
        self.assertEqual(base[0]["genes"][0]["sections"], [])

        with patch("kb_version.snapshot.get_version", return_value=version), \
             patch("kb_version.snapshot.load_entities", return_value=_empty_grouped()):
            with self.assertRaises(VersionNotFound):
                load_versioned_base(object(), logical)

    def test_resolve_returns_ids_from_the_version_row(self):
        logical = str(uuid.uuid4())
        physical = str(uuid.uuid4())
        version = {"id": logical, "snapshot_version_id": physical}

        class Connected:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        with patch("psycopg.connect", return_value=Connected()), \
             patch("kb_version.report.load_versioned_base", return_value=(_report_base(), version)), \
             patch("kb_version.report.snapshot_hash", return_value="ab" * 32) as digest:
            _base, version_id, snapshot_id, _generated, snapshot_hash = resolve_report_base(
                logical.upper(),
                database_url="postgresql://user:local-test@localhost/kb",
            )
        digest.assert_called_once()
        self.assertEqual(digest.call_args.args[1], physical)
        self.assertEqual(version_id, logical)
        self.assertEqual(snapshot_id, physical)
        self.assertEqual(snapshot_hash, "ab" * 32)


class ReportCommandTest(unittest.TestCase):
    def test_redirected_cp1251_report_writes_both_files(self):
        import io

        with tempfile.TemporaryDirectory() as tmp, io.TextIOWrapper(io.BytesIO(), encoding="cp1251") as out:
            folder = Path(tmp)
            args = argparse.Namespace(file=str(self._patient(folder)), kb_version=None)
            with patch.object(run, "REPORTS_DIR", folder), patch.object(sys, "stdout", out), \
                    patch("genedb.enrich.attach_live_db"), \
                    patch("kb_version.report.resolve_report_base",
                          return_value=(_report_base(), None, None, "2026-11-19T18:00:00+00:00")):
                run.cmd_report(args)
            self.assertTrue((folder / "patient_report.json").is_file())
            self.assertTrue((folder / "patient_report.html").is_file())

    def _patient(self, folder: Path) -> Path:
        path = folder / "patient.txt"
        path.write_text("Ген: FAKEGENE1\nРезультат: CT\n", encoding="utf-8")
        return path

    def test_historical_report_skips_live_enrichment_and_records_both_ids(self):
        logical = str(uuid.uuid4())
        physical = str(uuid.uuid4())
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            src = self._patient(folder)
            reports = folder / "reports"
            args = argparse.Namespace(file=str(src), kb_version=logical)
            with patch.object(run, "REPORTS_DIR", reports), \
                 patch(
                     "kb_version.report.resolve_report_base",
                     return_value=(_report_base(), logical, physical, "2026-11-19T18:00:00+00:00"),
                 ), \
                 patch("genedb.enrich.attach_live_db") as enrich:
                run.cmd_report(args)
            enrich.assert_not_called()
            saved = json.loads((reports / "patient_report.json").read_text(encoding="utf-8"))
            html = (reports / "patient_report.html").read_text(encoding="utf-8")
        self.assertEqual(saved["knowledge_base_version_id"], logical)
        self.assertEqual(saved["knowledge_base_snapshot_id"], physical)
        self.assertNotIn("live_db", json.dumps(saved["results"]))
        self.assertIn(f'name="knowledge_base_version_id" content="{logical}"', html)
        self.assertIn(f'name="knowledge_base_snapshot_id" content="{physical}"', html)
        self.assertNotIn("OMIM", html)

    def test_live_report_still_calls_enrichment(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            src = self._patient(folder)
            reports = folder / "reports"
            args = argparse.Namespace(file=str(src), kb_version=None)
            with patch.object(run, "REPORTS_DIR", reports), \
                 patch(
                     "kb_version.report.resolve_report_base",
                     return_value=(_report_base(), "unversioned", None, "2026-11-19T18:00:00+00:00"),
                 ), \
                 patch("genedb.enrich.attach_live_db", return_value=None) as enrich:
                run.cmd_report(args)
            enrich.assert_called_once()
            saved = json.loads((reports / "patient_report.json").read_text(encoding="utf-8"))
            html = (reports / "patient_report.html").read_text(encoding="utf-8")
        self.assertEqual(saved["knowledge_base_version_id"], "unversioned")
        self.assertIsNone(saved["knowledge_base_snapshot_id"])
        self.assertIn('name="knowledge_base_version_id" content="unversioned"', html)
        self.assertNotIn("knowledge_base_snapshot_id", html)

    def test_invalid_version_does_not_write_a_report(self):
        cases = (
            ("   ", None),
            (str(uuid.uuid4()), VersionNotFound("missing")),
            (str(uuid.uuid4()), SnapshotIntegrityError("Knowledge base snapshot is incomplete: gene:8")),
        )
        for version, error in cases:
            with self.subTest(version=version, error=type(error).__name__ if error else "blank"):
                with tempfile.TemporaryDirectory() as tmp:
                    folder = Path(tmp)
                    src = self._patient(folder)
                    reports = folder / "reports"
                    args = argparse.Namespace(file=str(src), kb_version=version)
                    with patch.object(run, "REPORTS_DIR", reports), \
                         patch("psycopg.connect") as connect:
                        if error is None:
                            with self.assertRaises(SystemExit) as caught:
                                run.cmd_report(args)
                            connect.assert_not_called()
                        else:
                            with patch("kb_version.report.resolve_report_base", side_effect=error):
                                with self.assertRaises(SystemExit) as caught:
                                    run.cmd_report(args)
                    self.assertEqual(caught.exception.code, 1)
                    self.assertFalse((reports / "patient_report.json").exists())
                    self.assertFalse((reports / "patient_report.html").exists())
