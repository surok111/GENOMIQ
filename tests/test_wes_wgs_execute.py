"""Parser execution workflow on migration 0002.

The admin connection is TEST_DATABASE_URL. These tests create
``genomiq_wes_wgs_parse`` from that connection. They refuse port 5432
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
from wes_wgs_ingest.execute import (
    ALTERNATE_PARSER_PROFILE,
    ALTERNATE_PARSER_VERSION,
    PARSER_IMPLEMENTATION,
    PARSER_PROFILE,
    PARSER_VERSION,
    ParserError,
    run_parser,
    select_sealed_extraction,
)
from wes_wgs_ingest.extract import ExtractionError, publish_extraction
from wes_wgs_ingest.parse import CONTRACT_VERSION, inspect_vcf
from wes_wgs_schema.migrate import upgrade
from wes_wgs_schema.repository import (
    get_allele_interpretation,
    get_analysis_pointers,
    get_parser_execution,
    get_record_interpretation,
    insert_analysis,
    insert_analysis_source,
    insert_parser_execution,
    insert_subject,
    set_latest_parser_execution,
)

SCHEMA_DATABASE = "genomiq_wes_wgs_parse"
FIXTURES = ROOT / "tests" / "fixtures" / "wes_wgs"
UNSEALABLE = {
    "20_not_a_vcf.bcf",
    "21_family.ped",
}


# Подменяет имя базы в URL, хост и порт оставляет прежними.
def _replace_database(url: str, database: str) -> str:
    parsed = urlparse(url)
    return urlunparse(parsed._replace(path="/" + database))


# Удаляет и заново создаёт одноразовую базу. Порт 5432 и база postgres запрещены.
def _recreate_database(admin_url: str, name: str) -> None:
    import psycopg

    host, port, database = database_identity(admin_url)
    if port == "5432":
        raise AssertionError("refusing parser tests on port 5432")
    if database == "postgres" or name == "postgres":
        raise AssertionError("refusing the database named postgres")
    if database == name:
        raise AssertionError("refusing to drop the admin database")
    if host != "loopback":
        raise AssertionError(f"refusing parser tests on host {host}")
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


# Записывает текст во временный каталог байтами UTF-8 и возвращает путь.
def _write(directory: Path, name: str, text: str) -> Path:
    path = directory / name
    path.write_bytes(text.encode("utf-8"))
    return path


# Собирает однообразцовый VCF 4.2 на GRCh38 с колонками GT и DP.
def _sample(body: str) -> str:
    return (
        "##fileformat=VCFv4.2\n"
        "##reference=GRCh38\n"
        '##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">\n'
        '##FORMAT=<ID=DP,Number=1,Type=Integer,Description="Depth">\n'
        "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS\n"
        + body
    )


# Собирает VCF без образца: только восемь обязательных колонок.
def _sites(body: str) -> str:
    return (
        "##fileformat=VCFv4.2\n"
        "##reference=GRCh38\n"
        "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n"
        + body
    )


# Читает сохранённые строки извлечения вместе с аллелями, по номеру строки.
def _identity_rows(conn, source_extraction_id: str) -> list[tuple]:
    return conn.execute(
        """
        SELECT record.line_number, record.retention, record.retained_line,
               record.chrom, record.pos_text, record.id_text, record.ref_text,
               record.alt_text, record.qual_text, record.filter_text,
               record.info_text, record.format_text, record.sample_text,
               allele.alt_index, allele.alt_token
        FROM wes_wgs.source_record AS record
        LEFT JOIN wes_wgs.source_allele AS allele
          ON allele.source_record_id = record.source_record_id
        WHERE record.source_extraction_id = %s
        ORDER BY record.line_number, allele.alt_index
        """,
        (source_extraction_id,),
    ).fetchall()


# Считает строки в таблицах, которые этот шаг парсера заполнять не должен.
def _later_rows(conn) -> tuple[int, int, int, int]:
    counts = []
    for table in (
        "reference_validation",
        "normalized_variant",
        "normalization_link",
        "observation",
    ):
        counts.append(
            conn.execute(f"SELECT count(*) FROM wes_wgs.{table}").fetchone()[0]
        )
    return tuple(counts)


class ParserWorkflowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = test_database_url()
        host, port, database = database_identity(source)
        if port == "5432":
            raise AssertionError("refusing parser tests on port 5432")
        if database in {"postgres", SCHEMA_DATABASE}:
            raise AssertionError(f"refusing parser tests on database {database}")
        if host != "loopback":
            raise AssertionError(f"refusing parser tests on host {host}")
        cls.admin_url = source
        cls.schema_url = _replace_database(source, SCHEMA_DATABASE)
        cls.where = (host, port, SCHEMA_DATABASE)

    def setUp(self):
        import psycopg

        _recreate_database(self.admin_url, SCHEMA_DATABASE)
        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
        self._temporary = tempfile.TemporaryDirectory()
        self.directory = Path(self._temporary.name)

    def tearDown(self):
        self._temporary.cleanup()

    def test_completed_execution_persists_interpretations_without_clinical_acceptance(self):
        import psycopg

        path = FIXTURES / "01_grch38_snv_v42.vcf"
        expected = inspect_vcf(path, germline="true")
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                analysis_id, extraction_id = self._prepare(conn, path)
                before = _identity_rows(conn, extraction_id)
                result = run_parser(conn, analysis_id, path)
                again = run_parser(conn, analysis_id, path)
                self.assertFalse(result.reused)
                self.assertTrue(again.reused)
                self.assertEqual(again.parser_execution_id, result.parser_execution_id)
                self.assertEqual(result.execution_status, "completed")
                self.assertEqual(result.structural_outcome, "ACCEPTED")
                self.assertEqual(result.structural_outcome, expected.structural_outcome)
                self.assertEqual(result.finding_codes, tuple(expected.codes()))
                self.assertEqual(result.record_count, 1)
                self.assertEqual(result.allele_count, 1)
                self.assertIsNone(result.failure_reason)
                stored = get_parser_execution(conn, result.parser_execution_id)
                self.assertEqual(stored.parser_implementation, PARSER_IMPLEMENTATION)
                self.assertEqual(stored.parser_version, PARSER_VERSION)
                self.assertEqual(stored.parser_profile, PARSER_PROFILE)
                self.assertEqual(stored.contract_version, CONTRACT_VERSION)
                self.assertEqual(stored.header_shape, "single_sample")
                self.assertEqual(stored.build_result, "confirmed")
                self.assertGreaterEqual(stored.execution_sequence, 1)
                record_id, allele_id, line_number, token = conn.execute(
                    """
                    SELECT record.source_record_id, allele.source_allele_id,
                           record.line_number, allele.alt_token
                    FROM wes_wgs.source_record AS record
                    JOIN wes_wgs.source_allele AS allele
                      ON allele.source_record_id = record.source_record_id
                    WHERE record.source_extraction_id = %s
                    """,
                    (extraction_id,),
                ).fetchone()
                interpretation = get_record_interpretation(
                    conn, result.parser_execution_id, str(record_id)
                )
                allele = get_allele_interpretation(
                    conn, result.parser_execution_id, str(allele_id)
                )
                self.assertEqual(token, "G")
                self.assertEqual(line_number, 6)
                self.assertEqual(interpretation.structural_disposition, "parsed")
                self.assertEqual(interpretation.record_state, "USABLE")
                self.assertEqual(interpretation.gt_key_disposition, "single")
                self.assertEqual(interpretation.genotype_state, "PRESENT")
                self.assertEqual(interpretation.genotype_text, "0/1")
                self.assertFalse(interpretation.blocking_svtype)
                self.assertEqual(allele.allele_state, "USABLE")
                self.assertEqual(allele.primary_class, "snv")
                self.assertEqual(allele.allele_reasons, ())
                pointers = get_analysis_pointers(conn, analysis_id)
                self.assertEqual(pointers.latest_parser_execution_id, result.parser_execution_id)
                self.assertIsNone(pointers.current_evaluation_id)
                self.assertIsNone(pointers.file_outcome)
                self.assertEqual(_identity_rows(conn, extraction_id), before)
                self.assertEqual(_later_rows(conn), (0, 0, 0, 0))
                self.assertEqual(
                    conn.execute(
                        """
                        SELECT column_name
                        FROM information_schema.columns
                        WHERE table_schema = 'wes_wgs'
                          AND table_name IN ('source_record', 'source_allele')
                          AND column_name IN (
                              'record_state', 'genotype_text', 'gt_key_disposition',
                              'allele_state', 'primary_class'
                          )
                        """
                    ).fetchall(),
                    [],
                )

    def test_a_failed_attempt_rolls_back_and_a_retry_uses_a_new_execution(self):
        import psycopg

        path = FIXTURES / "01_grch38_snv_v42.vcf"
        seen: dict[str, object] = {}

        def stop(execution_id: str) -> None:
            seen["id"] = execution_id
            seen["identity"] = conn.execute(
                """
                SELECT execution_status, execution_sequence, started_at
                FROM wes_wgs.parser_execution
                WHERE parser_execution_id = %s
                """,
                (execution_id,),
            ).fetchone()
            seen["records"] = conn.execute(
                """
                SELECT count(*)
                FROM wes_wgs.parser_record_interpretation
                WHERE parser_execution_id = %s
                """,
                (execution_id,),
            ).fetchone()[0]
            seen["alleles"] = conn.execute(
                """
                SELECT count(*)
                FROM wes_wgs.parser_allele_interpretation
                WHERE parser_execution_id = %s
                """,
                (execution_id,),
            ).fetchone()[0]
            raise ParserError("stop after interpretations")

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                analysis_id, extraction_id = self._prepare(conn, path)
                failed = run_parser(conn, analysis_id, path, after_interpretations=stop)
                self.assertGreater(seen["records"], 0)
                self.assertGreater(seen["alleles"], 0)
                self.assertEqual(seen["identity"][0], "running")
                self.assertEqual(failed.parser_execution_id, seen["id"])
                self.assertEqual(failed.execution_sequence, seen["identity"][1])
                self.assertEqual(failed.execution_status, "failed")
                self.assertEqual(failed.failure_reason, "interrupted")
                self.assertEqual(failed.record_count, 0)
                stored_now = conn.execute(
                    """
                    SELECT execution_status, execution_sequence, started_at, failure_reason
                    FROM wes_wgs.parser_execution
                    WHERE parser_execution_id = %s
                    """,
                    (seen["id"],),
                ).fetchone()
                self.assertEqual(stored_now[0], "failed")
                self.assertEqual(stored_now[1], seen["identity"][1])
                self.assertEqual(stored_now[2], seen["identity"][2])
                self.assertEqual(stored_now[3], "interrupted")
                self.assertEqual(
                    conn.execute("SELECT count(*) FROM wes_wgs.parser_execution").fetchone()[0],
                    1,
                )
                self.assertEqual(
                    conn.execute(
                        "SELECT count(*) FROM wes_wgs.parser_record_interpretation"
                    ).fetchone()[0],
                    0,
                )
                self.assertEqual(
                    conn.execute(
                        "SELECT count(*) FROM wes_wgs.parser_allele_interpretation"
                    ).fetchone()[0],
                    0,
                )
                retried = run_parser(conn, analysis_id, path)
                self.assertNotEqual(retried.parser_execution_id, failed.parser_execution_id)
                self.assertEqual(retried.execution_status, "completed")
                self.assertFalse(retried.reused)
                self.assertGreater(retried.execution_sequence, failed.execution_sequence)
            stored_failure = get_parser_execution(conn, failed.parser_execution_id)
            self.assertEqual(stored_failure.execution_status, "failed")
            self.assertEqual(stored_failure.failure_reason, "interrupted")
            self.assertEqual(stored_failure.source_extraction_id, extraction_id)
            self.assertEqual(
                conn.execute(
                    """
                    SELECT count(*)
                    FROM wes_wgs.parser_record_interpretation
                    WHERE parser_execution_id = %s
                    """,
                    (failed.parser_execution_id,),
                ).fetchone()[0],
                0,
            )
            self.assertEqual(
                conn.execute(
                    """
                    SELECT count(*)
                    FROM wes_wgs.parser_record_interpretation
                    WHERE parser_execution_id = %s
                    """,
                    (retried.parser_execution_id,),
                ).fetchone()[0],
                1,
            )
            pointers = get_analysis_pointers(conn, analysis_id)
            self.assertEqual(pointers.latest_parser_execution_id, retried.parser_execution_id)
            self.assertIsNone(pointers.current_evaluation_id)
            self.assertIsNone(pointers.file_outcome)

    def test_caller_rollback_of_a_recorded_failure_drops_the_uncommitted_row(self):
        import psycopg

        path = FIXTURES / "01_grch38_snv_v42.vcf"
        recorded: dict[str, object] = {}

        def stop(_execution_id: str) -> None:
            raise ParserError("stop after interpretations")

        with psycopg.connect(self.schema_url) as conn:
            with self.assertRaises(ParserError):
                with conn.transaction():
                    analysis_id, _extraction_id = self._prepare(conn, path)
                    failed = run_parser(conn, analysis_id, path, after_interpretations=stop)
                    recorded["id"] = failed.parser_execution_id
                    stored = get_parser_execution(conn, failed.parser_execution_id)
                    self.assertEqual(stored.execution_status, "failed")
                    self.assertEqual(stored.failure_reason, "interrupted")
                    self.assertEqual(
                        conn.execute(
                            """
                            SELECT count(*)
                            FROM wes_wgs.parser_record_interpretation
                            WHERE parser_execution_id = %s
                            """,
                            (failed.parser_execution_id,),
                        ).fetchone()[0],
                        0,
                    )
                    raise ParserError("caller rolls back the recorded failure")
            self.assertEqual(
                conn.execute("SELECT count(*) FROM wes_wgs.parser_execution").fetchone()[0],
                0,
            )
            self.assertIsNone(
                conn.execute(
                    """
                    SELECT 1 FROM wes_wgs.parser_execution
                    WHERE parser_execution_id = %s
                    """,
                    (recorded["id"],),
                ).fetchone()
            )

    def test_caller_rollback_removes_the_execution(self):
        import psycopg

        path = FIXTURES / "01_grch38_snv_v42.vcf"
        with psycopg.connect(self.schema_url) as conn:
            with self.assertRaises(ParserError):
                with conn.transaction():
                    analysis_id, _extraction_id = self._prepare(conn, path)
                    run_parser(conn, analysis_id, path)
                    raise ParserError("caller rolls back")
            self.assertEqual(
                conn.execute("SELECT count(*) FROM wes_wgs.parser_execution").fetchone()[0],
                0,
            )
            self.assertEqual(
                conn.execute(
                    "SELECT count(*) FROM wes_wgs.parser_record_interpretation"
                ).fetchone()[0],
                0,
            )

    def test_same_profile_concurrent_start_reuses_the_completed_execution(self):
        import psycopg

        path = FIXTURES / "01_grch38_snv_v42.vcf"
        with psycopg.connect(self.schema_url) as setup:
            with setup.transaction():
                analysis_id, _extraction_id = self._prepare(setup, path)
        first: dict[str, object] = {}
        second: dict[str, object] = {}
        errors: list[BaseException] = []
        started = threading.Event()
        release = threading.Event()

        def hold(execution_id: str) -> None:
            count = conn1.execute(
                """
                SELECT count(*)
                FROM wes_wgs.parser_execution
                WHERE analysis_id = %s AND execution_status = 'running'
                """,
                (analysis_id,),
            ).fetchone()[0]
            first["running"] = count
            first["id"] = execution_id
            started.set()
            if not release.wait(20):
                raise ParserError("concurrency release timed out")

        def publish_first() -> None:
            try:
                with conn1.transaction():
                    first["result"] = run_parser(
                        conn1, analysis_id, path, after_interpretations=hold
                    )
            except BaseException as exc:
                errors.append(exc)
                started.set()
                release.set()

        def publish_second() -> None:
            if not started.wait(20):
                errors.append(ParserError("the first execution did not reach its lock"))
                return
            try:
                with conn2.transaction():
                    second["result"] = run_parser(conn2, analysis_id, path)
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
            self.assertFalse(first_thread.is_alive())
            self.assertFalse(second_thread.is_alive())
            self.assertEqual(first["running"], 1)
            created = first["result"]
            reused = second["result"]
            self.assertFalse(created.reused)
            self.assertTrue(reused.reused)
            self.assertEqual(reused.parser_execution_id, created.parser_execution_id)
            self.assertEqual(reused.parser_execution_id, first["id"])
            with psycopg.connect(self.schema_url) as check:
                rows = check.execute(
                    """
                    SELECT execution_status, count(*)
                    FROM wes_wgs.parser_execution
                    GROUP BY execution_status
                    ORDER BY execution_status
                    """
                ).fetchall()
            self.assertEqual(rows, [("completed", 1)])
        finally:
            release.set()
            conn1.close()
            conn2.close()

    def test_a_running_execution_is_returned_without_a_second_insert(self):
        import psycopg

        path = FIXTURES / "01_grch38_snv_v42.vcf"
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                analysis_id, extraction_id = self._prepare(conn, path)
                artifact = conn.execute(
                    """
                    SELECT artifact.content_sha256, artifact.byte_size,
                           artifact.ingestion_profile_version
                    FROM wes_wgs.source_extraction AS extraction
                    JOIN wes_wgs.source_artifact AS artifact
                      ON artifact.source_artifact_id = extraction.source_artifact_id
                    WHERE extraction.source_extraction_id = %s
                    """,
                    (extraction_id,),
                ).fetchone()
                source = conn.execute(
                    """
                    SELECT source_artifact_id
                    FROM wes_wgs.analysis_source
                    WHERE analysis_id = %s
                    """,
                    (analysis_id,),
                ).fetchone()
                running = insert_parser_execution(
                    conn,
                    str(uuid.uuid4()),
                    analysis_id,
                    str(source[0]),
                    extraction_id,
                    parser_implementation=PARSER_IMPLEMENTATION,
                    parser_version=PARSER_VERSION,
                    parser_profile=PARSER_PROFILE,
                    contract_id="genomiq-wes-wgs-vcf-input",
                    contract_version=CONTRACT_VERSION,
                    ingestion_profile_version=artifact[2],
                    content_sha256=str(artifact[0]).strip(),
                    byte_size=int(artifact[1]),
                    header_shape="single_sample",
                    build_result="confirmed",
                )
                result = run_parser(conn, analysis_id, path)
                self.assertTrue(result.reused)
                self.assertEqual(result.parser_execution_id, running.parser_execution_id)
                self.assertEqual(result.execution_status, "running")
                self.assertEqual(
                    conn.execute(
                        "SELECT count(*) FROM wes_wgs.parser_execution"
                    ).fetchone()[0],
                    1,
                )
                pointers = get_analysis_pointers(conn, analysis_id)
                self.assertIsNone(pointers.latest_parser_execution_id)

    def test_different_profiles_both_complete_for_one_extraction(self):
        import psycopg

        path = FIXTURES / "01_grch38_snv_v42.vcf"
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                analysis_id, extraction_id = self._prepare(conn, path)
                before = _identity_rows(conn, extraction_id)
                first = run_parser(conn, analysis_id, path)
                second = run_parser(
                    conn,
                    analysis_id,
                    path,
                    parser_profile=ALTERNATE_PARSER_PROFILE,
                    parser_version=ALTERNATE_PARSER_VERSION,
                )
                self.assertNotEqual(first.parser_execution_id, second.parser_execution_id)
                self.assertFalse(second.reused)
                self.assertEqual(first.execution_status, "completed")
                self.assertEqual(second.execution_status, "completed")
                self.assertEqual(_identity_rows(conn, extraction_id), before)
                profiles = conn.execute(
                    """
                    SELECT parser_profile, parser_version, execution_status
                    FROM wes_wgs.parser_execution
                    ORDER BY execution_sequence
                    """
                ).fetchall()
                self.assertEqual(
                    profiles,
                    [
                        (PARSER_PROFILE, PARSER_VERSION, "completed"),
                        (ALTERNATE_PARSER_PROFILE, ALTERNATE_PARSER_VERSION, "completed"),
                    ],
                )
                self.assertEqual(
                    conn.execute(
                        """
                        SELECT count(*)
                        FROM wes_wgs.parser_record_interpretation
                        """
                    ).fetchone()[0],
                    2,
                )
                pointers = get_analysis_pointers(conn, analysis_id)
                self.assertEqual(pointers.latest_parser_execution_id, second.parser_execution_id)
                self.assertIsNone(pointers.file_outcome)

    def test_sequence_allocation_and_historical_interpretations_stay_readable(self):
        import psycopg

        path = FIXTURES / "01_grch38_snv_v42.vcf"
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                analysis_id, _extraction_id = self._prepare(conn, path)
                first = run_parser(conn, analysis_id, path)
                second = run_parser(conn, analysis_id, path, rerun=True)
                earlier = get_parser_execution(conn, first.parser_execution_id)
                later = get_parser_execution(conn, second.parser_execution_id)
                self.assertEqual(earlier.execution_sequence + 1, later.execution_sequence)
                self.assertGreaterEqual(later.started_at, earlier.started_at)
                self.assertEqual(
                    get_analysis_pointers(conn, analysis_id).next_execution_sequence,
                    later.execution_sequence + 1,
                )
                set_latest_parser_execution(conn, analysis_id, first.parser_execution_id)
                pointers = get_analysis_pointers(conn, analysis_id)
                self.assertEqual(pointers.latest_parser_execution_id, second.parser_execution_id)
                self.assertIsNone(pointers.current_evaluation_id)
                self.assertIsNone(pointers.file_outcome)
                record_id = conn.execute(
                    """
                    SELECT source_record_id
                    FROM wes_wgs.source_record
                    WHERE source_extraction_id = %s
                    """,
                    (first.source_extraction_id,),
                ).fetchone()[0]
                older = get_record_interpretation(
                    conn, first.parser_execution_id, str(record_id)
                )
                newer = get_record_interpretation(
                    conn, second.parser_execution_id, str(record_id)
                )
                self.assertEqual(older.genotype_text, "0/1")
                self.assertEqual(newer.genotype_text, "0/1")
                self.assertNotEqual(older.parser_execution_id, newer.parser_execution_id)
                with self.assertRaises(psycopg.Error):
                    with conn.transaction():
                        conn.execute(
                            """
                            UPDATE wes_wgs.parser_record_interpretation
                               SET record_state = 'INVALID'
                             WHERE parser_execution_id = %s
                            """,
                            (first.parser_execution_id,),
                        )
                with self.assertRaises(psycopg.Error):
                    with conn.transaction():
                        conn.execute(
                            """
                            UPDATE wes_wgs.parser_allele_interpretation
                               SET allele_state = 'INVALID'
                             WHERE parser_execution_id = %s
                            """,
                            (second.parser_execution_id,),
                        )
                self.assertEqual(
                    get_record_interpretation(
                        conn, first.parser_execution_id, str(record_id)
                    ).record_state,
                    "USABLE",
                )

    def test_selection_follows_the_pointer_rules(self):
        import psycopg

        path = FIXTURES / "01_grch38_snv_v42.vcf"
        other = _write(self.directory, "other.vcf", _sample("chr1\t100\t.\tA\tC\t.\t.\t.\tGT\t0/1\n"))
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                with self.assertRaises(ParserError):
                    publish_failed = publish_extraction(conn, path, outcome="failed")
                    subject = str(uuid.uuid4())
                    analysis_id = str(uuid.uuid4())
                    insert_subject(conn, subject)
                    insert_analysis(
                        conn,
                        analysis_id,
                        subject,
                        contract_version=CONTRACT_VERSION,
                        germline_assertion="true",
                    )
                    insert_analysis_source(
                        conn, analysis_id, publish_failed.source_artifact_id
                    )
                    select_sealed_extraction(
                        conn, analysis_id, publish_failed.source_extraction_id
                    )
            with conn.transaction():
                analysis_id, extraction_id = self._prepare(conn, path)
                with self.assertRaises(ParserError):
                    run_parser(conn, analysis_id, other)
                self.assertEqual(
                    conn.execute(
                        "SELECT count(*) FROM wes_wgs.parser_execution"
                    ).fetchone()[0],
                    0,
                )
                run_parser(conn, analysis_id, path)
                second = publish_extraction(conn, other)
                insert_analysis_source_denied = False
                with self.assertRaises(ParserError):
                    select_sealed_extraction(
                        conn, analysis_id, second.source_extraction_id
                    )
                    insert_analysis_source_denied = True
                self.assertFalse(insert_analysis_source_denied)
                pointers = get_analysis_pointers(conn, analysis_id)
                self.assertEqual(pointers.selected_source_extraction_id, extraction_id)

    # На фикстурах 01, 19 и 21 проверяет, что классы germline не переписывают причину отказа.
    def test_germline_classes_stay_distinct_and_do_not_relabel_rejection(self):
        import psycopg

        path = FIXTURES / "01_grch38_snv_v42.vcf"
        malformed = FIXTURES / "19_malformed_columns.vcf"
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                extraction = publish_extraction(conn, path)
                cases = (
                    ("true", None, "ACCEPTED", None),
                    ("false", None, "REJECTED", "VCF_NOT_GERMLINE"),
                    ("absent", None, "BLOCKED", "VCF_GERMLINE_NOT_DECLARED"),
                    ("malformed", "germline=yes", "BLOCKED", "VCF_GERMLINE_MALFORMED"),
                    ("malformed", "true", "BLOCKED", "VCF_GERMLINE_MALFORMED"),
                    ("malformed", "false", "BLOCKED", "VCF_GERMLINE_MALFORMED"),
                )
                for stored, text, outcome, code in cases:
                    analysis_id = self._analysis(
                        conn, extraction.source_artifact_id, stored
                    )
                    select_sealed_extraction(
                        conn, analysis_id, extraction.source_extraction_id
                    )
                    result = run_parser(
                        conn, analysis_id, path, germline_text=text
                    )
                    self.assertEqual(result.structural_outcome, outcome, stored)
                    self.assertEqual(result.execution_status, "completed", stored)
                    codes = set(result.finding_codes)
                    if code is None:
                        self.assertTrue(
                            codes.isdisjoint(
                                {
                                    "VCF_NOT_GERMLINE",
                                    "VCF_GERMLINE_NOT_DECLARED",
                                    "VCF_GERMLINE_MALFORMED",
                                }
                            )
                        )
                    else:
                        self.assertIn(code, codes)
                        for other in {
                            "VCF_NOT_GERMLINE",
                            "VCF_GERMLINE_NOT_DECLARED",
                            "VCF_GERMLINE_MALFORMED",
                        } - {code}:
                            self.assertNotIn(other, codes, stored)
                    if text is not None:
                        values = [
                            value
                            for finding_code, value in result.findings
                            if finding_code == "VCF_GERMLINE_MALFORMED"
                        ]
                        self.assertEqual(values, [text])
                    pointers = get_analysis_pointers(conn, analysis_id)
                    self.assertIsNone(pointers.file_outcome)
                    self.assertIsNone(pointers.current_evaluation_id)
                rejected_extraction = publish_extraction(conn, malformed)
                rejected_analysis = self._analysis(
                    conn, rejected_extraction.source_artifact_id, "malformed"
                )
                select_sealed_extraction(
                    conn, rejected_analysis, rejected_extraction.source_extraction_id
                )
                rejected = run_parser(
                    conn,
                    rejected_analysis,
                    malformed,
                    germline_text="germline=yes",
                )
                self.assertEqual(rejected.structural_outcome, "REJECTED")
                self.assertIn("REC_COLUMNS", rejected.finding_codes)
                self.assertIn("VCF_GERMLINE_MALFORMED", rejected.finding_codes)
                self.assertNotIn("VCF_NOT_GERMLINE", rejected.finding_codes)
                self.assertIsNone(get_analysis_pointers(conn, rejected_analysis).file_outcome)
            pedigree = inspect_vcf(FIXTURES / "21_family.ped", germline="germline=yes")
            self.assertEqual(pedigree.structural_outcome, "REJECTED")
            self.assertNotIn("VCF_GERMLINE_MALFORMED", pedigree.codes())

    def test_missing_and_duplicate_gt_stay_distinct_from_reference(self):
        import psycopg

        cases = {
            "missing.vcf": (
                _sample("chr1\t100\t.\tC\tA\t.\t.\t.\tDP\t10\n"),
                "absent",
                "MISSING",
                None,
                "REC_GT_MISSING",
            ),
            "dot.vcf": (
                _sample("chr1\t100\t.\tC\tA\t.\t.\t.\tGT\t.\n"),
                "single",
                "MISSING",
                ".",
                "REC_GT_MISSING",
            ),
            "duplicate.vcf": (
                _sample("chr1\t100\t.\tC\tA\t.\t.\t.\tGT:GT\t0/1:1/1\n"),
                "duplicated",
                "INVALID",
                None,
                None,
            ),
            "reference.vcf": (
                _sample("chr1\t100\t.\tC\tA\t.\t.\t.\tGT\t0/0\n"),
                "single",
                "PRESENT",
                "0/0",
                None,
            ),
        }
        with psycopg.connect(self.schema_url) as conn:
            for name, (text, disposition, state, genotype, code) in cases.items():
                path = _write(self.directory, name, text)
                with conn.transaction():
                    analysis_id, extraction_id = self._prepare(conn, path)
                    result = run_parser(conn, analysis_id, path)
                    row = conn.execute(
                        """
                        SELECT interpretation.gt_key_disposition,
                               interpretation.genotype_state,
                               interpretation.genotype_text,
                               interpretation.finding_codes,
                               allele.allele_state
                        FROM wes_wgs.parser_record_interpretation AS interpretation
                        JOIN wes_wgs.parser_allele_interpretation AS allele
                          ON allele.parser_execution_id = interpretation.parser_execution_id
                         AND allele.source_record_id = interpretation.source_record_id
                        WHERE interpretation.parser_execution_id = %s
                        """,
                        (result.parser_execution_id,),
                    ).fetchone()
                    self.assertEqual(row[0], disposition, name)
                    self.assertEqual(row[1], state, name)
                    self.assertEqual(row[2], genotype, name)
                    self.assertNotIn(row[2], {"0/0", "0|0"} if genotype not in {"0/0", "0|0"} else set())
                    if code is not None:
                        self.assertIn(code, row[3])
                    self.assertEqual(row[4], "USABLE", name)
                    self.assertIsNone(get_analysis_pointers(conn, analysis_id).file_outcome)
                    self.assertEqual(_later_rows(conn), (0, 0, 0, 0))
                    self.assertEqual(extraction_id, result.source_extraction_id)

    # Фикстура 19 и смешанный файл: битая строка сохраняется, исход файла не затирается.
    def test_rec_columns_retention_and_structural_outcome_precedence(self):
        import psycopg

        malformed = FIXTURES / "19_malformed_columns.vcf"
        mixed = _write(
            self.directory,
            "mixed.vcf",
            _sample(
                "chr1\t100\t.\tA\tG\t.\tPASS\t.\tGT\t0/1\n"
                "chr1\t200\t.\tA\n"
            ),
        )
        sites = _write(
            self.directory,
            "sites.vcf",
            _sites("chr1\t100\t.\tA\tG\t.\t.\t.\nchr1\t200\t.\tA\n"),
        )
        empty = _write(
            self.directory,
            "empty.vcf",
            "##fileformat=VCFv4.2\n"
            "##reference=GRCh38\n"
            "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS\n",
        )
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                analysis_id, extraction_id = self._prepare(conn, malformed)
                result = run_parser(conn, analysis_id, malformed)
                stored = get_parser_execution(conn, result.parser_execution_id)
                row = conn.execute(
                    """
                    SELECT record.retention, record.retained_line, record.alt_text,
                           interpretation.structural_disposition,
                           interpretation.gt_key_disposition,
                           interpretation.genotype_state,
                           interpretation.genotype_text,
                           interpretation.finding_codes,
                           count(allele.source_allele_id)
                    FROM wes_wgs.source_record AS record
                    JOIN wes_wgs.parser_record_interpretation AS interpretation
                      ON interpretation.source_record_id = record.source_record_id
                    LEFT JOIN wes_wgs.source_allele AS allele
                      ON allele.source_record_id = record.source_record_id
                    WHERE interpretation.parser_execution_id = %s
                    GROUP BY record.retention, record.retained_line, record.alt_text,
                             interpretation.structural_disposition,
                             interpretation.gt_key_disposition,
                             interpretation.genotype_state,
                             interpretation.genotype_text,
                             interpretation.finding_codes
                    """,
                    (result.parser_execution_id,),
                ).fetchone()
                self.assertEqual(result.structural_outcome, "REJECTED")
                self.assertEqual(stored.header_shape, "single_sample")
                self.assertEqual(row[0], "unparsed")
                self.assertEqual(row[1], "chr1\t200000\t.\tA")
                self.assertIsNone(row[2])
                self.assertEqual(row[3], "unparsed")
                self.assertEqual(row[4], "absent")
                self.assertEqual(row[5], "MISSING")
                self.assertIsNone(row[6])
                self.assertIn("REC_COLUMNS", row[7])
                self.assertEqual(row[8], 0)
                self.assertIsNone(get_analysis_pointers(conn, analysis_id).file_outcome)
                self.assertEqual(extraction_id, result.source_extraction_id)
            with conn.transaction():
                analysis_id, _extraction_id = self._prepare(conn, mixed)
                result = run_parser(conn, analysis_id, mixed)
                rows = conn.execute(
                    """
                    SELECT record.retention, interpretation.gt_key_disposition,
                           interpretation.genotype_state, interpretation.finding_codes
                    FROM wes_wgs.parser_record_interpretation AS interpretation
                    JOIN wes_wgs.source_record AS record
                      ON record.source_record_id = interpretation.source_record_id
                    WHERE interpretation.parser_execution_id = %s
                    ORDER BY record.line_number
                    """,
                    (result.parser_execution_id,),
                ).fetchall()
                self.assertEqual(result.structural_outcome, "ACCEPTED_WITH_WARNINGS")
                self.assertEqual(rows[0][0], "parsed")
                self.assertEqual(rows[1][0], "unparsed")
                self.assertEqual(rows[1][1], "absent")
                self.assertEqual(rows[1][2], "MISSING")
                self.assertIn("REC_COLUMNS", rows[1][3])
                self.assertIsNone(get_analysis_pointers(conn, analysis_id).file_outcome)
            with conn.transaction():
                analysis_id, _extraction_id = self._prepare(conn, sites)
                result = run_parser(conn, analysis_id, sites)
                stored = get_parser_execution(conn, result.parser_execution_id)
                rows = conn.execute(
                    """
                    SELECT record.retention, interpretation.gt_key_disposition,
                           interpretation.genotype_state, interpretation.genotype_text
                    FROM wes_wgs.parser_record_interpretation AS interpretation
                    JOIN wes_wgs.source_record AS record
                      ON record.source_record_id = interpretation.source_record_id
                    WHERE interpretation.parser_execution_id = %s
                    ORDER BY record.line_number
                    """,
                    (result.parser_execution_id,),
                ).fetchall()
                self.assertEqual(stored.header_shape, "sites_only")
                self.assertEqual(result.structural_outcome, "ACCEPTED_WITH_WARNINGS")
                self.assertEqual(rows[0][1], "sites_only")
                self.assertEqual(rows[1][0], "unparsed")
                self.assertEqual(rows[1][1], "sites_only")
                self.assertEqual(rows[1][2], "NOT_ASSESSED")
                self.assertIsNone(rows[1][3])
                self.assertIn("VCF_SITES_ONLY", result.finding_codes)
                self.assertNotIn("REC_GT_MISSING", result.finding_codes)
            with conn.transaction():
                analysis_id, _extraction_id = self._prepare(conn, empty)
                result = run_parser(conn, analysis_id, empty)
                stored = get_parser_execution(conn, result.parser_execution_id)
                self.assertEqual(stored.header_shape, "not_mvp")
                self.assertEqual(stored.build_result, "not_applicable")
                self.assertEqual(result.structural_outcome, "REJECTED")
                self.assertIn("VCF_NO_DATA_RECORDS", result.finding_codes)
                self.assertEqual(result.record_count, 0)
                self.assertEqual(result.allele_count, 0)
                self.assertIsNone(get_analysis_pointers(conn, analysis_id).file_outcome)

    # Фикстура 11: символический SV сохраняется, нормализация для него не запускается.
    def test_unsupported_alleles_are_preserved_without_normalization(self):
        import psycopg

        path = FIXTURES / "11_symbolic_sv_v42.vcf"
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                analysis_id, extraction_id = self._prepare(conn, path)
                before = _identity_rows(conn, extraction_id)
                result = run_parser(conn, analysis_id, path)
                row = conn.execute(
                    """
                    SELECT allele.alt_token, interpretation.allele_state,
                           interpretation.primary_class, interpretation.allele_reasons,
                           interpretation.finding_codes, record.blocking_svtype
                    FROM wes_wgs.source_allele AS allele
                    JOIN wes_wgs.parser_allele_interpretation AS interpretation
                      ON interpretation.source_allele_id = allele.source_allele_id
                    JOIN wes_wgs.parser_record_interpretation AS record
                      ON record.parser_execution_id = interpretation.parser_execution_id
                     AND record.source_record_id = interpretation.source_record_id
                    WHERE interpretation.parser_execution_id = %s
                    """,
                    (result.parser_execution_id,),
                ).fetchone()
                self.assertEqual(result.structural_outcome, "ACCEPTED_WITH_WARNINGS")
                self.assertEqual(row[0], "<DEL>")
                self.assertEqual(row[1], "UNSUPPORTED")
                self.assertEqual(row[2], "symbolic")
                self.assertEqual(row[3], ["symbolic", "structural_variant"])
                self.assertIn("REC_UNSUPPORTED", row[4])
                self.assertTrue(row[5])
                self.assertEqual(_identity_rows(conn, extraction_id), before)
                self.assertEqual(_later_rows(conn), (0, 0, 0, 0))
                self.assertIsNone(get_analysis_pointers(conn, analysis_id).file_outcome)
                self.assertIsNone(
                    get_analysis_pointers(conn, analysis_id).current_evaluation_id
                )

    # Прогоняет каждый файл корпуса и сверяет структурный исход с тем, что записал парсер.
    def test_every_v19_fixture_keeps_its_structural_outcome(self):
        import psycopg

        files = sorted(
            path
            for path in FIXTURES.iterdir()
            if path.suffix in {".vcf", ".bcf", ".ped"}
        )
        with psycopg.connect(self.schema_url) as conn:
            for path in files:
                inspection = inspect_vcf(path, germline="true")
                if path.name in UNSEALABLE:
                    self.assertEqual(inspection.structural_outcome, "REJECTED")
                    malformed = inspect_vcf(path, germline="germline=yes")
                    self.assertEqual(malformed.structural_outcome, "REJECTED")
                    self.assertNotIn("VCF_GERMLINE_MALFORMED", malformed.codes())
                    with conn.transaction():
                        with self.assertRaises(ExtractionError):
                            publish_extraction(conn, path)
                    continue
                with conn.transaction():
                    analysis_id, extraction_id = self._prepare(conn, path)
                    before = _identity_rows(conn, extraction_id)
                    result = run_parser(conn, analysis_id, path)
                    stored = get_parser_execution(conn, result.parser_execution_id)
                    self.assertEqual(
                        result.structural_outcome,
                        inspection.structural_outcome,
                        path.name,
                    )
                    self.assertEqual(result.finding_codes, tuple(inspection.codes()), path.name)
                    self.assertEqual(result.execution_status, "completed", path.name)
                    self.assertEqual(_identity_rows(conn, extraction_id), before, path.name)
                    pointers = get_analysis_pointers(conn, analysis_id)
                    self.assertIsNone(pointers.file_outcome, path.name)
                    self.assertIsNone(pointers.current_evaluation_id, path.name)
                    self.assertEqual(
                        pointers.latest_parser_execution_id,
                        result.parser_execution_id,
                        path.name,
                    )
                    if path.name == "16_gvcf_non_ref_v42.vcf":
                        allele = conn.execute(
                            """
                            SELECT source.alt_token, interpretation.primary_class,
                                   interpretation.allele_state
                            FROM wes_wgs.source_allele AS source
                            JOIN wes_wgs.parser_allele_interpretation AS interpretation
                              ON interpretation.source_allele_id = source.source_allele_id
                            WHERE interpretation.parser_execution_id = %s
                            """,
                            (result.parser_execution_id,),
                        ).fetchone()
                        self.assertEqual(allele[0], "<NON_REF>")
                        self.assertEqual(allele[1], "invalid")
                        self.assertEqual(allele[2], "NOT_ASSESSED")
                        self.assertIn("VCF_GVCF_UNSUPPORTED", result.finding_codes)
                    if path.name == "17_multisample_v42.vcf":
                        self.assertEqual(stored.header_shape, "unassessed")
                        self.assertEqual(result.record_count, 1)
                        self.assertEqual(result.allele_count, 0)
                        self.assertIn("VCF_MULTISAMPLE", result.finding_codes)
                    if path.name == "19_malformed_columns.vcf":
                        self.assertEqual(stored.header_shape, "single_sample")
                        self.assertEqual(result.record_count, 1)
                        self.assertEqual(result.allele_count, 0)
                        self.assertIn("REC_COLUMNS", result.finding_codes)
                    if path.name == "04_missing_gt_v45.vcf":
                        self.assertEqual(stored.header_shape, "sites_only")
                        self.assertNotIn("REC_GT_MISSING", result.finding_codes)
                    if path.name == "18_missing_build_v42.vcf":
                        self.assertEqual(stored.build_result, "missing")
                        self.assertEqual(result.structural_outcome, "BLOCKED")
            self.assertEqual(_later_rows(conn), (0, 0, 0, 0))
            self.assertEqual(
                conn.execute("SELECT count(*) FROM wes_wgs.parser_execution").fetchone()[0],
                len(files) - len(UNSEALABLE),
            )

    # Публикует извлечение файла, создаёт анализ и выбирает это извлечение.
    def _prepare(self, conn, path: Path, germline: str = "true") -> tuple[str, str]:
        extraction = publish_extraction(conn, path)
        analysis_id = self._analysis(conn, extraction.source_artifact_id, germline)
        select_sealed_extraction(conn, analysis_id, extraction.source_extraction_id)
        return analysis_id, extraction.source_extraction_id

    # Создаёт субъекта, анализ и связь анализа с артефактом источника.
    def _analysis(self, conn, source_artifact_id: str, germline: str) -> str:
        subject_id = str(uuid.uuid4())
        analysis_id = str(uuid.uuid4())
        insert_subject(conn, subject_id)
        insert_analysis(
            conn,
            analysis_id,
            subject_id,
            contract_version=CONTRACT_VERSION,
            germline_assertion=germline,
        )
        insert_analysis_source(conn, analysis_id, source_artifact_id)
        return analysis_id
