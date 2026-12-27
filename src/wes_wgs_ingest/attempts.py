"""Immutable, in-memory normalization attempt history (P3-02).

Identifiers are supplied by the caller. Persistence, retention and access
policy belong to the separately approved storage boundary.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from .edit import NormalizationOutcome, ReasonCode, SequenceContext, SourceAllele, SourceLocator
from .identity import RequestFingerprintInput, _id, request_fingerprint, require_same_request

_SCHEMA = "genomiq-attempt-history/1"


@dataclass(frozen=True, slots=True)
class Attempt:
    attempt_id: str
    request_id: str
    request: RequestFingerprintInput
    outcome: NormalizationOutcome
    retry_of: str | None = None

    def __post_init__(self):
        _id(self.attempt_id, "attempt_id")
        _id(self.request_id, "request_id")
        if self.attempt_id == self.request_id or self.attempt_id.startswith(("genomiq:edit1:sha256:", "genomiq:request1:sha256:")):
            raise ValueError("attempt identity must be distinct from request and semantic identity")
        if self.retry_of is not None:
            _id(self.retry_of, "retry_of")
            if self.retry_of == self.attempt_id:
                raise ValueError("an attempt cannot retry itself")
        if not isinstance(self.request, RequestFingerprintInput) or not isinstance(self.outcome, NormalizationOutcome):
            raise ValueError("request and outcome are required")
        if (self.outcome.source != self.request.source
                or self.outcome.validation_id != self.request.validation_id
                or self.outcome.profile != self.request.profile
                or self.outcome.algorithm_version != self.request.algorithm_version):
            raise ValueError("attempt outcome does not match request provenance")
        if self.outcome.reference != self.request.reference and not any(
                d.code == ReasonCode.REFERENCE_CONFLICT for d in self.outcome.reasons):
            raise ValueError("attempt reference differs without a conflict diagnostic")

    def _data(self) -> dict:
        return {"attempt_id": self.attempt_id, "request_id": self.request_id,
                "retry_of": self.retry_of, "request": asdict(self.request),
                "outcome": json.loads(self.outcome.to_json())}


@dataclass(frozen=True, slots=True)
class AttemptHistory:
    attempts: tuple[Attempt, ...] = ()

    def __post_init__(self):
        if type(self.attempts) is not tuple or not all(isinstance(a, Attempt) for a in self.attempts):
            raise ValueError("attempt history must be an immutable tuple")
        seen_ids, requests = {}, {}
        for attempt in self.attempts:
            scope = (attempt.request.analysis_id, attempt.request_id)
            if attempt.attempt_id in seen_ids or scope in requests:
                raise ValueError("attempt and committed request IDs must be unique")
            if attempt.retry_of is not None:
                prior = seen_ids.get(attempt.retry_of)
                if prior is None:
                    raise ValueError("retry must reference an earlier attempt")
                require_same_request(request_fingerprint(prior.request), request_fingerprint(attempt.request))
            seen_ids[attempt.attempt_id] = attempt
            requests[scope] = attempt

    def append(self, attempt: Attempt) -> AttemptHistory:
        """Return a new history. Committed attempts are never replaced."""
        return AttemptHistory(self.attempts + (attempt,))

    def replay(self, request_id: str, request: RequestFingerprintInput) -> Attempt | None:
        _id(request_id, "request_id")
        fingerprint = request_fingerprint(request)
        for attempt in self.attempts:
            if (attempt.request.analysis_id, attempt.request_id) == (request.analysis_id, request_id):
                require_same_request(request_fingerprint(attempt.request), fingerprint)
                return attempt
        return None

    def to_json(self) -> str:
        return json.dumps({"schema": _SCHEMA, "attempts": [a._data() for a in self.attempts]},
                          sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n"

    @classmethod
    def from_json(cls, text: str) -> AttemptHistory:
        def unique(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError("duplicate JSON field")
                result[key] = value
            return result

        def request(data):
            source = data["source"]
            source = SourceAllele(**dict(source, locator=SourceLocator(**source["locator"])))
            ctx = data["reference"]
            if ctx is not None:
                if type(ctx["aliases"]) is not list:
                    raise ValueError("aliases must be an array")
                ctx = SequenceContext(**dict(ctx, aliases=tuple(ctx["aliases"])))
            return RequestFingerprintInput(**dict(data, source=source, reference=ctx))

        try:
            data = json.loads(text, object_pairs_hook=unique)
            if set(data) != {"schema", "attempts"} or data["schema"] != _SCHEMA or type(data["attempts"]) is not list:
                raise ValueError("unsupported attempt history schema")
            attempts = tuple(Attempt(**dict(a, request=request(a["request"]),
                                            outcome=NormalizationOutcome.from_json(json.dumps(a["outcome"]))))
                             for a in data["attempts"])
            history = cls(attempts)
            if json.loads(history.to_json()) != data:
                raise ValueError("attempt history is missing or changes canonical fields")
            return history
        except (KeyError, TypeError, json.JSONDecodeError) as exc:
            raise ValueError("invalid attempt history") from exc
