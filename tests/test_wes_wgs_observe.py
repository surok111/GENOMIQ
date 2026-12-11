"""Observation persistence on the current schema.

The admin connection is TEST_DATABASE_URL. These tests create
``genomiq_wes_wgs_observe`` from that connection. They refuse port 5432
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
from wes_wgs_ingest.execute import run_parser, select_sealed_extraction
from wes_wgs_ingest.extract import publish_extraction
from wes_wgs_ingest.normalize import normalize_allele
from wes_wgs_ingest.observe import ObservationError, persist_observation
from wes_wgs_ingest.validate import ReferenceContig, register_reference, validate_execution
from wes_wgs_schema.migrate import upgrade
from wes_wgs_schema.repository import (
    get_analysis_pointers,
    get_observation,
    insert_analysis,
    insert_analysis_source,
    insert_subject,
)

SCHEMA_DATABASE = "genomiq_wes_wgs_observe"
SEQUENCE = "ACGTACGT"


def _replace_database(url: str, database: str) -> str:
    parsed = urlparse(url)
    return urlunparse(parsed._replace(path="/" + database))


def _recreate_database(admin_url: str, name: str) -> None:
    import psycopg

    host, port, database = database_identity(admin_url)
    if port == "5432":
        raise AssertionError("refusing observation tests on port 5432")
    if database == "postgres" or name == "postgres":
        raise AssertionError("refusing the database named postgres")
    if database == name:
        raise AssertionError("refusing to drop the admin database")
    if host != "loopback":
        raise AssertionError(f"refusing observation tests on host {host}")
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


class ObservationWorkflowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = test_database_url()
        host, port, database = database_identity(source)
        if port == "5432":
            raise AssertionError("refusing observation tests on port 5432")
        if database in {"postgres", SCHEMA_DATABASE}:
            raise AssertionError(f"refusing observation tests on database {database}")
        if host != "loopback":
            raise AssertionError(f"refusing observation tests on host {host}")
        cls.admin_url = source
        cls.schema_url = _replace_database(source, SCHEMA_DATABASE)

    def setUp(self):
        _recreate_database(self.admin_url, SCHEMA_DATABASE)
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
        self.directory = Path(tempfile.mkdtemp())

    def test_successful_link_receives_one_observation(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                ready = self._succeeded(conn, "success.vcf", "chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n", "success")
                before_source = self._source_rows(conn, ready["execution_id"])
                before_interpretation = self._interpretation_rows(conn, ready["execution_id"])
                before_validation = self._count(conn, "reference_validation_allele")
                before_variant = self._count(conn, "normalized_variant")
                observation_id = str(uuid.uuid4())
                stored = persist_observation(
                    conn,
                    observation_id=observation_id,
                    normalization_link_id=ready["link_id"],
                )
                self.assertEqual(stored.observation_id, observation_id)
                self.assertEqual(stored.analysis_id, ready["analysis_id"])
                self.assertEqual(stored.source_allele_id, ready["allele_id"])
                self.assertEqual(stored.normalized_variant_id, ready["variant_id"])
                self.assertEqual(stored.normalization_link_id, ready["link_id"])
                self.assertEqual(stored.parser_execution_id, ready["execution_id"])
                self.assertEqual(self._status(conn, ready["link_id"]), "SUCCEEDED")
                self.assertEqual(self._source_rows(conn, ready["execution_id"]), before_source)
                self.assertEqual(
                    self._interpretation_rows(conn, ready["execution_id"]),
                    before_interpretation,
                )
                self.assertEqual(self._count(conn, "reference_validation_allele"), before_validation)
                self.assertEqual(self._count(conn, "normalized_variant"), before_variant)
                self._assert_pointers_null(conn, ready["analysis_id"])
            with psycopg.connect(self.schema_url) as fresh:
                reread = get_observation(fresh, observation_id)
                self.assertEqual(reread.normalization_link_id, ready["link_id"])
                self._assert_pointers_null(fresh, ready["analysis_id"])

    def test_unsuccessful_links_reject_an_observation(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                failed = self._attempt(
                    conn,
                    "failed.vcf",
                    "chr1\t2\t.\tT\tG\t.\t.\t.\tGT\t0/1\n",
                    "failed",
                    sequences={"chr1": SEQUENCE},
                )
                blocked = self._attempt(
                    conn,
                    "blocked.vcf",
                    "chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n",
                    "blocked",
                    assembly="GRCh37",
                    sequences={"chr1": SEQUENCE},
                )
                not_assessed = self._attempt(
                    conn,
                    "absent.vcf",
                    "chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n",
                    "absent",
                )
                self.assertEqual(
                    (
                        failed["status"],
                        blocked["status"],
                        not_assessed["status"],
                    ),
                    ("FAILED", "BLOCKED", "NOT_ASSESSED"),
                )
                for attempt in (failed, blocked, not_assessed):
                    with self.assertRaises(ObservationError) as caught:
                        persist_observation(
                            conn,
                            observation_id=str(uuid.uuid4()),
                            normalization_link_id=attempt["link_id"],
                        )
                    self.assertEqual(
                        str(caught.exception),
                        "observation provenance does not match the normalization link",
                    )
                self.assertEqual(self._count(conn, "observation"), 0)
                self._assert_pointers_null(conn, failed["analysis_id"])
                self._assert_pointers_null(conn, blocked["analysis_id"])
                self._assert_pointers_null(conn, not_assessed["analysis_id"])

    def test_a_second_insert_for_the_same_link_is_rejected(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                ready = self._succeeded(conn, "duplicate.vcf", "chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n", "duplicate")
                observation_id = str(uuid.uuid4())
                first = persist_observation(
                    conn,
                    observation_id=observation_id,
                    normalization_link_id=ready["link_id"],
                )
                for repeated_id in (str(uuid.uuid4()), observation_id):
                    with self.assertRaises(ObservationError) as caught:
                        persist_observation(
                            conn,
                            observation_id=repeated_id,
                            normalization_link_id=ready["link_id"],
                        )
                    self.assertEqual(str(caught.exception), "a second insert for the same link")
                self.assertEqual(self._count(conn, "observation"), 1)
                self.assertEqual(get_observation(conn, observation_id), first)
                self._assert_pointers_null(conn, ready["analysis_id"])
            with psycopg.connect(self.schema_url) as fresh:
                self.assertEqual(get_observation(fresh, observation_id).normalization_link_id, ready["link_id"])
                self.assertEqual(self._count(fresh, "observation"), 1)

    def test_observation_update_and_delete_are_rejected(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                ready = self._succeeded(conn, "immutable.vcf", "chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n", "immutable")
                observation_id = str(uuid.uuid4())
                persist_observation(
                    conn,
                    observation_id=observation_id,
                    normalization_link_id=ready["link_id"],
                )
            with self.assertRaises(psycopg.Error) as updated:
                with conn.transaction():
                    conn.execute(
                        """
                        UPDATE wes_wgs.observation
                           SET normalization_link_id = normalization_link_id
                         WHERE observation_id = %s
                        """,
                        (observation_id,),
                    )
            self.assertIn("observation is immutable", str(updated.exception))
            with self.assertRaises(psycopg.Error) as deleted:
                with conn.transaction():
                    conn.execute(
                        "DELETE FROM wes_wgs.observation WHERE observation_id = %s",
                        (observation_id,),
                    )
            self.assertIn("observation is immutable", str(deleted.exception))
            stored = get_observation(conn, observation_id)
            self.assertEqual(stored.normalization_link_id, ready["link_id"])
            self.assertEqual(stored.parser_execution_id, ready["execution_id"])
            self._assert_pointers_null(conn, ready["analysis_id"])

    def test_supersession_preserves_the_observation(self):
        import psycopg

        path = _write(self.directory, "supersede.vcf", _vcf("chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n"))
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                ready = self._succeeded(conn, "supersede.vcf", "chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n", "supersede", path=path)
                observation_id = str(uuid.uuid4())
                persist_observation(
                    conn,
                    observation_id=observation_id,
                    normalization_link_id=ready["link_id"],
                )
                replacement_execution = run_parser(
                    conn,
                    ready["analysis_id"],
                    path,
                    rerun=True,
                ).parser_execution_id
                replacement_validation = validate_execution(
                    conn,
                    replacement_execution,
                    ready["reference_id"],
                    sequences={"chr1": SEQUENCE},
                ).reference_validation_id
                replaced = normalize_allele(
                    conn,
                    analysis_id=ready["analysis_id"],
                    parser_execution_id=replacement_execution,
                    source_allele_id=ready["allele_id"],
                    normalization_request_id="replace",
                    normalization_link_id=str(uuid.uuid4()),
                    normalized_variant_id=ready["variant_id"],
                    reference_validation_id=replacement_validation,
                    sequences={"chr1": SEQUENCE},
                    supersede=True,
                )
                stored = get_observation(conn, observation_id)
                self.assertEqual(stored.normalization_link_id, ready["link_id"])
                self.assertEqual(stored.parser_execution_id, ready["execution_id"])
                self.assertEqual(stored.analysis_id, ready["analysis_id"])
                self.assertEqual(stored.source_allele_id, ready["allele_id"])
                self.assertEqual(self._status(conn, ready["link_id"]), "SUPERSEDED")
                self.assertEqual(replaced.normalization_status, "SUCCEEDED")
                self.assertEqual(
                    conn.execute(
                        """
                        SELECT count(*)
                        FROM wes_wgs.observation
                        WHERE normalization_link_id = %s
                        """,
                        (replaced.normalization_link_id,),
                    ).fetchone()[0],
                    0,
                )
                self._assert_pointers_null(conn, ready["analysis_id"])
            with psycopg.connect(self.schema_url) as fresh:
                stored = get_observation(fresh, observation_id)
                self.assertEqual(stored.normalization_link_id, ready["link_id"])
                self.assertEqual(stored.parser_execution_id, ready["execution_id"])
                self.assertEqual(self._status(fresh, ready["link_id"]), "SUPERSEDED")
                self._assert_pointers_null(fresh, ready["analysis_id"])

    def test_each_analysis_observes_the_same_allele_independently(self):
        import psycopg

        path = _write(self.directory, "shared.vcf", _vcf("chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n"))
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                first = self._succeeded(conn, "shared.vcf", "chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n", "shared", path=path)
                extraction_id = conn.execute(
                    """
                    SELECT source_extraction_id
                    FROM wes_wgs.parser_execution
                    WHERE parser_execution_id = %s
                    """,
                    (first["execution_id"],),
                ).fetchone()[0]
                artifact_id = conn.execute(
                    """
                    SELECT source_artifact_id
                    FROM wes_wgs.source_extraction
                    WHERE source_extraction_id = %s
                    """,
                    (extraction_id,),
                ).fetchone()[0]
                second_analysis = self._analysis(conn, str(artifact_id))
                select_sealed_extraction(conn, second_analysis, str(extraction_id))
                second_execution = run_parser(conn, second_analysis, path).parser_execution_id
                second_validation = validate_execution(
                    conn,
                    second_execution,
                    first["reference_id"],
                    sequences={"chr1": SEQUENCE},
                ).reference_validation_id
                second = normalize_allele(
                    conn,
                    analysis_id=second_analysis,
                    parser_execution_id=second_execution,
                    source_allele_id=first["allele_id"],
                    normalization_request_id="analysis-b",
                    normalization_link_id=str(uuid.uuid4()),
                    normalized_variant_id=first["variant_id"],
                    reference_validation_id=second_validation,
                    sequences={"chr1": SEQUENCE},
                )
                first_observation = str(uuid.uuid4())
                second_observation = str(uuid.uuid4())
                stored_first = persist_observation(
                    conn,
                    observation_id=first_observation,
                    normalization_link_id=first["link_id"],
                )
                stored_second = persist_observation(
                    conn,
                    observation_id=second_observation,
                    normalization_link_id=second.normalization_link_id,
                )
                self.assertEqual(stored_first.source_allele_id, stored_second.source_allele_id)
                self.assertNotEqual(stored_first.analysis_id, stored_second.analysis_id)
                self.assertNotEqual(stored_first.normalization_link_id, stored_second.normalization_link_id)
                self.assertNotEqual(stored_first.parser_execution_id, stored_second.parser_execution_id)
                self.assertEqual(stored_first.normalized_variant_id, stored_second.normalized_variant_id)
                self.assertEqual(self._count(conn, "observation"), 2)
                self.assertEqual(self._status(conn, first["link_id"]), "SUCCEEDED")
                self.assertEqual(self._status(conn, second.normalization_link_id), "SUCCEEDED")
                self._assert_pointers_null(conn, first["analysis_id"])
                self._assert_pointers_null(conn, second_analysis)

    def test_caller_rollback_removes_the_uncommitted_observation(self):
        import psycopg

        observation_id = str(uuid.uuid4())
        link_id = str(uuid.uuid4())
        with psycopg.connect(self.schema_url) as conn:
            with self.assertRaises(ObservationError):
                with conn.transaction():
                    ready = self._succeeded(
                        conn,
                        "rollback.vcf",
                        "chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n",
                        "rollback",
                        link_id=link_id,
                    )
                    persist_observation(
                        conn,
                        observation_id=observation_id,
                        normalization_link_id=ready["link_id"],
                    )
                    raise ObservationError("caller rolls back")
            self.assertEqual(self._count(conn, "observation"), 0)
            self.assertEqual(self._count(conn, "normalization_link"), 0)
            conn.rollback()
            with conn.transaction():
                ready = self._succeeded(
                    conn,
                    "rollback-retry.vcf",
                    "chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n",
                    "rollback-retry",
                    link_id=link_id,
                )
                stored = persist_observation(
                    conn,
                    observation_id=observation_id,
                    normalization_link_id=ready["link_id"],
                )
                self.assertEqual(stored.observation_id, observation_id)
                self.assertEqual(stored.normalization_link_id, link_id)
                self._assert_pointers_null(conn, ready["analysis_id"])

    def test_committed_observation_is_visible_to_a_fresh_transaction(self):
        import psycopg

        observation_id = str(uuid.uuid4())
        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                ready = self._succeeded(conn, "commit.vcf", "chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n", "commit")
                persist_observation(
                    conn,
                    observation_id=observation_id,
                    normalization_link_id=ready["link_id"],
                )
                analysis_id = ready["analysis_id"]
                link_id = ready["link_id"]
                execution_id = ready["execution_id"]
                allele_id = ready["allele_id"]
                variant_id = ready["variant_id"]
        with psycopg.connect(self.schema_url) as fresh:
            stored = get_observation(fresh, observation_id)
            self.assertEqual(stored.analysis_id, analysis_id)
            self.assertEqual(stored.source_allele_id, allele_id)
            self.assertEqual(stored.normalized_variant_id, variant_id)
            self.assertEqual(stored.normalization_link_id, link_id)
            self.assertEqual(stored.parser_execution_id, execution_id)
            self.assertEqual(self._status(fresh, link_id), "SUCCEEDED")
            self._assert_pointers_null(fresh, analysis_id)

    def test_clinical_pointers_stay_null(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            with conn.transaction():
                ready = self._succeeded(conn, "pointers.vcf", "chr1\t2\t.\tC\tG\t.\t.\t.\tGT\t0/1\n", "pointers")
                persist_observation(
                    conn,
                    observation_id=str(uuid.uuid4()),
                    normalization_link_id=ready["link_id"],
                )
                pointers = get_analysis_pointers(conn, ready["analysis_id"])
                self.assertIsNone(pointers.current_evaluation_id)
                self.assertIsNone(pointers.file_outcome)
                self.assertEqual(self._count(conn, "analysis_acceptance_evaluation"), 0)
                self.assertEqual(self._count(conn, "adoption_request"), 0)

    def _succeeded(
        self,
        conn,
        filename: str,
        body: str,
        version: str,
        *,
        path: Path | None = None,
        link_id: str | None = None,
    ) -> dict[str, str]:
        written = path or _write(self.directory, filename, _vcf(body))
        execution_id, analysis_id = self._execution(conn, written)
        reference_id = register_reference(
            conn,
            assembly="GRCh38",
            dataset_name="unit",
            dataset_version=version,
            contigs=(ReferenceContig("chr1", SEQUENCE),),
        )
        validation_id = validate_execution(
            conn,
            execution_id,
            reference_id,
            sequences={"chr1": SEQUENCE},
        ).reference_validation_id
        allele_id = str(self._alleles(conn, execution_id)[0][0])
        variant_id = str(uuid.uuid4())
        chosen_link = link_id or str(uuid.uuid4())
        run = normalize_allele(
            conn,
            analysis_id=analysis_id,
            parser_execution_id=execution_id,
            source_allele_id=allele_id,
            normalization_request_id=version,
            normalization_link_id=chosen_link,
            normalized_variant_id=variant_id,
            reference_validation_id=validation_id,
            sequences={"chr1": SEQUENCE},
        )
        self.assertEqual(run.normalization_status, "SUCCEEDED")
        return {
            "execution_id": execution_id,
            "analysis_id": analysis_id,
            "reference_id": reference_id,
            "allele_id": allele_id,
            "variant_id": variant_id,
            "link_id": run.normalization_link_id,
        }

    def _attempt(
        self,
        conn,
        filename: str,
        body: str,
        version: str,
        *,
        assembly: str = "GRCh38",
        sequences: dict[str, str] | None = None,
    ) -> dict[str, str]:
        execution_id, analysis_id = self._execution(conn, _write(self.directory, filename, _vcf(body)))
        reference_id = register_reference(
            conn,
            assembly=assembly,
            dataset_name="unit",
            dataset_version=version,
            contigs=(ReferenceContig("chr1", SEQUENCE),),
        )
        validation_id = validate_execution(
            conn,
            execution_id,
            reference_id,
            sequences=sequences,
        ).reference_validation_id
        allele_id = str(self._alleles(conn, execution_id)[0][0])
        run = normalize_allele(
            conn,
            analysis_id=analysis_id,
            parser_execution_id=execution_id,
            source_allele_id=allele_id,
            normalization_request_id=version,
            normalization_link_id=str(uuid.uuid4()),
            normalized_variant_id=str(uuid.uuid4()),
            reference_validation_id=validation_id,
            sequences=sequences,
        )
        return {
            "analysis_id": analysis_id,
            "link_id": run.normalization_link_id,
            "status": run.normalization_status,
        }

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

    def _alleles(self, conn, parser_execution_id: str) -> list[tuple]:
        return conn.execute(
            """
            SELECT allele.source_allele_id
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

    def _assert_pointers_null(self, conn, analysis_id: str) -> None:
        pointers = get_analysis_pointers(conn, analysis_id)
        self.assertIsNone(pointers.current_evaluation_id)
        self.assertIsNone(pointers.file_outcome)
