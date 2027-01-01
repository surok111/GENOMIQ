"""WES/WGS analysis-store constraints on a disposable PostgreSQL database.

The database URL comes from TEST_DATABASE_URL. These tests create
``genomiq_wes_wgs`` on that disposable server. They refuse port 5432 and
refuse to migrate a database named postgres.
"""

from __future__ import annotations

import queue
import sys
import threading
import time
import unittest
from pathlib import Path
from urllib.parse import urlparse, urlunparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from tests.postgres_isolation import database_identity, test_database_url
from wes_wgs_schema.migrate import (
    MigrationError,
    head_version,
    list_migrations,
    status,
    upgrade as upgrade_to_target,
)

FOUNDATION = "0001_wes_wgs_foundation"
SCOPE = "0002_reference_validation_and_analysis_scope"
ADOPTION = "0003_normalization_before_adoption"
FINDINGS = "0004_acceptance_finding_immutable"
PROVENANCE = "0005_file_level_rejection"
RELEASE_MANIFEST = "0006_reference_release_manifest"
NORMALIZATION_V2 = "0007_gn_edit_v2_persistence"
TRUSTED_WRITER = "0008_p5_03_trusted_writer"
ANNOTATION = "0009_annotation"
REQUESTS = "0010_annotation_requests"
PRESERVE_UNASSESSED = "0011_preserve_unassessed_vcf"


def upgrade(conn, *, target=FOUNDATION, directory=None):
    """Keep these constraint tests on migration 0001.

    Migration 0002 drops the shared classification columns this module writes.
    The 0002 tests live in test_wes_wgs_migration_0002.py.
    """
    return upgrade_to_target(conn, target=target, directory=directory)

SCHEMA_DATABASE = "genomiq_wes_wgs"
SHA_A = "a" * 64
SHA_B = "b" * 64

SUBJECT = "00000000-0000-4000-8000-000000000541"
ANALYSIS_A = "00000000-0000-4000-8000-000000000542"
ANALYSIS_B = "00000000-0000-4000-8000-000000000543"
ARTIFACT = "00000000-0000-4000-8000-000000000544"
RECORD = "00000000-0000-4000-8000-000000000545"
ALLELE_1 = "00000000-0000-4000-8000-000000000546"
ALLELE_2 = "00000000-0000-4000-8000-000000000547"
VARIANT_37 = "00000000-0000-4000-8000-000000000548"
VARIANT_38 = "00000000-0000-4000-8000-000000000549"
LINK = "00000000-0000-4000-8000-00000000054a"
OBS = "00000000-0000-4000-8000-00000000054b"


class MigrationSourceTest(unittest.TestCase):
    def test_packaged_migration_is_the_foundation(self):
        versions = [item.version for item in list_migrations()]
        self.assertEqual(versions, [FOUNDATION, SCOPE, ADOPTION, FINDINGS, PROVENANCE, RELEASE_MANIFEST, NORMALIZATION_V2, TRUSTED_WRITER, ANNOTATION, REQUESTS, PRESERVE_UNASSESSED])
        self.assertEqual(head_version(), PRESERVE_UNASSESSED)

    def test_sql_does_not_touch_the_knowledge_base_or_store_vcf_bytes(self):
        text = (ROOT / "src" / "wes_wgs_schema" / "sql" / f"{FOUNDATION}.sql").read_text(
            encoding="utf-8"
        )
        upper = text.upper()
        for token in ("DROP TABLE", "DROP SCHEMA", "TRUNCATE", "DELETE FROM", "BYTEA"):
            self.assertNotIn(token, upper)
        self.assertNotIn("kb_groups", text)
        self.assertNotIn("parsed_knowledge_base", text)


class SchemaConstraintTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = test_database_url()
        identity = database_identity(source)
        if identity[1] == "5432":
            raise AssertionError("refusing schema tests on port 5432")
        cls.source_url = source
        cls.schema_url = _replace_database(source, SCHEMA_DATABASE)

    def setUp(self):
        _recreate_database(self.source_url, SCHEMA_DATABASE)

    def test_upgrade_creates_the_analysis_schema_and_not_the_knowledge_tables(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            applied = upgrade(conn)
            report = status(conn)
            tables = _tables(conn, "wes_wgs")
            public = _tables(conn, "public")
            bytea = _bytea_columns(conn)
        self.assertEqual(applied, [FOUNDATION])
        self.assertEqual(report["current"], FOUNDATION)
        self.assertEqual(report["pending"], [SCOPE, ADOPTION, FINDINGS, PROVENANCE, RELEASE_MANIFEST, NORMALIZATION_V2, TRUSTED_WRITER, ANNOTATION, REQUESTS, PRESERVE_UNASSESSED])
        self.assertTrue(report["outdated"])
        self.assertIn("source_artifact", tables)
        self.assertIn("normalized_variant", tables)
        self.assertIn("observation", tables)
        self.assertNotIn("kb_groups", public)
        self.assertNotIn("kb_genes", public)
        self.assertEqual(bytea, [])

    def test_upgrade_refuses_the_database_named_postgres(self):
        import psycopg

        admin = _replace_database(self.source_url, "postgres")
        with psycopg.connect(admin) as conn:
            with self.assertRaises(MigrationError) as caught:
                upgrade(conn)
        self.assertIn("postgres", str(caught.exception))

    def test_builds_and_observations_stay_distinct(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A, "GRCh37")
            _link_artifact(conn, ANALYSIS_A, ARTIFACT)
            _parsed_record(conn, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _allele(conn, ALLELE_1, RECORD, 1, "G", "USABLE")
            _variant(conn, VARIANT_37, "GRCh37")
            _variant(conn, VARIANT_38, "GRCh38")
            _succeeded_link(conn, LINK, ALLELE_1, VARIANT_37, "GRCh37")
            _observation(conn, OBS, ANALYSIS_A, ALLELE_1, VARIANT_37, LINK)
            second_artifact = "00000000-0000-4000-8000-000000000551"
            second_record = "00000000-0000-4000-8000-000000000552"
            second_allele = "00000000-0000-4000-8000-000000000553"
            second_link = "00000000-0000-4000-8000-000000000554"
            second_obs = "00000000-0000-4000-8000-000000000555"
            _artifact(conn, second_artifact, SHA_B, "GRCh37")
            _link_artifact(conn, ANALYSIS_B, second_artifact)
            _parsed_record(
                conn, second_record, second_artifact,
                gt_key="single", genotype_state="PRESENT", genotype_text="1/1",
            )
            _allele(conn, second_allele, second_record, 1, "G", "USABLE")
            _succeeded_link(conn, second_link, second_allele, VARIANT_37, "GRCh37")
            _observation(conn, second_obs, ANALYSIS_B, second_allele, VARIANT_37, second_link)
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT COUNT(*) FROM wes_wgs.normalized_variant
                    WHERE contig = 'chr1' AND position = 100 AND ref_allele = 'A' AND alt_allele = 'G'
                    """
                )
                identities = cur.fetchone()[0]
                cur.execute(
                    """
                    SELECT COUNT(*) FROM wes_wgs.observation
                    WHERE normalized_variant_id = %s
                    """,
                    (VARIANT_37,),
                )
                observations = cur.fetchone()[0]
            with self.assertRaises(psycopg.errors.UniqueViolation):
                with conn.transaction():
                    _variant(conn, "00000000-0000-4000-8000-000000000556", "GRCh37")
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM wes_wgs.normalized_variant WHERE normalized_variant_id = %s",
                    (VARIANT_38,),
                )
        self.assertEqual(identities, 2)
        self.assertEqual(observations, 2)

    def test_one_record_keeps_alleles_with_different_states_and_provenance(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A)
            _link_artifact(conn, ANALYSIS_A, ARTIFACT)
            _parsed_record(conn, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _allele(conn, ALLELE_1, RECORD, 1, "G", "USABLE")
            _allele(conn, ALLELE_2, RECORD, 2, "<DEL>", "UNSUPPORTED")
            _variant(conn, VARIANT_38, "GRCh38")
            _succeeded_link(conn, LINK, ALLELE_1, VARIANT_38, "GRCh38")
            _observation(conn, OBS, ANALYSIS_A, ALLELE_1, VARIANT_38, LINK)
            blocked = "00000000-0000-4000-8000-000000000557"
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO wes_wgs.normalization_link (
                        normalization_link_id, source_allele_id, method_name, method_version,
                        normalization_status
                    ) VALUES (%s, %s, 'not-a-normalizer', '0', 'NOT_ASSESSED')
                    """,
                    (blocked, ALLELE_2),
                )
            with self.assertRaises(psycopg.errors.RaiseException):
                with conn.transaction():
                    _succeeded_link(
                        conn, "00000000-0000-4000-8000-000000000558", ALLELE_2, VARIANT_38, "GRCh38"
                    )
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT a.alt_index, a.allele_state, r.line_number, v.reference_build
                    FROM wes_wgs.observation AS o
                    JOIN wes_wgs.source_allele AS a ON a.source_allele_id = o.source_allele_id
                    JOIN wes_wgs.source_record AS r ON r.source_record_id = a.source_record_id
                    JOIN wes_wgs.normalized_variant AS v
                      ON v.normalized_variant_id = o.normalized_variant_id
                    WHERE o.observation_id = %s
                    """,
                    (OBS,),
                )
                row = cur.fetchone()
        self.assertEqual(row, (1, "USABLE", 1, "GRCh38"))

    def test_missing_invalid_and_duplicated_genotypes_stay_distinct(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A)
            missing = "00000000-0000-4000-8000-000000000561"
            invalid = "00000000-0000-4000-8000-000000000562"
            duplicated = "00000000-0000-4000-8000-000000000563"
            partial = "00000000-0000-4000-8000-000000000564"
            sites = "00000000-0000-4000-8000-000000000565"
            _parsed_record(conn, missing, ARTIFACT, gt_key="absent", genotype_state="MISSING", genotype_text=None, line_number=2)
            _parsed_record(conn, invalid, ARTIFACT, gt_key="single", genotype_state="INVALID", genotype_text="0//1", line_number=3)
            _parsed_record(conn, duplicated, ARTIFACT, gt_key="duplicated", genotype_state="INVALID", genotype_text=None, line_number=4)
            _parsed_record(conn, partial, ARTIFACT, gt_key="single", genotype_state="MISSING", genotype_text="0/.", line_number=5)
            _parsed_record(conn, sites, ARTIFACT, gt_key="sites_only", genotype_state="NOT_ASSESSED", genotype_text=None, line_number=6)
            with self.assertRaises(psycopg.errors.CheckViolation):
                with conn.transaction():
                    _parsed_record(
                        conn, "00000000-0000-4000-8000-000000000566", ARTIFACT,
                        gt_key="single", genotype_state="MISSING", genotype_text="0/0", line_number=7,
                    )
            with self.assertRaises(psycopg.errors.CheckViolation):
                with conn.transaction():
                    _parsed_record(
                        conn, "00000000-0000-4000-8000-000000000567", ARTIFACT,
                        gt_key="duplicated", genotype_state="INVALID", genotype_text="0/1", line_number=8,
                    )
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT genotype_state, gt_key_disposition, genotype_text
                    FROM wes_wgs.source_record
                    WHERE source_record_id IN (%s, %s, %s, %s)
                    ORDER BY line_number
                    """,
                    (missing, invalid, duplicated, partial),
                )
                rows = cur.fetchall()
        self.assertEqual(
            rows,
            [
                ("MISSING", "absent", None),
                ("INVALID", "single", "0//1"),
                ("INVALID", "duplicated", None),
                ("MISSING", "single", "0/."),
            ],
        )

    def test_source_checksum_cannot_be_overwritten(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A)
            with self.assertRaises(psycopg.errors.RaiseException):
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            UPDATE wes_wgs.source_artifact
                            SET content_sha256 = %s
                            WHERE source_artifact_id = %s
                            """,
                            (SHA_B, ARTIFACT),
                        )
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT content_sha256 FROM wes_wgs.source_artifact WHERE source_artifact_id = %s",
                    (ARTIFACT,),
                )
                stored = cur.fetchone()[0]
        self.assertEqual(stored, SHA_A)

    def test_one_artifact_can_be_linked_from_two_analyses(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A, "GRCh38")
            _link_artifact(conn, ANALYSIS_A, ARTIFACT)
            _link_artifact(conn, ANALYSIS_B, ARTIFACT)
            with self.assertRaises(psycopg.errors.UniqueViolation):
                with conn.transaction():
                    _link_artifact(conn, ANALYSIS_A, ARTIFACT)
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT COUNT(*) FROM wes_wgs.analysis_source WHERE source_artifact_id = %s",
                    (ARTIFACT,),
                )
                links = cur.fetchone()[0]
        self.assertEqual(links, 2)

    def test_observation_rejects_a_second_row_and_a_mismatched_link(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A, "GRCh38")
            _link_artifact(conn, ANALYSIS_A, ARTIFACT)
            _parsed_record(conn, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _allele(conn, ALLELE_1, RECORD, 1, "G", "USABLE")
            _allele(conn, ALLELE_2, RECORD, 2, "T", "USABLE")
            _variant(conn, VARIANT_38, "GRCh38")
            _succeeded_link(conn, LINK, ALLELE_1, VARIANT_38, "GRCh38")
            _observation(conn, OBS, ANALYSIS_A, ALLELE_1, VARIANT_38, LINK)
            with self.assertRaises(psycopg.errors.UniqueViolation):
                with conn.transaction():
                    _observation(
                        conn, "00000000-0000-4000-8000-000000000571",
                        ANALYSIS_A, ALLELE_1, VARIANT_38, LINK,
                    )
            with self.assertRaises(psycopg.errors.RaiseException):
                with conn.transaction():
                    _observation(
                        conn, "00000000-0000-4000-8000-000000000572",
                        ANALYSIS_A, ALLELE_2, VARIANT_38, LINK,
                    )
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO wes_wgs.normalization_link (
                        normalization_link_id, source_allele_id, method_name, method_version,
                        normalization_status
                    ) VALUES (%s, %s, 'not-a-normalizer', '1', 'NOT_ASSESSED')
                    """,
                    ("00000000-0000-4000-8000-000000000573", ALLELE_2),
                )
            with self.assertRaises(psycopg.errors.RaiseException):
                with conn.transaction():
                    _observation(
                        conn, "00000000-0000-4000-8000-000000000574",
                        ANALYSIS_A, ALLELE_2, VARIANT_38,
                        "00000000-0000-4000-8000-000000000573",
                    )
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM wes_wgs.observation")
                count = cur.fetchone()[0]
        self.assertEqual(count, 1)

    def test_declared_build_is_not_replaced_by_a_normalized_identity(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A, "GRCh37")
            _link_artifact(conn, ANALYSIS_A, ARTIFACT)
            _parsed_record(conn, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _allele(conn, ALLELE_1, RECORD, 1, "G", "USABLE")
            _variant(conn, VARIANT_38, "GRCh38")
            with self.assertRaises(psycopg.errors.RaiseException):
                with conn.transaction():
                    _succeeded_link(conn, LINK, ALLELE_1, VARIANT_38, "GRCh38")
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM wes_wgs.normalized_variant WHERE normalized_variant_id = %s",
                    (VARIANT_38,),
                )
                cur.execute(
                    "SELECT declared_build FROM wes_wgs.source_artifact WHERE source_artifact_id = %s",
                    (ARTIFACT,),
                )
                declared = cur.fetchone()[0]
        self.assertEqual(declared, "GRCh37")

    def test_one_current_success_and_retained_history(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A, "GRCh38")
            _link_artifact(conn, ANALYSIS_A, ARTIFACT)
            _parsed_record(conn, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _allele(conn, ALLELE_1, RECORD, 1, "G", "USABLE")
            _variant(conn, VARIANT_38, "GRCh38")
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO wes_wgs.normalization_link (
                        normalization_link_id, source_allele_id, method_name, method_version,
                        normalization_status
                    ) VALUES
                        ('00000000-0000-4000-8000-000000000581', %s, 'not-a-normalizer', '0', 'NOT_ASSESSED'),
                        ('00000000-0000-4000-8000-000000000582', %s, 'not-a-normalizer', '1', 'FAILED'),
                        ('00000000-0000-4000-8000-000000000583', %s, 'not-a-normalizer', '2', 'BLOCKED')
                    """,
                    (ALLELE_1, ALLELE_1, ALLELE_1),
                )
            _succeeded_link(conn, LINK, ALLELE_1, VARIANT_38, "GRCh38", "3")
            _observation(conn, OBS, ANALYSIS_A, ALLELE_1, VARIANT_38, LINK)
            with self.assertRaises(psycopg.errors.UniqueViolation):
                with conn.transaction():
                    _succeeded_link(
                        conn, "00000000-0000-4000-8000-000000000584",
                        ALLELE_1, VARIANT_38, "GRCh38", "5",
                    )
            conn.commit()
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE wes_wgs.normalization_link
                    SET normalization_status = 'SUPERSEDED'
                    WHERE normalization_link_id = %s
                    """,
                    (LINK,),
                )
            with self.assertRaises(psycopg.errors.RaiseException):
                conn.commit()
            conn.rollback()
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE wes_wgs.normalization_link
                    SET normalization_status = 'SUPERSEDED'
                    WHERE normalization_link_id = %s
                    """,
                    (LINK,),
                )
                cur.execute(
                    """
                    INSERT INTO wes_wgs.normalization_link (
                        normalization_link_id, source_allele_id, normalized_variant_id,
                        reference_build, method_name, method_version, normalization_status
                    ) VALUES (%s, %s, %s, 'GRCh38', 'not-a-normalizer', '4', 'SUCCEEDED')
                    """,
                    ("00000000-0000-4000-8000-000000000585", ALLELE_1, VARIANT_38),
                )
                cur.execute(
                    """
                    UPDATE wes_wgs.observation
                    SET normalization_link_id = %s
                    WHERE observation_id = %s
                    """,
                    ("00000000-0000-4000-8000-000000000585", OBS),
                )
            conn.commit()
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT normalization_status FROM wes_wgs.normalization_link
                    WHERE normalization_link_id = %s
                    """,
                    (LINK,),
                )
                history = cur.fetchone()[0]
                cur.execute(
                    """
                    SELECT normalization_link_id::text FROM wes_wgs.observation
                    WHERE observation_id = %s
                    """,
                    (OBS,),
                )
                cited = cur.fetchone()[0]
                cur.execute(
                    """
                    SELECT COUNT(*) FROM wes_wgs.normalization_link
                    WHERE source_allele_id = %s AND normalization_status = 'SUCCEEDED'
                    """,
                    (ALLELE_1,),
                )
                current = cur.fetchone()[0]
        self.assertEqual(history, "SUPERSEDED")
        self.assertEqual(cited, "00000000-0000-4000-8000-000000000585")
        self.assertEqual(current, 1)

    def test_superseded_status_only_follows_a_success(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A, "GRCh38")
            _link_artifact(conn, ANALYSIS_A, ARTIFACT)
            _parsed_record(conn, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _allele(conn, ALLELE_1, RECORD, 1, "G", "USABLE")
            _variant(conn, VARIANT_38, "GRCh38")
            failed = "00000000-0000-4000-8000-000000000591"
            blocked = "00000000-0000-4000-8000-000000000592"
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO wes_wgs.normalization_link (
                        normalization_link_id, source_allele_id, method_name, method_version,
                        normalization_status
                    ) VALUES
                        (%s, %s, 'not-a-normalizer', '0', 'FAILED'),
                        (%s, %s, 'not-a-normalizer', '1', 'BLOCKED')
                    """,
                    (failed, ALLELE_1, blocked, ALLELE_1),
                )
            _succeeded_link(conn, LINK, ALLELE_1, VARIANT_38, "GRCh38", "2")
            conn.commit()
            with self.assertRaisesRegex(
                psycopg.errors.RaiseException,
                "SUPERSEDED is permitted only by updating a SUCCEEDED",
            ):
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            INSERT INTO wes_wgs.normalization_link (
                                normalization_link_id, source_allele_id, normalized_variant_id,
                                reference_build, method_name, method_version, normalization_status
                            ) VALUES (%s, %s, %s, 'GRCh38', 'not-a-normalizer', '9', 'SUPERSEDED')
                            """,
                            ("00000000-0000-4000-8000-000000000593", ALLELE_1, VARIANT_38),
                        )
            for link_id in (failed, blocked):
                with self.assertRaisesRegex(
                    psycopg.errors.RaiseException,
                    "SUPERSEDED is permitted only by updating a SUCCEEDED",
                ):
                    with conn.transaction():
                        with conn.cursor() as cur:
                            cur.execute(
                                """
                                UPDATE wes_wgs.normalization_link
                                SET normalization_status = 'SUPERSEDED',
                                    normalized_variant_id = %s,
                                    reference_build = 'GRCh38'
                                WHERE normalization_link_id = %s
                                """,
                                (VARIANT_38, link_id),
                            )
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE wes_wgs.normalization_link
                    SET normalization_status = 'SUPERSEDED'
                    WHERE normalization_link_id = %s
                    """,
                    (LINK,),
                )
            conn.commit()
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT normalization_status, method_name, method_version,
                           normalized_variant_id::text
                    FROM wes_wgs.normalization_link
                    WHERE normalization_link_id = %s
                    """,
                    (LINK,),
                )
                status, method_name, method_version, variant_id = cur.fetchone()
                cur.execute(
                    """
                    SELECT COUNT(*) FROM wes_wgs.normalized_variant
                    WHERE normalized_variant_id = %s
                    """,
                    (VARIANT_38,),
                )
                variants = cur.fetchone()[0]
                cur.execute(
                    """
                    SELECT COUNT(*) FROM wes_wgs.normalization_link
                    WHERE normalized_variant_id = %s
                      AND normalization_status IN ('SUCCEEDED', 'SUPERSEDED')
                    """,
                    (VARIANT_38,),
                )
                qualifying = cur.fetchone()[0]
        self.assertEqual(status, "SUPERSEDED")
        self.assertEqual(method_name, "not-a-normalizer")
        self.assertEqual(method_version, "2")
        self.assertEqual(variant_id, VARIANT_38)
        self.assertEqual(variants, 1)
        self.assertEqual(qualifying, 1)

    def test_superseded_link_is_immutable_and_not_deletable(self):
        import psycopg

        frozen = "a SUPERSEDED normalization link cannot be changed or deleted"
        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A, "GRCh38")
            _link_artifact(conn, ANALYSIS_A, ARTIFACT)
            _parsed_record(conn, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _allele(conn, ALLELE_1, RECORD, 1, "G", "USABLE")
            _allele(conn, ALLELE_2, RECORD, 2, "T", "USABLE")
            _variant(conn, VARIANT_38, "GRCh38")
            other_variant = "00000000-0000-4000-8000-000000000595"
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO wes_wgs.normalized_variant (
                        normalized_variant_id, reference_build, contig, position,
                        ref_allele, alt_allele
                    ) VALUES (%s, 'GRCh38', 'chr1', 101, 'A', 'T')
                    """,
                    (other_variant,),
                )
            _succeeded_link(conn, LINK, ALLELE_1, VARIANT_38, "GRCh38", "1")
            other = "00000000-0000-4000-8000-000000000594"
            _succeeded_link(conn, other, ALLELE_2, other_variant, "GRCh38", "1")
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE wes_wgs.normalization_link
                    SET normalization_status = 'SUPERSEDED'
                    WHERE normalization_link_id = %s
                    """,
                    (LINK,),
                )
            conn.commit()
            updates = (
                "SET normalized_variant_id = %s",
                "SET reference_build = 'GRCh37'",
                "SET source_allele_id = %s",
                "SET method_name = 'other-method'",
                "SET method_version = '9'",
                "SET normalization_status = 'SUCCEEDED'",
                "SET normalization_status = 'SUPERSEDED'",
            )
            params = (
                (other_variant,),
                (),
                (ALLELE_2,),
                (),
                (),
                (),
                (),
            )
            for statement, values in zip(updates, params):
                with self.assertRaisesRegex(psycopg.errors.RaiseException, frozen):
                    with conn.transaction():
                        with conn.cursor() as cur:
                            cur.execute(
                                f"UPDATE wes_wgs.normalization_link {statement} "
                                "WHERE normalization_link_id = %s",
                                (*values, LINK),
                            )
            with self.assertRaisesRegex(psycopg.errors.RaiseException, frozen):
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            "DELETE FROM wes_wgs.normalization_link WHERE normalization_link_id = %s",
                            (LINK,),
                        )
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT source_allele_id::text, normalized_variant_id::text, reference_build,
                           method_name, method_version, normalization_status
                    FROM wes_wgs.normalization_link
                    WHERE normalization_link_id = %s
                    """,
                    (LINK,),
                )
                stored = cur.fetchone()
        self.assertEqual(
            stored,
            (ALLELE_1, VARIANT_38, "GRCh38", "not-a-normalizer", "1", "SUPERSEDED"),
        )

    def test_normalized_variant_requires_successful_provenance(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _variant(conn, VARIANT_38, "GRCh38")
            with self.assertRaises(psycopg.errors.RaiseException):
                conn.commit()

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A, "GRCh38")
            _link_artifact(conn, ANALYSIS_A, ARTIFACT)
            _parsed_record(conn, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _allele(conn, ALLELE_1, RECORD, 1, "G", "USABLE")
            _variant(conn, VARIANT_38, "GRCh38")
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO wes_wgs.normalization_link (
                        normalization_link_id, source_allele_id, method_name, method_version,
                        normalization_status
                    ) VALUES (%s, %s, 'not-a-normalizer', '0', 'FAILED')
                    """,
                    (LINK, ALLELE_1),
                )
            with self.assertRaises(psycopg.errors.RaiseException):
                conn.commit()

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A, "GRCh38")
            _link_artifact(conn, ANALYSIS_A, ARTIFACT)
            _parsed_record(conn, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _allele(conn, ALLELE_1, RECORD, 1, "G", "USABLE")
            _allele(conn, ALLELE_2, RECORD, 2, "T", "USABLE")
            _variant(conn, VARIANT_38, "GRCh38")
            _succeeded_link(conn, LINK, ALLELE_1, VARIANT_38, "GRCh38")
            conn.commit()
            second_link = "00000000-0000-4000-8000-000000000586"
            _succeeded_link(conn, second_link, ALLELE_2, VARIANT_38, "GRCh38")
            conn.commit()
            for link_id in (second_link, LINK):
                with self.assertRaisesRegex(
                    psycopg.errors.RaiseException,
                    "a SUCCEEDED normalization link cannot be deleted",
                ):
                    with conn.transaction():
                        with conn.cursor() as cur:
                            cur.execute(
                                "DELETE FROM wes_wgs.normalization_link WHERE normalization_link_id = %s",
                                (link_id,),
                            )
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT COUNT(*) FROM wes_wgs.normalized_variant WHERE normalized_variant_id = %s",
                    (VARIANT_38,),
                )
                remaining = cur.fetchone()[0]
                cur.execute(
                    "SELECT COUNT(*) FROM wes_wgs.normalization_link WHERE normalized_variant_id = %s",
                    (VARIANT_38,),
                )
                links = cur.fetchone()[0]
        self.assertEqual(remaining, 1)
        self.assertEqual(links, 2)

    def test_unparsed_line_is_retained_without_an_allele(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A)
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO wes_wgs.source_record (
                        source_record_id, source_artifact_id, line_number, retention,
                        retained_line, record_state, gt_key_disposition, genotype_state
                    ) VALUES (%s, %s, 9, 'unparsed', 'chr1 200', 'INVALID', 'absent', 'MISSING')
                    """,
                    (RECORD, ARTIFACT),
                )
            with self.assertRaises(psycopg.errors.RaiseException):
                with conn.transaction():
                    _allele(conn, ALLELE_1, RECORD, 1, "G", "USABLE")
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT retained_line FROM wes_wgs.source_record WHERE source_record_id = %s",
                    (RECORD,),
                )
                retained = cur.fetchone()[0]
        self.assertEqual(retained, "chr1 200")

    def test_successful_normalization_requires_declared_build(self):
        import psycopg

        null_artifact = "00000000-0000-4000-8000-0000000005b1"
        match_artifact = "00000000-0000-4000-8000-0000000005b2"
        mismatch_artifact = "00000000-0000-4000-8000-0000000005b3"
        null_record = "00000000-0000-4000-8000-0000000005b4"
        match_record = "00000000-0000-4000-8000-0000000005b5"
        mismatch_record = "00000000-0000-4000-8000-0000000005b6"
        null_allele = "00000000-0000-4000-8000-0000000005b7"
        match_allele = "00000000-0000-4000-8000-0000000005b8"
        mismatch_allele = "00000000-0000-4000-8000-0000000005b9"
        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, null_artifact, "c" * 64, None)
            _artifact(conn, match_artifact, "d" * 64, "GRCh38")
            _artifact(conn, mismatch_artifact, "e" * 64, "GRCh37")
            _parsed_record(conn, null_record, null_artifact, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _parsed_record(conn, match_record, match_artifact, gt_key="single", genotype_state="PRESENT", genotype_text="0/1", line_number=2)
            _parsed_record(conn, mismatch_record, mismatch_artifact, gt_key="single", genotype_state="PRESENT", genotype_text="0/1", line_number=3)
            _allele(conn, null_allele, null_record, 1, "G", "USABLE")
            _allele(conn, match_allele, match_record, 1, "G", "USABLE")
            _allele(conn, mismatch_allele, mismatch_record, 1, "G", "USABLE")
            _variant(conn, VARIANT_38, "GRCh38")
            with self.assertRaisesRegex(
                psycopg.errors.RaiseException,
                "successful normalization requires a declared source build",
            ):
                with conn.transaction():
                    _succeeded_link(conn, LINK, null_allele, VARIANT_38, "GRCh38")
            _succeeded_link(conn, LINK, match_allele, VARIANT_38, "GRCh38")
            conn.commit()
            with self.assertRaisesRegex(
                psycopg.errors.RaiseException,
                "normalization build must match the declared source build",
            ):
                with conn.transaction():
                    _succeeded_link(
                        conn, "00000000-0000-4000-8000-0000000005ba",
                        mismatch_allele, VARIANT_38, "GRCh38", "1",
                    )
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT source_allele_id::text, reference_build, normalization_status
                    FROM wes_wgs.normalization_link
                    WHERE normalization_status IN ('SUCCEEDED', 'SUPERSEDED')
                    """
                )
                stored = cur.fetchall()
        self.assertEqual(stored, [(match_allele, "GRCh38", "SUCCEEDED")])

    def test_succeeded_link_changes_only_by_status_transition(self):
        import psycopg

        locked = "a SUCCEEDED normalization link can only change status to SUPERSEDED"
        other_variant = "00000000-0000-4000-8000-0000000005c1"
        other_link_id = "00000000-0000-4000-8000-0000000005c2"
        replacement = "00000000-0000-4000-8000-0000000005c3"
        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A, "GRCh38")
            _link_artifact(conn, ANALYSIS_A, ARTIFACT)
            _parsed_record(conn, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _allele(conn, ALLELE_1, RECORD, 1, "G", "USABLE")
            _allele(conn, ALLELE_2, RECORD, 2, "T", "USABLE")
            _variant(conn, VARIANT_38, "GRCh38")
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO wes_wgs.normalized_variant (
                        normalized_variant_id, reference_build, contig, position,
                        ref_allele, alt_allele
                    ) VALUES (%s, 'GRCh38', 'chr1', 101, 'A', 'C')
                    """,
                    (other_variant,),
                )
            _succeeded_link(conn, other_link_id, ALLELE_2, other_variant, "GRCh38", "1")
            _succeeded_link(conn, LINK, ALLELE_1, VARIANT_38, "GRCh38", "1")
            _observation(conn, OBS, ANALYSIS_A, ALLELE_1, VARIANT_38, LINK)
            while_current = (
                ("SET source_allele_id = %s", (ALLELE_2,)),
                ("SET normalized_variant_id = %s", (other_variant,)),
                ("SET reference_build = 'GRCh37'", ()),
                ("SET method_name = 'other-method'", ()),
                ("SET method_version = '9'", ()),
                ("SET normalization_link_id = %s", ("00000000-0000-4000-8000-0000000005c4",)),
                ("SET normalization_status = 'SUCCEEDED'", ()),
                (
                    "SET normalization_status = 'FAILED', normalized_variant_id = NULL, reference_build = NULL",
                    (),
                ),
            )
            during_transition = (
                ("SET normalization_status = 'SUPERSEDED', source_allele_id = %s", (ALLELE_2,)),
                ("SET normalization_status = 'SUPERSEDED', normalized_variant_id = %s", (other_variant,)),
                ("SET normalization_status = 'SUPERSEDED', reference_build = 'GRCh37'", ()),
                ("SET normalization_status = 'SUPERSEDED', method_name = 'other-method'", ()),
                ("SET normalization_status = 'SUPERSEDED', method_version = '9'", ()),
                (
                    "SET normalization_status = 'SUPERSEDED', normalization_link_id = %s",
                    ("00000000-0000-4000-8000-0000000005c5",),
                ),
            )
            for statement, values in (*while_current, *during_transition):
                with self.assertRaisesRegex(psycopg.errors.RaiseException, locked):
                    with conn.transaction():
                        with conn.cursor() as cur:
                            cur.execute(
                                f"UPDATE wes_wgs.normalization_link {statement} "
                                "WHERE normalization_link_id = %s",
                                (*values, LINK),
                            )
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE wes_wgs.normalization_link
                    SET normalization_status = 'SUPERSEDED'
                    WHERE normalization_link_id = %s
                    """,
                    (LINK,),
                )
                cur.execute(
                    """
                    INSERT INTO wes_wgs.normalization_link (
                        normalization_link_id, source_allele_id, normalized_variant_id,
                        reference_build, method_name, method_version, normalization_status
                    ) VALUES (%s, %s, %s, 'GRCh38', 'not-a-normalizer', '4', 'SUCCEEDED')
                    """,
                    (replacement, ALLELE_1, VARIANT_38),
                )
                cur.execute(
                    """
                    UPDATE wes_wgs.observation
                    SET normalization_link_id = %s
                    WHERE observation_id = %s
                    """,
                    (replacement, OBS),
                )
            conn.commit()
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT normalization_link_id::text, source_allele_id::text,
                           normalized_variant_id::text, reference_build, method_name,
                           method_version, normalization_status
                    FROM wes_wgs.normalization_link
                    WHERE normalization_link_id = %s
                    """,
                    (LINK,),
                )
                stored = cur.fetchone()
                cur.execute(
                    """
                    SELECT normalization_link_id::text
                    FROM wes_wgs.observation
                    WHERE observation_id = %s
                    """,
                    (OBS,),
                )
                cited = cur.fetchone()[0]
        self.assertEqual(
            stored,
            (LINK, ALLELE_1, VARIANT_38, "GRCh38", "not-a-normalizer", "1", "SUPERSEDED"),
        )
        self.assertEqual(cited, replacement)

    def test_parsed_record_with_alleles_cannot_become_unparsed(self):
        import psycopg

        owned = "unparsed source record cannot own an allele"
        bare_record = "00000000-0000-4000-8000-0000000005d1"
        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A)
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO wes_wgs.source_record (
                        source_record_id, source_artifact_id, line_number, retention,
                        retained_line, record_state, gt_key_disposition, genotype_state
                    ) VALUES (%s, %s, 9, 'unparsed', 'chr1 200', 'INVALID', 'absent', 'MISSING')
                    """,
                    (RECORD, ARTIFACT),
                )
            with self.assertRaisesRegex(psycopg.errors.RaiseException, owned):
                with conn.transaction():
                    _allele(conn, ALLELE_1, RECORD, 1, "G", "USABLE")
            parsed = "00000000-0000-4000-8000-0000000005d2"
            _parsed_record(conn, parsed, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1", line_number=2)
            _allele(conn, ALLELE_1, parsed, 1, "G", "USABLE")
            with self.assertRaisesRegex(psycopg.errors.RaiseException, owned):
                with conn.transaction():
                    _make_unparsed(conn, parsed)
            _parsed_record(
                conn, bare_record, ARTIFACT,
                gt_key="single", genotype_state="PRESENT", genotype_text="0/1", line_number=3,
            )
            _make_unparsed(conn, bare_record)
            conn.commit()
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT retention, chrom FROM wes_wgs.source_record
                    WHERE source_record_id IN (%s, %s)
                    ORDER BY line_number
                    """,
                    (parsed, bare_record),
                )
                rows = cur.fetchall()
        self.assertEqual(rows, [("parsed", "chr1"), ("unparsed", None)])

    def test_successful_history_keeps_allele_usable(self):
        import psycopg

        frozen = "a source allele with successful normalization history must remain USABLE"
        former = "00000000-0000-4000-8000-0000000005e1"
        former_link = "00000000-0000-4000-8000-0000000005e2"
        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A, "GRCh38")
            _link_artifact(conn, ANALYSIS_A, ARTIFACT)
            _parsed_record(conn, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _allele(conn, ALLELE_1, RECORD, 1, "G", "USABLE")
            _allele(conn, ALLELE_2, RECORD, 2, "T", "USABLE")
            _allele(conn, former, RECORD, 3, "C", "USABLE")
            for state in ("UNSUPPORTED", "INVALID", "NOT_ASSESSED", "USABLE"):
                with conn.cursor() as cur:
                    cur.execute(
                        "UPDATE wes_wgs.source_allele SET allele_state = %s WHERE source_allele_id = %s",
                        (state, ALLELE_1),
                    )
                conn.commit()
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO wes_wgs.normalization_link (
                        normalization_link_id, source_allele_id, method_name, method_version,
                        normalization_status
                    ) VALUES (%s, %s, 'not-a-normalizer', '0', 'FAILED')
                    """,
                    ("00000000-0000-4000-8000-0000000005e3", ALLELE_1),
                )
                cur.execute(
                    "UPDATE wes_wgs.source_allele SET allele_state = 'UNSUPPORTED' WHERE source_allele_id = %s",
                    (ALLELE_1,),
                )
            conn.commit()
            _variant(conn, VARIANT_38, "GRCh38")
            _succeeded_link(conn, LINK, ALLELE_2, VARIANT_38, "GRCh38", "1")
            _succeeded_link(conn, former_link, former, VARIANT_38, "GRCh38", "1")
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE wes_wgs.normalization_link
                    SET normalization_status = 'SUPERSEDED'
                    WHERE normalization_link_id = %s
                    """,
                    (former_link,),
                )
            conn.commit()
            for allele_id in (ALLELE_2, former):
                for state in ("UNSUPPORTED", "INVALID", "NOT_ASSESSED"):
                    with self.assertRaisesRegex(psycopg.errors.RaiseException, frozen):
                        with conn.transaction():
                            with conn.cursor() as cur:
                                cur.execute(
                                    """
                                    UPDATE wes_wgs.source_allele
                                    SET allele_state = %s
                                    WHERE source_allele_id = %s
                                    """,
                                    (state, allele_id),
                                )
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT source_allele_id::text, allele_state
                    FROM wes_wgs.source_allele
                    ORDER BY alt_index
                    """
                )
                states = cur.fetchall()
                cur.execute(
                    """
                    SELECT normalization_link_id::text, normalization_status
                    FROM wes_wgs.normalization_link
                    WHERE normalization_status IN ('SUCCEEDED', 'SUPERSEDED')
                    ORDER BY normalization_status
                    """
                )
                links = cur.fetchall()
                cur.execute(
                    "SELECT COUNT(*) FROM wes_wgs.normalized_variant WHERE normalized_variant_id = %s",
                    (VARIANT_38,),
                )
                variants = cur.fetchone()[0]
        self.assertEqual(
            states,
            [(ALLELE_1, "UNSUPPORTED"), (ALLELE_2, "USABLE"), (former, "USABLE")],
        )
        self.assertEqual(links, [(LINK, "SUCCEEDED"), (former_link, "SUPERSEDED")])
        self.assertEqual(variants, 1)

    def test_alt_token_is_one_actual_allele(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A)
            _parsed_record(conn, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            for token in ("", "."):
                with self.assertRaises(psycopg.errors.CheckViolation) as caught:
                    with conn.transaction():
                        _allele(conn, ALLELE_1, RECORD, 1, token, "UNSUPPORTED")
                self.assertEqual(caught.exception.diag.constraint_name, "source_allele_alt_token_present")
            _allele(conn, ALLELE_1, RECORD, 1, "<DEL>", "UNSUPPORTED")
            conn.commit()
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT alt_token, allele_state
                    FROM wes_wgs.source_allele
                    WHERE source_allele_id = %s
                    """,
                    (ALLELE_1,),
                )
                stored = cur.fetchone()
        self.assertEqual(stored, ("<DEL>", "UNSUPPORTED"))

    def test_succeeded_link_cannot_be_deleted(self):
        import psycopg

        refused = "a SUCCEEDED normalization link cannot be deleted"
        replacement = "00000000-0000-4000-8000-000000000601"
        failed = "00000000-0000-4000-8000-000000000602"
        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A, "GRCh38")
            _link_artifact(conn, ANALYSIS_A, ARTIFACT)
            _parsed_record(conn, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _allele(conn, ALLELE_1, RECORD, 1, "G", "USABLE")
            _variant(conn, VARIANT_38, "GRCh38")
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO wes_wgs.normalization_link (
                        normalization_link_id, source_allele_id, method_name, method_version,
                        normalization_status
                    ) VALUES (%s, %s, 'not-a-normalizer', '0', 'FAILED')
                    """,
                    (failed, ALLELE_1),
                )
            _succeeded_link(conn, LINK, ALLELE_1, VARIANT_38, "GRCh38", "1")
            _observation(conn, OBS, ANALYSIS_A, ALLELE_1, VARIANT_38, LINK)
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM wes_wgs.normalization_link WHERE normalization_link_id = %s",
                    (failed,),
                )
            with self.assertRaisesRegex(psycopg.errors.RaiseException, refused):
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            "DELETE FROM wes_wgs.normalization_link WHERE normalization_link_id = %s",
                            (LINK,),
                        )
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT normalization_link_id::text, source_allele_id::text,
                           normalized_variant_id::text, reference_build, method_name,
                           method_version, normalization_status
                    FROM wes_wgs.normalization_link
                    WHERE normalization_link_id = %s
                    """,
                    (LINK,),
                )
                before = cur.fetchone()
                cur.execute(
                    """
                    UPDATE wes_wgs.normalization_link
                    SET normalization_status = 'SUPERSEDED'
                    WHERE normalization_link_id = %s
                    """,
                    (LINK,),
                )
                cur.execute(
                    """
                    INSERT INTO wes_wgs.normalization_link (
                        normalization_link_id, source_allele_id, normalized_variant_id,
                        reference_build, method_name, method_version, normalization_status
                    ) VALUES (%s, %s, %s, 'GRCh38', 'not-a-normalizer', '2', 'SUCCEEDED')
                    """,
                    (replacement, ALLELE_1, VARIANT_38),
                )
                cur.execute(
                    """
                    UPDATE wes_wgs.observation
                    SET normalization_link_id = %s
                    WHERE observation_id = %s
                    """,
                    (replacement, OBS),
                )
            conn.commit()
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT normalization_link_id::text, source_allele_id::text,
                           normalized_variant_id::text, reference_build, method_name,
                           method_version, normalization_status
                    FROM wes_wgs.normalization_link
                    WHERE normalization_link_id = %s
                    """,
                    (LINK,),
                )
                after = cur.fetchone()
                cur.execute(
                    "SELECT normalization_link_id::text FROM wes_wgs.observation WHERE observation_id = %s",
                    (OBS,),
                )
                cited = cur.fetchone()[0]
                cur.execute(
                    "SELECT COUNT(*) FROM wes_wgs.normalization_link WHERE normalization_link_id = %s",
                    (failed,),
                )
                failed_left = cur.fetchone()[0]
        self.assertEqual(
            before,
            (LINK, ALLELE_1, VARIANT_38, "GRCh38", "not-a-normalizer", "1", "SUCCEEDED"),
        )
        self.assertEqual(
            after,
            (LINK, ALLELE_1, VARIANT_38, "GRCh38", "not-a-normalizer", "1", "SUPERSEDED"),
        )
        self.assertEqual(cited, replacement)
        self.assertEqual(failed_left, 0)

    def test_successful_allele_identity_is_frozen(self):
        import psycopg

        frozen = "a source allele with successful normalization history cannot change its identity"
        other_record = "00000000-0000-4000-8000-000000000611"
        former = "00000000-0000-4000-8000-000000000612"
        former_link = "00000000-0000-4000-8000-000000000613"
        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A, "GRCh38")
            _parsed_record(conn, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _parsed_record(
                conn, other_record, ARTIFACT,
                gt_key="single", genotype_state="PRESENT", genotype_text="0/1", line_number=2,
            )
            _allele(conn, ALLELE_1, RECORD, 1, "G", "USABLE")
            _allele(conn, ALLELE_2, RECORD, 2, "T", "USABLE")
            _allele(conn, former, RECORD, 3, "C", "USABLE")
            _variant(conn, VARIANT_38, "GRCh38")
            _succeeded_link(conn, LINK, ALLELE_2, VARIANT_38, "GRCh38", "1")
            _succeeded_link(conn, former_link, former, VARIANT_38, "GRCh38", "1")
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE wes_wgs.normalization_link
                    SET normalization_status = 'SUPERSEDED'
                    WHERE normalization_link_id = %s
                    """,
                    (former_link,),
                )
                cur.execute(
                    """
                    INSERT INTO wes_wgs.normalization_link (
                        normalization_link_id, source_allele_id, method_name, method_version,
                        normalization_status
                    ) VALUES (%s, %s, 'not-a-normalizer', '0', 'FAILED')
                    """,
                    ("00000000-0000-4000-8000-000000000614", ALLELE_1),
                )
            conn.commit()
            for allele_id in (ALLELE_2, former):
                attempts = (
                    ("SET source_record_id = %s", (other_record,)),
                    ("SET alt_index = %s", (9 if allele_id == ALLELE_2 else 8,)),
                    ("SET alt_token = %s", ("AAA" if allele_id == ALLELE_2 else "TTT",)),
                )
                for statement, values in attempts:
                    with self.assertRaisesRegex(psycopg.errors.RaiseException, frozen):
                        with conn.transaction():
                            with conn.cursor() as cur:
                                cur.execute(
                                    f"UPDATE wes_wgs.source_allele {statement} WHERE source_allele_id = %s",
                                    (*values, allele_id),
                                )
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE wes_wgs.source_allele
                    SET source_record_id = %s, alt_index = 4, alt_token = 'AAA', allele_state = 'INVALID'
                    WHERE source_allele_id = %s
                    """,
                    (other_record, ALLELE_1),
                )
                cur.execute(
                    """
                    SELECT source_allele_id::text, source_record_id::text, alt_index, alt_token, allele_state
                    FROM wes_wgs.source_allele
                    ORDER BY alt_index
                    """
                )
                stored = cur.fetchall()
        self.assertEqual(
            stored,
            [
                (ALLELE_2, RECORD, 2, "T", "USABLE"),
                (former, RECORD, 3, "C", "USABLE"),
                (ALLELE_1, other_record, 4, "AAA", "INVALID"),
            ],
        )

    def test_source_record_content_is_frozen_while_alleles_exist(self):
        import psycopg

        frozen = "a source record with alleles cannot change its retained content"
        other_artifact = "00000000-0000-4000-8000-000000000621"
        bare = "00000000-0000-4000-8000-000000000622"
        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A, "GRCh38")
            _artifact(conn, other_artifact, SHA_B, "GRCh38")
            _parsed_record(conn, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _parsed_record(
                conn, bare, ARTIFACT,
                gt_key="single", genotype_state="PRESENT", genotype_text="0/1", line_number=2,
            )
            _allele(conn, ALLELE_1, RECORD, 1, "G", "USABLE")
            attempts = (
                ("SET source_artifact_id = %s", (other_artifact,)),
                ("SET line_number = 20", ()),
                ("SET retained_line = 'changed'", ()),
                ("SET chrom = 'chr2'", ()),
                ("SET pos_text = '200'", ()),
                ("SET id_text = 'rs1'", ()),
                ("SET ref_text = 'C'", ()),
                ("SET alt_text = 'T'", ()),
                ("SET qual_text = '10'", ()),
                ("SET filter_text = 'q10'", ()),
                ("SET info_text = 'DP=1'", ()),
                ("SET format_text = 'GT:DP'", ()),
                ("SET sample_text = '0/1:10'", ()),
                ("SET genotype_text = '1/1'", ()),
            )
            for statement, values in attempts:
                with self.assertRaisesRegex(psycopg.errors.RaiseException, frozen):
                    with conn.transaction():
                        with conn.cursor() as cur:
                            cur.execute(
                                f"UPDATE wes_wgs.source_record {statement} WHERE source_record_id = %s",
                                (*values, RECORD),
                            )
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE wes_wgs.source_record
                    SET record_state = 'INVALID', genotype_state = 'INVALID'
                    WHERE source_record_id = %s
                    """,
                    (RECORD,),
                )
                cur.execute(
                    "UPDATE wes_wgs.source_record SET chrom = 'chr2' WHERE source_record_id = %s",
                    (bare,),
                )
                cur.execute(
                    """
                    SELECT source_record_id::text, source_artifact_id::text, line_number, retained_line,
                           chrom, pos_text, ref_text, alt_text, genotype_text, record_state, genotype_state
                    FROM wes_wgs.source_record
                    ORDER BY line_number
                    """
                )
                stored = cur.fetchall()
        self.assertEqual(
            stored,
            [
                (RECORD, ARTIFACT, 1, "chr1 100 . A G", "chr1", "100", "A", "G", "0/1", "INVALID", "INVALID"),
                (bare, ARTIFACT, 2, "chr1 100 . A G", "chr2", "100", "A", "G", "0/1", "USABLE", "PRESENT"),
            ],
        )

    def test_normalized_variant_identity_is_immutable(self):
        import psycopg

        frozen = "normalized_variant is immutable"
        other = "00000000-0000-4000-8000-000000000631"
        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A, "GRCh38")
            _parsed_record(conn, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _allele(conn, ALLELE_1, RECORD, 1, "G", "USABLE")
            _allele(conn, ALLELE_2, RECORD, 2, "T", "USABLE")
            _variant(conn, VARIANT_38, "GRCh38")
            with self.assertRaisesRegex(psycopg.errors.RaiseException, frozen):
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            "UPDATE wes_wgs.normalized_variant SET contig = 'chr2' WHERE normalized_variant_id = %s",
                            (VARIANT_38,),
                        )
            _succeeded_link(conn, LINK, ALLELE_1, VARIANT_38, "GRCh38", "1")
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO wes_wgs.normalized_variant (
                        normalized_variant_id, reference_build, contig, position, ref_allele, alt_allele
                    ) VALUES (%s, 'GRCh38', 'chr1', 101, 'A', 'C')
                    """,
                    (other,),
                )
            _succeeded_link(conn, "00000000-0000-4000-8000-000000000632", ALLELE_2, other, "GRCh38", "1")
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE wes_wgs.normalization_link
                    SET normalization_status = 'SUPERSEDED'
                    WHERE normalized_variant_id = %s
                    """,
                    (other,),
                )
            conn.commit()
            attempts = (
                (VARIANT_38, "SET reference_build = 'GRCh37'"),
                (VARIANT_38, "SET contig = 'chr2'"),
                (VARIANT_38, "SET position = 101"),
                (VARIANT_38, "SET ref_allele = 'C'"),
                (VARIANT_38, "SET alt_allele = 'T'"),
                (VARIANT_38, "SET normalized_variant_id = '00000000-0000-4000-8000-000000000633'"),
                (other, "SET contig = 'chr3'"),
            )
            for variant_id, statement in attempts:
                with self.assertRaisesRegex(psycopg.errors.RaiseException, frozen):
                    with conn.transaction():
                        with conn.cursor() as cur:
                            cur.execute(
                                f"UPDATE wes_wgs.normalized_variant {statement} "
                                "WHERE normalized_variant_id = %s",
                                (variant_id,),
                            )
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT reference_build, contig, position, ref_allele, alt_allele
                    FROM wes_wgs.normalized_variant
                    WHERE normalized_variant_id = %s
                    """,
                    (VARIANT_38,),
                )
                current = cur.fetchone()
                cur.execute(
                    """
                    SELECT reference_build, contig, position, ref_allele, alt_allele
                    FROM wes_wgs.normalized_variant
                    WHERE normalized_variant_id = %s
                    """,
                    (other,),
                )
                historical = cur.fetchone()
        self.assertEqual(current, ("GRCh38", "chr1", 100, "A", "G"))
        self.assertEqual(historical, ("GRCh38", "chr1", 101, "A", "C"))

    def test_observation_keeps_its_analysis_source(self):
        import psycopg

        refused = "analysis_source cannot be changed or deleted while an observation uses it"
        content = "a source record with alleles cannot change its retained content"
        other_artifact = "00000000-0000-4000-8000-000000000641"
        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A, "GRCh38")
            _artifact(conn, other_artifact, SHA_B, "GRCh38")
            _link_artifact(conn, ANALYSIS_A, ARTIFACT)
            _link_artifact(conn, ANALYSIS_B, other_artifact)
            _parsed_record(conn, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _allele(conn, ALLELE_1, RECORD, 1, "G", "USABLE")
            _variant(conn, VARIANT_38, "GRCh38")
            _succeeded_link(conn, LINK, ALLELE_1, VARIANT_38, "GRCh38", "1")
            _observation(conn, OBS, ANALYSIS_A, ALLELE_1, VARIANT_38, LINK)
            with self.assertRaisesRegex(psycopg.errors.RaiseException, refused):
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            "DELETE FROM wes_wgs.analysis_source WHERE analysis_id = %s",
                            (ANALYSIS_A,),
                        )
            with self.assertRaisesRegex(psycopg.errors.RaiseException, refused):
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            UPDATE wes_wgs.analysis_source
                            SET source_artifact_id = %s
                            WHERE analysis_id = %s
                            """,
                            (other_artifact, ANALYSIS_A),
                        )
            with self.assertRaisesRegex(psycopg.errors.RaiseException, content):
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            UPDATE wes_wgs.source_record
                            SET source_artifact_id = %s
                            WHERE source_record_id = %s
                            """,
                            (other_artifact, RECORD),
                        )
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE wes_wgs.analysis_source
                    SET original_filename = 'kept.vcf'
                    WHERE analysis_id = %s
                    """,
                    (ANALYSIS_A,),
                )
                cur.execute(
                    "DELETE FROM wes_wgs.analysis_source WHERE analysis_id = %s",
                    (ANALYSIS_B,),
                )
                cur.execute(
                    """
                    SELECT analysis_id::text, source_allele_id::text, normalized_variant_id::text,
                           normalization_link_id::text
                    FROM wes_wgs.observation
                    WHERE observation_id = %s
                    """,
                    (OBS,),
                )
                observation = cur.fetchone()
                cur.execute(
                    """
                    SELECT source_artifact_id::text, original_filename
                    FROM wes_wgs.analysis_source
                    WHERE analysis_id = %s
                    """,
                    (ANALYSIS_A,),
                )
                linked = cur.fetchone()
                cur.execute(
                    "DELETE FROM wes_wgs.observation WHERE observation_id = %s",
                    (OBS,),
                )
                cur.execute(
                    "DELETE FROM wes_wgs.analysis_source WHERE analysis_id = %s",
                    (ANALYSIS_A,),
                )
                cur.execute(
                    """
                    SELECT normalization_status FROM wes_wgs.normalization_link
                    WHERE normalization_link_id = %s
                    """,
                    (LINK,),
                )
                status = cur.fetchone()[0]
        self.assertEqual(observation, (ANALYSIS_A, ALLELE_1, VARIANT_38, LINK))
        self.assertEqual(linked, (ARTIFACT, "kept.vcf"))
        self.assertEqual(status, "SUCCEEDED")

    def test_source_record_id_cannot_move_while_the_old_record_owns_alleles(self):
        import psycopg

        frozen = "a source record with alleles cannot change its retained content"
        empty = "00000000-0000-4000-8000-000000000651"
        moved = "00000000-0000-4000-8000-000000000652"
        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A, "GRCh38")
            _parsed_record(conn, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _parsed_record(
                conn, empty, ARTIFACT,
                gt_key="single", genotype_state="PRESENT", genotype_text="0/1", line_number=2,
            )
            _allele(conn, ALLELE_1, RECORD, 1, "G", "USABLE")
            with self.assertRaisesRegex(psycopg.errors.RaiseException, frozen):
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            UPDATE wes_wgs.source_record
                            SET source_record_id = %s
                            WHERE source_record_id = %s
                            """,
                            (empty, RECORD),
                        )
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE wes_wgs.source_record
                    SET source_record_id = %s, chrom = 'chr2'
                    WHERE source_record_id = %s
                    """,
                    (moved, empty),
                )
                cur.execute(
                    """
                    SELECT source_record_id::text, retention, chrom, line_number
                    FROM wes_wgs.source_record
                    ORDER BY line_number
                    """
                )
                records = cur.fetchall()
                cur.execute(
                    "SELECT source_record_id::text, alt_token FROM wes_wgs.source_allele"
                )
                alleles = cur.fetchall()
        self.assertEqual(
            records,
            [
                (RECORD, "parsed", "chr1", 1),
                (moved, "parsed", "chr2", 2),
            ],
        )
        self.assertEqual(alleles, [(RECORD, "G")])

    def test_concurrent_record_allele_and_observation_races_keep_a_valid_state(self):
        import psycopg

        other_artifact = "00000000-0000-4000-8000-000000000660"
        records = {
            "unparsed_first": "00000000-0000-4000-8000-000000000661",
            "allele_first": "00000000-0000-4000-8000-000000000662",
            "content": "00000000-0000-4000-8000-000000000663",
            "state_first": "00000000-0000-4000-8000-000000000664",
            "link_first": "00000000-0000-4000-8000-000000000665",
            "token": "00000000-0000-4000-8000-000000000666",
            "delete_source": "00000000-0000-4000-8000-000000000667",
            "observation_first": "00000000-0000-4000-8000-000000000668",
            "retarget": "00000000-0000-4000-8000-000000000669",
        }
        alleles = {
            "unparsed_first": "00000000-0000-4000-8000-000000000671",
            "allele_first": "00000000-0000-4000-8000-000000000672",
            "content": "00000000-0000-4000-8000-000000000673",
            "state_first": "00000000-0000-4000-8000-000000000674",
            "link_first": "00000000-0000-4000-8000-000000000675",
            "token": "00000000-0000-4000-8000-000000000676",
            "delete_source": "00000000-0000-4000-8000-000000000677",
            "observation_first": "00000000-0000-4000-8000-000000000678",
            "retarget": "00000000-0000-4000-8000-000000000679",
        }
        links = {
            "state_first": "00000000-0000-4000-8000-000000000681",
            "link_first": "00000000-0000-4000-8000-000000000682",
            "token": "00000000-0000-4000-8000-000000000683",
            "delete_source": "00000000-0000-4000-8000-000000000684",
            "observation_first": "00000000-0000-4000-8000-000000000685",
            "retarget": "00000000-0000-4000-8000-000000000686",
        }
        analysis_c = "00000000-0000-4000-8000-000000000687"
        analysis_d = "00000000-0000-4000-8000-000000000688"
        observations = {
            "delete_source": "00000000-0000-4000-8000-000000000691",
            "observation_first": "00000000-0000-4000-8000-000000000692",
            "retarget": "00000000-0000-4000-8000-000000000693",
        }
        with psycopg.connect(self.schema_url) as setup:
            upgrade(setup)
            _subject_and_analyses(setup)
            with setup.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO wes_wgs.analysis (
                        analysis_id, subject_id, contract_version, germline_assertion
                    ) VALUES (%s, %s, '1.8', 'true'), (%s, %s, '1.8', 'true')
                    """,
                    (analysis_c, SUBJECT, analysis_d, SUBJECT),
                )
                cur.execute("SHOW transaction_isolation")
                isolation = cur.fetchone()[0]
            _artifact(setup, ARTIFACT, SHA_A, "GRCh38")
            _artifact(setup, other_artifact, SHA_B, "GRCh38")
            for line_number, record_id in enumerate(records.values(), start=1):
                _parsed_record(
                    setup, record_id, ARTIFACT,
                    gt_key="single", genotype_state="PRESENT", genotype_text="0/1",
                    line_number=line_number,
                )
            for name in ("state_first", "link_first", "token", "delete_source", "observation_first", "retarget"):
                _allele(setup, alleles[name], records[name], 1, "G", "USABLE")
            _variant(setup, VARIANT_38, "GRCh38")
            _link_artifact(setup, ANALYSIS_A, ARTIFACT)
            _link_artifact(setup, ANALYSIS_B, ARTIFACT)
            _link_artifact(setup, analysis_d, ARTIFACT)
            for name in ("delete_source", "observation_first", "retarget"):
                _succeeded_link(setup, links[name], alleles[name], VARIANT_38, "GRCh38", "1")
            setup.commit()
        self.assertEqual(isolation, "read committed")

        owned = "unparsed source record cannot own an allele"
        content = "a source record with alleles cannot change its retained content"
        usable = "only a usable source allele can be normalized"
        stays = "a source allele with successful normalization history must remain USABLE"
        identity = "a source allele with successful normalization history cannot change its identity"
        missing_source = "observation analysis is not linked to the source artifact"
        keeps_source = "analysis_source cannot be changed or deleted while an observation uses it"

        def race(holder_sql, holder_params, peer_sql, peer_params):
            holder = psycopg.connect(self.schema_url)
            try:
                with holder.cursor() as cur:
                    cur.execute(holder_sql, holder_params)
                return _commit_when_peer_blocks(self.schema_url, holder, peer_sql, peer_params)
            finally:
                holder.close()

        def assert_rejected(scenario, holder_sql, holder_params, peer_sql, peer_params, message):
            with self.subTest(scenario):
                error = race(holder_sql, holder_params, peer_sql, peer_params)
                self.assertIsInstance(error, psycopg.errors.RaiseException)
                self.assertIn(message, str(error))

        allele_insert = """
            INSERT INTO wes_wgs.source_allele (
                source_allele_id, source_record_id, alt_index, alt_token, allele_state
            ) VALUES (%s, %s, 1, 'G', 'USABLE')
        """
        success_insert = """
            INSERT INTO wes_wgs.normalization_link (
                normalization_link_id, source_allele_id, normalized_variant_id, reference_build,
                method_name, method_version, normalization_status
            ) VALUES (%s, %s, %s, 'GRCh38', 'not-a-normalizer', '1', 'SUCCEEDED')
        """
        observation_insert = """
            INSERT INTO wes_wgs.observation (
                observation_id, analysis_id, source_allele_id,
                normalized_variant_id, normalization_link_id
            ) VALUES (%s, %s, %s, %s, %s)
        """
        assert_rejected(
            "unparsed update commits before allele insert",
            _UNPARSED_SQL, (records["unparsed_first"],),
            allele_insert, (alleles["unparsed_first"], records["unparsed_first"]),
            owned,
        )
        assert_rejected(
            "allele insert commits before unparsed update",
            allele_insert, (alleles["allele_first"], records["allele_first"]),
            _UNPARSED_SQL, (records["allele_first"],),
            owned,
        )
        assert_rejected(
            "allele insert commits before retained-content update",
            allele_insert, (alleles["content"], records["content"]),
            "UPDATE wes_wgs.source_record SET chrom = 'chr2' WHERE source_record_id = %s",
            (records["content"],),
            content,
        )
        assert_rejected(
            "invalid allele commits before success link",
            "UPDATE wes_wgs.source_allele SET allele_state = 'INVALID' WHERE source_allele_id = %s",
            (alleles["state_first"],),
            success_insert, (links["state_first"], alleles["state_first"], VARIANT_38),
            usable,
        )
        assert_rejected(
            "success link commits before allele state change",
            success_insert, (links["link_first"], alleles["link_first"], VARIANT_38),
            "UPDATE wes_wgs.source_allele SET allele_state = 'INVALID' WHERE source_allele_id = %s",
            (alleles["link_first"],),
            stays,
        )
        assert_rejected(
            "success link commits before allele token change",
            success_insert, (links["token"], alleles["token"], VARIANT_38),
            "UPDATE wes_wgs.source_allele SET alt_token = 'T' WHERE source_allele_id = %s",
            (alleles["token"],),
            identity,
        )
        assert_rejected(
            "analysis_source delete commits before observation insert",
            "DELETE FROM wes_wgs.analysis_source WHERE analysis_id = %s",
            (ANALYSIS_A,),
            observation_insert,
            (observations["delete_source"], ANALYSIS_A, alleles["delete_source"], VARIANT_38, links["delete_source"]),
            missing_source,
        )
        assert_rejected(
            "observation insert commits before analysis_source delete",
            observation_insert,
            (
                observations["observation_first"], ANALYSIS_B, alleles["observation_first"],
                VARIANT_38, links["observation_first"],
            ),
            "DELETE FROM wes_wgs.analysis_source WHERE analysis_id = %s",
            (ANALYSIS_B,),
            keeps_source,
        )
        assert_rejected(
            "observation insert commits before analysis_source retarget",
            observation_insert,
            (observations["retarget"], analysis_d, alleles["retarget"], VARIANT_38, links["retarget"]),
            """
            UPDATE wes_wgs.analysis_source
            SET source_artifact_id = %s
            WHERE analysis_id = %s
            """,
            (other_artifact, analysis_d),
            keeps_source,
        )

        with psycopg.connect(self.schema_url) as check:
            with check.cursor() as cur:
                cur.execute(
                    """
                    SELECT source_record_id::text, retention, chrom
                    FROM wes_wgs.source_record
                    WHERE source_record_id = ANY(%s)
                    ORDER BY line_number
                    """,
                    (list(records.values()),),
                )
                stored_records = cur.fetchall()
                cur.execute(
                    """
                    SELECT source_allele_id::text, allele_state, alt_token
                    FROM wes_wgs.source_allele
                    ORDER BY source_allele_id
                    """
                )
                stored_alleles = cur.fetchall()
                cur.execute(
                    """
                    SELECT source_allele_id::text, normalization_status
                    FROM wes_wgs.normalization_link
                    ORDER BY source_allele_id
                    """
                )
                stored_links = cur.fetchall()
                cur.execute(
                    """
                    SELECT analysis_id::text, source_artifact_id::text
                    FROM wes_wgs.analysis_source
                    ORDER BY analysis_id
                    """
                )
                stored_sources = cur.fetchall()
                cur.execute(
                    "SELECT analysis_id::text, source_allele_id::text FROM wes_wgs.observation ORDER BY analysis_id"
                )
                stored_observations = cur.fetchall()
        self.assertEqual(
            stored_records,
            [
                (records["unparsed_first"], "unparsed", None),
                (records["allele_first"], "parsed", "chr1"),
                (records["content"], "parsed", "chr1"),
                (records["state_first"], "parsed", "chr1"),
                (records["link_first"], "parsed", "chr1"),
                (records["token"], "parsed", "chr1"),
                (records["delete_source"], "parsed", "chr1"),
                (records["observation_first"], "parsed", "chr1"),
                (records["retarget"], "parsed", "chr1"),
            ],
        )
        self.assertEqual(
            stored_alleles,
            [
                (alleles["allele_first"], "USABLE", "G"),
                (alleles["content"], "USABLE", "G"),
                (alleles["state_first"], "INVALID", "G"),
                (alleles["link_first"], "USABLE", "G"),
                (alleles["token"], "USABLE", "G"),
                (alleles["delete_source"], "USABLE", "G"),
                (alleles["observation_first"], "USABLE", "G"),
                (alleles["retarget"], "USABLE", "G"),
            ],
        )
        self.assertEqual(
            stored_links,
            [
                (alleles["link_first"], "SUCCEEDED"),
                (alleles["token"], "SUCCEEDED"),
                (alleles["delete_source"], "SUCCEEDED"),
                (alleles["observation_first"], "SUCCEEDED"),
                (alleles["retarget"], "SUCCEEDED"),
            ],
        )
        self.assertEqual(
            stored_sources,
            [
                (ANALYSIS_B, ARTIFACT),
                (analysis_d, ARTIFACT),
            ],
        )
        self.assertEqual(
            stored_observations,
            [
                (ANALYSIS_B, alleles["observation_first"]),
                (analysis_d, alleles["retarget"]),
            ],
        )

    def test_allele_parent_move_deadlocks_against_a_held_destination_record(self):
        import psycopg

        dest = "00000000-0000-4000-8000-000000000701"
        with psycopg.connect(self.schema_url) as setup:
            upgrade(setup)
            _subject_and_analyses(setup)
            _artifact(setup, ARTIFACT, SHA_A, "GRCh38")
            _parsed_record(setup, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _parsed_record(
                setup, dest, ARTIFACT,
                gt_key="single", genotype_state="PRESENT", genotype_text="0/1", line_number=2,
            )
            _allele(setup, ALLELE_1, RECORD, 1, "G", "USABLE")
            setup.commit()

        locker = psycopg.connect(self.schema_url)
        monitor = psycopg.connect(self.schema_url, autocommit=True)
        started = queue.Queue()
        mover_outcome = {}

        def move_allele():
            conn = psycopg.connect(self.schema_url)
            try:
                with conn.cursor() as cur:
                    cur.execute("SELECT pg_backend_pid()")
                    started.put(cur.fetchone()[0])
                    cur.execute(
                        """
                        UPDATE wes_wgs.source_allele
                        SET source_record_id = %s
                        WHERE source_allele_id = %s
                        """,
                        (dest, ALLELE_1),
                    )
                conn.commit()
                mover_outcome["status"] = "committed"
            except psycopg.errors.DeadlockDetected as exc:
                mover_outcome["status"] = "deadlock"
                mover_outcome["sqlstate"] = exc.sqlstate
                conn.rollback()
            except Exception as exc:
                mover_outcome["status"] = "error"
                mover_outcome["error"] = exc
                conn.rollback()
            finally:
                conn.close()

        thread = threading.Thread(target=move_allele)
        mover_pid = None
        locker_status = None
        locker_sqlstate = None
        try:
            with locker.cursor() as cur:
                cur.execute("SELECT pg_backend_pid()")
                locker_pid = cur.fetchone()[0]
                cur.execute(
                    """
                    SELECT source_record_id
                    FROM wes_wgs.source_record
                    WHERE source_record_id = %s
                    FOR UPDATE
                    """,
                    (dest,),
                )
            thread.start()
            mover_pid = started.get(timeout=10)
            _wait_until_blocked_by(monitor, mover_pid, locker_pid)
            try:
                with locker.cursor() as cur:
                    cur.execute(
                        """
                        UPDATE wes_wgs.source_allele
                        SET allele_state = 'UNSUPPORTED'
                        WHERE source_allele_id = %s
                        """,
                        (ALLELE_1,),
                    )
                locker.commit()
                locker_status = "committed"
            except psycopg.errors.DeadlockDetected as exc:
                locker_status = "deadlock"
                locker_sqlstate = exc.sqlstate
                locker.rollback()
        finally:
            if locker_status is None and thread.is_alive() and mover_pid is not None:
                monitor.execute("SELECT pg_cancel_backend(%s)", (mover_pid,))
                locker.rollback()
            thread.join(timeout=20)
            locker.close()
            monitor.close()
        self.assertFalse(thread.is_alive())
        self.assertEqual(
            sorted([mover_outcome.get("status"), locker_status]),
            ["committed", "deadlock"],
        )
        self.assertEqual(locker_sqlstate or mover_outcome.get("sqlstate"), "40P01")
        self.assertNotIn("error", mover_outcome)

        with psycopg.connect(self.schema_url) as check:
            with check.cursor() as cur:
                cur.execute(
                    """
                    SELECT allele.source_record_id::text, allele.allele_state, allele.alt_token,
                           record.source_artifact_id::text, record.retention, record.chrom
                    FROM wes_wgs.source_allele AS allele
                    JOIN wes_wgs.source_record AS record
                      ON record.source_record_id = allele.source_record_id
                    """
                )
                stored = cur.fetchall()
                cur.execute("SELECT COUNT(*) FROM wes_wgs.source_allele")
                allele_count = cur.fetchone()[0]
                cur.execute(
                    """
                    SELECT source_record_id::text, source_artifact_id::text, retention, chrom
                    FROM wes_wgs.source_record
                    ORDER BY line_number
                    """
                )
                records = cur.fetchall()
        self.assertEqual(allele_count, 1)
        self.assertEqual(
            records,
            [
                (RECORD, ARTIFACT, "parsed", "chr1"),
                (dest, ARTIFACT, "parsed", "chr1"),
            ],
        )
        if mover_outcome["status"] == "committed":
            self.assertEqual(stored, [(dest, "USABLE", "G", ARTIFACT, "parsed", "chr1")])
        else:
            self.assertEqual(stored, [(RECORD, "UNSUPPORTED", "G", ARTIFACT, "parsed", "chr1")])

    def test_concurrent_source_artifact_update_is_rejected_while_descendants_are_locked(self):
        import psycopg

        refused = "source_artifact is immutable"
        with psycopg.connect(self.schema_url) as setup:
            upgrade(setup)
            _subject_and_analyses(setup)
            _artifact(setup, ARTIFACT, SHA_A, "GRCh38")
            _parsed_record(setup, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _allele(setup, ALLELE_1, RECORD, 1, "G", "USABLE")
            setup.commit()

        holder = psycopg.connect(self.schema_url)
        monitor = psycopg.connect(self.schema_url, autocommit=True)
        try:
            with holder.cursor() as cur:
                cur.execute("SELECT pg_backend_pid()")
                holder_pid = cur.fetchone()[0]
                cur.execute(
                    """
                    SELECT source_record_id FROM wes_wgs.source_record
                    WHERE source_record_id = %s
                    FOR UPDATE
                    """,
                    (RECORD,),
                )
                cur.execute(
                    """
                    SELECT source_allele_id FROM wes_wgs.source_allele
                    WHERE source_allele_id = %s
                    FOR UPDATE
                    """,
                    (ALLELE_1,),
                )
            with monitor.cursor() as cur:
                cur.execute(
                    """
                    SELECT locktype, mode, granted,
                           CASE
                               WHEN relation IS NULL THEN NULL
                               ELSE relation::regclass::text
                           END
                    FROM pg_locks
                    WHERE pid = %s
                    """,
                    (holder_pid,),
                )
                locks = cur.fetchall()
            locked_relations = {
                relation
                for locktype, mode, granted, relation in locks
                if granted and locktype == "relation" and mode == "RowShareLock"
            }
            self.assertTrue(
                {"wes_wgs.source_record", "wes_wgs.source_allele"} <= locked_relations,
                f"backend locks were {locks}",
            )
            with monitor.cursor() as cur:
                cur.execute(
                    "SELECT state FROM pg_stat_activity WHERE pid = %s",
                    (holder_pid,),
                )
                self.assertEqual(cur.fetchone()[0], "idle in transaction")
            peer = psycopg.connect(self.schema_url)
            try:
                with peer.cursor() as cur:
                    cur.execute("SET statement_timeout = '3s'")
                    with self.assertRaisesRegex(psycopg.errors.RaiseException, refused):
                        cur.execute(
                            """
                            UPDATE wes_wgs.source_artifact
                            SET content_sha256 = %s
                            WHERE source_artifact_id = %s
                            """,
                            (SHA_B, ARTIFACT),
                        )
                peer.rollback()
            finally:
                peer.close()
        finally:
            holder.rollback()
            holder.close()
            monitor.close()

        with psycopg.connect(self.schema_url) as check:
            with check.cursor() as cur:
                cur.execute(
                    """
                    SELECT artifact.content_sha256, record.source_artifact_id::text,
                           allele.source_record_id::text
                    FROM wes_wgs.source_artifact AS artifact
                    JOIN wes_wgs.source_record AS record
                      ON record.source_artifact_id = artifact.source_artifact_id
                    JOIN wes_wgs.source_allele AS allele
                      ON allele.source_record_id = record.source_record_id
                    """
                )
                stored = cur.fetchall()
        self.assertEqual(stored, [(SHA_A, ARTIFACT, RECORD)])

    def test_concurrent_successful_allele_cannot_move_to_a_locked_record(self):
        import psycopg

        refused = "a source allele with successful normalization history cannot change its identity"
        dest = "00000000-0000-4000-8000-000000000711"
        with psycopg.connect(self.schema_url) as setup:
            upgrade(setup)
            _subject_and_analyses(setup)
            _artifact(setup, ARTIFACT, SHA_A, "GRCh38")
            _parsed_record(setup, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _parsed_record(
                setup, dest, ARTIFACT,
                gt_key="single", genotype_state="PRESENT", genotype_text="0/1", line_number=2,
            )
            _allele(setup, ALLELE_1, RECORD, 1, "G", "USABLE")
            _variant(setup, VARIANT_38, "GRCh38")
            _succeeded_link(setup, LINK, ALLELE_1, VARIANT_38, "GRCh38", "1")
            setup.commit()

        holder = psycopg.connect(self.schema_url)
        try:
            with holder.cursor() as cur:
                cur.execute(
                    """
                    SELECT source_record_id FROM wes_wgs.source_record
                    WHERE source_record_id = %s
                    FOR UPDATE
                    """,
                    (dest,),
                )
            error = _commit_when_peer_blocks(
                self.schema_url,
                holder,
                """
                UPDATE wes_wgs.source_allele
                SET source_record_id = %s
                WHERE source_allele_id = %s
                """,
                (dest, ALLELE_1),
            )
        finally:
            holder.close()
        self.assertIsInstance(error, psycopg.errors.RaiseException)
        self.assertIn(refused, str(error))

        with psycopg.connect(self.schema_url) as check:
            with check.cursor() as cur:
                cur.execute(
                    """
                    SELECT allele.source_record_id::text, allele.allele_state,
                           link.normalization_status,
                           (SELECT COUNT(*) FROM wes_wgs.source_allele WHERE source_record_id = %s)
                    FROM wes_wgs.source_allele AS allele
                    JOIN wes_wgs.normalization_link AS link
                      ON link.source_allele_id = allele.source_allele_id
                    """,
                    (dest,),
                )
                stored = cur.fetchone()
        self.assertEqual(stored, (RECORD, "USABLE", "SUCCEEDED", 0))

    def test_concurrent_record_artifact_change_is_rejected_while_allele_is_locked(self):
        import psycopg

        refused = "a source record with alleles cannot change its retained content"
        other = "00000000-0000-4000-8000-000000000721"
        with psycopg.connect(self.schema_url) as setup:
            upgrade(setup)
            _subject_and_analyses(setup)
            _artifact(setup, ARTIFACT, SHA_A, "GRCh38")
            _artifact(setup, other, SHA_B, "GRCh38")
            _parsed_record(setup, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _allele(setup, ALLELE_1, RECORD, 1, "G", "USABLE")
            setup.commit()

        holder = psycopg.connect(self.schema_url)
        try:
            with holder.cursor() as cur:
                cur.execute(
                    """
                    SELECT source_allele_id FROM wes_wgs.source_allele
                    WHERE source_allele_id = %s
                    FOR UPDATE
                    """,
                    (ALLELE_1,),
                )
            error = _commit_when_peer_blocks(
                self.schema_url,
                holder,
                """
                UPDATE wes_wgs.source_record
                SET source_artifact_id = %s
                WHERE source_record_id = %s
                """,
                (other, RECORD),
            )
        finally:
            holder.close()
        self.assertIsInstance(error, psycopg.errors.RaiseException)
        self.assertIn(refused, str(error))

        with psycopg.connect(self.schema_url) as check:
            with check.cursor() as cur:
                cur.execute(
                    """
                    SELECT record.source_artifact_id::text, allele.source_record_id::text,
                           (SELECT COUNT(*) FROM wes_wgs.source_record WHERE source_artifact_id = %s)
                    FROM wes_wgs.source_record AS record
                    JOIN wes_wgs.source_allele AS allele
                      ON allele.source_record_id = record.source_record_id
                    """,
                    (other,),
                )
                stored = cur.fetchone()
        self.assertEqual(stored, (ARTIFACT, RECORD, 0))

    def test_concurrent_observation_cannot_return_to_a_superseded_link(self):
        import psycopg

        refused = "observation provenance does not match the normalization link"
        replacement = "00000000-0000-4000-8000-000000000731"
        with psycopg.connect(self.schema_url) as setup:
            upgrade(setup)
            _subject_and_analyses(setup)
            _artifact(setup, ARTIFACT, SHA_A, "GRCh38")
            _link_artifact(setup, ANALYSIS_A, ARTIFACT)
            _parsed_record(setup, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _allele(setup, ALLELE_1, RECORD, 1, "G", "USABLE")
            _variant(setup, VARIANT_38, "GRCh38")
            _succeeded_link(setup, LINK, ALLELE_1, VARIANT_38, "GRCh38", "1")
            _observation(setup, OBS, ANALYSIS_A, ALLELE_1, VARIANT_38, LINK)
            setup.commit()

        holder = psycopg.connect(self.schema_url)
        try:
            with holder.cursor() as cur:
                cur.execute(
                    """
                    UPDATE wes_wgs.normalization_link
                    SET normalization_status = 'SUPERSEDED'
                    WHERE normalization_link_id = %s
                    """,
                    (LINK,),
                )
                cur.execute(
                    """
                    INSERT INTO wes_wgs.normalization_link (
                        normalization_link_id, source_allele_id, normalized_variant_id,
                        reference_build, method_name, method_version, normalization_status
                    ) VALUES (%s, %s, %s, 'GRCh38', 'not-a-normalizer', '2', 'SUCCEEDED')
                    """,
                    (replacement, ALLELE_1, VARIANT_38),
                )
                cur.execute(
                    """
                    UPDATE wes_wgs.observation
                    SET normalization_link_id = %s
                    WHERE observation_id = %s
                    """,
                    (replacement, OBS),
                )
            error = _commit_when_peer_blocks(
                self.schema_url,
                holder,
                """
                UPDATE wes_wgs.observation
                SET normalization_link_id = %s
                WHERE observation_id = %s
                """,
                (LINK, OBS),
            )
        finally:
            holder.close()
        self.assertIsInstance(error, psycopg.errors.RaiseException)
        self.assertIn(refused, str(error))

        with psycopg.connect(self.schema_url) as check:
            with check.cursor() as cur:
                cur.execute(
                    """
                    SELECT observation.normalization_link_id::text,
                           current_link.normalization_status,
                           allele.source_record_id::text,
                           record.source_artifact_id::text
                    FROM wes_wgs.observation AS observation
                    JOIN wes_wgs.normalization_link AS current_link
                      ON current_link.normalization_link_id = observation.normalization_link_id
                    JOIN wes_wgs.source_allele AS allele
                      ON allele.source_allele_id = observation.source_allele_id
                    JOIN wes_wgs.source_record AS record
                      ON record.source_record_id = allele.source_record_id
                    """
                )
                current = cur.fetchone()
                cur.execute(
                    """
                    SELECT normalization_status FROM wes_wgs.normalization_link
                    WHERE normalization_link_id = %s
                    """,
                    (LINK,),
                )
                previous = cur.fetchone()[0]
                cur.execute("SELECT COUNT(*) FROM wes_wgs.observation")
                observations = cur.fetchone()[0]
        self.assertEqual(current, (replacement, "SUCCEEDED", RECORD, ARTIFACT))
        self.assertEqual(previous, "SUPERSEDED")
        self.assertEqual(observations, 1)

    def test_symbolic_alt_state_is_stored_as_given(self):
        import psycopg

        with psycopg.connect(self.schema_url) as conn:
            upgrade(conn)
            _subject_and_analyses(conn)
            _artifact(conn, ARTIFACT, SHA_A)
            _parsed_record(conn, RECORD, ARTIFACT, gt_key="single", genotype_state="PRESENT", genotype_text="0/1")
            _allele(conn, ALLELE_1, RECORD, 1, "<DEL>", "USABLE")
            _allele(conn, ALLELE_2, RECORD, 2, "<DEL>", "UNSUPPORTED")
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT alt_index, alt_token, allele_state
                    FROM wes_wgs.source_allele
                    ORDER BY alt_index
                    """
                )
                stored = cur.fetchall()
        self.assertEqual(stored, [(1, "<DEL>", "USABLE"), (2, "<DEL>", "UNSUPPORTED")])


_UNPARSED_SQL = """
    UPDATE wes_wgs.source_record
    SET retention = 'unparsed',
        chrom = NULL,
        pos_text = NULL,
        id_text = NULL,
        ref_text = NULL,
        alt_text = NULL,
        qual_text = NULL,
        filter_text = NULL,
        info_text = NULL,
        format_text = NULL,
        sample_text = NULL,
        gt_key_disposition = 'absent',
        genotype_state = 'MISSING',
        genotype_text = NULL,
        record_state = 'INVALID'
    WHERE source_record_id = %s
"""


def _commit_when_peer_blocks(schema_url, holder, peer_sql, peer_params=()):
    """Commit holder only after the peer connection is waiting on a lock.

    The poll interval is not the synchronization point. The peer stays blocked
    until pg_stat_activity reports a lock wait, and only then does holder commit.
    """
    import psycopg

    started = queue.Queue()
    outcome = {}

    def peer():
        conn = psycopg.connect(schema_url)
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT pg_backend_pid()")
                started.put(cur.fetchone()[0])
                cur.execute(peer_sql, peer_params)
            conn.commit()
            outcome["error"] = None
        except Exception as exc:
            outcome["error"] = exc
            conn.rollback()
        finally:
            conn.close()

    thread = threading.Thread(target=peer)
    thread.start()
    try:
        pid = started.get(timeout=10)
    except queue.Empty:
        holder.rollback()
        thread.join(timeout=5)
        raise AssertionError("peer connection did not start")
    monitor = psycopg.connect(schema_url, autocommit=True)
    try:
        deadline = time.monotonic() + 15
        blocked = False
        while time.monotonic() < deadline:
            with monitor.cursor() as cur:
                cur.execute(
                    """
                    SELECT wait_event_type
                    FROM pg_stat_activity
                    WHERE pid = %s
                    """,
                    (pid,),
                )
                row = cur.fetchone()
            if row is not None and row[0] == "Lock":
                blocked = True
                break
            if "error" in outcome:
                break
            time.sleep(0.02)
        if not blocked:
            monitor.execute("SELECT pg_cancel_backend(%s)", (pid,))
            holder.rollback()
            thread.join(timeout=10)
            raise AssertionError(f"peer {pid} did not wait on a lock; outcome={outcome!r}")
        try:
            holder.commit()
        except Exception:
            holder.rollback()
            monitor.execute("SELECT pg_cancel_backend(%s)", (pid,))
            thread.join(timeout=10)
            raise
    finally:
        monitor.close()
    thread.join(timeout=20)
    if thread.is_alive():
        raise AssertionError("peer did not finish after the lock holder committed")
    if "error" not in outcome:
        raise AssertionError("peer produced no outcome")
    return outcome["error"]


def _wait_until_blocked_by(monitor, waiter_pid, holder_pid):
    """Return once waiter_pid is waiting on a lock held by holder_pid.

    The poll interval is only the check cadence. The caller proceeds only
    after pg_blocking_pids names the holder.
    """
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        with monitor.cursor() as cur:
            cur.execute("SELECT pg_blocking_pids(%s)", (waiter_pid,))
            blockers = cur.fetchone()[0] or []
        if holder_pid in blockers:
            return
        time.sleep(0.02)
    raise AssertionError(f"backend {waiter_pid} was not blocked by {holder_pid}")


def _make_unparsed(conn, record_id: str) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE wes_wgs.source_record
            SET retention = 'unparsed',
                chrom = NULL,
                pos_text = NULL,
                id_text = NULL,
                ref_text = NULL,
                alt_text = NULL,
                qual_text = NULL,
                filter_text = NULL,
                info_text = NULL,
                format_text = NULL,
                sample_text = NULL,
                gt_key_disposition = 'absent',
                genotype_state = 'MISSING',
                genotype_text = NULL,
                record_state = 'INVALID'
            WHERE source_record_id = %s
            """,
            (record_id,),
        )


def _replace_database(url: str, database: str) -> str:
    parsed = urlparse(url)
    return urlunparse(parsed._replace(path="/" + database))


def _recreate_database(source_url: str, name: str) -> None:
    import psycopg

    if database_identity(source_url)[1] == "5432":
        raise AssertionError("refusing maintenance connection on port 5432")
    if name == "postgres":
        raise AssertionError("refusing to recreate the database named postgres")
    admin = psycopg.connect(_replace_database(source_url, "postgres"), autocommit=True)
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


def _tables(conn, schema: str) -> set[str]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = %s AND table_type = 'BASE TABLE'
            """,
            (schema,),
        )
        return {row[0] for row in cur.fetchall()}


def _bytea_columns(conn) -> list[str]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT table_name || '.' || column_name
            FROM information_schema.columns
            WHERE table_schema = 'wes_wgs' AND udt_name = 'bytea'
            """
        )
        return [row[0] for row in cur.fetchall()]


def _subject_and_analyses(conn) -> None:
    with conn.cursor() as cur:
        cur.execute("INSERT INTO wes_wgs.subject (subject_id) VALUES (%s)", (SUBJECT,))
        cur.execute(
            """
            INSERT INTO wes_wgs.analysis (
                analysis_id, subject_id, contract_version, germline_assertion
            ) VALUES (%s, %s, '1.8', 'true'), (%s, %s, '1.8', 'true')
            """,
            (ANALYSIS_A, SUBJECT, ANALYSIS_B, SUBJECT),
        )


def _artifact(conn, artifact_id: str, checksum: str, build: str = "GRCh38") -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO wes_wgs.source_artifact (
                source_artifact_id, content_sha256, byte_size, vcf_version,
                declared_build, ingestion_profile_version
            ) VALUES (%s, %s, 100, '4.2', %s, '1.8')
            """,
            (artifact_id, checksum, build),
        )


def _link_artifact(conn, analysis_id: str, artifact_id: str) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO wes_wgs.analysis_source (analysis_id, source_artifact_id, original_filename)
            VALUES (%s, %s, 'sample.vcf')
            """,
            (analysis_id, artifact_id),
        )


def _parsed_record(conn, record_id, artifact_id, *, gt_key, genotype_state, genotype_text, line_number=1):
    sample = None if gt_key == "sites_only" else "0/1"
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO wes_wgs.source_record (
                source_record_id, source_artifact_id, line_number, retention,
                chrom, pos_text, ref_text, alt_text, format_text, sample_text,
                retained_line, record_state, gt_key_disposition, genotype_state, genotype_text
            ) VALUES (
                %s, %s, %s, 'parsed',
                'chr1', '100', 'A', 'G',
                CASE WHEN %s = 'sites_only' THEN NULL ELSE 'GT' END,
                %s,
                'chr1 100 . A G',
                'USABLE', %s, %s, %s
            )
            """,
            (record_id, artifact_id, line_number, gt_key, sample, gt_key, genotype_state, genotype_text),
        )


def _allele(conn, allele_id, record_id, index, token, state) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO wes_wgs.source_allele (
                source_allele_id, source_record_id, alt_index, alt_token, allele_state
            ) VALUES (%s, %s, %s, %s, %s)
            """,
            (allele_id, record_id, index, token, state),
        )


def _variant(conn, variant_id, build) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO wes_wgs.normalized_variant (
                normalized_variant_id, reference_build, contig, position, ref_allele, alt_allele
            ) VALUES (%s, %s, 'chr1', 100, 'A', 'G')
            """,
            (variant_id, build),
        )


def _succeeded_link(conn, link_id, allele_id, variant_id, build, method_version="0") -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO wes_wgs.normalization_link (
                normalization_link_id, source_allele_id, normalized_variant_id, reference_build,
                method_name, method_version, normalization_status
            ) VALUES (%s, %s, %s, %s, 'not-a-normalizer', %s, 'SUCCEEDED')
            """,
            (link_id, allele_id, variant_id, build, method_version),
        )


def _observation(conn, observation_id, analysis_id, allele_id, variant_id, link_id) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO wes_wgs.observation (
                observation_id, analysis_id, source_allele_id,
                normalized_variant_id, normalization_link_id
            ) VALUES (%s, %s, %s, %s, %s)
            """,
            (observation_id, analysis_id, allele_id, variant_id, link_id),
        )


if __name__ == "__main__":
    unittest.main()
