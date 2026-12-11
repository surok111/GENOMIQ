"""Rollback endpoint. Publication happens inside review approval."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from review_queue.api import knowledge_database_url, require_reviewer

from .errors import PublicationConflict, VersionNotFound
from .publish import rollback_to

router = APIRouter(prefix="/v1/knowledge_base", tags=["knowledge-base"])


class RollbackService:
    def __init__(self, database_url: str):
        self.database_url = database_url

    def rollback(self, version_id: str, reviewer_id: str) -> dict:
        import psycopg

        with psycopg.connect(self.database_url) as conn:
            with conn.transaction():
                saved = rollback_to(conn, version_id, reviewer_id)
        return {
            "knowledge_base_version_id": saved["id"],
            "rolled_back_to": saved["rolled_back_to"],
            "parent_version_id": saved["parent_version_id"],
            "version_number": saved["version_number"],
            "reviewer_id": saved["reviewer_id"],
            "kind": saved["kind"],
        }


def get_rollback_service() -> RollbackService:
    url = knowledge_database_url()
    if not url:
        raise HTTPException(status_code=503, detail="Knowledge base database is not configured")
    return RollbackService(url)


@router.post("/rollback/{version_id}")
def rollback_version(
    version_id: str,
    reviewer_id: str = Depends(require_reviewer),
    service: RollbackService = Depends(get_rollback_service),
) -> dict:
    """Restore an older published snapshot as a new version. History is kept."""
    try:
        return service.rollback(version_id, reviewer_id)
    except VersionNotFound:
        raise HTTPException(status_code=404, detail="Knowledge base version not found") from None
    except PublicationConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None
