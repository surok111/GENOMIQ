"""Contract tests for the local VEP adapter; no VEP binary or network required."""
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json
import subprocess
import unittest
from unittest.mock import patch

from annotation import local_vep, vep

VERSION_OUTPUT = b"Versions:\n  ensembl-vep : 116.0\n  ensembl : 116\n"


class LocalVepTest(unittest.TestCase):
    def setUp(self):
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        root = Path(self.folder.name)
        self.cache = root / "cache"
        (self.cache / "homo_sapiens" / "116_GRCh38").mkdir(parents=True)
        self.fasta = root / "reference.fa"
        self.fasta.write_text(">1\nACGT\n", encoding="ascii")
        self.executable = root / "vep"
        self.executable.write_text("#!/bin/sh\nexit 0\n", encoding="ascii")
        self.executable.chmod(0o755)
        self.config = local_vep.Config(
            executable=str(self.executable),
            cache_dir=self.cache,
            cache_release="116",
            fasta_path=self.fasta,
        )
        self.edit = SimpleNamespace(
            reference=SimpleNamespace(
                assembly="GRCh38", contig="chr1", sequence_sha256="a" * 64,
            ),
            start=2, end=3, ref="C", alt="G",
        )
        self.row = {
            "assembly_name": "GRCh38", "seq_region_name": "1",
            "start": 3, "end": 3, "strand": 1, "allele_string": "C/G",
            "transcript_consequences": [{
                "variant_allele": "G", "consequence_terms": ["missense_variant"],
                "gene_id": "ENSG000001", "transcript_id": "ENST000001",
                "mane_select": "NM_000001.1",
            }],
            "colocated_variants": [{
                "seq_region_name": "1", "start": 3, "end": 3, "strand": 1,
                "allele_string": "C/G", "id": "rs-test",
                "frequencies": {"G": {"eur": 0.12}}, "somatic": 1,
            }],
        }

    def _completed(self, args, returncode=0, stdout=b"", stderr=b""):
        return subprocess.CompletedProcess(args, returncode, stdout, stderr)

    def test_fetch_runs_offline_with_explicit_cache_and_region_input(self):
        calls = []

        def run(args, **kwargs):
            calls.append((args, kwargs))
            if args[-1] == "--help":
                return self._completed(args, stdout=VERSION_OUTPUT)
            return self._completed(args, stdout=(json.dumps(self.row) + "\n").encode())

        with patch("annotation.local_vep.subprocess.run", side_effect=run):
            artifact = local_vep.fetch(self.edit, self.config)

        command, kwargs = calls[-1]
        self.assertIn("--offline", command)
        self.assertIn("--cache", command)
        self.assertIn("--cache_version", command)
        self.assertEqual(command[command.index("--cache_version") + 1], "116")
        self.assertEqual(command[command.index("--input_data") + 1], "1:3-3:1/G")
        self.assertEqual(command[command.index("--format") + 1], "region")
        self.assertEqual(command[command.index("--output_file") + 1], "STDOUT")
        self.assertFalse(kwargs["shell"])
        self.assertEqual(kwargs["stdin"], subprocess.DEVNULL)
        self.assertNotIn("VEP_CACHE", kwargs["env"])
        self.assertEqual(artifact.dataset, "human/vep/region/local-cache")
        self.assertEqual(artifact.provenance["execution_mode"], "LOCAL_OFFLINE")
        self.assertEqual(artifact.provenance["software_release"], "116.0")
        self.assertEqual(artifact.provenance["cache_release"], "116")
        self.assertEqual(artifact.provenance["process_exit_code"], 0)
        self.assertEqual(artifact.provenance["stderr_bytes"], 0)
        self.assertEqual(json.loads(artifact.raw), self.row)

    def test_local_jsonl_uses_pinned_assembly_when_cli_omits_it(self):
        row = dict(self.row)
        row.pop("assembly_name")

        def run(args, **kwargs):
            if args[-1] == "--help":
                return self._completed(args, stdout=VERSION_OUTPUT)
            return self._completed(args, stdout=(json.dumps(row) + "\n").encode())

        with patch("annotation.local_vep.subprocess.run", side_effect=run):
            artifact = local_vep.fetch(self.edit, self.config)
        output, assertions = vep.project(self.edit, artifact)
        self.assertEqual(output["transcript_state"], "PRESENT")
        self.assertEqual(output["genes"], ["ENSG000001"])
        self.assertEqual(output["observations"][0]["frequency"], 0.12)
        self.assertEqual(assertions[0]["claim"], {"source_somatic_flag": 1})
        self.assertEqual(artifact.raw, (json.dumps(row) + "\n").encode())

    def test_rest_and_local_modes_produce_identical_projection(self):
        def run(args, **kwargs):
            if args[-1] == "--help":
                return self._completed(args, stdout=VERSION_OUTPUT)
            return self._completed(args, stdout=(json.dumps(self.row) + "\n").encode())

        with patch("annotation.local_vep.subprocess.run", side_effect=run):
            local_artifact = local_vep.fetch(self.edit, self.config)
        rest_artifact = vep.Artifact(
            vep.region_url(self.edit), "116", "116.0",
            datetime.now(timezone.utc), json.dumps([self.row]).encode(),
        )
        self.assertEqual(
            vep.project(self.edit, local_artifact),
            vep.project(self.edit, rest_artifact),
        )

    def test_release_mismatch_fails_before_annotation(self):
        def run(args, **kwargs):
            return self._completed(args, stdout=b"Versions:\n  ensembl-vep : 115.0\n  ensembl : 115\n")

        with patch("annotation.local_vep.subprocess.run", side_effect=run):
            with self.assertRaisesRegex(local_vep.LocalVepError, "release_mismatch"):
                local_vep.fetch(self.edit, self.config)

    def test_missing_cache_release_fails_closed(self):
        config = local_vep.Config(
            executable=str(self.executable), cache_dir=self.cache,
            cache_release="115", fasta_path=self.fasta,
        )
        with self.assertRaisesRegex(local_vep.LocalVepError, "cache_release_missing"):
            local_vep.fetch(self.edit, config)

    def test_timeout_and_nonzero_exit_are_not_accepted(self):
        with patch("annotation.local_vep.subprocess.run",
                   side_effect=subprocess.TimeoutExpired("vep", 1, stderr=b"timed out")):
            with self.assertRaisesRegex(local_vep.LocalVepError, "timeout") as timeout_error:
                local_vep.fetch(self.edit, self.config)
        self.assertTrue(timeout_error.exception.diagnostics["timed_out"])
        self.assertEqual(timeout_error.exception.diagnostics["stderr_excerpt"], "timed out")

        def run(args, **kwargs):
            if args[-1] == "--help":
                return self._completed(args, stdout=VERSION_OUTPUT)
            return self._completed(args, returncode=2, stderr=b"failure")

        with patch("annotation.local_vep.subprocess.run", side_effect=run):
            with self.assertRaisesRegex(local_vep.LocalVepError, "nonzero_exit") as exit_error:
                local_vep.fetch(self.edit, self.config)
        self.assertEqual(exit_error.exception.diagnostics["exit_code"], 2)
        self.assertEqual(exit_error.exception.diagnostics["stderr_excerpt"], "failure")

    def test_invalid_or_multiple_json_records_are_rejected(self):
        for payload, reason in ((b"not-json\n", "json_invalid"),
                                (b"{}\n{}\n", "cardinality_invalid")):
            with self.subTest(payload=payload):
                with self.assertRaisesRegex(local_vep.LocalVepError, reason):
                    local_vep._parse_json_lines(payload, 1024)

    def test_output_size_limit_is_enforced(self):
        with self.assertRaisesRegex(local_vep.LocalVepError, "too_large"):
            local_vep._parse_json_lines(b" " * 1025, 1024)


if __name__ == "__main__":
    unittest.main()
