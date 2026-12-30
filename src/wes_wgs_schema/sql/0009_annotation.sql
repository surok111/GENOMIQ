-- One artifact is an immutable provider response under a specific release.
CREATE TABLE wes_wgs.annotation_artifact (
    artifact_id text PRIMARY KEY CHECK (artifact_id ~ '^[0-9a-f]{64}$'),
    provider text NOT NULL,
    dataset text NOT NULL,
    release text NOT NULL CHECK (release <> ''),
    source_url text NOT NULL,
    retrieved_at timestamptz NOT NULL,
    rights jsonb NOT NULL CHECK (jsonb_typeof(rights) = 'object'),
    sha256 text NOT NULL CHECK (sha256 = encode(public.digest(payload, 'sha256'), 'hex')),
    payload bytea NOT NULL
);
CREATE INDEX annotation_release ON wes_wgs.annotation_artifact(provider, dataset, release);

CREATE TABLE wes_wgs.annotation_run (
    run_id text PRIMARY KEY CHECK (run_id ~ '^[0-9a-f]{64}$'),
    semantic_key text REFERENCES wes_wgs.semantic_edit_v1,
    artifact_id text REFERENCES wes_wgs.annotation_artifact,
    manifest jsonb NOT NULL CHECK (jsonb_typeof(manifest) = 'object'),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (run_id, semantic_key, artifact_id)
);
CREATE INDEX annotation_history ON wes_wgs.annotation_run(semantic_key, created_at);
CREATE INDEX annotation_source ON wes_wgs.annotation_run(artifact_id);

-- The predecessor FK and unique ordinal allow exactly one terminal event.
CREATE TABLE wes_wgs.annotation_event (
    run_id text NOT NULL REFERENCES wes_wgs.annotation_run,
    step smallint NOT NULL,
    previous_step smallint GENERATED ALWAYS AS
        (CASE WHEN step > 0 THEN step - 1 END) STORED,
    status text NOT NULL,
    output jsonb,
    occurred_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (run_id, step),
    FOREIGN KEY (run_id, previous_step) REFERENCES wes_wgs.annotation_event,
    CHECK ((step = 0 AND status = 'PENDING' AND output IS NULL)
        OR (step = 1 AND status = 'RUNNING' AND output IS NULL)
        OR (step = 2 AND status IN ('COMPLETED','PARTIAL','BLOCKED','FAILED','UNSUPPORTED')
            AND output IS NOT NULL AND jsonb_typeof(output) = 'object'))
);

-- A source claim is scoped to its exact position in the provider response.
CREATE TABLE wes_wgs.annotation_assertion (
    run_id text NOT NULL,
    semantic_key text NOT NULL,
    artifact_id text NOT NULL,
    locator text NOT NULL,
    record_id text NOT NULL,
    claim jsonb NOT NULL,
    PRIMARY KEY (run_id, locator),
    FOREIGN KEY (run_id, semantic_key, artifact_id)
        REFERENCES wes_wgs.annotation_run(run_id, semantic_key, artifact_id)
);
CREATE INDEX annotation_assertion_source ON wes_wgs.annotation_assertion(record_id);

CREATE VIEW wes_wgs.annotation_transcript AS
SELECT r.run_id, r.semantic_key, r.artifact_id, t.item->>'gene_id' AS gene_id,
       t.item->>'transcript_id' AS transcript_id, t.item AS consequence
FROM wes_wgs.annotation_run r JOIN wes_wgs.annotation_event e USING (run_id)
CROSS JOIN LATERAL jsonb_array_elements(e.output->'transcripts') AS t(item)
WHERE e.status IN ('COMPLETED','PARTIAL');

CREATE TRIGGER annotation_artifact_immutable BEFORE UPDATE OR DELETE ON wes_wgs.annotation_artifact
    FOR EACH ROW EXECUTE FUNCTION wes_wgs.reject_v2_evidence_mutation();
CREATE TRIGGER annotation_run_immutable BEFORE UPDATE OR DELETE ON wes_wgs.annotation_run
    FOR EACH ROW EXECUTE FUNCTION wes_wgs.reject_v2_evidence_mutation();
CREATE TRIGGER annotation_event_immutable BEFORE UPDATE OR DELETE ON wes_wgs.annotation_event
    FOR EACH ROW EXECUTE FUNCTION wes_wgs.reject_v2_evidence_mutation();
CREATE TRIGGER annotation_assertion_immutable BEFORE UPDATE OR DELETE ON wes_wgs.annotation_assertion
    FOR EACH ROW EXECUTE FUNCTION wes_wgs.reject_v2_evidence_mutation();
