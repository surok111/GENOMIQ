"""Remove versions created by tests and restore the previous current pointer."""

from __future__ import annotations


def delete_versions_for_sources(conn, source_record_ids: list[str]) -> None:
    """Delete publication versions for these source ids. The baseline stays."""
    if not source_record_ids:
        return
    with conn.cursor() as cur:
        cur.execute("SELECT to_regclass('public.kb_version')")
        if cur.fetchone()[0] is None:
            return
        cur.execute(
            """
            SELECT id::text, parent_version_id::text
            FROM kb_version
            WHERE source_record_id = ANY(%s)
              AND kind <> 'baseline'
            """,
            (source_record_ids,),
        )
        rows = cur.fetchall()
        if not rows:
            return
        deleting = {row[0] for row in rows}
        parents = {row[0]: row[1] for row in rows}
        cur.execute("SELECT version_id::text FROM kb_current WHERE singleton = 1")
        current = cur.fetchone()
        current_id = str(current[0]) if current else None
        restored = current_id
        seen = set()
        while restored in deleting and restored not in seen:
            seen.add(restored)
            restored = parents.get(restored)
        if current_id in deleting:
            if restored:
                cur.execute(
                    "UPDATE kb_current SET version_id = %s WHERE singleton = 1",
                    (restored,),
                )
            else:
                cur.execute("DELETE FROM kb_current WHERE singleton = 1")
        cur.execute(
            "UPDATE kb_version SET parent_version_id = NULL WHERE id = ANY(%s::uuid[])",
            (list(deleting),),
        )
        cur.execute("DELETE FROM kb_audit WHERE version_id = ANY(%s::uuid[])", (list(deleting),))
        cur.execute(
            "DELETE FROM kb_published_record WHERE version_id = ANY(%s::uuid[])",
            (list(deleting),),
        )
        cur.execute(
            """
            DELETE FROM kb_snapshot_entity
            WHERE version_id = ANY(%s::uuid[])
              AND version_id IN (
                  SELECT id FROM kb_version
                  WHERE id = ANY(%s::uuid[]) AND snapshot_version_id = id
              )
            """,
            (list(deleting), list(deleting)),
        )
        cur.execute("DELETE FROM kb_version WHERE id = ANY(%s::uuid[])", (list(deleting),))
