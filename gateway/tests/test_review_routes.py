"""The gateway exposes the review queue."""

import sys
from pathlib import Path

GATEWAY = Path(__file__).resolve().parents[1]
ROOT = GATEWAY.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(GATEWAY))

from app.main import create_app


def _paths(routes) -> set[str]:
    found: set[str] = set()
    for route in routes:
        path = getattr(route, "path", None)
        if path:
            found.add(path)
        original = getattr(route, "original_router", None)
        if original is not None:
            found.update(_paths(original.routes))
    return found


def test_review_routes_are_mounted():
    paths = _paths(create_app().routes)
    assert "/v1/review/queue" in paths
    assert "/v1/review/queue/{change_id}" in paths
    assert "/v1/review/queue/{change_id}/approve" in paths
    assert "/v1/review/queue/{change_id}/reject" in paths
    assert "/v1/knowledge_base/rollback/{version_id}" in paths
