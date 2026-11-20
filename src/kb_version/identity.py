"""One join key for snapshot validation and snapshot assembly.

Strings lose surrounding whitespace. Integers stay integers. A numeric string
is not turned into an integer, and a bool or float is not an identifier.
"""

from __future__ import annotations


def relation_key(value):
    """Return the parent/child key, or None when the value cannot be an id."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        return text or None
    return None
