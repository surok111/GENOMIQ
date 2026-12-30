-- TIM-77 immutable reference releases and reproducible run manifests.
CREATE TABLE ref_core.reference_release (
 release_id uuid PRIMARY KEY,
 release_key text NOT NULL CHECK(btrim(release_key)<>''),
 version text NOT NULL CHECK(btrim(version)<>''),
 purpose text NOT NULL CHECK(btrim(purpose)<>''),
 status text NOT NULL DEFAULT 'DRAFT' CHECK(status IN ('DRAFT','VALIDATING','VALIDATED','PUBLISHED','REJECTED')),
 parent_release_id uuid REFERENCES ref_core.reference_release(release_id) ON DELETE RESTRICT,
 metadata jsonb NOT NULL DEFAULT '{}'::jsonb CHECK(jsonb_typeof(metadata)='object'),
 created_by text NOT NULL CHECK(btrim(created_by)<>''),
 created_at timestamptz NOT NULL,
 published_at timestamptz,
 UNIQUE(release_key,version),
 CHECK((status='PUBLISHED')=(published_at IS NOT NULL))
);
CREATE INDEX reference_release_history ON ref_core.reference_release(release_key,created_at DESC);
CREATE TABLE ref_core.reference_release_member (
 member_id uuid PRIMARY KEY,
 release_id uuid NOT NULL REFERENCES ref_core.reference_release(release_id) ON DELETE RESTRICT,
 member_kind text NOT NULL CHECK(btrim(member_kind)<>''),
 member_ref_id uuid NOT NULL,
 artifact_sha256 text NOT NULL CHECK(artifact_sha256 ~ '^[0-9a-f]{64}$'),
 byte_size bigint NOT NULL CHECK(byte_size>=0),
 rights_assessment_id uuid NOT NULL,
 rights_policy_version text NOT NULL CHECK(btrim(rights_policy_version)<>''),
 rights_status text NOT NULL CHECK(btrim(rights_status)<>''),
 ordinal integer NOT NULL CHECK(ordinal>0),
 metadata jsonb NOT NULL DEFAULT '{}'::jsonb CHECK(jsonb_typeof(metadata)='object'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(release_id,member_kind,member_ref_id),
 UNIQUE(release_id,ordinal)
);
CREATE INDEX reference_release_member_lookup ON ref_core.reference_release_member(member_ref_id,member_kind);
CREATE TABLE ref_core.reference_release_validation (
 validation_id uuid PRIMARY KEY,
 release_id uuid NOT NULL REFERENCES ref_core.reference_release(release_id) ON DELETE RESTRICT,
 ruleset_version text NOT NULL CHECK(btrim(ruleset_version)<>''),
 outcome text NOT NULL CHECK(outcome IN ('PASSED','REJECTED')),
 report jsonb NOT NULL CHECK(jsonb_typeof(report)='object'),
 report_sha256 text NOT NULL CHECK(report_sha256 ~ '^[0-9a-f]{64}$'),
 validated_by text NOT NULL CHECK(btrim(validated_by)<>''),
 validated_at timestamptz NOT NULL
);
CREATE INDEX reference_release_validation_history ON ref_core.reference_release_validation(release_id,validated_at DESC);

CREATE TABLE ref_core.run_manifest (
 run_id uuid PRIMARY KEY,
 schema_version text NOT NULL CHECK(btrim(schema_version)<>''),
 operation text NOT NULL CHECK(btrim(operation)<>''),
 engine_name text NOT NULL CHECK(btrim(engine_name)<>''),
 engine_version text NOT NULL CHECK(btrim(engine_version)<>''),
 build_digest text NOT NULL CHECK(build_digest ~ '^[0-9a-f]{64}$'),
 reference_release_id uuid REFERENCES ref_core.reference_release(release_id) ON DELETE RESTRICT,
 parameters jsonb NOT NULL CHECK(jsonb_typeof(parameters)='object'),
 environment jsonb NOT NULL DEFAULT '{}'::jsonb CHECK(jsonb_typeof(environment)='object'),
 requested_by text NOT NULL CHECK(btrim(requested_by)<>''),
 manifest_digest text NOT NULL CHECK(manifest_digest ~ '^[0-9a-f]{64}$'),
 status text NOT NULL DEFAULT 'CREATED' CHECK(status IN ('CREATED','VALIDATING','READY','RUNNING','SUCCEEDED','PARTIAL','BLOCKED','FAILED','CANCELLED')),
 error_code text,
 status_reason text,
 created_at timestamptz NOT NULL,
 started_at timestamptz,
 completed_at timestamptz,
 CHECK((status IN ('SUCCEEDED','PARTIAL','BLOCKED','FAILED','CANCELLED'))=(completed_at IS NOT NULL)),
 CHECK((status='FAILED')=(error_code IS NOT NULL)),
 CHECK(error_code IS NULL OR btrim(error_code)<>''),
 CHECK(status_reason IS NULL OR btrim(status_reason)<>'')
);
CREATE INDEX run_manifest_release_history ON ref_core.run_manifest(reference_release_id,created_at DESC);
CREATE INDEX run_manifest_status_history ON ref_core.run_manifest(status,created_at DESC);
CREATE TABLE ref_core.run_input (
 input_record_id uuid PRIMARY KEY,
 run_id uuid NOT NULL REFERENCES ref_core.run_manifest(run_id) ON DELETE RESTRICT,
 input_kind text NOT NULL CHECK(btrim(input_kind)<>''),
 input_ref_id uuid NOT NULL,
 content_sha256 text NOT NULL CHECK(content_sha256 ~ '^[0-9a-f]{64}$'),
 ordinal integer NOT NULL CHECK(ordinal>0),
 metadata jsonb NOT NULL DEFAULT '{}'::jsonb CHECK(jsonb_typeof(metadata)='object'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(run_id,ordinal), UNIQUE(run_id,input_kind,input_ref_id)
);
CREATE INDEX run_input_ref_lookup ON ref_core.run_input(input_kind,input_ref_id);
CREATE TABLE ref_core.run_output (
 output_record_id uuid PRIMARY KEY,
 run_id uuid NOT NULL REFERENCES ref_core.run_manifest(run_id) ON DELETE RESTRICT,
 output_kind text NOT NULL CHECK(btrim(output_kind)<>''),
 output_ref_id uuid NOT NULL,
 content_sha256 text NOT NULL CHECK(content_sha256 ~ '^[0-9a-f]{64}$'),
 ordinal integer NOT NULL CHECK(ordinal>0),
 metadata jsonb NOT NULL DEFAULT '{}'::jsonb CHECK(jsonb_typeof(metadata)='object'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(run_id,ordinal), UNIQUE(run_id,output_kind,output_ref_id)
);
CREATE INDEX run_output_ref_lookup ON ref_core.run_output(output_kind,output_ref_id);
CREATE TABLE ref_core.run_status_event (
 event_id uuid PRIMARY KEY,
 run_id uuid NOT NULL REFERENCES ref_core.run_manifest(run_id) ON DELETE RESTRICT,
 previous_status text,
 new_status text NOT NULL,
 reason_code text,
 details jsonb NOT NULL DEFAULT '{}'::jsonb CHECK(jsonb_typeof(details)='object'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX run_status_event_history ON ref_core.run_status_event(run_id,created_at,event_id);

CREATE FUNCTION ref_core.guard_reference_release_transition() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF OLD.status IN ('PUBLISHED','REJECTED') THEN RAISE EXCEPTION 'terminal reference release is immutable' USING ERRCODE='55000'; END IF;
 IF (NEW.release_id,NEW.release_key,NEW.version,NEW.purpose,NEW.parent_release_id,NEW.metadata,NEW.created_by,NEW.created_at)
    IS DISTINCT FROM (OLD.release_id,OLD.release_key,OLD.version,OLD.purpose,OLD.parent_release_id,OLD.metadata,OLD.created_by,OLD.created_at) THEN
   RAISE EXCEPTION 'reference release definition is immutable' USING ERRCODE='55000';
 END IF;
 IF NOT ((OLD.status='DRAFT' AND NEW.status='VALIDATING') OR
         (OLD.status='VALIDATING' AND NEW.status IN ('VALIDATED','REJECTED')) OR
         (OLD.status='VALIDATED' AND NEW.status='PUBLISHED')) THEN
   RAISE EXCEPTION 'invalid reference release transition: % -> %',OLD.status,NEW.status USING ERRCODE='23514';
 END IF;
 IF NEW.status='VALIDATED' AND NOT EXISTS (SELECT 1 FROM ref_core.reference_release_validation v WHERE v.release_id=OLD.release_id AND v.outcome='PASSED') THEN
   RAISE EXCEPTION 'passed release validation required' USING ERRCODE='23514';
 END IF;
 IF NEW.status='PUBLISHED' AND (NOT EXISTS (SELECT 1 FROM ref_core.reference_release_member m WHERE m.release_id=OLD.release_id)
   OR EXISTS (SELECT 1 FROM ref_core.reference_release_member m WHERE m.release_id=OLD.release_id AND m.rights_status NOT IN ('VERIFIED','PERMITTED'))) THEN
   RAISE EXCEPTION 'release members and verified rights required' USING ERRCODE='23514';
 END IF;
 IF NEW.status='PUBLISHED' THEN NEW.published_at=clock_timestamp(); ELSE NEW.published_at=NULL; END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER reference_release_transition BEFORE UPDATE ON ref_core.reference_release FOR EACH ROW EXECUTE FUNCTION ref_core.guard_reference_release_transition();
CREATE FUNCTION ref_core.guard_release_member_insert() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NOT EXISTS (SELECT 1 FROM ref_core.reference_release WHERE release_id=NEW.release_id AND status='DRAFT') THEN
  RAISE EXCEPTION 'release members can only be added to DRAFT releases' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER release_member_draft_only BEFORE INSERT ON ref_core.reference_release_member FOR EACH ROW EXECUTE FUNCTION ref_core.guard_release_member_insert();

CREATE FUNCTION ref_core.guard_run_manifest_transition() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF OLD.status IN ('SUCCEEDED','PARTIAL','BLOCKED','FAILED','CANCELLED') THEN RAISE EXCEPTION 'terminal run is immutable' USING ERRCODE='55000'; END IF;
 IF (NEW.run_id,NEW.schema_version,NEW.operation,NEW.engine_name,NEW.engine_version,NEW.build_digest,NEW.reference_release_id,NEW.parameters,NEW.environment,NEW.requested_by,NEW.manifest_digest,NEW.created_at)
    IS DISTINCT FROM (OLD.run_id,OLD.schema_version,OLD.operation,OLD.engine_name,OLD.engine_version,OLD.build_digest,OLD.reference_release_id,OLD.parameters,OLD.environment,OLD.requested_by,OLD.manifest_digest,OLD.created_at) THEN
  RAISE EXCEPTION 'run manifest definition is immutable' USING ERRCODE='55000';
 END IF;
 IF NOT ((OLD.status='CREATED' AND NEW.status IN ('VALIDATING','BLOCKED','FAILED','CANCELLED')) OR
         (OLD.status='VALIDATING' AND NEW.status IN ('READY','BLOCKED','FAILED','CANCELLED')) OR
         (OLD.status='READY' AND NEW.status IN ('RUNNING','BLOCKED','CANCELLED')) OR
         (OLD.status='RUNNING' AND NEW.status IN ('SUCCEEDED','PARTIAL','FAILED','CANCELLED'))) THEN
  RAISE EXCEPTION 'invalid run transition: % -> %',OLD.status,NEW.status USING ERRCODE='23514';
 END IF;
 IF NEW.status='RUNNING' THEN NEW.started_at=COALESCE(OLD.started_at,clock_timestamp()); END IF;
 IF NEW.status IN ('SUCCEEDED','PARTIAL','BLOCKED','FAILED','CANCELLED') THEN NEW.completed_at=clock_timestamp(); END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER run_manifest_transition BEFORE UPDATE ON ref_core.run_manifest FOR EACH ROW EXECUTE FUNCTION ref_core.guard_run_manifest_transition();

CREATE FUNCTION ref_core.guard_run_child_insert() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE parent_status text;
BEGIN
 SELECT status INTO parent_status FROM ref_core.run_manifest WHERE run_id=NEW.run_id;
 IF parent_status NOT IN ('CREATED','VALIDATING','READY','RUNNING') THEN
  RAISE EXCEPTION 'run inputs and outputs cannot be added after terminal state' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER run_input_open_run BEFORE INSERT ON ref_core.run_input FOR EACH ROW EXECUTE FUNCTION ref_core.guard_run_child_insert();
CREATE TRIGGER run_output_open_run BEFORE INSERT ON ref_core.run_output FOR EACH ROW EXECUTE FUNCTION ref_core.guard_run_child_insert();

CREATE FUNCTION ref_core.reject_run_event_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'run status events are append-only' USING ERRCODE='55000'; END; $$;
CREATE TRIGGER run_status_event_immutable BEFORE UPDATE OR DELETE ON ref_core.run_status_event FOR EACH ROW EXECUTE FUNCTION ref_core.reject_run_event_mutation();
CREATE TRIGGER release_member_immutable BEFORE UPDATE OR DELETE ON ref_core.reference_release_member FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER release_validation_immutable BEFORE UPDATE OR DELETE ON ref_core.reference_release_validation FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER run_input_immutable BEFORE UPDATE OR DELETE ON ref_core.run_input FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER run_output_immutable BEFORE UPDATE OR DELETE ON ref_core.run_output FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();

ALTER TABLE ref_core.assertion ADD CONSTRAINT assertion_run_manifest_fk
 FOREIGN KEY(run_manifest_id) REFERENCES ref_core.run_manifest(run_id) ON DELETE RESTRICT NOT VALID;
