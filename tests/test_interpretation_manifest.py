"""Report manifests name the inputs of one generation. They do not change it."""

from __future__ import annotations

import argparse
import hashlib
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
import interpreter
from interpretation_manifest import (
    ManifestValueError,
    build_interpretation_manifest,
    evidence_mapping_hash,
    rules_hash,
    sha256_canonical,
    source_revision,
)

PATIENT_MARKER = "MARKER-NOT-FOR-MANIFEST-7f3a"


def _report_base() -> list[dict]:
    return [{
        "group": "Synthetic",
        "file": "test",
        "intro": "",
        "genes": [{"num": 1, "header": "FAKEGENE1 — test", "intro": "", "sections": []}],
        "interactions": [],
    }]


def _stable(manifest: dict) -> dict:
    copied = dict(manifest)
    copied.pop("report_id", None)
    copied.pop("generated_at", None)
    return copied


class CanonicalHashTest(unittest.TestCase):
    def test_object_key_order_does_not_change_the_digest(self):
        first = sha256_canonical({"b": 1, "a": {"d": 2, "c": 3}})
        second = sha256_canonical({"a": {"c": 3, "d": 2}, "b": 1})
        self.assertEqual(first, second)
        self.assertEqual(len(first), 64)

    def test_sets_are_ordered_and_unsupported_values_fail(self):
        self.assertEqual(sha256_canonical({"genes": {"B", "A"}}), sha256_canonical({"genes": {"A", "B"}}))
        with self.assertRaises(ManifestValueError):
            sha256_canonical({"row": object()})
        with self.assertRaises(ManifestValueError):
            sha256_canonical(float("nan"))

    def test_rule_and_evidence_hashes_follow_the_live_objects(self):
        rules_before = rules_hash(interpreter)
        evidence_before = evidence_mapping_hash(interpreter)
        self.assertEqual(rules_hash(interpreter), rules_before)
        self.assertEqual(evidence_mapping_hash(interpreter), evidence_before)

        interpreter.KNOWN_VARIANTS["__phase1_probe__"] = ("A", "T")
        try:
            self.assertNotEqual(rules_hash(interpreter), rules_before)
            self.assertEqual(evidence_mapping_hash(interpreter), evidence_before)
        finally:
            del interpreter.KNOWN_VARIANTS["__phase1_probe__"]
        self.assertEqual(rules_hash(interpreter), rules_before)

        saved = interpreter._STAR_EVIDENCE["CYP2C19"]
        interpreter._STAR_EVIDENCE["CYP2C19"] = {"*2": "changed-for-test"}
        try:
            self.assertNotEqual(evidence_mapping_hash(interpreter), evidence_before)
            self.assertEqual(rules_hash(interpreter), rules_before)
        finally:
            interpreter._STAR_EVIDENCE["CYP2C19"] = saved
        self.assertEqual(evidence_mapping_hash(interpreter), evidence_before)


class SourceRevisionTest(unittest.TestCase):
    def test_dirty_or_failed_git_is_null(self):
        class Completed:
            def __init__(self, code, out):
                self.returncode = code
                self.stdout = out

        with patch("interpretation_manifest.subprocess.run", side_effect=[
            Completed(0, "a" * 40 + "\n"),
            Completed(0, " M src/interpreter.py\n"),
        ]):
            self.assertIsNone(source_revision(ROOT))
        with patch("interpretation_manifest.subprocess.run", side_effect=OSError("git missing")):
            self.assertIsNone(source_revision(ROOT))
        with patch("interpretation_manifest.subprocess.run", side_effect=[
            Completed(0, "a" * 40 + "\n"),
            Completed(0, ""),
        ]):
            self.assertEqual(source_revision(ROOT), "a" * 40)


class ReportManifestTest(unittest.TestCase):
    def _patient(self, folder: Path) -> Path:
        path = folder / "patient.txt"
        path.write_bytes(f"Ген: FAKEGENE1\nРезультат: CT {PATIENT_MARKER}\n".encode("utf-8"))
        return path

    def _run(self, src: Path, reports: Path, resolved):
        args = argparse.Namespace(file=str(src), kb_version=None)
        with patch.object(run, "REPORTS_DIR", reports), \
             patch("kb_version.report.resolve_report_base", return_value=resolved), \
             patch("genedb.enrich.attach_live_db", return_value=None):
            run.cmd_report(args)
        return json.loads((reports / "patient_report.json").read_text(encoding="utf-8"))

    def test_two_runs_match_except_id_and_timestamp(self):
        logical = str(uuid.uuid4())
        physical = str(uuid.uuid4())
        snapshot_hash = "cd" * 32
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            src = self._patient(folder)
            reports = folder / "reports"
            first = self._run(
                src,
                reports,
                (_report_base(), logical, physical, "2026-11-20T10:00:00+00:00", snapshot_hash),
            )
            second = self._run(
                src,
                reports,
                (_report_base(), logical, physical, "2026-11-20T11:00:00+00:00", snapshot_hash),
            )
        self.assertNotEqual(first["interpretation_manifest"]["report_id"], second["interpretation_manifest"]["report_id"])
        self.assertNotEqual(first["interpretation_manifest"]["generated_at"], second["interpretation_manifest"]["generated_at"])
        self.assertEqual(_stable(first["interpretation_manifest"]), _stable(second["interpretation_manifest"]))
        self.assertEqual(first["results"], second["results"])
        self.assertEqual(first["knowledge_base_version_id"], logical)
        self.assertEqual(first["knowledge_base_snapshot_id"], physical)

    def test_manifest_uses_file_bytes_report_ids_and_explicit_nulls(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            src = self._patient(folder)
            reports = folder / "reports"
            expected_input = hashlib.sha256(src.read_bytes()).hexdigest()
            saved = self._run(
                src,
                reports,
                (_report_base(), "unversioned", None, "2026-11-20T10:00:00+00:00", None),
            )
            html = (reports / "patient_report.html").read_text(encoding="utf-8")
        manifest = saved["interpretation_manifest"]
        self.assertEqual(manifest["manifest_version"], 1)
        self.assertEqual(manifest["generated_at"], saved["generated_at"])
        self.assertEqual(manifest["generated_at"], "2026-11-20T10:00:00+00:00")
        self.assertEqual(manifest["input_sha256"], expected_input)
        self.assertEqual(manifest["knowledge_base_version_id"], saved["knowledge_base_version_id"])
        self.assertIsNone(manifest["knowledge_base_snapshot_id"])
        self.assertIsNone(manifest["knowledge_base_snapshot_hash"])
        self.assertIsNone(manifest["parser"]["version"])
        self.assertEqual(manifest["parser"]["id"], "classic")
        self.assertEqual(manifest["rules_hash"], rules_hash(interpreter))
        self.assertEqual(manifest["evidence_mapping_hash"], evidence_mapping_hash(interpreter))
        revision = manifest["source_revision"]
        self.assertTrue(revision is None or (len(revision) == 40 and all(c in "0123456789abcdef" for c in revision)))
        rendered = json.dumps(manifest, ensure_ascii=False)
        self.assertNotIn(PATIENT_MARKER, rendered)
        self.assertNotIn("FAKEGENE1", rendered)
        self.assertNotIn("postgresql", rendered.lower())
        self.assertIn('name="knowledge_base_version_id" content="unversioned"', html)
        self.assertNotIn("interpretation_manifest", html)
        self.assertEqual(
            [key for key in saved if key != "interpretation_manifest"],
            ["file", "knowledge_base_version_id", "knowledge_base_snapshot_id", "generated_at", "genes_total", "stats", "results"],
        )

    def test_snapshot_hash_is_copied_and_not_invented(self):
        snapshot_hash = "ef" * 32
        logical = str(uuid.uuid4())
        physical = str(uuid.uuid4())
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            src = self._patient(folder)
            saved = self._run(
                src,
                folder / "reports",
                (_report_base(), logical, physical, "2026-11-20T10:00:00+00:00", snapshot_hash),
            )
            built = build_interpretation_manifest(
                interpreter=interpreter,
                input_path=src,
                generated_at="2026-11-20T10:00:00+00:00",
                knowledge_base_version_id=logical,
                knowledge_base_snapshot_id=physical,
                knowledge_base_snapshot_hash="not-a-digest",
                parser_id="classic",
                source_root=ROOT,
            )
        manifest = saved["interpretation_manifest"]
        self.assertEqual(manifest["knowledge_base_version_id"], logical)
        self.assertEqual(manifest["knowledge_base_snapshot_id"], physical)
        self.assertEqual(manifest["knowledge_base_snapshot_hash"], snapshot_hash)
        self.assertEqual(saved["knowledge_base_version_id"], logical)
        self.assertEqual(saved["knowledge_base_snapshot_id"], physical)
        self.assertIsNone(built["knowledge_base_snapshot_hash"])


if __name__ == "__main__":
    unittest.main()
