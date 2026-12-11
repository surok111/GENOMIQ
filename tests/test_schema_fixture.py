"""Проверяет, что одноразовая тестовая база не открывает основную."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import tests.postgres_isolation as isolation
from tests.schema_fixture import (
    FIXTURE_DRUG,
    FIXTURE_GENE_ID,
    FIXTURE_GENE_NAME,
    FIXTURE_GROUP_ID,
    FIXTURE_PGX_ID,
    FIXTURE_SECTION_ID,
    initialize_test_database,
)


class SchemaFixtureSourceTest(unittest.TestCase):
    # Читает исходник фикстуры и проверяет, что соединение только тестовое и JSON базы не загружается.
    def test_helper_source_uses_the_test_database_and_does_not_load_json(self):
        text = (ROOT / "tests" / "schema_fixture.py").read_text(encoding="utf-8")
        self.assertIn("from tests.postgres_isolation import connect_test_database", text)
        self.assertIn("connect_test_database()", text)
        self.assertNotIn("_read_" + "database_url", text)
        self.assertNotIn("parsed_knowledge_base_clean.json", text)
        self.assertNotIn("migrate(", text)
        self.assertNotIn("load_dotenv", text)

    # Без TEST_DATABASE_URL фикстура падает до connect и не подставляет DATABASE_URL.
    def test_missing_test_url_fails_before_connect(self):
        with patch.object(isolation, "_env_file_value", return_value=""):
            with patch.dict(
                os.environ,
                {"DATABASE_URL": "postgresql://probe@127.0.0.1:5432/postgres"},
                clear=False,
            ):
                os.environ.pop("TEST_DATABASE_URL", None)
                os.environ.pop("KB_SNAPSHOT_" + "TEST_DATABASE_URL", None)
                with patch("psycopg.connect", side_effect=AssertionError("connect")):
                    with self.assertRaises(isolation.TestDatabaseNotConfigured) as caught:
                        initialize_test_database()
        self.assertIn("TEST_DATABASE_URL", str(caught.exception))
        self.assertIn("do not read DATABASE_URL", str(caught.exception))

    # Если тестовый URL совпадает с основной базой, отказ происходит до открытия соединения.
    def test_production_identity_fails_before_connect(self):
        production = "postgresql://postgres:secret@localhost:5432/postgres"
        with patch.object(isolation, "_env_file_value", return_value=""):
            with patch.dict(
                os.environ,
                {"DATABASE_URL": production, "TEST_DATABASE_URL": production},
                clear=False,
            ):
                with patch("psycopg.connect", side_effect=AssertionError("connect")):
                    with self.assertRaises(isolation.ProductionDatabaseRefused) as caught:
                        initialize_test_database()
        self.assertIn("loopback:5432/postgres", str(caught.exception))


class SchemaFixtureDatabaseTest(unittest.TestCase):
    # Пустая тестовая база получает схему и связанные строки фикстуры, не основную базу.
    def test_empty_database_receives_schema_and_fixture_rows(self):
        sentinel = "postgresql://probe@127.0.0.1:59999/primary_sentinel"
        import psycopg

        real_connect = psycopg.connect

        # Пропускает тестовый connect и запрещает URL основной базы.
        def refuse_primary(url, *args, **kwargs):
            if isolation.database_identity(str(url)) == isolation.database_identity(sentinel):
                raise AssertionError("primary database url was used")
            return real_connect(url, *args, **kwargs)

        with patch.dict(os.environ, {"DATABASE_URL": sentinel}, clear=False):
            with patch("migrate_to_pg.migrate", side_effect=AssertionError("json load")):
                with patch("psycopg.connect", side_effect=refuse_primary):
                    conn = isolation.connect_test_database()
                    conn.execute(
                        """
                        DROP TABLE IF EXISTS
                            kb_current, kb_audit, kb_published_record, kb_snapshot_entity,
                            kb_version, pending_changes, cpic_drug_sync, cpic_recommendation,
                            cpic_guideline, clinvar_staging, kb_pgx, kb_genotypes,
                            kb_recommendations, kb_sections, kb_genes, kb_groups, genes
                        CASCADE
                        """
                    )
                    conn.commit()
                    conn.close()
                    ready = initialize_test_database()
        try:
            with ready.cursor() as cur:
                cur.execute("SELECT current_database(), inet_server_port()")
                database_name, port = cur.fetchone()
                cur.execute("SELECT to_regclass('public.kb_sections')")
                self.assertIsNotNone(cur.fetchone()[0])
                cur.execute("SELECT to_regclass('public.pending_changes')")
                self.assertIsNotNone(cur.fetchone()[0])
                cur.execute("SELECT to_regclass('public.kb_version')")
                self.assertIsNotNone(cur.fetchone()[0])
                cur.execute(
                    """
                    SELECT genes.group_id, sections.gene_id, pgx.section_id, pgx.row_data
                    FROM kb_groups AS groups
                    JOIN kb_genes AS genes ON genes.group_id = groups.id
                    JOIN kb_sections AS sections ON sections.gene_id = genes.id
                    JOIN kb_pgx AS pgx ON pgx.section_id = sections.id
                    WHERE groups.id = %s AND genes.id = %s
                      AND sections.id = %s AND pgx.id = %s
                    """,
                    (FIXTURE_GROUP_ID, FIXTURE_GENE_ID, FIXTURE_SECTION_ID, FIXTURE_PGX_ID),
                )
                group_id, gene_id, section_id, row_data = cur.fetchone()
        finally:
            ready.close()
        self.assertEqual(int(group_id), FIXTURE_GROUP_ID)
        self.assertEqual(int(gene_id), FIXTURE_GENE_ID)
        self.assertEqual(int(section_id), FIXTURE_SECTION_ID)
        self.assertEqual(row_data["drug"], FIXTURE_DRUG)
        self.assertEqual(
            isolation.database_identity(isolation.test_database_url()),
            ("loopback", str(port), str(database_name).lower()),
        )
        self.assertNotEqual(str(port), "5432")
        from cpic_ingest.drugs import load_drug_names

        check = isolation.connect_test_database()
        try:
            self.assertIn(FIXTURE_DRUG, load_drug_names(check))
            with check.cursor() as cur:
                cur.execute("SELECT header FROM kb_genes WHERE id = %s", (FIXTURE_GENE_ID,))
                self.assertEqual(cur.fetchone()[0], FIXTURE_GENE_NAME)
        finally:
            check.close()
