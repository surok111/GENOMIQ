"""Forward-only PostgreSQL migrations for the knowledge base."""

from .migrate import MigrationError, head_version, status, upgrade

__all__ = ["MigrationError", "head_version", "status", "upgrade"]
