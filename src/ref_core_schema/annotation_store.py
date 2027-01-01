"""Append-only persistence for typed Reference Core annotation items."""

from __future__ import annotations

from uuid import UUID

from psycopg.types.json import Jsonb

from ref_core_schema.annotation_domain import AnnotationItem


def persist_annotation(conn, item: AnnotationItem) -> UUID:
    """Append one validated annotation item; records are never overwritten."""
    provenance = {
        "source_namespace": item.provenance.source_namespace,
        "source_release": item.provenance.source_release,
        "artifact_sha256": item.provenance.artifact_sha256,
        "method": item.provenance.method,
        "method_version": item.provenance.method_version,
        "parameters": dict(item.provenance.parameters or {}),
        "reference_context": dict(item.provenance.reference_context or {}),
        "run_id": str(item.provenance.run_id) if item.provenance.run_id else None,
    }
    conn.execute(
        "INSERT INTO ref_core.annotation_item("
        "annotation_id, object_id, taxonomy_version, category, kind, applicability, "
        "value_state, value_payload, provenance, reason_code) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (item.annotation_id, item.object_id, item.taxonomy_version,
         item.category.value, item.kind.value, item.applicability.value,
         item.state.value, Jsonb(dict(item.value)) if item.value is not None else None,
         Jsonb(provenance), item.reason_code),
    )
    return item.annotation_id


def list_annotations(conn, object_id: UUID, *, category: str | None = None) -> tuple[dict, ...]:
    """Return retained annotation items in append order."""
    rows = conn.execute(
        "SELECT annotation_id, object_id, taxonomy_version, category, kind, applicability, "
        "value_state, value_payload, provenance, reason_code, created_at "
        "FROM ref_core.annotation_item WHERE object_id = %s "
        "AND (%s IS NULL OR category = %s) "
        "ORDER BY created_at, annotation_id",
        (object_id, category, category),
    ).fetchall()
    return tuple({
        "annotation_id": row[0], "object_id": row[1],
        "taxonomy_version": row[2], "category": row[3], "kind": row[4],
        "applicability": row[5], "state": row[6], "value": row[7],
        "provenance": row[8], "reason_code": row[9], "created_at": row[10],
    } for row in rows)
