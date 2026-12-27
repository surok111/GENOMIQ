"""Versioned in-memory semantic keys and request fingerprints for P3-01.

These values do not allocate UUIDs, persist attempts or authorize database
writes. A semantic key identifies a sequence edit, not a biological event.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass

from .edit import NormalizationOutcome, SequenceContext, SourceAllele
from .sequence_normalize import BoundReference, PROFILE, verify_normalized

_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
_VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}\Z")
_KEY_PREFIX = "genomiq:edit1:sha256:"
_REQUEST_PREFIX = "genomiq:request1:sha256:"
_REQUEST_SCHEMA = "genomiq-request/1"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _id(value: str, name: str) -> None:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError(f"{name} must be an explicit identifier")


def _version(value: str, name: str) -> None:
    if not isinstance(value, str) or not _VERSION.fullmatch(value):
        raise ValueError(f"{name} must be an explicit version identifier")


@dataclass(frozen=True, slots=True)
class SemanticIdentity:
    """The full GN-edit/1 tuple. Deleted bases are implied by the sequence."""

    profile: str
    sequence_sha256: str
    start: int
    end: int
    replacement: str

    def __post_init__(self):
        if self.profile != PROFILE:
            raise ValueError("unsupported semantic key profile")
        if not isinstance(self.sequence_sha256, str) or not _DIGEST.fullmatch(self.sequence_sha256):
            raise ValueError("sequence_sha256 must be lowercase SHA-256")
        if type(self.start) is not int or type(self.end) is not int or not 0 <= self.start <= self.end:
            raise ValueError("invalid interbase interval")
        if not isinstance(self.replacement, str) or any(b not in "ACGT" for b in self.replacement):
            raise ValueError("replacement must contain unambiguous uppercase DNA")
        deleted, inserted = self.end - self.start, len(self.replacement)
        if not ((deleted == inserted == 1) or (deleted == 0 and 1 <= inserted <= 50)
                or (inserted == 0 and 1 <= deleted <= 50)):
            raise ValueError("tuple is outside the GN-edit/1 scope")

    def to_bytes(self) -> bytes:
        """Exact E byte contract, including the final LF."""
        return (f"{self.profile}\nsha256:{self.sequence_sha256}\n{self.start}\n"
                f"{self.end}\n{self.replacement}\n").encode("utf-8")

    @property
    def key(self) -> str:
        return _KEY_PREFIX + _sha(self.to_bytes())


def semantic_identity(outcome: NormalizationOutcome, *, reader: BoundReference) -> SemanticIdentity:
    """Derive a key tuple only after checking the successful result on its reference."""
    if not verify_normalized(outcome, reader):
        raise ValueError("a verified normalized outcome is required")
    edit = outcome.result_edit
    return SemanticIdentity(outcome.profile, edit.reference.sequence_sha256,
                            edit.start, edit.end, edit.alt)


class IdentityConflict(ValueError):
    """A key does not identify the same complete semantic tuple."""


def require_same_identity(key: str, stored: SemanticIdentity, candidate: SemanticIdentity) -> None:
    """Check both the digest and full tuple before accepting a key match."""
    if key != stored.key or key != candidate.key or stored != candidate:
        raise IdentityConflict("semantic key or full tuple differs")


@dataclass(frozen=True, slots=True)
class RequestFingerprintInput:
    """Immutable request inputs, including inputs of unsuccessful attempts.

    The request ID is a separate analysis-scoped lookup key. Generated link
    IDs, timestamps and results do not participate in this payload.
    """

    analysis_id: str
    source_extraction_id: str
    source: SourceAllele
    reference: SequenceContext | None
    validation_id: str | None
    profile: str
    algorithm_version: str
    operation: str
    supersedes_link_id: str | None = None

    def __post_init__(self):
        for name in ("analysis_id", "source_extraction_id"):
            _id(getattr(self, name), name)
        for name in ("validation_id", "supersedes_link_id"):
            value = getattr(self, name)
            if value is not None:
                _id(value, name)
        if not isinstance(self.source, SourceAllele):
            raise ValueError("original source allele is required")
        if self.reference is not None and not isinstance(self.reference, SequenceContext):
            raise ValueError("reference must be a sequence context or null")
        for name in ("profile", "algorithm_version", "operation"):
            _version(getattr(self, name), name)

    def to_bytes(self) -> bytes:
        """Versioned UTF-8 JSON with sorted fields, explicit nulls and one LF."""
        payload = {"schema": _REQUEST_SCHEMA, "request": asdict(self)}
        return (json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
                + "\n").encode("utf-8")


@dataclass(frozen=True, slots=True)
class RequestFingerprint:
    """Retain canonical bytes as well as the digest for collision checks."""

    payload: bytes

    @property
    def key(self) -> str:
        return _REQUEST_PREFIX + _sha(self.payload)


def request_fingerprint(request: RequestFingerprintInput) -> RequestFingerprint:
    if not isinstance(request, RequestFingerprintInput):
        raise ValueError("a request fingerprint input is required")
    return RequestFingerprint(request.to_bytes())


class RequestConflict(ValueError):
    """A reused request key has different inputs."""


def require_same_request(stored: RequestFingerprint, incoming: RequestFingerprint) -> None:
    """Reject changed payloads for a reused request ID, regardless of outcome."""
    if stored.key != incoming.key or stored.payload != incoming.payload:
        raise RequestConflict("request fingerprint differs")
