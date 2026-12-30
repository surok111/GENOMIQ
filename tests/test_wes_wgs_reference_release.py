"""P1-01 persistence tests on a dedicated disposable PostgreSQL database."""

import copy
import hashlib
import json
import sys
import threading
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tests.postgres_isolation import database_identity, test_database_url
from tests.test_wes_wgs_reference_manifest import approved, fixture
from tests.test_wes_wgs_validate import _recreate_database, _replace_database
from wes_wgs_ingest.reference_manifest import ManifestError, canonical_manifest, manifest_sha256
from wes_wgs_ingest.validate import (
    ReferenceContig, ValidationError, register_reference, register_reference_release,
)
from wes_wgs_schema.migrate import upgrade


class ReferenceReleasePersistenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import psycopg

        cls.admin = test_database_url()
        host, port, db = database_identity(cls.admin)
        if host != "loopback" or port == "5432" or db == "postgres":
            raise AssertionError("release tests require an isolated loopback test server")
        cls.name = "genomiq_release_" + uuid.uuid4().hex
        cls.url = _replace_database(cls.admin, cls.name)
        _recreate_database(cls.admin, cls.name)
        cls.addClassCleanup(cls.drop_database)
        with psycopg.connect(cls.url) as conn:
            upgrade(conn, target="0005_file_level_rejection")
            with conn.transaction():
                cls.legacy = register_reference(
                    conn, assembly="GRCh38", dataset_name="legacy", dataset_version="1",
                    contigs=[ReferenceContig("chr1", "ACGT")],
                )
            cls.applied = upgrade(conn)

    @classmethod
    def drop_database(cls):
        import psycopg

        if not cls.name.startswith("genomiq_release_") or len(cls.name) != 48:
            raise AssertionError("unexpected disposable database name")
        with psycopg.connect(cls.admin, autocommit=True) as conn:
            conn.execute(f'DROP DATABASE "{cls.name}"')

    def setUp(self):
        self.manifest, self.resources = fixture()
        self.manifest["release_id"] = "test-" + uuid.uuid4().hex

    def register(self, conn, manifest=None, policy=None, resources=None):
        m = self.manifest if manifest is None else manifest
        r = self.resources if resources is None else resources
        return register_reference_release(conn, manifest=m, resources=r,
                                          trust_policy=approved(m) if policy is None else policy)

    def test_upgrade_preserves_legacy_without_backfill(self):
        import psycopg

        self.assertEqual(self.applied, ["0006_reference_release_manifest", "0007_edit_history"])
        with psycopg.connect(self.url) as conn:
            self.assertEqual(upgrade(conn), [])
            self.assertIsNotNone(conn.execute(
                "SELECT 1 FROM wes_wgs.reference_sequence WHERE reference_sequence_id = %s",
                (self.legacy,),
            ).fetchone())
            self.assertIsNone(conn.execute(
                "SELECT 1 FROM wes_wgs.reference_release_manifest WHERE reference_sequence_id = %s",
                (self.legacy,),
            ).fetchone())

    def test_registration_reuse_and_conflict(self):
        import psycopg

        with psycopg.connect(self.url) as conn, conn.transaction():
            ref = self.register(conn)
            self.assertEqual(ref, self.register(conn))
            changed = copy.deepcopy(self.manifest)
            changed["provider"] = "changed"
            with self.assertRaisesRegex(ValidationError, "different manifest"):
                self.register(conn, changed)
            row = conn.execute(
                "SELECT manifest_text, content_sha256, approval_policy_id FROM "
                "wes_wgs.reference_release_manifest WHERE release_id = %s",
                (self.manifest["release_id"],),
            ).fetchone()
            self.assertEqual(row, (canonical_manifest(self.manifest),
                                   manifest_sha256(self.manifest), "test-policy"))

    def test_failed_validation_and_rollback_leave_no_rows(self):
        import psycopg
        from wes_wgs_ingest.reference_manifest import ReferenceTrustPolicy

        with psycopg.connect(self.url) as conn, conn.transaction():
            with self.assertRaises(ManifestError):
                self.register(conn, policy=ReferenceTrustPolicy("empty", frozenset()))
            with self.assertRaises(ManifestError):
                self.register(conn, resources=dict(self.resources, index=b"corrupt"))
            self.assertEqual(conn.execute(
                "SELECT count(*) FROM wes_wgs.reference_sequence WHERE dataset_name = %s",
                (self.manifest["release_id"],),
            ).fetchone()[0], 0)
            with self.assertRaisesRegex(RuntimeError, "abort"):
                with conn.transaction():
                    self.register(conn)
                    raise RuntimeError("abort")
            self.assertEqual(conn.execute(
                "SELECT count(*) FROM wes_wgs.reference_release_manifest WHERE release_id = %s",
                (self.manifest["release_id"],),
            ).fetchone()[0], 0)

    def test_concurrent_registration(self):
        import psycopg

        barrier = threading.Barrier(2)

        def run():
            with psycopg.connect(self.url) as conn, conn.transaction():
                barrier.wait(timeout=15)
                return self.register(conn)

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: run(), range(2)))
        self.assertEqual(results[0], results[1])
        with psycopg.connect(self.url) as conn:
            self.assertEqual(conn.execute(
                "SELECT count(*) FROM wes_wgs.reference_release_manifest WHERE release_id = %s",
                (self.manifest["release_id"],),
            ).fetchone()[0], 1)

    def test_registered_release_opens_verified_fasta(self):
        import psycopg
        import tempfile
        from pathlib import Path
        from tests.test_wes_wgs_reference_resources import fixture_bytes, make_manifest
        from wes_wgs_ingest.reference_resources import open_registered_reference

        fasta, index = fixture_bytes()
        manifest = make_manifest(fasta, index)
        manifest["release_id"] = self.manifest["release_id"]
        with tempfile.TemporaryDirectory() as directory:
            fa = Path(directory) / "genome.fa"
            fai = Path(directory) / "genome.fa.fai"
            fa.write_bytes(fasta)
            fai.write_bytes(index)
            with psycopg.connect(self.url) as conn, conn.transaction():
                reference_id = register_reference_release(
                    conn, manifest=manifest, resources={"genome": fasta, "fai": index},
                    trust_policy=approved(manifest),
                )
                with open_registered_reference(conn, manifest["release_id"], fasta_path=fa,
                                               index_path=fai, index_id="fai") as ref:
                    self.assertEqual(ref.reference_sequence_id, reference_id)
                    self.assertEqual(ref.manifest_sha256, manifest_sha256(manifest))
                    self.assertEqual(ref.read("1", 2, 9), "GTACGTA")

    def test_phased_ingestion_and_concurrent_replay(self):
        import tempfile
        import psycopg
        from tests.test_wes_wgs_reference_resources import fixture_bytes, make_manifest
        from wes_wgs_ingest.persist import ingest_vcf
        from wes_wgs_ingest.pipeline import ReleaseFiles, normalize_execution

        fasta, index = fixture_bytes()
        manifest = make_manifest(fasta, index)
        manifest["release_id"] = self.manifest["release_id"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fa, fai, vcf = (root / name for name in ("tiny.fa", "tiny.fai", "input.vcf"))
            fa.write_bytes(fasta)
            fai.write_bytes(index)
            vcf.write_text('##fileformat=VCFv4.2\n##reference=GRCh38\n'
                           '##contig=<ID=chr1,length=10,assembly=GRCh38>\n'
                           '##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">\n'
                           '##FORMAT=<ID=PS,Number=1,Type=Integer,Description="Phase set">\n'
                           '#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS\n'
                           'chr1\t2\t.\tC\tG\t50\tPASS\t.\tGT:PS\t0|1:2\n'
                           'chr1\t3\t.\tG\tT\t50\tPASS\t.\tGT:PS\t0|1:2\n')
            with psycopg.connect(self.url) as conn, conn.transaction():
                register_reference_release(conn, manifest=manifest,
                    resources={"genome": fasta, "fai": index}, trust_policy=approved(manifest))
            files = ReleaseFiles(manifest["release_id"], fa, fai, "fai")
            result = ingest_vcf(vcf, germline="true", database_url=self.url, normalization_release=files)
            execution = result.parser_execution_id
            self.assertEqual(result.normalized_allele_count, 2)
            def replay(_):
                with psycopg.connect(self.url) as conn:
                    return normalize_execution(conn, execution, files)
            with ThreadPoolExecutor(max_workers=2) as pool:
                self.assertEqual(list(pool.map(replay, range(2))), [(2, 2)] * 2)
            with psycopg.connect(self.url) as conn:
                self.assertEqual(conn.execute("SELECT result->'sequences' FROM wes_wgs.edit_phase_set "
                    "WHERE parser_execution_id=%s", (execution,)).fetchone()[0], ["CG", "GT"])
                self.assertEqual(conn.execute("SELECT count(*) FROM wes_wgs.edit_attempt WHERE "
                    "parser_execution_id=%s", (execution,)).fetchone()[0], 2)

    def test_database_rejects_mismatched_and_mutated_envelopes(self):
        import psycopg

        with psycopg.connect(self.url) as conn, conn.transaction():
            ref = self.register(conn)
            with self.assertRaises(psycopg.Error), conn.transaction():
                conn.execute("UPDATE wes_wgs.reference_release_manifest SET approval_policy_id = 'other' "
                             "WHERE reference_sequence_id = %s", (ref,))
            with self.assertRaises(psycopg.Error), conn.transaction():
                conn.execute("DELETE FROM wes_wgs.reference_release_manifest WHERE reference_sequence_id = %s",
                             (ref,))
            with self.assertRaisesRegex(psycopg.Error, "membership is sealed"), conn.transaction():
                conn.execute(
                    "INSERT INTO wes_wgs.reference_contig_alias "
                    "(reference_sequence_id, contig_name, alias) VALUES (%s, 'chr1', 'new-alias')",
                    (ref,),
                )
            with self.assertRaisesRegex(psycopg.Error, "membership is sealed"), conn.transaction():
                conn.execute(
                    "INSERT INTO wes_wgs.reference_contig "
                    "(reference_sequence_id, contig_name, contig_length, mitochondrial, sequence_sha256, alias_count) "
                    "VALUES (%s, 'chr2', 4, false, %s, 0)",
                    (ref, "a" * 64),
                )
            other = json.loads(canonical_manifest(self.manifest))
            other["release_id"] += "-other"
            text = canonical_manifest(other)
            with self.assertRaises(psycopg.Error), conn.transaction():
                conn.execute(
                    "INSERT INTO wes_wgs.reference_release_manifest "
                    "(release_id, reference_sequence_id, schema_version, manifest_text, content_sha256, approval_policy_id) "
                    "VALUES (%s, %s, %s, %s, %s, %s)",
                    (other["release_id"], ref, other["schema_version"], text,
                     hashlib.sha256(text.encode()).hexdigest(), "test-policy"),
                )
