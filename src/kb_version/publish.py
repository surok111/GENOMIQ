"""Publish one approved review item, or roll back to an older version.

Both operations lock the current-version row, write the new version, and
commit only when the caller commits. A failure leaves the previous version
in place.
"""

from __future__ import annotations

import uuid
from typing import Any

from psycopg.types.json import Json

from .errors import PublicationConflict, VersionNotFound
from .snapshot import (
    _audit,
    _insert_version,
    _lock,
    _next_number,
    _set_current,
    apply_entity,
    copy_snapshot,
    current_version_id,
    ensure_baseline,
    entity_from_change,
    get_version,
    snapshot_hash,
)

def published_version_for_change(conn, change_id: str) -> dict | None:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id::text FROM kb_version WHERE pending_change_id = %s
            """,
            (change_id,),
        )
        row = cur.fetchone()
    if row is None:
        return None
    return get_version(conn, str(row[0]))


def _copy_published(conn, source_version_id: str | None, dest_version_id: str) -> None:
    if not source_version_id:
        return
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO kb_published_record (
                version_id, source, source_record_id, change_type, present, payload, content_sha256
            )
            SELECT %s, source, source_record_id, change_type, present, payload, content_sha256
            FROM kb_published_record
            WHERE version_id = %s
            """,
            (dest_version_id, source_version_id),
        )


def _overlay_record(conn, version_id: str, change: dict) -> None:
    present = change.get("change_type") != "delete"
    payload = change.get("after_json") if present else change.get("before_json")
    digest = str(change.get("content_sha256") or "").strip() or "0" * 64
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO kb_published_record (
                version_id, source, source_record_id, change_type, present, payload, content_sha256
            ) VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (version_id, source, source_record_id)
            DO UPDATE SET
                change_type = EXCLUDED.change_type,
                present = EXCLUDED.present,
                payload = EXCLUDED.payload,
                content_sha256 = EXCLUDED.content_sha256
            """,
            (
                version_id,
                change["source"],
                str(change["source_record_id"]),
                change["change_type"],
                present,
                Json(payload) if payload is not None else None,
                digest,
            ),
        )


def publish_approved(
    conn,
    change: dict,
    reviewer_id: str,
    expected_version_id: str | None = None,
) -> dict:
    """Publish ``change`` onto a new version. The caller owns the transaction."""
    if change.get("review_status") != "approved":
        raise PublicationConflict("Only an approved change can be published")
    _lock(conn)
    existing = published_version_for_change(conn, str(change["id"]))
    if existing is not None:
        return existing
    ensure_baseline(conn, reviewer_id=reviewer_id, already_locked=True)
    with conn.cursor() as cur:
        cur.execute("SELECT version_id::text FROM kb_current WHERE singleton = 1 FOR UPDATE")
        current_id = str(cur.fetchone()[0])
    if expected_version_id and str(expected_version_id) != current_id:
        raise PublicationConflict("Knowledge base version is stale")
    base_version_id = change.get("base_version_id")
    if base_version_id and str(base_version_id) != current_id:
        raise PublicationConflict("Approval is stale relative to the current knowledge base version")

    parent = get_version(conn, current_id)
    version_id = str(uuid.uuid4())
    entity = entity_from_change(change)
    snapshot_id = version_id if entity is not None else parent["snapshot_version_id"]
    _insert_version(
        conn,
        {
            "id": version_id,
            "version_number": _next_number(conn),
            "parent_version_id": current_id,
            "snapshot_version_id": snapshot_id,
            "reviewer_id": reviewer_id,
            "kind": "publication",
            "source": change.get("source"),
            "source_record_id": str(change.get("source_record_id") or ""),
            "pending_change_id": str(change["id"]),
        },
    )
    if entity is not None:
        copy_snapshot(conn, parent["snapshot_version_id"], version_id)
        apply_entity(conn, version_id, entity)
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE kb_version SET content_sha256 = %s WHERE id = %s",
                (snapshot_hash(conn, version_id), version_id),
            )
    _copy_published(conn, current_id, version_id)
    _overlay_record(conn, version_id, change)
    _audit(
        conn,
        version_id=version_id,
        action="publish",
        reviewer_id=reviewer_id,
        source=change.get("source"),
        source_record_id=str(change.get("source_record_id") or ""),
        entity_type="source_record",
        entity_key=f"{change.get('source')}:{change.get('source_record_id')}",
        change_type=change.get("change_type"),
        before=None,
        after={"pending_change_id": str(change["id"])},
    )
    if entity is not None:
        _audit(
            conn,
            version_id=version_id,
            action="publish",
            reviewer_id=reviewer_id,
            source=change.get("source"),
            source_record_id=str(change.get("source_record_id") or ""),
            entity_type=str(entity.get("entity_type")),
            entity_key=str(entity.get("entity_id")),
            change_type=str(entity.get("op") or change.get("change_type")),
            before=change.get("before_json"),
            after=change.get("after_json"),
        )
    _set_current(conn, version_id)
    saved = get_version(conn, version_id)
    if saved is None:
        raise RuntimeError("Published version could not be read back")
    return saved


def rollback_to(conn, version_id: str, reviewer_id: str) -> dict:
    """Point the current version at a new rollback version. History is kept."""
    reviewer = str(reviewer_id or "").strip()
    if not reviewer:
        raise PublicationConflict("Reviewer identity is required")
    _lock(conn)
    target = get_version(conn, version_id)
    if target is None:
        raise VersionNotFound(version_id)
    with conn.cursor() as cur:
        cur.execute("SELECT version_id::text FROM kb_current WHERE singleton = 1 FOR UPDATE")
        row = cur.fetchone()
    if row is None:
        raise PublicationConflict("Knowledge base has no current version")
    current_id = str(row[0])
    new_id = str(uuid.uuid4())
    _insert_version(
        conn,
        {
            "id": new_id,
            "version_number": _next_number(conn),
            "parent_version_id": current_id,
            "snapshot_version_id": target["snapshot_version_id"],
            "reviewer_id": reviewer,
            "kind": "rollback",
            "source": "rollback",
            "source_record_id": version_id,
            "rolled_back_to": version_id,
        },
    )
    _copy_published(conn, version_id, new_id)
    _audit(
        conn,
        version_id=new_id,
        action="rollback",
        reviewer_id=reviewer,
        source="rollback",
        source_record_id=version_id,
        entity_type="knowledge_base",
        entity_key=version_id,
        change_type="rollback",
        before={"current_version_id": current_id},
        after={"rolled_back_to": version_id},
    )
    _set_current(conn, new_id)
    saved = get_version(conn, new_id)
    if saved is None:
        raise RuntimeError("Rollback version could not be read back")
    return saved


def version_exists(conn, version_id: str) -> bool:
    return get_version(conn, version_id) is not None
