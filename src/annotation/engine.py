"""Atomic snapshot ingestion and annotation. Network access is always explicit."""
import hashlib
import json

import requests
from psycopg.types.json import Jsonb

from wes_wgs_ingest.edit import NormalizationStatus
from wes_wgs_ingest.identity import SemanticIdentity, require_same_identity, semantic_identity
from wes_wgs_schema.repository import read_reference_release_manifest

from . import local_vep, vep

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
    claims = [dict(record_id=r, locator=l, claim=c) for r, l, c in conn.execute("""
        SELECT record_id, locator, claim FROM wes_wgs.annotation_assertion
        WHERE run_id = %s ORDER BY locator
        """, (run_id,))]
    result = dict(run_id=run_id, semantic_key=key, manifest=manifest, status=status,
                  output=output, created_at=created.isoformat(), artifact_id=artifact_id,
                  retrieved_at=retrieved.isoformat() if retrieved else None, rights=rights,
                  assertions=claims)
    expected = manifest.get("result_sha256") if isinstance(manifest, dict) else None
    if manifest.get("engine") == VERSION:
        actual = _digest(dict(status=status, output=output, assertions=claims))
        if not isinstance(expected, str) or actual != expected:
            raise ValueError("saved annotation result integrity mismatch")
    return result


def _json_diff(left, right, path=""):
    """Return stable JSON-pointer paths whose values differ."""
    if type(left) is not type(right):
        return [path or "/"]
    if isinstance(left, dict):
        changed = []
        for key in sorted(set(left) | set(right)):
            token = str(key).replace("~", "~0").replace("/", "~1")
            child = f"{path}/{token}"
            if key not in left or key not in right:
                changed.append(child)
            else:
                changed.extend(_json_diff(left[key], right[key], child))
        return changed
    if isinstance(left, list):
        changed = []
        for index in range(max(len(left), len(right))):
            child = f"{path}/{index}"
            if index >= len(left) or index >= len(right):
                changed.append(child)
            else:
                changed.extend(_json_diff(left[index], right[index], child))
        return changed
    return [] if left == right else [path or "/"]


def compare_runs(conn, left_run_id, right_run_id):
    """Compare immutable run provenance and projected results without rewriting history."""
    left, right = query(conn, left_run_id), query(conn, right_run_id)
    fields = (
        "semantic_key", "normalized", "reference", "parameters",
        "engine", "adapter", "source",
    )
    left_manifest, right_manifest = left["manifest"], right["manifest"]
    provenance = {}
    for field in fields:
        a, b = left_manifest.get(field), right_manifest.get(field)
        if a != b:
            provenance[field] = {"left": a, "right": b}
    result_changes = {
        "status": left["status"] != right["status"],
        "output_paths": _json_diff(left["output"], right["output"]),
        "assertion_paths": _json_diff(left["assertions"], right["assertions"]),
    }
    return {
        "left_run_id": left_run_id,
        "right_run_id": right_run_id,
        "same_semantic_object": left["semantic_key"] == right["semantic_key"],
        "same_provenance": not provenance,
        "provenance_changes": provenance,
        "result_changes": result_changes,
        "results_identical": (left["status"] == right["status"]
                              and not result_changes["output_paths"]
                              and not result_changes["assertion_paths"]),
    }


def history(conn, semantic_key):
    return [r[0] for r in conn.execute("""
        SELECT run_id FROM wes_wgs.annotation_run WHERE semantic_key = %s
        ORDER BY created_at, run_id""", (semantic_key,))]


def saved_artifact(conn, run):
    """Reconstruct and verify the original connector input without network access."""
    source = run["manifest"].get("source")
    if not isinstance(source, dict) or not run["artifact_id"]:
        raise ValueError("this run has no saved source")
    row = conn.execute("""
        SELECT retrieved_at, payload, provider, dataset, release, source_url, sha256, rights
        FROM wes_wgs.annotation_artifact WHERE artifact_id=%s
        """, (run["artifact_id"],)).fetchone()
    if not row:
        raise ValueError("saved source is missing")
    retrieved, payload, provider, dataset, release, source_url, sha256, rights = row
    if (_digest(source) != run["artifact_id"]
            or hashlib.sha256(payload).hexdigest() != source.get("sha256")
            or sha256 != source.get("sha256")
            or (provider, dataset, release, source_url) !=
               (source.get("provider"), source.get("dataset"), source.get("release"), source.get("url"))
            or rights != vep.RIGHTS):
        raise ValueError("saved source does not match run manifest")
    core = {"provider", "dataset", "url", "release", "software", "cache", "sha256"}
    provenance = {key: value for key, value in source.items() if key not in core}
    return vep.Artifact(
        source["url"], source["release"], source["software"], retrieved, payload,
        provider=provider, dataset=dataset, cache=source.get("cache", "UNKNOWN"),
        provenance=provenance,
    )


def annotate(conn, outcome, reader, *, artifact=None, online=False, local_config=None):
    """Pass a trusted saved VEP response or explicitly opt in to remote lookup."""
    if artifact is not None and (online or local_config is not None):
        raise ValueError("choose a single source")
    if online and local_config is not None:
        raise ValueError("choose a single provider mode")
    identity = None
    claims = []
    reference_snapshot = None
    parameters = {"mane": True}
    if local_config is not None:
        parameters = {
            "mane": True, "check_existing": True, "af": True,
            "cache": True, "offline": True, "format": "region",
            "output": "json", "species": local_config.species,
            "assembly": local_config.assembly, "cache_release": local_config.cache_release,
            "timeout_seconds": local_config.timeout_seconds,
            "max_output_bytes": local_config.max_output_bytes,
        }
    edit = outcome.result_edit
    if outcome.status == NormalizationStatus.UNSUPPORTED:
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
            reference_snapshot = {
                "release_id": context.release_id,
                "manifest_sha256": context.manifest_sha256,
                "assembly": context.assembly,
                "contig": context.contig,
                "sequence_sha256": context.sequence_sha256,
                "length": context.length,
            }
            identity = verified
            vep.region_url(edit)
            if local_config is not None:
                artifact = local_vep.fetch(edit, local_config)
            elif online:
                artifact = vep.fetch(edit)
            if artifact is None:
                status, output = "BLOCKED", {"reason": "source_unavailable"}
            else:
                output, claims = vep.project(edit, artifact)
                status = "COMPLETED" if output["transcripts"] else "PARTIAL"
        except vep.Mismatch as exc:
            status, output = "BLOCKED", {"reason": str(exc)}
        except local_vep.LocalVepError as exc:
            status, output = "FAILED", {"reason": str(exc), **exc.diagnostics}
        except requests.RequestException as exc:
            status, output = "FAILED", {"reason": type(exc).__name__}
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            status = "BLOCKED" if identity is None else "FAILED"
            output = {"reason": "invalid_normalization" if identity is None else "invalid_response",
                      "error_type": type(exc).__name__}

    key = identity.key if identity else None
    source = None
    artifact_id = None
    if artifact is not None:
        parameters = dict(artifact.provenance.get("parameters", parameters))
        source = dict(provider=artifact.provider, dataset=artifact.dataset, url=artifact.url,
                      release=artifact.release, software=artifact.software, cache=artifact.cache,
                      **artifact.provenance,
                      sha256=hashlib.sha256(artifact.raw).hexdigest())
        artifact_id = _digest(source)
    assertions = [dict(record_id=c["record_id"], locator=c["locator"], claim=c["claim"])
                  for c in claims]
    manifest = dict(
        manifest_schema="genomiq.annotation-run/1",
        engine=VERSION,
        adapter=(artifact.provenance.get("adapter", vep.ADAPTER) if artifact
                 else local_vep.ADAPTER if local_config is not None else vep.ADAPTER),
        parameters=parameters,
        requested_provider="Ensembl",
        requested_dataset=("human/vep/region/local-cache" if local_config is not None
                           else "human/vep/region"),
        requested_execution_mode=("LOCAL_OFFLINE" if local_config is not None
                                  else "REMOTE_REST" if online else "SAVED_ARTIFACT"),
        requested_cache_release=(local_config.cache_release if local_config is not None else None),
        normalized=json.loads(outcome.to_json()),
        semantic_key=key,
        reference=reference_snapshot,
        source=source,
    )
    manifest["result_sha256"] = _digest(dict(status=status, output=output, assertions=assertions))
    # The run identity now commits to the complete projected result and assertions.
    run_id = _digest([manifest, status, output.get("reason")])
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
        if (saved["manifest"] != manifest or saved["status"] != status
                or saved["output"] != output or saved["artifact_id"] != artifact_id):
            raise ValueError("conflicting replay for saved annotation")
        return saved
