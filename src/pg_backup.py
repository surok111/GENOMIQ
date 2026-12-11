"""PostgreSQL backup and restore for the knowledge database.

The connection URL is always supplied by the caller. This module does not read
the process environment for a database URL. Passwords are passed to the
client tools through the process environment and are removed from errors.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlparse

REQUIRED_TABLES = (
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
)


class PgBackupError(RuntimeError):
    def __init__(self, message: str, *, exit_code: int = 1) -> None:
        super().__init__(message)
        self.exit_code = exit_code


def describe_target(url: str) -> str:
    """Return ``host:port/database`` with no user or password."""
    parsed = _parse_target(url)
    return f"{parsed['host']}:{parsed['port']}/{parsed['database']}"


def backup_database(url: str, output: str | Path) -> dict:
    """Write a custom-format archive and reject an unreadable result."""
    parsed = _parse_target(url)
    destination = Path(output)
    if destination.parent and not destination.parent.is_dir():
        raise PgBackupError(f"Backup directory does not exist: {destination.parent}")
    pg_dump = _tool("pg_dump")
    pg_restore = _tool("pg_restore")
    command = [
        pg_dump,
        "--format=custom",
        "--no-password",
        "--file",
        str(destination),
        "--host",
        parsed["host"],
        "--port",
        parsed["port"],
        "--username",
        parsed["user"],
        "--dbname",
        parsed["database"],
    ]
    _run(command, parsed["password"])
    listing = validate_archive(destination, pg_restore=pg_restore)
    missing = [name for name in REQUIRED_TABLES if not re.search(rf"\b{re.escape(name)}\b", listing)]
    if missing:
        raise PgBackupError("Backup archive is missing tables: " + ", ".join(missing))
    return {
        "target": describe_target(url),
        "path": str(destination),
        "bytes": destination.stat().st_size,
    }


def restore_database(url: str, archive: str | Path, *, force: bool = False) -> dict:
    """Replace objects in the explicit target database."""
    if not force:
        raise PgBackupError(
            "Restore replaces objects in the target database. Pass --force to proceed.",
            exit_code=2,
        )
    parsed = _parse_target(url)
    source = Path(archive)
    pg_restore = _tool("pg_restore")
    validate_archive(source, pg_restore=pg_restore)
    command = [
        pg_restore,
        "--clean",
        "--if-exists",
        "--no-owner",
        "--no-privileges",
        "--exit-on-error",
        "--single-transaction",
        "--no-password",
        "--host",
        parsed["host"],
        "--port",
        parsed["port"],
        "--username",
        parsed["user"],
        "--dbname",
        parsed["database"],
        str(source),
    ]
    _run(command, parsed["password"])
    return {"target": describe_target(url), "path": str(source)}


def validate_archive(path: Path, *, pg_restore: str | None = None) -> str:
    """Return the archive table of contents, or raise when it is not usable."""
    if not path.is_file() or path.stat().st_size == 0:
        raise PgBackupError("Backup archive is missing or empty")
    tool = pg_restore or _tool("pg_restore")
    completed = _run([tool, "--list", str(path)], "")
    listing = completed.stdout or ""
    if "TABLE" not in listing:
        raise PgBackupError("Backup archive has no tables")
    return listing


def _parse_target(url: str) -> dict[str, str]:
    text = (url or "").strip()
    if not text.startswith(("postgresql://", "postgres://")):
        raise PgBackupError("A postgresql:// URL is required.")
    parsed = urlparse(text)
    database = unquote((parsed.path or "").lstrip("/").split("?")[0])
    if not parsed.hostname or not database:
        raise PgBackupError("The URL must include a host and a database name.")
    return {
        "host": parsed.hostname,
        "port": str(parsed.port or 5432),
        "user": unquote(parsed.username or ""),
        "password": unquote(parsed.password or ""),
        "database": database,
    }


def _client_directories() -> list[Path]:
    """Directories that hold pg_dump when the GUI process PATH does not.

    PyCharm on macOS, launched from the Dock, does not load Homebrew's shell
    profile, so ``shutil.which`` misses a client that works in Terminal.
    """
    versions = ("18", "17", "16")
    directories: list[Path] = []
    for version in versions:
        directories.append(Path(rf"C:\Program Files\PostgreSQL\{version}\bin"))
        directories.append(Path(f"/Library/PostgreSQL/{version}/bin"))
        directories.append(Path(f"/Applications/Postgres.app/Contents/Versions/{version}/bin"))
        directories.append(Path(f"/opt/homebrew/opt/postgresql@{version}/bin"))
        directories.append(Path(f"/usr/local/opt/postgresql@{version}/bin"))
    directories.append(Path("/opt/homebrew/opt/libpq/bin"))
    directories.append(Path("/usr/local/opt/libpq/bin"))
    return directories


def _tool(name: str) -> str:
    override = (os.environ.get("PG_DUMP" if name == "pg_dump" else "PG_RESTORE") or "").strip()
    if override:
        return override
    found = shutil.which(name) or shutil.which(f"{name}.exe")
    if found:
        return found
    for folder in _client_directories():
        for filename in (name, f"{name}.exe"):
            candidate = folder / filename
            if candidate.is_file():
                return str(candidate)
    raise PgBackupError(f"{name} was not found. Install the PostgreSQL client tools.")


def _child_env(password: str) -> dict[str, str]:
    env = os.environ.copy()
    env.pop("PGPASSWORD", None)
    env.pop("DATABASE_URL", None)
    env.pop("PGPASSFILE", None)
    if password:
        env["PGPASSWORD"] = password
    return env


def _run(command: list[str], password: str) -> subprocess.CompletedProcess[str]:
    try:
        completed = subprocess.run(
            command,
            env=_child_env(password),
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        raise PgBackupError(f"PostgreSQL client tool could not be started ({exc.__class__.__name__})") from None
    if completed.returncode != 0:
        detail = _redact((completed.stderr or completed.stdout or "").strip(), password)
        detail = detail[-400:] if detail else f"exit {completed.returncode}"
        raise PgBackupError(f"PostgreSQL client tool failed: {detail}")
    return completed


def _redact(text: str, password: str) -> str:
    if password:
        text = text.replace(password, "***")
    return text
