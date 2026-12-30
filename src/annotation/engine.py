"""Atomic snapshot ingestion and annotation. Network access is always explicit."""
import hashlib
import json
from datetime import datetime, timezone

import requests
from psycopg.types.json import Jsonb

from wes_wgs_ingest.edit import NormalizationStatus
from wes_wgs_ingest.identity import SemanticIdentity, require_same_identity, semantic_identity
from wes_wgs_schema.repository import read_reference_release_manifest

from . import domain, vep
from .local import ExecutionError

VERSION = "annotation/2"


def _digest(document):
    raw = json.dumps(document, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def query(conn, run_id):
    row = conn.execute("""
        SELECT r.semantic_key, r.manifest, e.status, e.output, r.created_at,
               a.retrieved_at, a.rights, r.artifact_id
        FROM wes_wgs.annotation_run r JOIN wes_wgs.annotation_event e USING (run_id)
        LEFT JOIN wes_wgs.annotation_artifact a USING (artifact_id)
        WHERE r.run_id = %s ORDER BY e.step DESC LIMIT 1
        """, (run_id,)).fetchone()
    if not row:
        raise KeyError(run_id)
    key, manifest, status, output, created, retrieved, rights, artifact_id = row
    claims = conn.execute("""
        SELECT record_id, locator, claim FROM wes_wgs.annotation_assertion
        WHERE run_id = %s ORDER BY locator
        """, (run_id,))
    return dict(run_id=run_id, semantic_key=key, manifest=manifest, status=status,
                output=output, created_at=created.isoformat(), artifact_id=artifact_id,
                retrieved_at=retrieved.isoformat() if retrieved else None, rights=rights,
                assertions=[dict(record_id=r, locator=l, claim=c) for r, l, c in claims])


def history(conn, semantic_key):
    return [r[0] for r in conn.execute("""
        SELECT run_id FROM wes_wgs.annotation_run WHERE semantic_key = %s
        ORDER BY created_at, run_id""", (semantic_key,))]


def saved_artifact(conn, run):
    """Reconstruct the original connector input without querying a moving release."""
    source = run["manifest"]["source"]
    if not source or not run["artifact_id"]:
        raise ValueError("this run has no saved source")
    row = conn.execute("""
        SELECT retrieved_at, payload FROM wes_wgs.annotation_artifact WHERE artifact_id=%s
        """, (run["artifact_id"],)).fetchone()
    if (not row or _digest(source) != run["artifact_id"]
            or hashlib.sha256(row[1]).hexdigest() != source["sha256"]):
        raise ValueError("saved source does not match run manifest")
    return vep.Artifact(source["url"], source["release"], source["software"], row[0], row[1],
                        source.get("mode", "remote"), run["manifest"].get("execution", {}))


def annotate(conn, outcome, reader, *, artifact=None, online=False, local=None,
             request_id=None, reprocess_of=None, blocked=None, requested_mode=None, attempt=None):
    """Pass a trusted saved VEP response or explicitly opt in to remote lookup."""
    if sum((artifact is not None, bool(online), local is not None)) > 1:
        raise ValueError("choose a single source")
    started = datetime.now(timezone.utc)
    mode = artifact.mode if artifact else ("local" if local else requested_mode or "remote")
    execution = {}
    identity = None
    claims = []
    edit = outcome.result_edit
    if blocked:
        status, output = "BLOCKED", {"reason": blocked}
    elif outcome.status == NormalizationStatus.UNSUPPORTED:
        status, output = "UNSUPPORTED", {"reason": "unsupported_input"}
    elif edit is None:
        status, output = "BLOCKED", {"reason": outcome.status.value}
    else:
        try:
            verified = semantic_identity(outcome, reader=reader)
            context = edit.reference
            with conn.transaction():
                registered = read_reference_release_manifest(conn, context.release_id)
            if not registered or registered[2] != context.manifest_sha256:
                raise vep.Mismatch("unregistered_reference")
            reference = json.loads(registered[1])
            if (reference["assembly"] != context.assembly or reference["species"] != "NCBITaxon:9606"
                    or not any(c["name"] == context.contig and c["sha256"] == context.sequence_sha256
                               and c["length"] == context.length for c in reference["contigs"])):
                raise vep.Mismatch("reference_mismatch")
            identity = verified
            if domain.object_type(outcome) not in domain.capabilities(mode)["types"]:
                raise vep.Mismatch("unsupported_representation")
            vep.region_url(edit)
            if local:
                artifact = local.fetch(edit, reference)
            if online:
                artifact = vep.fetch(edit)
            if artifact is None:
                status, output = "BLOCKED", {"reason": "source_unavailable"}
            elif artifact.metadata.get("verification_error"):
                status, output = "BLOCKED", {"reason": artifact.metadata["verification_error"]}
            else:
                output, claims = vep.project(edit, artifact)
                domain.describe(output, claims, mode)
                complete = output["transcripts"] and not output["incomplete_transcript_indexes"]
                status = "COMPLETED" if complete else "PARTIAL"
        except ExecutionError as exc:
            execution = exc.metadata
            status, output = "FAILED", {"reason": str(exc)}
        except requests.HTTPError as exc:
            code = exc.response.status_code
            status, output = "FAILED", {"reason": "rate_limited" if code == 429 else "provider_http_error",
                                        "http_status": code}
        except OSError as exc:
            status, output = "FAILED", {"reason": type(exc).__name__}
        except vep.Mismatch as exc:
            status, output = "BLOCKED", {"reason": str(exc)}
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            status = "BLOCKED" if identity is None else "FAILED"
            output = {"reason": "invalid_normalization" if identity is None else "invalid_response",
                      "error_type": type(exc).__name__}

    key = identity.key if identity else None
    source = None
    artifact_id = None
    if artifact is not None:
        execution = artifact.metadata
        source = dict(provider="Ensembl", dataset="human/vep/region", mode=mode, url=artifact.url,
                      release=artifact.release, software=artifact.software,
                      cache=artifact.release if mode == "local" else "UNKNOWN",
                      sha256=hashlib.sha256(artifact.raw).hexdigest())
        if mode == "local":
            source["cache_info_sha256"] = execution.get("info_sha256")
        artifact_id = _digest(source)
    manifest = dict(engine=VERSION, adapter=vep.ADAPTER if mode == "remote" else "ensembl-vep-local/1",
                    parser="vep-json/2", profile="human-transcript/1", mode=mode,
                    object_type=domain.object_type(outcome), parameters={"mane": 1},
                    operation="reprocess" if reprocess_of else "annotate", parent_run=reprocess_of,
                    request_id=request_id, attempt=attempt,
                    input_sha256=hashlib.sha256(outcome.to_json().encode()).hexdigest(),
                    status=status, output_sha256=_digest([output, sorted(claims, key=lambda x: x["locator"])]),
                    transformations=["verify_gn_edit", "exact_forward_allele", "project_transcripts"]
                    if "transcripts" in output else [],
                    requested_provider="Ensembl", requested_dataset="human/vep/region",
                    normalized=json.loads(outcome.to_json()), semantic_key=key, source=source)
    # Identical bytes under the same release reuse the first retrieval event.
    run_id = _digest([manifest, status, output.get("reason")])
    manifest.update(started_at=started.isoformat(), ended_at=datetime.now(timezone.utc).isoformat(),
                    execution=execution)
    with conn.transaction():
        if identity:
            reader.check_unchanged()
            conn.execute("""
                INSERT INTO wes_wgs.semantic_edit_v1
                    (semantic_key, profile, sequence_sha256, start_interbase, end_interbase, replacement)
                VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING
                """, (key, identity.profile, identity.sequence_sha256, identity.start,
                      identity.end, identity.replacement))
            stored = conn.execute("""
                SELECT profile, sequence_sha256, start_interbase, end_interbase, replacement
                FROM wes_wgs.semantic_edit_v1 WHERE semantic_key = %s""", (key,)).fetchone()
            if not stored:
                raise ValueError("semantic tuple exists under another key")
            require_same_identity(key, SemanticIdentity(*stored), identity)
            conn.execute("""
                INSERT INTO wes_wgs.edit_context_v1
                    (semantic_key,reference_sequence_id,release_id,contig_name)
                VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING
                """, (key, registered[0], context.release_id, context.contig))
        if artifact:
            conn.execute("""
                INSERT INTO wes_wgs.annotation_artifact
                    (artifact_id, provider, dataset, release, source_url, retrieved_at, rights, sha256, payload)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (artifact_id) DO NOTHING
                """, (artifact_id, source["provider"], source["dataset"], artifact.release,
                      artifact.url, artifact.retrieved_at, Jsonb(vep.RIGHTS), source["sha256"], artifact.raw))
        inserted = conn.execute("""
            INSERT INTO wes_wgs.annotation_run (run_id,semantic_key,artifact_id,manifest)
            VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING run_id
            """, (run_id, key, artifact_id, Jsonb(manifest))).fetchone()
        if inserted:
            conn.execute("""
                INSERT INTO wes_wgs.annotation_event (run_id,step,status)
                VALUES (%s,0,'PENDING'),(%s,1,'RUNNING')""", (run_id, run_id))
            if claims:
                with conn.cursor() as cur:
                    cur.executemany("""
                        INSERT INTO wes_wgs.annotation_assertion
                        (run_id,semantic_key,artifact_id,locator,record_id,claim)
                        VALUES (%s,%s,%s,%s,%s,%s)""", [
                            (run_id, key, artifact_id, c["locator"], c["record_id"], Jsonb(c["claim"]))
                            for c in claims])
            conn.execute("""
                INSERT INTO wes_wgs.annotation_event (run_id,step,status,output)
                VALUES (%s,2,%s,%s)""", (run_id, status, Jsonb(output)))
        saved = query(conn, run_id)
        stable = {k: v for k, v in manifest.items() if k not in ("started_at", "ended_at", "execution")}
        if (any(saved["manifest"].get(k) != v for k, v in stable.items()) or saved["status"] != status
                or saved["output"] != output or saved["artifact_id"] != artifact_id):
            raise ValueError("conflicting replay for saved annotation")
        if attempt is not None:
            # Completion and evidence must commit together, even on worker interruption.
            conn.execute("""INSERT INTO wes_wgs.annotation_request_event
                            (request_id, attempt, phase, run_id) VALUES (%s,%s,2,%s)""",
                         (request_id, attempt, run_id))
        return saved
