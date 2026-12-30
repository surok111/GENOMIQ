"""Normalize the interpreted ALTs of one sealed execution in the caller transaction."""
from dataclasses import dataclass
from contextlib import ExitStack
from pathlib import Path
import json
import hashlib
import uuid

from .edit import SourceAllele, SourceLocator
from .identity import RequestFingerprintInput, semantic_identity, request_fingerprint
from .sequence_normalize import PROFILE, ALGORITHM_VERSION, normalize
from .reference_resources import open_registered_reference, UnknownContig
from .validate import validate_execution
from .contextual import contextual_allele
from .haplotype import persist_phase_sets
from .alignment import load_blocks, map_edit


@dataclass(frozen=True)
class ReleaseFiles:
    release_id: str
    fasta: Path
    fai: Path
    index_id: str


def normalize_execution(conn, execution_id, files, request_id="ingest/1", *, alignment=None):
    """Replay within an execution. A fresh request ID retains a separate attempt."""
    row = conn.execute("""SELECT analysis_id, source_artifact_id, source_extraction_id
        FROM wes_wgs.parser_execution WHERE parser_execution_id=%s AND execution_status='completed'
        FOR UPDATE""", (execution_id,)).fetchone()
    if row is None:
        raise ValueError("completed parser execution required")
    analysis, artifact, extraction = map(str, row)
    opts = dict(fasta_path=files.fasta, index_path=files.fai, index_id=files.index_id)
    validation = validate_execution(conn, execution_id, reference_release_id=files.release_id, **opts)
    if validation.execution_status != "completed":
        raise ValueError("reference validation incomplete")
    vid = validation.reference_validation_id
    count = total = 0
    accessions = {}
    with ExitStack() as stack:
        reader = stack.enter_context(open_registered_reference(conn, files.release_id, **opts))
        rows = stack.enter_context(conn.cursor(name="normalization_" + uuid.uuid4().hex))
        mapping_error = None
        if alignment:
            dest = alignment.destination
            from .reference_resources import ReferenceResourceError
            try:
                target = stack.enter_context(open_registered_reference(conn, dest.release_id,
                    fasta_path=dest.fasta, index_path=dest.fai, index_id=dest.index_id))
                blocks = load_blocks(alignment, reader, target)
            except (OSError, ValueError, KeyError, TypeError, ReferenceResourceError):
                mapping_error = "alignment_or_reference_unavailable"
        rows.execute("""SELECT r.source_record_id,a.source_allele_id,a.alt_index,r.chrom,
            r.pos_text,r.ref_text,a.alt_token,v.result,i.record_state,t.declared_build
            FROM wes_wgs.reference_validation_allele v
            JOIN wes_wgs.source_allele a USING(source_allele_id)
            JOIN wes_wgs.source_record r USING(source_record_id)
            JOIN wes_wgs.source_artifact t USING(source_artifact_id)
            JOIN wes_wgs.parser_record_interpretation i ON i.source_record_id=r.source_record_id
                AND i.parser_execution_id=%s
            WHERE v.reference_validation_id=%s ORDER BY r.line_number,a.alt_index""",(execution_id,vid))
        for rid, aid, index, chrom, pos, ref, alt, gate, state, build in rows:
            total += 1
            locator = SourceLocator(artifact, str(execution_id), str(rid), str(aid), index)
            try:
                ctx = reader.sequence_context(chrom)
            except UnknownContig:
                ctx = None
            try:
                source = SourceAllele(locator, build, chrom, int(pos), ref, alt)
            except (TypeError, ValueError):
                # Preserve malformed POS as raw text in a distinct envelope.
                source = None
            if source:
                payload = request_fingerprint(RequestFingerprintInput(analysis, extraction, source,
                    ctx, vid, PROFILE, ALGORITHM_VERSION, "normalize")).payload
            else:
                payload = json.dumps(["invalid-source/1", str(aid), chrom, pos, ref, alt, vid,
                                      PROFILE, ALGORITHM_VERSION]).encode()
            if alignment:
                payload = json.dumps(["mapping-request/1", payload.decode(), dest.release_id,
                                      alignment.approved_sha256], separators=(",", ":")).encode()
            previous = conn.execute("""SELECT request_bytes,semantic_key FROM wes_wgs.edit_attempt WHERE
                parser_execution_id=%s AND source_allele_id=%s AND request_id=%s""",
                (execution_id,aid,request_id)).fetchone()
            if previous:
                if bytes(previous[0]) != payload:
                    raise ValueError("changed normalization request")
                count += previous[1] is not None
                continue
            key = None
            exchange = {"spdi_status":"unsupported","vrs_status":"unsupported",
                        "liftover_status": (mapping_error or "unsupported") if alignment else "not_requested"}
            if source and ctx and gate == "passed" and state == "USABLE":
                outcome = normalize(source.to_edit(ctx), ctx, reader=reader, validation_id=vid, source=source)
                evidence = outcome.to_json()
                if outcome.result_edit is not None:
                    identity = semantic_identity(outcome, reader=reader)
                    key = identity.key
                    conn.execute("""INSERT INTO wes_wgs.edit_identity VALUES (%s,%s)
                        ON CONFLICT (semantic_key) DO NOTHING""",(key,identity.to_bytes()))
                    stored, = conn.execute("SELECT tuple_bytes FROM wes_wgs.edit_identity WHERE semantic_key=%s",
                                           (key,)).fetchone()
                    if bytes(stored) != identity.to_bytes():
                        raise ValueError("semantic identity conflict")
                    edit = outcome.result_edit
                    justified = contextual_allele(edit, reader)
                    exchange["justification"] = justified
                    from .vrs_adapter import vrs_allele
                    vrs = vrs_allele(edit, reader, justified, accessions)
                    exchange.update(vrs=vrs, vrs_status=vrs["status"])
                    if "spdi" in justified:
                        exchange.update(spdi_status="contextual", spdi=justified["spdi"])
                    if alignment and not mapping_error:
                        mapping = map_edit(edit, reader, target, blocks)
                        exchange.update(liftover_status=mapping["status"], liftover=mapping,
                                        alignment_sha256=alignment.approved_sha256)
                    count += 1
            else:
                evidence = json.dumps({"schema_version":"genomiq-ingest-gate/1","outcome":{
                    "status":"BLOCKED","validation":gate,"record_state":state,"reference_release":files.release_id}})
            conn.execute("""INSERT INTO wes_wgs.edit_attempt VALUES
                (%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s::jsonb)""",
                (uuid.uuid4(),execution_id,vid,aid,request_id,payload,
                 "genomiq:request1:sha256:"+hashlib.sha256(payload).hexdigest(),
                 evidence,key,json.dumps(exchange)))
        persist_phase_sets(conn, execution_id, request_id, reader)
        if alignment and not mapping_error:
            target.check_unchanged()
        reader.check_unchanged()
    return count, total
