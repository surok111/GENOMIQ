"""Persistence and immutable history queries for releases and runs (TIM-77)."""
from __future__ import annotations
import hashlib
from uuid import UUID
from datetime import timezone
from psycopg.types.json import Jsonb
from ref_core_schema.release_domain import (
 ReferenceRelease,ReleaseMember,ReleaseStatus,RunManifest,RunInput,RunOutput,RunStatus,
 validate_release_transition,validate_run_transition,
)
from ref_core_schema.identity import canonical_json_bytes

def create_reference_release(conn,release:ReferenceRelease)->UUID:
 conn.execute("""INSERT INTO ref_core.reference_release(release_id,release_key,version,purpose,parent_release_id,metadata,created_by,created_at)
 VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",(release.release_id,release.release_key,release.version,release.purpose,release.parent_release_id,Jsonb(dict(release.metadata)),release.created_by,release.created_at))
 return release.release_id

def add_release_member(conn,release_id:UUID,member:ReleaseMember)->UUID:
 conn.execute("""INSERT INTO ref_core.reference_release_member(member_id,release_id,member_kind,member_ref_id,artifact_sha256,byte_size,rights_assessment_id,rights_policy_version,rights_status,ordinal,metadata)
 VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",(member.member_id,release_id,member.member_kind,member.member_ref_id,member.artifact_sha256,member.byte_size,member.rights_assessment_id,member.rights_policy_version,member.rights_status,member.ordinal,Jsonb(dict(member.metadata))))
 return member.member_id

def record_release_validation(conn,release_id:UUID,*,ruleset_version:str,outcome:str,report:dict,validated_by:str,validated_at)->UUID:
 if outcome not in ("PASSED","REJECTED"): raise ValueError("invalid_release_validation_outcome")
 digest=hashlib.sha256(canonical_json_bytes(report)).hexdigest(); validation_id=__import__("uuid").uuid4()
 conn.execute("""INSERT INTO ref_core.reference_release_validation(validation_id,release_id,ruleset_version,outcome,report,report_sha256,validated_by,validated_at)
 VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",(validation_id,release_id,ruleset_version,outcome,Jsonb(report),digest,validated_by,validated_at))
 return validation_id

def transition_reference_release(conn,release_id:UUID,target:ReleaseStatus)->None:
 row=conn.execute("SELECT status FROM ref_core.reference_release WHERE release_id=%s FOR UPDATE",(release_id,)).fetchone()
 if row is None: raise KeyError(f"reference_release_not_found:{release_id}")
 validate_release_transition(ReleaseStatus(row[0]),target)
 conn.execute("UPDATE ref_core.reference_release SET status=%s WHERE release_id=%s",(target.value,release_id))

def create_run_manifest(conn,manifest:RunManifest)->UUID:
 if manifest.reference_release_id is not None:
  row=conn.execute("SELECT status FROM ref_core.reference_release WHERE release_id=%s",(manifest.reference_release_id,)).fetchone()
  if row is None or row[0]!="PUBLISHED": raise ValueError("run_requires_published_reference_release")
 conn.execute("""INSERT INTO ref_core.run_manifest(run_id,schema_version,operation,engine_name,engine_version,build_digest,reference_release_id,parameters,environment,requested_by,manifest_digest,created_at)
 VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",(manifest.run_id,manifest.schema_version,manifest.operation,manifest.engine_name,manifest.engine_version,manifest.build_digest,manifest.reference_release_id,Jsonb(dict(manifest.parameters)),Jsonb(dict(manifest.environment)),manifest.requested_by,manifest.manifest_digest,manifest.created_at))
 return manifest.run_id

def add_run_input(conn,run_id:UUID,item:RunInput)->UUID:
 conn.execute("""INSERT INTO ref_core.run_input(input_record_id,run_id,input_kind,input_ref_id,content_sha256,ordinal,metadata)
 VALUES (%s,%s,%s,%s,%s,%s,%s)""",(item.input_record_id,run_id,item.input_kind,item.input_id,item.content_sha256,item.ordinal,Jsonb(dict(item.metadata))))
 return item.input_record_id

def add_run_output(conn,run_id:UUID,item:RunOutput)->UUID:
 conn.execute("""INSERT INTO ref_core.run_output(output_record_id,run_id,output_kind,output_ref_id,content_sha256,ordinal,metadata)
 VALUES (%s,%s,%s,%s,%s,%s,%s)""",(item.output_record_id,run_id,item.output_kind,item.output_id,item.content_sha256,item.ordinal,Jsonb(dict(item.metadata))))
 return item.output_record_id

def transition_run(conn,run_id:UUID,target:RunStatus,*,reason_code:str|None=None,details:dict|None=None)->None:
 row=conn.execute("SELECT status FROM ref_core.run_manifest WHERE run_id=%s FOR UPDATE",(run_id,)).fetchone()
 if row is None: raise KeyError(f"run_not_found:{run_id}")
 current=RunStatus(row[0]);validate_run_transition(current,target)
 if target is RunStatus.FAILED and not(reason_code and reason_code.strip()): raise ValueError("failed_run_requires_error_code")
 if target is RunStatus.BLOCKED and not(reason_code and reason_code.strip()): raise ValueError("blocked_run_requires_reason")
 conn.execute("UPDATE ref_core.run_manifest SET status=%s,error_code=%s,status_reason=%s WHERE run_id=%s",(target.value,reason_code if target is RunStatus.FAILED else None,reason_code,run_id))
 conn.execute("INSERT INTO ref_core.run_status_event(event_id,run_id,previous_status,new_status,reason_code,details) VALUES (%s,%s,%s,%s,%s,%s)",(__import__("uuid").uuid4(),run_id,current.value,target.value,reason_code,Jsonb(details or {})))

def get_reference_release(conn,release_id:UUID)->dict|None:
 row=conn.execute("SELECT release_id,release_key,version,purpose,status,parent_release_id,metadata,created_by,created_at,published_at FROM ref_core.reference_release WHERE release_id=%s",(release_id,)).fetchone()
 if row is None:return None
 members=conn.execute("SELECT member_id,member_kind,member_ref_id,artifact_sha256,byte_size,rights_assessment_id,rights_policy_version,rights_status,ordinal,metadata FROM ref_core.reference_release_member WHERE release_id=%s ORDER BY ordinal",(release_id,)).fetchall()
 validations=conn.execute("SELECT validation_id,ruleset_version,outcome,report_sha256,validated_by,validated_at FROM ref_core.reference_release_validation WHERE release_id=%s ORDER BY validated_at,validation_id",(release_id,)).fetchall()
 return {"release":dict(zip(("release_id","release_key","version","purpose","status","parent_release_id","metadata","created_by","created_at","published_at"),row)),"members":[dict(zip(("member_id","member_kind","member_ref_id","artifact_sha256","byte_size","rights_assessment_id","rights_policy_version","rights_status","ordinal","metadata"),m)) for m in members],"validations":[dict(zip(("validation_id","ruleset_version","outcome","report_sha256","validated_by","validated_at"),v)) for v in validations]}

def get_run(conn,run_id:UUID)->dict|None:
 row=conn.execute("SELECT run_id,schema_version,operation,engine_name,engine_version,build_digest,reference_release_id,parameters,environment,requested_by,manifest_digest,status,error_code,status_reason,created_at,started_at,completed_at FROM ref_core.run_manifest WHERE run_id=%s",(run_id,)).fetchone()
 if row is None:return None
 inputs=conn.execute("SELECT input_record_id,input_kind,input_ref_id,content_sha256,ordinal,metadata FROM ref_core.run_input WHERE run_id=%s ORDER BY ordinal",(run_id,)).fetchall()
 outputs=conn.execute("SELECT output_record_id,output_kind,output_ref_id,content_sha256,ordinal,metadata FROM ref_core.run_output WHERE run_id=%s ORDER BY ordinal",(run_id,)).fetchall()
 events=conn.execute("SELECT previous_status,new_status,reason_code,details,created_at FROM ref_core.run_status_event WHERE run_id=%s ORDER BY created_at,event_id",(run_id,)).fetchall()
 manifest=dict(zip(("run_id","schema_version","operation","engine_name","engine_version","build_digest","reference_release_id","parameters","environment","requested_by","manifest_digest","status","error_code","status_reason","created_at","started_at","completed_at"),row))
 canonical={"schema_version":manifest["schema_version"],"run_id":str(manifest["run_id"]),"operation":manifest["operation"],
  "engine":{"name":manifest["engine_name"],"version":manifest["engine_version"],"build_digest":manifest["build_digest"]},
  "reference_release_id":str(manifest["reference_release_id"]) if manifest["reference_release_id"] else None,
  "parameters":manifest["parameters"],"environment":manifest["environment"],"requested_by":manifest["requested_by"],
  "created_at":manifest["created_at"].astimezone(timezone.utc).isoformat()}
 expected=hashlib.sha256(b"GENOMIQ:RUN-MANIFEST:v1"+bytes([0])+canonical_json_bytes(canonical)).hexdigest()
 manifest["integrity_valid"]=(expected==manifest["manifest_digest"])
 return {"manifest":manifest,"inputs":[dict(zip(("input_record_id","input_kind","input_id","content_sha256","ordinal","metadata"),x)) for x in inputs],"outputs":[dict(zip(("output_record_id","output_kind","output_id","content_sha256","ordinal","metadata"),x)) for x in outputs],"events":[dict(zip(("previous_status","new_status","reason_code","details","created_at"),x)) for x in events]}

def compare_runs(conn,left_run_id:UUID,right_run_id:UUID)->dict:
 left=get_run(conn,left_run_id);right=get_run(conn,right_run_id)
 if left is None or right is None: raise KeyError("run_not_found")
 a,b=left["manifest"],right["manifest"]
 def signatures(run,collection_key,kind_key,id_key):
  return tuple((x[kind_key],str(x[id_key]),x["content_sha256"]) for x in run[collection_key])
 input_equal=signatures(left,"inputs","input_kind","input_id")==signatures(right,"inputs","input_kind","input_id")
 output_equal=signatures(left,"outputs","output_kind","output_id")==signatures(right,"outputs","output_kind","output_id")
 comparable=(a["schema_version"]==b["schema_version"]) and a["integrity_valid"] and b["integrity_valid"]
 engine_equal=(a["engine_name"],a["engine_version"],a["build_digest"])==(b["engine_name"],b["engine_version"],b["build_digest"])
 parameters_equal=a["parameters"]==b["parameters"]
 release_equal=a["reference_release_id"]==b["reference_release_id"]
 operation_equal=a["operation"]==b["operation"]
 environment_equal=a["environment"]==b["environment"]
 exact=comparable and input_equal and output_equal and engine_equal and parameters_equal and release_equal and operation_equal and environment_equal
 return {"status":"EXACT_MATCH" if exact else ("CHANGED" if comparable else "INCOMPARABLE"),"inputs_equal":input_equal,"outputs_equal":output_equal,"engine_equal":engine_equal,"parameters_equal":parameters_equal,"reference_release_equal":release_equal,"operation_equal":operation_equal,"environment_equal":environment_equal}
