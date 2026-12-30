-- Request identity precedes provider execution. A run still owns all evidence.
CREATE TABLE wes_wgs.annotation_request (
    request_id text PRIMARY KEY CHECK (request_id ~ '^[0-9a-f]{64}$'),
    fingerprint text NOT NULL CHECK (fingerprint ~ '^[0-9a-f]{64}$'),
    payload jsonb NOT NULL CHECK (jsonb_typeof(payload) = 'object'),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX annotation_request_fingerprint ON wes_wgs.annotation_request(fingerprint);

CREATE TABLE wes_wgs.annotation_request_event (
    request_id text NOT NULL REFERENCES wes_wgs.annotation_request,
    attempt integer NOT NULL CHECK (attempt > 0),
    phase smallint NOT NULL CHECK (phase IN (1,2)),
    predecessor smallint GENERATED ALWAYS AS (CASE WHEN phase=2 THEN 1 END) STORED,
    run_id text REFERENCES wes_wgs.annotation_run,
    error text,
    occurred_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (request_id, attempt, phase),
    FOREIGN KEY (request_id, attempt, predecessor) REFERENCES wes_wgs.annotation_request_event,
    CHECK ((phase=1 AND run_id IS NULL AND error IS NULL)
        OR (phase=2 AND num_nonnulls(run_id,error)=1))
);
CREATE INDEX annotation_request_run ON wes_wgs.annotation_request_event(run_id);
CREATE INDEX annotation_assertion_object ON wes_wgs.annotation_assertion(semantic_key,run_id);
CREATE INDEX annotation_run_provider ON wes_wgs.annotation_run((manifest->>'mode'),created_at);

CREATE TRIGGER annotation_request_immutable BEFORE UPDATE OR DELETE ON wes_wgs.annotation_request
    FOR EACH ROW EXECUTE FUNCTION wes_wgs.reject_v2_evidence_mutation();
CREATE TRIGGER annotation_request_event_immutable BEFORE UPDATE OR DELETE ON wes_wgs.annotation_request_event
    FOR EACH ROW EXECUTE FUNCTION wes_wgs.reject_v2_evidence_mutation();

CREATE VIEW wes_wgs.annotation_evidence AS
SELECT c.run_id,c.semantic_key,c.record_id,c.locator,c.claim,c.artifact_id,
       a.provider,a.dataset,a.release,a.sha256,a.retrieved_at,a.rights,
       r.manifest->>'adapter' AS adapter,r.manifest->>'parser' AS parser,
       r.manifest #> '{normalized,outcome,reference}' AS reference_context
FROM wes_wgs.annotation_assertion c
JOIN wes_wgs.annotation_artifact a USING (artifact_id)
JOIN wes_wgs.annotation_run r USING (run_id,semantic_key,artifact_id);
