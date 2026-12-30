"""Private, operator-only annotation service. Never accept paths or executable names."""
from contextlib import contextmanager
import hmac
import json
import os
from typing import Literal

import psycopg
from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict

from annotation import domain, engine, service
from dbconfig import validate_database_configuration, wes_wgs_database_url
from wes_wgs_ingest.edit import NormalizationOutcome


def authorize(authorization: str = Header(default="")):
    secret = os.getenv("GENOMIQ_ANNOTATION_TOKEN")
    if not secret:
        raise HTTPException(503, detail={"code": "annotation_disabled"})
    if not hmac.compare_digest(authorization.encode(), ("Bearer " + secret).encode()):
        raise HTTPException(401, detail={"code": "unauthorized"})


router = APIRouter(prefix="/v1/annotations", dependencies=[Depends(authorize)])


class Submission(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    normalized: dict | None = None
    object_type: str | None = None
    provider: Literal["local", "remote"] = "local"
    send_to_ensembl: bool = False


@contextmanager
def connection():
    try:
        validate_database_configuration()
        url = wes_wgs_database_url()
        if not url:
            raise HTTPException(503, detail={"code": "missing_annotation_database"})
        with psycopg.connect(url, autocommit=True) as conn:
            yield conn
    except service.Conflict as exc:
        raise HTTPException(409, detail={"code": str(exc)}) from exc
    except KeyError as exc:
        raise HTTPException(404, detail={"code": "not_found"}) from exc
    except (ValueError, TypeError) as exc:
        raise HTTPException(422, detail={"code": "invalid_submission"}) from exc
    except psycopg.Error as exc:
        raise HTTPException(503, detail={"code": "annotation_database_unavailable"}) from exc


def process(request_id, retry):
    with connection() as conn:
        service.execute(conn, request_id, retry=retry)


def recover_pending():
    """Resume durable requests left pending or running by a previous Gateway process."""
    if not wes_wgs_database_url():
        return 0
    with connection() as conn:
        request_ids = service.recoverable(conn)
    recovered = 0
    for request_id in request_ids:
        process(request_id, False)
        recovered += 1
    return recovered


@router.post("/requests", status_code=202)
def submit(body: Submission, tasks: BackgroundTasks, idempotency_key: str | None = Header(default=None)):
    with connection() as conn:
        outcome = (NormalizationOutcome.from_json(json.dumps(body.normalized))
                   if body.normalized is not None else None)
        rid = service.submit(conn, outcome=outcome, object_type=body.object_type,
                             provider=body.provider, send=body.send_to_ensembl, key=idempotency_key)
        state = service.status(conn, rid)
        if state["status"] in ("PENDING", "RUNNING"):
            tasks.add_task(process, rid, False)
        return state


@router.get("/requests/{request_id}")
def status(request_id: str):
    with connection() as conn:
        return service.status(conn, request_id)


@router.post("/requests/{request_id}/retry", status_code=202)
def retry(request_id: str, tasks: BackgroundTasks):
    state = status(request_id)
    tasks.add_task(process, request_id, True)
    return state


@router.get("/runs/{run_id}")
def result(run_id: str):
    with connection() as conn:
        run = engine.query(conn, run_id)
    # stdout is stored separately. Diagnostics and operator paths remain local.
    run["manifest"].pop("execution", None)
    return run


@router.get("/capabilities/{provider}")
def capabilities(provider: Literal["local", "remote"]):
    return domain.capabilities(provider)
