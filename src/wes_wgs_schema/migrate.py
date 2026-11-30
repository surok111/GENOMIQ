"""Apply versioned WES/WGS analysis SQL in order.

Each file in ``sql/`` is one forward migration. Applied versions are recorded
in ``wes_wgs.schema_migration``. A file that was already applied is not
executed again. This module does not load a VCF and does not remove tables.

The analysis store is not the knowledge base. ``upgrade`` refuses a database
whose name is ``postgres``.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

SQL_DIR = Path(__file__).resolve().parent / "sql"
LOCK_KEY = 874523
_FILE_NAME = re.compile(r"^(\d{4})_[a-z0-9_]+\.sql$")


class MigrationError(RuntimeError):
    """A migration file is invalid or the database cannot move forward."""


@dataclass(frozen=True)
class Migration:
    version: str
    prefix: str
    path: Path
    sql: str
    checksum: str


def head_version() -> str:
    """Return the newest migration version shipped with this code."""
    migrations = list_migrations()
    if not migrations:
        raise MigrationError("No WES/WGS migrations are packaged")
    return migrations[-1].version


def list_migrations(directory: Path | None = None) -> list[Migration]:
    """Return packaged migrations in version order."""
    root = directory or SQL_DIR
    found: list[Migration] = []
    prefixes: dict[str, str] = {}
    for path in sorted(root.glob("*.sql")):
        match = _FILE_NAME.match(path.name)
        if match is None:
            raise MigrationError(f"Migration file name is not versioned: {path.name}")
        prefix = match.group(1)
        version = path.stem
        if prefix in prefixes:
            raise MigrationError(
                f"Migration prefix {prefix} is used by {prefixes[prefix]} and {path.name}"
            )
        prefixes[prefix] = path.name
        sql = path.read_text(encoding="utf-8").strip()
        if not sql:
            raise MigrationError(f"Migration {version} is empty")
        checksum = hashlib.sha256(path.read_bytes()).hexdigest()
        found.append(Migration(version, prefix, path, sql, checksum))
    if not found:
        raise MigrationError("No WES/WGS migrations are packaged")
    return found


def status(conn, *, directory: Path | None = None) -> dict:
    """Return the applied version, the code head, and any pending versions."""
    _refuse_cluster_database(conn)
    migrations = list_migrations(directory)
    known = [item.version for item in migrations]
    if not _table_exists(conn):
        conn.rollback()
        return {
            "current": None,
            "head": known[-1],
            "applied": [],
            "pending": known,
            "outdated": True,
        }
    applied = _applied_checksums(conn)
    _reject_checksum_mismatch(migrations, applied)
    pending = [version for version in known if version not in applied]
    current = _current(known, applied)
    conn.rollback()
    return {
        "current": current,
        "head": known[-1],
        "applied": [version for version in known if version in applied],
        "pending": pending,
        "outdated": bool(pending),
    }


def upgrade(conn, *, target: str | None = None, directory: Path | None = None) -> list[str]:
    """Apply pending migrations through ``target``, or through the head.

    Returns the versions applied by this call. A second call applies nothing.
    """
    _refuse_cluster_database(conn)
    migrations = list_migrations(directory)
    known = {item.version: item for item in migrations}
    if target is not None and target not in known:
        raise MigrationError(f"Unknown migration version {target}")
    selected: list[Migration] = []
    for item in migrations:
        selected.append(item)
        if target is not None and item.version == target:
            break
    _ensure_table(conn)
    conn.commit()
    applied_now: list[str] = []
    for item in selected:
        with conn.transaction():
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (LOCK_KEY,))
            recorded = _checksum(conn, item.version)
            if recorded is None:
                conn.execute(item.sql)
                conn.execute(
                    """
                    INSERT INTO wes_wgs.schema_migration (version, checksum)
                    VALUES (%s, %s)
                    """,
                    (item.version, item.checksum),
                )
                applied_now.append(item.version)
            elif recorded != item.checksum:
                raise MigrationError(
                    f"Applied migration {item.version} does not match the file on disk"
                )
    return applied_now


def _refuse_cluster_database(conn) -> None:
    with conn.cursor() as cur:
        cur.execute("SELECT current_database()")
        name = cur.fetchone()[0]
    if str(name).lower() == "postgres":
        conn.rollback()
        raise MigrationError("WES/WGS migrations refuse the database named postgres")


def _table_exists(conn) -> bool:
    with conn.cursor() as cur:
        cur.execute("SELECT to_regclass('wes_wgs.schema_migration')")
        found = cur.fetchone()[0]
    return found is not None


def _ensure_table(conn) -> None:
    conn.execute(
        """
        CREATE SCHEMA IF NOT EXISTS wes_wgs;
        CREATE TABLE IF NOT EXISTS wes_wgs.schema_migration (
            version TEXT PRIMARY KEY,
            checksum TEXT NOT NULL,
            applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
        """
    )


def _applied_checksums(conn) -> dict[str, str]:
    with conn.cursor() as cur:
        cur.execute("SELECT version, checksum FROM wes_wgs.schema_migration")
        return {str(version): str(checksum) for version, checksum in cur.fetchall()}


def _checksum(conn, version: str) -> str | None:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT checksum FROM wes_wgs.schema_migration WHERE version = %s",
            (version,),
        )
        row = cur.fetchone()
    if row is None:
        return None
    return str(row[0])


def _reject_checksum_mismatch(migrations: list[Migration], applied: dict[str, str]) -> None:
    for item in migrations:
        recorded = applied.get(item.version)
        if recorded is not None and recorded != item.checksum:
            raise MigrationError(
                f"Applied migration {item.version} does not match the file on disk"
            )


def _current(known: list[str], applied: dict[str, str]) -> str | None:
    current = None
    for version in known:
        if version in applied:
            current = version
    return current
