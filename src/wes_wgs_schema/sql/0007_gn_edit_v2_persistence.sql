-- P5-02: additive GN-edit/1 persistence boundary.
-- Legacy 0001-0006 objects and their checksums remain unchanged.
-- This migration installs storage/integrity only. It intentionally grants no
-- runtime-role privileges: the deployed role names and grants must be reviewed
-- against the target database before a writer is enabled.

ALTER TABLE wes_wgs.reference_release_manifest
    ADD CONSTRAINT reference_release_sequence_release_key
    UNIQUE (reference_sequence_id, release_id);

ALTER TABLE wes_wgs.source_allele
    ADD CONSTRAINT source_allele_id_record_alt_key
    UNIQUE (source_allele_id, source_record_id, alt_index);

ALTER TABLE wes_wgs.parser_allele_interpretation
    ADD CONSTRAINT parser_allele_v2_lineage_key
    UNIQUE (
        parser_execution_id, source_allele_id, source_record_id,
        analysis_id, source_artifact_id, source_extraction_id
    );

ALTER TABLE wes_wgs.reference_validation
    ADD CONSTRAINT reference_validation_v2_context_key
    UNIQUE (
        reference_validation_id, parser_execution_id, analysis_id,
        source_artifact_id, reference_sequence_id
    );

CREATE TABLE wes_wgs.semantic_edit_v1 (
    semantic_key       TEXT PRIMARY KEY
        CHECK (semantic_key ~ '^genomiq:edit1:sha256:[0-9a-f]{64}$'),
    profile            TEXT NOT NULL CHECK (profile = 'GN-edit/1'),
    sequence_sha256    CHAR(64) NOT NULL CHECK (sequence_sha256 ~ '^[0-9a-f]{64}$'),
    start_interbase    BIGINT NOT NULL CHECK (start_interbase >= 0),
    end_interbase      BIGINT NOT NULL CHECK (end_interbase >= start_interbase),
    replacement        TEXT NOT NULL CHECK (replacement ~ '^[ACGT]*$'),
    created_at         TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    CONSTRAINT semantic_edit_v1_shape_check CHECK (
        (end_interbase - start_interbase = 1 AND length(replacement) = 1)
        OR (end_interbase = start_interbase AND length(replacement) BETWEEN 1 AND 50)
        OR (end_interbase - start_interbase BETWEEN 1 AND 50 AND replacement = '')
    ),
    CONSTRAINT semantic_edit_v1_tuple_key UNIQUE (
        profile, sequence_sha256, start_interbase, end_interbase, replacement
    ),
    CONSTRAINT semantic_edit_v1_key_digest_check CHECK (
        semantic_key =
        'genomiq:edit1:sha256:' ||
        encode(
            public.digest(
                convert_to(
                    profile || E'\nsha256:' || sequence_sha256::text || E'\n' ||
                    start_interbase::text || E'\n' || end_interbase::text || E'\n' ||
                    replacement || E'\n',
                    'UTF8'
                ),
                'sha256'
            ),
            'hex'
        )
    )
);

COMMENT ON TABLE wes_wgs.semantic_edit_v1 IS
    'Immutable GN-edit/1 sequence-edit identity. Not a biological-event or clinical identity.';

CREATE TABLE wes_wgs.edit_context_v1 (
    semantic_key          TEXT NOT NULL,
    reference_sequence_id UUID NOT NULL,
    release_id            TEXT NOT NULL,
    contig_name           TEXT NOT NULL,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (semantic_key, reference_sequence_id, contig_name),
    FOREIGN KEY (semantic_key)
        REFERENCES wes_wgs.semantic_edit_v1 (semantic_key),
    FOREIGN KEY (reference_sequence_id, contig_name)
        REFERENCES wes_wgs.reference_contig (reference_sequence_id, contig_name),
    FOREIGN KEY (reference_sequence_id, release_id)
        REFERENCES wes_wgs.reference_release_manifest (reference_sequence_id, release_id)
);

CREATE INDEX edit_context_v1_release_idx
    ON wes_wgs.edit_context_v1 (release_id, reference_sequence_id, contig_name);

CREATE FUNCTION wes_wgs.check_edit_context_v1()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    edit_row wes_wgs.semantic_edit_v1%ROWTYPE;
    contig_row wes_wgs.reference_contig%ROWTYPE;
BEGIN
    SELECT * INTO STRICT edit_row
      FROM wes_wgs.semantic_edit_v1
     WHERE semantic_key = NEW.semantic_key;
    SELECT * INTO STRICT contig_row
      FROM wes_wgs.reference_contig
     WHERE reference_sequence_id = NEW.reference_sequence_id
       AND contig_name = NEW.contig_name;
    IF edit_row.sequence_sha256 IS DISTINCT FROM contig_row.sequence_sha256 THEN
        RAISE EXCEPTION 'GN-edit sequence digest differs from contextual contig';
    END IF;
    IF edit_row.end_interbase > contig_row.contig_length THEN
        RAISE EXCEPTION 'GN-edit interval exceeds contextual contig length';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER edit_context_v1_validate
    BEFORE INSERT ON wes_wgs.edit_context_v1
    FOR EACH ROW EXECUTE PROCEDURE wes_wgs.check_edit_context_v1();

CREATE TABLE wes_wgs.normalization_request_v2 (
    analysis_id              UUID NOT NULL,
    request_id               TEXT NOT NULL CHECK (request_id ~ '^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$'),
    request_bytes            BYTEA NOT NULL CHECK (octet_length(request_bytes) > 0),
    request_sha256           CHAR(64) NOT NULL CHECK (request_sha256 ~ '^[0-9a-f]{64}$'),
    profile                  TEXT NOT NULL CHECK (profile ~ '^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$'),
    algorithm_version        TEXT NOT NULL CHECK (algorithm_version ~ '^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$'),
    operation                TEXT NOT NULL CHECK (operation ~ '^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$'),
    source_extraction_id     UUID NOT NULL,
    source_artifact_id       UUID NOT NULL,
    parser_execution_id     UUID NOT NULL,
    source_record_id         UUID NOT NULL,
    source_allele_id         UUID NOT NULL,
    alt_index                INTEGER NOT NULL CHECK (alt_index >= 1),
    declared_build           TEXT CHECK (declared_build IS NULL OR declared_build IN ('GRCh37', 'GRCh38')),
    source_contig            TEXT NOT NULL CHECK (length(source_contig) > 0),
    source_position          BIGINT NOT NULL CHECK (source_position >= 1),
    source_ref               TEXT NOT NULL CHECK (length(source_ref) > 0),
    source_alt               TEXT NOT NULL CHECK (length(source_alt) > 0),
    reference_sequence_id    UUID,
    release_id               TEXT,
    reference_contig_name    TEXT,
    reference_validation_id  UUID,
    supersedes_link_id       TEXT CHECK (
        supersedes_link_id IS NULL OR
        supersedes_link_id ~ '^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$'
    ),
    created_at               TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (analysis_id, request_id),
    CONSTRAINT normalization_request_v2_digest_check CHECK (
        request_sha256 = encode(public.digest(request_bytes, 'sha256'), 'hex')
    ),
    CONSTRAINT normalization_request_v2_reference_all_or_none CHECK (
        (reference_sequence_id IS NULL AND release_id IS NULL AND reference_contig_name IS NULL
         AND reference_validation_id IS NULL)
        OR
        (reference_sequence_id IS NOT NULL AND release_id IS NOT NULL
         AND reference_contig_name IS NOT NULL)
    ),
    FOREIGN KEY (parser_execution_id, analysis_id, source_artifact_id)
        REFERENCES wes_wgs.parser_execution (parser_execution_id, analysis_id, source_artifact_id),
    FOREIGN KEY (parser_execution_id, source_extraction_id)
        REFERENCES wes_wgs.parser_execution (parser_execution_id, source_extraction_id),
    FOREIGN KEY (source_record_id, source_artifact_id)
        REFERENCES wes_wgs.source_record (source_record_id, source_artifact_id),
    FOREIGN KEY (source_record_id, source_extraction_id)
        REFERENCES wes_wgs.source_record (source_record_id, source_extraction_id),
    FOREIGN KEY (source_allele_id, source_record_id, alt_index)
        REFERENCES wes_wgs.source_allele (source_allele_id, source_record_id, alt_index),
    FOREIGN KEY (
        parser_execution_id, source_allele_id, source_record_id,
        analysis_id, source_artifact_id, source_extraction_id
    ) REFERENCES wes_wgs.parser_allele_interpretation (
        parser_execution_id, source_allele_id, source_record_id,
        analysis_id, source_artifact_id, source_extraction_id
    ),
    FOREIGN KEY (reference_sequence_id, release_id)
        REFERENCES wes_wgs.reference_release_manifest (reference_sequence_id, release_id),
    FOREIGN KEY (reference_sequence_id, reference_contig_name)
        REFERENCES wes_wgs.reference_contig (reference_sequence_id, contig_name),
    FOREIGN KEY (
        reference_validation_id, parser_execution_id, analysis_id,
        source_artifact_id, reference_sequence_id
    ) REFERENCES wes_wgs.reference_validation (
        reference_validation_id, parser_execution_id, analysis_id,
        source_artifact_id, reference_sequence_id
    ),
    FOREIGN KEY (reference_validation_id, source_record_id)
        REFERENCES wes_wgs.reference_validation_record (reference_validation_id, source_record_id),
    FOREIGN KEY (reference_validation_id, source_allele_id)
        REFERENCES wes_wgs.reference_validation_allele (reference_validation_id, source_allele_id)
);

CREATE INDEX normalization_request_v2_source_idx
    ON wes_wgs.normalization_request_v2 (
        source_artifact_id, source_extraction_id, parser_execution_id,
        source_record_id, source_allele_id
    );
CREATE INDEX normalization_request_v2_validation_idx
    ON wes_wgs.normalization_request_v2 (reference_validation_id)
    WHERE reference_validation_id IS NOT NULL;
CREATE INDEX normalization_request_v2_validation_allele_idx
    ON wes_wgs.normalization_request_v2 (reference_validation_id, source_allele_id)
    WHERE reference_validation_id IS NOT NULL;
CREATE INDEX normalization_request_v2_parser_idx
    ON wes_wgs.normalization_request_v2 (parser_execution_id, analysis_id, source_artifact_id);
CREATE INDEX normalization_request_v2_execution_extraction_idx
    ON wes_wgs.normalization_request_v2 (parser_execution_id, source_extraction_id);
CREATE INDEX normalization_request_v2_record_artifact_idx
    ON wes_wgs.normalization_request_v2 (source_record_id, source_artifact_id);
CREATE INDEX normalization_request_v2_record_extraction_idx
    ON wes_wgs.normalization_request_v2 (source_record_id, source_extraction_id);
CREATE INDEX normalization_request_v2_allele_idx
    ON wes_wgs.normalization_request_v2 (source_allele_id, source_record_id, alt_index);
CREATE INDEX normalization_request_v2_interpretation_idx
    ON wes_wgs.normalization_request_v2 (
        parser_execution_id, source_allele_id, source_record_id,
        analysis_id, source_artifact_id, source_extraction_id
    );
CREATE INDEX normalization_request_v2_reference_contig_idx
    ON wes_wgs.normalization_request_v2 (reference_sequence_id, reference_contig_name)
    WHERE reference_sequence_id IS NOT NULL;

CREATE FUNCTION wes_wgs.check_normalization_request_v2()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    envelope JSONB;
    request_data JSONB;
    source_data JSONB;
    locator_data JSONB;
    reference_data JSONB;
    reference_manifest_digest TEXT;
    reference_assembly TEXT;
    reference_contig_digest TEXT;
    reference_contig_length BIGINT;
    reference_aliases JSONB;
    reference_mitochondrial BOOLEAN;
BEGIN
    envelope := convert_from(NEW.request_bytes, 'UTF8')::jsonb;
    request_data := envelope->'request';
    source_data := request_data->'source';
    locator_data := source_data->'locator';
    reference_data := request_data->'reference';

    IF envelope->>'schema' IS DISTINCT FROM 'genomiq-request/1'
       OR jsonb_typeof(request_data) IS DISTINCT FROM 'object' THEN
        RAISE EXCEPTION 'unsupported or malformed canonical normalization request';
    END IF;
    IF request_data->>'analysis_id' IS DISTINCT FROM NEW.analysis_id::text
       OR request_data->>'source_extraction_id' IS DISTINCT FROM NEW.source_extraction_id::text
       OR request_data->>'profile' IS DISTINCT FROM NEW.profile
       OR request_data->>'algorithm_version' IS DISTINCT FROM NEW.algorithm_version
       OR request_data->>'operation' IS DISTINCT FROM NEW.operation
       OR request_data->>'validation_id' IS DISTINCT FROM NEW.reference_validation_id::text
       OR request_data->>'supersedes_link_id' IS DISTINCT FROM NEW.supersedes_link_id THEN
        RAISE EXCEPTION 'normalization request metadata differs from its canonical bytes';
    END IF;
    IF locator_data->>'artifact_id' IS DISTINCT FROM NEW.source_artifact_id::text
       OR locator_data->>'parser_execution_id' IS DISTINCT FROM NEW.parser_execution_id::text
       OR locator_data->>'record_id' IS DISTINCT FROM NEW.source_record_id::text
       OR locator_data->>'allele_id' IS DISTINCT FROM NEW.source_allele_id::text
       OR locator_data->>'alt_index' IS DISTINCT FROM NEW.alt_index::text
       OR source_data->>'declared_build' IS DISTINCT FROM NEW.declared_build
       OR source_data->>'contig' IS DISTINCT FROM NEW.source_contig
       OR source_data->>'position' IS DISTINCT FROM NEW.source_position::text
       OR source_data->>'ref' IS DISTINCT FROM NEW.source_ref
       OR source_data->>'alt' IS DISTINCT FROM NEW.source_alt THEN
        RAISE EXCEPTION 'source locator or allele metadata differs from canonical request bytes';
    END IF;

    IF reference_data IS NULL OR reference_data = 'null'::jsonb THEN
        IF NEW.reference_sequence_id IS NOT NULL OR NEW.release_id IS NOT NULL
           OR NEW.reference_contig_name IS NOT NULL THEN
            RAISE EXCEPTION 'database reference context exists but canonical request has none';
        END IF;
    ELSE
        IF reference_data->>'release_id' IS DISTINCT FROM NEW.release_id
           OR reference_data->>'contig' IS DISTINCT FROM NEW.reference_contig_name THEN
            RAISE EXCEPTION 'reference context differs from canonical request bytes';
        END IF;
        SELECT manifest.content_sha256, sequence.assembly
          INTO reference_manifest_digest, reference_assembly
          FROM wes_wgs.reference_release_manifest AS manifest
          JOIN wes_wgs.reference_sequence AS sequence
            ON sequence.reference_sequence_id = manifest.reference_sequence_id
         WHERE manifest.reference_sequence_id = NEW.reference_sequence_id
           AND manifest.release_id = NEW.release_id;
        SELECT sequence_sha256, contig_length, mitochondrial
          INTO reference_contig_digest, reference_contig_length, reference_mitochondrial
          FROM wes_wgs.reference_contig
         WHERE reference_sequence_id = NEW.reference_sequence_id
           AND contig_name = NEW.reference_contig_name;
        SELECT COALESCE(jsonb_agg(alias ORDER BY alias), '[]'::jsonb)
          INTO reference_aliases
          FROM wes_wgs.reference_contig_alias
         WHERE reference_sequence_id = NEW.reference_sequence_id
           AND contig_name = NEW.reference_contig_name;
        IF reference_data->>'manifest_sha256' IS DISTINCT FROM reference_manifest_digest
           OR reference_data->>'assembly' IS DISTINCT FROM reference_assembly
           OR reference_data->>'sequence_sha256' IS DISTINCT FROM reference_contig_digest
           OR reference_data->>'length' IS DISTINCT FROM reference_contig_length::text
           OR reference_data->>'mitochondrial' IS DISTINCT FROM reference_mitochondrial::text
           OR reference_data->'aliases' IS DISTINCT FROM reference_aliases THEN
            RAISE EXCEPTION 'canonical reference context differs from registered release metadata';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER normalization_request_v2_validate
    BEFORE INSERT ON wes_wgs.normalization_request_v2
    FOR EACH ROW EXECUTE PROCEDURE wes_wgs.check_normalization_request_v2();

CREATE TABLE wes_wgs.normalization_attempt_v2 (
    attempt_id             TEXT PRIMARY KEY
        CHECK (attempt_id ~ '^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$'),
    analysis_id            UUID NOT NULL,
    request_id             TEXT NOT NULL,
    retry_of_attempt_id    TEXT,
    outcome_schema         TEXT NOT NULL CHECK (outcome_schema = 'genomiq-normalization-outcome/1'),
    outcome_text           TEXT NOT NULL CHECK (jsonb_typeof(outcome_text::jsonb) = 'object'),
    outcome_sha256         CHAR(64) NOT NULL CHECK (outcome_sha256 ~ '^[0-9a-f]{64}$'),
    status                 TEXT NOT NULL CHECK (status IN (
        'NORMALIZED', 'NORMALIZED_WITH_WARNINGS', 'UNSUPPORTED',
        'REFERENCE_UNAVAILABLE', 'REFERENCE_MISMATCH', 'BLOCKED',
        'UNRESOLVED', 'INVALID', 'FAILED'
    )),
    semantic_key           TEXT,
    reference_sequence_id  UUID,
    release_id             TEXT,
    contig_name            TEXT,
    created_at             TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (analysis_id, request_id),
    UNIQUE (analysis_id, attempt_id),
    CONSTRAINT normalization_attempt_v2_outcome_digest_check CHECK (
        outcome_sha256 = encode(public.digest(convert_to(outcome_text, 'UTF8'), 'sha256'), 'hex')
    ),
    FOREIGN KEY (analysis_id, request_id)
        REFERENCES wes_wgs.normalization_request_v2 (analysis_id, request_id),
    FOREIGN KEY (analysis_id, retry_of_attempt_id)
        REFERENCES wes_wgs.normalization_attempt_v2 (analysis_id, attempt_id),
    FOREIGN KEY (semantic_key, reference_sequence_id, contig_name)
        REFERENCES wes_wgs.edit_context_v1 (semantic_key, reference_sequence_id, contig_name),
    FOREIGN KEY (reference_sequence_id, release_id)
        REFERENCES wes_wgs.reference_release_manifest (reference_sequence_id, release_id),
    CHECK (
        (
            status IN ('NORMALIZED', 'NORMALIZED_WITH_WARNINGS')
            AND semantic_key IS NOT NULL
            AND reference_sequence_id IS NOT NULL
            AND release_id IS NOT NULL
            AND contig_name IS NOT NULL
        )
        OR (
            status NOT IN ('NORMALIZED', 'NORMALIZED_WITH_WARNINGS')
            AND semantic_key IS NULL
            AND reference_sequence_id IS NULL
            AND release_id IS NULL
            AND contig_name IS NULL
        )
    ),
    CHECK (
        retry_of_attempt_id IS NULL OR retry_of_attempt_id <> attempt_id
    ),
    CHECK (
        attempt_id <> request_id
        AND attempt_id NOT LIKE 'genomiq:edit1:sha256:%'
        AND attempt_id NOT LIKE 'genomiq:request1:sha256:%'
    )
);

CREATE INDEX normalization_attempt_v2_retry_idx
    ON wes_wgs.normalization_attempt_v2 (analysis_id, retry_of_attempt_id)
    WHERE retry_of_attempt_id IS NOT NULL;
CREATE INDEX normalization_attempt_v2_semantic_idx
    ON wes_wgs.normalization_attempt_v2 (semantic_key)
    WHERE semantic_key IS NOT NULL;

CREATE FUNCTION wes_wgs.check_normalization_attempt_v2()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    request_row wes_wgs.normalization_request_v2%ROWTYPE;
    validation_status TEXT;
    allele_result TEXT;
    record_result TEXT;
    parser_status TEXT;
    extraction_status TEXT;
    selected_extraction_id UUID;
    contig_digest TEXT;
    edit_digest TEXT;
    prior_bytes BYTEA;
    prior_request_id TEXT;
    prior_age BIGINT;
BEGIN
    SELECT * INTO STRICT request_row
      FROM wes_wgs.normalization_request_v2
     WHERE analysis_id = NEW.analysis_id AND request_id = NEW.request_id;

    IF NEW.outcome_text::jsonb->>'schema_version' IS DISTINCT FROM NEW.outcome_schema THEN
        RAISE EXCEPTION 'normalization outcome schema does not match envelope';
    END IF;
    IF NEW.outcome_text::jsonb #>> '{outcome,status}' IS DISTINCT FROM NEW.status THEN
        RAISE EXCEPTION 'normalization outcome status does not match envelope';
    END IF;
    IF NEW.outcome_text::jsonb #>> '{outcome,profile}' IS DISTINCT FROM request_row.profile
       OR NEW.outcome_text::jsonb #>> '{outcome,algorithm_version}' IS DISTINCT FROM request_row.algorithm_version
       OR NEW.outcome_text::jsonb #>> '{outcome,validation_id}' IS DISTINCT FROM request_row.reference_validation_id::text
       OR NEW.outcome_text::jsonb #>> '{outcome,source,locator,artifact_id}' IS DISTINCT FROM request_row.source_artifact_id::text
       OR NEW.outcome_text::jsonb #>> '{outcome,source,locator,parser_execution_id}' IS DISTINCT FROM request_row.parser_execution_id::text
       OR NEW.outcome_text::jsonb #>> '{outcome,source,locator,record_id}' IS DISTINCT FROM request_row.source_record_id::text
       OR NEW.outcome_text::jsonb #>> '{outcome,source,locator,allele_id}' IS DISTINCT FROM request_row.source_allele_id::text
       OR NEW.outcome_text::jsonb #>> '{outcome,source,locator,alt_index}' IS DISTINCT FROM request_row.alt_index::text
       OR NEW.outcome_text::jsonb #>> '{outcome,source,declared_build}' IS DISTINCT FROM request_row.declared_build
       OR NEW.outcome_text::jsonb #>> '{outcome,source,contig}' IS DISTINCT FROM request_row.source_contig
       OR NEW.outcome_text::jsonb #>> '{outcome,source,position}' IS DISTINCT FROM request_row.source_position::text
       OR NEW.outcome_text::jsonb #>> '{outcome,source,ref}' IS DISTINCT FROM request_row.source_ref
       OR NEW.outcome_text::jsonb #>> '{outcome,source,alt}' IS DISTINCT FROM request_row.source_alt THEN
        RAISE EXCEPTION 'normalization outcome provenance differs from its immutable request';
    END IF;

    IF NEW.status IN ('NORMALIZED', 'NORMALIZED_WITH_WARNINGS') THEN
        IF request_row.reference_sequence_id IS DISTINCT FROM NEW.reference_sequence_id
           OR request_row.release_id IS DISTINCT FROM NEW.release_id
           OR request_row.reference_contig_name IS DISTINCT FROM NEW.contig_name
           OR request_row.reference_validation_id IS NULL
           OR NEW.outcome_text::jsonb #> '{outcome,reference}' IS DISTINCT FROM
              (convert_from(request_row.request_bytes, 'UTF8')::jsonb #> '{request,reference}')
           OR NEW.outcome_text::jsonb #> '{outcome,result_edit,reference}' IS DISTINCT FROM
              (convert_from(request_row.request_bytes, 'UTF8')::jsonb #> '{request,reference}') THEN
            RAISE EXCEPTION 'successful attempt context differs from its request';
        END IF;
        SELECT execution_status INTO validation_status
          FROM wes_wgs.reference_validation
         WHERE reference_validation_id = request_row.reference_validation_id
           AND parser_execution_id = request_row.parser_execution_id
           AND analysis_id = request_row.analysis_id
           AND source_artifact_id = request_row.source_artifact_id
           AND reference_sequence_id = request_row.reference_sequence_id;
        SELECT result INTO allele_result
          FROM wes_wgs.reference_validation_allele
         WHERE reference_validation_id = request_row.reference_validation_id
           AND source_allele_id = request_row.source_allele_id;
        SELECT result INTO record_result
          FROM wes_wgs.reference_validation_record
         WHERE reference_validation_id = request_row.reference_validation_id
           AND source_record_id = request_row.source_record_id;
        SELECT execution.execution_status, extraction.extraction_status, analysis.selected_source_extraction_id
          INTO parser_status, extraction_status, selected_extraction_id
          FROM wes_wgs.parser_execution AS execution
          JOIN wes_wgs.source_extraction AS extraction
            ON extraction.source_extraction_id = execution.source_extraction_id
          JOIN wes_wgs.analysis AS analysis
            ON analysis.analysis_id = execution.analysis_id
         WHERE execution.parser_execution_id = request_row.parser_execution_id
           AND execution.analysis_id = request_row.analysis_id;
        IF validation_status IS DISTINCT FROM 'completed'
           OR allele_result IS DISTINCT FROM 'passed'
           OR record_result IS DISTINCT FROM 'passed' THEN
            RAISE EXCEPTION 'successful attempt requires completed record and exact-allele reference validation';
        END IF;
        IF parser_status IS DISTINCT FROM 'completed'
           OR extraction_status IS DISTINCT FROM 'sealed'
           OR selected_extraction_id IS DISTINCT FROM request_row.source_extraction_id THEN
            RAISE EXCEPTION 'successful attempt requires the selected sealed extraction and completed parser';
        END IF;
        SELECT sequence_sha256 INTO contig_digest
          FROM wes_wgs.reference_contig
         WHERE reference_sequence_id = NEW.reference_sequence_id
           AND contig_name = NEW.contig_name;
        SELECT sequence_sha256 INTO edit_digest
          FROM wes_wgs.semantic_edit_v1
         WHERE semantic_key = NEW.semantic_key;
        IF contig_digest IS DISTINCT FROM edit_digest THEN
            RAISE EXCEPTION 'successful attempt sequence digest differs from registered contig';
        END IF;
        IF NEW.outcome_text::jsonb #>> '{outcome,reference,release_id}' IS DISTINCT FROM NEW.release_id
           OR NEW.outcome_text::jsonb #>> '{outcome,reference,contig}' IS DISTINCT FROM NEW.contig_name
           OR NEW.outcome_text::jsonb #>> '{outcome,reference,sequence_sha256}' IS DISTINCT FROM edit_digest
           OR NEW.outcome_text::jsonb #>> '{outcome,result_edit,reference,sequence_sha256}' IS DISTINCT FROM edit_digest
           OR NEW.outcome_text::jsonb #>> '{outcome,result_edit,start}' IS DISTINCT FROM (
                SELECT start_interbase::text FROM wes_wgs.semantic_edit_v1
                 WHERE semantic_key = NEW.semantic_key
           )
           OR NEW.outcome_text::jsonb #>> '{outcome,result_edit,end}' IS DISTINCT FROM (
                SELECT end_interbase::text FROM wes_wgs.semantic_edit_v1
                 WHERE semantic_key = NEW.semantic_key
           )
           OR NEW.outcome_text::jsonb #>> '{outcome,result_edit,alt}' IS DISTINCT FROM (
                SELECT replacement FROM wes_wgs.semantic_edit_v1
                 WHERE semantic_key = NEW.semantic_key
           ) THEN
            RAISE EXCEPTION 'successful outcome edit differs from its persisted semantic identity or context';
        END IF;
    END IF;

    IF NEW.retry_of_attempt_id IS NOT NULL THEN
        SELECT prior_request.request_id, prior_request.request_bytes,
               age(prior_attempt.xmin)::bigint
          INTO prior_request_id, prior_bytes, prior_age
          FROM wes_wgs.normalization_attempt_v2 AS prior_attempt
          JOIN wes_wgs.normalization_request_v2 AS prior_request
            ON prior_request.analysis_id = prior_attempt.analysis_id
           AND prior_request.request_id = prior_attempt.request_id
         WHERE prior_attempt.analysis_id = NEW.analysis_id
           AND prior_attempt.attempt_id = NEW.retry_of_attempt_id;
        IF prior_request_id IS NULL
           OR prior_request_id = NEW.request_id
           OR prior_bytes IS DISTINCT FROM request_row.request_bytes
           OR prior_age <= 0 THEN
            RAISE EXCEPTION 'retry must reference an earlier committed attempt with identical request bytes';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

CREATE CONSTRAINT TRIGGER normalization_attempt_v2_integrity
    AFTER INSERT ON wes_wgs.normalization_attempt_v2
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE PROCEDURE wes_wgs.check_normalization_attempt_v2();

CREATE FUNCTION wes_wgs.reject_v2_evidence_mutation()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION '% is immutable', TG_TABLE_NAME;
END;
$$;

CREATE TRIGGER semantic_edit_v1_immutable
    BEFORE UPDATE OR DELETE ON wes_wgs.semantic_edit_v1
    FOR EACH ROW EXECUTE PROCEDURE wes_wgs.reject_v2_evidence_mutation();
CREATE TRIGGER edit_context_v1_immutable
    BEFORE UPDATE OR DELETE ON wes_wgs.edit_context_v1
    FOR EACH ROW EXECUTE PROCEDURE wes_wgs.reject_v2_evidence_mutation();
CREATE TRIGGER normalization_request_v2_immutable
    BEFORE UPDATE OR DELETE ON wes_wgs.normalization_request_v2
    FOR EACH ROW EXECUTE PROCEDURE wes_wgs.reject_v2_evidence_mutation();
CREATE TRIGGER normalization_attempt_v2_immutable
    BEFORE UPDATE OR DELETE ON wes_wgs.normalization_attempt_v2
    FOR EACH ROW EXECUTE PROCEDURE wes_wgs.reject_v2_evidence_mutation();

-- No PUBLIC write path is introduced. The database owner must map the
-- approved runtime role before granting SELECT/INSERT through a trusted writer.
REVOKE ALL ON TABLE
    wes_wgs.semantic_edit_v1,
    wes_wgs.edit_context_v1,
    wes_wgs.normalization_request_v2,
    wes_wgs.normalization_attempt_v2
FROM PUBLIC;
REVOKE ALL ON FUNCTION wes_wgs.check_edit_context_v1() FROM PUBLIC;
REVOKE ALL ON FUNCTION wes_wgs.check_normalization_request_v2() FROM PUBLIC;
REVOKE ALL ON FUNCTION wes_wgs.check_normalization_attempt_v2() FROM PUBLIC;
REVOKE ALL ON FUNCTION wes_wgs.reject_v2_evidence_mutation() FROM PUBLIC;
),
    status                 TEXT NOT NULL CHECK (status IN (
        'NORMALIZED', 'NORMALIZED_WITH_WARNINGS', 'UNSUPPORTED',
        'REFERENCE_UNAVAILABLE', 'REFERENCE_MISMATCH', 'BLOCKED',
        'UNRESOLVED', 'INVALID', 'FAILED'
    )),
    semantic_key           TEXT,
    reference_sequence_id  UUID,
    release_id             TEXT,
    contig_name            TEXT,
    created_at             TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (analysis_id, request_id),
    UNIQUE (analysis_id, attempt_id),
    CONSTRAINT normalization_attempt_v2_outcome_digest_check CHECK (
        outcome_sha256 = encode(public.digest(convert_to(outcome_text, 'UTF8'), 'sha256'), 'hex')
    ),
    FOREIGN KEY (analysis_id, request_id)
        REFERENCES wes_wgs.normalization_request_v2 (analysis_id, request_id),
    FOREIGN KEY (analysis_id, retry_of_attempt_id)
        REFERENCES wes_wgs.normalization_attempt_v2 (analysis_id, attempt_id),
    FOREIGN KEY (semantic_key, reference_sequence_id, contig_name)
        REFERENCES wes_wgs.edit_context_v1 (semantic_key, reference_sequence_id, contig_name),
    FOREIGN KEY (reference_sequence_id, release_id)
        REFERENCES wes_wgs.reference_release_manifest (reference_sequence_id, release_id),
    CHECK (
        (
            status IN ('NORMALIZED', 'NORMALIZED_WITH_WARNINGS')
            AND semantic_key IS NOT NULL
            AND reference_sequence_id IS NOT NULL
            AND release_id IS NOT NULL
            AND contig_name IS NOT NULL
        )
        OR (
            status NOT IN ('NORMALIZED', 'NORMALIZED_WITH_WARNINGS')
            AND semantic_key IS NULL
            AND reference_sequence_id IS NULL
            AND release_id IS NULL
            AND contig_name IS NULL
        )
    ),
    CHECK (
        retry_of_attempt_id IS NULL OR retry_of_attempt_id <> attempt_id
    ),
    CHECK (
        attempt_id <> request_id
        AND attempt_id NOT LIKE 'genomiq:edit1:sha256:%'
        AND attempt_id NOT LIKE 'genomiq:request1:sha256:%'
    )
);

CREATE INDEX normalization_attempt_v2_retry_idx
    ON wes_wgs.normalization_attempt_v2 (analysis_id, retry_of_attempt_id)
    WHERE retry_of_attempt_id IS NOT NULL;
CREATE INDEX normalization_attempt_v2_semantic_idx
    ON wes_wgs.normalization_attempt_v2 (semantic_key)
    WHERE semantic_key IS NOT NULL;

CREATE FUNCTION wes_wgs.check_normalization_attempt_v2()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    request_row wes_wgs.normalization_request_v2%ROWTYPE;
    validation_status TEXT;
    allele_result TEXT;
    record_result TEXT;
    parser_status TEXT;
    extraction_status TEXT;
    selected_extraction_id UUID;
    contig_digest TEXT;
    edit_digest TEXT;
    prior_bytes BYTEA;
    prior_request_id TEXT;
    prior_age BIGINT;
BEGIN
    SELECT * INTO STRICT request_row
      FROM wes_wgs.normalization_request_v2
     WHERE analysis_id = NEW.analysis_id AND request_id = NEW.request_id;

    IF NEW.outcome_text::jsonb->>'schema_version' IS DISTINCT FROM NEW.outcome_schema THEN
        RAISE EXCEPTION 'normalization outcome schema does not match envelope';
    END IF;
    IF NEW.outcome_text::jsonb #>> '{outcome,status}' IS DISTINCT FROM NEW.status THEN
        RAISE EXCEPTION 'normalization outcome status does not match envelope';
    END IF;
    IF NEW.outcome_text::jsonb #>> '{outcome,profile}' IS DISTINCT FROM request_row.profile
       OR NEW.outcome_text::jsonb #>> '{outcome,algorithm_version}' IS DISTINCT FROM request_row.algorithm_version
       OR NEW.outcome_text::jsonb #>> '{outcome,validation_id}' IS DISTINCT FROM request_row.reference_validation_id::text
       OR NEW.outcome_text::jsonb #>> '{outcome,source,locator,artifact_id}' IS DISTINCT FROM request_row.source_artifact_id::text
       OR NEW.outcome_text::jsonb #>> '{outcome,source,locator,parser_execution_id}' IS DISTINCT FROM request_row.parser_execution_id::text
       OR NEW.outcome_text::jsonb #>> '{outcome,source,locator,record_id}' IS DISTINCT FROM request_row.source_record_id::text
       OR NEW.outcome_text::jsonb #>> '{outcome,source,locator,allele_id}' IS DISTINCT FROM request_row.source_allele_id::text
       OR NEW.outcome_text::jsonb #>> '{outcome,source,locator,alt_index}' IS DISTINCT FROM request_row.alt_index::text
       OR NEW.outcome_text::jsonb #>> '{outcome,source,declared_build}' IS DISTINCT FROM request_row.declared_build
       OR NEW.outcome_text::jsonb #>> '{outcome,source,contig}' IS DISTINCT FROM request_row.source_contig
       OR NEW.outcome_text::jsonb #>> '{outcome,source,position}' IS DISTINCT FROM request_row.source_position::text
       OR NEW.outcome_text::jsonb #>> '{outcome,source,ref}' IS DISTINCT FROM request_row.source_ref
       OR NEW.outcome_text::jsonb #>> '{outcome,source,alt}' IS DISTINCT FROM request_row.source_alt THEN
        RAISE EXCEPTION 'normalization outcome provenance differs from its immutable request';
    END IF;

    IF NEW.status IN ('NORMALIZED', 'NORMALIZED_WITH_WARNINGS') THEN
        IF request_row.reference_sequence_id IS DISTINCT FROM NEW.reference_sequence_id
           OR request_row.release_id IS DISTINCT FROM NEW.release_id
           OR request_row.reference_contig_name IS DISTINCT FROM NEW.contig_name
           OR request_row.reference_validation_id IS NULL
           OR NEW.outcome_text::jsonb #> '{outcome,reference}' IS DISTINCT FROM
              (convert_from(request_row.request_bytes, 'UTF8')::jsonb #> '{request,reference}')
           OR NEW.outcome_text::jsonb #> '{outcome,result_edit,reference}' IS DISTINCT FROM
              (convert_from(request_row.request_bytes, 'UTF8')::jsonb #> '{request,reference}') THEN
            RAISE EXCEPTION 'successful attempt context differs from its request';
        END IF;
        SELECT execution_status INTO validation_status
          FROM wes_wgs.reference_validation
         WHERE reference_validation_id = request_row.reference_validation_id
           AND parser_execution_id = request_row.parser_execution_id
           AND analysis_id = request_row.analysis_id
           AND source_artifact_id = request_row.source_artifact_id
           AND reference_sequence_id = request_row.reference_sequence_id;
        SELECT result INTO allele_result
          FROM wes_wgs.reference_validation_allele
         WHERE reference_validation_id = request_row.reference_validation_id
           AND source_allele_id = request_row.source_allele_id;
        SELECT result INTO record_result
          FROM wes_wgs.reference_validation_record
         WHERE reference_validation_id = request_row.reference_validation_id
           AND source_record_id = request_row.source_record_id;
        SELECT execution.execution_status, extraction.extraction_status, analysis.selected_source_extraction_id
          INTO parser_status, extraction_status, selected_extraction_id
          FROM wes_wgs.parser_execution AS execution
          JOIN wes_wgs.source_extraction AS extraction
            ON extraction.source_extraction_id = execution.source_extraction_id
          JOIN wes_wgs.analysis AS analysis
            ON analysis.analysis_id = execution.analysis_id
         WHERE execution.parser_execution_id = request_row.parser_execution_id
           AND execution.analysis_id = request_row.analysis_id;
        IF validation_status IS DISTINCT FROM 'completed'
           OR allele_result IS DISTINCT FROM 'passed'
           OR record_result IS DISTINCT FROM 'passed' THEN
            RAISE EXCEPTION 'successful attempt requires completed record and exact-allele reference validation';
        END IF;
        IF parser_status IS DISTINCT FROM 'completed'
           OR extraction_status IS DISTINCT FROM 'sealed'
           OR selected_extraction_id IS DISTINCT FROM request_row.source_extraction_id THEN
            RAISE EXCEPTION 'successful attempt requires the selected sealed extraction and completed parser';
        END IF;
        SELECT sequence_sha256 INTO contig_digest
          FROM wes_wgs.reference_contig
         WHERE reference_sequence_id = NEW.reference_sequence_id
           AND contig_name = NEW.contig_name;
        SELECT sequence_sha256 INTO edit_digest
          FROM wes_wgs.semantic_edit_v1
         WHERE semantic_key = NEW.semantic_key;
        IF contig_digest IS DISTINCT FROM edit_digest THEN
            RAISE EXCEPTION 'successful attempt sequence digest differs from registered contig';
        END IF;
        IF NEW.outcome_text::jsonb #>> '{outcome,reference,release_id}' IS DISTINCT FROM NEW.release_id
           OR NEW.outcome_text::jsonb #>> '{outcome,reference,contig}' IS DISTINCT FROM NEW.contig_name
           OR NEW.outcome_text::jsonb #>> '{outcome,reference,sequence_sha256}' IS DISTINCT FROM edit_digest
           OR NEW.outcome_text::jsonb #>> '{outcome,result_edit,reference,sequence_sha256}' IS DISTINCT FROM edit_digest
           OR NEW.outcome_text::jsonb #>> '{outcome,result_edit,start}' IS DISTINCT FROM (
                SELECT start_interbase::text FROM wes_wgs.semantic_edit_v1
                 WHERE semantic_key = NEW.semantic_key
           )
           OR NEW.outcome_text::jsonb #>> '{outcome,result_edit,end}' IS DISTINCT FROM (
                SELECT end_interbase::text FROM wes_wgs.semantic_edit_v1
                 WHERE semantic_key = NEW.semantic_key
           )
           OR NEW.outcome_text::jsonb #>> '{outcome,result_edit,alt}' IS DISTINCT FROM (
                SELECT replacement FROM wes_wgs.semantic_edit_v1
                 WHERE semantic_key = NEW.semantic_key
           ) THEN
            RAISE EXCEPTION 'successful outcome edit differs from its persisted semantic identity or context';
        END IF;
    END IF;

    IF NEW.retry_of_attempt_id IS NOT NULL THEN
        SELECT prior_request.request_id, prior_request.request_bytes,
               age(prior_attempt.xmin)::bigint
          INTO prior_request_id, prior_bytes, prior_age
          FROM wes_wgs.normalization_attempt_v2 AS prior_attempt
          JOIN wes_wgs.normalization_request_v2 AS prior_request
            ON prior_request.analysis_id = prior_attempt.analysis_id
           AND prior_request.request_id = prior_attempt.request_id
         WHERE prior_attempt.analysis_id = NEW.analysis_id
           AND prior_attempt.attempt_id = NEW.retry_of_attempt_id;
        IF prior_request_id IS NULL
           OR prior_request_id = NEW.request_id
           OR prior_bytes IS DISTINCT FROM request_row.request_bytes
           OR prior_age <= 0 THEN
            RAISE EXCEPTION 'retry must reference an earlier committed attempt with identical request bytes';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

CREATE CONSTRAINT TRIGGER normalization_attempt_v2_integrity
    AFTER INSERT ON wes_wgs.normalization_attempt_v2
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE PROCEDURE wes_wgs.check_normalization_attempt_v2();

CREATE FUNCTION wes_wgs.reject_v2_evidence_mutation()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION '% is immutable', TG_TABLE_NAME;
END;
$$;

CREATE TRIGGER semantic_edit_v1_immutable
    BEFORE UPDATE OR DELETE ON wes_wgs.semantic_edit_v1
    FOR EACH ROW EXECUTE PROCEDURE wes_wgs.reject_v2_evidence_mutation();
CREATE TRIGGER edit_context_v1_immutable
    BEFORE UPDATE OR DELETE ON wes_wgs.edit_context_v1
    FOR EACH ROW EXECUTE PROCEDURE wes_wgs.reject_v2_evidence_mutation();
CREATE TRIGGER normalization_request_v2_immutable
    BEFORE UPDATE OR DELETE ON wes_wgs.normalization_request_v2
    FOR EACH ROW EXECUTE PROCEDURE wes_wgs.reject_v2_evidence_mutation();
CREATE TRIGGER normalization_attempt_v2_immutable
    BEFORE UPDATE OR DELETE ON wes_wgs.normalization_attempt_v2
    FOR EACH ROW EXECUTE PROCEDURE wes_wgs.reject_v2_evidence_mutation();

-- No PUBLIC write path is introduced. The database owner must map the
-- approved runtime role before granting SELECT/INSERT through a trusted writer.
REVOKE ALL ON TABLE
    wes_wgs.semantic_edit_v1,
    wes_wgs.edit_context_v1,
    wes_wgs.normalization_request_v2,
    wes_wgs.normalization_attempt_v2
FROM PUBLIC;
REVOKE ALL ON FUNCTION wes_wgs.check_edit_context_v1() FROM PUBLIC;
REVOKE ALL ON FUNCTION wes_wgs.check_normalization_request_v2() FROM PUBLIC;
REVOKE ALL ON FUNCTION wes_wgs.check_normalization_attempt_v2() FROM PUBLIC;
REVOKE ALL ON FUNCTION wes_wgs.reject_v2_evidence_mutation() FROM PUBLIC;
