"""File-level rejection writer, evaluation provenance, and concurrency.

Uses the disposable database ``genomiq_wes_wgs_reject``. Refuses port 5432.
Concurrency uses two real PostgreSQL sessions.
"""

from __future__ import annotations

import sys
import threading
import uuid
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from psycopg.pq import TransactionStatus

from tests.postgres_isolation import database_identity, test_database_url
from tests.test_wes_wgs_migration_0002 import (
    ANALYSIS_A,
    ARTIFACT,
    CHECKSUM,
    _recreate_database,
    _replace_database,
    _subject,
)
from tests.test_wes_wgs_migration_0005 import (
    EMPTY_EXECUTION,
    EMPTY_EXTRACTION,
    EVALUATION,
    FINDING,
    PROFILE,
    PROFILE_B,
    REJECTION,
    REJECTION_B,
    _identity,
    _not_mvp_execution,
    _profile_b,
    _rejection,
    _running,
    _seal,
)
from wes_wgs_ingest.evaluate import EvaluationError, record_evaluation, record_rejection_evaluation
from wes_wgs_ingest.reject import RejectionError, classification_for_path, persist_file_level_rejection
from wes_wgs_schema.migrate import upgrade
from wes_wgs_schema.repository import RepositoryError, get_analysis_pointers, record_file_level_rejection

SCHEMA_DATABASE = "genomiq_wes_wgs_reject"
CONFLICT = "file-level rejection code conflicts with the stored rejection"
ABSENT = "file-level rejection was not stored"
PROPOSED = "00000000-0000-4000-8000-0000000008c1"
CREATED = "a" * 64


def _record(conn, rejection_id: str, code: str, derivation: str = "content", suffix: str = "", **extra):
    return record_file_level_rejection(
        conn,
        file_level_rejection_id=rejection_id,
        source_artifact_id=extra.pop("source_artifact_id", ARTIFACT),
        extraction_profile_id=PROFILE,
        rejection_code=code,
        derivation=derivation,
        suffix_class=suffix,
        **extra,
    )


class FileLevelRejectionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = test_database_url()
        host, port, database = database_identity(source)
        if port == "5432":
            raise AssertionError("refusing rejection tests on port 5432")
        if database in {"postgres", SCHEMA_DATABASE}:
            raise AssertionError(f"refusing rejection tests on database {database}")
        if host != "loopback":
            raise AssertionError(f"refusing rejection tests on host {host}")
        cls.admin_url = source
        cls.schema_url = _replace_database(source, SCHEMA_DATABASE)

    def setUp(self):
        _recreate_database(self.admin_url, SCHEMA_DATABASE)

    def test_same_code_returns_the_same_id_and_a_different_code_conflicts(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.transaction():
                _identity(conn)
                first = _record(conn, REJECTION, "VCF_NOT_VCF")
                second = _record(conn, REJECTION_B, "VCF_NOT_VCF")
                self.assertEqual(first, REJECTION)
                self.assertEqual(second, REJECTION)
                with self.assertRaises(RepositoryError) as caught:
                    _record(conn, str(uuid.uuid4()), "VCF_HEADER_COLUMNS")
                self.assertEqual(str(caught.exception), CONFLICT)
                suffix = _record(conn, REJECTION_B, "VCF_NOT_VCF", derivation="suffix", suffix="fq")
                self.assertEqual(conn.info.transaction_status, TransactionStatus.INTRANS)
                conn.execute("SELECT 1")
            stored = conn.execute(
                """
                SELECT file_level_rejection_id::text, rejection_code, derivation, suffix_class
                FROM wes_wgs.file_level_rejection
                ORDER BY derivation
                """
            ).fetchall()
        self.assertEqual(suffix, REJECTION_B)
        self.assertEqual(
            stored,
            [(REJECTION, "VCF_NOT_VCF", "content", ""), (REJECTION_B, "VCF_NOT_VCF", "suffix", "fq")],
        )

    def test_writer_does_not_commit_or_create_without_a_caller_transaction(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
        with psycopg.connect(self.schema_url) as conn, psycopg.connect(self.schema_url) as other:
            with conn.transaction():
                _identity(conn)
                _record(conn, REJECTION, "VCF_HEADER_COLUMNS")
                self.assertEqual(conn.info.transaction_status, TransactionStatus.INTRANS)
                visible = other.execute("SELECT count(*) FROM wes_wgs.file_level_rejection").fetchone()[0]
                self.assertEqual(visible, 0)
            visible = other.execute("SELECT count(*) FROM wes_wgs.file_level_rejection").fetchone()[0]
            self.assertEqual(visible, 1)
            with self.assertRaises(RuntimeError):
                with conn.transaction():
                    _record(conn, str(uuid.uuid4()), "VCF_NOT_VCF", derivation="suffix", suffix="sam")
                    raise RuntimeError("caller rolls back")
            remaining = other.execute(
                "SELECT count(*) FROM wes_wgs.file_level_rejection WHERE derivation = 'suffix'"
            ).fetchone()[0]
            self.assertEqual(remaining, 0)
        with psycopg.connect(self.schema_url) as idle:
            with self.assertRaises(RepositoryError) as caught:
                _record(idle, str(uuid.uuid4()), "VCF_NOT_VCF")
            self.assertIn("does not start or commit", str(caught.exception))
            self.assertEqual(idle.info.transaction_status, TransactionStatus.IDLE)

    def test_resolve_or_create_uses_the_artifact_checksum(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.transaction():
                _subject(conn)
                conn.execute(
                    """
                    INSERT INTO wes_wgs.extraction_profile (
                        extraction_profile_id, extractor_implementation, extractor_version,
                        extraction_contract_id, extraction_contract_version, configuration_sha256
                    ) VALUES (%s, 'wes_wgs_extract', '1', 'genomiq-wes-wgs-vcf-input', '1.9', %s)
                    """,
                    (PROFILE, "e" * 64),
                )
                created = _record(
                    conn,
                    REJECTION,
                    "VCF_NOT_VCF",
                    source_artifact_id=PROPOSED,
                    content_sha256=CREATED,
                    byte_size=4,
                    ingestion_profile_version="wes_wgs_extract/1",
                )
                again = _record(
                    conn,
                    REJECTION_B,
                    "VCF_NOT_VCF",
                    source_artifact_id=str(uuid.uuid4()),
                    content_sha256=CREATED,
                    byte_size=4,
                    ingestion_profile_version="wes_wgs_extract/1",
                )
            count = conn.execute("SELECT count(*) FROM wes_wgs.source_artifact").fetchone()[0]
            artifact = conn.execute(
                "SELECT source_artifact_id::text FROM wes_wgs.source_artifact"
            ).fetchone()[0]
        self.assertEqual(created, REJECTION)
        self.assertEqual(again, REJECTION)
        self.assertEqual(count, 1)
        self.assertEqual(artifact, PROPOSED)

    def test_path_classification_does_not_store_a_suffix_as_content(self):
        import psycopg

        self.assertEqual(classification_for_path(Path("reads.fastq"), "VCF_NOT_VCF"), ("suffix", "fastq"))
        self.assertEqual(classification_for_path(Path("reads.fasta"), "VCF_NOT_VCF"), ("suffix", "fasta"))
        self.assertEqual(classification_for_path(Path("sample.vcf"), "VCF_HEADER_COLUMNS"), ("content", ""))
        self.assertEqual(classification_for_path(Path("sample.vcf"), "VCF_NO_DATA_RECORDS"), ("content", ""))
        with self.assertRaises(RejectionError):
            classification_for_path(Path("reads.fastq"), "VCF_HEADER_COLUMNS")
        with self.assertRaises(RejectionError):
            classification_for_path(Path("sample.bcf"), "VCF_NOT_VCF")
        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.transaction():
                _identity(conn)
                stored = persist_file_level_rejection(
                    conn,
                    path=Path("reads.fastq"),
                    rejection_code="VCF_NOT_VCF",
                    file_level_rejection_id=REJECTION,
                    source_artifact_id=ARTIFACT,
                    extraction_profile_id=PROFILE,
                )
                with self.assertRaises(RejectionError):
                    persist_file_level_rejection(
                        conn,
                        path=Path("reads.fastq"),
                        rejection_code="VCF_NO_DATA_RECORDS",
                        file_level_rejection_id=REJECTION_B,
                        source_artifact_id=ARTIFACT,
                        extraction_profile_id=PROFILE,
                    )
            row = conn.execute(
                """
                SELECT file_level_rejection_id::text, derivation, suffix_class, rejection_code
                FROM wes_wgs.file_level_rejection
                """
            ).fetchone()
        self.assertEqual(stored, REJECTION)
        self.assertEqual(row, (REJECTION, "suffix", "fastq", "VCF_NOT_VCF"))

    def test_unique_violation_savepoint_keeps_the_caller_transaction_open(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.transaction():
                _identity(conn)

                def plant_other(inner) -> None:
                    _rejection(inner, REJECTION_B, "VCF_NOT_VCF", "content", "")

                with self.assertRaises(RepositoryError) as conflict:
                    _record(conn, REJECTION, "VCF_HEADER_COLUMNS", _before_savepoint=plant_other)
                self.assertEqual(str(conflict.exception), CONFLICT)
                stored_code = conn.execute(
                    """
                    SELECT file_level_rejection_id::text, rejection_code
                    FROM wes_wgs.file_level_rejection
                    WHERE derivation = 'content'
                    """
                ).fetchone()
                self.assertEqual(stored_code, (REJECTION_B, "VCF_NOT_VCF"))

                def plant_same(inner) -> None:
                    _rejection(inner, REJECTION, "VCF_NOT_VCF", "suffix", "bam")

                stored = _record(
                    conn,
                    str(uuid.uuid4()),
                    "VCF_NOT_VCF",
                    derivation="suffix",
                    suffix="bam",
                    _before_savepoint=plant_same,
                )
                self.assertEqual(stored, REJECTION)
                self.assertEqual(conn.execute("SELECT 1").fetchone()[0], 1)
                calls = {"n": 0}

                def vanish(inner) -> None:
                    calls["n"] += 1
                    _rejection(inner, str(uuid.uuid4()), "VCF_NOT_VCF", "suffix", "cram")

                with self.assertRaises(RepositoryError) as absent:
                    _record(
                        conn,
                        str(uuid.uuid4()),
                        "VCF_NOT_VCF",
                        derivation="suffix",
                        suffix="cram",
                        _inside_savepoint=vanish,
                    )
                self.assertEqual(str(absent.exception), ABSENT)
                self.assertEqual(calls["n"], 1)
                cram = conn.execute(
                    """
                    SELECT count(*)
                    FROM wes_wgs.file_level_rejection
                    WHERE suffix_class = 'cram'
                    """
                ).fetchone()[0]
                self.assertEqual(cram, 0)
                with self.assertRaises(psycopg.errors.CheckViolation):
                    _record(conn, str(uuid.uuid4()), "NOPE", derivation="suffix", suffix="sam")
                self.assertEqual(conn.execute("SELECT 1").fetchone()[0], 1)
                self.assertEqual(conn.info.transaction_status, TransactionStatus.INTRANS)

    def test_concurrent_identical_requests_return_one_id(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.transaction():
                _identity(conn)
        ids: list[str] = []
        errors: list[BaseException] = []
        gate = threading.Barrier(2)

        def attempt() -> None:
            try:
                gate.wait(15)
                with psycopg.connect(self.schema_url) as conn:
                    with conn.transaction():
                        ids.append(_record(conn, str(uuid.uuid4()), "VCF_NOT_VCF"))
            except BaseException as exc:
                errors.append(exc)

        threads = [threading.Thread(target=attempt) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(20)
        self.assertEqual(errors, [])
        self.assertFalse(any(thread.is_alive() for thread in threads))
        with psycopg.connect(self.schema_url) as conn:
            stored = conn.execute(
                "SELECT file_level_rejection_id::text FROM wes_wgs.file_level_rejection"
            ).fetchall()
        self.assertEqual(len(ids), 2)
        self.assertEqual(set(ids), {stored[0][0]})
        self.assertEqual(len(stored), 1)

    def test_concurrent_conflicting_requests_keep_one_code(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.transaction():
                _identity(conn)
        ids: list[str] = []
        errors: list[BaseException] = []
        gate = threading.Barrier(2)
        codes = ("VCF_NOT_VCF", "VCF_HEADER_COLUMNS")

        def attempt(code: str) -> None:
            try:
                gate.wait(15)
                with psycopg.connect(self.schema_url) as conn:
                    with conn.transaction():
                        ids.append(_record(conn, str(uuid.uuid4()), code))
            except BaseException as exc:
                errors.append(exc)

        threads = [threading.Thread(target=attempt, args=(code,)) for code in codes]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(20)
        self.assertFalse(any(thread.is_alive() for thread in threads))
        self.assertEqual(len(errors), 1)
        self.assertEqual(len(ids), 1)
        self.assertIsInstance(errors[0], RepositoryError)
        self.assertEqual(str(errors[0]), CONFLICT)
        with psycopg.connect(self.schema_url) as conn:
            stored = conn.execute(
                """
                SELECT file_level_rejection_id::text, rejection_code
                FROM wes_wgs.file_level_rejection
                """
            ).fetchall()
        self.assertEqual(stored, [(ids[0], stored[0][1])])
        self.assertIn(stored[0][1], codes)

    def test_rejection_only_and_no_data_evaluations_use_the_durable_row(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.transaction():
                _identity(conn)
                _record(conn, REJECTION, "VCF_HEADER_COLUMNS")
                stored = record_rejection_evaluation(
                    conn,
                    analysis_acceptance_evaluation_id=EVALUATION,
                    analysis_id=ANALYSIS_A,
                    file_level_rejection_id=REJECTION,
                    decision="REJECTED",
                    finding_ids={"VCF_HEADER_COLUMNS": FINDING},
                )
                pointers = get_analysis_pointers(conn, ANALYSIS_A)
                self.assertEqual(conn.info.transaction_status, TransactionStatus.INTRANS)
            self.assertIsNone(stored.parser_execution_id)
            self.assertIsNone(stored.reference_validation_id)
            self.assertEqual(stored.file_level_rejection_id, REJECTION)
            self.assertEqual(stored.decision, "REJECTED")
            self.assertIsNone(pointers.current_evaluation_id)
            self.assertIsNone(pointers.file_outcome)
            with self.assertRaises(EvaluationError):
                with conn.transaction():
                    record_rejection_evaluation(
                        conn,
                        analysis_acceptance_evaluation_id=str(uuid.uuid4()),
                        analysis_id=ANALYSIS_A,
                        file_level_rejection_id=REJECTION,
                        decision="ACCEPTED",
                        finding_ids={"VCF_HEADER_COLUMNS": str(uuid.uuid4())},
                    )
            with conn.transaction():
                _profile_b(conn)
                _running(conn, EMPTY_EXTRACTION, profile=PROFILE_B)
                _seal(conn, EMPTY_EXTRACTION)
                _not_mvp_execution(conn)
                with self.assertRaises(EvaluationError) as inferred:
                    record_evaluation(
                        conn,
                        analysis_acceptance_evaluation_id=str(uuid.uuid4()),
                        parser_execution_id=EMPTY_EXECUTION,
                        decision="REJECTED",
                        finding_ids={"VCF_NO_DATA_RECORDS": str(uuid.uuid4())},
                    )
                self.assertIn("does not store the file-level rejection code", str(inferred.exception))
                durable = record_file_level_rejection(
                    conn,
                    file_level_rejection_id=REJECTION_B,
                    source_artifact_id=ARTIFACT,
                    extraction_profile_id=PROFILE_B,
                    rejection_code="VCF_NO_DATA_RECORDS",
                    derivation="content",
                    suffix_class="",
                )
                evaluated = record_evaluation(
                    conn,
                    analysis_acceptance_evaluation_id=str(uuid.uuid4()),
                    parser_execution_id=EMPTY_EXECUTION,
                    decision="REJECTED",
                    finding_ids={"VCF_NO_DATA_RECORDS": str(uuid.uuid4())},
                )
            self.assertEqual(durable, REJECTION_B)
            self.assertEqual(evaluated.parser_execution_id, EMPTY_EXECUTION)
            self.assertEqual(evaluated.file_level_rejection_id, REJECTION_B)
            self.assertEqual(evaluated.decision, "REJECTED")
            findings = conn.execute(
                """
                SELECT finding_code
                FROM wes_wgs.analysis_acceptance_finding AS finding
                JOIN wes_wgs.analysis_acceptance_evaluation AS evaluation
                  ON evaluation.analysis_acceptance_evaluation_id = finding.analysis_acceptance_evaluation_id
                WHERE evaluation.parser_execution_id = %s
                """,
                (EMPTY_EXECUTION,),
            ).fetchall()
            self.assertEqual(findings, [("VCF_NO_DATA_RECORDS",)])
            with self.assertRaises(EvaluationError):
                with conn.transaction():
                    record_rejection_evaluation(
                        conn,
                        analysis_acceptance_evaluation_id=str(uuid.uuid4()),
                        analysis_id=ANALYSIS_A,
                        file_level_rejection_id=REJECTION_B,
                        decision="REJECTED",
                        finding_ids={"VCF_NO_DATA_RECORDS": str(uuid.uuid4())},
                    )

    def test_concurrent_rejection_findings_allow_one_row(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            with conn.transaction():
                _identity(conn)
                _rejection(conn, REJECTION, "VCF_NOT_VCF", "suffix", "bam")
                conn.execute(
                    """
                    INSERT INTO wes_wgs.analysis_acceptance_evaluation (
                        analysis_acceptance_evaluation_id, analysis_id, parser_execution_id,
                        source_artifact_id, decision, contract_id, contract_version,
                        file_level_rejection_id
                    ) VALUES (%s, %s, NULL, %s, 'REJECTED', 'genomiq-wes-wgs-vcf-input', '1.9', %s)
                    """,
                    (EVALUATION, ANALYSIS_A, ARTIFACT, REJECTION),
                )
                conn.execute(
                    """
                    INSERT INTO wes_wgs.analysis_acceptance_finding (
                        analysis_acceptance_finding_id, analysis_acceptance_evaluation_id, finding_code
                    ) VALUES (%s, %s, 'VCF_NOT_VCF')
                    """,
                    (FINDING, EVALUATION),
                )
        errors: list[BaseException] = []
        started = threading.Event()

        def hold() -> None:
            try:
                with psycopg.connect(self.schema_url) as conn:
                    with conn.transaction():
                        conn.execute(
                            """
                            SELECT analysis_acceptance_evaluation_id
                            FROM wes_wgs.analysis_acceptance_evaluation
                            WHERE analysis_acceptance_evaluation_id = %s
                            FOR UPDATE
                            """,
                            (EVALUATION,),
                        )
                        started.set()
                        if not release.wait(15):
                            raise TimeoutError("concurrency release timed out")
            except BaseException as exc:
                errors.append(exc)
                started.set()
                release.set()

        def insert_second() -> None:
            if not started.wait(15):
                errors.append(TimeoutError("the first session did not lock the evaluation"))
                return
            try:
                with psycopg.connect(self.schema_url) as conn:
                    with conn.transaction():
                        conn.execute(
                            """
                            INSERT INTO wes_wgs.analysis_acceptance_finding (
                                analysis_acceptance_finding_id,
                                analysis_acceptance_evaluation_id,
                                finding_code
                            ) VALUES (%s, %s, 'VCF_NOT_VCF')
                            """,
                            (str(uuid.uuid4()), EVALUATION),
                        )
            except BaseException as exc:
                errors.append(exc)

        release = threading.Event()
        first = threading.Thread(target=hold)
        second = threading.Thread(target=insert_second)
        first.start()
        second.start()
        self.assertTrue(started.wait(15))
        release.set()
        first.join(20)
        second.join(20)
        self.assertFalse(first.is_alive())
        self.assertFalse(second.is_alive())
        self.assertEqual(len(errors), 1)
        self.assertIn("acceptance finding does not match the file-level rejection", str(errors[0]))
        with psycopg.connect(self.schema_url) as conn:
            count = conn.execute(
                "SELECT count(*) FROM wes_wgs.analysis_acceptance_finding"
            ).fetchone()[0]
        self.assertEqual(count, 1)


if __name__ == "__main__":
    unittest.main()
