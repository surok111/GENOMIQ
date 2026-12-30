"""Append-only persistence and provenance queries for assertions and evidence."""
from __future__ import annotations
from uuid import UUID
from psycopg.types.json import Jsonb
from ref_core_schema.assertion_domain import Assertion,AssertionRelation,Evidence,EvidenceLink,SourceContext

def persist_source_context(conn, context: SourceContext) -> UUID:
    conn.execute("""INSERT INTO ref_core.source_context(context_id,ingestion_run_id,artifact_id,staged_record_id,rights_assessment_id,rights_policy_version,provider,dataset_release,adapter_name,adapter_version,artifact_sha256,artifact_uri,source_namespace,source_identifier,record_payload_sha256,parser_version,parameters,reference_context,rights_status,captured_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",(context.context_id,context.ingestion_run_id,context.artifact_id,context.staged_record_id,context.rights_assessment_id,context.rights_policy_version,context.provider,context.dataset_release,context.adapter_name,context.adapter_version,context.artifact_sha256,context.artifact_uri,context.source_namespace,context.source_identifier,context.record_payload_sha256,context.parser_version,Jsonb(dict(context.parameters)),Jsonb(dict(context.reference_context)) if context.reference_context is not None else None,context.rights_status,context.captured_at))
    return context.context_id

def persist_assertion(conn, assertion: Assertion) -> UUID:
    conn.execute("""INSERT INTO ref_core.assertion(assertion_id,assertion_type,kind,applicability,value_state,value_payload,created_by,object_id,annotation_id,source_context_id,run_manifest_id,reason_code,taxonomy_version,created_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",(assertion.assertion_id,assertion.assertion_type,assertion.kind.value,assertion.applicability.value,assertion.value_state.value,Jsonb(dict(assertion.value)) if assertion.value is not None else None,assertion.created_by,assertion.object_id,assertion.annotation_id,assertion.source_context_id,assertion.run_manifest_id,assertion.reason_code,assertion.taxonomy_version,assertion.created_at))
    return assertion.assertion_id

def persist_evidence(conn, evidence: Evidence) -> UUID:
    conn.execute("""INSERT INTO ref_core.evidence(evidence_id,evidence_type,availability,media_type,captured_by,content_sha256,content_locator,payload,source_context_id,captured_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",(evidence.evidence_id,evidence.evidence_type.value,evidence.availability.value,evidence.media_type,evidence.captured_by,evidence.content_sha256,evidence.content_locator,Jsonb(dict(evidence.payload)) if evidence.payload is not None else None,evidence.source_context_id,evidence.captured_at))
    return evidence.evidence_id

def link_evidence(conn, link: EvidenceLink) -> UUID:
    conn.execute("""INSERT INTO ref_core.assertion_evidence(assertion_evidence_id,assertion_id,evidence_id,relation,ordinal,note) VALUES (%s,%s,%s,%s,%s,%s)""",(link.link_id,link.assertion_id,link.evidence_id,link.relation.value,link.ordinal,link.note))
    return link.link_id

def relate_assertions(conn, relation: AssertionRelation) -> UUID:
    conn.execute("""INSERT INTO ref_core.assertion_relation(relation_id,subject_assertion_id,object_assertion_id,relation,created_by,reason_code,created_at) VALUES (%s,%s,%s,%s,%s,%s,%s)""",(relation.relation_id,relation.subject_assertion_id,relation.object_assertion_id,relation.relation.value,relation.created_by,relation.reason_code,relation.created_at))
    return relation.relation_id

def get_assertion_provenance(conn, assertion_id: UUID) -> dict|None:
    row=conn.execute("""SELECT a.assertion_id,a.assertion_type,a.kind,a.applicability,a.value_state,a.value_payload,a.created_by,a.object_id,a.annotation_id,a.source_context_id,a.run_manifest_id,a.reason_code,a.taxonomy_version,a.created_at FROM ref_core.assertion a WHERE a.assertion_id=%s""",(assertion_id,)).fetchone()
    if row is None:return None
    evidence=conn.execute("""SELECT e.evidence_id,e.evidence_type,e.availability,e.media_type,e.content_sha256,e.content_locator,e.payload,e.source_context_id,e.captured_at,ae.relation,ae.ordinal,ae.note FROM ref_core.assertion_evidence ae JOIN ref_core.evidence e USING(evidence_id) WHERE ae.assertion_id=%s ORDER BY ae.ordinal,ae.assertion_evidence_id""",(assertion_id,)).fetchall()
    relations=conn.execute("""SELECT relation_id,subject_assertion_id,object_assertion_id,relation,created_by,reason_code,created_at FROM ref_core.assertion_relation WHERE subject_assertion_id=%s OR object_assertion_id=%s ORDER BY created_at,relation_id""",(assertion_id,assertion_id)).fetchall()
    context=None
    if row[9] is not None:
        c=conn.execute("""SELECT context_id,ingestion_run_id,artifact_id,rights_assessment_id,rights_policy_version,provider,dataset_release,adapter_name,adapter_version,artifact_sha256,artifact_uri,source_namespace,source_identifier,record_payload_sha256,parser_version,parameters,reference_context,rights_status,captured_at FROM ref_core.source_context WHERE context_id=%s""",(row[9],)).fetchone()
        context=dict(zip(("context_id","ingestion_run_id","artifact_id","rights_assessment_id","rights_policy_version","provider","dataset_release","adapter_name","adapter_version","artifact_sha256","artifact_uri","source_namespace","source_identifier","record_payload_sha256","parser_version","parameters","reference_context","rights_status","captured_at"),c)) if c else None
    return {"assertion":dict(zip(("assertion_id","assertion_type","kind","applicability","value_state","value","created_by","object_id","annotation_id","source_context_id","run_manifest_id","reason_code","taxonomy_version","created_at"),row)),"source_context":context,"evidence":[dict(zip(("evidence_id","evidence_type","availability","media_type","content_sha256","content_locator","payload","source_context_id","captured_at","relation","ordinal","note"),x)) for x in evidence],"relations":[dict(zip(("relation_id","subject_assertion_id","object_assertion_id","relation","created_by","reason_code","created_at"),x)) for x in relations]}

def list_assertions_for_object(conn, object_id: UUID) -> tuple[dict,...]:
    rows=conn.execute("""SELECT assertion_id,assertion_type,kind,applicability,value_state,value_payload,created_by,source_context_id,run_manifest_id,created_at FROM ref_core.assertion WHERE object_id=%s ORDER BY created_at,assertion_id""",(object_id,)).fetchall()
    return tuple(dict(zip(("assertion_id","assertion_type","kind","applicability","value_state","value","created_by","source_context_id","run_manifest_id","created_at"),r)) for r in rows)
