"""Persist review items and record reviewer decisions.

Decisions update ``pending_changes`` only. They do not write ``kb_*`` tables
or the ClinVar and CPIC staging tables.
"""

from __future__ import annotations

import logging
import threading
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from .diff import build_diff, content_hash, jsonable
from .errors import ReviewConflict, ReviewNotFound
from .policy import disposition
from .risk import score_diff
from .schema import ensure_review_schema

logger = logging.getLogger("review_queue")

_COLUMNS = (
    "id",
    "source",
    "source_record_id",
    "change_type",
    "before_json",
    "after_json",
    "diff_json",
    "risk_score",
    "review_status",
    "content_sha256",
    "created_at",
    "reviewer_id",
    "reviewed_at",
    "base_version_id",
)

_INSERT = """
INSERT INTO pending_changes (
    source, source_record_id, change_type, before_json, after_json, diff_json,
    risk_score, review_status, content_sha256, base_version_id
) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (source, source_record_id, content_sha256)
WHERE review_status IN ('pending', 'auto_accepted')
DO NOTHING
RETURNING id::text
"""


def apply_decision(current: dict, new_status: str, reviewer_id: str, reviewed_at: datetime) -> dict:
    """Return the row after a legal decision.

    Repeating the same decision by the same reviewer is idempotent.
    A different reviewer, or a different final status, is a conflict.
    """
    reviewer = str(reviewer_id or "").strip()
    if not reviewer:
        raise ReviewConflict("Reviewer identity is required")
    if new_status not in {"approved", "rejected"}:
        raise ReviewConflict("Unsupported review decision")
    status = current.get("review_status")
    if status == new_status and current.get("reviewer_id") == reviewer:
        return current
    if status != "pending":
        raise ReviewConflict(f"Change is already {status}")
    updated = dict(current)
    updated["review_status"] = new_status
    updated["reviewer_id"] = reviewer
    updated["reviewed_at"] = reviewed_at
    return updated


def _log_decision(change_id: str, status: str, reviewer_id: str) -> None:
    logger.info(
        "review_decision change_id=%s status=%s reviewer_id=%s",
        change_id,
        status,
        reviewer_id,
    )


def enqueue_change(
    conn,
    *,
    source: str,
    source_record_id: str,
    change_type: str,
    before: dict | None,
    after: dict | None,
    diff: dict | None = None,
    content_sha256: str | None = None,
) -> str | None:
    """Insert one review item. Return its id, or None when it is a duplicate or empty.

    The same source, record, and proposed content is not inserted again while
    an open item already exists.
    """
    if source not in {"clinvar", "cpic"}:
        raise ValueError(f"Unsupported review source: {source}")
    if change_type not in {"insert", "update", "delete", "conflict"}:
        raise ValueError(f"Unsupported change type: {change_type}")
    before_json = jsonable(before) if before is not None else None
    after_json = jsonable(after) if after is not None else None
    if diff is None:
        diff = build_diff(
            before_json if isinstance(before_json, dict) else None,
            after_json if isinstance(after_json, dict) else None,
        )
    if not isinstance(diff, dict):
        diff = {"fields": {}, "malformed": True}
    if change_type == "conflict":
        diff = dict(diff)
        diff["conflict"] = True
    fields = diff.get("fields") or {}
    if change_type != "conflict" and not fields and not diff.get("malformed"):
        return None
    scored = score_diff(diff, change_type=change_type, source=source)
    status = disposition(scored, change_type)
    proposed = after_json if after_json is not None else before_json
    digest = (content_sha256 or content_hash(proposed if isinstance(proposed, dict) else {"value": proposed})).strip()
    from psycopg.types.json import Json

    from kb_version.schema import ensure_version_schema
    from kb_version.snapshot import current_version_id

    ensure_review_schema(conn)
    ensure_version_schema(conn)
    with conn.cursor() as cur:
        cur.execute(
            _INSERT,
            (
                source,
                str(source_record_id),
                change_type,
                Json(before_json) if before_json is not None else None,
                Json(after_json) if after_json is not None else None,
                Json(jsonable(diff)),
                scored["score"],
                status,
                digest,
                current_version_id(conn),
            ),
        )
        row = cur.fetchone()
    if row is None:
        return None
    return str(row[0] if not isinstance(row, dict) else row["id"])


def _row_dict(row: Any) -> dict:
    if isinstance(row, dict):
        data = {key: row[key] for key in _COLUMNS if key in row}
    else:
        data = {name: row[index] for index, name in enumerate(_COLUMNS)}
    data["id"] = str(data["id"])
    data["risk_score"] = jsonable(data["risk_score"])
    data["content_sha256"] = str(data["content_sha256"]).strip()
    for key in ("before_json", "after_json", "diff_json"):
        data[key] = jsonable(data[key])
    if data.get("base_version_id") is not None:
        data["base_version_id"] = str(data["base_version_id"])
    return data


class PostgresReviewStore:
    """Review items in the knowledge-base PostgreSQL database."""

    def __init__(self, database_url: str):
        self.database_url = database_url

    def _connect(self):
        import psycopg

        return psycopg.connect(self.database_url)

    def list_pending(self, *, limit: int, offset: int) -> list[dict]:
        sql = """
            SELECT id::text, source, source_record_id, change_type, risk_score,
                   review_status, created_at
            FROM pending_changes
            WHERE review_status = 'pending'
            ORDER BY risk_score DESC, created_at ASC, id ASC
            LIMIT %s OFFSET %s
        """
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, (limit, offset))
                rows = cur.fetchall()
        items = []
        for row in rows:
            if isinstance(row, dict):
                item = row
            else:
                item = {
                    "id": row[0],
                    "source": row[1],
                    "source_record_id": row[2],
                    "change_type": row[3],
                    "risk_score": row[4],
                    "review_status": row[5],
                    "created_at": row[6],
                }
            item["id"] = str(item["id"])
            item["risk_score"] = jsonable(item["risk_score"])
            items.append(item)
        return items

    def get(self, change_id: str) -> dict:
        self._parse_id(change_id)
        sql = """
            SELECT id::text, source, source_record_id, change_type,
                   before_json, after_json, diff_json, risk_score, review_status,
                   content_sha256, created_at, reviewer_id, reviewed_at, base_version_id
            FROM pending_changes
            WHERE id = %s
        """
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, (change_id,))
                row = cur.fetchone()
        if row is None:
            raise ReviewNotFound(change_id)
        return _row_dict(row)

    def decide(
        self,
        change_id: str,
        new_status: str,
        reviewer_id: str,
        expected_version_id: str | None = None,
    ) -> dict:
        self._parse_id(change_id)
        reviewed_at = datetime.now(timezone.utc)
        import psycopg

        from kb_version.publish import publish_approved, published_version_for_change

        try:
            with self._connect() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            SELECT id::text, source, source_record_id, change_type,
                                   before_json, after_json, diff_json, risk_score,
                                   review_status, content_sha256, created_at,
                                   reviewer_id, reviewed_at, base_version_id
                            FROM pending_changes
                            WHERE id = %s
                            FOR UPDATE
                            """,
                            (change_id,),
                        )
                        row = cur.fetchone()
                        if row is None:
                            raise ReviewNotFound(change_id)
                        current = _row_dict(row)
                        updated = apply_decision(current, new_status, reviewer_id, reviewed_at)
                        if updated is current and current.get("review_status") == "approved":
                            existing = published_version_for_change(conn, change_id)
                            if existing is not None:
                                current["knowledge_base_version_id"] = existing["id"]
                                _log_decision(change_id, "approved", reviewer_id)
                                return current
                            version = publish_approved(
                                conn, current, reviewer_id, expected_version_id
                            )
                            current["knowledge_base_version_id"] = version["id"]
                            _log_decision(change_id, "approved", reviewer_id)
                            return current
                        if updated is current:
                            _log_decision(change_id, new_status, reviewer_id)
                            return current
                        cur.execute(
                            """
                            UPDATE pending_changes
                            SET review_status = %s,
                                reviewer_id = %s,
                                reviewed_at = %s
                            WHERE id = %s
                            RETURNING id::text, source, source_record_id, change_type,
                                      before_json, after_json, diff_json, risk_score,
                                      review_status, content_sha256, created_at,
                                      reviewer_id, reviewed_at, base_version_id
                            """,
                            (updated["review_status"], updated["reviewer_id"], reviewed_at, change_id),
                        )
                        saved = _row_dict(cur.fetchone())
                        if new_status == "approved":
                            version = publish_approved(
                                conn, saved, reviewer_id, expected_version_id
                            )
                            saved["knowledge_base_version_id"] = version["id"]
                _log_decision(change_id, saved["review_status"], saved["reviewer_id"])
                return saved
        except ReviewConflict:
            raise
        except psycopg.Error as exc:
            raise RuntimeError("Could not record the review decision") from exc

    @staticmethod
    def _parse_id(change_id: str) -> None:
        try:
            UUID(str(change_id))
        except (TypeError, ValueError) as exc:
            raise ReviewNotFound(str(change_id)) from exc


class MemoryReviewStore:
    """In-memory queue for API tests. Uses the same decision rules."""

    def __init__(self):
        self.items: dict[str, dict] = {}
        self._lock = threading.Lock()

    def add(self, item: dict) -> dict:
        stored = dict(item)
        stored["id"] = str(stored["id"])
        with self._lock:
            self.items[stored["id"]] = stored
        return stored

    def list_pending(self, *, limit: int, offset: int) -> list[dict]:
        with self._lock:
            pending = [dict(item) for item in self.items.values() if item["review_status"] == "pending"]
        pending.sort(key=lambda item: (-float(item["risk_score"]), str(item["created_at"]), item["id"]))
        return pending[offset : offset + limit]

    def get(self, change_id: str) -> dict:
        with self._lock:
            item = self.items.get(str(change_id))
            if item is None:
                raise ReviewNotFound(change_id)
            return dict(item)

    def decide(
        self,
        change_id: str,
        new_status: str,
        reviewer_id: str,
        expected_version_id: str | None = None,
    ) -> dict:
        reviewed_at = datetime.now(timezone.utc)
        with self._lock:
            item = self.items.get(str(change_id))
            if item is None:
                raise ReviewNotFound(change_id)
            updated = apply_decision(item, new_status, reviewer_id, reviewed_at)
            if updated is not item:
                self.items[str(change_id)] = updated
            else:
                updated = dict(item)
        _log_decision(str(change_id), updated["review_status"], updated["reviewer_id"])
        return dict(updated)
