"""Forward-only migrations for the GENOMIQ reference-core registry."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

SQL_DIR = Path(__file__).resolve().parent / "sql"
LOCK_KEY = 874524
_FILE_NAME = re.compile(r"^(\d{4})_[a-z0-9_]+\.sql$")


class MigrationError(RuntimeError):
    """A migration is invalid or the database cannot move forward."""


@dataclass(frozen=True, slots=True)
class Migration:
    version: str
    path: Path
    sql: str
    checksum: str


def list_migrations(directory: Path | None = None) -> list[Migration]:
    root = directory or SQL_DIR
    found: list[Migration] = []
    prefixes: set[str] = set()
    for path in sorted(root.glob("*.sql")):
        match = _FILE_NAME.fullmatch(path.name)
        if match is None:
            raise MigrationError(f"Migration file name is not versioned: {path.name}")
        if match.group(1) in prefixes:
            raise MigrationError(f"Duplicate migration prefix: {match.group(1)}")
        prefixes.add(match.group(1))
        sql = path.read_text(encoding="utf-8").strip()
        if not sql:
            raise MigrationError(f"Migration {path.name} is empty")
        found.append(Migration(path.stem, path, sql, hashlib.sha256(path.read_bytes()).hexdigest()))
    if not found:
        raise MigrationError("No reference-core migrations are packaged")
    return found


def head_version(directory: Path | None = None) -> str:
    return list_migrations(directory)[-1].version


def status(conn, *, directory: Path | None = None) -> dict:
    _refuse_cluster_database(conn)
    migrations = list_migrations(directory)
    if not _table_exists(conn):
        conn.rollback()
        return {
            "current": None,
            "head": migrations[-1].version,
            "applied": [],
            "pending": [item.version for item in migrations],
            "outdated": True,
        }
    applied = _applied_checksums(conn)
    _reject_checksum_mismatch(migrations, applied)
    pending = [item.version for item in migrations if item.version not in applied]
    current = next((item.version for item in reversed(migrations) if item.version in applied), None)
    conn.rollback()
    return {
        "current": current,
        "head": migrations[-1].version,
        "applied": [item.version for item in migrations if item.version in applied],
        "pending": pending,
        "outdated": bool(pending),
    }


def upgrade(conn, *, target: str | None = None, directory: Path | None = None) -> list[str]:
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

    conn.execute("CREATE SCHEMA IF NOT EXISTS ref_core")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS ref_core.schema_migration (
            version text PRIMARY KEY,
            checksum text NOT NULL CHECK (checksum ~ '^[0-9a-f]{64}$'),
            applied_at timestamptz NOT NULL DEFAULT clock_timestamp()
        )
        """
    )
    conn.commit()

    applied_now: list[str] = []
    for item in selected:
        with conn.transaction():
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (LOCK_KEY,))
            row = conn.execute(
                "SELECT checksum FROM ref_core.schema_migration WHERE version = %s",
                (item.version,),
            ).fetchone()
            if row is None:
                conn.execute(item.sql)
                conn.execute(
                    "INSERT INTO ref_core.schema_migration(version, checksum) VALUES (%s, %s)",
                    (item.version, item.checksum),
                )
                applied_now.append(item.version)
            elif str(row[0]) != item.checksum:
                raise MigrationError(f"Applied migration {item.version} does not match the file on disk")
    return applied_now


def _refuse_cluster_database(conn) -> None:
    row = conn.execute("SELECT current_database()").fetchone()
    if str(row[0]).lower() == "postgres":
        conn.rollback()
        raise MigrationError("Reference-core migrations refuse the database named postgres")


def _table_exists(conn) -> bool:
    return conn.execute("SELECT to_regclass('ref_core.schema_migration')").fetchone()[0] is not None


def _applied_checksums(conn) -> dict[str, str]:
    return {
        str(version): str(checksum)
        for version, checksum in conn.execute(
            "SELECT version, checksum FROM ref_core.schema_migration"
        ).fetchall()
    }


def _reject_checksum_mismatch(migrations: list[Migration], applied: dict[str, str]) -> None:
    for item in migrations:
        if item.version in applied and applied[item.version] != item.checksum:
            raise MigrationError(f"Applied migration {item.version} does not match the file on disk")
