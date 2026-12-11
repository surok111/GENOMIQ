"""Review HTTP API.

The reviewer id comes from the API key map in ``REVIEWER_API_KEYS``.
Approving a change publishes it in the same database transaction.
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException, Query

from .errors import ReviewConflict, ReviewNotFound
from .queue import PostgresReviewStore

router = APIRouter(prefix="/v1/review", tags=["review"])
_ROOT = Path(__file__).resolve().parents[2]


def _env_file_value(name: str) -> str:
    path = _ROOT / ".env"
    if not path.is_file():
        return ""
    target = name.lower()
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip().lower() == target:
            return value.strip().strip('"').strip("'")
    return ""


def _postgres_url(value: str) -> str:
    url = (value or "").strip()
    if not url.startswith(("postgresql://", "postgres://")):
        return ""
    if "YOUR_PASSWORD" in url:
        return ""
    return url


def knowledge_database_url() -> str:
    """PostgreSQL URL for the review queue, not the gateway task database.

    Production uses only ``KNOWLEDGE_DATABASE_URL``. Development and test use
    ``DATABASE_URL`` when the dedicated setting is absent.
    """
    from dbconfig import knowledge_database_url as configured

    return _postgres_url(configured())


def reviewer_keys() -> dict[str, str]:
    """Map of API key to reviewer id. The key itself is never returned."""
    raw = (os.getenv("REVIEWER_API_KEYS") or _env_file_value("REVIEWER_API_KEYS")).strip()
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    if not isinstance(data, dict):
        return {}
    return {str(key): str(value).strip() for key, value in data.items() if str(value).strip()}


def get_review_store() -> PostgresReviewStore:
    url = knowledge_database_url()
    if not url:
        raise HTTPException(status_code=503, detail="Review queue database is not configured")
    return PostgresReviewStore(url)


def require_reviewer(
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> str:
    """Return the reviewer id for this request."""
    if not x_api_key:
        raise HTTPException(status_code=401, detail="Reviewer authentication required")
    reviewer_id = reviewer_keys().get(x_api_key)
    if not reviewer_id:
        raise HTTPException(status_code=401, detail="Reviewer authentication required")
    return reviewer_id


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


def _summary(item: dict) -> dict:
    return {
        "id": str(item["id"]),
        "source": item["source"],
        "source_record_id": item["source_record_id"],
        "change_type": item["change_type"],
        "risk_score": item["risk_score"],
        "review_status": item["review_status"],
        "created_at": _iso(item["created_at"]),
    }


def _detail(item: dict) -> dict:
    body = _summary(item)
    body.update(
        {
            "before_json": item.get("before_json"),
            "after_json": item.get("after_json"),
            "diff_json": item.get("diff_json"),
            "content_sha256": str(item.get("content_sha256") or "").strip(),
            "reviewer_id": item.get("reviewer_id"),
            "reviewed_at": _iso(item.get("reviewed_at")),
        }
    )
    if item.get("knowledge_base_version_id"):
        body["knowledge_base_version_id"] = str(item["knowledge_base_version_id"])
    return body


@router.get("/queue")
def list_queue(
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    _reviewer: str = Depends(require_reviewer),
    store=Depends(get_review_store),
) -> dict:
    """Pending changes, highest risk first."""
    items = store.list_pending(limit=limit, offset=offset)
    return {"items": [_summary(item) for item in items], "limit": limit, "offset": offset}


@router.get("/queue/{change_id}")
def get_queue_item(
    change_id: str,
    _reviewer: str = Depends(require_reviewer),
    store=Depends(get_review_store),
) -> dict:
    try:
        return _detail(store.get(change_id))
    except ReviewNotFound:
        raise HTTPException(status_code=404, detail="Review item not found") from None


def _decide(store, change_id: str, status: str, reviewer_id: str, expected_version_id: str | None = None) -> dict:
    try:
        return _detail(store.decide(change_id, status, reviewer_id, expected_version_id))
    except ReviewNotFound:
        raise HTTPException(status_code=404, detail="Review item not found") from None
    except ReviewConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None


@router.post("/queue/{change_id}/approve")
def approve_change(
    change_id: str,
    reviewer_id: str = Depends(require_reviewer),
    store=Depends(get_review_store),
    expected_version_id: Annotated[str | None, Query()] = None,
) -> dict:
    """Approve a pending change and publish it. Publication failure rolls the approval back."""
    return _decide(store, change_id, "approved", reviewer_id, expected_version_id)


@router.post("/queue/{change_id}/reject")
def reject_change(
    change_id: str,
    reviewer_id: str = Depends(require_reviewer),
    store=Depends(get_review_store),
) -> dict:
    """Mark a pending change rejected and keep its snapshots."""
    return _decide(store, change_id, "rejected", reviewer_id)
