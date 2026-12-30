"""Prove automated tests cannot open the primary PostgreSQL database."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import tests.postgres_isolation as isolation


class ProductionUrlRefusalTest(unittest.TestCase):
    def test_dedicated_application_databases_are_refused(self):
        for key in ("KNOWLEDGE_DATABASE_URL", "GATEWAY_DATABASE_URL", "WES_WGS_DATABASE_URL"):
            with self.subTest(key=key), patch.object(isolation, "_env_file_value", return_value=""), \
                    patch.dict(os.environ, {key: "postgresql://app@localhost:55432/live",
                                            "TEST_DATABASE_URL": "postgresql://test@127.0.0.1:55432/live"},
                               clear=True):
                with self.assertRaises(isolation.ProductionDatabaseRefused):
                    isolation.test_database_url()

    def test_missing_test_url_does_not_fall_back_or_connect(self):
        with patch.object(isolation, "_env_file_value", return_value=""):
            with patch.dict(
                os.environ,
                {"DATABASE_URL": "postgresql://probe@localhost:5432/postgres"},
                clear=False,
            ):
                os.environ.pop("TEST_DATABASE_URL", None)
                os.environ.pop("KB_SNAPSHOT_TEST_DATABASE_URL", None)
                with patch("psycopg.connect", side_effect=AssertionError("connect")):
                    with self.assertRaises(isolation.TestDatabaseNotConfigured) as caught:
                        isolation.connect_test_database()
        self.assertIn("TEST_DATABASE_URL", str(caught.exception))
        self.assertIn("do not read DATABASE_URL", str(caught.exception))

    def test_old_snapshot_variable_is_not_a_fallback(self):
        with patch.object(isolation, "_env_file_value", return_value=""):
            with patch.dict(
                os.environ,
                {
                    "DATABASE_URL": "postgresql://probe@localhost:5432/postgres",
                    "KB_SNAPSHOT_TEST_DATABASE_URL": "postgresql://snapshot@127.0.0.1:55432/genomiq_test",
                },
                clear=False,
            ):
                os.environ.pop("TEST_DATABASE_URL", None)
                with patch("psycopg.connect", side_effect=AssertionError("connect")):
                    with self.assertRaises(isolation.TestDatabaseNotConfigured) as caught:
                        isolation.connect_test_database()
        self.assertIn("KB_SNAPSHOT_TEST_DATABASE_URL is ignored", str(caught.exception))

    def test_loopback_alias_of_database_url_is_refused_before_connect(self):
        production = "postgresql://postgres:secret@localhost:5432/postgres"
        disguised = "postgresql://snapshot:other@127.0.0.1:5432/postgres"
        with patch.object(isolation, "_env_file_value", return_value=""):
            with patch.dict(
                os.environ,
                {"DATABASE_URL": production, "TEST_DATABASE_URL": disguised},
                clear=False,
            ):
                with patch("psycopg.connect", side_effect=AssertionError("connect")):
                    with self.assertRaises(isolation.ProductionDatabaseRefused) as caught:
                        isolation.connect_test_database()
        self.assertIn("loopback:5432/postgres", str(caught.exception))

    def test_configured_production_url_cannot_be_the_test_url(self):
        urls = isolation.production_database_urls()
        if not urls:
            self.skipTest(
                "DATABASE_URL is not set in the environment or .env. "
                "The refusal check runs when a primary URL is configured."
            )
        identity = isolation.database_identity(urls[0])
        with patch.dict(os.environ, {"TEST_DATABASE_URL": urls[0]}, clear=False):
            with patch("psycopg.connect", side_effect=AssertionError("connect")):
                with self.assertRaises(isolation.ProductionDatabaseRefused) as caught:
                    isolation.connect_test_database()
        self.assertIn(f"{identity[0]}:{identity[1]}/{identity[2]}", str(caught.exception))

    def test_different_database_is_accepted_without_connecting(self):
        with patch.dict(
            os.environ,
            {"TEST_DATABASE_URL": "postgresql://snapshot@127.0.0.1:55432/genomiq_test"},
            clear=False,
        ):
            with patch("psycopg.connect", side_effect=AssertionError("connect")):
                url = isolation.test_database_url()
        self.assertEqual(
            isolation.database_identity(url),
            ("loopback", "55432", "genomiq_test"),
        )

    def test_reading_the_production_url_does_not_load_dotenv(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("DATABASE_URL", None)
            with patch("dotenv.load_dotenv", side_effect=AssertionError("load_dotenv")):
                isolation.production_database_urls()
            self.assertNotIn("DATABASE_URL", os.environ)

    def test_integration_modules_do_not_read_the_production_url(self):
        forbidden = (
            "_read_database_url",
            "KB_SNAPSHOT_TEST_DATABASE_URL",
            'os.getenv("DATABASE_URL")',
            "os.getenv('DATABASE_URL')",
            'os.environ.get("DATABASE_URL")',
            "os.environ.get('DATABASE_URL')",
        )
        offenders = []
        for path in sorted((ROOT / "tests").glob("test_*.py")):
            if path.name == "test_postgres_isolation.py":
                continue
            text = path.read_text(encoding="utf-8")
            for token in forbidden:
                if token in text:
                    offenders.append(f"{path.name}: {token}")
        self.assertEqual(offenders, [])


class DedicatedDatabaseConnectionTest(unittest.TestCase):
    def test_connection_reports_the_test_database_identity(self):
        expected = isolation.database_identity(isolation.test_database_url())
        conn = isolation.connect_test_database()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT current_database(), inet_server_port()")
                name, port = cur.fetchone()
        finally:
            conn.close()
        self.assertEqual(str(name).lower(), expected[2])
        self.assertEqual(str(port), expected[1])
