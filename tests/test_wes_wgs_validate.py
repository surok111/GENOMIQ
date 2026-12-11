"""Reference validation workflow on migration 0002.

The admin connection is TEST_DATABASE_URL. These tests create
``genomiq_wes_wgs_validate`` from that connection. They refuse port 5432
and refuse a database named postgres.
"""

from __future__ import annotations

import sys
import tempfile
import threading
import unittest
import uuid
from pathlib import Path
from urllib.parse import urlparse, urlunparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from tests.postgres_isolation import database_identity, test_database_url
from wes_wgs_ingest.execute import run_parser, select_sealed_extraction
from wes_wgs_ingest.extract import publish_extraction
from wes_wgs_ingest.validate import (
    COMPARISON_PROFILE,
    ReferenceContig,
    ValidationError,
    register_reference,
    validate_execution,
)
from wes_wgs_schema.migrate import upgrade
from wes_wgs_schema.repository import (
    get_analysis_pointers,
    insert_analysis,
    insert_analysis_source,
    insert_subject,
)

SCHEMA_DATABASE = "genomiq_wes_wgs_validate"
BASES = "ACGTACGT"


def _replace_database(url: str, database: str) -> str:
    parsed = urlparse(url)
    return urlunparse(parsed._replace(path="/" + database))


def _recreate_database(admin_url: str, name: str) -> None:
    import psycopg

    host, port, database = database_identity(admin_url)
    if port == "5432":
        raise AssertionError("refusing reference tests on port 5432")
    if database == "postgres" or name == "postgres":
        raise AssertionError("refusing the database named postgres")
    if database == name:
        raise AssertionError("refusing to drop the admin database")
    if host != "loopback":
        raise AssertionError(f"refusing reference tests on host {host}")
    admin = psycopg.connect(admin_url, autocommit=True)
    try:
        admin.execute(
            """
            SELECT pg_terminate_backend(pid)
            FROM pg_stat_activity
            WHERE datname = %s AND pid <> pg_backend_pid()
            """,
            (name,),
        )
        admin.execute(f'DROP DATABASE IF EXISTS "{name}"')
        admin.execute(f'CREATE DATABASE "{name}"')
    finally:
        admin.close()


def _vcf(body: str, *, reference: str | None = "GRCh38") -> str:
    declaration = f"##reference={reference}\n" if reference else ""
    return (
        "##fileformat=VCFv4.2\n"
        + declaration
        + '##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">\n'
        + "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS\n"
        + body
    )


def _write(directory: Path, name: str, text: str) -> Path:
    path = directory / name
    path.write_bytes(text.encode("utf-8"))
    return path


class ReferenceValidationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = test_database_url()
        host, port, database = database_identity(source)
        if port == "5432":
            raise AssertionError("refusing reference tests on port 5432")
        if database in {"postgres", SCHEMA_DATABASE}:
            raise AssertionError(f"refusing reference tests on database {database}")
        if host != "loopback":
            raise AssertionError(f"refusing reference tests on host {host}")
        cls.admin_url = source
        cls.schema_url = _replace_database(source, SCHEMA_DATABASE)

    def setUp(self):
        import psycopg

        _recreate_database(self.admin_url, SCHEMA_DATABASE)
        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
        self._temporary = tempfile.TemporaryDirectory()
        self.directory = Path(self._temporary.name)

    def tearDown(self):
        self._temporary.cleanup()

    def test_matching_reference_is_idempotent_and_leaves_prior_rows_unchanged(self):
        import psycopg

        path = _write(
            self.directory,
            "match.vcf",
            _vcf("chr1\t2\t.\tc\tG\t.\t.\t.\tGT\t0/1\n"),
        )
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                execution_id = self._execution(conn, path)
                before_source = self._source_rows(conn, execution_id)
                before_interpretation = self._interpretation_rows(conn, execution_id)
                reference_id = register_reference(
                    conn,
                    assembly="GRCh38",
                    dataset_name="unit",
                    dataset_version="1",
                    contigs=(ReferenceContig("chr1", BASES, aliases=("1",)),),
                )
                again = register_reference(
                    conn,
                    assembly="GRCh38",
                    dataset_name="unit",
                    dataset_version="1",
                    contigs=(ReferenceContig("chr1", BASES, aliases=("1",)),),
                )
                self.assertEqual(again, reference_id)
                result = validate_execution(
                    conn,
                    execution_id,
                    reference_id,
                    sequences={"chr1": BASES},
                )
                reused = validate_execution(
                    conn,
                    execution_id,
                    reference_id,
                    sequences={"chr1": BASES},
                )
                self.assertFalse(result.reused)
                self.assertTrue(reused.reused)
                self.assertEqual(reused.reference_validation_id, result.reference_validation_id)
                self.assertEqual(result.execution_status, "completed")
                self.assertEqual(result.record_count, 1)
                self.assertEqual(result.allele_count, 1)
                row = self._results(conn, result.reference_validation_id)[0]
                self.assertEqual(row[2], "passed")
                self.assertEqual(row[3], "passed")
                self.assertEqual(row[4], "c")
                self.assertFalse(row[6])
                self.assertEqual(self._source_rows(conn, execution_id), before_source)
                self.assertEqual(
                    self._interpretation_rows(conn, execution_id),
                    before_interpretation,
                )
                pointers = get_analysis_pointers(conn, result.analysis_id)
                self.assertIsNone(pointers.current_evaluation_id)
                self.assertIsNone(pointers.file_outcome)
                self.assertEqual(self._later_rows(conn), (0, 0, 0, 0))
                stored = conn.execute(
                    """
                    SELECT analysis_id, source_artifact_id, comparison_profile, execution_status
                    FROM wes_wgs.reference_validation
                    WHERE reference_validation_id = %s
                    """,
                    (result.reference_validation_id,),
                ).fetchone()
                execution = conn.execute(
                    """
                    SELECT analysis_id, source_artifact_id
                    FROM wes_wgs.parser_execution
                    WHERE parser_execution_id = %s
                    """,
                    (execution_id,),
                ).fetchone()
                self.assertEqual(stored[0], execution[0])
                self.assertEqual(stored[1], execution[1])
                self.assertEqual(stored[2], COMPARISON_PROFILE)
                self.assertEqual(stored[3], "completed")

    def test_reference_distinctions_stay_on_the_validation_rows(self):
        import psycopg

        path = _write(
            self.directory,
            "distinctions.vcf",
            _vcf(
                "chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n"
                "chr1\t2\t.\tT\tG\t.\t.\t.\tGT\t0/1\n"
                "chr1\t0\t.\tA\tC\t.\t.\t.\tGT\t0/1\n"
                "chr1\t9\t.\tA\tC\t.\t.\t.\tGT\t0/1\n"
                "chr1\t10\t.\tA\tC\t.\t.\t.\tGT\t0/1\n"
                "chr1\t8\t.\tGT\tA\t.\t.\t.\tGT\t0/1\n"
                "chr2\t2\t.\tA\tC\t.\t.\t.\tGT\t0/1\n"
                "chr1\t3\t.\tG\t.\t.\t.\t.\tGT\t0/0\n"
                "chrM\t1\t.\tA\tC\t.\t.\t.\tGT\t0/1\n"
                "1\t2\t.\tC\tT\t.\t.\t.\tGT\t0/1\n"
                "chr1\t4\t.\tT\t<DEL>\t.\t.\t.\tGT\t0/1\n"
                "chr1\t5\t.\tA\n"
            ),
        )
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                execution_id = self._execution(conn, path)
                reference_id = register_reference(
                    conn,
                    assembly="GRCh38",
                    dataset_name="unit",
                    dataset_version="1",
                    contigs=(
                        ReferenceContig("chr1", BASES, aliases=("1",)),
                        ReferenceContig("chrM", "AAAA", mitochondrial=True),
                    ),
                )
                result = validate_execution(
                    conn,
                    execution_id,
                    reference_id,
                    sequences={"chr1": BASES, "chrM": "AAAA"},
                )
                rows = {
                    (row[0], row[1], row[4], row[5]): row
                    for row in self._results(conn, result.reference_validation_id)
                }
                matched = rows[("chr1", "2", "C", "G")]
                mismatched = rows[("chr1", "2", "T", "G")]
                telomeric = rows[("chr1", "0", "A", "C")]
                telomeric_end = rows[("chr1", "9", "A", "C")]
                out_of_range = rows[("chr1", "10", "A", "C")]
                overhang = rows[("chr1", "8", "GT", "A")]
                unknown = rows[("chr2", "2", "A", "C")]
                no_alternate = rows[("chr1", "3", "G", ".")]
                mitochondrial = rows[("chrM", "1", "A", "C")]
                alias = rows[("1", "2", "C", "T")]
                symbolic = rows[("chr1", "4", "T", "<DEL>")]
                self.assertEqual(matched[2], "passed")
                self.assertEqual(matched[3], "passed")
                self.assertEqual(mismatched[2], "failed")
                self.assertIn("REC_REF_MISMATCH", mismatched[8])
                self.assertEqual(mismatched[3], "failed")
                self.assertEqual(
                    conn.execute(
                        """
                        SELECT interpretation.allele_state
                        FROM wes_wgs.parser_allele_interpretation AS interpretation
                        JOIN wes_wgs.source_record AS record
                          ON record.source_record_id = interpretation.source_record_id
                        WHERE interpretation.parser_execution_id = %s
                          AND record.chrom = 'chr1'
                          AND record.pos_text = '2'
                          AND record.ref_text = 'T'
                        """,
                        (execution_id,),
                    ).fetchone()[0],
                    "USABLE",
                )
                self.assertEqual(telomeric[2], "unverified")
                self.assertEqual(telomeric[7], "no_reference_base")
                self.assertNotIn("REC_POS_OUT_OF_RANGE", telomeric[8])
                self.assertEqual(telomeric_end[7], "no_reference_base")
                self.assertEqual(out_of_range[2], "failed")
                self.assertEqual(out_of_range[8], ["REC_POS_OUT_OF_RANGE"])
                self.assertEqual(overhang[2], "failed")
                self.assertEqual(overhang[8], ["REC_REF_INTERVAL_OUT_OF_RANGE"])
                self.assertNotIn("REC_REF_MISMATCH", overhang[8])
                self.assertEqual(unknown[2], "unverified")
                self.assertEqual(unknown[8], ["REC_CONTIG_UNKNOWN"])
                self.assertNotIn("REC_POS_OUT_OF_RANGE", unknown[8])
                self.assertEqual(no_alternate[2], "unverified")
                self.assertIn("REC_NO_ALTERNATE", no_alternate[8])
                self.assertIsNone(no_alternate[3])
                self.assertTrue(mitochondrial[6])
                self.assertIn("REC_CONTIG_MITO", mitochondrial[8])
                self.assertEqual(mitochondrial[2], "passed")
                self.assertEqual(mitochondrial[3], "unverified")
                self.assertEqual(alias[2], "passed")
                self.assertEqual(alias[3], "passed")
                self.assertEqual(symbolic[2], "passed")
                self.assertEqual(symbolic[3], "unverified")
                unparsed = conn.execute(
                    """
                    SELECT result.finding_codes, result.result, count(allele.source_allele_id)
                    FROM wes_wgs.reference_validation_record AS result
                    JOIN wes_wgs.source_record AS record
                      ON record.source_record_id = result.source_record_id
                    LEFT JOIN wes_wgs.source_allele AS allele
                      ON allele.source_record_id = record.source_record_id
                    WHERE result.reference_validation_id = %s
                      AND record.retention = 'unparsed'
                    GROUP BY result.finding_codes, result.result
                    """,
                    (result.reference_validation_id,),
                ).fetchone()
                self.assertEqual(unparsed[0], [])
                self.assertEqual(unparsed[1], "unverified")
                self.assertEqual(unparsed[2], 0)
                self.assertIsNone(get_analysis_pointers(conn, result.analysis_id).file_outcome)

    def test_missing_and_mismatched_reference_identity_are_not_base_mismatches(self):
        import psycopg

        matched = _write(self.directory, "present.vcf", _vcf("chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n"))
        missing_build = _write(
            self.directory,
            "nobody.vcf",
            _vcf("chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n", reference=None),
        )
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                execution_id = self._execution(conn, matched)
                reference_id = register_reference(
                    conn,
                    assembly="GRCh38",
                    dataset_name="unit",
                    dataset_version="1",
                    contigs=(ReferenceContig("chr1", BASES),),
                )
                other_build = register_reference(
                    conn,
                    assembly="GRCh37",
                    dataset_name="unit",
                    dataset_version="1",
                    contigs=(ReferenceContig("chr1", BASES),),
                )
                with self.assertRaises(ValidationError):
                    validate_execution(
                        conn,
                        execution_id,
                        reference_id,
                        sequences={"chr1": "AAAAAAAA"},
                    )
                self.assertEqual(
                    conn.execute("SELECT count(*) FROM wes_wgs.reference_validation").fetchone()[0],
                    0,
                )
                absent_bases = validate_execution(conn, execution_id, reference_id)
                absent_row = self._results(conn, absent_bases.reference_validation_id)[0]
                self.assertEqual(absent_row[2], "unverified")
                self.assertNotIn("REC_REF_MISMATCH", absent_row[8])
                mismatched = validate_execution(
                    conn,
                    execution_id,
                    other_build,
                    sequences={"chr1": BASES},
                )
                mismatched_row = self._results(conn, mismatched.reference_validation_id)[0]
                self.assertEqual(mismatched_row[2], "unverified")
                self.assertEqual(mismatched_row[8], ["VCF_REFERENCE_BUILD_MISMATCH"])
                self.assertNotEqual(
                    mismatched.reference_validation_id,
                    absent_bases.reference_validation_id,
                )
                missing = self._execution(conn, missing_build)
                missing_reference = register_reference(
                    conn,
                    assembly="GRCh38",
                    dataset_name="unit",
                    dataset_version="2",
                    contigs=(ReferenceContig("chr1", BASES),),
                )
                missing_result = validate_execution(
                    conn,
                    missing,
                    missing_reference,
                    sequences={"chr1": BASES},
                )
                missing_row = self._results(conn, missing_result.reference_validation_id)[0]
                self.assertEqual(missing_row[2], "unverified")
                self.assertEqual(missing_row[8], ["VCF_BUILD_MISSING"])
                self.assertNotIn("REC_REF_MISMATCH", missing_row[8])

    def test_a_failed_validation_keeps_its_id_and_a_retry_is_new(self):
        import psycopg

        path = _write(self.directory, "retry.vcf", _vcf("chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n"))
        seen: dict[str, object] = {}

        def stop(validation_id: str) -> None:
            seen["id"] = validation_id
            seen["rows"] = conn.execute(
                """
                SELECT count(*)
                FROM wes_wgs.reference_validation_record
                WHERE reference_validation_id = %s
                """,
                (validation_id,),
            ).fetchone()[0]
            raise ValidationError("stop after results")

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                execution_id = self._execution(conn, path)
                reference_id = register_reference(
                    conn,
                    assembly="GRCh38",
                    dataset_name="unit",
                    dataset_version="1",
                    contigs=(ReferenceContig("chr1", BASES),),
                )
                failed = validate_execution(
                    conn,
                    execution_id,
                    reference_id,
                    sequences={"chr1": BASES},
                    after_results=stop,
                )
                self.assertGreater(seen["rows"], 0)
                self.assertEqual(failed.reference_validation_id, seen["id"])
                self.assertEqual(failed.execution_status, "failed")
                self.assertEqual(failed.record_count, 0)
                self.assertEqual(
                    conn.execute(
                        "SELECT count(*) FROM wes_wgs.reference_validation_record"
                    ).fetchone()[0],
                    0,
                )
                retried = validate_execution(
                    conn,
                    execution_id,
                    reference_id,
                    sequences={"chr1": BASES},
                )
                self.assertNotEqual(
                    retried.reference_validation_id,
                    failed.reference_validation_id,
                )
                self.assertEqual(retried.execution_status, "completed")
                self.assertFalse(retried.reused)
            stored = conn.execute(
                """
                SELECT execution_status
                FROM wes_wgs.reference_validation
                WHERE reference_validation_id = %s
                """,
                (failed.reference_validation_id,),
            ).fetchone()
            self.assertEqual(stored[0], "failed")
            self.assertEqual(
                conn.execute(
                    """
                    SELECT count(*)
                    FROM wes_wgs.reference_validation_record
                    WHERE reference_validation_id = %s
                    """,
                    (retried.reference_validation_id,),
                ).fetchone()[0],
                1,
            )
            self.assertIsNone(get_analysis_pointers(conn, failed.analysis_id).file_outcome)

    def test_caller_rollback_drops_the_uncommitted_validation(self):
        import psycopg

        path = _write(self.directory, "rollback.vcf", _vcf("chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n"))
        with psycopg.connect(self.schema_url) as conn:
            with self.assertRaises(ValidationError):
                with conn.transaction():
                    execution_id = self._execution(conn, path)
                    reference_id = register_reference(
                        conn,
                        assembly="GRCh38",
                        dataset_name="unit",
                        dataset_version="1",
                        contigs=(ReferenceContig("chr1", BASES),),
                    )
                    validate_execution(
                        conn,
                        execution_id,
                        reference_id,
                        sequences={"chr1": BASES},
                    )
                    raise ValidationError("caller rolls back")
            self.assertEqual(
                conn.execute("SELECT count(*) FROM wes_wgs.reference_validation").fetchone()[0],
                0,
            )
            self.assertEqual(
                conn.execute(
                    "SELECT count(*) FROM wes_wgs.reference_validation_record"
                ).fetchone()[0],
                0,
            )

    def test_same_execution_validation_is_serialized(self):
        import psycopg

        path = _write(self.directory, "race.vcf", _vcf("chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n"))
        with psycopg.connect(self.schema_url) as setup:
            with setup.transaction():
                execution_id = self._execution(setup, path)
                reference_id = register_reference(
                    setup,
                    assembly="GRCh38",
                    dataset_name="unit",
                    dataset_version="1",
                    contigs=(ReferenceContig("chr1", BASES),),
                )
        first: dict[str, object] = {}
        second: dict[str, object] = {}
        errors: list[BaseException] = []
        started = threading.Event()
        release = threading.Event()

        def hold(validation_id: str) -> None:
            count = conn1.execute(
                """
                SELECT count(*)
                FROM wes_wgs.reference_validation
                WHERE parser_execution_id = %s AND execution_status = 'running'
                """,
                (execution_id,),
            ).fetchone()[0]
            first["running"] = count
            first["id"] = validation_id
            started.set()
            if not release.wait(20):
                raise ValidationError("concurrency release timed out")

        def publish_first() -> None:
            try:
                with conn1.transaction():
                    first["result"] = validate_execution(
                        conn1,
                        execution_id,
                        reference_id,
                        sequences={"chr1": BASES},
                        after_results=hold,
                    )
            except BaseException as exc:
                errors.append(exc)
                started.set()
                release.set()

        def publish_second() -> None:
            if not started.wait(20):
                errors.append(ValidationError("the first validation did not reach its lock"))
                return
            try:
                with conn2.transaction():
                    second["result"] = validate_execution(
                        conn2,
                        execution_id,
                        reference_id,
                        sequences={"chr1": BASES},
                    )
            except BaseException as exc:
                errors.append(exc)

        conn1 = psycopg.connect(self.schema_url)
        conn2 = psycopg.connect(self.schema_url)
        try:
            first_thread = threading.Thread(target=publish_first)
            second_thread = threading.Thread(target=publish_second)
            first_thread.start()
            second_thread.start()
            self.assertTrue(started.wait(20))
            release.set()
            first_thread.join(30)
            second_thread.join(30)
            self.assertEqual(errors, [])
            created = first["result"]
            reused = second["result"]
            self.assertFalse(created.reused)
            self.assertTrue(reused.reused)
            self.assertEqual(reused.reference_validation_id, created.reference_validation_id)
            self.assertEqual(first["running"], 1)
        finally:
            release.set()
            conn1.close()
            conn2.close()

    def _execution(self, conn, path: Path) -> str:
        extraction = publish_extraction(conn, path)
        subject_id = str(uuid.uuid4())
        analysis_id = str(uuid.uuid4())
        insert_subject(conn, subject_id)
        insert_analysis(
            conn,
            analysis_id,
            subject_id,
            contract_version="1.9",
            germline_assertion="true",
        )
        insert_analysis_source(conn, analysis_id, extraction.source_artifact_id)
        select_sealed_extraction(conn, analysis_id, extraction.source_extraction_id)
        return run_parser(conn, analysis_id, path).parser_execution_id

    def _results(self, conn, reference_validation_id: str) -> list[tuple]:
        return conn.execute(
            """
            SELECT record.chrom, record.pos_text, result.result, allele_result.result,
                   record.ref_text, record.alt_text, result.mitochondrial,
                   result.internal_disposition, result.finding_codes
            FROM wes_wgs.reference_validation_record AS result
            JOIN wes_wgs.source_record AS record
              ON record.source_record_id = result.source_record_id
            LEFT JOIN wes_wgs.source_allele AS allele
              ON allele.source_record_id = record.source_record_id
            LEFT JOIN wes_wgs.reference_validation_allele AS allele_result
              ON allele_result.reference_validation_id = result.reference_validation_id
             AND allele_result.source_allele_id = allele.source_allele_id
            WHERE result.reference_validation_id = %s
            ORDER BY record.line_number, allele.alt_index
            """,
            (reference_validation_id,),
        ).fetchall()

    def _source_rows(self, conn, parser_execution_id: str) -> list[tuple]:
        return conn.execute(
            """
            SELECT record.line_number, record.retention, record.chrom, record.pos_text,
                   record.ref_text, record.alt_text, allele.alt_index, allele.alt_token
            FROM wes_wgs.parser_execution AS execution
            JOIN wes_wgs.source_record AS record
              ON record.source_extraction_id = execution.source_extraction_id
            LEFT JOIN wes_wgs.source_allele AS allele
              ON allele.source_record_id = record.source_record_id
            WHERE execution.parser_execution_id = %s
            ORDER BY record.line_number, allele.alt_index
            """,
            (parser_execution_id,),
        ).fetchall()

    def _interpretation_rows(self, conn, parser_execution_id: str) -> list[tuple]:
        return conn.execute(
            """
            SELECT source_record_id, record_state, genotype_text
            FROM wes_wgs.parser_record_interpretation
            WHERE parser_execution_id = %s
            ORDER BY source_record_id
            """,
            (parser_execution_id,),
        ).fetchall()

    def _later_rows(self, conn) -> tuple[int, int, int, int]:
        counts = []
        for table in (
            "normalized_variant",
            "normalization_link",
            "observation",
            "analysis_acceptance_evaluation",
        ):
            counts.append(conn.execute(f"SELECT count(*) FROM wes_wgs.{table}").fetchone()[0])
        return tuple(counts)
