"""Analysis-scoped normalization on the current schema.

The admin connection is TEST_DATABASE_URL. These tests create
``genomiq_wes_wgs_normalize`` from that connection. They refuse port 5432
and refuse a database named postgres.
"""

from __future__ import annotations

import hashlib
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
from wes_wgs_ingest.normalize import (
    METHOD_NAME,
    METHOD_VERSION,
    NormalizationError,
    left_align,
    normalize_allele,
)
from wes_wgs_ingest.validate import ReferenceContig, register_reference, validate_execution
from wes_wgs_schema.migrate import upgrade
from wes_wgs_schema.repository import (
    get_analysis_pointers,
    insert_analysis,
    insert_analysis_source,
    insert_reference_contig,
    insert_reference_sequence,
    insert_subject,
)

SCHEMA_DATABASE = "genomiq_wes_wgs_normalize"
BASES = "GACGTAAA"


def _replace_database(url: str, database: str) -> str:
    parsed = urlparse(url)
    return urlunparse(parsed._replace(path="/" + database))


def _recreate_database(admin_url: str, name: str) -> None:
    import psycopg

    host, port, database = database_identity(admin_url)
    if port == "5432":
        raise AssertionError("refusing normalization tests on port 5432")
    if database == "postgres" or name == "postgres":
        raise AssertionError("refusing the database named postgres")
    if database == name:
        raise AssertionError("refusing to drop the admin database")
    if host != "loopback":
        raise AssertionError(f"refusing normalization tests on host {host}")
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


def _new_ids() -> tuple[str, str, str]:
    return f"request-{uuid.uuid4()}", str(uuid.uuid4()), str(uuid.uuid4())


def _reference_with_length(conn, sequence: str, declared_length: int) -> str:
    """Store a checksum of ``sequence`` with a different contig length."""
    sequence_sha = hashlib.sha256(sequence.encode("utf-8")).hexdigest()
    reference_id = str(uuid.uuid4())
    manifest = (
        "genomiq-reference-manifest/1\n"
        "assembly=GRCh38\n"
        "dataset_name=unit\n"
        "dataset_version=length\n"
        "contig_count=1\n"
        "contigs:\n"
        f"contig\tchr1\t{declared_length}\t0\t{sequence_sha}\t0\n"
    )
    insert_reference_sequence(
        conn,
        reference_id,
        assembly="GRCh38",
        dataset_name="unit",
        dataset_version="length",
        contig_count=1,
        manifest_text=manifest,
        content_sha256=hashlib.sha256(manifest.encode("utf-8")).hexdigest(),
    )
    insert_reference_contig(
        conn,
        reference_id,
        contig_name="chr1",
        contig_length=declared_length,
        mitochondrial=False,
        sequence_sha256=sequence_sha,
        alias_count=0,
    )
    return reference_id


class NormalizationWorkflowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = test_database_url()
        host, port, database = database_identity(source)
        if port == "5432":
            raise AssertionError("refusing normalization tests on port 5432")
        if database in {"postgres", SCHEMA_DATABASE}:
            raise AssertionError(f"refusing normalization tests on database {database}")
        if host != "loopback":
            raise AssertionError(f"refusing normalization tests on host {host}")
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

    def test_successful_normalization_is_idempotent_and_build_aware(self):
        import psycopg

        path = _write(
            self.directory,
            "success.vcf",
            _vcf(
                "chr1\t4\t.\tg\tA\t.\t.\t.\tGT\t0/1\n"
                "chr1\t4\t.\tG\tA\t.\t.\t.\tGT\t0/1\n"
                "chr1\t1\t.\tGAC\tG\t.\t.\t.\tGT\t0/1\n"
                "1\t5\t.\tT\tC\t.\t.\t.\tGT\t0/1\n"
            ),
        )
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                analysis_id, link_id = self._assert_successful_normalization(conn, path)
        with psycopg.connect(self.schema_url) as fresh:
            stored = fresh.execute(
                """
                SELECT normalization_status
                FROM wes_wgs.normalization_link
                WHERE normalization_link_id = %s
                """,
                (link_id,),
            ).fetchone()
            pointers = fresh.execute(
                """
                SELECT current_evaluation_id, file_outcome
                FROM wes_wgs.analysis
                WHERE analysis_id = %s
                """,
                (analysis_id,),
            ).fetchone()
        self.assertEqual(stored, ("SUCCEEDED",))
        self.assertEqual(pointers, (None, None))

    def _assert_successful_normalization(self, conn, path: Path) -> None:
        execution_id, analysis_id = self._execution(conn, path)
        before_source = self._source_rows(conn, execution_id)
        before_interpretation = self._interpretation_rows(conn, execution_id)
        reference_id = self._reference(conn)
        validation_id = validate_execution(
            conn,
            execution_id,
            reference_id,
            sequences={"chr1": BASES},
        ).reference_validation_id
        alleles = self._alleles(conn, execution_id)
        snv, same_identity, indel, alias = alleles
        request_id, link_id, variant_id = _new_ids()
        bases = {"chr1": BASES}
        created = normalize_allele(
            conn,
            analysis_id=analysis_id,
            parser_execution_id=execution_id,
            source_allele_id=snv[0],
            normalization_request_id=request_id,
            normalization_link_id=link_id,
            normalized_variant_id=variant_id,
            reference_validation_id=validation_id,
            sequences=bases,
        )
        replayed = normalize_allele(
            conn,
            analysis_id=analysis_id,
            parser_execution_id=execution_id,
            source_allele_id=snv[0],
            normalization_request_id=request_id,
            normalization_link_id=link_id,
            normalized_variant_id=variant_id,
            reference_validation_id=validation_id,
            sequences=bases,
        )
        self.assertFalse(created.reused)
        self.assertTrue(replayed.reused)
        self.assertEqual(replayed.normalization_link_id, link_id)
        self.assertEqual(created.reference_build, "GRCh38")
        self.assertEqual(created.contig, "chr1")
        self.assertEqual((created.position, created.ref_allele, created.alt_allele), (4, "G", "A"))
        self.assertEqual(snv[4], "g")
        self.assertEqual(snv[7], "A")
        with self.assertRaises(NormalizationError) as mismatched:
            normalize_allele(
                conn,
                analysis_id=analysis_id,
                parser_execution_id=execution_id,
                source_allele_id=snv[0],
                normalization_request_id=request_id,
                normalization_link_id=str(uuid.uuid4()),
                normalized_variant_id=variant_id,
                reference_validation_id=validation_id,
                sequences=bases,
            )
        self.assertEqual(str(mismatched.exception), "normalization payload does not match")
        self.assertEqual(self._count(conn, "normalization_request"), 1)
        other_variant = str(uuid.uuid4())
        with self.assertRaises(NormalizationError):
            normalize_allele(
                conn,
                analysis_id=analysis_id,
                parser_execution_id=execution_id,
                source_allele_id=same_identity[0],
                normalization_request_id="same-identity-new-variant",
                normalization_link_id=str(uuid.uuid4()),
                normalized_variant_id=other_variant,
                reference_validation_id=validation_id,
                sequences=bases,
            )
        self.assertEqual(self._count(conn, "normalization_request"), 1)
        shared = normalize_allele(
            conn,
            analysis_id=analysis_id,
            parser_execution_id=execution_id,
            source_allele_id=same_identity[0],
            normalization_request_id="same-identity",
            normalization_link_id=str(uuid.uuid4()),
            normalized_variant_id=variant_id,
            reference_validation_id=validation_id,
            sequences=bases,
        )
        self.assertEqual(shared.normalized_variant_id, variant_id)
        self.assertEqual(self._count(conn, "normalized_variant"), 1)
        deletion = normalize_allele(
            conn,
            analysis_id=analysis_id,
            parser_execution_id=execution_id,
            source_allele_id=indel[0],
            normalization_request_id="indel",
            normalization_link_id=str(uuid.uuid4()),
            normalized_variant_id=str(uuid.uuid4()),
            reference_validation_id=validation_id,
            sequences=bases,
        )
        self.assertEqual(
            (deletion.position, deletion.ref_allele, deletion.alt_allele),
            (1, "GAC", "G"),
        )
        renamed = normalize_allele(
            conn,
            analysis_id=analysis_id,
            parser_execution_id=execution_id,
            source_allele_id=alias[0],
            normalization_request_id="alias",
            normalization_link_id=str(uuid.uuid4()),
            normalized_variant_id=str(uuid.uuid4()),
            reference_validation_id=validation_id,
            sequences=bases,
        )
        self.assertEqual(renamed.contig, "chr1")
        self.assertEqual((renamed.position, renamed.ref_allele, renamed.alt_allele), (5, "T", "C"))
        self.assertEqual(alias[2], "1")
        self.assertEqual(self._source_rows(conn, execution_id), before_source)
        self.assertEqual(self._interpretation_rows(conn, execution_id), before_interpretation)
        pointers = get_analysis_pointers(conn, analysis_id)
        self.assertIsNone(pointers.current_evaluation_id)
        self.assertIsNone(pointers.file_outcome)
        self.assertEqual(self._count(conn, "observation"), 0)
        self.assertEqual(self._count(conn, "analysis_acceptance_evaluation"), 0)
        self.assertEqual(
            conn.execute(
                """
                SELECT count(*)
                FROM wes_wgs.normalized_variant
                WHERE reference_build = 'GRCh37'
                """
            ).fetchone()[0],
            0,
        )
        self.assertEqual(
            conn.execute(
                """
                SELECT method_name, method_version
                FROM wes_wgs.normalization_link
                WHERE normalization_link_id = %s
                """,
                (link_id,),
            ).fetchone(),
            (METHOD_NAME, METHOD_VERSION),
        )
        return analysis_id, link_id

    def test_multiallelic_records_normalize_each_alt_index(self):
        import psycopg

        path = _write(
            self.directory,
            "multi.vcf",
            _vcf("chr1\t2\t.\tC\tG,T\t.\t.\t.\tGT\t1/2\n"),
        )
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                self._multiallelic(conn, path)

    def _multiallelic(self, conn, path: Path) -> None:
        execution_id, analysis_id = self._execution(conn, path)
        reference_id = register_reference(
            conn,
            assembly="GRCh38",
            dataset_name="unit",
            dataset_version="1",
            contigs=(ReferenceContig("chr1", "ACGTACGT"),),
        )
        validation_id = validate_execution(
            conn,
            execution_id,
            reference_id,
            sequences={"chr1": "ACGTACGT"},
        ).reference_validation_id
        alleles = self._alleles(conn, execution_id)
        self.assertEqual([row[6] for row in alleles], [1, 2])
        self.assertEqual(alleles[0][5], "G,T")
        runs = []
        for allele in alleles:
            runs.append(
                normalize_allele(
                    conn,
                    analysis_id=analysis_id,
                    parser_execution_id=execution_id,
                    source_allele_id=allele[0],
                    normalization_request_id=f"alt-{allele[6]}",
                    normalization_link_id=str(uuid.uuid4()),
                    normalized_variant_id=str(uuid.uuid4()),
                    reference_validation_id=validation_id,
                    sequences={"chr1": "ACGTACGT"},
                )
            )
        self.assertEqual(
            [(run.position, run.ref_allele, run.alt_allele) for run in runs],
            [(2, "C", "G"), (2, "C", "T")],
        )
        self.assertNotEqual(runs[0].normalized_variant_id, runs[1].normalized_variant_id)
        self.assertEqual(self._count(conn, "normalized_variant"), 2)
        self.assertEqual(self._count(conn, "observation"), 0)
        self.assertEqual(alleles[0][5], "G,T")
        pointers = get_analysis_pointers(conn, analysis_id)
        self.assertIsNone(pointers.current_evaluation_id)
        self.assertIsNone(pointers.file_outcome)

    def test_missing_mismatch_unsupported_and_failed_stay_distinct(self):
        import psycopg

        matched = _write(self.directory, "matched.vcf", _vcf("chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n"))
        mismatched = _write(self.directory, "mismatched.vcf", _vcf("chr1\t2\t.\tT\tG\t.\t.\t.\tGT\t0/1\n"))
        missing_build = _write(
            self.directory,
            "nobody.vcf",
            _vcf("chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n", reference=None),
        )
        symbolic = _write(self.directory, "symbolic.vcf", _vcf("chr1\t1\t.\tA\t<DEL>\t.\t.\t.\tGT\t0/1\n"))
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                self._assert_reference_distinctions(conn, matched, mismatched, missing_build, symbolic)
            with conn.transaction():
                failed_analysis = self._commit_failed_attempt(conn, mismatched)
            self.assertEqual(
                conn.execute(
                    """
                    SELECT normalization_status
                    FROM wes_wgs.normalization_link
                    WHERE analysis_id = %s
                    ORDER BY normalization_status
                    """,
                    (failed_analysis,),
                ).fetchall(),
                [("FAILED",), ("FAILED",)],
            )
            self.assertEqual(
                conn.execute(
                    """
                    SELECT count(*)
                    FROM wes_wgs.normalization_link
                    WHERE analysis_id = %s AND normalized_variant_id IS NOT NULL
                    """,
                    (failed_analysis,),
                ).fetchone()[0],
                0,
            )
            pointers = get_analysis_pointers(conn, failed_analysis)
            self.assertIsNone(pointers.current_evaluation_id)
            self.assertIsNone(pointers.file_outcome)

    def _commit_failed_attempt(self, conn, path: Path) -> str:
        execution_id, analysis_id = self._execution(conn, path)
        reference_id = register_reference(
            conn,
            assembly="GRCh38",
            dataset_name="unit",
            dataset_version="failed",
            contigs=(ReferenceContig("chr1", "ACGTACGT"),),
        )
        validation = validate_execution(
            conn,
            execution_id,
            reference_id,
            sequences={"chr1": "ACGTACGT"},
        )
        allele_id = self._alleles(conn, execution_id)[0][0]
        first = self._normalize(
            conn,
            analysis_id,
            execution_id,
            allele_id,
            validation.reference_validation_id,
            "committed-failed-1",
        )
        second = self._normalize(
            conn,
            analysis_id,
            execution_id,
            allele_id,
            validation.reference_validation_id,
            "committed-failed-2",
        )
        self.assertEqual(first.normalization_status, "FAILED")
        self.assertEqual(second.normalization_status, "FAILED")
        self.assertNotEqual(first.normalization_link_id, second.normalization_link_id)
        return analysis_id

    def _assert_reference_distinctions(self, conn, matched, mismatched, missing_build, symbolic) -> None:
        execution_id, analysis_id = self._execution(conn, matched)
        reference_id = register_reference(
            conn,
            assembly="GRCh38",
            dataset_name="unit",
            dataset_version="1",
            contigs=(ReferenceContig("chr1", "ACGTACGT"),),
        )
        other_build = register_reference(
            conn,
            assembly="GRCh37",
            dataset_name="unit",
            dataset_version="1",
            contigs=(ReferenceContig("chr1", "ACGTACGT"),),
        )
        allele_id = self._alleles(conn, execution_id)[0][0]
        absent = validate_execution(conn, execution_id, reference_id)
        missing_bases = self._normalize(
            conn,
            analysis_id,
            execution_id,
            allele_id,
            absent.reference_validation_id,
            "missing-bases",
        )
        self.assertEqual(missing_bases.normalization_status, "NOT_ASSESSED")
        self.assertIsNone(missing_bases.normalized_variant_id)
        self.assertIsNone(missing_bases.reference_build)
        passed = validate_execution(
            conn,
            execution_id,
            reference_id,
            sequences={"chr1": "ACGTACGT"},
            rerun=True,
        )
        succeeded = self._normalize(
            conn,
            analysis_id,
            execution_id,
            allele_id,
            passed.reference_validation_id,
            "passed",
            sequences={"chr1": "ACGTACGT"},
        )
        self.assertEqual(succeeded.normalization_status, "SUCCEEDED")
        self.assertEqual(succeeded.reference_build, "GRCh38")
        self.assertEqual((succeeded.position, succeeded.ref_allele, succeeded.alt_allele), (2, "C", "G"))
        self.assertEqual(missing_bases.normalization_status, "NOT_ASSESSED")
        mismatched_validation = validate_execution(
            conn,
            execution_id,
            other_build,
            sequences={"chr1": "ACGTACGT"},
        )
        blocked = self._normalize(
            conn,
            analysis_id,
            execution_id,
            allele_id,
            mismatched_validation.reference_validation_id,
            "other-build",
        )
        self.assertEqual(blocked.normalization_status, "BLOCKED")
        self.assertIsNone(blocked.reference_build)
        self.assertEqual(
            conn.execute(
                """
                SELECT finding_codes
                FROM wes_wgs.reference_validation_record
                WHERE reference_validation_id = %s
                """,
                (mismatched_validation.reference_validation_id,),
            ).fetchone()[0],
            ["VCF_REFERENCE_BUILD_MISMATCH"],
        )
        self.assertEqual(
            conn.execute(
                """
                SELECT count(*)
                FROM wes_wgs.normalized_variant
                WHERE reference_build = 'GRCh37'
                """
            ).fetchone()[0],
            0,
        )
        failed_execution, failed_analysis = self._execution(conn, mismatched)
        failed_reference = register_reference(
            conn,
            assembly="GRCh38",
            dataset_name="unit",
            dataset_version="2",
            contigs=(ReferenceContig("chr1", "ACGTACGT"),),
        )
        failed_validation = validate_execution(
            conn,
            failed_execution,
            failed_reference,
            sequences={"chr1": "ACGTACGT"},
        )
        failed_allele = self._alleles(conn, failed_execution)[0][0]
        first_failure = self._normalize(
            conn,
            failed_analysis,
            failed_execution,
            failed_allele,
            failed_validation.reference_validation_id,
            "failed-1",
        )
        second_failure = self._normalize(
            conn,
            failed_analysis,
            failed_execution,
            failed_allele,
            failed_validation.reference_validation_id,
            "failed-2",
        )
        self.assertEqual(first_failure.normalization_status, "FAILED")
        self.assertEqual(second_failure.normalization_status, "FAILED")
        self.assertIsNone(first_failure.normalized_variant_id)
        self.assertNotEqual(
            first_failure.normalization_link_id,
            second_failure.normalization_link_id,
        )
        self.assertEqual(
            conn.execute(
                """
                SELECT method_name, method_version
                FROM wes_wgs.normalization_link
                WHERE normalization_link_id IN (%s, %s)
                ORDER BY method_name, method_version
                """,
                (
                    first_failure.normalization_link_id,
                    second_failure.normalization_link_id,
                ),
            ).fetchall(),
            [(METHOD_NAME, METHOD_VERSION), (METHOD_NAME, METHOD_VERSION)],
        )
        missing_execution, missing_analysis = self._execution(conn, missing_build)
        missing_reference = register_reference(
            conn,
            assembly="GRCh38",
            dataset_name="unit",
            dataset_version="3",
            contigs=(ReferenceContig("chr1", "ACGTACGT"),),
        )
        missing_validation = validate_execution(
            conn,
            missing_execution,
            missing_reference,
            sequences={"chr1": "ACGTACGT"},
        )
        missing = self._normalize(
            conn,
            missing_analysis,
            missing_execution,
            self._alleles(conn, missing_execution)[0][0],
            missing_validation.reference_validation_id,
            "missing-build",
        )
        self.assertEqual(missing.normalization_status, "NOT_ASSESSED")
        self.assertIsNone(missing.normalized_variant_id)
        symbolic_execution, symbolic_analysis = self._execution(conn, symbolic)
        symbolic_reference = register_reference(
            conn,
            assembly="GRCh38",
            dataset_name="unit",
            dataset_version="4",
            contigs=(ReferenceContig("chr1", "AAAA"),),
        )
        symbolic_validation = validate_execution(
            conn,
            symbolic_execution,
            symbolic_reference,
            sequences={"chr1": "AAAA"},
        )
        symbolic_allele = self._alleles(conn, symbolic_execution)[0]
        unsupported = self._normalize(
            conn,
            symbolic_analysis,
            symbolic_execution,
            symbolic_allele[0],
            symbolic_validation.reference_validation_id,
            "symbolic",
        )
        self.assertEqual(unsupported.normalization_status, "BLOCKED")
        self.assertIsNone(unsupported.normalized_variant_id)
        self.assertEqual(
            conn.execute(
                """
                SELECT allele_state, primary_class
                FROM wes_wgs.parser_allele_interpretation
                WHERE parser_execution_id = %s AND source_allele_id = %s
                """,
                (symbolic_execution, symbolic_allele[0]),
            ).fetchone(),
            ("UNSUPPORTED", "symbolic"),
        )
        self.assertEqual(symbolic_allele[7], "<DEL>")
        self.assertIsNone(get_analysis_pointers(conn, analysis_id).file_outcome)

    def test_supersession_is_per_analysis(self):
        import psycopg

        path = _write(self.directory, "shared.vcf", _vcf("chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n"))
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                self._assert_supersession(conn, path)

    def _assert_supersession(self, conn, path: Path) -> None:
        first_execution, first_analysis = self._execution(conn, path)
        reference_id = register_reference(
            conn,
            assembly="GRCh38",
            dataset_name="unit",
            dataset_version="1",
            contigs=(ReferenceContig("chr1", "ACGTACGT"),),
        )
        first_validation = validate_execution(
            conn,
            first_execution,
            reference_id,
            sequences={"chr1": "ACGTACGT"},
        ).reference_validation_id
        allele_id = self._alleles(conn, first_execution)[0][0]
        variant_id = str(uuid.uuid4())
        first = self._normalize(
            conn,
            first_analysis,
            first_execution,
            allele_id,
            first_validation,
            "analysis-a",
            variant_id=variant_id,
            sequences={"chr1": "ACGTACGT"},
        )
        extraction = publish_extraction(conn, path)
        second_analysis = self._analysis(conn, extraction.source_artifact_id)
        select_sealed_extraction(conn, second_analysis, extraction.source_extraction_id)
        second_execution = run_parser(conn, second_analysis, path).parser_execution_id
        second_validation = validate_execution(
            conn,
            second_execution,
            reference_id,
            sequences={"chr1": "ACGTACGT"},
        ).reference_validation_id
        with self.assertRaises(NormalizationError):
            self._normalize(
                conn,
                second_analysis,
                second_execution,
                allele_id,
                second_validation,
                "analysis-b-new-variant",
                sequences={"chr1": "ACGTACGT"},
            )
        self.assertEqual(self._count(conn, "normalization_request"), 1)
        second = self._normalize(
            conn,
            second_analysis,
            second_execution,
            allele_id,
            second_validation,
            "analysis-b",
            variant_id=variant_id,
            sequences={"chr1": "ACGTACGT"},
        )
        self.assertEqual(second.normalization_status, "SUCCEEDED")
        self.assertEqual(second.normalized_variant_id, variant_id)
        self.assertEqual(second.analysis_id, second_analysis)
        replacement_execution = run_parser(
            conn, first_analysis, path, rerun=True
        ).parser_execution_id
        replacement_validation = validate_execution(
            conn,
            replacement_execution,
            reference_id,
            sequences={"chr1": "ACGTACGT"},
        ).reference_validation_id
        with self.assertRaises(NormalizationError):
            self._normalize(
                conn,
                first_analysis,
                replacement_execution,
                allele_id,
                replacement_validation,
                "analysis-a-again",
                variant_id=variant_id,
                sequences={"chr1": "ACGTACGT"},
            )
        self.assertEqual(
            self._status(conn, first.normalization_link_id),
            "SUCCEEDED",
        )
        replaced = normalize_allele(
            conn,
            analysis_id=first_analysis,
            parser_execution_id=replacement_execution,
            source_allele_id=allele_id,
            normalization_request_id="analysis-a-replace",
            normalization_link_id=str(uuid.uuid4()),
            normalized_variant_id=variant_id,
            reference_validation_id=replacement_validation,
            sequences={"chr1": "ACGTACGT"},
            supersede=True,
        )
        self.assertEqual(replaced.normalization_status, "SUCCEEDED")
        self.assertEqual(replaced.parser_execution_id, replacement_execution)
        self.assertEqual(self._status(conn, first.normalization_link_id), "SUPERSEDED")
        stored = conn.execute(
            """
            SELECT parser_execution_id, normalized_variant_id, reference_validation_id
            FROM wes_wgs.normalization_link
            WHERE normalization_link_id = %s
            """,
            (first.normalization_link_id,),
        ).fetchone()
        self.assertEqual(
            tuple(str(item) for item in stored),
            (str(first_execution), variant_id, str(first_validation)),
        )
        self.assertEqual(self._status(conn, second.normalization_link_id), "SUCCEEDED")
        self.assertEqual(
            conn.execute(
                """
                SELECT count(*)
                FROM wes_wgs.normalization_link
                WHERE analysis_id = %s AND normalization_status = 'SUCCEEDED'
                """,
                (first_analysis,),
            ).fetchone()[0],
            1,
        )
        self.assertEqual(self._count(conn, "observation"), 0)
        self.assertIsNone(get_analysis_pointers(conn, first_analysis).file_outcome)
        self.assertIsNone(get_analysis_pointers(conn, second_analysis).file_outcome)

    def test_caller_rollback_allows_the_same_request(self):
        import psycopg

        path = _write(self.directory, "rollback.vcf", _vcf("chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n"))
        request_id, link_id, variant_id = _new_ids()
        with psycopg.connect(self.schema_url) as conn:
            with self.assertRaises(NormalizationError):
                with conn.transaction():
                    execution_id, analysis_id = self._execution(conn, path)
                    reference_id = register_reference(
                        conn,
                        assembly="GRCh38",
                        dataset_name="unit",
                        dataset_version="1",
                        contigs=(ReferenceContig("chr1", "ACGTACGT"),),
                    )
                    validation_id = validate_execution(
                        conn,
                        execution_id,
                        reference_id,
                        sequences={"chr1": "ACGTACGT"},
                    ).reference_validation_id
                    normalize_allele(
                        conn,
                        analysis_id=analysis_id,
                        parser_execution_id=execution_id,
                        source_allele_id=self._alleles(conn, execution_id)[0][0],
                        normalization_request_id=request_id,
                        normalization_link_id=link_id,
                        normalized_variant_id=variant_id,
                        reference_validation_id=validation_id,
                        sequences={"chr1": "ACGTACGT"},
                    )
                    raise NormalizationError("caller rolls back")
            self.assertEqual(self._count(conn, "normalization_request"), 0)
            self.assertEqual(self._count(conn, "normalization_link"), 0)
            self.assertEqual(self._count(conn, "normalized_variant"), 0)
            conn.rollback()
            with conn.transaction():
                execution_id, analysis_id = self._execution(conn, path)
                reference_id = register_reference(
                    conn,
                    assembly="GRCh38",
                    dataset_name="unit",
                    dataset_version="1",
                    contigs=(ReferenceContig("chr1", "ACGTACGT"),),
                )
                validation_id = validate_execution(
                    conn,
                    execution_id,
                    reference_id,
                    sequences={"chr1": "ACGTACGT"},
                ).reference_validation_id
                restored = normalize_allele(
                    conn,
                    analysis_id=analysis_id,
                    parser_execution_id=execution_id,
                    source_allele_id=self._alleles(conn, execution_id)[0][0],
                    normalization_request_id=request_id,
                    normalization_link_id=link_id,
                    normalized_variant_id=variant_id,
                    reference_validation_id=validation_id,
                    sequences={"chr1": "ACGTACGT"},
                )
                self.assertFalse(restored.reused)
                self.assertEqual(restored.normalization_link_id, link_id)
                self.assertEqual(restored.normalization_status, "SUCCEEDED")
                self.assertIsNone(get_analysis_pointers(conn, analysis_id).current_evaluation_id)
                self.assertIsNone(get_analysis_pointers(conn, analysis_id).file_outcome)

    def test_same_request_is_serialized(self):
        import psycopg

        path = _write(self.directory, "race.vcf", _vcf("chr1\t2\t.\tT\tG\t.\t.\t.\tGT\t0/1\n"))
        with psycopg.connect(self.schema_url) as setup:
            with setup.transaction():
                execution_id, analysis_id = self._execution(setup, path)
                reference_id = register_reference(
                    setup,
                    assembly="GRCh38",
                    dataset_name="unit",
                    dataset_version="1",
                    contigs=(ReferenceContig("chr1", "ACGTACGT"),),
                )
                validation_id = validate_execution(
                    setup,
                    execution_id,
                    reference_id,
                    sequences={"chr1": "ACGTACGT"},
                ).reference_validation_id
                allele_id = self._alleles(setup, execution_id)[0][0]
        request_id, link_id, variant_id = _new_ids()
        first: dict[str, object] = {}
        second: dict[str, object] = {}
        errors: list[BaseException] = []
        started = threading.Event()
        release = threading.Event()

        def hold(normalization_link_id: str) -> None:
            first["id"] = normalization_link_id
            started.set()
            if not release.wait(20):
                raise NormalizationError("concurrency release timed out")

        def publish_first() -> None:
            try:
                with conn1.transaction():
                    first["result"] = normalize_allele(
                        conn1,
                        analysis_id=analysis_id,
                        parser_execution_id=execution_id,
                        source_allele_id=allele_id,
                        normalization_request_id=request_id,
                        normalization_link_id=link_id,
                        normalized_variant_id=variant_id,
                        reference_validation_id=validation_id,
                        after_link=hold,
                    )
            except BaseException as exc:
                errors.append(exc)
                started.set()
                release.set()

        def publish_second() -> None:
            if not started.wait(20):
                errors.append(NormalizationError("the first normalization did not reach its lock"))
                return
            try:
                with conn2.transaction():
                    second["result"] = normalize_allele(
                        conn2,
                        analysis_id=analysis_id,
                        parser_execution_id=execution_id,
                        source_allele_id=allele_id,
                        normalization_request_id=request_id,
                        normalization_link_id=link_id,
                        normalized_variant_id=variant_id,
                        reference_validation_id=validation_id,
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
            self.assertEqual(created.normalization_status, "FAILED")
            self.assertFalse(created.reused)
            self.assertTrue(reused.reused)
            self.assertEqual(reused.normalization_link_id, created.normalization_link_id)
            self.assertEqual(self._count(conn1, "normalization_request"), 1)
            self.assertEqual(self._count(conn1, "normalization_link"), 1)
        finally:
            release.set()
            conn1.close()
            conn2.close()

    def test_equivalent_indels_left_align_on_the_registered_sequence(self):
        import psycopg

        homopolymer = "CAAAAAT"
        tandem = "GCACACAGT"
        plain = "ACGTACGT"
        path = _write(
            self.directory,
            "align.vcf",
            _vcf(
                "chr1\t6\t.\tAT\tT\t.\t.\t.\tGT\t0/1\n"
                "chr1\t5\t.\tAA\tA\t.\t.\t.\tGT\t0/1\n"
                "chr1\t4\t.\tA\tG\t.\t.\t.\tGT\t0/1\n"
                "chr2\t5\t.\tACA\tA\t.\t.\t.\tGT\t0/1\n"
                "chr2\t3\t.\tACA\tA\t.\t.\t.\tGT\t0/1\n"
                "chr3\t2\t.\tCG\tC\t.\t.\t.\tGT\t0/1\n"
                "chr3\t2\t.\tCGT\tCT\t.\t.\t.\tGT\t0/1\n"
            ),
        )
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                execution_id, analysis_id = self._execution(conn, path)
                before_source = self._source_rows(conn, execution_id)
                before_interpretation = self._interpretation_rows(conn, execution_id)
                reference_id = register_reference(
                    conn,
                    assembly="GRCh38",
                    dataset_name="unit",
                    dataset_version="align",
                    contigs=(
                        ReferenceContig("chr1", homopolymer),
                        ReferenceContig("chr2", tandem),
                        ReferenceContig("chr3", plain),
                    ),
                )
                validation_id = validate_execution(
                    conn,
                    execution_id,
                    reference_id,
                    sequences={"chr1": homopolymer, "chr2": tandem, "chr3": plain},
                ).reference_validation_id
                alleles = self._alleles(conn, execution_id)
                identities = [
                    (1, "CA", "C"),
                    (1, "CA", "C"),
                    (4, "A", "G"),
                    (1, "GCA", "G"),
                    (1, "GCA", "G"),
                    (2, "CG", "C"),
                    (2, "CG", "C"),
                ]
                variant_ids = [str(uuid.uuid4()) for _ in (0, 2, 3, 5)]
                chosen = [variant_ids[0], variant_ids[0], variant_ids[1], variant_ids[2], variant_ids[2], variant_ids[3], variant_ids[3]]
                runs = []
                for index, allele in enumerate(alleles):
                    runs.append(
                        normalize_allele(
                            conn,
                            analysis_id=analysis_id,
                            parser_execution_id=execution_id,
                            source_allele_id=allele[0],
                            normalization_request_id=f"align-{index}",
                            normalization_link_id=str(uuid.uuid4()),
                            normalized_variant_id=chosen[index],
                            reference_validation_id=validation_id,
                            sequences={"chr1": homopolymer, "chr2": tandem, "chr3": plain},
                        )
                    )
                self.assertEqual(
                    [(run.position, run.ref_allele, run.alt_allele) for run in runs],
                    identities,
                )
                self.assertEqual(runs[0].normalized_variant_id, runs[1].normalized_variant_id)
                self.assertEqual(runs[3].normalized_variant_id, runs[4].normalized_variant_id)
                self.assertEqual(runs[5].normalized_variant_id, runs[6].normalized_variant_id)
                self.assertEqual(runs[0].reference_build, "GRCh38")
                self.assertEqual([run.contig for run in runs], ["chr1", "chr1", "chr1", "chr2", "chr2", "chr3", "chr3"])
                self.assertEqual(self._count(conn, "normalized_variant"), 4)
                self.assertEqual(self._source_rows(conn, execution_id), before_source)
                self.assertEqual(self._interpretation_rows(conn, execution_id), before_interpretation)
                self.assertEqual(
                    [(row[2], row[3], row[6]) for row in before_source],
                    [
                        ("6", "AT", "T"),
                        ("5", "AA", "A"),
                        ("4", "A", "G"),
                        ("5", "ACA", "A"),
                        ("3", "ACA", "A"),
                        ("2", "CG", "C"),
                        ("2", "CGT", "CT"),
                    ],
                )
                pointers = get_analysis_pointers(conn, analysis_id)
                self.assertIsNone(pointers.current_evaluation_id)
                self.assertIsNone(pointers.file_outcome)
                link_id = runs[0].normalization_link_id
            stored_link = link_id
            stored_analysis = analysis_id
        with psycopg.connect(self.schema_url) as fresh:
            row = fresh.execute(
                """
                SELECT link.normalization_status, variant.position, variant.ref_allele, variant.alt_allele,
                       analysis.current_evaluation_id, analysis.file_outcome
                FROM wes_wgs.normalization_link AS link
                JOIN wes_wgs.normalized_variant AS variant
                  ON variant.normalized_variant_id = link.normalized_variant_id
                JOIN wes_wgs.analysis AS analysis
                  ON analysis.analysis_id = link.analysis_id
                WHERE link.normalization_link_id = %s
                  AND link.analysis_id = %s
                """,
                (stored_link, stored_analysis),
            ).fetchone()
        self.assertEqual(tuple(row), ("SUCCEEDED", 1, "CA", "C", None, None))

    def test_ref_disagreement_does_not_succeed(self):
        import psycopg

        path = _write(self.directory, "disagree.vcf", _vcf("chr1\t2\t.\tT\tG\t.\t.\t.\tGT\t0/1\n"))
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                execution_id, analysis_id = self._execution(conn, path)
                reference_id = register_reference(
                    conn,
                    assembly="GRCh38",
                    dataset_name="unit",
                    dataset_version="disagree",
                    contigs=(ReferenceContig("chr1", "ACGTACGT"),),
                )
                validation_id = validate_execution(
                    conn,
                    execution_id,
                    reference_id,
                    sequences={"chr1": "ACGTACGT"},
                ).reference_validation_id
                allele = self._alleles(conn, execution_id)[0]
                run = normalize_allele(
                    conn,
                    analysis_id=analysis_id,
                    parser_execution_id=execution_id,
                    source_allele_id=allele[0],
                    normalization_request_id="disagree",
                    normalization_link_id=str(uuid.uuid4()),
                    normalized_variant_id=str(uuid.uuid4()),
                    reference_validation_id=validation_id,
                    sequences={"chr1": "ACGTACGT"},
                )
                self.assertEqual(run.normalization_status, "FAILED")
                self.assertIsNone(run.normalized_variant_id)
                self.assertEqual(self._count(conn, "normalized_variant"), 0)
                self.assertEqual(allele[4], "T")
                self.assertEqual(allele[7], "G")
                pointers = get_analysis_pointers(conn, analysis_id)
                self.assertIsNone(pointers.current_evaluation_id)
                self.assertIsNone(pointers.file_outcome)

    def test_missing_reference_sequence_does_not_anchor_trim(self):
        import psycopg

        path = _write(self.directory, "nobases.vcf", _vcf("chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n"))
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                execution_id, analysis_id = self._execution(conn, path)
                reference_id = register_reference(
                    conn,
                    assembly="GRCh38",
                    dataset_name="unit",
                    dataset_version="nobases",
                    contigs=(ReferenceContig("chr1", "ACGTACGT"),),
                )
                validation_id = validate_execution(
                    conn,
                    execution_id,
                    reference_id,
                    sequences={"chr1": "ACGTACGT"},
                ).reference_validation_id
                allele_id = self._alleles(conn, execution_id)[0][0]
                missing = normalize_allele(
                    conn,
                    analysis_id=analysis_id,
                    parser_execution_id=execution_id,
                    source_allele_id=allele_id,
                    normalization_request_id="missing-sequence",
                    normalization_link_id=str(uuid.uuid4()),
                    normalized_variant_id=str(uuid.uuid4()),
                    reference_validation_id=validation_id,
                )
                self.assertEqual(missing.normalization_status, "NOT_ASSESSED")
                self.assertIsNone(missing.normalized_variant_id)
                self.assertEqual(self._count(conn, "normalized_variant"), 0)
                before_requests = self._count(conn, "normalization_request")
                with self.assertRaises(NormalizationError) as mismatched:
                    normalize_allele(
                        conn,
                        analysis_id=analysis_id,
                        parser_execution_id=execution_id,
                        source_allele_id=allele_id,
                        normalization_request_id="bad-checksum",
                        normalization_link_id=str(uuid.uuid4()),
                        normalized_variant_id=str(uuid.uuid4()),
                        reference_validation_id=validation_id,
                        sequences={"chr1": "ACGTACGA"},
                    )
                self.assertEqual(
                    str(mismatched.exception),
                    "reference bases do not match the registered contig checksum",
                )
                self.assertEqual(self._count(conn, "normalization_request"), before_requests)
                self.assertEqual(self._count(conn, "normalized_variant"), 0)
                succeeded = normalize_allele(
                    conn,
                    analysis_id=analysis_id,
                    parser_execution_id=execution_id,
                    source_allele_id=allele_id,
                    normalization_request_id="with-sequence",
                    normalization_link_id=str(uuid.uuid4()),
                    normalized_variant_id=str(uuid.uuid4()),
                    reference_validation_id=validation_id,
                    sequences={"chr1": "ACGTACGT"},
                )
                self.assertEqual(succeeded.normalization_status, "SUCCEEDED")
                self.assertEqual(
                    (succeeded.position, succeeded.ref_allele, succeeded.alt_allele),
                    (2, "C", "G"),
                )

    def test_deletion_at_contig_start_keeps_the_right_anchor(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                run = self._succeeded_identity(
                    conn,
                    "chr1\t1\t.\tAC\tC\t.\t.\t.\tGT\t0/1\n",
                    "ACGT",
                    "start-deletion.vcf",
                )
        self.assertEqual((run.position, run.ref_allele, run.alt_allele), (1, "AC", "C"))

    def test_insertion_rolled_to_contig_start_keeps_the_right_anchor(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                run = self._succeeded_identity(
                    conn,
                    "chr1\t4\t.\tA\tAA\t.\t.\t.\tGT\t0/1\n",
                    "AAAA",
                    "start-insertion.vcf",
                )
        self.assertEqual((run.position, run.ref_allele, run.alt_allele), (1, "A", "AA"))

    def test_homopolymer_deletion_at_contig_start_uses_the_right_anchor(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                execution_id, analysis_id = self._execution(
                    conn,
                    _write(
                        self.directory,
                        "homo-deletion.vcf",
                        _vcf(
                            "chr1\t3\t.\tAA\tA\t.\t.\t.\tGT\t0/1\n"
                            "chr1\t2\t.\tAA\tA\t.\t.\t.\tGT\t0/1\n"
                        ),
                    ),
                )
                before_source = self._source_rows(conn, execution_id)
                before_interpretation = self._interpretation_rows(conn, execution_id)
                reference_id = register_reference(
                    conn,
                    assembly="GRCh38",
                    dataset_name="unit",
                    dataset_version="homo-deletion",
                    contigs=(ReferenceContig("chr1", "AAAA"),),
                )
                validation_id = validate_execution(
                    conn,
                    execution_id,
                    reference_id,
                    sequences={"chr1": "AAAA"},
                ).reference_validation_id
                variant_id = str(uuid.uuid4())
                runs = []
                for index, allele in enumerate(self._alleles(conn, execution_id)):
                    runs.append(
                        normalize_allele(
                            conn,
                            analysis_id=analysis_id,
                            parser_execution_id=execution_id,
                            source_allele_id=allele[0],
                            normalization_request_id=f"homo-{index}",
                            normalization_link_id=str(uuid.uuid4()),
                            normalized_variant_id=variant_id,
                            reference_validation_id=validation_id,
                            sequences={"chr1": "AAAA"},
                        )
                    )
                self.assertEqual(
                    [(run.position, run.ref_allele, run.alt_allele) for run in runs],
                    [(1, "AA", "A"), (1, "AA", "A")],
                )
                self.assertEqual(runs[0].normalized_variant_id, runs[1].normalized_variant_id)
                self._assert_reference_slice("AAAA", runs[0])
                self.assertEqual(self._source_rows(conn, execution_id), before_source)
                self.assertEqual(self._interpretation_rows(conn, execution_id), before_interpretation)
                pointers = get_analysis_pointers(conn, analysis_id)
                self.assertIsNone(pointers.current_evaluation_id)
                self.assertIsNone(pointers.file_outcome)

    def test_insertion_at_contig_start_stays_at_position_1(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                run = self._succeeded_identity(
                    conn,
                    "chr1\t1\t.\tA\tAG\t.\t.\t.\tGT\t0/1\n",
                    "ACGT",
                    "start-stay.vcf",
                )
        self.assertEqual((run.position, run.ref_allele, run.alt_allele), (1, "A", "AG"))

    def test_indel_at_contig_end_stays_within_the_contig(self):
        import psycopg

        bases = "ACGT"
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                execution_id, analysis_id = self._execution(
                    conn,
                    _write(
                        self.directory,
                        "end.vcf",
                        _vcf(
                            "chr1\t3\t.\tGT\tG\t.\t.\t.\tGT\t0/1\n"
                            "chr1\t4\t.\tT\tTA\t.\t.\t.\tGT\t0/1\n"
                        ),
                    ),
                )
                before_source = self._source_rows(conn, execution_id)
                before_interpretation = self._interpretation_rows(conn, execution_id)
                reference_id = register_reference(
                    conn,
                    assembly="GRCh38",
                    dataset_name="unit",
                    dataset_version="end",
                    contigs=(ReferenceContig("chr1", bases),),
                )
                validation_id = validate_execution(
                    conn,
                    execution_id,
                    reference_id,
                    sequences={"chr1": bases},
                ).reference_validation_id
                runs = []
                for index, allele in enumerate(self._alleles(conn, execution_id)):
                    runs.append(
                        normalize_allele(
                            conn,
                            analysis_id=analysis_id,
                            parser_execution_id=execution_id,
                            source_allele_id=allele[0],
                            normalization_request_id=f"end-{index}",
                            normalization_link_id=str(uuid.uuid4()),
                            normalized_variant_id=str(uuid.uuid4()),
                            reference_validation_id=validation_id,
                            sequences={"chr1": bases},
                        )
                    )
                self.assertEqual(
                    [(run.position, run.ref_allele, run.alt_allele) for run in runs],
                    [(3, "GT", "G"), (4, "T", "TA")],
                )
                for run in runs:
                    self._assert_reference_slice(bases, run)
                self.assertEqual(self._source_rows(conn, execution_id), before_source)
                self.assertEqual(self._interpretation_rows(conn, execution_id), before_interpretation)
                pointers = get_analysis_pointers(conn, analysis_id)
                self.assertIsNone(pointers.current_evaluation_id)
                self.assertIsNone(pointers.file_outcome)

    def test_no_right_anchor_stores_no_successful_variant(self):
        import psycopg

        path = _write(self.directory, "no-anchor.vcf", _vcf("chr1\t1\t.\tA\tC\t.\t.\t.\tGT\t0/1\n"))
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                execution_id, _analysis_id = self._execution(conn, path)
                reference_id = register_reference(
                    conn,
                    assembly="GRCh38",
                    dataset_name="unit",
                    dataset_version="no-anchor",
                    contigs=(ReferenceContig("chr1", "A"),),
                )
                validate_execution(
                    conn,
                    execution_id,
                    reference_id,
                    sequences={"chr1": "A"},
                )
                with self.assertRaises(NormalizationError) as caught:
                    left_align(1, "A", "", "A")
                self.assertEqual(
                    str(caught.exception),
                    "the allele has no parsimonious REF and ALT on its declared build",
                )
                self.assertEqual(self._count(conn, "normalized_variant"), 0)
                self.assertEqual(self._count(conn, "normalization_link"), 0)
                self.assertEqual(
                    conn.execute(
                        """
                        SELECT count(*)
                        FROM wes_wgs.normalization_link
                        WHERE normalization_status = 'SUCCEEDED'
                        """
                    ).fetchone()[0],
                    0,
                )

    def test_reference_length_mismatch_is_not_a_checksum_mismatch(self):
        import psycopg

        sequence = "ACGTACGT"
        path = _write(self.directory, "length.vcf", _vcf("chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n"))
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                execution_id, analysis_id = self._execution(conn, path)
                reference_id = _reference_with_length(conn, sequence, 100)
                validation_id = validate_execution(
                    conn,
                    execution_id,
                    reference_id,
                    sequences={"chr1": sequence},
                ).reference_validation_id
                before_requests = self._count(conn, "normalization_request")
                with self.assertRaises(NormalizationError) as caught:
                    normalize_allele(
                        conn,
                        analysis_id=analysis_id,
                        parser_execution_id=execution_id,
                        source_allele_id=self._alleles(conn, execution_id)[0][0],
                        normalization_request_id="length-mismatch",
                        normalization_link_id=str(uuid.uuid4()),
                        normalized_variant_id=str(uuid.uuid4()),
                        reference_validation_id=validation_id,
                        sequences={"chr1": sequence},
                    )
                self.assertEqual(
                    str(caught.exception),
                    "reference bases do not match the registered contig length",
                )
                self.assertEqual(self._count(conn, "normalization_request"), before_requests)
                self.assertEqual(self._count(conn, "normalized_variant"), 0)

    def _succeeded_identity(self, conn, body: str, bases: str, filename: str):
        execution_id, analysis_id = self._execution(
            conn,
            _write(self.directory, filename, _vcf(body)),
        )
        before_source = self._source_rows(conn, execution_id)
        before_interpretation = self._interpretation_rows(conn, execution_id)
        reference_id = register_reference(
            conn,
            assembly="GRCh38",
            dataset_name="unit",
            dataset_version=filename,
            contigs=(ReferenceContig("chr1", bases),),
        )
        validation_id = validate_execution(
            conn,
            execution_id,
            reference_id,
            sequences={"chr1": bases},
        ).reference_validation_id
        allele = self._alleles(conn, execution_id)[0]
        run = normalize_allele(
            conn,
            analysis_id=analysis_id,
            parser_execution_id=execution_id,
            source_allele_id=allele[0],
            normalization_request_id=filename,
            normalization_link_id=str(uuid.uuid4()),
            normalized_variant_id=str(uuid.uuid4()),
            reference_validation_id=validation_id,
            sequences={"chr1": bases},
        )
        self._assert_reference_slice(bases, run)
        self.assertGreaterEqual(run.position, 1)
        self.assertLessEqual(run.position - 1 + len(run.ref_allele), len(bases))
        self.assertEqual(self._source_rows(conn, execution_id), before_source)
        self.assertEqual(self._interpretation_rows(conn, execution_id), before_interpretation)
        self.assertEqual(allele[4], body.split("\t")[3])
        self.assertEqual(allele[7], body.split("\t")[4])
        pointers = get_analysis_pointers(conn, analysis_id)
        self.assertIsNone(pointers.current_evaluation_id)
        self.assertIsNone(pointers.file_outcome)
        return run

    def _assert_reference_slice(self, bases: str, run) -> None:
        self.assertGreaterEqual(run.position, 1)
        end = run.position - 1 + len(run.ref_allele)
        self.assertLessEqual(end, len(bases))
        self.assertEqual(bases[run.position - 1 : end], run.ref_allele)

    def _execution(self, conn, path: Path) -> tuple[str, str]:
        extraction = publish_extraction(conn, path)
        analysis_id = self._analysis(conn, extraction.source_artifact_id)
        select_sealed_extraction(conn, analysis_id, extraction.source_extraction_id)
        return run_parser(conn, analysis_id, path).parser_execution_id, analysis_id

    def _analysis(self, conn, source_artifact_id: str) -> str:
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
        insert_analysis_source(conn, analysis_id, source_artifact_id)
        return analysis_id

    def _reference(self, conn) -> str:
        return register_reference(
            conn,
            assembly="GRCh38",
            dataset_name="unit",
            dataset_version="1",
            contigs=(ReferenceContig("chr1", BASES, aliases=("1",)),),
        )

    def _normalize(
        self,
        conn,
        analysis_id: str,
        parser_execution_id: str,
        source_allele_id: str,
        reference_validation_id: str,
        request_id: str,
        *,
        variant_id: str | None = None,
        sequences: dict[str, str] | None = None,
    ):
        return normalize_allele(
            conn,
            analysis_id=analysis_id,
            parser_execution_id=parser_execution_id,
            source_allele_id=source_allele_id,
            normalization_request_id=request_id,
            normalization_link_id=str(uuid.uuid4()),
            normalized_variant_id=variant_id or str(uuid.uuid4()),
            reference_validation_id=reference_validation_id,
            sequences=sequences,
        )

    def _alleles(self, conn, parser_execution_id: str) -> list[tuple]:
        return conn.execute(
            """
            SELECT allele.source_allele_id, record.line_number, record.chrom, record.pos_text,
                   record.ref_text, record.alt_text, allele.alt_index, allele.alt_token
            FROM wes_wgs.parser_execution AS execution
            JOIN wes_wgs.source_record AS record
              ON record.source_extraction_id = execution.source_extraction_id
            JOIN wes_wgs.source_allele AS allele
              ON allele.source_record_id = record.source_record_id
            WHERE execution.parser_execution_id = %s
            ORDER BY record.line_number, allele.alt_index
            """,
            (parser_execution_id,),
        ).fetchall()

    def _source_rows(self, conn, parser_execution_id: str) -> list[tuple]:
        return conn.execute(
            """
            SELECT record.line_number, record.chrom, record.pos_text, record.ref_text,
                   record.alt_text, allele.alt_index, allele.alt_token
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
            SELECT source_allele_id, allele_state, primary_class, allele_reasons
            FROM wes_wgs.parser_allele_interpretation
            WHERE parser_execution_id = %s
            ORDER BY source_allele_id
            """,
            (parser_execution_id,),
        ).fetchall()

    def _status(self, conn, normalization_link_id: str) -> str:
        return conn.execute(
            """
            SELECT normalization_status
            FROM wes_wgs.normalization_link
            WHERE normalization_link_id = %s
            """,
            (normalization_link_id,),
        ).fetchone()[0]

    def _count(self, conn, table: str) -> int:
        return conn.execute(f"SELECT count(*) FROM wes_wgs.{table}").fetchone()[0]
