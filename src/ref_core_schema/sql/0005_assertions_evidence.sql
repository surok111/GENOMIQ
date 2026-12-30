-- TIM-75 immutable assertions, evidence, evidence links and source contexts.
CREATE TABLE ref_core.source_context (
 context_id uuid PRIMARY KEY,
 ingestion_run_id uuid NOT NULL REFERENCES ref_core.ingestion_run(run_id) ON DELETE RESTRICT,
 artifact_id uuid NOT NULL,
 staged_record_id uuid NOT NULL REFERENCES ref_core.staged_source_record(record_id) ON DELETE RESTRICT,
 rights_assessment_id uuid NOT NULL,
 rights_policy_version text NOT NULL CHECK(btrim(rights_policy_version)<>''),
 provider text NOT NULL CHECK(btrim(provider)<>''),
 dataset_release text NOT NULL CHECK(btrim(dataset_release)<>''),
 adapter_name text NOT NULL CHECK(btrim(adapter_name)<>''),
 adapter_version text NOT NULL CHECK(btrim(adapter_version)<>''),
 artifact_sha256 text NOT NULL CHECK(artifact_sha256 ~ '^[0-9a-f]{64}$'),
 artifact_uri text NOT NULL CHECK(btrim(artifact_uri)<>''),
 source_namespace text NOT NULL CHECK(btrim(source_namespace)<>''),
 source_identifier text NOT NULL CHECK(btrim(source_identifier)<>''),
 record_payload_sha256 text NOT NULL CHECK(record_payload_sha256 ~ '^[0-9a-f]{64}$'),
 parser_version text NOT NULL CHECK(btrim(parser_version)<>''),
 parameters jsonb NOT NULL DEFAULT '{}'::jsonb CHECK(jsonb_typeof(parameters)='object'),
 reference_context jsonb CHECK(reference_context IS NULL OR jsonb_typeof(reference_context)='object'),
 rights_status text NOT NULL CHECK(btrim(rights_status)<>''),
 captured_at timestamptz NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(artifact_id,ingestion_run_id) REFERENCES ref_core.staged_artifact(artifact_id,run_id) ON DELETE RESTRICT
);
CREATE INDEX source_context_run_history ON ref_core.source_context(ingestion_run_id,captured_at);
CREATE INDEX source_context_source_lookup ON ref_core.source_context(source_namespace,source_identifier,dataset_release);

CREATE TABLE ref_core.assertion (
 assertion_id uuid PRIMARY KEY,
 assertion_type text NOT NULL CHECK(btrim(assertion_type)<>''),
 kind text NOT NULL CHECK(kind IN ('OBSERVED','COMPUTED','SOURCE_ASSERTION','CURATED')),
 applicability text NOT NULL CHECK(applicability IN ('APPLICABLE','CONDITIONAL','NOT_APPLICABLE','UNRESOLVED')),
 value_state text NOT NULL CHECK(value_state IN ('PRESENT','ZERO','UNKNOWN','NOT_REPORTED','NOT_APPLICABLE','NOT_FOUND','NOT_ASSESSED','UNSUPPORTED','AMBIGUOUS','CONFLICTING','ERROR')),
 value_payload jsonb,
 created_by text NOT NULL CHECK(btrim(created_by)<>''),
 object_id uuid REFERENCES ref_core.genomic_object(object_id) ON DELETE RESTRICT,
 annotation_id uuid REFERENCES ref_core.annotation_item(annotation_id) ON DELETE RESTRICT,
 source_context_id uuid REFERENCES ref_core.source_context(context_id) ON DELETE RESTRICT,
 run_manifest_id uuid,
 reason_code text,
 taxonomy_version text NOT NULL CHECK(btrim(taxonomy_version)<>''),
 created_at timestamptz NOT NULL,
 CHECK(num_nonnulls(object_id,annotation_id)=1),
 CHECK((value_state IN ('PRESENT','ZERO') AND value_payload IS NOT NULL AND jsonb_typeof(value_payload)='object') OR (value_state NOT IN ('PRESENT','ZERO') AND value_payload IS NULL)),
 CHECK(value_state NOT IN ('UNSUPPORTED','AMBIGUOUS','CONFLICTING','ERROR') OR (reason_code IS NOT NULL AND btrim(reason_code)<>'')),
 CHECK(reason_code IS NULL OR btrim(reason_code)<>''),
 CHECK(kind<>'SOURCE_ASSERTION' OR source_context_id IS NOT NULL),
 CHECK(kind<>'COMPUTED' OR run_manifest_id IS NOT NULL)
);
CREATE INDEX assertion_object_history ON ref_core.assertion(object_id,created_at,assertion_id) WHERE object_id IS NOT NULL;
CREATE INDEX assertion_annotation_history ON ref_core.assertion(annotation_id,created_at,assertion_id) WHERE annotation_id IS NOT NULL;
CREATE INDEX assertion_type_state ON ref_core.assertion(assertion_type,value_state,created_at);

CREATE TABLE ref_core.evidence (
 evidence_id uuid PRIMARY KEY,
 evidence_type text NOT NULL CHECK(evidence_type IN ('SOURCE_RECORD','SOURCE_EXCERPT','COMPUTED_ARTIFACT','CURATED_RATIONALE','EXTERNAL_REFERENCE')),
 availability text NOT NULL CHECK(availability IN ('STORED','METADATA_ONLY','NOT_CAPTURED','RESTRICTED')),
 media_type text NOT NULL CHECK(btrim(media_type)<>''),
 captured_by text NOT NULL CHECK(btrim(captured_by)<>''),
 content_sha256 text CHECK(content_sha256 IS NULL OR content_sha256 ~ '^[0-9a-f]{64}$'),
 content_locator text,
 payload jsonb CHECK(payload IS NULL OR jsonb_typeof(payload)='object'),
 source_context_id uuid REFERENCES ref_core.source_context(context_id) ON DELETE RESTRICT,
 captured_at timestamptz NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK(availability<>'STORED' OR content_sha256 IS NOT NULL),
 CHECK(availability<>'RESTRICTED' OR payload IS NULL),
 CHECK(availability<>'NOT_CAPTURED' OR (payload IS NULL AND content_sha256 IS NULL))
);
CREATE INDEX evidence_digest_lookup ON ref_core.evidence(content_sha256) WHERE content_sha256 IS NOT NULL;
CREATE INDEX evidence_context_lookup ON ref_core.evidence(source_context_id);

CREATE TABLE ref_core.assertion_evidence (
 assertion_evidence_id uuid PRIMARY KEY,
 assertion_id uuid NOT NULL REFERENCES ref_core.assertion(assertion_id) ON DELETE RESTRICT,
 evidence_id uuid NOT NULL REFERENCES ref_core.evidence(evidence_id) ON DELETE RESTRICT,
 relation text NOT NULL CHECK(relation IN ('SUPPORTS','REFUTES','QUALIFIES','CONTEXTUALIZES','DERIVED_FROM')),
 ordinal integer NOT NULL CHECK(ordinal>0),
 note text CHECK(note IS NULL OR btrim(note)<>''),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(assertion_id,evidence_id,relation,ordinal)
);
CREATE INDEX assertion_evidence_by_evidence ON ref_core.assertion_evidence(evidence_id,assertion_id);

CREATE TABLE ref_core.assertion_relation (
 relation_id uuid PRIMARY KEY,
 subject_assertion_id uuid NOT NULL REFERENCES ref_core.assertion(assertion_id) ON DELETE RESTRICT,
 object_assertion_id uuid NOT NULL REFERENCES ref_core.assertion(assertion_id) ON DELETE RESTRICT,
 relation text NOT NULL CHECK(relation IN ('SUPERSEDES','RETRACTS','DUPLICATES','DERIVED_FROM','CORRECTS')),
 created_by text NOT NULL CHECK(btrim(created_by)<>''),
 reason_code text NOT NULL CHECK(btrim(reason_code)<>''),
 created_at timestamptz NOT NULL,
 CHECK(subject_assertion_id<>object_assertion_id),
 UNIQUE(subject_assertion_id,object_assertion_id,relation)
);
CREATE INDEX assertion_relation_subject ON ref_core.assertion_relation(subject_assertion_id,created_at);
CREATE INDEX assertion_relation_object ON ref_core.assertion_relation(object_assertion_id,created_at);

CREATE TRIGGER source_context_immutable BEFORE UPDATE OR DELETE ON ref_core.source_context FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER assertion_immutable BEFORE UPDATE OR DELETE ON ref_core.assertion FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER evidence_immutable BEFORE UPDATE OR DELETE ON ref_core.evidence FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER assertion_evidence_immutable BEFORE UPDATE OR DELETE ON ref_core.assertion_evidence FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER assertion_relation_immutable BEFORE UPDATE OR DELETE ON ref_core.assertion_relation FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
