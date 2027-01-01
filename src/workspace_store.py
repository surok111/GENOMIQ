"""Local-first persistence for user-owned GENOMIQ Workspace state.

Reference facts remain in ref_core. This store owns projects, local file
metadata, imports, operations, run history, result sets and user-facing
presentation preferences only.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping


class WorkspaceError(ValueError):
    """Invalid Workspace data or lifecycle transition."""


_IMPORT_TRANSITIONS = {
    "CREATED": {"VALIDATING", "FAILED"},
    "VALIDATING": {"READY", "REJECTED", "FAILED"},
    "READY": set(), "REJECTED": set(), "FAILED": set(),
}
_RUN_TRANSITIONS = {
    "CREATED": {"READY", "BLOCKED", "FAILED", "CANCELLED"},
    "READY": {"RUNNING", "BLOCKED", "CANCELLED"},
    "RUNNING": {"SUCCEEDED", "PARTIAL", "BLOCKED", "FAILED", "CANCELLED"},
    "SUCCEEDED": set(), "PARTIAL": set(), "BLOCKED": set(),
    "FAILED": set(), "CANCELLED": set(),
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise WorkspaceError(f"Value is not JSON serializable: {exc}") from exc


def _uuid(value: str | None = None) -> str:
    if value is None:
        return str(uuid.uuid4())
    try:
        return str(uuid.UUID(value))
    except (ValueError, TypeError, AttributeError) as exc:
        raise WorkspaceError("Identifier must be a UUID") from exc


def _required(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise WorkspaceError(f"{field} is required")
    return value.strip()


class WorkspaceStore:
    """SQLite-backed local Workspace store; each method owns its transaction."""

    def __init__(self, database: str | Path):
        self.database = str(database)
        if self.database != ":memory:":
            Path(self.database).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.database, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 30000")
        return conn

    def initialize(self) -> None:
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS workspace_project (
                    project_id TEXT PRIMARY KEY, name TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS workspace_file (
                    file_id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES workspace_project(project_id),
                    local_path TEXT NOT NULL, display_name TEXT NOT NULL,
                    media_type TEXT NOT NULL, byte_size INTEGER NOT NULL CHECK(byte_size >= 0),
                    sha256 TEXT NOT NULL CHECK(length(sha256) = 64),
                    created_at TEXT NOT NULL, UNIQUE(project_id, local_path, sha256)
                );
                CREATE TABLE IF NOT EXISTS workspace_import (
                    import_id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES workspace_project(project_id),
                    file_id TEXT NOT NULL REFERENCES workspace_file(file_id),
                    status TEXT NOT NULL CHECK(status IN ('CREATED','VALIDATING','READY','REJECTED','FAILED')),
                    report_json TEXT NOT NULL DEFAULT '{}', reason_code TEXT,
                    created_at TEXT NOT NULL, updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS workspace_operation (
                    operation_id TEXT PRIMARY KEY, name TEXT NOT NULL, tool_version TEXT NOT NULL,
                    parameters_json TEXT NOT NULL, created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS workspace_run (
                    run_id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES workspace_project(project_id),
                    operation_id TEXT NOT NULL REFERENCES workspace_operation(operation_id),
                    status TEXT NOT NULL CHECK(status IN
                      ('CREATED','READY','RUNNING','SUCCEEDED','PARTIAL','BLOCKED','FAILED','CANCELLED')),
                    reference_release_id TEXT, run_manifest_id TEXT, reason_code TEXT,
                    created_at TEXT NOT NULL, updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS workspace_result_set (
                    result_set_id TEXT PRIMARY KEY, run_id TEXT NOT NULL UNIQUE REFERENCES workspace_run(run_id),
                    schema_version TEXT NOT NULL, created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS workspace_result_item (
                    result_item_id TEXT PRIMARY KEY,
                    result_set_id TEXT NOT NULL REFERENCES workspace_result_set(result_set_id),
                    ordinal INTEGER NOT NULL CHECK(ordinal >= 0),
                    subject_object_id TEXT, representation_id TEXT,
                    value_json TEXT NOT NULL, provenance_json TEXT NOT NULL,
                    warnings_json TEXT NOT NULL, created_at TEXT NOT NULL,
                    UNIQUE(result_set_id, ordinal)
                );
                CREATE TABLE IF NOT EXISTS workspace_history_event (
                    event_id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES workspace_project(project_id),
                    entity_type TEXT NOT NULL, entity_id TEXT NOT NULL,
                    event_type TEXT NOT NULL, details_json TEXT NOT NULL, created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS workspace_history_project_time
                    ON workspace_history_event(project_id, created_at, event_id);
                CREATE INDEX IF NOT EXISTS workspace_run_project_time
                    ON workspace_run(project_id, created_at, run_id);
                CREATE TRIGGER IF NOT EXISTS workspace_result_item_no_update
                    BEFORE UPDATE ON workspace_result_item BEGIN
                    SELECT RAISE(ABORT, 'workspace result items are immutable');
                END;
                CREATE TRIGGER IF NOT EXISTS workspace_result_item_no_delete
                    BEFORE DELETE ON workspace_result_item BEGIN
                    SELECT RAISE(ABORT, 'workspace result items are immutable');
                END;
                CREATE TRIGGER IF NOT EXISTS workspace_history_no_update
                    BEFORE UPDATE ON workspace_history_event BEGIN
                    SELECT RAISE(ABORT, 'workspace history is append-only');
                END;
                CREATE TRIGGER IF NOT EXISTS workspace_history_no_delete
                    BEFORE DELETE ON workspace_history_event BEGIN
                    SELECT RAISE(ABORT, 'workspace history is append-only');
                END;
            """)

    @staticmethod
    def _event(db: sqlite3.Connection, project_id: str, entity_type: str,
               entity_id: str, event_type: str, details: Mapping[str, Any] | None = None) -> None:
        db.execute(
            """INSERT INTO workspace_history_event
               (event_id, project_id, entity_type, entity_id, event_type, details_json, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (_uuid(), project_id, entity_type, entity_id, event_type, _json(details or {}), _now()),
        )

    def create_project(self, name: str, description: str = "") -> str:
        project_id, now = _uuid(), _now()
        with self._connect() as db:
            db.execute("INSERT INTO workspace_project VALUES (?, ?, ?, ?)",
                       (project_id, _required(name, "name"), description, now))
            self._event(db, project_id, "project", project_id, "created")
        return project_id

    def register_file(self, project_id: str, local_path: str, *, media_type: str,
                      byte_size: int, sha256: str, display_name: str | None = None) -> str:
        project_id = _uuid(project_id)
        path = str(Path(_required(local_path, "local_path")).expanduser().resolve())
        digest = _required(sha256, "sha256").lower()
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise WorkspaceError("sha256 must be a lowercase hexadecimal SHA-256 digest")
        if isinstance(byte_size, bool) or not isinstance(byte_size, int) or byte_size < 0:
            raise WorkspaceError("byte_size must be a non-negative integer")
        file_id, now = _uuid(), _now()
        with self._connect() as db:
            existing = db.execute(
                "SELECT file_id FROM workspace_file WHERE project_id=? AND local_path=? AND sha256=?",
                (project_id, path, digest)).fetchone()
            if existing:
                return str(existing["file_id"])
            db.execute("""INSERT INTO workspace_file VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                       (file_id, project_id, path, display_name or Path(path).name,
                        _required(media_type, "media_type"), byte_size, digest, now))
            self._event(db, project_id, "file", file_id, "registered",
                        {"sha256": digest, "byte_size": byte_size})
        return file_id

    def create_import(self, project_id: str, file_id: str) -> str:
        import_id, now = _uuid(), _now()
        with self._connect() as db:
            db.execute("""INSERT INTO workspace_import
                (import_id, project_id, file_id, status, created_at, updated_at)
                VALUES (?, ?, ?, 'CREATED', ?, ?)""",
                (import_id, _uuid(project_id), _uuid(file_id), now, now))
            self._event(db, project_id, "import", import_id, "created")
        return import_id

    def transition_import(self, import_id: str, status: str, *,
                          report: Mapping[str, Any] | None = None,
                          reason_code: str | None = None) -> None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM workspace_import WHERE import_id=?",
                             (_uuid(import_id),)).fetchone()
            if row is None:
                raise WorkspaceError("Import not found")
            current = row["status"]
            if status not in _IMPORT_TRANSITIONS.get(current, set()):
                raise WorkspaceError(f"Invalid import transition: {current} -> {status}")
            if status == "FAILED" and not reason_code:
                raise WorkspaceError("FAILED import requires reason_code")
            db.execute("""UPDATE workspace_import SET status=?, report_json=?, reason_code=?, updated_at=?
                          WHERE import_id=?""",
                       (status, _json(report or {}), reason_code, _now(), import_id))
            self._event(db, row["project_id"], "import", import_id, status.lower(),
                        {"reason_code": reason_code})

    def create_operation(self, name: str, tool_version: str,
                         parameters: Mapping[str, Any]) -> str:
        operation_id = _uuid()
        with self._connect() as db:
            db.execute("INSERT INTO workspace_operation VALUES (?, ?, ?, ?, ?)",
                       (operation_id, _required(name, "name"),
                        _required(tool_version, "tool_version"), _json(parameters), _now()))
        return operation_id

    def create_run(self, project_id: str, operation_id: str, *,
                   reference_release_id: str | None = None,
                   run_manifest_id: str | None = None) -> str:
        run_id, now = _uuid(), _now()
        with self._connect() as db:
            db.execute("""INSERT INTO workspace_run
                (run_id, project_id, operation_id, status, reference_release_id,
                 run_manifest_id, created_at, updated_at)
                VALUES (?, ?, ?, 'CREATED', ?, ?, ?, ?)""",
                (run_id, _uuid(project_id), _uuid(operation_id),
                 _uuid(reference_release_id) if reference_release_id else None,
                 _uuid(run_manifest_id) if run_manifest_id else None, now, now))
            self._event(db, project_id, "run", run_id, "created",
                        {"reference_release_id": reference_release_id})
        return run_id

    def transition_run(self, run_id: str, status: str, *, reason_code: str | None = None) -> None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM workspace_run WHERE run_id=?",
                             (_uuid(run_id),)).fetchone()
            if row is None:
                raise WorkspaceError("Run not found")
            current = row["status"]
            if status not in _RUN_TRANSITIONS.get(current, set()):
                raise WorkspaceError(f"Invalid run transition: {current} -> {status}")
            if status in {"BLOCKED", "FAILED"} and not reason_code:
                raise WorkspaceError(f"{status} run requires reason_code")
            db.execute("UPDATE workspace_run SET status=?, reason_code=?, updated_at=? WHERE run_id=?",
                       (status, reason_code, _now(), run_id))
            self._event(db, row["project_id"], "run", run_id, status.lower(),
                        {"reason_code": reason_code})

    def create_result_set(self, run_id: str, *, schema_version: str = "1") -> str:
        result_set_id = _uuid()
        with self._connect() as db:
            run = db.execute("SELECT project_id, status FROM workspace_run WHERE run_id=?",
                             (_uuid(run_id),)).fetchone()
            if run is None or run["status"] not in {"RUNNING", "SUCCEEDED", "PARTIAL"}:
                raise WorkspaceError("Results require a running or completed run")
            db.execute("INSERT INTO workspace_result_set VALUES (?, ?, ?, ?)",
                       (result_set_id, run_id, _required(schema_version, "schema_version"), _now()))
            self._event(db, run["project_id"], "result_set", result_set_id, "created",
                        {"run_id": run_id})
        return result_set_id

    def add_result_item(self, result_set_id: str, ordinal: int, value: Mapping[str, Any], *,
                        subject_object_id: str | None = None,
                        representation_id: str | None = None,
                        provenance: Mapping[str, Any] | None = None,
                        warnings: Iterable[str] = ()) -> str:
        if isinstance(ordinal, bool) or not isinstance(ordinal, int) or ordinal < 0:
            raise WorkspaceError("ordinal must be a non-negative integer")
        item_id = _uuid()
        with self._connect() as db:
            row = db.execute("""SELECT r.project_id FROM workspace_result_set s
                JOIN workspace_run r ON r.run_id=s.run_id WHERE s.result_set_id=?""",
                (_uuid(result_set_id),)).fetchone()
            if row is None:
                raise WorkspaceError("Result set not found")
            db.execute("""INSERT INTO workspace_result_item
                (result_item_id, result_set_id, ordinal, subject_object_id, representation_id,
                 value_json, provenance_json, warnings_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (item_id, result_set_id, ordinal,
                 _uuid(subject_object_id) if subject_object_id else None,
                 _uuid(representation_id) if representation_id else None,
                 _json(value), _json(provenance or {}), _json(list(warnings)), _now()))
            self._event(db, row["project_id"], "result_item", item_id, "recorded",
                        {"result_set_id": result_set_id, "ordinal": ordinal})
        return item_id

    def list_history(self, project_id: str, *, limit: int = 100) -> list[dict[str, Any]]:
        if not 1 <= limit <= 1000:
            raise WorkspaceError("limit must be between 1 and 1000")
        with self._connect() as db:
            rows = db.execute("""SELECT * FROM workspace_history_event
                WHERE project_id=? ORDER BY created_at DESC, event_id DESC LIMIT ?""",
                (_uuid(project_id), limit)).fetchall()
        return [{**dict(row), "details": json.loads(row["details_json"])} for row in rows]

    def get_result_set(self, result_set_id: str) -> dict[str, Any]:
        with self._connect() as db:
            result = db.execute("""SELECT s.*, r.project_id, r.status AS run_status,
                r.reference_release_id, r.run_manifest_id, o.name AS operation_name,
                o.tool_version, o.parameters_json
                FROM workspace_result_set s JOIN workspace_run r ON r.run_id=s.run_id
                JOIN workspace_operation o ON o.operation_id=r.operation_id
                WHERE s.result_set_id=?""", (_uuid(result_set_id),)).fetchone()
            if result is None:
                raise WorkspaceError("Result set not found")
            items = db.execute("""SELECT * FROM workspace_result_item
                WHERE result_set_id=? ORDER BY ordinal, result_item_id""",
                (result_set_id,)).fetchall()
        data = dict(result)
        data["parameters"] = json.loads(data.pop("parameters_json"))
        data["items"] = [{
            **dict(item), "value": json.loads(item["value_json"]),
            "provenance": json.loads(item["provenance_json"]),
            "warnings": json.loads(item["warnings_json"]),
        } for item in items]
        return data

    def export_json(self, result_set_id: str) -> str:
        """Export results with operation, pinned release, run and provenance context."""
        return _json(self.get_result_set(result_set_id))

    def export_tsv(self, result_set_id: str) -> str:
        """Export a stable tabular projection; nested values remain JSON cells."""
        result = self.get_result_set(result_set_id)
        output = io.StringIO(newline="")
        writer = csv.writer(output, delimiter="\t", lineterminator="\n")
        writer.writerow(["ordinal", "result_item_id", "subject_object_id",
                         "representation_id", "value_json", "provenance_json", "warnings_json"])
        for item in result["items"]:
            writer.writerow([item["ordinal"], item["result_item_id"],
                             item["subject_object_id"] or "", item["representation_id"] or "",
                             _json(item["value"]), _json(item["provenance"]),
                             _json(item["warnings"])])
        return output.getvalue()
