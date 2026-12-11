"""Clinical acceptance evaluations on the current schema.

The admin connection is TEST_DATABASE_URL. These tests create
``genomiq_wes_wgs_evaluate`` from that connection. They refuse port 5432
and refuse a database named postgres.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from urllib.parse import urlparse, urlunparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from tests.postgres_isolation import database_identity, test_database_url
from wes_wgs_ingest.evaluate import EvaluationError, record_evaluation
from wes_wgs_ingest.execute import run_parser, select_sealed_extraction
from wes_wgs_ingest.extract import ExtractionError, publish_extraction
from wes_wgs_ingest.parse import ParseSession
from wes_wgs_ingest.normalize import normalize_allele
from wes_wgs_ingest.validate import ReferenceContig, register_reference, validate_execution
from wes_wgs_schema.migrate import upgrade
from wes_wgs_schema.repository import (
    get_acceptance_evaluation,
    get_analysis_pointers,
    get_parser_execution,
    insert_analysis,
    insert_analysis_source,
    insert_subject,
)

SCHEMA_DATABASE = "genomiq_wes_wgs_evaluate"
SEQUENCE = "ACGTACGT"
SNV = "chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n"


def _replace_database(url: str, database: str) -> str:
    parsed = urlparse(url)
    return urlunparse(parsed._replace(path="/" + database))


def _recreate_database(admin_url: str, name: str) -> None:
    import psycopg

    host, port, database = database_identity(admin_url)
    if port == "5432":
        raise AssertionError("refusing evaluation tests on port 5432")
    if database == "postgres" or name == "postgres":
        raise AssertionError("refusing the database named postgres")
    if database == name:
        raise AssertionError("refusing to drop the admin database")
    if host != "loopback":
        raise AssertionError(f"refusing evaluation tests on host {host}")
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


def _vcf(body: str, *, reference: str | None = "GRCh38", sites_only: bool = False) -> str:
    declaration = f"##reference={reference}\n" if reference else ""
    if sites_only:
        header = "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n"
    else:
        header = (
            '##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">\n'
            "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS\n"
        )
    return "##fileformat=VCFv4.2\n" + declaration + header + body


def _write(directory: Path, name: str, text: str) -> Path:
    path = directory / name
    path.write_bytes(text.encode("utf-8"))
    return path


def _ids(codes: set[str]) -> dict[str, str]:
    return {code: str(uuid.uuid4()) for code in codes}


class AcceptanceEvaluationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = test_database_url()
        host, port, database = database_identity(source)
        if port == "5432":
            raise AssertionError("refusing evaluation tests on port 5432")
        if database in {"postgres", SCHEMA_DATABASE}:
            raise AssertionError(f"refusing evaluation tests on database {database}")
        if host != "loopback":
            raise AssertionError(f"refusing evaluation tests on host {host}")
        cls.admin_url = source
        cls.schema_url = _replace_database(source, SCHEMA_DATABASE)

    def setUp(self):
        _recreate_database(self.admin_url, SCHEMA_DATABASE)
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
        self.directory = Path(tempfile.mkdtemp())

    def test_accepted_evaluation_cites_the_execution_and_not_the_pointer(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                ready = self._ready(conn, "accepted.vcf", SNV, "accepted", normalize=True)
                self.assertEqual(self._count(conn, "analysis_acceptance_evaluation"), 0)
                self.assertEqual(ready["status"], "SUCCEEDED")
                evaluation_id = str(uuid.uuid4())
                stored = record_evaluation(
                    conn,
                    analysis_acceptance_evaluation_id=evaluation_id,
                    parser_execution_id=ready["execution_id"],
                    reference_validation_id=ready["validation_id"],
                    decision="ACCEPTED",
                    finding_ids={},
                    record_count=1,
                    allele_count=1,
                    validation_record_count=1,
                    validation_allele_count=1,
                )
                self.assertEqual(stored.analysis_acceptance_evaluation_id, evaluation_id)
                self.assertEqual(stored.analysis_id, ready["analysis_id"])
                self.assertEqual(stored.parser_execution_id, ready["execution_id"])
                self.assertEqual(stored.source_artifact_id, ready["artifact_id"])
                self.assertEqual(stored.reference_validation_id, ready["validation_id"])
                self.assertEqual(stored.decision, "ACCEPTED")
                self.assertEqual(stored.contract_id, "genomiq-wes-wgs-vcf-input")
                self.assertEqual(stored.contract_version, "1.9")
                self.assertEqual(self._finding_codes(conn, evaluation_id), [])
                self.assertEqual(self._count(conn, "adoption_request"), 0)
                self.assertEqual(self._count(conn, "observation"), 0)
                self._assert_pointers_null(conn, ready["analysis_id"])

    def test_each_decision_keeps_its_closed_gates(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                warnings = self._ready(
                    conn,
                    "sites.vcf",
                    "chr1\t2\t.\tC\tG\t.\t.\t.\n",
                    "sites",
                    sites_only=True,
                    normalize=True,
                )
                self._expect(
                    conn,
                    warnings,
                    "ACCEPTED_WITH_WARNINGS",
                    {"VCF_SITES_ONLY"},
                    forbidden={"ACCEPTED", "BLOCKED", "REJECTED"},
                )
                missing_gt = self._ready(
                    conn,
                    "missing-gt.vcf",
                    "chr1\t3\t.\tG\tA\t.\t.\t.\tGT\t.\n",
                    "missing-gt",
                    normalize=True,
                )
                self.assertEqual(missing_gt["status"], "SUCCEEDED")
                self._expect(
                    conn,
                    missing_gt,
                    "ACCEPTED_WITH_WARNINGS",
                    {"REC_GT_MISSING"},
                    forbidden={"ACCEPTED"},
                )
                absent = self._ready(
                    conn,
                    "absent.vcf",
                    SNV,
                    "absent",
                    germline="absent",
                    register=True,
                )
                self._expect(
                    conn,
                    absent,
                    "BLOCKED",
                    {"VCF_GERMLINE_NOT_DECLARED"},
                    forbidden={"REJECTED", "ACCEPTED"},
                    cite_validation=False,
                )
                malformed = self._ready(
                    conn,
                    "malformed.vcf",
                    SNV,
                    "malformed",
                    germline="malformed",
                    register=True,
                )
                self._expect(
                    conn,
                    malformed,
                    "BLOCKED",
                    {"VCF_GERMLINE_MALFORMED"},
                    forbidden={"REJECTED", "ACCEPTED"},
                    cite_validation=False,
                )
                missing_build = self._ready(
                    conn,
                    "no-build.vcf",
                    SNV,
                    "no-build",
                    reference=None,
                )
                self._expect(
                    conn,
                    missing_build,
                    "BLOCKED",
                    {"VCF_BUILD_MISSING"},
                    forbidden={"ACCEPTED", "REJECTED"},
                    cite_validation=False,
                )
                mismatched = self._ready(
                    conn,
                    "mismatch.vcf",
                    "chr1\t2\t.\tT\tG\t.\t.\t.\tGT\t0/1\n",
                    "mismatch",
                    normalize=False,
                    validate=True,
                )
                self._expect(
                    conn,
                    mismatched,
                    "BLOCKED",
                    {"REC_REF_MISMATCH"},
                    forbidden={"ACCEPTED", "REJECTED"},
                )
                rejected = self._ready(
                    conn,
                    "not-germline.vcf",
                    SNV,
                    "not-germline",
                    germline="false",
                    register=True,
                )
                self._expect(
                    conn,
                    rejected,
                    "REJECTED",
                    {"VCF_NOT_GERMLINE"},
                    forbidden={"BLOCKED", "ACCEPTED"},
                    cite_validation=False,
                )
                gvcf = self._ready(
                    conn,
                    "gvcf.vcf",
                    "chr1\t2\t.\tC\t<NON_REF>\t.\t.\t.\tGT\t0/0\n",
                    "gvcf",
                    register=True,
                )
                self._expect(
                    conn,
                    gvcf,
                    "REJECTED",
                    {"VCF_GVCF_UNSUPPORTED"},
                    forbidden={"BLOCKED"},
                    cite_validation=False,
                )
                columns = self._ready(
                    conn,
                    "columns.vcf",
                    "chr1\t2\t.\tC\n",
                    "columns",
                    register=True,
                )
                self._expect(
                    conn,
                    columns,
                    "REJECTED",
                    {"REC_COLUMNS"},
                    forbidden={"ACCEPTED_WITH_WARNINGS", "BLOCKED"},
                    cite_validation=False,
                )

    def test_confirmed_build_without_a_registered_sequence_is_blocked(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                ready = self._ready(conn, "no-reference.vcf", SNV, "no-reference")
                self._expect(
                    conn,
                    ready,
                    "BLOCKED",
                    {"VCF_REFERENCE_NOT_CONFIGURED"},
                    forbidden={"ACCEPTED", "REJECTED"},
                    cite_validation=False,
                )

    def test_decision_findings_and_counts_must_match_the_gates(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                ready = self._ready(
                    conn,
                    "sites-wrong.vcf",
                    "chr1\t2\t.\tC\tG\t.\t.\t.\n",
                    "sites-wrong",
                    sites_only=True,
                    normalize=True,
                )
                before = self._count(conn, "analysis_acceptance_evaluation")
                with self.assertRaises(EvaluationError) as decision:
                    record_evaluation(
                        conn,
                        analysis_acceptance_evaluation_id=str(uuid.uuid4()),
                        parser_execution_id=ready["execution_id"],
                        reference_validation_id=ready["validation_id"],
                        decision="ACCEPTED",
                        finding_ids={},
                    )
                self.assertEqual(
                    str(decision.exception),
                    "acceptance decision does not match the execution gates",
                )
                with self.assertRaises(EvaluationError) as findings:
                    record_evaluation(
                        conn,
                        analysis_acceptance_evaluation_id=str(uuid.uuid4()),
                        parser_execution_id=ready["execution_id"],
                        reference_validation_id=ready["validation_id"],
                        decision="ACCEPTED_WITH_WARNINGS",
                        finding_ids=_ids({"REC_UNSUPPORTED"}),
                    )
                self.assertEqual(
                    str(findings.exception),
                    "acceptance findings do not match the closed gates",
                )
                with self.assertRaises(EvaluationError) as counted:
                    record_evaluation(
                        conn,
                        analysis_acceptance_evaluation_id=str(uuid.uuid4()),
                        parser_execution_id=ready["execution_id"],
                        reference_validation_id=ready["validation_id"],
                        decision="ACCEPTED_WITH_WARNINGS",
                        finding_ids=_ids({"VCF_SITES_ONLY"}),
                        record_count=9,
                    )
                self.assertEqual(
                    str(counted.exception),
                    "application-supplied count does not match the execution",
                )
                self.assertEqual(self._count(conn, "analysis_acceptance_evaluation"), before)
                self.assertEqual(self._count(conn, "analysis_acceptance_finding"), 0)

    def test_finding_code_must_be_in_the_catalog(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                ready = self._ready(conn, "catalog.vcf", SNV, "catalog", normalize=True)
                with self.assertRaises(EvaluationError) as caught:
                    record_evaluation(
                        conn,
                        analysis_acceptance_evaluation_id=str(uuid.uuid4()),
                        parser_execution_id=ready["execution_id"],
                        reference_validation_id=ready["validation_id"],
                        decision="ACCEPTED",
                        finding_ids={"NOT_A_CODE": str(uuid.uuid4())},
                    )
                self.assertEqual(str(caught.exception), "finding code is not in the catalog")
                self.assertEqual(self._count(conn, "analysis_acceptance_evaluation"), 0)
                self.assertEqual(self._count(conn, "analysis_acceptance_finding"), 0)

    def test_evaluation_update_and_delete_are_rejected(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                ready = self._ready(conn, "immutable.vcf", SNV, "immutable", normalize=True)
                evaluation_id = str(uuid.uuid4())
                record_evaluation(
                    conn,
                    analysis_acceptance_evaluation_id=evaluation_id,
                    parser_execution_id=ready["execution_id"],
                    reference_validation_id=ready["validation_id"],
                    decision="ACCEPTED",
                    finding_ids={},
                )
            with self.assertRaises(psycopg.Error) as updated:
                with conn.transaction():
                    conn.execute(
                        """
                        UPDATE wes_wgs.analysis_acceptance_evaluation
                           SET decision = decision
                         WHERE analysis_acceptance_evaluation_id = %s
                        """,
                        (evaluation_id,),
                    )
            self.assertIn("an acceptance evaluation is immutable", str(updated.exception))
            with self.assertRaises(psycopg.Error) as deleted:
                with conn.transaction():
                    conn.execute(
                        """
                        DELETE FROM wes_wgs.analysis_acceptance_evaluation
                        WHERE analysis_acceptance_evaluation_id = %s
                        """,
                        (evaluation_id,),
                    )
            self.assertIn("an acceptance evaluation is immutable", str(deleted.exception))
            stored = get_acceptance_evaluation(conn, evaluation_id)
            self.assertEqual(stored.decision, "ACCEPTED")
            self.assertEqual(stored.parser_execution_id, ready["execution_id"])

    def test_finding_update_and_delete_are_rejected(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                ready = self._ready(conn, "finding-immutable.vcf", SNV, "finding-immutable")
                evaluation_id = str(uuid.uuid4())
                finding_id = str(uuid.uuid4())
                record_evaluation(
                    conn,
                    analysis_acceptance_evaluation_id=evaluation_id,
                    parser_execution_id=ready["execution_id"],
                    decision="BLOCKED",
                    finding_ids={"VCF_REFERENCE_NOT_CONFIGURED": finding_id},
                )
            with self.assertRaises(psycopg.Error) as updated:
                with conn.transaction():
                    conn.execute(
                        """
                        UPDATE wes_wgs.analysis_acceptance_finding
                           SET finding_code = 'VCF_SITES_ONLY'
                         WHERE analysis_acceptance_finding_id = %s
                        """,
                        (finding_id,),
                    )
            self.assertIn("an acceptance finding is immutable", str(updated.exception))
            with self.assertRaises(psycopg.Error) as deleted:
                with conn.transaction():
                    conn.execute(
                        """
                        DELETE FROM wes_wgs.analysis_acceptance_finding
                        WHERE analysis_acceptance_finding_id = %s
                        """,
                        (finding_id,),
                    )
            self.assertIn("an acceptance finding is immutable", str(deleted.exception))
            stored = conn.execute(
                """
                SELECT analysis_acceptance_evaluation_id::text, finding_code
                FROM wes_wgs.analysis_acceptance_finding
                WHERE analysis_acceptance_finding_id = %s
                """,
                (finding_id,),
            ).fetchone()
            self.assertEqual(stored, (evaluation_id, "VCF_REFERENCE_NOT_CONFIGURED"))

    def test_not_mvp_rejection_codes_are_not_inferred(self):
        import psycopg

        refused = (
            ("not-vcf.fastq", b"@read\nACGT\n+\n!!!!\n", "VCF_NOT_VCF"),
            ("columns.vcf", b"##fileformat=VCFv4.2\n#CHROM\tPOS\n", "VCF_HEADER_COLUMNS"),
        )
        empty = (
            "empty.vcf",
            (
                "##fileformat=VCFv4.2\n"
                "##reference=GRCh38\n"
                "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS\n"
            ).encode("utf-8"),
            "VCF_NO_DATA_RECORDS",
        )
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                for name, payload, code in refused:
                    path = self.directory / name
                    path.write_bytes(payload)
                    inspection = ParseSession(path, germline="true")
                    inspection.set_retain_records(True)
                    parsed = inspection.finish()
                    self.assertIn(code, parsed.codes())
                    self.assertEqual(parsed.records, ())
                    before = self._count(conn, "source_artifact")
                    with self.assertRaises(ExtractionError) as extracted:
                        with conn.transaction():
                            publish_extraction(conn, path)
                    self.assertIn(
                        "the VCF reader stopped before every record was split",
                        str(extracted.exception),
                    )
                    self.assertNotIn(code, str(extracted.exception))
                    self.assertEqual(self._count(conn, "source_artifact"), before)
                self.assertEqual(self._count(conn, "parser_execution"), 0)
                name, payload, code = empty
                path = self.directory / name
                path.write_bytes(payload)
                extraction = publish_extraction(conn, path)
                analysis_id = self._analysis(conn, extraction.source_artifact_id, "true")
                select_sealed_extraction(conn, analysis_id, extraction.source_extraction_id)
                result = run_parser(conn, analysis_id, path)
                stored = get_parser_execution(conn, result.parser_execution_id)
                interpretations = conn.execute(
                    """
                    SELECT count(*)
                    FROM wes_wgs.parser_record_interpretation
                    WHERE parser_execution_id = %s
                    """,
                    (result.parser_execution_id,),
                ).fetchone()[0]
                self.assertEqual(stored.header_shape, "not_mvp")
                self.assertEqual(stored.build_result, "not_applicable")
                self.assertIsNone(stored.failure_reason)
                self.assertEqual(interpretations, 0)
                self.assertIn(code, result.finding_codes)
                with self.assertRaises(EvaluationError) as evaluation:
                    with conn.transaction():
                        record_evaluation(
                            conn,
                            analysis_acceptance_evaluation_id=str(uuid.uuid4()),
                            parser_execution_id=result.parser_execution_id,
                            decision="REJECTED",
                            finding_ids={code: str(uuid.uuid4())},
                        )
                self.assertIn(
                    "the execution does not store the file-level rejection code",
                    str(evaluation.exception),
                )
                self.assertEqual(self._count(conn, "analysis_acceptance_evaluation"), 0)
                self.assertEqual(self._count(conn, "analysis_acceptance_finding"), 0)
                self._assert_pointers_null(conn, analysis_id)

    def test_a_later_evaluation_leaves_the_earlier_row(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                ready = self._ready(conn, "history.vcf", SNV, "history", normalize=True)
                first_id = str(uuid.uuid4())
                record_evaluation(
                    conn,
                    analysis_acceptance_evaluation_id=first_id,
                    parser_execution_id=ready["execution_id"],
                    reference_validation_id=ready["validation_id"],
                    decision="ACCEPTED",
                    finding_ids={},
                )
                second_id = str(uuid.uuid4())
                record_evaluation(
                    conn,
                    analysis_acceptance_evaluation_id=second_id,
                    parser_execution_id=ready["execution_id"],
                    reference_validation_id=ready["validation_id"],
                    decision="ACCEPTED",
                    finding_ids={},
                )
                first = get_acceptance_evaluation(conn, first_id)
                second = get_acceptance_evaluation(conn, second_id)
                self.assertEqual(first.decision, "ACCEPTED")
                self.assertEqual(first.parser_execution_id, ready["execution_id"])
                self.assertEqual(second.decision, "ACCEPTED")
                self.assertNotEqual(first.analysis_acceptance_evaluation_id, second.analysis_acceptance_evaluation_id)
                self.assertEqual(self._count(conn, "analysis_acceptance_evaluation"), 2)
                self._assert_pointers_null(conn, ready["analysis_id"])

    def test_disagreement_and_rollback_leave_no_evaluation(self):
        import psycopg

        evaluation_id = str(uuid.uuid4())
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                ready = self._ready(conn, "partial.vcf", SNV, "partial", normalize=True)
                with self.assertRaises(EvaluationError):
                    record_evaluation(
                        conn,
                        analysis_acceptance_evaluation_id=str(uuid.uuid4()),
                        parser_execution_id=ready["execution_id"],
                        reference_validation_id=ready["validation_id"],
                        decision="BLOCKED",
                        finding_ids={},
                    )
                self.assertEqual(self._count(conn, "analysis_acceptance_evaluation"), 0)
                self.assertEqual(self._count(conn, "analysis_acceptance_finding"), 0)
            with self.assertRaises(EvaluationError):
                with conn.transaction():
                    ready = self._ready(
                        conn,
                        "rollback.vcf",
                        "chr1\t4\t.\tT\tA\t.\t.\t.\tGT\t0/1\n",
                        "rollback",
                        normalize=True,
                    )
                    record_evaluation(
                        conn,
                        analysis_acceptance_evaluation_id=evaluation_id,
                        parser_execution_id=ready["execution_id"],
                        reference_validation_id=ready["validation_id"],
                        decision="ACCEPTED",
                        finding_ids={},
                    )
                    raise EvaluationError("caller rolls back")
            self.assertEqual(self._count(conn, "analysis_acceptance_evaluation"), 0)
            self.assertEqual(self._count(conn, "analysis_acceptance_finding"), 0)
            self.assertIsNone(get_acceptance_evaluation(conn, evaluation_id))

    def test_committed_evaluation_is_visible_to_a_fresh_transaction(self):
        import psycopg

        evaluation_id = str(uuid.uuid4())
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                ready = self._ready(conn, "commit.vcf", SNV, "commit", normalize=True)
                record_evaluation(
                    conn,
                    analysis_acceptance_evaluation_id=evaluation_id,
                    parser_execution_id=ready["execution_id"],
                    reference_validation_id=ready["validation_id"],
                    decision="ACCEPTED",
                    finding_ids={},
                )
                analysis_id = ready["analysis_id"]
                execution_id = ready["execution_id"]
                validation_id = ready["validation_id"]
        with psycopg.connect(self.schema_url) as fresh:
            stored = get_acceptance_evaluation(fresh, evaluation_id)
            self.assertEqual(stored.decision, "ACCEPTED")
            self.assertEqual(stored.parser_execution_id, execution_id)
            self.assertEqual(stored.reference_validation_id, validation_id)
            self.assertEqual(self._finding_codes(fresh, evaluation_id), [])
            self._assert_pointers_null(fresh, analysis_id)

    def test_clinical_pointers_stay_null(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                ready = self._ready(conn, "pointers.vcf", SNV, "pointers", normalize=True)
                record_evaluation(
                    conn,
                    analysis_acceptance_evaluation_id=str(uuid.uuid4()),
                    parser_execution_id=ready["execution_id"],
                    reference_validation_id=ready["validation_id"],
                    decision="ACCEPTED",
                    finding_ids={},
                )
                pointers = get_analysis_pointers(conn, ready["analysis_id"])
                self.assertIsNone(pointers.current_evaluation_id)
                self.assertIsNone(pointers.file_outcome)
                self.assertEqual(self._count(conn, "adoption_request"), 0)

    def _expect(
        self,
        conn,
        ready: dict,
        decision: str,
        findings: set[str],
        *,
        forbidden: set[str],
        cite_validation: bool = True,
    ) -> None:
        self.assertNotIn(decision, forbidden)
        evaluation_id = str(uuid.uuid4())
        stored = record_evaluation(
            conn,
            analysis_acceptance_evaluation_id=evaluation_id,
            parser_execution_id=ready["execution_id"],
            reference_validation_id=ready["validation_id"] if cite_validation else None,
            decision=decision,
            finding_ids=_ids(findings),
        )
        self.assertEqual(stored.decision, decision)
        self.assertEqual(set(self._finding_codes(conn, evaluation_id)), findings)
        for other in forbidden:
            self.assertNotEqual(stored.decision, other)
        if "VCF_NOT_GERMLINE" not in findings:
            self.assertNotIn("VCF_NOT_GERMLINE", self._finding_codes(conn, evaluation_id))
        self._assert_pointers_null(conn, ready["analysis_id"])

    def _ready(
        self,
        conn,
        filename: str,
        body: str,
        version: str,
        *,
        germline: str = "true",
        reference: str | None = "GRCh38",
        sites_only: bool = False,
        register: bool = False,
        validate: bool = False,
        normalize: bool = False,
    ) -> dict[str, str | None]:
        path = _write(self.directory, filename, _vcf(body, reference=reference, sites_only=sites_only))
        extraction = publish_extraction(conn, path)
        analysis_id = self._analysis(conn, extraction.source_artifact_id, germline)
        select_sealed_extraction(conn, analysis_id, extraction.source_extraction_id)
        execution_id = run_parser(conn, analysis_id, path).parser_execution_id
        reference_id = None
        validation_id = None
        status = None
        if register or validate or normalize:
            reference_id = register_reference(
                conn,
                assembly="GRCh38",
                dataset_name="unit",
                dataset_version=version,
                contigs=(ReferenceContig("chr1", SEQUENCE),),
            )
        if validate or normalize:
            validation_id = validate_execution(
                conn,
                execution_id,
                reference_id,
                sequences={"chr1": SEQUENCE},
            ).reference_validation_id
        if normalize:
            allele_id = str(self._alleles(conn, execution_id)[0][0])
            status = normalize_allele(
                conn,
                analysis_id=analysis_id,
                parser_execution_id=execution_id,
                source_allele_id=allele_id,
                normalization_request_id=version,
                normalization_link_id=str(uuid.uuid4()),
                normalized_variant_id=str(uuid.uuid4()),
                reference_validation_id=validation_id,
                sequences={"chr1": SEQUENCE},
            ).normalization_status
        return {
            "analysis_id": analysis_id,
            "execution_id": execution_id,
            "artifact_id": extraction.source_artifact_id,
            "validation_id": validation_id,
            "status": status,
        }

    def _analysis(self, conn, source_artifact_id: str, germline: str) -> str:
        subject_id = str(uuid.uuid4())
        analysis_id = str(uuid.uuid4())
        insert_subject(conn, subject_id)
        insert_analysis(
            conn,
            analysis_id,
            subject_id,
            contract_version="1.9",
            germline_assertion=germline,
        )
        insert_analysis_source(conn, analysis_id, source_artifact_id)
        return analysis_id

    def _alleles(self, conn, parser_execution_id: str):
        return conn.execute(
            """
            SELECT source_allele_id
            FROM wes_wgs.parser_allele_interpretation
            WHERE parser_execution_id = %s
            """,
            (parser_execution_id,),
        ).fetchall()

    def _finding_codes(self, conn, evaluation_id: str) -> list[str]:
        return [
            row[0]
            for row in conn.execute(
                """
                SELECT finding_code
                FROM wes_wgs.analysis_acceptance_finding
                WHERE analysis_acceptance_evaluation_id = %s
                ORDER BY finding_code
                """,
                (evaluation_id,),
            ).fetchall()
        ]

    def _count(self, conn, table: str) -> int:
        return conn.execute(f"SELECT count(*) FROM wes_wgs.{table}").fetchone()[0]

    def _assert_pointers_null(self, conn, analysis_id: str) -> None:
        pointers = get_analysis_pointers(conn, analysis_id)
        self.assertIsNone(pointers.current_evaluation_id)
        self.assertIsNone(pointers.file_outcome)
