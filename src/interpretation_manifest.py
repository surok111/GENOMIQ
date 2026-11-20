"""Metadata recorded with a newly generated report.

The hashes name the objects that were in memory during that run. They do not
store those objects, and a hash alone cannot rebuild a historical report.

Canonical serialization is JSON with sorted keys, compact separators, and
UTF-8, then SHA-256. Python's built-in ``hash()`` is not used.

Supported values are ``None``, ``bool``, ``int``, finite ``float``, ``str``,
``list``, ``tuple``, ``dict`` with string keys, ``set``, ``frozenset``, and
``re.Pattern`` (pattern text and flags). Any other value raises
``ManifestValueError``.
"""

from __future__ import annotations

import hashlib
import json
import math
import platform
import re
import subprocess
import uuid
from pathlib import Path
from typing import Any

MANIFEST_VERSION = 1

_HEX = frozenset("0123456789abcdef")


class ManifestValueError(TypeError):
    """A manifest value cannot be serialized without inventing a representation."""


def sha256_canonical(value: Any) -> str:
    """Return the SHA-256 hex digest of one canonically encoded value."""
    encoded = json.dumps(
        _normalize(value),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def file_sha256(path: Path) -> str:
    """Hash the file's raw bytes. The file is not decoded and not written."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def rules_hash(interpreter) -> str:
    """Hash the rule tables and compiled patterns on this interpreter module."""
    return sha256_canonical(
        {
            "KNOWN_VARIANTS": interpreter.KNOWN_VARIANTS,
            "NORMAL_PHRASES": interpreter.NORMAL_PHRASES,
            "NON_GENOTYPE_COLUMNS": interpreter.NON_GENOTYPE_COLUMNS,
            "_ACTION_REC": interpreter._ACTION_REC,
            "_SKIP_REC": interpreter._SKIP_REC,
            "_LEIDEN_IDENTITY": interpreter._LEIDEN_IDENTITY,
            "_C677T_IDENTITY": interpreter._C677T_IDENTITY,
        }
    )


def evidence_mapping_hash(interpreter) -> str:
    """Hash the evidence maps on this interpreter module."""
    return sha256_canonical(
        {
            "_STAR_EVIDENCE": interpreter._STAR_EVIDENCE,
            "_GENE_RSID_EVIDENCE": interpreter._GENE_RSID_EVIDENCE,
            "_CPIC_BY_DRUG": interpreter._CPIC_BY_DRUG,
            "_CPIC_BY_GENE": interpreter._CPIC_BY_GENE,
        }
    )


def source_revision(root: Path) -> str | None:
    """Return HEAD when that commit is the clean work tree. Otherwise None.

    A dirty tree, a missing Git executable, or a failed command is None.
    The function does not invent a revision.
    """
    try:
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if head.returncode != 0 or status.returncode != 0:
        return None
    if status.stdout.strip():
        return None
    revision = head.stdout.strip().lower()
    if len(revision) != 40 or any(char not in _HEX for char in revision):
        return None
    return revision


def digest_or_none(value: str | None) -> str | None:
    """Return a SHA-256 hex digest, or None when the value is not one."""
    if not isinstance(value, str):
        return None
    text = value.strip().lower()
    if len(text) == 64 and all(char in _HEX for char in text):
        return text
    return None


def build_interpretation_manifest(
    *,
    interpreter,
    input_path: Path,
    generated_at: str,
    knowledge_base_version_id,
    knowledge_base_snapshot_id,
    knowledge_base_snapshot_hash: str | None,
    parser_id: str,
    source_root: Path,
) -> dict:
    """Build the manifest from the report's own identifiers and live objects.

    ``generated_at`` and the knowledge-base ids are the values already chosen
    for the report. They are not read again from the clock or the database.
    Parser modules do not carry a version; ``parser.version`` is null.
    """
    return {
        "manifest_version": MANIFEST_VERSION,
        "report_id": str(uuid.uuid4()),
        "generated_at": generated_at,
        "input_sha256": file_sha256(input_path),
        "knowledge_base_version_id": knowledge_base_version_id,
        "knowledge_base_snapshot_id": knowledge_base_snapshot_id,
        "knowledge_base_snapshot_hash": digest_or_none(knowledge_base_snapshot_hash),
        "rules_hash": rules_hash(interpreter),
        "evidence_mapping_hash": evidence_mapping_hash(interpreter),
        "parser": {"id": parser_id, "version": None},
        "python_version": platform.python_version(),
        "source_revision": source_revision(source_root),
    }


def _normalize(value: Any) -> Any:
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ManifestValueError("non-finite float")
        return value
    if isinstance(value, re.Pattern):
        return {"pattern": value.pattern, "flags": value.flags}
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise ManifestValueError("dict keys must be strings")
        return {key: _normalize(value[key]) for key in value}
    if isinstance(value, (list, tuple)):
        return [_normalize(item) for item in value]
    if isinstance(value, (set, frozenset)):
        items = [_normalize(item) for item in value]
        return sorted(items, key=_sort_key)
    raise ManifestValueError(f"unsupported value type: {type(value).__name__}")


def _sort_key(value: Any) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )
