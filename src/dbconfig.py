"""Explicit database settings for the GenomIQ stores.

The knowledge base, the gateway task store, the local gene cache, and the
WES/WGS analysis store are configured separately. This module reads settings.
It does not open a connection and it does not load the whole ``.env`` file
into the process.
"""

from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / ".env"
GENE_DATABASE_DEFAULT = ROOT / "data" / "genedb" / "genes.sqlite"
GATEWAY_SQLITE_DEFAULT = "sqlite+aiosqlite:///./genomiq.db"
_MODES = {"development", "test", "production"}
_LOOPBACK = {"localhost", "127.0.0.1", "::1"}


class ConfigurationError(RuntimeError):
    """A database setting is missing or points two stores at one database."""


def runtime_mode() -> str:
    """Return development, test, or production. The default is development."""
    raw = _setting("GENOMIQ_ENV").lower()
    if not raw:
        return "development"
    if raw not in _MODES:
        raise ConfigurationError("GENOMIQ_ENV must be development, test, or production")
    return raw


def knowledge_database_url() -> str:
    """PostgreSQL URL for the knowledge base, review queue, and reports.

    Production reads only ``KNOWLEDGE_DATABASE_URL``. Development and test
    use ``DATABASE_URL`` when that dedicated setting is absent, so existing
    local commands keep working. An explicit empty dedicated setting does
    not fall through. The gateway never uses this value.
    """
    present, value = _configured("KNOWLEDGE_DATABASE_URL")
    if present or runtime_mode() == "production":
        return value
    return _configured("DATABASE_URL")[1]


def knowledge_database_source() -> str:
    """Name of the variable that supplied the knowledge URL, or an empty string."""
    present, value = _configured("KNOWLEDGE_DATABASE_URL")
    if present:
        return "KNOWLEDGE_DATABASE_URL" if value else ""
    if runtime_mode() != "production" and _configured("DATABASE_URL")[1]:
        return "DATABASE_URL"
    return ""


def gateway_database_url() -> str:
    """Task-store URL. Development and test default to local SQLite."""
    _present, dedicated = _configured("GATEWAY_DATABASE_URL")
    if dedicated:
        return dedicated
    if runtime_mode() == "production":
        raise ConfigurationError(
            "GATEWAY_DATABASE_URL is required when GENOMIQ_ENV=production"
        )
    return GATEWAY_SQLITE_DEFAULT


def wes_wgs_database_url() -> str:
    """PostgreSQL URL for WES/WGS analysis data.

    There is no fallback to ``DATABASE_URL`` or ``KNOWLEDGE_DATABASE_URL``.
    An unset value is an empty string. Patient VCF bytes are not stored here.
    """
    _present, value = _configured("WES_WGS_DATABASE_URL")
    return value


def gene_database_path() -> Path:
    """SQLite file for the local gene cache. This is not a PostgreSQL URL."""
    raw = _setting("GENE_DATABASE_PATH")
    if raw:
        return Path(raw)
    return GENE_DATABASE_DEFAULT


def validate_database_configuration() -> None:
    """Fail closed in production and reject two stores sharing one PostgreSQL database.

    The knowledge URL may be unset in development and test. Reports then use
    the JSON knowledge base. No URL is included in the error text.
    """
    mode = runtime_mode()
    knowledge = knowledge_database_url()
    if mode == "production":
        if not knowledge or password_is_placeholder(knowledge):
            raise ConfigurationError(
                "KNOWLEDGE_DATABASE_URL is required when GENOMIQ_ENV=production"
            )
        if not knowledge.startswith("postgres"):
            raise ConfigurationError(
                "KNOWLEDGE_DATABASE_URL must be a PostgreSQL URL in production"
            )
    gateway = gateway_database_url()
    if knowledge and same_postgresql_database(knowledge, gateway):
        raise ConfigurationError(
            "The knowledge database and GATEWAY_DATABASE_URL are the same PostgreSQL database"
        )
    wes = wes_wgs_database_url()
    if not wes:
        return
    if not wes.startswith("postgres"):
        raise ConfigurationError("WES_WGS_DATABASE_URL must be a PostgreSQL URL")
    if database_identity(wes)[2] == "postgres":
        raise ConfigurationError(
            "WES_WGS_DATABASE_URL must not use the database named postgres"
        )
    if knowledge and same_postgresql_database(wes, knowledge):
        raise ConfigurationError(
            "WES_WGS_DATABASE_URL and the knowledge database are the same PostgreSQL database"
        )
    if same_postgresql_database(wes, gateway):
        raise ConfigurationError(
            "WES_WGS_DATABASE_URL and GATEWAY_DATABASE_URL are the same PostgreSQL database"
        )


def database_identity(url: str) -> tuple[str, str, str]:
    """Return ``(host, port, database)`` without credentials.

    ``localhost``, ``127.0.0.1``, and ``::1`` are one host. SQLite URLs use
    the scheme as the host so they never match a PostgreSQL identity.
    """
    parsed = urlparse((url or "").strip())
    if parsed.scheme in {"sqlite", "sqlite+aiosqlite"}:
        return ("sqlite", "", unquote(parsed.path or ""))
    host = (parsed.hostname or "").lower().strip("[]")
    if host in _LOOPBACK:
        host = "loopback"
    database = unquote((parsed.path or "").lstrip("/").split("?")[0]).lower()
    return (host, str(parsed.port or 5432), database)


def same_postgresql_database(left: str, right: str) -> bool:
    if not left.startswith("postgres") or not right.startswith("postgres"):
        return False
    return database_identity(left) == database_identity(right)


def mask_database_url(url: str) -> str:
    """Return the URL with the password replaced. SQLite has no password."""
    if "://" not in url or url.startswith("sqlite"):
        return url
    scheme, _, rest = url.partition("://")
    if "@" not in rest:
        return url
    userinfo, _, host = rest.rpartition("@")
    user = userinfo.split(":", 1)[0]
    return f"{scheme}://{user}:***@{host}"


def password_is_placeholder(url: str) -> bool:
    if "://" not in url or url.startswith("sqlite"):
        return False
    userinfo = url.split("://", 1)[1].split("@", 1)[0]
    if ":" not in userinfo:
        return True
    password = unquote(userinfo.split(":", 1)[1])
    return password in {"", "YOUR_PASSWORD"}


def _setting(name: str) -> str:
    """Process environment wins, including an explicit empty value."""
    return _configured(name)[1]


def _configured(name: str) -> tuple[bool, str]:
    """Return whether the setting is present and its stripped value.

    A name set in the process environment, even to an empty string, hides
    the file. The file is read only for that one key.
    """
    if name in os.environ:
        return True, os.environ.get(name, "").strip().strip('"').strip("'")
    return _file_entry(name)


def _file_entry(name: str) -> tuple[bool, str]:
    if not ENV_FILE.exists():
        return False, ""
    for raw in ENV_FILE.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip() == name:
            return True, value.strip().strip('"').strip("'")
    return False, ""
