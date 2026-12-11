"""Database settings stay explicit and do not open a connection."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import dbconfig
import tests.postgres_isolation as isolation

KNOWLEDGE = "postgresql://user:secret@localhost:5432/genomiq_knowledge"
TASKS = "postgresql://user:secret@127.0.0.1:5432/genomiq_tasks"
LEGACY = "postgresql://user:legacy-secret@localhost:5432/postgres"


class DatabaseConfigurationTest(unittest.TestCase):
    def setUp(self):
        self.file_patch = patch.object(dbconfig, "_file_entry", return_value=(False, ""))
        self.file_patch.start()
        self.env = patch.dict(os.environ, {}, clear=False)
        self.env.start()
        for name in (
            "GENOMIQ_ENV",
            "KNOWLEDGE_DATABASE_URL",
            "GATEWAY_DATABASE_URL",
            "DATABASE_URL",
            "GENE_DATABASE_PATH",
            "TEST_DATABASE_URL",
            "WES_WGS_DATABASE_URL",
        ):
            os.environ.pop(name, None)

    def tearDown(self):
        self.env.stop()
        self.file_patch.stop()

    def test_production_requires_both_database_settings(self):
        os.environ["GENOMIQ_ENV"] = "production"
        with self.assertRaises(dbconfig.ConfigurationError) as caught:
            dbconfig.validate_database_configuration()
        self.assertIn("KNOWLEDGE_DATABASE_URL", str(caught.exception))

        os.environ["KNOWLEDGE_DATABASE_URL"] = KNOWLEDGE
        with self.assertRaises(dbconfig.ConfigurationError) as caught:
            dbconfig.validate_database_configuration()
        self.assertIn("GATEWAY_DATABASE_URL", str(caught.exception))
        self.assertNotIn("secret", str(caught.exception))

    def test_explicit_settings_are_used_and_masked(self):
        os.environ["GENOMIQ_ENV"] = "production"
        os.environ["KNOWLEDGE_DATABASE_URL"] = KNOWLEDGE
        os.environ["GATEWAY_DATABASE_URL"] = TASKS
        self.assertEqual(dbconfig.knowledge_database_url(), KNOWLEDGE)
        self.assertEqual(dbconfig.knowledge_database_source(), "KNOWLEDGE_DATABASE_URL")
        self.assertEqual(dbconfig.gateway_database_url(), TASKS)
        dbconfig.validate_database_configuration()
        masked = dbconfig.mask_database_url(KNOWLEDGE)
        self.assertNotIn("secret", masked)
        self.assertIn("***", masked)

    def test_production_rejects_the_same_postgresql_database(self):
        os.environ["GENOMIQ_ENV"] = "production"
        os.environ["KNOWLEDGE_DATABASE_URL"] = KNOWLEDGE
        os.environ["GATEWAY_DATABASE_URL"] = (
            "postgresql://other:other-secret@127.0.0.1:5432/genomiq_knowledge"
        )
        with self.assertRaises(dbconfig.ConfigurationError) as caught:
            dbconfig.validate_database_configuration()
        message = str(caught.exception)
        self.assertIn("same PostgreSQL database", message)
        self.assertNotIn("secret", message)
        self.assertNotIn("other-secret", message)

    def test_development_gateway_defaults_to_sqlite(self):
        os.environ["GENOMIQ_ENV"] = "development"
        os.environ["KNOWLEDGE_DATABASE_URL"] = KNOWLEDGE
        self.assertEqual(dbconfig.gateway_database_url(), dbconfig.GATEWAY_SQLITE_DEFAULT)
        self.assertTrue(dbconfig.gateway_database_url().startswith("sqlite"))
        dbconfig.validate_database_configuration()
        with patch("sqlite3.connect", side_effect=AssertionError("sqlite")):
            path = dbconfig.gene_database_path()
        self.assertEqual(path.name, "genes.sqlite")

    def test_gene_database_path_can_be_set_without_opening_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            chosen = Path(tmp) / "genes.sqlite"
            os.environ["GENE_DATABASE_PATH"] = str(chosen)
            with patch("sqlite3.connect", side_effect=AssertionError("sqlite")):
                self.assertEqual(dbconfig.gene_database_path(), chosen)
            self.assertFalse(chosen.exists())

    def test_dedicated_knowledge_setting_ignores_the_legacy_variable(self):
        os.environ["GENOMIQ_ENV"] = "development"
        os.environ["KNOWLEDGE_DATABASE_URL"] = KNOWLEDGE
        os.environ["DATABASE_URL"] = LEGACY
        self.assertEqual(dbconfig.knowledge_database_url(), KNOWLEDGE)
        self.assertEqual(dbconfig.knowledge_database_source(), "KNOWLEDGE_DATABASE_URL")
        self.assertNotEqual(
            dbconfig.database_identity(dbconfig.knowledge_database_url()),
            dbconfig.database_identity(LEGACY),
        )

    def test_production_does_not_fall_back_to_the_legacy_variable(self):
        os.environ["GENOMIQ_ENV"] = "production"
        os.environ["DATABASE_URL"] = LEGACY
        os.environ["GATEWAY_DATABASE_URL"] = TASKS
        self.assertEqual(dbconfig.knowledge_database_url(), "")
        self.assertEqual(dbconfig.knowledge_database_source(), "")
        with self.assertRaises(dbconfig.ConfigurationError) as caught:
            dbconfig.validate_database_configuration()
        self.assertIn("KNOWLEDGE_DATABASE_URL", str(caught.exception))
        self.assertNotIn("legacy-secret", str(caught.exception))

    def test_explicit_empty_knowledge_setting_does_not_fall_back(self):
        os.environ["GENOMIQ_ENV"] = "development"
        os.environ["KNOWLEDGE_DATABASE_URL"] = ""
        os.environ["DATABASE_URL"] = LEGACY
        self.assertEqual(dbconfig.knowledge_database_url(), "")
        self.assertEqual(dbconfig.knowledge_database_source(), "")

    def test_wes_wgs_url_does_not_fall_back_to_the_knowledge_database(self):
        os.environ["DATABASE_URL"] = LEGACY
        os.environ["KNOWLEDGE_DATABASE_URL"] = KNOWLEDGE
        self.assertEqual(dbconfig.wes_wgs_database_url(), "")

    def test_wes_wgs_url_rejects_the_database_named_postgres(self):
        os.environ["GENOMIQ_ENV"] = "production"
        os.environ["KNOWLEDGE_DATABASE_URL"] = KNOWLEDGE
        os.environ["GATEWAY_DATABASE_URL"] = TASKS
        os.environ["WES_WGS_DATABASE_URL"] = (
            "postgresql://user:secret@localhost:5432/postgres"
        )
        with self.assertRaises(dbconfig.ConfigurationError) as caught:
            dbconfig.validate_database_configuration()
        self.assertIn("database named postgres", str(caught.exception))
        self.assertNotIn("secret", str(caught.exception))

    def test_wes_wgs_url_rejects_the_knowledge_database(self):
        os.environ["GENOMIQ_ENV"] = "production"
        os.environ["KNOWLEDGE_DATABASE_URL"] = KNOWLEDGE
        os.environ["GATEWAY_DATABASE_URL"] = TASKS
        os.environ["WES_WGS_DATABASE_URL"] = (
            "postgresql://other:other-secret@127.0.0.1:5432/genomiq_knowledge"
        )
        with self.assertRaises(dbconfig.ConfigurationError) as caught:
            dbconfig.validate_database_configuration()
        self.assertIn("knowledge database", str(caught.exception))
        self.assertNotIn("other-secret", str(caught.exception))

    def test_development_legacy_variable_remains_available(self):
        os.environ["GENOMIQ_ENV"] = "development"
        os.environ["DATABASE_URL"] = LEGACY
        self.assertEqual(dbconfig.knowledge_database_url(), LEGACY)
        self.assertEqual(dbconfig.knowledge_database_source(), "DATABASE_URL")
        dbconfig.validate_database_configuration()

    def test_postgresql_tests_use_only_the_test_setting(self):
        os.environ["KNOWLEDGE_DATABASE_URL"] = KNOWLEDGE
        os.environ["DATABASE_URL"] = LEGACY
        os.environ["GATEWAY_DATABASE_URL"] = TASKS
        with patch.object(isolation, "_env_file_value", return_value=""):
            with patch("psycopg.connect", side_effect=AssertionError("connect")):
                with self.assertRaises(isolation.TestDatabaseNotConfigured) as caught:
                    isolation.connect_test_database()
        self.assertIn("TEST_DATABASE_URL", str(caught.exception))
        self.assertNotIn("secret", str(caught.exception))

    def test_gateway_process_does_not_adopt_the_legacy_url(self):
        with tempfile.TemporaryDirectory() as tmp:
            completed = subprocess.run(
                [sys.executable, "-c", _GATEWAY_SQLITE_CHECK],
                cwd=tmp,
                env=_child_env(GENOMIQ_ENV="development", DATABASE_URL=LEGACY),
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("sqlite-ok", completed.stdout)
        self.assertNotIn("legacy-secret", completed.stdout)
        self.assertNotIn("legacy-secret", completed.stderr)

    def test_gateway_process_rejects_a_shared_production_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            completed = subprocess.run(
                [sys.executable, "-c", _GATEWAY_SHARED_CHECK],
                cwd=tmp,
                env=_child_env(
                    GENOMIQ_ENV="production",
                    KNOWLEDGE_DATABASE_URL=KNOWLEDGE,
                    GATEWAY_DATABASE_URL=(
                        "postgresql://other:other-secret@127.0.0.1:5432/genomiq_knowledge"
                    ),
                ),
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("separated-ok", completed.stdout)
        self.assertNotIn("secret", completed.stdout)
        self.assertNotIn("secret", completed.stderr)


def _child_env(**values: str) -> dict[str, str]:
    env = os.environ.copy()
    for name in (
        "KNOWLEDGE_DATABASE_URL",
        "GATEWAY_DATABASE_URL",
        "DATABASE_URL",
        "GENE_DATABASE_PATH",
        "TEST_DATABASE_URL",
    ):
        env.pop(name, None)
    env.update(values)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(ROOT / "gateway"), str(ROOT / "src"), env.get("PYTHONPATH", "")]
    )
    return env


_GATEWAY_SQLITE_CHECK = r"""
from app.db.session import engine
url = engine.url.render_as_string(hide_password=True)
if not url.startswith("sqlite"):
    raise SystemExit("task store is not sqlite")
if "5432" in url or "legacy-secret" in url:
    raise SystemExit("task store adopted another database")
print("sqlite-ok")
"""

_GATEWAY_SHARED_CHECK = r"""
try:
    import app.db.session  # noqa: F401
except Exception as exc:
    text = str(exc)
    if exc.__class__.__name__ != "ConfigurationError":
        raise SystemExit(exc.__class__.__name__)
    if "secret" in text or "postgresql://" in text:
        raise SystemExit("error revealed a database url")
    if "same PostgreSQL database" not in text:
        raise SystemExit("unexpected configuration error")
    print("separated-ok")
else:
    raise SystemExit("shared database was accepted")
"""


if __name__ == "__main__":
    unittest.main()
