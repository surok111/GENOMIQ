"""Baseline snapshot and copy-on-write entity edits.

Live ``kb_*`` rows are read once. Later versions point at that snapshot until
an approved change names a clinical entity. That edit is applied to a new
snapshot copy, not to the live row.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from typing import Any

from psycopg.types.json import Json

from .identity import relation_key
from .schema import ensure_version_schema

_LOCK = 874521
_ENTITY_TYPES = ("group", "gene", "section", "genotype", "pgx", "recommendation")

_SNAPSHOTS = {
    "group": """
        SELECT id::text, jsonb_build_object(
            'id', id, 'ord', ord, 'group_name', group_name, 'source_file', source_file,
            'intro', intro, 'interactions', interactions
        ) FROM kb_groups ORDER BY ord, id
    """,
    "gene": """
        SELECT id::text, jsonb_build_object(
            'id', id, 'group_id', group_id, 'ord', ord, 'gene_num', gene_num,
            'gene_name', gene_name, 'header', header, 'intro', intro
        ) FROM kb_genes ORDER BY ord, id
    """,
    "section": """
        SELECT id::text, jsonb_build_object(
            'id', id, 'gene_id', gene_id, 'ord', ord, 'code', code,
            'title', title, 'body_text', body_text
        ) FROM kb_sections ORDER BY ord, id
    """,
    "genotype": """
        SELECT id::text, jsonb_build_object(
            'id', id, 'section_id', section_id, 'table_ord', table_ord, 'row_ord', row_ord,
            'headers', headers, 'genotype', genotype, 'phenotype', phenotype,
            'risk', risk, 'acmg', acmg, 'row_data', row_data
        ) FROM kb_genotypes ORDER BY table_ord, row_ord, id
    """,
    "pgx": """
        SELECT id::text, jsonb_build_object(
            'id', id, 'section_id', section_id, 'table_ord', table_ord, 'row_ord', row_ord,
            'headers', headers, 'row_data', row_data
        ) FROM kb_pgx ORDER BY table_ord, row_ord, id
    """,
    "recommendation": """
        SELECT id::text, jsonb_build_object(
            'id', id, 'section_id', section_id, 'ord', ord, 'body', body
        ) FROM kb_recommendations ORDER BY ord, id
    """,
}


def _lock(conn) -> None:
    with conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(%s)", (_LOCK,))


def _next_number(conn) -> int:
    with conn.cursor() as cur:
        cur.execute("SELECT COALESCE(MAX(version_number), 0) + 1 FROM kb_version")
        return int(cur.fetchone()[0])


def current_version_id(conn) -> str | None:
    """Return the published current version, or None when versioning is unused."""
    ensure_version_schema(conn)
    with conn.cursor() as cur:
        cur.execute("SELECT to_regclass('public.kb_current')")
        if cur.fetchone()[0] is None:
            return None
        cur.execute("SELECT version_id::text FROM kb_current WHERE singleton = 1")
        row = cur.fetchone()
    if row is None or row[0] is None:
        return None
    return str(row[0])


def _insert_version(conn, row: dict) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO kb_version (
                id, version_number, parent_version_id, snapshot_version_id,
                reviewer_id, kind, source, source_record_id, pending_change_id,
                rolled_back_to, content_sha256
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                row["id"],
                row["version_number"],
                row.get("parent_version_id"),
                row["snapshot_version_id"],
                row.get("reviewer_id"),
                row["kind"],
                row.get("source"),
                row.get("source_record_id"),
                row.get("pending_change_id"),
                row.get("rolled_back_to"),
                row.get("content_sha256"),
            ),
        )


def _set_current(conn, version_id: str) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO kb_current (singleton, version_id)
            VALUES (1, %s)
            ON CONFLICT (singleton) DO UPDATE SET version_id = EXCLUDED.version_id
            """,
            (version_id,),
        )


def snapshot_hash(conn, version_id: str) -> str:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT entity_type, entity_id, payload
            FROM kb_snapshot_entity
            WHERE version_id = %s
            ORDER BY entity_type, entity_id
            """,
            (version_id,),
        )
        rows = [(row[0], row[1], row[2]) for row in cur.fetchall()]
    encoded = json.dumps(rows, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def ensure_baseline(conn, *, reviewer_id: str | None = None, already_locked: bool = False) -> str:
    """Copy the live knowledge base into version 1 once. Live rows are not updated."""
    ensure_version_schema(conn)
    if not already_locked:
        _lock(conn)
    current = current_version_id(conn)
    if current:
        return current
    version_id = str(uuid.uuid4())
    _insert_version(
        conn,
        {
            "id": version_id,
            "version_number": _next_number(conn),
            "parent_version_id": None,
            "snapshot_version_id": version_id,
            "reviewer_id": reviewer_id,
            "kind": "baseline",
            "source": "baseline",
            "source_record_id": "kb",
        },
    )
    with conn.cursor() as cur:
        for entity_type, query in _SNAPSHOTS.items():
            cur.execute(query)
            fetched = cur.fetchall()
            if not fetched:
                continue
            cur.executemany(
                """
                INSERT INTO kb_snapshot_entity (version_id, entity_type, entity_id, payload)
                VALUES (%s, %s, %s, %s)
                """,
                [(version_id, entity_type, entity_id, Json(payload)) for entity_id, payload in fetched],
            )
        cur.execute(
            "UPDATE kb_version SET content_sha256 = %s WHERE id = %s",
            (snapshot_hash(conn, version_id), version_id),
        )
    _set_current(conn, version_id)
    _audit(
        conn,
        version_id=version_id,
        action="baseline",
        reviewer_id=reviewer_id,
        source="baseline",
        source_record_id="kb",
        entity_type="knowledge_base",
        entity_key=version_id,
        change_type="insert",
        before=None,
        after={"entities": "kb_* snapshot"},
    )
    return version_id


def _audit(conn, **kwargs) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO kb_audit (
                id, version_id, action, reviewer_id, source, source_record_id,
                entity_type, entity_key, change_type, before_json, after_json
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                str(uuid.uuid4()),
                kwargs["version_id"],
                kwargs["action"],
                kwargs.get("reviewer_id"),
                kwargs.get("source"),
                kwargs.get("source_record_id"),
                kwargs["entity_type"],
                kwargs["entity_key"],
                kwargs.get("change_type"),
                Json(kwargs.get("before")) if kwargs.get("before") is not None else None,
                Json(kwargs.get("after")) if kwargs.get("after") is not None else None,
            ),
        )


def copy_snapshot(conn, source_version_id: str, dest_version_id: str) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO kb_snapshot_entity (version_id, entity_type, entity_id, payload)
            SELECT %s, entity_type, entity_id, payload
            FROM kb_snapshot_entity
            WHERE version_id = %s
            """,
            (dest_version_id, source_version_id),
        )


def apply_entity(conn, version_id: str, entity: dict) -> None:
    """Insert, update, or delete one entity inside a version snapshot."""
    entity_type = str(entity.get("entity_type") or "")
    entity_id = str(entity.get("entity_id") or "")
    op = str(entity.get("op") or entity.get("change_type") or "")
    if entity_type not in _ENTITY_TYPES or not entity_id or op not in {"insert", "update", "delete"}:
        raise ValueError("kb_entity must name a clinical table, an id, and insert, update, or delete")
    payload = entity.get("payload")
    if op != "delete" and not isinstance(payload, dict):
        raise ValueError("kb_entity insert and update require a payload object")
    with conn.cursor() as cur:
        if op == "delete":
            cur.execute(
                """
                DELETE FROM kb_snapshot_entity
                WHERE version_id = %s AND entity_type = %s AND entity_id = %s
                """,
                (version_id, entity_type, entity_id),
            )
            return
        stored = dict(payload)
        stored["id"] = stored.get("id", entity_id)
        cur.execute(
            """
            INSERT INTO kb_snapshot_entity (version_id, entity_type, entity_id, payload)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (version_id, entity_type, entity_id)
            DO UPDATE SET payload = EXCLUDED.payload
            """,
            (version_id, entity_type, entity_id, Json(stored)),
        )


def validate_snapshot_entities(grouped: dict[str, list[dict]]) -> None:
    """Reject a snapshot that would drop clinical records during assembly.

    A collection may be empty. A record whose parent is missing is an error.
    """
    from .errors import SnapshotIntegrityError

    problems: list[str] = []

    def parent_ids(entity_type: str) -> set:
        found: set = set()
        seen: set = set()
        for index, row in enumerate(grouped.get(entity_type) or []):
            label = f"{entity_type}:{index}"
            if not isinstance(row, dict):
                problems.append(f"{label} payload is not an object")
                continue
            ident = relation_key(row.get("id"))
            if ident is None:
                problems.append(f"{label} missing id")
                continue
            if ident in seen:
                problems.append(f"{entity_type}:{ident} duplicate id")
                continue
            seen.add(ident)
            found.add(ident)
        return found

    def require_parent(entity_type: str, parent_key: str, parents: set, parent_name: str) -> None:
        for index, row in enumerate(grouped.get(entity_type) or []):
            if not isinstance(row, dict):
                problems.append(f"{entity_type}:{index} payload is not an object")
                continue
            ident = relation_key(row.get("id"))
            label = f"{entity_type}:{ident if ident is not None else index}"
            parent = relation_key(row.get(parent_key))
            if parent is None or parent not in parents:
                shown = "missing" if parent is None else parent
                problems.append(f"{label} {parent_key} {shown} is not in {parent_name}")

    group_ids = parent_ids("group")
    gene_ids = parent_ids("gene")
    section_ids = parent_ids("section")
    require_parent("gene", "group_id", group_ids, "groups")
    require_parent("section", "gene_id", gene_ids, "genes")
    for entity_type in ("genotype", "pgx", "recommendation"):
        require_parent(entity_type, "section_id", section_ids, "sections")
    if problems:
        preview = "; ".join(problems[:20])
        extra = len(problems) - 20
        if extra > 0:
            preview = f"{preview}; {extra} more"
        raise SnapshotIntegrityError(f"Knowledge base snapshot is incomplete: {preview}")


def _assembled_child_counts(base: list[dict]) -> tuple[int, int, int, int, int]:
    genes = sections = genotypes = pgx = recommendations = 0
    for group in base:
        for gene in group.get("genes") or []:
            genes += 1
            for section in gene.get("sections") or []:
                sections += 1
                for table in section.get("tables") or []:
                    genotypes += len(table.get("rows") or [])
                for table in section.get("pharmacogenomics") or []:
                    pgx += len(table.get("rows") or [])
                recommendations += len(section.get("bullets") or [])
    return genes, sections, genotypes, pgx, recommendations


def _reject_dropped_records(grouped: dict[str, list[dict]], base: list[dict]) -> None:
    """Fail when assembly drops a record that validation accepted."""
    from .errors import SnapshotIntegrityError

    expected = (
        len(grouped.get("gene") or []),
        len(grouped.get("section") or []),
        len(grouped.get("genotype") or []),
        len(grouped.get("pgx") or []),
        len(grouped.get("recommendation") or []),
    )
    if _assembled_child_counts(base) != expected:
        raise SnapshotIntegrityError(
            "Knowledge base snapshot dropped records after validation"
        )


def load_entities(conn, version_id: str) -> dict[str, list[dict]]:
    grouped = {name: [] for name in _ENTITY_TYPES}
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT entity_type, payload
            FROM kb_snapshot_entity
            WHERE version_id = %s
            ORDER BY entity_type, entity_id
            """,
            (version_id,),
        )
        for entity_type, payload in cur.fetchall():
            grouped[entity_type].append(payload)
    return grouped


def load_versioned_base(conn, version_id: str) -> tuple[list[dict], dict]:
    """Return the matcher document and the version row that selected its snapshot."""
    from interpreter import _base_from_pg

    from .errors import VersionNotFound

    version = get_version(conn, version_id)
    if version is None:
        raise VersionNotFound(version_id)
    grouped = load_entities(conn, version["snapshot_version_id"])
    if not any(grouped.values()):
        raise VersionNotFound(version_id)
    validate_snapshot_entities(grouped)
    base = _base_from_pg(
        grouped["group"],
        grouped["gene"],
        grouped["section"],
        grouped["genotype"],
        grouped["pgx"],
        grouped["recommendation"],
    )
    _reject_dropped_records(grouped, base)
    return base, version


def load_base_for_version(conn, version_id: str) -> list[dict]:
    """Rebuild the matcher document from one immutable snapshot."""
    base, _version = load_versioned_base(conn, version_id)
    return base


def get_version(conn, version_id: str) -> dict | None:
    ensure_version_schema(conn)
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id::text, version_number, parent_version_id::text, snapshot_version_id::text,
                   published_at, reviewer_id, kind, source, source_record_id,
                   pending_change_id::text, rolled_back_to::text
            FROM kb_version
            WHERE id = %s
            """,
            (version_id,),
        )
        row = cur.fetchone()
    if row is None:
        return None
    return {
        "id": row[0],
        "version_number": int(row[1]),
        "parent_version_id": row[2],
        "snapshot_version_id": row[3],
        "published_at": row[4],
        "reviewer_id": row[5],
        "kind": row[6],
        "source": row[7],
        "source_record_id": row[8],
        "pending_change_id": row[9],
        "rolled_back_to": row[10],
    }


def published_records(conn, version_id: str) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT source, source_record_id, change_type, present, payload, content_sha256
            FROM kb_published_record
            WHERE version_id = %s
            ORDER BY source, source_record_id
            """,
            (version_id,),
        )
        return [
            {
                "source": row[0],
                "source_record_id": row[1],
                "change_type": row[2],
                "present": bool(row[3]),
                "payload": row[4],
                "content_sha256": str(row[5]).strip(),
            }
            for row in cur.fetchall()
        ]


def entity_from_change(change: dict) -> dict | None:
    for key in ("after_json", "before_json"):
        body = change.get(key)
        if isinstance(body, dict) and isinstance(body.get("kb_entity"), dict):
            return body["kb_entity"]
    return None
