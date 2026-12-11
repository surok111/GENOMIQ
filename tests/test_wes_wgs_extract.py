"""Source extraction workflow on migration 0002.

The admin connection is TEST_DATABASE_URL. These tests create
``genomiq_wes_wgs_extract`` from that connection. They refuse port 5432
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
from wes_wgs_ingest.extract import (
    CONFIGURATION_SHA256,
    CONTRACT_ID,
    CONTRACT_VERSION,
    ExtractionError,
    discard_uncited_failed_extraction,
    publish_extraction,
)
from wes_wgs_ingest.parse import classify_germline_assertion
from wes_wgs_schema.migrate import upgrade
from wes_wgs_schema.repository import (
    get_extraction_profile,
    get_source_extraction,
    insert_analysis,
    insert_analysis_source,
    insert_parser_execution,
    insert_subject,
)

SCHEMA_DATABASE = "genomiq_wes_wgs_extract"
VCF = (
    "##fileformat=VCFv4.2\n"
    "##reference=GRCh38\n"
    '##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">\n'
    "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS\n"
    "chr1\t100\trs1\tA\tG\t.\tPASS\tDP=1\tGT\t0/1\n"
    "chr1\t101\t.\tA\tG,T\t.\t.\t.\tGT\t0/1\n"
    "chr1\t102\t.\tA\t.\t.\t.\t.\tGT\t./.\n"
    "chr1\t103\t.\tA\tG,.,C,,T\t.\t.\t.\tGT\t0/1\n"
    "chr1\t104\t.\tA\t<DEL>\t.\t.\t.\tGT\t0/1\n"
    "chr1\t105\t.\tA\tG,G\t.\t.\t.\tGT\t1/1\n"
    "chr1\t106\t.\tA\tG\n"
)


def _replace_database(url: str, database: str) -> str:
    parsed = urlparse(url)
    return urlunparse(parsed._replace(path="/" + database))


def _recreate_database(admin_url: str, name: str) -> None:
    import psycopg

    host, port, database = database_identity(admin_url)
    if port == "5432":
        raise AssertionError("refusing extraction tests on port 5432")
    if database == "postgres" or name == "postgres":
        raise AssertionError("refusing the database named postgres")
    if database == name:
        raise AssertionError("refusing to drop the admin database")
    if host != "loopback":
        raise AssertionError(f"refusing extraction tests on host {host}")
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


def _write_vcf(directory: Path) -> Path:
    path = directory / "sample.vcf"
    path.write_bytes(VCF.encode("utf-8"))
    return path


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


class GermlineAssertionClassificationTest(unittest.TestCase):
    def test_external_assertion_matches_only_the_exact_strings(self):
        self.assertEqual(classify_germline_assertion(None), ("absent", None))
        self.assertEqual(classify_germline_assertion("absent"), ("absent", None))
        self.assertEqual(
            classify_germline_assertion("germline=true"),
            ("true", "germline=true"),
        )
        self.assertEqual(
            classify_germline_assertion("germline=false"),
            ("false", "germline=false"),
        )
        for supplied in ("true", "false", "germline=True", "germline=TRUE", "", "germline=", "yes"):
            self.assertEqual(classify_germline_assertion(supplied), ("malformed", supplied))


class ExtractionWorkflowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = test_database_url()
        host, port, database = database_identity(source)
        if port == "5432":
            raise AssertionError("refusing extraction tests on port 5432")
        if database in {"postgres", SCHEMA_DATABASE}:
            raise AssertionError(f"refusing extraction tests on database {database}")
        if host != "loopback":
            raise AssertionError(f"refusing extraction tests on host {host}")
        cls.admin_url = source
        cls.schema_url = _replace_database(source, SCHEMA_DATABASE)

    def setUp(self):
        import psycopg

        _recreate_database(self.admin_url, SCHEMA_DATABASE)
        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
        self._temporary = tempfile.TemporaryDirectory()
        self.path = _write_vcf(Path(self._temporary.name))

    def tearDown(self):
        self._temporary.cleanup()

    def test_publication_seals_source_identity_without_committing(self):
        import psycopg

        digest = hashlib.sha256(self.path.read_bytes()).hexdigest()
        with psycopg.connect(self.schema_url) as writer, psycopg.connect(self.schema_url) as reader:
            with self.assertRaises(ExtractionError):
                publish_extraction(writer, self.path)
            with writer.transaction():
                first = publish_extraction(writer, self.path)
                self.assertFalse(first.reused)
                self.assertEqual(first.extraction_status, "sealed")
                self.assertEqual(first.content_sha256, digest)
                self.assertEqual(first.byte_size, self.path.stat().st_size)
                self.assertEqual(first.record_count, 7)
                self.assertEqual(first.allele_count, 9)
                unseen = reader.execute(
                    "SELECT count(*) FROM wes_wgs.source_extraction"
                ).fetchone()[0]
                self.assertEqual(unseen, 0)
                stored = get_source_extraction(writer, first.source_extraction_id)
                self.assertEqual(stored.extraction_status, "sealed")
                self.assertIsNotNone(stored.finished_at)
                profile = get_extraction_profile(writer, first.extraction_profile_id)
                self.assertEqual(profile.extractor_implementation, "wes_wgs_extract")
                self.assertEqual(profile.extractor_version, "1")
                self.assertEqual(profile.extraction_contract_id, CONTRACT_ID)
                self.assertEqual(profile.extraction_contract_version, CONTRACT_VERSION)
                self.assertEqual(profile.configuration_sha256, CONFIGURATION_SHA256)
                artifact = writer.execute(
                    """
                    SELECT rtrim(content_sha256), byte_size, vcf_version, declared_build,
                           ingestion_profile_version
                    FROM wes_wgs.source_artifact
                    WHERE source_artifact_id = %s
                    """,
                    (first.source_artifact_id,),
                ).fetchone()
                self.assertEqual(artifact[0], digest)
                self.assertEqual(artifact[1], self.path.stat().st_size)
                self.assertEqual(artifact[2], "4.2")
                self.assertEqual(artifact[3], "GRCh38")
                self.assertEqual(artifact[4], "wes_wgs_extract/1")
                names = {
                    row[0]
                    for row in writer.execute(
                        """
                        SELECT column_name
                        FROM information_schema.columns
                        WHERE table_schema = 'wes_wgs'
                          AND table_name IN ('source_record', 'source_allele', 'source_artifact')
                        """
                    )
                }
                self.assertNotIn("record_state", names)
                self.assertNotIn("gt_key_disposition", names)
                self.assertNotIn("genotype_state", names)
                self.assertNotIn("genotype_text", names)
                self.assertNotIn("allele_state", names)
                self.assertNotIn("payload", names)
            visible = reader.execute(
                "SELECT count(*) FROM wes_wgs.source_extraction"
            ).fetchone()[0]
            self.assertEqual(visible, 1)
            reader.rollback()

    def test_source_lines_alt_tokens_and_unparsed_rows_keep_their_indexes(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                result = publish_extraction(conn, self.path)
                rows = _identity_rows(conn, result.source_extraction_id)
        grouped: dict[int, list[tuple]] = {}
        for row in rows:
            grouped.setdefault(row[0], []).append(row)
        simple = grouped[5][0]
        self.assertEqual(simple[1], "parsed")
        self.assertEqual(simple[2], "chr1\t100\trs1\tA\tG\t.\tPASS\tDP=1\tGT\t0/1")
        self.assertEqual(simple[3:13], ("chr1", "100", "rs1", "A", "G", ".", "PASS", "DP=1", "GT", "0/1"))
        self.assertEqual((simple[13], simple[14]), (1, "G"))
        self.assertEqual([(row[13], row[14]) for row in grouped[6]], [(1, "G"), (2, "T")])
        whole_dot = grouped[7][0]
        self.assertEqual(whole_dot[8], ".")
        self.assertIsNone(whole_dot[13])
        self.assertEqual([(row[13], row[14]) for row in grouped[8]], [(1, "G"), (3, "C"), (5, "T")])
        self.assertEqual([(row[13], row[14]) for row in grouped[9]], [(1, "<DEL>")])
        self.assertEqual([(row[13], row[14]) for row in grouped[10]], [(1, "G"), (2, "G")])
        unparsed = grouped[11][0]
        self.assertEqual(unparsed[1], "unparsed")
        self.assertEqual(unparsed[2], "chr1\t106\t.\tA\tG")
        self.assertEqual(unparsed[3:13], (None, None, None, None, None, None, None, None, None, None))
        self.assertIsNone(unparsed[13])
        self.assertTrue(all(row[14] not in {"", "."} for row in rows if row[14] is not None))

    def test_sealed_attempt_is_reused_and_a_failed_attempt_keeps_its_id(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                failed = publish_extraction(conn, self.path, outcome="failed")
                self.assertEqual(failed.extraction_status, "failed")
                self.assertFalse(failed.reused)
            with conn.transaction():
                sealed = publish_extraction(conn, self.path)
                self.assertNotEqual(sealed.source_extraction_id, failed.source_extraction_id)
                self.assertEqual(sealed.extraction_profile_id, failed.extraction_profile_id)
                self.assertEqual(sealed.source_artifact_id, failed.source_artifact_id)
                self.assertEqual(sealed.extraction_status, "sealed")
                again = publish_extraction(conn, self.path, outcome="failed")
                self.assertTrue(again.reused)
                self.assertEqual(again.source_extraction_id, sealed.source_extraction_id)
                self.assertEqual(again.extraction_status, "sealed")
                statuses = {
                    str(extraction_id): status
                    for extraction_id, status in conn.execute(
                        """
                        SELECT source_extraction_id, extraction_status
                        FROM wes_wgs.source_extraction
                        """
                    ).fetchall()
                }
                self.assertEqual(statuses[failed.source_extraction_id], "failed")
                self.assertEqual(statuses[sealed.source_extraction_id], "sealed")
                self.assertEqual(len(statuses), 2)
                profiles = conn.execute(
                    "SELECT count(*) FROM wes_wgs.extraction_profile"
                ).fetchone()[0]
                artifacts = conn.execute(
                    "SELECT count(*) FROM wes_wgs.source_artifact"
                ).fetchone()[0]
                running = conn.execute(
                    """
                    SELECT count(*)
                    FROM wes_wgs.source_extraction
                    WHERE extraction_status = 'running'
                    """
                ).fetchone()[0]
                self.assertEqual(profiles, 1)
                self.assertEqual(artifacts, 1)
                self.assertEqual(running, 0)
                failed_records = conn.execute(
                    """
                    SELECT count(*)
                    FROM wes_wgs.source_record
                    WHERE source_extraction_id = %s
                    """,
                    (failed.source_extraction_id,),
                ).fetchone()[0]
                self.assertEqual(failed_records, 7)

    def test_external_germline_text_is_retained_without_changing_source_rows(self):
        import psycopg

        cases = (
            (None, "absent", None),
            ("absent", "absent", None),
            ("germline=true", "true", "germline=true"),
            ("germline=false", "false", "germline=false"),
            ("true", "malformed", "true"),
            ("false", "malformed", "false"),
            ("germline=True", "malformed", "germline=True"),
            ("germline=TRUE", "malformed", "germline=TRUE"),
            ("", "malformed", ""),
            ("germline=", "malformed", "germline="),
            ("yes", "malformed", "yes"),
        )
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                baseline = None
                identity = None
                for supplied, stored, text in cases:
                    arguments = {}
                    if supplied is not None:
                        arguments["germline_assertion"] = supplied
                    result = publish_extraction(conn, self.path, **arguments)
                    self.assertEqual(result.germline_assertion, stored)
                    self.assertEqual(result.germline_text, text)
                    rows = _identity_rows(conn, result.source_extraction_id)
                    if baseline is None:
                        baseline = result.source_extraction_id
                        identity = rows
                        self.assertFalse(result.reused)
                    else:
                        self.assertEqual(result.source_extraction_id, baseline)
                        self.assertTrue(result.reused)
                        self.assertEqual(rows, identity)
                attempts = conn.execute(
                    "SELECT count(*) FROM wes_wgs.source_extraction"
                ).fetchone()[0]
                self.assertEqual(attempts, 1)

    def test_one_running_attempt_is_serialized(self):
        import psycopg

        first: dict[str, object] = {}
        second: dict[str, object] = {}
        errors: list[BaseException] = []
        started = threading.Event()
        release = threading.Event()

        def hold(extraction_id: str) -> None:
            count = conn1.execute(
                """
                SELECT count(*)
                FROM wes_wgs.source_extraction
                WHERE extraction_status = 'running'
                """
            ).fetchone()[0]
            first["running"] = count
            first["id"] = extraction_id
            started.set()
            if not release.wait(15):
                raise ExtractionError("concurrency release timed out")

        def publish_first() -> None:
            try:
                with conn1.transaction():
                    first["result"] = publish_extraction(conn1, self.path, after_records=hold)
            except BaseException as exc:
                errors.append(exc)
                started.set()
                release.set()

        def publish_second() -> None:
            if not started.wait(15):
                errors.append(ExtractionError("the first attempt did not reach its lock"))
                return
            try:
                with conn2.transaction():
                    second["result"] = publish_extraction(conn2, self.path)
            except BaseException as exc:
                errors.append(exc)

        conn1 = psycopg.connect(self.schema_url)
        conn2 = psycopg.connect(self.schema_url)
        try:
            first_thread = threading.Thread(target=publish_first)
            second_thread = threading.Thread(target=publish_second)
            first_thread.start()
            second_thread.start()
            self.assertTrue(started.wait(15))
            release.set()
            first_thread.join(20)
            second_thread.join(20)
            self.assertEqual(errors, [])
            self.assertFalse(first_thread.is_alive())
            self.assertFalse(second_thread.is_alive())
            self.assertEqual(first["running"], 1)
            created = first["result"]
            reused = second["result"]
            self.assertFalse(created.reused)
            self.assertTrue(reused.reused)
            self.assertEqual(reused.source_extraction_id, created.source_extraction_id)
            self.assertEqual(reused.source_extraction_id, first["id"])
            with psycopg.connect(self.schema_url) as check:
                attempts = check.execute(
                    """
                    SELECT extraction_status, count(*)
                    FROM wes_wgs.source_extraction
                    GROUP BY extraction_status
                    """
                ).fetchall()
            self.assertEqual(attempts, [("sealed", 1)])
        finally:
            release.set()
            conn1.close()
            conn2.close()

    def test_a_partial_write_rolls_back_and_an_uncited_failure_can_be_deleted(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                with self.assertRaises(ExtractionError):
                    publish_extraction(
                        conn,
                        self.path,
                        after_records=lambda _extraction_id: (_ for _ in ()).throw(
                            ExtractionError("stop before seal")
                        ),
                    )
                extractions = conn.execute(
                    "SELECT count(*) FROM wes_wgs.source_extraction"
                ).fetchone()[0]
                records = conn.execute(
                    "SELECT count(*) FROM wes_wgs.source_record"
                ).fetchone()[0]
                alleles = conn.execute(
                    "SELECT count(*) FROM wes_wgs.source_allele"
                ).fetchone()[0]
                self.assertEqual((extractions, records, alleles), (0, 0, 0))
            with conn.transaction():
                failed = publish_extraction(conn, self.path, outcome="failed")
            with conn.transaction():
                discard_uncited_failed_extraction(conn, failed.source_extraction_id)
                self.assertIsNone(get_source_extraction(conn, failed.source_extraction_id))
                remaining = conn.execute(
                    "SELECT count(*) FROM wes_wgs.source_record"
                ).fetchone()[0]
                self.assertEqual(remaining, 0)
            with conn.transaction():
                cited = publish_extraction(conn, self.path, outcome="failed")
                artifact = conn.execute(
                    """
                    SELECT rtrim(content_sha256), byte_size, ingestion_profile_version, declared_build
                    FROM wes_wgs.source_artifact
                    WHERE source_artifact_id = %s
                    """,
                    (cited.source_artifact_id,),
                ).fetchone()
                subject_id = str(uuid.uuid4())
                analysis_id = str(uuid.uuid4())
                insert_subject(conn, subject_id)
                insert_analysis(
                    conn,
                    analysis_id,
                    subject_id,
                    contract_version=CONTRACT_VERSION,
                    germline_assertion="absent",
                )
                insert_analysis_source(conn, analysis_id, cited.source_artifact_id)
                insert_parser_execution(
                    conn,
                    str(uuid.uuid4()),
                    analysis_id,
                    cited.source_artifact_id,
                    cited.source_extraction_id,
                    parser_implementation="wes_wgs_parse",
                    parser_version="1",
                    parser_profile="citation-fixture",
                    contract_id=CONTRACT_ID,
                    contract_version=CONTRACT_VERSION,
                    ingestion_profile_version=artifact[2],
                    content_sha256=artifact[0],
                    byte_size=artifact[1],
                    header_shape="single_sample",
                    build_result="confirmed" if artifact[3] in {"GRCh37", "GRCh38"} else "missing",
                )
                with self.assertRaises(ExtractionError) as retained:
                    discard_uncited_failed_extraction(conn, cited.source_extraction_id)
                self.assertIn("retained", str(retained.exception))
                self.assertEqual(
                    get_source_extraction(conn, cited.source_extraction_id).extraction_status,
                    "failed",
                )
                self.assertEqual(
                    conn.execute(
                        """
                        SELECT count(*)
                        FROM wes_wgs.source_record
                        WHERE source_extraction_id = %s
                        """,
                        (cited.source_extraction_id,),
                    ).fetchone()[0],
                    7,
                )


if __name__ == "__main__":
    unittest.main()
