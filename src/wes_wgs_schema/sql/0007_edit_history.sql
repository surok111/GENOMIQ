CREATE TABLE wes_wgs.edit_identity (
    semantic_key text PRIMARY KEY,
    tuple_bytes bytea NOT NULL,
    CHECK (semantic_key = 'genomiq:edit1:sha256:' || encode(public.digest(tuple_bytes, 'sha256'), 'hex'))
);

CREATE TABLE wes_wgs.edit_attempt (
    attempt_id uuid PRIMARY KEY,
    parser_execution_id uuid NOT NULL,
    reference_validation_id uuid NOT NULL,
    source_allele_id uuid NOT NULL,
    request_id text NOT NULL,
    request_bytes bytea NOT NULL,
    fingerprint text NOT NULL CHECK (fingerprint = 'genomiq:request1:sha256:' ||
        encode(public.digest(request_bytes, 'sha256'), 'hex')),
    outcome jsonb NOT NULL,
    semantic_key text REFERENCES wes_wgs.edit_identity,
    exchange jsonb NOT NULL,
    UNIQUE (parser_execution_id, source_allele_id, request_id),
    FOREIGN KEY (parser_execution_id, source_allele_id) REFERENCES wes_wgs.parser_allele_interpretation,
    FOREIGN KEY (reference_validation_id, parser_execution_id)
        REFERENCES wes_wgs.reference_validation(reference_validation_id, parser_execution_id),
    FOREIGN KEY (reference_validation_id, source_allele_id) REFERENCES wes_wgs.reference_validation_allele,
    CHECK (outcome #>> '{outcome,status}' IS NOT NULL),
    CHECK ((semantic_key IS NOT NULL) = ((outcome #>> '{outcome,status}') IN ('NORMALIZED','NORMALIZED_WITH_WARNINGS')))
);

CREATE TRIGGER edit_identity_immutable BEFORE UPDATE OR DELETE ON wes_wgs.edit_identity
FOR EACH ROW EXECUTE FUNCTION wes_wgs.reject_reference_update();
CREATE TRIGGER edit_attempt_immutable BEFORE UPDATE OR DELETE ON wes_wgs.edit_attempt
FOR EACH ROW EXECUTE FUNCTION wes_wgs.reject_reference_update();

CREATE TABLE wes_wgs.edit_phase_set (
    parser_execution_id uuid REFERENCES wes_wgs.parser_execution,
    request_id text NOT NULL,
    chrom text NOT NULL,
    phase_set text NOT NULL,
    allele_count integer NOT NULL CHECK (allele_count > 0),
    result jsonb NOT NULL,
    PRIMARY KEY (parser_execution_id, request_id, chrom, phase_set)
);
CREATE TRIGGER edit_phase_set_immutable BEFORE UPDATE OR DELETE ON wes_wgs.edit_phase_set
FOR EACH ROW EXECUTE FUNCTION wes_wgs.reject_reference_update();
