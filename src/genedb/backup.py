"""Снимки SQLite-базы генов и JSON базы знаний."""

from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from artifact_hash import file_sha256
from dbconfig import gene_database_path

from .paths import BACKUPS_DIR, KB_CLEAN, KB_RAW, ensure_dirs
from .store import GeneStore

KEEP_LAST = 15


def _stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def list_backups() -> list[dict]:
    ensure_dirs()
    items = []
    for d in sorted(BACKUPS_DIR.iterdir(), reverse=True):
        manifest = d / "manifest.json"
        if d.is_dir() and manifest.exists():
            try:
                items.append(json.loads(manifest.read_text(encoding="utf-8")))
            except json.JSONDecodeError:
                continue
    return items


def _rotate(keep: int = KEEP_LAST) -> None:
    backups = list_backups()
    for old in backups[keep:]:
        path = BACKUPS_DIR / old["id"]
        if (path.resolve().parent == BACKUPS_DIR.resolve() and path.name == old["id"]
                and not path.is_symlink() and (path / "manifest.json").is_file()):
            shutil.rmtree(path, ignore_errors=True)


def _copy_database(source: Path, destination: Path) -> None:
    # A separate reader includes committed WAL pages and leaves the caller's transaction alone.
    with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as reader:
        with closing(sqlite3.connect(destination)) as writer:
            reader.backup(writer)


def create_backup(kind: str = "manual", store: GeneStore | None = None) -> dict:
    """Сохраняет согласованный снимок SQLite и копии файлов базы знаний."""
    ensure_dirs()
    stamp = _stamp()
    backup_id = stamp
    sequence = 0
    while True:
        dest = BACKUPS_DIR / backup_id
        try:
            dest.mkdir(parents=True)
            break
        except FileExistsError:
            sequence += 1
            backup_id = f"{stamp}-{sequence:06d}"

    db_path = store.path if store is not None else gene_database_path()
    files = []
    sources = [
        ("genes.sqlite", db_path),
        ("parsed_knowledge_base_clean.json", KB_CLEAN),
        ("parsed_knowledge_base.json", KB_RAW),
    ]
    for name, src in sources:
        if not src.exists():
            continue
        target = dest / name
        if name == "genes.sqlite":
            _copy_database(src, target)
        else:
            shutil.copy2(src, target)
        files.append({
            "name": name,
            "bytes": target.stat().st_size,
            "sha256": file_sha256(target),
        })

    combined = hashlib.sha256()
    for f in files:
        combined.update(f["sha256"].encode("ascii"))
        combined.update(b"|")

    meta = {
        "id": backup_id,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "path": str(dest),
        "kind": kind,
        "files": files,
        "sha256": combined.hexdigest() if files else "",
    }
    temporary = dest / "manifest.tmp"
    temporary.write_text(
        json.dumps(meta, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    temporary.replace(dest / "manifest.json")
    if store is not None and not store.conn.in_transaction:
        store.record_backup(meta)
    elif store is None and db_path.is_file():
        with GeneStore(db_path) as recorder:
            recorder.record_backup(meta)

    _rotate()
    return meta


def restore_backup(backup_id: str, what: str = "all") -> dict:
    """
    Восстанавливает снимок.

    what: all | sqlite | knowledge
    """
    ensure_dirs()
    dest = BACKUPS_DIR / backup_id
    if dest.name != backup_id or dest.resolve().parent != BACKUPS_DIR.resolve():
        raise ValueError("Invalid backup ID")
    manifest_path = dest / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Бэкап не найден: {backup_id}")
    meta = json.loads(manifest_path.read_text(encoding="utf-8"))

    mapping = {
        "sqlite": [("genes.sqlite", gene_database_path())],
        "knowledge": [
            ("parsed_knowledge_base_clean.json", KB_CLEAN),
            ("parsed_knowledge_base.json", KB_RAW),
        ],
    }
    mapping["all"] = mapping["sqlite"] + mapping["knowledge"]
    if what not in mapping:
        raise ValueError("what должен быть all, sqlite или knowledge")

    inventory = {item["name"]: item for item in meta["files"]}
    selected = [(name, target) for name, target in mapping[what] if name in inventory]
    for name, _ in selected:
        src = dest / name
        expected = inventory[name]
        if (not src.is_file() or src.stat().st_size != expected["bytes"]
                or file_sha256(src) != expected["sha256"]):
            raise ValueError(f"Backup integrity check failed for {name}")

    restored = []
    for name, target in selected:
        src = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if name == "genes.sqlite":
            _copy_database(src, target)
        else:
            shutil.copy2(src, target)
        restored.append(name)

    return {"id": backup_id, "restored": restored, "kind": meta.get("kind")}
