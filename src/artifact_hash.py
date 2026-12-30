"""Byte-level hashes for local artifacts."""
from pathlib import Path
import hashlib


def file_sha256(path: str | Path) -> str:
    """Return the SHA-256 of exact file bytes using bounded reads."""
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()
