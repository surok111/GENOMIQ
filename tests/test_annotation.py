"""Offline synthetic VEP responses and real PostgreSQL transactions."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit
import uuid

import psycopg
from psycopg import sql

from tests.postgres_isolation import database_identity, test_database_url
from tests.test_wes_wgs_reference_resources import fixture_bytes, make_manifest
from tests.test_wes_wgs_reference_manifest import approved
from annotation.engine import annotate, compare_runs, history, query, saved_artifact
from annotation.local_vep import Config, LocalVepError
from annotation.__main__ import main
from annotation.vep import Artifact, region_url
from wes_wgs_ingest.edit import GenomicEdit
from wes_wgs_ingest.reference_resources import open_registered_reference
from wes_wgs_ingest.sequence_normalize import normalize
from wes_wgs_ingest.validate import register_reference_release
from wes_wgs_schema.migrate import upgrade


def response(edit, **changes):
    alt = edit.alt or "-"
    binding = dict(assembly_name="GRCh38", seq_region_name="1", start=edit.start+1,
                   end=edit.end, strand=1, allele_string=f"{edit.ref or '-'}/{alt}")
    row = dict(binding, transcript_consequences=[
        dict(gene_id="gene", transcript_id="t1", variant_allele=alt,
             consequence_terms=["missense_variant"], mane_select="m1"),
        dict(gene_id="gene", transcript_id="t2", variant_allele=alt,
             consequence_terms=["intron_variant"])],
        colocated_variants=[dict(binding, id="rs1", somatic=flag,
                                frequencies={alt: {"afr": 0, "amr": None}, "T": {"eur": 0.9}})
                            for flag in (1, 0)])
    row.update(changes)
    return Artifact(region_url(edit), "fixture.1", "fixture", datetime.now(timezone.utc),
                    json.dumps([row]).encode())


class AnnotationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        admin = test_database_url()
        host, port, db = database_identity(admin)
        if host != "loopback" or port == "5432" or db == "postgres":
            raise AssertionError("requires dedicated test cluster")
        name = "test_annotation_" + uuid.uuid4().hex
        cls.url = urlsplit(admin)._replace(path="/" + name).geturl()
        with psycopg.connect(admin, autocommit=True) as control:
            if control.info.server_version // 10000 != 16:
                raise AssertionError("requires PostgreSQL 16")
            control.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))

        def cleanup():
            with psycopg.connect(admin, autocommit=True) as control:
                control.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))

        cls.addClassCleanup(cleanup)
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        fasta, index = fixture_bytes()
        manifest = make_manifest(fasta, index)
        paths = [Path(folder.name)/f for f in ("a.fa", "a.fai")]
        cls.paths = paths
        paths[0].write_bytes(fasta)
        paths[1].write_bytes(index)
        with psycopg.connect(cls.url) as conn:
            upgrade(conn)
            with conn.transaction():
                register_reference_release(conn, manifest=manifest, trust_policy=approved(manifest),
                                           resources={"genome": fasta, "fai": index})
            cls.reader = open_registered_reference(conn, "tiny-release", fasta_path=paths[0],
                                                   index_path=paths[1], index_id="fai")
            cls.addClassCleanup(cls.reader.close)
        cls.ctx = cls.reader.sequence_context("chr1")

    def setUp(self):
        self.conn = psycopg.connect(self.url, autocommit=True)
        self.addCleanup(self.conn.close)
        self.outcome = self.normalized(1, "C", "G")
        self.artifact = response(self.outcome.result_edit)

    def normalized(self, start, ref, alt):
        edit = GenomicEdit(self.ctx, start, start + len(ref), ref, alt)
        return normalize(edit, self.ctx, reader=self.reader, validation_id=self._testMethodName)

    def run_one(self, artifact):
        return annotate(self.conn, self.outcome, self.reader, artifact=artifact)

    def test_query_provenance_and_conflicts(self):
        run = self.run_one(self.artifact)
        self.assertEqual(run["status"], "COMPLETED")
        self.assertEqual(run, query(self.conn, run["run_id"]))
        source = run["manifest"]["source"]
        self.assertEqual(source["release"], "fixture.1")
        self.assertEqual(source["sha256"], hashlib.sha256(self.artifact.raw).hexdigest())
        self.assertEqual(self.conn.execute("SELECT payload FROM wes_wgs.annotation_artifact WHERE artifact_id=%s",
                                           (run["artifact_id"],)).fetchone()[0], self.artifact.raw)
        out = run["output"]
        self.assertEqual(out["genes"], ["gene"])
        self.assertEqual([t["consequence_terms"] for t in out["transcripts"]],
                         [["missense_variant"], ["intron_variant"]])
        self.assertEqual(out["transcripts"][0]["mane_select"], "m1")
        self.assertEqual(out["transcripts"][1]["mane_state"], "UNKNOWN")
        self.assertEqual([(t["population"], t["frequency"]) for t in out["observations"]],
                         [("afr", 0), ("afr", 0)])
        self.assertEqual([c["claim"]["source_somatic_flag"] for c in run["assertions"]], [1, 0])
        self.assertEqual(self.conn.execute("SELECT count(*) FROM wes_wgs.annotation_transcript WHERE run_id=%s",
                                           (run["run_id"],)).fetchone()[0], 2)
        with self.assertRaises(KeyError):
            query(self.conn, "missing")

    def test_local_vep_provenance_is_immutable_and_replayable(self):
        local_artifact = replace(
            self.artifact,
            release="116",
            software="ensembl-vep/116.0",
            dataset="human/vep/region/local-cache",
            cache="116",
            provenance={
                "execution_mode": "LOCAL_OFFLINE",
                "species": "homo_sapiens",
                "assembly": "GRCh38",
                "cache_release": "116",
                "software_release": "116.0",
                "adapter": "ensembl-vep-local-cache/1",
                "parameters": {"offline": True, "cache_release": "116"},
            },
        )
        remote_run = self.run_one(self.artifact)
        run = annotate(self.conn, self.outcome, self.reader, artifact=local_artifact)
        comparison = compare_runs(self.conn, remote_run["run_id"], run["run_id"])
        self.assertTrue(comparison["same_semantic_object"])
        self.assertFalse(comparison["same_provenance"])
        self.assertTrue(comparison["results_identical"])
        self.assertEqual(comparison["result_changes"]["output_paths"], [])
        self.assertEqual(comparison["result_changes"]["assertion_paths"], [])
        self.assertEqual(run["manifest"]["adapter"], "ensembl-vep-local-cache/1")
        self.assertEqual(run["manifest"]["parameters"], {"offline": True, "cache_release": "116"})
        self.assertEqual(run["manifest"]["source"]["execution_mode"], "LOCAL_OFFLINE")
        self.assertEqual(run["manifest"]["source"]["cache_release"], "116")

        restored = saved_artifact(self.conn, run)
        self.assertEqual(restored.raw, local_artifact.raw)
        self.assertEqual(restored.provenance, local_artifact.provenance)
        self.assertEqual(annotate(self.conn, self.outcome, self.reader, artifact=restored), run)

    def test_local_vep_failure_is_recorded_with_requested_provenance(self):
        config = Config(
            executable="vep", cache_dir=Path("/cache"), cache_release="116",
            fasta_path=Path("/reference.fa"),
        )
        with patch("annotation.engine.local_vep.fetch",
                   side_effect=LocalVepError("vep_nonzero_exit", exit_code=2, stderr=b"bad cache")):
            run = annotate(self.conn, self.outcome, self.reader, local_config=config)
        self.assertEqual(run["status"], "FAILED")
        self.assertEqual(run["output"]["reason"], "vep_nonzero_exit")
        self.assertEqual(run["output"]["exit_code"], 2)
        self.assertEqual(run["output"]["stderr_excerpt"], "bad cache")
        self.assertEqual(run["manifest"]["requested_execution_mode"], "LOCAL_OFFLINE")
        self.assertEqual(run["manifest"]["requested_cache_release"], "116")
        self.assertEqual(run["manifest"]["adapter"], "ensembl-vep-local-cache/1")
        self.assertEqual(run["manifest"]["parameters"]["offline"], True)
        self.assertIsNone(run["artifact_id"])

    def test_history_and_idempotency(self):
        first = self.run_one(self.artifact)
        self.assertEqual(first, self.run_one(self.artifact))
        second = self.run_one(replace(self.artifact, release="fixture.2"))
        self.assertNotEqual(first["run_id"], second["run_id"])
        self.assertEqual(history(self.conn, first["semantic_key"])[-2:], [first["run_id"], second["run_id"]])
        self.assertEqual(first, query(self.conn, first["run_id"]))
        for table in ("annotation_artifact", "annotation_run", "annotation_event", "annotation_assertion"):
            with self.assertRaisesRegex(psycopg.Error, "immutable"):
                self.conn.execute(sql.SQL("DELETE FROM wes_wgs.{}").format(sql.Identifier(table)))

    def test_run_manifest_captures_provenance_and_comparison_preserves_history(self):
        first = self.run_one(self.artifact)
        second = self.run_one(replace(self.artifact, release="fixture.2"))
        manifest = first["manifest"]
        self.assertEqual(manifest["manifest_schema"], "genomiq.annotation-run/1")
        self.assertEqual(manifest["engine"], "annotation/2")
        self.assertEqual(manifest["adapter"], "ensembl-vep-region/1")
        self.assertEqual(manifest["parameters"], {"mane": True})
        self.assertEqual(manifest["reference"]["release_id"], "tiny-release")
        self.assertEqual(manifest["reference"]["assembly"], "GRCh38")
        self.assertEqual(manifest["reference"]["contig"], self.ctx.contig)
        self.assertEqual(manifest["reference"]["manifest_sha256"], self.ctx.manifest_sha256)
        self.assertEqual(manifest["source"]["release"], "fixture.1")
        self.assertEqual(manifest["source"]["software"], "fixture")

        comparison = compare_runs(self.conn, first["run_id"], second["run_id"])
        self.assertTrue(comparison["same_semantic_object"])
        self.assertFalse(comparison["same_provenance"])
        self.assertIn("source", comparison["provenance_changes"])
        self.assertTrue(comparison["results_identical"])
        self.assertEqual(comparison["result_changes"]["output_paths"], [])
        self.assertEqual(comparison["result_changes"]["assertion_paths"], [])
        self.assertEqual(query(self.conn, first["run_id"]), first)
        self.assertEqual(query(self.conn, second["run_id"]), second)
        self.assertEqual(history(self.conn, first["semantic_key"])[-2:],
                         [first["run_id"], second["run_id"]])

    def test_states(self):
        for mismatch in (dict(assembly_name="GRCh37"), dict(start=9), dict(allele_string="C/T")):
            blocked = self.run_one(response(self.outcome.result_edit, **mismatch))
            self.assertEqual(blocked["status"], "BLOCKED")
            self.assertFalse(blocked["assertions"])
        self.assertEqual(self.run_one(None)["status"], "BLOCKED")
        self.assertEqual(self.run_one(replace(self.artifact, raw=b"oops"))["status"], "FAILED")
        partial = self.run_one(response(self.outcome.result_edit, transcript_consequences=[], colocated_variants=[]))
        self.assertEqual(partial["status"], "PARTIAL")
        self.assertEqual(partial["output"]["population_state"], "UNKNOWN")
        self.assertEqual(partial["output"]["transcript_state"], "NOT_FOUND")
        missing = json.loads(self.artifact.raw)
        del missing[0]["transcript_consequences"]
        result = self.run_one(replace(self.artifact, raw=json.dumps(missing).encode()))
        self.assertEqual(result["output"]["transcript_state"], "UNKNOWN")
        unsupported = annotate(self.conn, self.normalized(0, "AC", "GT"), self.reader)
        self.assertEqual(unsupported["status"], "UNSUPPORTED")
        self.assertIsNone(unsupported["semantic_key"])
        self.assertEqual(annotate(self.conn, self.outcome, None)["status"], "BLOCKED")

    def test_vep_binding_rejects_wrong_variant_and_coerced_types(self):
        # A provider response must identify the exact normalized allele.
        invalid_bindings = (
            {"assembly_name": "GRCh37"},
            {"seq_region_name": "2"},
            {"start": self.outcome.result_edit.start + 2},
            {"end": self.outcome.result_edit.end + 1},
            {"strand": -1},
            {"allele_string": "C/T"},
            {"start": True},
            {"start": float(self.outcome.result_edit.start + 1)},
            {"end": float(self.outcome.result_edit.end)},
            {"strand": True},
            {"assembly_name": 38},
            {"seq_region_name": 1},
            {"allele_string": None},
        )
        for change in invalid_bindings:
            with self.subTest(change=change):
                blocked = self.run_one(response(self.outcome.result_edit, **change))
                self.assertEqual(blocked["status"], "BLOCKED")
                self.assertEqual(blocked["output"]["reason"], "vep_binding_mismatch")
                self.assertFalse(blocked["assertions"])
                self.assertFalse(blocked["output"].get("transcripts", []))

        wrong_url = replace(self.artifact, url=self.artifact.url + "&unexpected=1")
        blocked = self.run_one(wrong_url)
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertEqual(blocked["output"]["reason"], "vep_binding_mismatch")
        self.assertFalse(blocked["assertions"])

        payload = json.loads(self.artifact.raw)
        payload[0]["transcript_consequences"][0]["variant_allele"] = "T"
        wrong_transcript_allele = replace(self.artifact, raw=json.dumps(payload).encode())
        blocked = self.run_one(wrong_transcript_allele)
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertEqual(blocked["output"]["reason"], "transcript_allele_mismatch")
        self.assertFalse(blocked["assertions"])

        payload[0]["transcript_consequences"][0]["variant_allele"] = True
        non_string_transcript_allele = replace(self.artifact, raw=json.dumps(payload).encode())
        blocked = self.run_one(non_string_transcript_allele)
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertEqual(blocked["output"]["reason"], "transcript_allele_mismatch")
        self.assertFalse(blocked["assertions"])

    def test_vep_rejects_ambiguous_rows_and_duplicate_transcripts(self):
        rows = json.loads(self.artifact.raw)
        rows.append(dict(rows[0]))
        blocked = self.run_one(replace(self.artifact, raw=json.dumps(rows).encode()))
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertEqual(blocked["output"]["reason"], "ambiguous_vep_rows")
        self.assertFalse(blocked["assertions"])
        self.assertFalse(blocked["output"].get("transcripts", []))

        payload = json.loads(self.artifact.raw)
        duplicate = dict(payload[0]["transcript_consequences"][0])
        duplicate["consequence_terms"] = ["synonymous_variant"]
        payload[0]["transcript_consequences"].append(duplicate)
        blocked = self.run_one(replace(self.artifact, raw=json.dumps(payload).encode()))
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertEqual(blocked["output"]["reason"], "ambiguous_transcript_consequence")
        self.assertFalse(blocked["assertions"])
        self.assertFalse(blocked["output"].get("transcripts", []))

    def test_multiallelic_colocated_records_only_project_requested_alt(self):
        payload = json.loads(self.artifact.raw)
        row = payload[0]
        record = {key: row[key] for key in ("seq_region_name", "start", "end", "strand")}
        record.update(id="rs-multi", allele_string="C/G/T",
                      frequencies={"G": {"eur": 0.12}, "T": {"eur": 0.91}},
                      somatic=1, var_synonyms={"dbSNP": ["rs-multi"]}, pubmed=[12345])
        row["colocated_variants"] = [record]
        result = self.run_one(replace(self.artifact, raw=json.dumps(payload).encode()))
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["output"]["xrefs"],
                         [{"record_id": "rs-multi", "locator": "/0/colocated_variants/0"}])
        self.assertEqual(result["output"]["observations"], [
            {"record_id": "rs-multi", "locator": "/0/colocated_variants/0",
             "population": "eur", "frequency": 0.12},
        ])
        # Record-level claims cannot safely be assigned to one ALT.
        self.assertEqual(result["assertions"], [])

    def test_colocated_records_require_exact_well_formed_allele_tokens(self):
        payload = json.loads(self.artifact.raw)
        row = payload[0]
        template = {key: row[key] for key in ("seq_region_name", "start", "end", "strand")}
        invalid = []
        for index, allele_string in enumerate(("C/GA/T", "C/G/G", "A/G", "C//G")):
            invalid.append(dict(template, id=f"rs-invalid-{index}", allele_string=allele_string,
                                frequencies={"G": {"eur": 0.5}}))
        invalid.append(dict(template, id="rs-float-coordinate", allele_string="C/G",
                            start=float(row["start"]), frequencies={"G": {"eur": 0.5}}))
        row["colocated_variants"] = invalid
        result = self.run_one(replace(self.artifact, raw=json.dumps(payload).encode()))
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["output"]["xrefs"], [])
        self.assertEqual(result["output"]["observations"], [])
        self.assertEqual(result["assertions"], [])
    def test_indel_coordinates(self):
        for ref, alt, region in [("", "G", "1:3-2:1/G"), ("G", "", "1:3-3:1/-")]:
            outcome = self.normalized(2, ref, alt)
            artifact = response(outcome.result_edit)
            self.assertIn(region, artifact.url)
            result = annotate(self.conn, outcome, self.reader, artifact=artifact)
            self.assertEqual(result["status"], "COMPLETED")

    def test_cli_reads_history_and_replays_without_network(self):
        run = self.run_one(self.artifact)

        def cli(*args):
            output = io.StringIO()
            with redirect_stdout(output), patch.dict(os.environ, {"WES_WGS_DATABASE_URL": self.url}):
                self.assertEqual(main(list(args)), 0)
            return json.loads(output.getvalue())

        with patch("annotation.vep.fetch", side_effect=AssertionError("unexpected network")):
            self.assertEqual(cli("get", run["run_id"]), run)
            self.assertIn(run["run_id"], cli("history", run["semantic_key"])["runs"])
            self.assertEqual(cli("replay", run["run_id"], "--fasta", str(self.paths[0]),
                                 "--fai", str(self.paths[1]), "--index-id", "fai"), run)

    def test_rollback(self):
        with self.conn.transaction(force_rollback=True):
            result = self.run_one(replace(self.artifact, release="rollback"))
        with self.assertRaises(KeyError):
            query(self.conn, result["run_id"])
        self.assertIsNone(self.conn.execute("SELECT 1 FROM wes_wgs.annotation_artifact WHERE release='rollback'").fetchone())

    def test_concurrent_replay(self):
        barrier = threading.Barrier(2)

        def writer(_):
            with psycopg.connect(self.url) as conn:
                barrier.wait(timeout=10)
                return annotate(conn, self.outcome, self.reader, artifact=self.artifact)

        with ThreadPoolExecutor(2) as pool:
            a, b = pool.map(writer, range(2))
            # Race again with a pre-existing edit and artifact but a fresh run.
            self.outcome = replace(self.outcome, validation_id="fresh-validation")
            c, d = pool.map(writer, range(2))
        self.assertEqual(c, d)
        self.assertNotEqual(a["run_id"], c["run_id"])
        self.assertEqual(a, b)
        self.assertEqual(len(a["assertions"]), 2)
        states = self.conn.execute("SELECT status FROM wes_wgs.annotation_event WHERE run_id=%s ORDER BY step",
                                   (a["run_id"],)).fetchall()
        self.assertEqual(states, [("PENDING",), ("RUNNING",), ("COMPLETED",)])


    def test_null_optional_provider_fields_remain_unknown_not_failed(self):
        payload = json.loads(self.artifact.raw)
        for record in payload[0]["colocated_variants"]:
            record["frequencies"] = None
            record["var_synonyms"] = None
            record["pubmed"] = None
        result = self.run_one(replace(self.artifact, raw=json.dumps(payload).encode()))
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["output"]["population_state"], "UNKNOWN")
        self.assertEqual(result["output"]["observations"], [])
        self.assertEqual(
            [item["claim"] for item in result["assertions"]],
            [{"source_somatic_flag": 1}, {"source_somatic_flag": 0}],
        )

        payload[0]["transcript_consequences"] = None
        payload[0]["colocated_variants"] = None
        partial = self.run_one(replace(self.artifact, raw=json.dumps(payload).encode()))
        self.assertEqual(partial["status"], "PARTIAL")
        self.assertEqual(partial["output"]["transcript_state"], "UNKNOWN")
        self.assertEqual(partial["output"]["population_state"], "UNKNOWN")


    def test_null_optional_transcript_fields_are_not_projected_as_values(self):
        payload = json.loads(self.artifact.raw)
        transcript = payload[0]["transcript_consequences"][0]
        for field in ("gene_symbol", "hgnc_id", "biotype", "mane_select", "amino_acids"):
            transcript[field] = None
        result = self.run_one(replace(self.artifact, raw=json.dumps(payload).encode()))
        projected = result["output"]["transcripts"][0]
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(projected["mane_state"], "UNKNOWN")
        for field in ("gene_symbol", "hgnc_id", "biotype", "mane_select", "amino_acids"):
            self.assertNotIn(field, projected)
