"""Persistence helpers for immutable source-ingestion staging."""
from uuid import UUID
from psycopg.types.json import Jsonb
from ref_core_schema.ingestion_domain import ArtifactManifest,IngestionManifest,IngestionStatus,ParsedSourceRecord,validate_transition

def create_ingestion_run(conn,manifest:IngestionManifest)->UUID:
 conn.execute("""INSERT INTO ref_core.ingestion_run(run_id,dataset_id,release_id,rights_assessment_id,rights_policy_version,adapter_name,adapter_version,requested_by,purpose,parameters,status,created_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'CREATED',%s)""",(manifest.run_id,manifest.source.dataset_id,manifest.source.release_id,manifest.source.rights_assessment_id,manifest.source.rights_policy_version,manifest.adapter_name,manifest.adapter_version,manifest.requested_by,manifest.purpose,Jsonb(dict(manifest.parameters)),manifest.created_at))
 return manifest.run_id
def transition_ingestion_run(conn,run_id:UUID,target:IngestionStatus,*,error_code:str|None=None)->None:
 row=conn.execute("SELECT status FROM ref_core.ingestion_run WHERE run_id=%s FOR UPDATE",(run_id,)).fetchone()
 if row is None:raise KeyError(f"ingestion_run_not_found:{run_id}")
 validate_transition(IngestionStatus(row[0]),target)
 if target==IngestionStatus.FAILED and not(error_code and error_code.strip()):raise ValueError("failed_run_requires_error_code")
 conn.execute("""UPDATE ref_core.ingestion_run SET status=%s,error_code=%s,started_at=CASE WHEN %s='FETCHING' THEN clock_timestamp() ELSE started_at END,completed_at=CASE WHEN %s IN ('READY','REJECTED','FAILED') THEN clock_timestamp() ELSE completed_at END WHERE run_id=%s""",(target.value,error_code,target.value,target.value,run_id))
def stage_artifact(conn,run_id:UUID,artifact:ArtifactManifest)->UUID:
 conn.execute("""INSERT INTO ref_core.staged_artifact(artifact_id,run_id,source_uri,media_type,byte_size,sha256,retrieved_at) VALUES (%s,%s,%s,%s,%s,%s,%s)""",(artifact.artifact_id,run_id,artifact.source_uri,artifact.media_type,artifact.byte_size,artifact.sha256,artifact.retrieved_at))
 return artifact.artifact_id
def stage_record(conn,run_id:UUID,artifact_id:UUID,namespace:str,record:ParsedSourceRecord)->UUID:
 if not namespace.strip():raise ValueError("source_namespace_required")
 conn.execute("""INSERT INTO ref_core.staged_source_record(record_id,run_id,artifact_id,source_namespace,source_identifier,ordinal,payload,payload_sha256) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",(record.record_id,run_id,artifact_id,namespace,record.source_identifier,record.ordinal,Jsonb(dict(record.payload)),record.payload_sha256))
 return record.record_id
def list_staged_records(conn,run_id:UUID)->tuple[dict,...]:
 rows=conn.execute("""SELECT record_id,artifact_id,source_namespace,source_identifier,ordinal,payload,payload_sha256 FROM ref_core.staged_source_record WHERE run_id=%s ORDER BY ordinal,record_id""",(run_id,)).fetchall()
 return tuple({"record_id":r[0],"artifact_id":r[1],"source_namespace":r[2],"source_identifier":r[3],"ordinal":r[4],"payload":r[5],"payload_sha256":r[6]} for r in rows)
