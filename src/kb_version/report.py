"""Pin one knowledge-base version for a whole report.

The default path still loads the live knowledge base. An explicit version id
loads that version's snapshot and does not read staging or the review queue.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from .errors import InvalidVersionId, VersionNotFound
from .snapshot import current_version_id, load_versioned_base, snapshot_hash


def canonical_version_id(version_id: str | None) -> str | None:
    """Return a version UUID, or None when the caller omitted the argument.

    A supplied empty value is rejected. It is not treated as the live report.
    """
    if version_id is None:
        return None
    text = str(version_id).strip()
    if not text:
        raise InvalidVersionId("Knowledge base version id is empty")
    try:
        return str(uuid.UUID(text))
    except ValueError as exc:
        raise InvalidVersionId("Knowledge base version id is not a UUID") from exc


def resolve_report_base(version_id: str | None = None, *, database_url: str | None = None, json_path: str | None = None):
    """Return ``(base, version_id, snapshot_id, generated_at, snapshot_hash)``.

    ``version_id`` and ``snapshot_id`` for a historical report come from the
    loaded ``kb_version`` row. ``snapshot_hash`` is the digest of the snapshot
    entities loaded for that row, computed on the same connection. Both
    snapshot fields are None when the live tables were read instead.
    """
    generated_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    requested = canonical_version_id(version_id)
    if requested is not None:
        if not database_url:
            raise VersionNotFound(requested)
        import psycopg

        with psycopg.connect(database_url) as conn:
            base, version = load_versioned_base(conn, requested)
            physical = version.get("snapshot_version_id")
            digest = snapshot_hash(conn, physical) if physical else None
        return base, version["id"], physical, generated_at, digest

    from interpreter import load_base

    base = load_base(json_path) if json_path else load_base()
    pinned = "unversioned"
    if database_url:
        import psycopg

        try:
            with psycopg.connect(database_url) as conn:
                found = current_version_id(conn)
            if found:
                pinned = found
        except Exception:
            pinned = "unversioned"
    return base, pinned, None, generated_at, None
