"""Risk scores for a review diff.

The score is the sum of each matching category, once. A metadata-only change
scores 5. Metadata is not added when any clinical or unrecognized category
also matches, so a spelling tweak cannot hide a classification change.

Baseline weights:

===============================  =====
Change                             Score
===============================  =====
Benign to Pathogenic                  50
Other clinical classification         50
Recommendation text                   40
Gene-drug relationship                40
Evidence level                        30
Cross-source conflict                 30
Unrecognized field                    30
Metadata only (formatting/spelling)    5
===============================  =====

``clinical_classification`` is the weight for a ``clinical_significance``
change that is not the Benign/Likely benign to Pathogenic/Likely pathogenic
transition. It uses the same weight so those changes stay in manual review.

An unrecognized field is never scored as metadata. A missing or malformed
diff scores as unrecognized. Scoring does not read or write the database.

Add a category by extending ``WEIGHTS`` and the matcher in ``score_diff``.
"""

from __future__ import annotations

from typing import Any

WEIGHTS: dict[str, int] = {
    "benign_to_pathogenic": 50,
    "clinical_classification": 50,
    "recommendation_text": 40,
    "gene_drug": 40,
    "evidence_level": 30,
    "conflict": 30,
    "unclassified": 30,
    "metadata": 5,
}

_BENIGN = {"benign", "likely benign"}
_PATHOGENIC = {"pathogenic", "likely pathogenic"}

_CLASSIFICATION = {"clinicalsignificance"}
_RECOMMENDATION = {"recommendation", "recommendationtext", "drugrecommendation"}
_DRUG = {"drugname", "drug", "drugs", "lookupkey", "guidelinename"}
_GENE = {"genesymbol", "gene", "genes"}
_EVIDENCE = {"evidencelevel", "levelofevidence", "reviewstatus"}
_METADATA = {"sourceretrievedat", "formatting", "spelling", "contentsha256"}


def _leaf(field_name: str) -> str:
    leaf = str(field_name).split(".")[-1]
    return "".join(ch for ch in leaf.lower() if ch.isalnum())


def _bucket(value: Any) -> str:
    text = " ".join(str(value or "").strip().lower().replace("_", " ").replace("-", " ").split())
    if text in _BENIGN:
        return "benign"
    if text in _PATHOGENIC:
        return "pathogenic"
    return ""


def _add(found: list[str], category: str) -> None:
    if category not in found:
        found.append(category)


def score_diff(diff: Any, *, change_type: str = "update", source: str | None = None) -> dict:
    """Return ``{"score": int, "categories": [str, ...]}``.

    Categories are listed in ``WEIGHTS`` order. The score is their sum.
    """
    if not isinstance(diff, dict):
        return {"score": WEIGHTS["unclassified"], "categories": ["unclassified"]}
    fields = diff.get("fields", {})
    if fields is None:
        fields = {}
    if not isinstance(fields, dict):
        return {"score": WEIGHTS["unclassified"], "categories": ["unclassified"]}

    found: list[str] = []
    if change_type == "conflict" or diff.get("conflict") is True:
        _add(found, "conflict")

    for name, change in fields.items():
        if not isinstance(change, dict) or ("before" not in change and "after" not in change):
            _add(found, "unclassified")
            continue
        leaf = _leaf(str(name))
        before = change.get("before")
        after = change.get("after")
        if leaf in _CLASSIFICATION or leaf == "conflict" or leaf == "crosssourceconflict":
            if leaf in {"conflict", "crosssourceconflict"}:
                _add(found, "conflict")
                continue
            if _bucket(before) == "benign" and _bucket(after) == "pathogenic":
                _add(found, "benign_to_pathogenic")
            else:
                _add(found, "clinical_classification")
            continue
        if leaf in _RECOMMENDATION:
            _add(found, "recommendation_text")
            continue
        if leaf in _DRUG or (source == "cpic" and leaf in _GENE):
            _add(found, "gene_drug")
            continue
        if leaf in _EVIDENCE:
            _add(found, "evidence_level")
            continue
        if leaf in _METADATA:
            _add(found, "metadata")
            continue
        _add(found, "unclassified")

    if any(category != "metadata" for category in found):
        found = [category for category in found if category != "metadata"]
    ordered = [name for name in WEIGHTS if name in found]
    score = sum(WEIGHTS[name] for name in ordered)
    return {"score": score, "categories": ordered}
