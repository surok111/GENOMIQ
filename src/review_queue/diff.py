"""Field-level snapshots of a proposed change.

``raw_payload`` is expanded one level so a reviewer can see the source field
that changed, including recommendation text stored inside the original payload.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID


def jsonable(value: Any) -> Any:
    """Convert database values into JSON-safe objects."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Decimal):
        if value == value.to_integral_value():
            return int(value)
        return float(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, dict):
        return {str(key): jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(item) for item in value]
    obj = getattr(value, "obj", None)
    if obj is not None and obj is not value:
        return jsonable(obj)
    return str(value)


def content_hash(payload: dict | None) -> str:
    """SHA-256 of the proposed content. Key order does not change the hash."""
    encoded = json.dumps(
        jsonable(payload),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def build_diff(before: dict | None, after: dict | None) -> dict:
    """Return ``{"fields": {name: {before, after}}, "conflict": False}``."""
    if before is None:
        before = {}
    if after is None:
        after = {}
    if not isinstance(before, dict) or not isinstance(after, dict):
        return {"fields": {}, "conflict": False, "malformed": True}
    fields: dict[str, dict[str, Any]] = {}
    for key in sorted(set(before) | set(after), key=str):
        old = before.get(key)
        new = after.get(key)
        if old == new:
            continue
        old_map = old if isinstance(old, dict) else None
        new_map = new if isinstance(new, dict) else None
        if old_map is not None or new_map is not None:
            left = old_map or {}
            right = new_map or {}
            nested = False
            for child in sorted(set(left) | set(right), key=str):
                if left.get(child) != right.get(child):
                    nested = True
                    fields[f"{key}.{child}"] = {
                        "before": jsonable(left.get(child)),
                        "after": jsonable(right.get(child)),
                    }
            if nested:
                continue
        fields[str(key)] = {"before": jsonable(old), "after": jsonable(new)}
    return {"fields": fields, "conflict": False}
