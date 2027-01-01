"""Offline synthetic VEP responses and real PostgreSQL transactions."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import gzip
import io
import json
import os
import sys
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
from annotation.engine import annotate, history, query
from annotation.__main__ import main
from annotation.vep import Artifact, region_url
from annotation import service, vep
from annotation.local import Local
from wes_wgs_ingest.edit import GenomicEdit
from wes_wgs_ingest.reference_resources import open_registered_reference
from wes_wgs_ingest.sequence_normalize import normalize
from wes_wgs_ingest.validate import register_reference_release
from wes_wgs_schema.migrate import upgrade
from workspace_store import WorkspaceStore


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
        paths = [Path(folder.name)/f for f in ("a.fa", "a.fa.fai")]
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

    def local_fixture(self):
        root = self.paths[0].parent / self._testMethodName
        directory = root / "homo_sapiens" / "116_GRCh38"
        (directory/"1").mkdir(parents=True)
        (directory/"1"/"1-100.gz").write_bytes(gzip.compress(b"fixture"))
        info = directory/"info.txt"
        info.write_text("species\thomo_sapiens\nassembly\tGRCh38\ncache_version\t116\n")
        script = root/"test provider.py"
        script.write_text(
            "import sys, json\n"
            "if '--help' in sys.argv: print('ensembl-vep : 116.fixture'); sys.exit()\n"
            "assert '--offline' in sys.argv and '--cache' in sys.argv\n"
            "assert sys.stdin.read().strip() == '1 2 2 C/G 1'\n"
            "print('fixture stderr', file=sys.stderr)\n"
            f"print({json.dumps(json.loads(self.artifact.raw)[0])!r})\n", encoding="utf-8")

        class Fixture(Local):
            def _invoke(self, argv, data=None):
                return super()._invoke([argv[0], str(script), *argv[1:]], data)

        return Fixture(sys.executable, root, self.paths[0]), info, script

    def test_local_execution_and_offline_reprocessing(self):
        config, info, script = self.local_fixture()
        rid = service.submit(self.conn, outcome=self.outcome, key="offline")
        self.assertEqual(service.status(self.conn, rid)["status"], "PENDING")
        with patch("requests.Session.get", side_effect=AssertionError("network forbidden")):
            result = service.execute(self.conn, rid, paths=(*self.paths,"fai"), local_config=config)
            self.assertEqual(result["status"], "COMPLETED", result)
            run = query(self.conn, result["run_id"])
            self.assertEqual(run["manifest"]["execution"]["cache"], "116")
            self.assertEqual(run["manifest"]["execution"]["exit_code"], 0)
            self.assertIn("fixture stderr", run["manifest"]["execution"]["stderr"])
            self.assertEqual(run["output"]["transcripts"][0]["locator"], "/transcript_consequences/0")
            self.assertEqual(run["assertions"][0]["claim"]["state"], "CONFLICTING")
            self.assertEqual(run["output"]["observations"][0]["state"], "ZERO")
            script.unlink()
            self.assertEqual(service.execute(self.conn, rid), result)
            replay = service.submit(self.conn, outcome=self.outcome, reprocess_of=result["run_id"])
            other = service.execute(self.conn, replay, paths=(*self.paths,"fai"))
            self.assertNotEqual(other["run_id"], result["run_id"])
            self.assertTrue(service.compare(self.conn, result["run_id"], other["run_id"])["same_output"])
            self.assertEqual(service.execute(self.conn, replay), other)

    def test_local_failures(self):
        config, info, script = self.local_fixture()
        original = info.read_text()
        for invalid in (original.replace("GRCh38","GRCh37"), original.replace("116","115"),
                        original.replace("homo_sapiens","other"), original.split("cache_version")[0]):
            info.write_text(invalid)
            with self.assertRaises(vep.Mismatch):
                config.inspect()
        info.write_text(original)
        script.write_text("raise SystemExit(4)")
        failed = annotate(self.conn, self.outcome, self.reader, local=config)
        self.assertEqual(failed["status"], "FAILED")
        self.assertEqual(failed["manifest"]["execution"]["exit_code"], 4)
        script.write_text("import time; time.sleep(3)")
        timeout = annotate(self.conn, self.outcome, self.reader, local=replace(config, timeout=0.1))
        self.assertEqual(timeout["output"]["reason"], "local_timeout")

    def test_request_interruption_and_conflict(self):
        rid = service.submit(self.conn, object_type="CNV", key="unsupported")
        with self.assertRaises(service.Conflict):
            service.submit(self.conn, object_type="MNV", key="unsupported")
        with self.assertRaises(ValueError):
            service.submit(self.conn, outcome=self.outcome, provider="remote")
        self.conn.execute("INSERT INTO wes_wgs.annotation_request_event(request_id,attempt,phase) VALUES (%s,1,1)", (rid,))
        result = service.execute(self.conn, rid)
        self.assertEqual(result["status"], "UNSUPPORTED")
        self.assertEqual(result["events"][1]["error"], "interrupted")
        with self.assertRaises(psycopg.errors.ForeignKeyViolation):
            self.conn.execute("INSERT INTO wes_wgs.annotation_request_event(request_id,attempt,phase,error) VALUES (%s,3,2,'error')", (rid,))
        with self.assertRaisesRegex(psycopg.Error, "immutable"):
            self.conn.execute("DELETE FROM wes_wgs.annotation_request WHERE request_id=%s", (rid,))

    def test_concurrent_submission_and_retry(self):
        barrier = threading.Barrier(2)
        def worker(_):
            with psycopg.connect(self.url, autocommit=True) as conn:
                barrier.wait(timeout=10)
                rid = service.submit(conn, outcome=self.outcome, key="concurrent")
                return service.execute(conn, rid, paths=(None,None,None))
        with ThreadPoolExecutor(2) as pool:
            a,b = pool.map(worker, range(2))
        self.assertEqual(a,b)
        self.assertEqual(a["status"], "BLOCKED")
        config, _, _ = self.local_fixture()
        retry = service.execute(self.conn, a["request_id"], retry=True,
                                paths=(*self.paths,"fai"), local_config=config)
        self.assertEqual((retry["attempt"], retry["status"]), (2,"COMPLETED"))

    def test_gateway_to_postgres(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        from gateway.app.api.annotations import router
        app = FastAPI()
        app.include_router(router)
        config, _, _ = self.local_fixture()
        env = dict(WES_WGS_DATABASE_URL=self.url, GENOMIQ_ANNOTATION_TOKEN="fixture-token",
                   GENOMIQ_FASTA=str(self.paths[0]), GENOMIQ_FAI=str(self.paths[1]))
        with patch.dict(os.environ, env), patch.object(Local, "configured", return_value=config), TestClient(app) as client:
            path = "/v1/annotations/requests"
            body = {"normalized": json.loads(self.outcome.to_json())}
            self.assertEqual(client.post(path, json=body).status_code, 401)
            client.headers.update({"Authorization":"Bearer fixture-token", "Idempotency-Key":"gateway-test"})
            self.assertEqual(client.post(path, json=dict(body, provider="remote")).status_code, 422)
            self.assertEqual(client.post(path, json=dict(body, executable="anything")).status_code, 422)
            sent = client.post(path, json=body)
            self.assertEqual(sent.status_code, 202, sent.text)
            rid = sent.json()["request_id"]
            state = client.get(path + "/" + rid).json()
            self.assertEqual(state["status"], "COMPLETED", state)
            self.assertEqual(client.post(path, json=body).json()["run_id"], state["run_id"])
            self.assertEqual(client.post(path, json={"object_type":"gene"}).status_code, 409)
            run = client.get("/v1/annotations/runs/" + state["run_id"]).json()
            self.assertNotIn("execution", run["manifest"])
            self.assertEqual(run["output"]["genes"], ["gene"])

    def test_durable_failed_write(self):
        rid = service.submit(self.conn, outcome=self.outcome, key="fail-write")
        with patch("annotation.engine.query", side_effect=psycopg.IntegrityError("fixture")):
            result = service.execute(self.conn, rid, paths=(None,None,None))
        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(result["error"], "IntegrityError")
        self.assertIsNone(self.conn.execute(
            "SELECT run_id FROM wes_wgs.annotation_run WHERE manifest->>'request_id'=%s", (rid,)).fetchone())
        self.assertEqual(service.status(self.conn, rid), result)

    def test_digest_checks(self):
        from annotation.engine import saved_artifact
        run = self.run_one(self.artifact)
        run["manifest"]["source"]["sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "does not match"):
            saved_artifact(self.conn, run)
        with self.assertRaises(psycopg.errors.CheckViolation):
            self.conn.execute("""INSERT INTO wes_wgs.annotation_artifact
                SELECT repeat('a',64),provider,dataset,release,source_url,retrieved_at,rights,
                       repeat('0',64),payload FROM wes_wgs.annotation_artifact WHERE artifact_id=%s""",
                (run["artifact_id"],))

    def test_remote_transient_and_rate_limit(self):
        import requests
        def reply(data, code=200):
            r = requests.Response()
            r.status_code = code
            r._content = data
            r._content_consumed = True
            r.headers["Retry-After"] = "0"
            return r
        versions = [reply(b'{"releases":[116]}'), reply(b'{"release":116}')]
        responses = versions + [reply(b"", 429), reply(self.artifact.raw)] + versions
        with patch("requests.Session.get", side_effect=responses):
            result = annotate(self.conn, self.outcome, self.reader, online=True)
            self.assertEqual(result["status"], "COMPLETED")
            self.assertEqual(result["manifest"]["execution"]["http_status"], 200)
        changed = versions + [reply(self.artifact.raw), reply(b'{"releases":[117]}'), versions[1]]
        with patch("requests.Session.get", side_effect=changed):
            blocked = annotate(self.conn, self.outcome, self.reader, online=True)
            self.assertEqual(blocked["status"], "BLOCKED")
            self.assertEqual(blocked["output"]["reason"], "release_changed")
            self.assertEqual(blocked["manifest"]["source"]["release"], "UNKNOWN")
            self.assertIsNotNone(blocked["artifact_id"])
        with patch("requests.Session.get", return_value=reply(b"",429)) as get:
            self.assertEqual(annotate(self.conn,self.outcome,self.reader,online=True)["output"]["reason"], "rate_limited")
            self.assertEqual(get.call_count,3)
        with patch("requests.Session.get", side_effect=requests.Timeout), patch("annotation.vep.time.sleep"):
            self.assertEqual(annotate(self.conn,self.outcome,self.reader,online=True)["status"], "FAILED")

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

    def test_states(self):
        broken = json.loads(self.artifact.raw)
        del broken[0]["transcript_consequences"][0]["gene_id"]
        subset = self.run_one(replace(self.artifact, raw=json.dumps(broken).encode()))
        self.assertEqual(subset["status"], "PARTIAL")
        self.assertEqual(subset["output"]["incomplete_transcript_indexes"], [0])
        self.assertEqual(subset["output"]["transcripts"][0]["transcript_id"], "t2")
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
             "population": "eur", "frequency": 0.12, "kind": "observed",
             "category": "population_specific_frequency", "state": "PRESENT"},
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
            [{"source_somatic_flag": flag, "category": "database_assertion",
              "state": "CONFLICTING", "kind": "source_assertion"} for flag in (1, 0)],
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

    def test_local_binding_and_locators_follow_original_json_shape(self):
        edit = self.outcome.result_edit
        row = json.loads(self.artifact.raw)[0]
        row["transcript_consequences"][0]["mane_select"] = None
        local = replace(self.artifact, mode="local", url=vep.source_locator(edit, "local"))
        for data, prefix in ((row, ""), ([row], "/0")):
            result = self.run_one(replace(local, raw=json.dumps(data).encode()))
            self.assertEqual(result["status"], "COMPLETED")
            transcript = result["output"]["transcripts"][0]
            self.assertEqual(transcript["locator"], prefix + "/transcript_consequences/0")
            self.assertNotIn("mane_select", transcript)
            self.assertEqual(result["assertions"][0]["locator"], prefix + "/colocated_variants/0/somatic")
        for invalid in (dict(row, strand=True), dict(row, start=2.0)):
            blocked = self.run_one(replace(local, raw=json.dumps(invalid).encode()))
            self.assertEqual(blocked["output"]["reason"], "vep_binding_mismatch")
        remote = self.run_one(replace(self.artifact, raw=json.dumps(row).encode()))
        self.assertEqual(remote["status"], "FAILED")

    def test_migration_0010_upgrades_postgresql_16_from_0009(self):
        admin = test_database_url()
        host, port, _ = database_identity(admin)
        if host != "loopback" or port == "5432":
            raise AssertionError("requires dedicated PostgreSQL 16 test cluster")
        name = "test_annotation_upgrade_" + uuid.uuid4().hex
        url = urlsplit(admin)._replace(path="/" + name).geturl()
        with psycopg.connect(admin, autocommit=True) as control:
            control.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            with psycopg.connect(url) as conn:
                self.assertEqual(conn.info.server_version // 10000, 16)
                applied = upgrade(conn, target="0009_annotation")
                self.assertEqual(applied[-1], "0009_annotation")
                self.assertEqual(
                    conn.execute("SELECT to_regclass('wes_wgs.annotation_run')").fetchone()[0],
                    "wes_wgs.annotation_run",
                )
                added = upgrade(conn)
                self.assertEqual(added, ["0010_annotation_requests"])
                self.assertEqual(upgrade(conn), [])
                for table in ("annotation_request", "annotation_request_event", "annotation_evidence"):
                    self.assertIsNotNone(
                        conn.execute("SELECT to_regclass(%s)", ("wes_wgs." + table,)).fetchone()[0]
                    )
                self.assertEqual(
                    conn.execute("SELECT version FROM wes_wgs.schema_migration ORDER BY version DESC LIMIT 1").fetchone()[0],
                    "0010_annotation_requests",
                )
        finally:
            with psycopg.connect(admin, autocommit=True) as control:
                control.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))

    def test_gateway_startup_recovers_pending_requests(self):
        rid = service.submit(self.conn, object_type="CNV", key="gateway-startup-recovery")
        self.conn.execute(
            "INSERT INTO wes_wgs.annotation_request_event(request_id,attempt,phase) VALUES (%s,1,1)",
            (rid,),
        )
        from gateway.app.api.annotations import recover_pending
        with patch.dict(os.environ, {"WES_WGS_DATABASE_URL": self.url}):
            self.assertEqual(recover_pending(), 1)
        state = service.status(self.conn, rid)
        self.assertEqual(state["status"], "UNSUPPORTED")
        self.assertEqual([(e["attempt"], e["status"], e["error"]) for e in state["events"]],
                         [(1, "RUNNING", None), (1, "FAILED", "interrupted"),
                          (2, "RUNNING", None), (2, "UNSUPPORTED", "unsupported_object_type")])

    def test_recovery_after_executor_connection_restart(self):
        rid = service.submit(self.conn, object_type="CNV", key="restart-recovery")
        self.conn.execute(
            "INSERT INTO wes_wgs.annotation_request_event(request_id,attempt,phase) VALUES (%s,1,1)",
            (rid,),
        )
        self.conn.close()
        with psycopg.connect(self.url, autocommit=True) as restarted:
            recovered = service.execute(restarted, rid)
            events = service.status(restarted, rid)["events"]
        self.assertEqual(recovered["status"], "UNSUPPORTED")
        self.assertEqual([(e["attempt"], e["status"], e["error"]) for e in events],
                         [(1, "RUNNING", None), (1, "FAILED", "interrupted"),
                          (2, "RUNNING", None), (2, "UNSUPPORTED", "unsupported_object_type")])


    def test_synthetic_small_and_medium_batches_through_workspace_export(self):
        """Exercise 5- and 30-variant synthetic batches through annotation, provenance and export."""
        bases = self.reader.read("chr1", 0, 10)
        variants = []
        for position, reference_base in enumerate(bases):
            for alternate_base in "ACGT":
                if alternate_base != reference_base:
                    variants.append((position, reference_base, alternate_base))

        def execute_batch(batch):
            records = []
            for position, ref_base, alt_base in batch:
                outcome = self.normalized(position, ref_base, alt_base)
                artifact = response(outcome.result_edit)
                result = annotate(self.conn, outcome, self.reader, artifact=artifact)
                self.assertEqual(result["status"], "COMPLETED", result)
                restored = query(self.conn, result["run_id"])
                self.assertEqual(restored["manifest"]["source"]["release"], "fixture.1")
                self.assertEqual(
                    restored["manifest"]["source"]["sha256"],
                    hashlib.sha256(artifact.raw).hexdigest(),
                )
                self.assertEqual(restored["output"]["transcripts"][0]["consequence_terms"],
                                 ["missense_variant"])
                self.assertEqual(len(restored["assertions"]), 2)
                records.append(restored)
            return records

        small = execute_batch(variants[:5])
        medium = execute_batch(variants)
        self.assertEqual((len(small), len(medium)), (5, 30))
        self.assertEqual(len({item["run_id"] for item in medium}), 30)
        self.assertTrue(any(
            observation["state"] == "ZERO"
            for result in medium
            for observation in result["output"]["observations"]
        ), "the medium batch must preserve at least one numeric zero as typed ZERO")

        with tempfile.TemporaryDirectory() as folder:
            workspace = WorkspaceStore(Path(folder) / "workspace.sqlite3")
            project_id = workspace.create_project("Synthetic annotation battlefield")
            operation_id = workspace.create_operation(
                "annotation-engine", "annotation/2",
                {"provider": "synthetic Ensembl VEP fixture", "reference": "tiny-release"},
            )
            workspace_run_id = workspace.create_run(project_id, operation_id)
            workspace.transition_run(workspace_run_id, "READY")
            workspace.transition_run(workspace_run_id, "RUNNING")
            result_set_id = workspace.create_result_set(
                workspace_run_id, schema_version="genomiq-annotation-battlefield-v1"
            )
            for ordinal, item in enumerate(medium):
                workspace.add_result_item(
                    result_set_id, ordinal, item["output"],
                    provenance={
                        "annotation_run_id": item["run_id"],
                        "semantic_key": item["semantic_key"],
                        "artifact_id": item["artifact_id"],
                        "source": item["manifest"]["source"],
                        "manifest_digest": item["manifest"]["output_sha256"],
                    },
                )
            workspace.transition_run(workspace_run_id, "SUCCEEDED")
            exported = json.loads(workspace.export_json(result_set_id))
            tsv = workspace.export_tsv(result_set_id)
            self.assertEqual(len(exported["items"]), 30)
            self.assertEqual(len({row["provenance"]["annotation_run_id"]
                                  for row in exported["items"]}), 30)
            self.assertIn("provenance_json", tsv.splitlines()[0])
            self.assertEqual(len(tsv.splitlines()), 31)
