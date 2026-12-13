"""Argument checks and a disposable-database round trip for pg_dump."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlparse, urlunparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import pg_backup
from pg_backup import REQUIRED_TABLES, PgBackupError, backup_database, restore_database
from tests.postgres_isolation import database_identity, test_database_url


def _listing() -> str:
    return "\n".join(f"1; 1259 1 TABLE public {name} snapshot" for name in REQUIRED_TABLES)


class PgBackupSafetyTest(unittest.TestCase):
    def test_restore_without_force_does_not_start_a_client_tool(self):
        with patch("pg_backup.subprocess.run", side_effect=AssertionError("client tool started")):
            with self.assertRaises(PgBackupError) as caught:
                restore_database(
                    "postgresql://snapshot@127.0.0.1:55432/genomiq_restore",
                    ROOT / "tests" / "test_pg_backup.py",
                    force=False,
                )
        self.assertEqual(caught.exception.exit_code, 2)
        self.assertIn("--force", str(caught.exception))

    def test_missing_url_fails_before_a_client_tool_starts(self):
        with patch("pg_backup.subprocess.run", side_effect=AssertionError("client tool started")):
            with self.assertRaises(PgBackupError) as caught:
                backup_database("", ROOT / "missing.dump")
        self.assertIn("postgresql://", str(caught.exception))

    def test_failed_dump_is_nonzero_and_hides_the_password(self):
        def fail(command, **kwargs):
            self.assertNotIn("hunter2", command)
            self.assertEqual(kwargs["env"].get("PGPASSWORD"), "hunter2")
            return subprocess.CompletedProcess(command, 1, stdout="", stderr="password hunter2 authentication failed")

        with patch("pg_backup.subprocess.run", side_effect=fail):
            with patch("pg_backup._tool", return_value="pg_dump"):
                with self.assertRaises(PgBackupError) as caught:
                    backup_database(
                        "postgresql://snapshot:hunter2@127.0.0.1:55432/genomiq_test",
                        ROOT / "tests",
                    )
        self.assertEqual(caught.exception.exit_code, 1)
        self.assertNotIn("hunter2", str(caught.exception))
        self.assertIn("***", str(caught.exception))

    def test_explicit_url_is_used_when_the_environment_has_another_database(self):
        calls = []

        def succeed(command, **kwargs):
            calls.append((list(command), kwargs.get("env") or {}))
            if "--file" in command:
                Path(command[command.index("--file") + 1]).write_bytes(b"PGDMP")
            completed = subprocess.CompletedProcess(command, 0, stdout=_listing(), stderr="")
            return completed

        destination = Path(tempfile.gettempdir()) / "pg_backup_probe.dump"
        try:
            with patch.dict(
                os.environ,
                {
                    "DATABASE_URL": "postgresql://postgres:prod-password@127.0.0.1:5432/postgres",
                    "PGPASSWORD": "prod-password",
                },
                clear=False,
            ):
                with patch("pg_backup.subprocess.run", side_effect=succeed):
                    with patch("pg_backup._tool", side_effect=lambda name: name):
                        backup_database(
                            "postgresql://snapshot:test-password@127.0.0.1:55432/genomiq_test",
                            destination,
                        )
        finally:
            destination.unlink(missing_ok=True)
        dump_command, dump_env = calls[0]
        self.assertIn("55432", dump_command)
        self.assertIn("genomiq_test", dump_command)
        self.assertNotIn("5432", dump_command)
        self.assertNotIn("prod-password", dump_command)
        self.assertEqual(dump_env.get("PGPASSWORD"), "test-password")
        self.assertNotIn("DATABASE_URL", dump_env)

    def test_client_tool_is_found_outside_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / "pg_dump"
            binary.write_text("#!/bin/sh\n", encoding="utf-8")
            binary.chmod(0o755)
            with patch("pg_backup.shutil.which", return_value=None):
                with patch("pg_backup._client_directories", return_value=[Path(tmp)]):
                    self.assertEqual(pg_backup._tool("pg_dump"), str(binary))

    def test_client_directories_cover_homebrew_postgres_app_and_linux(self):
        folders = [str(path) for path in pg_backup._client_directories()]
        self.assertIn("/opt/homebrew/opt/postgresql@16/bin", folders)
        self.assertIn("/usr/local/opt/postgresql@16/bin", folders)
        self.assertIn("/opt/homebrew/opt/libpq/bin", folders)
        self.assertTrue(any("Postgres.app" in item for item in folders))
        self.assertIn("/usr/lib/postgresql/16/bin", folders)

    def test_dump_and_restore_from_different_directories_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            left = Path(tmp) / "16"
            right = Path(tmp) / "17"
            left.mkdir()
            right.mkdir()
            dump = left / "pg_dump"
            restore = right / "pg_restore"
            dump.write_text("#!/bin/sh\necho pg_dump\\n", encoding="utf-8")
            restore.write_text("#!/bin/sh\necho pg_restore\\n", encoding="utf-8")
            dump.chmod(0o755)
            restore.chmod(0o755)
            with patch("pg_backup._tool", side_effect=lambda name: str(dump if name == "pg_dump" else restore)):
                with self.assertRaises(PgBackupError) as caught:
                    backup_database(
                        "postgresql://snapshot@127.0.0.1:55432/genomiq_test",
                        Path(tmp) / "out.dump",
                    )
        self.assertIn("same PostgreSQL installation", str(caught.exception))
        self.assertNotIn("password", str(caught.exception).lower())

    def test_version_check_compares_numbers_not_program_names(self):
        versions = {
            "pg_dump": "pg_dump (PostgreSQL) 16.16\n",
            "pg_restore": "pg_restore (PostgreSQL) 16.16\n",
        }

        def fake_run(command, **kwargs):
            name = Path(command[0]).name
            return subprocess.CompletedProcess(command, 0, stdout=versions[name], stderr="")

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            dump = folder / "pg_dump"
            restore = folder / "pg_restore"
            dump.write_text("client", encoding="utf-8")
            restore.write_text("client", encoding="utf-8")
            with patch("pg_backup.subprocess.run", side_effect=fake_run):
                pg_backup._require_compatible_tools(str(dump), str(restore))
                versions["pg_restore"] = "pg_restore (PostgreSQL) 17.2\n"
                with self.assertRaises(PgBackupError) as caught:
                    pg_backup._require_compatible_tools(str(dump), str(restore))
        self.assertIn("different versions", str(caught.exception))

    def test_cli_restore_without_force_exits_nonzero(self):
        completed = subprocess.run(
            [
                sys.executable,
                str(ROOT / "run.py"),
                "pg-restore",
                "--url",
                "postgresql://snapshot@127.0.0.1:55432/genomiq_restore",
                "--input",
                str(ROOT / "tests" / "test_pg_backup.py"),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 2)
        self.assertIn("--force", completed.stderr)


def _replace_database(url: str, database: str) -> str:
    parsed = urlparse(url)
    return urlunparse(parsed._replace(path="/" + database))


_ARCHIVE_VERSION_ID = "00000000-0000-4000-8000-0000000000aa"
_ARCHIVE_PARENT_ID = "00000000-0000-4000-8000-0000000000bb"
_CONFLICT_VERSION_ID = "00000000-0000-4000-8000-0000000000cc"
_RESTORE_DATABASE = "genomiq_restore"


def _maintenance_connect(source_url: str):
    import psycopg

    maintenance = _replace_database(source_url, "postgres")
    if database_identity(maintenance)[1] == "5432":
        raise AssertionError("refusing maintenance connection on port 5432")
    return psycopg.connect(maintenance, autocommit=True)


def _recreate_database(source_url: str, name: str) -> None:
    admin = _maintenance_connect(source_url)
    try:
        admin.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s AND pid <> pg_backend_pid()",
            (name,),
        )
        admin.execute(f'DROP DATABASE IF EXISTS "{name}"')
        admin.execute(f'CREATE DATABASE "{name}"')
    finally:
        admin.close()


def _drop_database(source_url: str, name: str) -> None:
    admin = _maintenance_connect(source_url)
    try:
        admin.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s AND pid <> pg_backend_pid()",
            (name,),
        )
        admin.execute(f'DROP DATABASE IF EXISTS "{name}"')
    finally:
        admin.close()


def _clear_version_conflicts(conn) -> None:
    """Drop version rows left on the shared test database.

    ``version_number`` is a unique integer, not a sequence. Schema setup keeps
    ``kb_version`` when it already exists, and earlier tests leave the baseline
    at version number 1.
    """
    with conn.cursor() as cur:
        cur.execute("UPDATE kb_version SET parent_version_id = NULL")
        cur.execute("DELETE FROM kb_current")
        cur.execute("DELETE FROM kb_audit")
        cur.execute("DELETE FROM kb_published_record")
        cur.execute("DELETE FROM kb_snapshot_entity")
        cur.execute(
            """
            DELETE FROM pending_changes
            WHERE source_record_id IN ('880000000778', 'pgbackup-decided')
            """
        )
        cur.execute("DELETE FROM kb_version")
        cur.execute(
            "DELETE FROM clinvar_staging WHERE clinvar_variation_id = %s",
            (880000000778,),
        )
        cur.execute(
            "DELETE FROM cpic_recommendation WHERE recommendationid = %s",
            (880000000778,),
        )
        cur.execute("DELETE FROM cpic_guideline WHERE id = %s", (880000000778,))
        cur.execute(
            "DELETE FROM cpic_drug_sync WHERE drugname = %s",
            ("pgbackup-drug",),
        )
    conn.commit()


def _plant_conflicting_baseline(conn) -> None:
    """Insert version number 1 when the shared database does not already have one."""
    from psycopg.types.json import Json

    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM kb_version WHERE version_number = 1")
        if cur.fetchone() is not None:
            return
        cur.execute(
            """
            INSERT INTO kb_version (
                id, version_number, snapshot_version_id, kind, source, source_record_id
            ) VALUES (%s, 1, %s, 'baseline', 'baseline', 'kb')
            """,
            (_CONFLICT_VERSION_ID, _CONFLICT_VERSION_ID),
        )
        cur.execute(
            """
            INSERT INTO kb_snapshot_entity (version_id, entity_type, entity_id, payload)
            VALUES (%s, 'gene', '880000000001', %s)
            """,
            (_CONFLICT_VERSION_ID, Json({"id": 880000000001, "gene_name": "LEFTOVER"})),
        )
        cur.execute(
            """
            INSERT INTO kb_current (singleton, version_id)
            VALUES (1, %s)
            ON CONFLICT (singleton) DO UPDATE SET version_id = EXCLUDED.version_id
            """,
            (_CONFLICT_VERSION_ID,),
        )
    conn.commit()


def _populate_round_trip(conn) -> None:
    from psycopg.types.json import Json

    version_id = _ARCHIVE_VERSION_ID
    parent_id = _ARCHIVE_PARENT_ID
    audit_id = str(uuid.uuid4())
    pending_id = str(uuid.uuid4())
    decided_id = str(uuid.uuid4())
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO kb_genotypes (id, section_id, table_ord, row_ord, headers, genotype, row_data)
            VALUES (880000000777, 880000000001, 0, 0, %s, '*1/*1', %s)
            """,
            (Json(["genotype"]), Json({"genotype": "*1/*1"})),
        )
        cur.execute(
            """
            INSERT INTO kb_recommendations (id, section_id, ord, body)
            VALUES (880000000777, 880000000001, 0, 'pgbackup-marker recommendation')
            """
        )
        cur.execute(
            """
            INSERT INTO clinvar_staging (
                clinvar_variation_id, gene_symbol, clinical_significance, content_sha256, raw_payload
            ) VALUES (880000000778, 'TIM49GENE', 'Pathogenic', %s, %s)
            """,
            ("a" * 64, Json({"marker": "pgbackup-marker"})),
        )
        cur.execute(
            """
            INSERT INTO cpic_guideline (id, version, name, raw_payload, source_retrieved_at)
            VALUES (880000000778, 1, 'pgbackup-marker guideline', %s, now())
            """,
            (Json({"marker": "pgbackup-marker"}),),
        )
        cur.execute(
            """
            INSERT INTO cpic_recommendation (
                recommendationid, drugname, guidelinename, raw_payload, source_retrieved_at
            ) VALUES (880000000778, 'pgbackup-drug', 'pgbackup-marker guideline', %s, now())
            """,
            (Json({"marker": "pgbackup-marker"}),),
        )
        cur.execute(
            """
            INSERT INTO cpic_drug_sync (drugname, synced_at)
            VALUES ('pgbackup-drug', now())
            """
        )
        cur.execute(
            """
            INSERT INTO kb_version (
                id, version_number, snapshot_version_id, kind, source, source_record_id
            ) VALUES (%s, 1, %s, 'baseline', 'baseline', 'kb')
            """,
            (parent_id, parent_id),
        )
        cur.execute(
            """
            INSERT INTO kb_version (
                id, version_number, parent_version_id, snapshot_version_id,
                reviewer_id, kind, source, source_record_id
            ) VALUES (%s, 2, %s, %s, 'reviewer-42', 'publication', 'clinvar', '880000000778')
            """,
            (version_id, parent_id, parent_id),
        )
        cur.execute(
            """
            INSERT INTO kb_snapshot_entity (version_id, entity_type, entity_id, payload)
            VALUES (%s, 'gene', '880000000001', %s)
            """,
            (parent_id, Json({"id": 880000000001, "gene_name": "TIM49GENE", "header": "TIM49GENE"})),
        )
        cur.execute(
            """
            INSERT INTO kb_published_record (
                version_id, source, source_record_id, change_type, present, payload, content_sha256
            ) VALUES (%s, 'clinvar', '880000000778', 'insert', true, %s, %s)
            """,
            (version_id, Json({"marker": "pgbackup-marker", "clinical_significance": "Pathogenic"}), "b" * 64),
        )
        cur.execute(
            """
            INSERT INTO kb_audit (
                id, version_id, action, reviewer_id, source, source_record_id,
                entity_type, entity_key, change_type, after_json
            ) VALUES (%s, %s, 'publish', 'reviewer-42', 'clinvar', '880000000778',
                      'source_record', 'clinvar:880000000778', 'insert', %s)
            """,
            (audit_id, version_id, Json({"marker": "pgbackup-marker"})),
        )
        cur.execute(
            "INSERT INTO kb_current (singleton, version_id) VALUES (1, %s)",
            (version_id,),
        )
        cur.execute(
            """
            INSERT INTO pending_changes (
                id, source, source_record_id, change_type, before_json, after_json, diff_json,
                risk_score, review_status, content_sha256, reviewer_id, reviewed_at, base_version_id
            ) VALUES
                (%s, 'clinvar', '880000000778', 'update', %s, %s, %s, 50, 'pending', %s, NULL, NULL, %s),
                (%s, 'cpic', 'pgbackup-decided', 'update', %s, %s, %s, 40, 'approved', %s, 'reviewer-42', now(), %s)
            """,
            (
                pending_id,
                Json({"clinical_significance": "Benign"}),
                Json({"clinical_significance": "Pathogenic", "marker": "pgbackup-marker"}),
                Json({"fields": {"clinical_significance": {"before": "Benign", "after": "Pathogenic"}}}),
                "c" * 64,
                parent_id,
                decided_id,
                Json({"recommendation_text": "before"}),
                Json({"recommendation_text": "after", "marker": "pgbackup-marker"}),
                Json({"fields": {"recommendation_text": {"before": "before", "after": "after"}}}),
                "d" * 64,
                version_id,
            ),
        )
    conn.commit()


def _require_disposable_source() -> str:
    source_url = test_database_url()
    identity = database_identity(source_url)
    if identity[1] == "5432":
        raise AssertionError("refusing test database on port 5432")
    if identity[2] != "genomiq_test":
        raise AssertionError("round trip requires the genomiq_test database")
    return source_url


def _foreign_key_breaks(conn) -> tuple:
    with conn.cursor() as cur:
        cur.execute("SELECT inet_server_port()")
        if int(cur.fetchone()[0]) == 5432:
            raise AssertionError("refusing restored connection on port 5432")
        cur.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM kb_current c LEFT JOIN kb_version v ON v.id = c.version_id WHERE v.id IS NULL),
                (SELECT COUNT(*) FROM kb_version child LEFT JOIN kb_version parent
                    ON parent.id = child.parent_version_id
                    WHERE child.parent_version_id IS NOT NULL AND parent.id IS NULL),
                (SELECT COUNT(*) FROM kb_published_record p LEFT JOIN kb_version v ON v.id = p.version_id WHERE v.id IS NULL),
                (SELECT COUNT(*) FROM kb_audit a LEFT JOIN kb_version v ON v.id = a.version_id WHERE v.id IS NULL),
                (SELECT COUNT(*) FROM kb_snapshot_entity e LEFT JOIN kb_version v ON v.id = e.version_id WHERE v.id IS NULL),
                (SELECT COUNT(*) FROM pending_changes p LEFT JOIN kb_version v ON v.id = p.base_version_id
                    WHERE p.base_version_id IS NOT NULL AND v.id IS NULL),
                (SELECT COUNT(*) FROM kb_genes g LEFT JOIN kb_groups gr ON gr.id = g.group_id WHERE gr.id IS NULL),
                (SELECT COUNT(*) FROM kb_sections s LEFT JOIN kb_genes g ON g.id = s.gene_id WHERE g.id IS NULL),
                (SELECT COUNT(*) FROM kb_genotypes gt LEFT JOIN kb_sections s ON s.id = gt.section_id WHERE s.id IS NULL),
                (SELECT COUNT(*) FROM kb_pgx p LEFT JOIN kb_sections s ON s.id = p.section_id WHERE s.id IS NULL),
                (SELECT COUNT(*) FROM kb_recommendations r LEFT JOIN kb_sections s ON s.id = r.section_id WHERE s.id IS NULL)
            """
        )
        return tuple(cur.fetchone())


class PgBackupRoundTripTest(unittest.TestCase):
    def test_restore_matches_the_source_database(self):
        import psycopg

        from tests.schema_fixture import initialize_test_database

        source_url = _require_disposable_source()
        restore_url = _replace_database(source_url, _RESTORE_DATABASE)
        self.assertNotEqual(database_identity(restore_url)[1], "5432")
        archive = Path(tempfile.gettempdir()) / "genomiq_roundtrip.dump"
        source = None
        _recreate_database(source_url, _RESTORE_DATABASE)
        try:
            source = initialize_test_database()
            _plant_conflicting_baseline(source)
            _clear_version_conflicts(source)
            with source.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM kb_version WHERE version_number = 1")
                self.assertEqual(int(cur.fetchone()[0]), 0)
            _populate_round_trip(source)
            before = _state(source)
            self.assertNotIn(_CONFLICT_VERSION_ID, [row[0] for row in before["versions"]])
            source.close()
            source = None
            backup_database(source_url, archive)
            restore_database(restore_url, archive, force=True)
            restored_conn = psycopg.connect(restore_url)
            try:
                after = _state(restored_conn)
                broken = _foreign_key_breaks(restored_conn)
            finally:
                restored_conn.close()
        finally:
            if source is not None:
                source.close()
            archive.unlink(missing_ok=True)
            _drop_database(source_url, _RESTORE_DATABASE)
        self.assertEqual(before, after)
        self.assertEqual(before["current"], _ARCHIVE_VERSION_ID)
        self.assertEqual(broken, (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0))
        self.assertIn("pgbackup-marker", json.dumps(before["published"]))
        self.assertEqual(before["versions"], after["versions"])
        self.assertEqual(before["pending"], after["pending"])
        self.assertEqual(before["audit"], after["audit"])

    def test_restore_replaces_an_existing_version_number(self):
        import psycopg

        from tests.schema_fixture import apply_test_schema, initialize_test_database

        source_url = _require_disposable_source()
        restore_url = _replace_database(source_url, _RESTORE_DATABASE)
        self.assertNotEqual(database_identity(restore_url)[1], "5432")
        archive = Path(tempfile.gettempdir()) / "genomiq_roundtrip_existing.dump"
        source = None
        _recreate_database(source_url, _RESTORE_DATABASE)
        try:
            source = initialize_test_database()
            _plant_conflicting_baseline(source)
            _clear_version_conflicts(source)
            _populate_round_trip(source)
            before = _state(source)
            source.close()
            source = None
            backup_database(source_url, archive)
            occupied = psycopg.connect(restore_url)
            try:
                apply_test_schema(occupied)
                with occupied.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO kb_version (
                            id, version_number, snapshot_version_id, kind, source, source_record_id
                        ) VALUES (%s, 1, %s, 'baseline', 'baseline', 'kb')
                        """,
                        (_CONFLICT_VERSION_ID, _CONFLICT_VERSION_ID),
                    )
                    cur.execute("SELECT id::text FROM kb_version WHERE version_number = 1")
                    self.assertEqual(cur.fetchone()[0], _CONFLICT_VERSION_ID)
                occupied.commit()
            finally:
                occupied.close()
            restore_database(restore_url, archive, force=True)
            restored_conn = psycopg.connect(restore_url)
            try:
                after = _state(restored_conn)
                broken = _foreign_key_breaks(restored_conn)
                with restored_conn.cursor() as cur:
                    cur.execute("SELECT id::text FROM kb_version WHERE version_number = 1")
                    restored_baseline = cur.fetchone()[0]
            finally:
                restored_conn.close()
        finally:
            if source is not None:
                source.close()
            archive.unlink(missing_ok=True)
            _drop_database(source_url, _RESTORE_DATABASE)
        self.assertEqual(before, after)
        self.assertEqual(restored_baseline, _ARCHIVE_PARENT_ID)
        self.assertNotIn(_CONFLICT_VERSION_ID, [row[0] for row in after["versions"]])
        self.assertEqual(broken, (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0))


def _state(conn) -> dict:
    counts = {}
    with conn.cursor() as cur:
        for table in REQUIRED_TABLES:
            cur.execute(f"SELECT COUNT(*) FROM {table}")
            counts[table] = int(cur.fetchone()[0])
        cur.execute("SELECT version_id::text FROM kb_current WHERE singleton = 1")
        current = cur.fetchone()[0]
        cur.execute(
            """
            SELECT id::text, version_number, parent_version_id::text, snapshot_version_id::text, kind
            FROM kb_version ORDER BY version_number
            """
        )
        versions = [tuple(row) for row in cur.fetchall()]
        cur.execute(
            """
            SELECT version_id::text, entity_type, entity_id
            FROM kb_snapshot_entity ORDER BY 1, 2, 3
            """
        )
        snapshots = [tuple(row) for row in cur.fetchall()]
        cur.execute(
            """
            SELECT version_id::text, source, source_record_id, present, payload::text
            FROM kb_published_record ORDER BY 1, 2, 3
            """
        )
        published = [tuple(row) for row in cur.fetchall()]
        cur.execute(
            """
            SELECT version_id::text, action, reviewer_id, source, source_record_id, after_json::text
            FROM kb_audit ORDER BY action, source_record_id
            """
        )
        audit = [tuple(row) for row in cur.fetchall()]
        cur.execute(
            """
            SELECT source, source_record_id, review_status, reviewer_id, base_version_id::text
            FROM pending_changes ORDER BY source, source_record_id
            """
        )
        pending = [tuple(row) for row in cur.fetchall()]
        cur.execute(
            """
            SELECT indexname FROM pg_indexes
            WHERE schemaname = 'public' ORDER BY indexname
            """
        )
        indexes = [row[0] for row in cur.fetchall()]
        cur.execute(
            """
            SELECT c.relname, con.conname
            FROM pg_constraint con
            JOIN pg_class c ON c.oid = con.conrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public'
            ORDER BY 1, 2
            """
        )
        constraints = [tuple(row) for row in cur.fetchall()]
    return {
        "counts": counts,
        "current": current,
        "versions": versions,
        "snapshots": snapshots,
        "published": published,
        "audit": audit,
        "pending": pending,
        "indexes": indexes,
        "constraints": constraints,
    }
