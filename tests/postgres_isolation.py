"""Dedicated PostgreSQL database for automated tests.

Integration tests call ``test_database_url`` or ``connect_test_database``.
Both read ``TEST_DATABASE_URL`` from the process environment or from that
single key in ``.env``. Application URLs are used only for the refusal check.
A test URL with the same host, port, and database name
as an application database is refused before a connection is opened. ``localhost``,
``127.0.0.1``, and ``::1`` are the same host.
"""

from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
_LOOPBACK = {"localhost", "127.0.0.1", "::1"}


class TestDatabaseNotConfigured(RuntimeError):
    """TEST_DATABASE_URL is missing. DATABASE_URL is not a substitute."""


class ProductionDatabaseRefused(RuntimeError):
    """TEST_DATABASE_URL points at the primary database."""


class TestDatabaseUnavailable(RuntimeError):
    """TEST_DATABASE_URL is set, but the dedicated database could not be opened."""


def database_identity(url: str) -> tuple[str, str, str]:
    """Return ``(host, port, database)`` without user, password, or query."""
    parsed = urlparse((url or "").strip())
    host = (parsed.hostname or "").lower().strip("[]")
    if host in _LOOPBACK:
        host = "loopback"
    database = unquote((parsed.path or "").lstrip("/").split("?")[0]).lower()
    return (host, str(parsed.port or 5432), database)


def _env_file_value(name: str) -> str:
    path = ROOT / ".env"
    if not path.is_file():
        return ""
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip() == name:
            return value.strip().strip('"').strip("'")
    return ""


def production_database_urls() -> list[str]:
    """Return configured primary URLs without applying ``.env`` to the process."""
    found: list[str] = []
    for key in ("DATABASE_URL", "KNOWLEDGE_DATABASE_URL", "GATEWAY_DATABASE_URL", "WES_WGS_DATABASE_URL"):
        from_env = (os.environ.get(key) or "").strip().strip('"').strip("'")
        for value in (from_env, _env_file_value(key)):
            if value.startswith("postgres") and value not in found:
                found.append(value)
    return found


def test_database_url() -> str:
    """Return the dedicated test URL, or raise before any connection."""
    url = (os.environ.get("TEST_DATABASE_URL") or "").strip().strip('"').strip("'")
    if not url:
        url = _env_file_value("TEST_DATABASE_URL")
    if not url:
        ignored = (os.environ.get("KB_SNAPSHOT_TEST_DATABASE_URL") or "").strip()
        if ignored or _env_file_value("KB_SNAPSHOT_TEST_DATABASE_URL"):
            raise TestDatabaseNotConfigured(
                "KB_SNAPSHOT_TEST_DATABASE_URL is ignored. Set TEST_DATABASE_URL. "
                "Integration tests do not read DATABASE_URL."
            )
        raise TestDatabaseNotConfigured(
            "TEST_DATABASE_URL is not set. Integration tests do not read DATABASE_URL."
        )
    if not url.startswith(("postgresql://", "postgres://")):
        raise TestDatabaseNotConfigured(
            "TEST_DATABASE_URL must be a postgresql:// URL. "
            "Integration tests do not read DATABASE_URL."
        )
    candidate = database_identity(url)
    for production in production_database_urls():
        if database_identity(production) == candidate:
            host, port, database = candidate
            raise ProductionDatabaseRefused(
                "TEST_DATABASE_URL identifies the same database as DATABASE_URL or a dedicated application URL "
                f"({host}:{port}/{database}). Refusing to connect."
            )
    return url


def connect_test_database():
    """Open the dedicated test database. Never falls back to DATABASE_URL."""
    url = test_database_url()
    import psycopg

    try:
        return psycopg.connect(url)
    except Exception as exc:
        raise TestDatabaseUnavailable(
            "Could not open TEST_DATABASE_URL "
            f"({exc.__class__.__name__}). Integration tests do not fall back to DATABASE_URL."
        ) from None
