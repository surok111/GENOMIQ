-- TIM-80 close provenance and rights-publication integrity gaps.
-- Forward-only: existing release members must be backed by explicit assessments
-- before this migration can be applied. No rights are inferred or grandfathered.

-- Bind a source context's staged record to the same artifact and ingestion run.
ALTER TABLE ref_core.staged_source_record
    ADD CONSTRAINT staged_source_record_record_run_artifact_key
    UNIQUE (record_id, run_id, artifact_id);

ALTER TABLE ref_core.source_context
    DROP CONSTRAINT source_context_staged_record_id_fkey;

ALTER TABLE ref_core.source_context
    ADD CONSTRAINT source_context_record_run_artifact_fkey
    FOREIGN KEY (staged_record_id, ingestion_run_id, artifact_id)
    REFERENCES ref_core.staged_source_record (record_id, run_id, artifact_id)
    ON DELETE RESTRICT;

-- Rights assessments are immutable, artifact-specific, purpose-specific decisions.
CREATE TABLE ref_core.rights_assessment (
    rights_assessment_id uuid PRIMARY KEY,
    artifact_sha256 text NOT NULL CHECK (artifact_sha256 ~ '^[0-9a-f]{64}$'),
    policy_version text NOT NULL CHECK (btrim(policy_version) <> ''),
    purpose text NOT NULL CHECK (btrim(purpose) <> ''),
    decision text NOT NULL CHECK (decision IN ('PERMITTED', 'DENIED', 'CONDITIONAL', 'UNRESOLVED')),
    assessed_by text NOT NULL CHECK (btrim(assessed_by) <> ''),
    assessment_reference text,
    assessed_at timestamptz NOT NULL,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(metadata) = 'object'),
    CHECK (assessment_reference IS NULL OR btrim(assessment_reference) <> '')
);
CREATE INDEX rights_assessment_artifact_lookup
    ON ref_core.rights_assessment (artifact_sha256, policy_version, purpose);

CREATE TABLE ref_core.rights_assessment_revocation (
    revocation_id uuid PRIMARY KEY,
    rights_assessment_id uuid NOT NULL
        REFERENCES ref_core.rights_assessment(rights_assessment_id) ON DELETE RESTRICT,
    reason text NOT NULL CHECK (btrim(reason) <> ''),
    revoked_by text NOT NULL CHECK (btrim(revoked_by) <> ''),
    revoked_at timestamptz NOT NULL,
    UNIQUE (rights_assessment_id)
);

CREATE TRIGGER rights_assessment_immutable
    BEFORE UPDATE OR DELETE ON ref_core.rights_assessment
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER rights_assessment_revocation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.rights_assessment_revocation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();

ALTER TABLE ref_core.reference_release_member
    ADD CONSTRAINT reference_release_member_rights_assessment_fk
    FOREIGN KEY (rights_assessment_id)
    REFERENCES ref_core.rights_assessment (rights_assessment_id)
    ON DELETE RESTRICT;

CREATE OR REPLACE FUNCTION ref_core.guard_reference_release_transition()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF OLD.status IN ('PUBLISHED','REJECTED') THEN
   RAISE EXCEPTION 'terminal reference release is immutable' USING ERRCODE='55000';
 END IF;
 IF (NEW.release_id,NEW.release_key,NEW.version,NEW.purpose,NEW.parent_release_id,NEW.metadata,NEW.created_by,NEW.created_at)
    IS DISTINCT FROM (OLD.release_id,OLD.release_key,OLD.version,OLD.purpose,OLD.parent_release_id,OLD.metadata,OLD.created_by,OLD.created_at) THEN
   RAISE EXCEPTION 'reference release definition is immutable' USING ERRCODE='55000';
 END IF;
 IF NOT ((OLD.status='DRAFT' AND NEW.status='VALIDATING') OR
         (OLD.status='VALIDATING' AND NEW.status IN ('VALIDATED','REJECTED')) OR
         (OLD.status='VALIDATED' AND NEW.status='PUBLISHED')) THEN
   RAISE EXCEPTION 'invalid reference release transition: % -> %',OLD.status,NEW.status USING ERRCODE='23514';
 END IF;
 IF NEW.status='VALIDATED' AND NOT EXISTS (
   SELECT 1 FROM ref_core.reference_release_validation v
   WHERE v.release_id=OLD.release_id AND v.outcome='PASSED'
 ) THEN
   RAISE EXCEPTION 'passed release validation required' USING ERRCODE='23514';
 END IF;
 IF NEW.status='PUBLISHED' AND (
   NOT EXISTS (SELECT 1 FROM ref_core.reference_release_member m WHERE m.release_id=OLD.release_id)
   OR EXISTS (
     SELECT 1
     FROM ref_core.reference_release_member m
     LEFT JOIN ref_core.rights_assessment ra
       ON ra.rights_assessment_id = m.rights_assessment_id
     LEFT JOIN ref_core.rights_assessment_revocation rr
       ON rr.rights_assessment_id = ra.rights_assessment_id
     WHERE m.release_id = OLD.release_id
       AND (
         m.rights_status NOT IN ('VERIFIED','PERMITTED')
         OR ra.rights_assessment_id IS NULL
         OR ra.decision <> 'PERMITTED'
         OR ra.artifact_sha256 <> m.artifact_sha256
         OR ra.policy_version <> m.rights_policy_version
         OR ra.purpose <> OLD.purpose
         OR rr.revocation_id IS NOT NULL
       )
   )
 ) THEN
   RAISE EXCEPTION 'release members require current artifact- and purpose-matched permitted rights assessments'
     USING ERRCODE='23514';
 END IF;
 IF NEW.status='PUBLISHED' THEN NEW.published_at=clock_timestamp(); ELSE NEW.published_at=NULL; END IF;
 RETURN NEW;
END; $$;
