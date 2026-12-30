CREATE TABLE ref_core.ingestion_run (
 run_id uuid PRIMARY KEY,dataset_id uuid NOT NULL,release_id uuid NOT NULL,rights_assessment_id uuid NOT NULL,
 rights_policy_version text NOT NULL CHECK(btrim(rights_policy_version)<>''),adapter_name text NOT NULL CHECK(btrim(adapter_name)<>''),
 adapter_version text NOT NULL CHECK(btrim(adapter_version)<>''),requested_by text NOT NULL CHECK(btrim(requested_by)<>''),
 purpose text NOT NULL CHECK(btrim(purpose)<>''),parameters jsonb NOT NULL DEFAULT '{}'::jsonb CHECK(jsonb_typeof(parameters)='object'),
 status text NOT NULL DEFAULT 'CREATED' CHECK(status IN ('CREATED','FETCHING','STAGING','VALIDATING','READY','REJECTED','FAILED')),
 error_code text,created_at timestamptz NOT NULL DEFAULT clock_timestamp(),started_at timestamptz,completed_at timestamptz,
 CHECK((status='FAILED' AND error_code IS NOT NULL AND btrim(error_code)<>'') OR (status<>'FAILED' AND error_code IS NULL)),
 CHECK((status IN ('READY','REJECTED','FAILED'))=(completed_at IS NOT NULL))
);
CREATE INDEX ingestion_run_release_history ON ref_core.ingestion_run(release_id,created_at DESC);
CREATE INDEX ingestion_run_status ON ref_core.ingestion_run(status,created_at DESC);
CREATE TABLE ref_core.staged_artifact (
 artifact_id uuid PRIMARY KEY,run_id uuid NOT NULL REFERENCES ref_core.ingestion_run(run_id) ON DELETE RESTRICT,
 source_uri text NOT NULL CHECK(btrim(source_uri)<>''),media_type text NOT NULL CHECK(btrim(media_type)<>''),
 byte_size bigint NOT NULL CHECK(byte_size>=0),sha256 text NOT NULL CHECK(sha256 ~ '^[0-9a-f]{64}$'),
 retrieved_at timestamptz NOT NULL,created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(artifact_id,run_id)
);
CREATE INDEX staged_artifact_run ON ref_core.staged_artifact(run_id,created_at);
CREATE TABLE ref_core.staged_source_record (
 record_id uuid PRIMARY KEY,run_id uuid NOT NULL REFERENCES ref_core.ingestion_run(run_id) ON DELETE RESTRICT,
 artifact_id uuid NOT NULL,source_namespace text NOT NULL CHECK(btrim(source_namespace)<>''),
 source_identifier text NOT NULL CHECK(btrim(source_identifier)<>''),ordinal bigint NOT NULL CHECK(ordinal>0),
 payload jsonb NOT NULL CHECK(jsonb_typeof(payload)='object'),payload_sha256 text NOT NULL CHECK(payload_sha256 ~ '^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(run_id,source_namespace,source_identifier),UNIQUE(run_id,ordinal),
 FOREIGN KEY(artifact_id,run_id) REFERENCES ref_core.staged_artifact(artifact_id,run_id) ON DELETE RESTRICT
);
CREATE UNIQUE INDEX staged_source_record_artifact_ordinal ON ref_core.staged_source_record(artifact_id,ordinal);
CREATE TRIGGER staged_artifact_immutable BEFORE UPDATE OR DELETE ON ref_core.staged_artifact FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER staged_source_record_immutable BEFORE UPDATE OR DELETE ON ref_core.staged_source_record FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE FUNCTION ref_core.guard_ingestion_run_transition() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF OLD.status IN ('READY','REJECTED','FAILED') THEN RAISE EXCEPTION 'terminal ingestion run is immutable' USING ERRCODE='55000'; END IF;
 IF NOT ((OLD.status='CREATED' AND NEW.status IN ('FETCHING','FAILED')) OR (OLD.status='FETCHING' AND NEW.status IN ('STAGING','FAILED')) OR (OLD.status='STAGING' AND NEW.status IN ('VALIDATING','FAILED')) OR (OLD.status='VALIDATING' AND NEW.status IN ('READY','REJECTED','FAILED'))) THEN
 RAISE EXCEPTION 'invalid ingestion status transition: % -> %',OLD.status,NEW.status USING ERRCODE='23514'; END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER ingestion_run_transition BEFORE UPDATE ON ref_core.ingestion_run FOR EACH ROW EXECUTE FUNCTION ref_core.guard_ingestion_run_transition();
