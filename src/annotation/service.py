"""Durable submission for CLI and Gateway. Use a dedicated autocommit connection."""
from contextlib import contextmanager
import json
import os
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb

from wes_wgs_ingest.edit import NormalizationOutcome
from wes_wgs_ingest.reference_resources import ReferenceResourceError, open_registered_reference
from . import domain, engine, vep
from .local import Local, ExecutionError


class Conflict(ValueError):
    pass


def configured_paths():
    return (os.getenv("GENOMIQ_FASTA"), os.getenv("GENOMIQ_FAI"), os.getenv("GENOMIQ_INDEX_ID", "fai"))


def readiness(mode, fasta=None):
    info = domain.capabilities(mode)
    try:
        if mode == "remote":
            return dict(info, endpoint=vep.ROOT, readiness="PRESENT", **vep.remote_versions())
        if not fasta:
            raise vep.Mismatch("set_GENOMIQ_FASTA")
        return dict(info, readiness="PRESENT", installation=Local.configured(fasta).inspect())
    except (ValueError, ExecutionError, OSError, AttributeError, KeyError, TypeError) as exc:
        return dict(info, readiness="BLOCKED", reason=str(exc) if isinstance(exc, vep.Mismatch)
                    else type(exc).__name__)


def submit(conn, *, outcome=None, object_type=None, provider="local", send=False, key=None,
           reprocess_of=None):
    domain.capabilities(provider)
    if provider == "remote" and not send and not reprocess_of:
        raise ValueError("remote_consent_required")
    if provider == "local" and send:
        raise ValueError("local_forbids_remote")
    if key is not None and (not isinstance(key, str) or not key.strip() or len(key) > 160):
        raise ValueError("invalid_idempotency_key")
    if outcome is None:
        if object_type not in domain.UNSUPPORTED:
            raise ValueError("normalized_outcome_required")
    elif object_type and object_type != domain.object_type(outcome):
        raise ValueError("object_type_mismatch")
    payload = dict(normalized=json.loads(outcome.to_json()) if outcome else None,
                   object_type=object_type or domain.object_type(outcome), provider=provider,
                   send=send, parent=reprocess_of, engine=engine.VERSION)
    fingerprint = engine._digest(payload)
    request_id = engine._digest(["key", key] if key else ["request", fingerprint])
    with conn.transaction():
        conn.execute("""INSERT INTO wes_wgs.annotation_request(request_id,fingerprint,payload)
                        VALUES (%s,%s,%s) ON CONFLICT DO NOTHING""",
                     (request_id, fingerprint, Jsonb(payload)))
        if _payload(conn, request_id) != payload:
            raise Conflict("idempotency_key_conflict")
    return request_id


def _payload(conn, request_id):
    row = conn.execute("SELECT payload FROM wes_wgs.annotation_request WHERE request_id=%s",
                       (request_id,)).fetchone()
    if not row:
        raise KeyError(request_id)
    return row[0]


def status(conn, request_id):
    payload = _payload(conn, request_id)
    events = conn.execute("""
        SELECT j.attempt,j.phase,j.run_id,j.error,j.occurred_at,e.status
        FROM wes_wgs.annotation_request_event j
        LEFT JOIN wes_wgs.annotation_event e ON e.run_id=j.run_id AND e.step=2
        WHERE j.request_id=%s ORDER BY j.attempt,j.phase""", (request_id,))
    log = []
    for attempt, phase, run_id, error, timestamp, terminal in events:
        state = terminal or ("RUNNING" if phase == 1 else
                             "UNSUPPORTED" if error == "unsupported_object_type" else "FAILED")
        log.append(dict(attempt=attempt, status=state, run_id=run_id, error=error,
                        timestamp=timestamp.isoformat()))
    last = log[-1] if log else dict(attempt=0, status="PENDING", run_id=None, error=None)
    return dict(last, events=log, request_id=request_id, provider=payload["provider"],
                object_type=payload["object_type"])


@contextmanager

def recoverable(conn):
    """Return requests with no terminal attempt event; safe to recheck under the session lock."""
    rows = conn.execute("""
        SELECT r.request_id
        FROM wes_wgs.annotation_request r
        LEFT JOIN LATERAL (
            SELECT phase
            FROM wes_wgs.annotation_request_event e
            WHERE e.request_id = r.request_id
            ORDER BY e.attempt DESC, e.phase DESC
            LIMIT 1
        ) latest ON TRUE
        WHERE latest.phase IS NULL OR latest.phase = 1
        ORDER BY r.created_at, r.request_id
        """)
    return [row[0] for row in rows]


def _exclusive(conn, request_id):
    if not conn.autocommit or conn.info.transaction_status != psycopg.pq.TransactionStatus.IDLE:
        raise ValueError("requires_idle_autocommit_connection")
    lock = int(request_id[:15], 16)
    conn.execute("SELECT pg_advisory_lock(%s)", (lock,))
    try:
        yield
    finally:
        if not conn.closed:
            conn.execute("SELECT pg_advisory_unlock(%s)", (lock,))


def execute(conn, request_id, *, paths=None, retry=False, local_config=None):
    """Resubmit an interrupted request by ID. Session lock releases on disconnect."""
    payload = _payload(conn, request_id)
    with _exclusive(conn, request_id):
        previous = status(conn, request_id)
        state = previous["status"]
        if state not in ("PENDING", "RUNNING") and not (retry and state in ("FAILED", "BLOCKED")):
            return previous
        attempt = previous["attempt"] + 1

        def finish(number, *, error):
            conn.execute("""INSERT INTO wes_wgs.annotation_request_event
                            (request_id,attempt,phase,error) VALUES (%s,%s,2,%s)""",
                         (request_id, number, error))

        with conn.transaction():
            if state == "RUNNING":
                finish(attempt-1, error="interrupted")
            conn.execute("""INSERT INTO wes_wgs.annotation_request_event(request_id,attempt,phase)
                            VALUES (%s,%s,1)""", (request_id, attempt))
        if not payload["normalized"]:
            finish(attempt, error="unsupported_object_type")
            return status(conn, request_id)
        if payload["engine"] != engine.VERSION:
            finish(attempt, error="engine_version_changed")
            return status(conn, request_id)
        try:
            outcome = NormalizationOutcome.from_json(json.dumps(payload["normalized"]))
            parent = payload["parent"]
            options = dict(request_id=request_id, attempt=attempt, reprocess_of=parent,
                           requested_mode=payload["provider"])
            fasta, fai, index = paths or configured_paths()
            if not outcome.result_edit:
                engine.annotate(conn, outcome, None, **options)
            else:
                try:
                    if not fasta or not fai:
                        raise vep.Mismatch("missing_reference_paths")
                    if parent:
                        original = engine.query(conn, parent)
                        if (original["manifest"]["normalized"] != payload["normalized"]
                                or original["manifest"].get("mode", "remote") != payload["provider"]):
                            raise vep.Mismatch("replay_input_conflict")
                        options["artifact"] = engine.saved_artifact(conn, original)
                    elif payload["provider"] == "local":
                        options["local"] = local_config or Local.configured(fasta)
                    elif payload["send"]:
                        options["online"] = True
                    with open_registered_reference(conn, outcome.reference.release_id,
                            fasta_path=Path(fasta), index_path=Path(fai), index_id=index) as reader:
                        engine.annotate(conn, outcome, reader, **options)
                except (ReferenceResourceError, vep.Mismatch, OSError) as exc:
                    reason = str(exc) if isinstance(exc, vep.Mismatch) else type(exc).__name__
                    engine.annotate(conn, outcome, None, blocked=reason, request_id=request_id,
                                    attempt=attempt, reprocess_of=parent, requested_mode=payload["provider"])
        except (psycopg.Error, KeyError, ValueError) as exc:
            if conn.closed:
                raise
            finish(attempt, error=type(exc).__name__)
        return status(conn, request_id)


def compare(conn, left, right):
    a, b = [engine.query(conn, rid) for rid in (left, right)]
    fields = ("engine", "adapter", "parser", "profile", "parameters", "normalized", "mode", "source")
    return dict(same_object=bool(a["semantic_key"] and a["semantic_key"] == b["semantic_key"]),
                changed=[k for k in fields if a["manifest"].get(k) != b["manifest"].get(k)],
                same_output=a["output"] == b["output"] and a["assertions"] == b["assertions"],
                statuses=[a["status"], b["status"]])
