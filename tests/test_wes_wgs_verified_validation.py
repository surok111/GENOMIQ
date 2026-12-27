"""P1-03 integration tests using synthetic FASTA and a disposable database."""

import sys
import tempfile
import threading
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from tests import test_wes_wgs_validate as legacy
from tests.postgres_isolation import database_identity, test_database_url
from tests.test_wes_wgs_reference_manifest import approved
from tests.test_wes_wgs_reference_resources import fixture_bytes, make_manifest
from wes_wgs_ingest import reference_resources as rr
from wes_wgs_ingest.validate import (
    COMPARISON_PROFILE, VERIFIED_SOFTWARE_VERSION, ReferenceContig,
    ReferenceValidationError, register_reference, register_reference_release, validate_execution,
)
from wes_wgs_schema.migrate import upgrade


class VerifiedValidationTest(unittest.TestCase):
    _execution = legacy.ReferenceValidationTest._execution
    _results = legacy.ReferenceValidationTest._results
    _source_rows = legacy.ReferenceValidationTest._source_rows
    _interpretation_rows = legacy.ReferenceValidationTest._interpretation_rows

    @classmethod
    def setUpClass(cls):
        import psycopg

        cls.admin = test_database_url()
        host, port, db = database_identity(cls.admin)
        if host != "loopback" or port == "5432" or db == "postgres":
            raise AssertionError("verified validation requires an isolated test server")
        cls.name = "genomiq_p103_" + uuid.uuid4().hex
        cls.url = legacy._replace_database(cls.admin, cls.name)
        legacy._recreate_database(cls.admin, cls.name)
        cls.addClassCleanup(cls.drop_database)
        with psycopg.connect(cls.url) as conn:
            upgrade(conn)

    @classmethod
    def drop_database(cls):
        import psycopg
        from psycopg import sql

        if not cls.name.startswith("genomiq_p103_") or len(cls.name) != 45:
            raise AssertionError("unexpected disposable database name")
        with psycopg.connect(cls.admin, autocommit=True) as conn:
            conn.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(cls.name)))

    def setUp(self):
        import psycopg

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.fa = self.directory / "genome.fa"
        self.fai = self.directory / "genome.fa.fai"
        fasta, index = fixture_bytes()
        self.fa.write_bytes(fasta)
        self.fai.write_bytes(index)
        self.manifest = make_manifest(fasta, index)
        self.conn = psycopg.connect(self.url)
        self.addCleanup(self.conn.close)
        self.addCleanup(self.conn.rollback)
        self.conn.execute("SELECT 1")
        self.reference_id = register_reference_release(
            self.conn, manifest=self.manifest, resources={"genome": fasta, "fai": index},
            trust_policy=approved(self.manifest),
        )

    def execution(self, body, build="GRCh38"):
        path = self.directory / "input.vcf"
        path.write_bytes(legacy._vcf(body, reference=build).encode())
        return self._execution(self.conn, path)

    def validate(self, execution, **kwargs):
        args = dict(reference_release_id="tiny-release", fasta_path=self.fa,
                    index_path=self.fai, index_id="fai")
        args.update(kwargs)
        return validate_execution(self.conn, execution, **args)

    def test_matches_indels_aliases_boundaries_and_mismatches(self):
        execution = self.execution(
            "chr1\t1\t.\ta\tT\t.\t.\t.\tGT\t0/1\n"
            "1\t4\t.\tTAC\tT\t.\t.\t.\tGT\t0/1\n"
            "chr1\t5\t.\tAC\tA\t.\t.\t.\tGT\t0/1\n"
            "chr1\t8\t.\tT\tTA\t.\t.\t.\tGT\t0/1\n"
            "chr1\t10\t.\tA\tC\t.\t.\t.\tGT\t0/1\n"
            "chr1\t2\t.\tT\tG\t.\t.\t.\tGT\t0/1\n"
            "chr1\t4\t.\tAAA\tA\t.\t.\t.\tGT\t0/1\n"
            "chrM\t1\t.\tT\tA\t.\t.\t.\tGT\t0/1\n"
            "missing\t1\t.\tA\tC\t.\t.\t.\tGT\t0/1\n"
            "chr1\t10\t.\tAA\tA\t.\t.\t.\tGT\t0/1\n"
            "chr1\t0\t.\tA\tC\t.\t.\t.\tGT\t0/1\n"
        )
        source = self._source_rows(self.conn, execution)
        interpretations = self._interpretation_rows(self.conn, execution)
        run = self.validate(execution)
        self.assertEqual(run.reference_mode, "verified")
        rows = self._results(self.conn, run.reference_validation_id)
        self.assertEqual([r[2] for r in rows],
                         ["passed"] * 5 + ["failed", "failed", "passed", "unverified", "failed", "unverified"])
        self.assertEqual(rows[7][3], "unverified")  # mitochondrial gate
        self.assertIn("REC_REF_MISMATCH", rows[5][8])
        self.assertIn("REC_REF_MISMATCH", rows[6][8])
        self.assertIn("REC_CONTIG_UNKNOWN", rows[8][8])
        self.assertIn("REC_REF_INTERVAL_OUT_OF_RANGE", rows[9][8])
        self.assertEqual(rows[10][7], "no_reference_base")
        self.assertEqual(source, self._source_rows(self.conn, execution))
        self.assertEqual(interpretations, self._interpretation_rows(self.conn, execution))
        stored = self.conn.execute(
            "SELECT comparison_profile, software_version FROM wes_wgs.reference_validation "
            "WHERE reference_validation_id = %s", (run.reference_validation_id,),
        ).fetchone()
        self.assertEqual(stored, (COMPARISON_PROFILE, VERIFIED_SOFTWARE_VERSION))
        reused = self.validate(execution)
        self.assertTrue(reused.reused)
        self.assertEqual(reused.reference_mode, "verified")
        self.assertEqual(run.reference_validation_id, reused.reference_validation_id)

    def test_legacy_result_cannot_authorize_verified_reuse(self):
        execution = self.execution("chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n")
        old = validate_execution(self.conn, execution, self.reference_id)
        self.assertEqual(old.reference_mode, "controlled")
        self.assertEqual(self._results(self.conn, old.reference_validation_id)[0][2], "unverified")
        verified = self.validate(execution)
        self.assertNotEqual(old.reference_validation_id, verified.reference_validation_id)
        self.assertEqual(self._results(self.conn, verified.reference_validation_id)[0][2], "passed")
        controlled = validate_execution(self.conn, execution, self.reference_id,
                                        sequences={"chr1": "ACGTACGTAA"})
        self.assertEqual(controlled.reference_validation_id, old.reference_validation_id)

    def test_missing_unknown_unapproved_and_conflicting_inputs(self):
        execution = self.execution("chr1\t1\t.\tA\tT\t.\t.\t.\tGT\t0/1\n")
        register_reference(self.conn, assembly="GRCh38", dataset_name="legacy-only",
                           dataset_version="1", contigs=[ReferenceContig("chr1", "ACGT")])
        for kwargs, code in (
            ({"reference_release_id": None}, "REFERENCE_RELEASE_REQUIRED"),
            ({"reference_release_id": "missing"}, "REFERENCE_NOT_FOUND"),
            ({"reference_release_id": "legacy-only"}, "REFERENCE_NOT_APPROVED"),
            ({"fasta_path": None}, "REFERENCE_RESOURCE_UNAVAILABLE"),
            ({"sequences": {"chr1": "A"}}, "REFERENCE_INPUT_CONFLICT"),
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ReferenceValidationError) as raised:
                self.validate(execution, **kwargs)
            self.assertEqual(raised.exception.code, code)
            self.assertNotIn(str(self.directory), str(raised.exception))
        with self.assertRaises(ReferenceValidationError) as raised:
            validate_execution(self.conn, execution, "another-id", reference_release_id="tiny-release",
                               fasta_path=self.fa, index_path=self.fai, index_id="fai")
        self.assertEqual(raised.exception.code, "REFERENCE_INPUT_CONFLICT")
        with self.assertRaises(ReferenceValidationError) as raised:
            validate_execution(self.conn, execution)
        self.assertEqual(raised.exception.code, "REFERENCE_RELEASE_REQUIRED")

    def test_missing_and_modified_files_abort_before_writing(self):
        execution = self.execution("chr1\t1\t.\tA\tT\t.\t.\t.\tGT\t0/1\n")
        for path, code in ((self.fa, "REFERENCE_FASTA_MISSING"), (self.fai, "REFERENCE_INDEX_MISSING")):
            data = path.read_bytes()
            path.unlink()
            with self.assertRaises(ReferenceValidationError) as raised:
                self.validate(execution)
            self.assertEqual(raised.exception.code, code)
            path.write_bytes(data + b"x")
            with self.assertRaises(ReferenceValidationError) as raised:
                self.validate(execution)
            self.assertEqual(raised.exception.code, code.replace("MISSING", "INTEGRITY"))
            self.assertNotIn(str(path), str(raised.exception))
            path.write_bytes(data)
        self.assertEqual(self.conn.execute(
            "SELECT count(*) FROM wes_wgs.reference_validation WHERE parser_execution_id = %s",
            (execution,),
        ).fetchone()[0], 0)

    def test_build_mismatch_and_invalid_position_preserve_rules(self):
        execution = self.execution("chr1\t1\t.\tA\tT\t.\t.\t.\tGT\t0/1\n", build="GRCh37")
        run = self.validate(execution)
        row = self._results(self.conn, run.reference_validation_id)[0]
        self.assertEqual(row[2], "unverified")
        self.assertEqual(row[8], ["VCF_REFERENCE_BUILD_MISMATCH"])

    def test_change_during_validation_rolls_back_results(self):
        execution = self.execution("chr1\t1\t.\tA\tT\t.\t.\t.\tGT\t0/1\n")

        def mutate(_):
            self.fai.write_bytes(self.fai.read_bytes() + b"x")

        run = self.validate(execution, after_results=mutate)
        self.assertEqual((run.execution_status, run.error_code), ("failed", "REFERENCE_CHANGED"))
        self.assertEqual(self._results(self.conn, run.reference_validation_id), [])
        self.assertEqual(self.conn.execute(
            "SELECT execution_status FROM wes_wgs.reference_validation WHERE reference_validation_id = %s",
            (run.reference_validation_id,),
        ).fetchone()[0], "failed")

    def test_registered_invalid_index_is_rejected(self):
        execution = self.execution("chr1\t1\t.\tA\tT\t.\t.\t.\tGT\t0/1\n")
        fasta, index = fixture_bytes()
        bad_index = index.replace(b"chr1\t10\t6", b"chr1\t10\t7")
        manifest = make_manifest(fasta, bad_index)
        manifest["release_id"] = "bad-index"
        register_reference_release(
            self.conn, manifest=manifest, resources={"genome": fasta, "fai": bad_index},
            trust_policy=approved(manifest),
        )
        self.fai.write_bytes(bad_index)
        with self.assertRaises(ReferenceValidationError) as raised:
            self.validate(execution, reference_release_id="bad-index")
        self.assertEqual(raised.exception.code, "REFERENCE_INDEX_INVALID")

    def test_read_failure_rolls_back_partial_results(self):
        execution = self.execution(
            "chr1\t1\t.\tA\tT\t.\t.\t.\tGT\t0/1\n"
            "chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n"
        )
        original = rr.VerifiedReference.read
        calls = 0

        def fail_second(reader, *args):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise rr.SequenceReadError("sensitive filesystem location")
            return original(reader, *args)

        with patch.object(rr.VerifiedReference, "read", fail_second):
            run = self.validate(execution)
        self.assertEqual((run.execution_status, run.error_code), ("failed", "REFERENCE_READ_FAILED"))
        self.assertEqual(self._results(self.conn, run.reference_validation_id), [])
        self.assertNotIn("sensitive", str(run))

    def test_handles_close_on_success_and_exception(self):
        execution = self.execution("chr1\t1\t.\tA\tT\t.\t.\t.\tGT\t0/1\n")
        opened = []
        original = rr.open_registered_reference

        def capture(*args, **kwargs):
            handle = original(*args, **kwargs)
            opened.append(handle)
            return handle

        def explode(_):
            raise RuntimeError("test failure")

        with patch.object(rr, "open_registered_reference", side_effect=capture):
            self.validate(execution)
            with self.assertRaisesRegex(RuntimeError, "test failure"):
                self.validate(execution, rerun=True, after_results=explode)
        self.assertEqual(len(opened), 2)
        for handle in opened:
            self.assertTrue(handle._fasta.file.closed)
            self.assertTrue(handle._index.file.closed)
        self.assertEqual(self.conn.execute(
            "SELECT count(*) FROM wes_wgs.reference_validation WHERE parser_execution_id = %s "
            "AND execution_status = 'running'", (execution,),
        ).fetchone()[0], 0)

    def test_concurrent_independent_validations(self):
        import psycopg

        execution = self.execution("chr1\t1\t.\tA\tT\t.\t.\t.\tGT\t0/1\n")
        self.conn.commit()
        barrier = threading.Barrier(2)

        def run():
            with psycopg.connect(self.url) as conn, conn.transaction():
                barrier.wait(timeout=20)
                return validate_execution(conn, execution, reference_release_id="tiny-release",
                                          fasta_path=self.fa, index_path=self.fai, index_id="fai")

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: run(), range(2)))
        self.assertEqual(results[0].reference_validation_id, results[1].reference_validation_id)
        self.assertEqual(sorted(r.reused for r in results), [False, True])
