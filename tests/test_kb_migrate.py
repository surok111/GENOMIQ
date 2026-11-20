"""Forward-only knowledge-base migrations on a disposable PostgreSQL database.

The database URL comes from TEST_DATABASE_URL. These tests create
``genomiq_kb_migrate`` on that same disposable server. They refuse port 5432.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlparse, urlunparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from kb_schema.migrate import MigrationError, head_version, list_migrations, status, upgrade
from psycopg.types.json import Json
from tests.postgres_isolation import database_identity, test_database_url

MIGRATE_DATABASE = "genomiq_kb_migrate"
BASELINE = "0001_baseline"
VERSION_ID = "00000000-0000-4000-8000-000000000881"
PENDING_ID = "00000000-0000-4000-8000-000000000882"
AUDIT_ID = "00000000-0000-4000-8000-000000000883"
DIGEST = "a" * 64
GROUP_ID = 880000000881

EXPECTED_TABLES = {
    "kb_groups",
    "kb_genes",
    "kb_sections",
    "kb_genotypes",
    "kb_pgx",
    "kb_recommendations",
    "clinvar_staging",
    "cpic_guideline",
    "cpic_recommendation",
    "cpic_drug_sync",
    "pending_changes",
    "kb_version",
    "kb_current",
    "kb_audit",
    "kb_snapshot_entity",
    "kb_published_record",
    "kb_schema_migration",
}


class MigrationSourceTest(unittest.TestCase):
    def test_packaged_migrations_are_a_baseline_then_one_increment(self):
        versions = [item.version for item in list_migrations()]
        self.assertEqual(versions, [BASELINE, "0002_kb_version_snapshot_index"])
        self.assertEqual(head_version(), versions[-1])

    def test_migration_files_do_not_remove_tables_or_load_the_json_base(self):
        forbidden = ("DROP TABLE", "DROP SCHEMA", "TRUNCATE", "DELETE FROM")
        for path in (ROOT / "src" / "kb_schema").rglob("*"):
            if path.suffix not in {".sql", ".py"}:
                continue
            text = path.read_text(encoding="utf-8").upper()
            for token in forbidden:
                self.assertNotIn(token, text, f"{path.name} contains {token}")
            self.assertNotIn("parsed_knowledge_base", path.read_text(encoding="utf-8"))


class MigrationDatabaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = test_database_url()
        identity = database_identity(source)
        if identity[1] == "5432":
            raise AssertionError("refusing migration tests on port 5432")
        cls.source_url = source
        cls.migrate_url = _replace_database(source, MIGRATE_DATABASE)

    def setUp(self):
        _recreate_database(self.source_url, MIGRATE_DATABASE)

    def test_fresh_database_receives_the_current_schema(self):
        import psycopg

        with psycopg.connect(self.migrate_url) as conn:
            applied = upgrade(conn)
            report = status(conn)
            tables = _tables(conn)
            constraints = _constraint_text(conn)
            indexes = _index_names(conn)
            groups = _count(conn, "kb_groups")
        self.assertEqual(applied, [BASELINE, "0002_kb_version_snapshot_index"])
        self.assertFalse(report["outdated"])
        self.assertEqual(report["current"], head_version())
        self.assertTrue(EXPECTED_TABLES <= tables)
        self.assertIn("FOREIGN KEY (group_id) REFERENCES kb_groups(id)", constraints)
        self.assertIn("UNIQUE (version_number)", constraints)
        self.assertIn("CHECK ((kind = ANY", constraints)
        self.assertIn("pending_changes_open_dedup", indexes)
        self.assertIn("kb_version_snapshot_idx", indexes)
        self.assertEqual(groups, 0)

    def test_upgrade_keeps_rows_written_at_the_previous_version(self):
        import psycopg

        with psycopg.connect(self.migrate_url) as conn:
            first = upgrade(conn, target=BASELINE)
            report = status(conn)
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO kb_groups (id, ord, group_name, interactions)
                    VALUES (%s, 0, 'migrate-upgrade', '[]'::jsonb)
                    """,
                    (GROUP_ID,),
                )
            conn.commit()
            second = upgrade(conn)
            with conn.cursor() as cur:
                cur.execute("SELECT group_name FROM kb_groups WHERE id = %s", (GROUP_ID,))
                name = cur.fetchone()[0]
            indexes = _index_names(conn)
            final = status(conn)
        self.assertEqual(first, [BASELINE])
        self.assertTrue(report["outdated"])
        self.assertEqual(report["pending"], ["0002_kb_version_snapshot_index"])
        self.assertEqual(second, ["0002_kb_version_snapshot_index"])
        self.assertEqual(name, "migrate-upgrade")
        self.assertIn("kb_version_snapshot_idx", indexes)
        self.assertFalse(final["outdated"])

    def test_history_rows_survive_the_next_migration(self):
        import psycopg

        with psycopg.connect(self.migrate_url) as conn:
            upgrade(conn, target=BASELINE)
            _insert_history(conn)
            conn.commit()
            upgrade(conn)
            found = _history(conn)
            groups = _count(conn, "kb_groups")
        self.assertEqual(groups, 0)
        self.assertEqual(found["version"], VERSION_ID)
        self.assertEqual(found["snapshot_version_id"], VERSION_ID)
        self.assertEqual(found["current"], VERSION_ID)
        self.assertEqual(found["entity_id"], "880000000881")
        self.assertEqual(found["entity_payload"]["gene_name"], "MIGRATEGENE")
        self.assertEqual(found["published"], "880000000881")
        self.assertEqual(found["audit"], AUDIT_ID)
        self.assertEqual(found["pending"], PENDING_ID)
        self.assertEqual(found["base_version_id"], VERSION_ID)

    def test_running_the_migration_twice_does_not_change_rows(self):
        import psycopg

        with psycopg.connect(self.migrate_url) as conn:
            upgrade(conn)
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO kb_groups (id, ord, group_name, interactions)
                    VALUES (%s, 0, 'migrate-once', '[]'::jsonb)
                    """,
                    (GROUP_ID,),
                )
            conn.commit()
            before = _count(conn, "kb_groups")
            again = upgrade(conn)
            after = _count(conn, "kb_groups")
            report = status(conn)
        self.assertEqual(before, 1)
        self.assertEqual(again, [])
        self.assertEqual(after, 1)
        self.assertEqual(report["current"], head_version())

    def test_editing_an_applied_migration_is_refused(self):
        import psycopg

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = root / "0001_probe.sql"
            first.write_text(
                "CREATE TABLE IF NOT EXISTS kb_migrate_probe (id integer primary key);\n",
                encoding="utf-8",
            )
            (root / "0002_probe.sql").write_text(
                "CREATE INDEX IF NOT EXISTS kb_migrate_probe_idx ON kb_migrate_probe (id);\n",
                encoding="utf-8",
            )
            with psycopg.connect(self.migrate_url) as conn:
                upgrade(conn, directory=root)
                first.write_text(
                    "CREATE TABLE IF NOT EXISTS kb_migrate_probe (id integer primary key, note text);\n",
                    encoding="utf-8",
                )
                with self.assertRaises(MigrationError) as caught:
                    upgrade(conn, directory=root)
                self.assertIn("does not match", str(caught.exception))
                with self.assertRaises(MigrationError):
                    status(conn, directory=root)
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT column_name
                        FROM information_schema.columns
                        WHERE table_schema = 'public' AND table_name = 'kb_migrate_probe'
                        """
                    )
                    columns = {row[0] for row in cur.fetchall()}
        self.assertEqual(columns, {"id"})

    def test_command_status_and_second_run_use_only_the_explicit_url(self):
        outdated = _run_cli("--status", "--url", self.migrate_url)
        self.assertEqual(outdated.returncode, 1, outdated.stderr)
        payload = json.loads(outdated.stdout[outdated.stdout.index("{") :])
        self.assertTrue(payload["outdated"])
        self.assertIsNone(payload["current"])
        self.assertNotIn("primary_sentinel", outdated.stdout)
        self.assertNotIn("primary_sentinel", outdated.stderr)

        applied = _run_cli("--url", self.migrate_url)
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertIn(BASELINE, applied.stdout)
        repeated = _run_cli("--url", self.migrate_url)
        self.assertEqual(repeated.returncode, 0, repeated.stderr)
        self.assertIn("Already at the current migration.", repeated.stdout)

        import psycopg

        with psycopg.connect(self.migrate_url) as conn:
            self.assertEqual(_count(conn, "kb_groups"), 0)
            self.assertFalse(status(conn)["outdated"])


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env.pop("DATABASE_URL", None)
    env["KNOWLEDGE_DATABASE_URL"] = "postgresql://probe@127.0.0.1:59999/primary_sentinel"
    return subprocess.run(
        [sys.executable, str(ROOT / "run.py"), "kb-migrate", *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def _replace_database(url: str, database: str) -> str:
    parsed = urlparse(url)
    return urlunparse(parsed._replace(path="/" + database))


def _recreate_database(source_url: str, name: str) -> None:
    import psycopg

    if database_identity(source_url)[1] == "5432":
        raise AssertionError("refusing maintenance connection on port 5432")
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


def _tables(conn) -> set[str]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
            """
        )
        return {row[0] for row in cur.fetchall()}


def _constraint_text(conn) -> str:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT pg_get_constraintdef(oid)
            FROM pg_constraint
            WHERE connamespace = 'public'::regnamespace
            """
        )
        return "\n".join(row[0] for row in cur.fetchall())


def _index_names(conn) -> set[str]:
    with conn.cursor() as cur:
        cur.execute("SELECT indexname FROM pg_indexes WHERE schemaname = 'public'")
        return {row[0] for row in cur.fetchall()}


def _count(conn, table: str) -> int:
    if table not in EXPECTED_TABLES:
        raise AssertionError("unexpected table")
    with conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        return int(cur.fetchone()[0])


def _insert_history(conn) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO pending_changes (
                id, source, source_record_id, change_type, after_json, diff_json,
                risk_score, review_status, content_sha256, base_version_id
            ) VALUES (%s, 'clinvar', '880000000881', 'insert', %s, %s, 40, 'pending', %s, NULL)
            """,
            (PENDING_ID, Json({"gene": "MIGRATEGENE"}), Json({"field": "gene"}), DIGEST),
        )
        cur.execute(
            """
            INSERT INTO kb_version (
                id, version_number, snapshot_version_id, reviewer_id, kind,
                source, source_record_id, pending_change_id, content_sha256
            ) VALUES (%s, 1, %s, 'migrate-reviewer', 'baseline', 'clinvar',
                      '880000000881', %s, %s)
            """,
            (VERSION_ID, VERSION_ID, PENDING_ID, DIGEST),
        )
        cur.execute(
            "UPDATE pending_changes SET base_version_id = %s WHERE id = %s",
            (VERSION_ID, PENDING_ID),
        )
        cur.execute(
            """
            INSERT INTO kb_snapshot_entity (version_id, entity_type, entity_id, payload)
            VALUES (%s, 'gene', '880000000881', %s)
            """,
            (VERSION_ID, Json({"gene_name": "MIGRATEGENE"})),
        )
        cur.execute(
            """
            INSERT INTO kb_published_record (
                version_id, source, source_record_id, change_type, present, payload, content_sha256
            ) VALUES (%s, 'clinvar', '880000000881', 'insert', TRUE, %s, %s)
            """,
            (VERSION_ID, Json({"gene_name": "MIGRATEGENE"}), DIGEST),
        )
        cur.execute(
            """
            INSERT INTO kb_audit (
                id, version_id, action, reviewer_id, source, source_record_id,
                entity_type, entity_key, change_type, after_json
            ) VALUES (%s, %s, 'baseline', 'migrate-reviewer', 'clinvar', '880000000881',
                      'knowledge_base', %s, 'insert', %s)
            """,
            (AUDIT_ID, VERSION_ID, VERSION_ID, Json({"entities": 1})),
        )
        cur.execute(
            "INSERT INTO kb_current (singleton, version_id) VALUES (1, %s)",
            (VERSION_ID,),
        )


def _history(conn) -> dict:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id::text, snapshot_version_id::text
            FROM kb_version WHERE id = %s
            """,
            (VERSION_ID,),
        )
        version_id, snapshot_id = cur.fetchone()
        cur.execute("SELECT version_id::text FROM kb_current WHERE singleton = 1")
        current = cur.fetchone()[0]
        cur.execute(
            """
            SELECT entity_id, payload
            FROM kb_snapshot_entity WHERE version_id = %s
            """,
            (VERSION_ID,),
        )
        entity_id, payload = cur.fetchone()
        cur.execute(
            """
            SELECT source_record_id
            FROM kb_published_record WHERE version_id = %s
            """,
            (VERSION_ID,),
        )
        published = cur.fetchone()[0]
        cur.execute("SELECT id::text FROM kb_audit WHERE version_id = %s", (VERSION_ID,))
        audit = cur.fetchone()[0]
        cur.execute(
            "SELECT id::text, base_version_id::text FROM pending_changes WHERE id = %s",
            (PENDING_ID,),
        )
        pending, base_version = cur.fetchone()
    return {
        "version": version_id,
        "snapshot_version_id": snapshot_id,
        "current": current,
        "entity_id": entity_id,
        "entity_payload": payload,
        "published": published,
        "audit": audit,
        "pending": pending,
        "base_version_id": base_version,
    }


if __name__ == "__main__":
    unittest.main()
