"""Register source changes without changing how those changes are detected.

ClinVar still updates only when ``content_sha256`` changes. CPIC guidelines
still update only when the version increases. Unchanged records are not queued.
"""

from __future__ import annotations

from typing import Any

from .queue import enqueue_change


def clinvar_source_id(variation_id: int) -> str:
    return str(variation_id)


def guideline_source_id(guideline_id: int) -> str:
    return f"guideline:{guideline_id}"


def recommendation_source_id(recommendation_id: int) -> str:
    return f"recommendation:{recommendation_id}"


def _mapping(row: Any, names: tuple[str, ...]) -> dict:
    if isinstance(row, dict):
        return {name: row.get(name) for name in names}
    return {name: row[index] for index, name in enumerate(names)}


_GUIDELINE_COLUMNS = (
    "id",
    "version",
    "clinpgxid",
    "name",
    "url",
    "publication_pmid",
    "publication_year",
    "raw_payload",
)

_RECOMMENDATION_COLUMNS = (
    "recommendationid",
    "lookupkey",
    "drugname",
    "guidelinename",
    "guidelineurl",
    "raw_payload",
)


def load_guideline_snapshot(conn, guideline_id: int) -> dict | None:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, version, clinpgxid, name, url,
                   publication_pmid, publication_year, raw_payload
            FROM cpic_guideline
            WHERE id = %s
            """,
            (guideline_id,),
        )
        row = cur.fetchone()
    if row is None:
        return None
    return _mapping(row, _GUIDELINE_COLUMNS)


def load_recommendation_snapshot(conn, recommendation_id: int) -> dict | None:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT recommendationid, lookupkey, drugname, guidelinename,
                   guidelineurl, raw_payload
            FROM cpic_recommendation
            WHERE recommendationid = %s
            """,
            (recommendation_id,),
        )
        row = cur.fetchone()
    if row is None:
        return None
    return _mapping(row, _RECOMMENDATION_COLUMNS)


def record_clinvar_change(
    conn,
    *,
    variation_id: int,
    change_type: str,
    before: dict | None,
    after: dict | None,
    content_sha256: str,
) -> str | None:
    return enqueue_change(
        conn,
        source="clinvar",
        source_record_id=clinvar_source_id(variation_id),
        change_type=change_type,
        before=before,
        after=after,
        content_sha256=content_sha256,
    )


def record_cpic_guideline(conn, *, change_type: str, before: dict | None, after: dict) -> str | None:
    return enqueue_change(
        conn,
        source="cpic",
        source_record_id=guideline_source_id(int(after["id"])),
        change_type=change_type,
        before=before,
        after=after,
    )


def record_cpic_recommendation(conn, *, change_type: str, before: dict | None, after: dict) -> str | None:
    return enqueue_change(
        conn,
        source="cpic",
        source_record_id=recommendation_source_id(int(after["recommendationid"])),
        change_type=change_type,
        before=before,
        after=after,
    )


def record_cpic_recommendation_deletes(conn, rows: list[Any]) -> None:
    for row in rows:
        snapshot = _mapping(row, _RECOMMENDATION_COLUMNS)
        enqueue_change(
            conn,
            source="cpic",
            source_record_id=recommendation_source_id(int(snapshot["recommendationid"])),
            change_type="delete",
            before=snapshot,
            after=None,
        )
