"""Which changes may skip the manual queue.

Nothing in this module writes to the clinical knowledge base. ``auto_accepted``
means the item is not waiting for a reviewer. It is not publication.

Only an all-metadata diff whose score is below 10 is auto-accepted. Every
clinical category, every conflict, every unrecognized field, and any uncertain
diff stays ``pending``.
"""

from __future__ import annotations

MANUAL_CATEGORIES = frozenset(
    {
        "benign_to_pathogenic",
        "clinical_classification",
        "recommendation_text",
        "gene_drug",
        "evidence_level",
        "conflict",
        "unclassified",
    }
)


def disposition(scored: dict, change_type: str) -> str:
    """``pending`` or ``auto_accepted``. Never a license to publish."""
    categories = [str(item) for item in (scored.get("categories") or [])]
    try:
        score = int(scored.get("score") or 0)
    except (TypeError, ValueError):
        return "pending"
    if change_type == "conflict" or "conflict" in categories:
        return "pending"
    if any(category in MANUAL_CATEGORIES for category in categories):
        return "pending"
    if categories == ["metadata"] and score < 10:
        return "auto_accepted"
    return "pending"
