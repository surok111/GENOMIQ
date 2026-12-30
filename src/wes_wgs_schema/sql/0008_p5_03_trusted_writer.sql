-- P5-03: atomic, conflict-safe trusted writer for GN-edit/1 evidence.
-- The caller supplies typed rows; all persisted invariants remain enforced by
-- the P5-02 constraints and triggers. Runtime receives EXECUTE only.
CREATE FUNCTION wes_wgs.persist_normalization_v2(
    p_semantic wes_wgs.semantic_edit_v1,
    p_context wes_wgs.edit_context_v1,
    p_request wes_wgs.normalization_request_v2,
    p_attempt wes_wgs.normalization_attempt_v2
)
RETURNS TABLE (
    semantic_key TEXT,
    analysis_id UUID,
    request_id TEXT,
    attempt_id TEXT,
    replayed BOOLEAN
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, wes_wgs
AS $$
DECLARE
    stored_semantic wes_wgs.semantic_edit_v1%ROWTYPE;
    stored_context wes_wgs.edit_context_v1%ROWTYPE;
    stored_request wes_wgs.normalization_request_v2%ROWTYPE;
    stored_attempt wes_wgs.normalization_attempt_v2%ROWTYPE;
    request_was_present BOOLEAN := FALSE;
    attempt_was_present BOOLEAN := FALSE;
    affected_rows BIGINT;
BEGIN
    IF p_semantic.semantic_key IS NULL
       OR p_request.analysis_id IS NULL OR p_request.request_id IS NULL
       OR p_attempt.attempt_id IS NULL THEN
        RAISE EXCEPTION 'semantic identity, request and attempt are required';
    END IF;

    IF p_attempt.analysis_id IS DISTINCT FROM p_request.analysis_id
       OR p_attempt.request_id IS DISTINCT FROM p_request.request_id THEN
        RAISE EXCEPTION 'attempt analysis/request identity differs from supplied request';
    END IF;
    IF p_attempt.semantic_key IS NOT NULL
       AND p_attempt.semantic_key IS DISTINCT FROM p_semantic.semantic_key THEN
        RAISE EXCEPTION 'attempt semantic identity differs from supplied GN-edit tuple';
    END IF;
    IF p_attempt.status IN ('NORMALIZED', 'NORMALIZED_WITH_WARNINGS')
       AND (
           p_context.semantic_key IS DISTINCT FROM p_semantic.semantic_key
           OR p_attempt.reference_sequence_id IS DISTINCT FROM p_context.reference_sequence_id
           OR p_attempt.release_id IS DISTINCT FROM p_context.release_id
           OR p_attempt.contig_name IS DISTINCT FROM p_context.contig_name
       ) THEN
        RAISE EXCEPTION 'successful attempt must use the supplied edit reference context';
    END IF;

    INSERT INTO wes_wgs.semantic_edit_v1
        (semantic_key, profile, sequence_sha256, start_interbase, end_interbase, replacement)
    VALUES
        (p_semantic.semantic_key, p_semantic.profile, p_semantic.sequence_sha256,
         p_semantic.start_interbase, p_semantic.end_interbase, p_semantic.replacement)
    -- The semantic digest and tuple are both unique; under concurrent inserts
    -- PostgreSQL may detect either index first, so handle every uniqueness conflict.
    ON CONFLICT DO NOTHING;

    SELECT * INTO STRICT stored_semantic
      FROM wes_wgs.semantic_edit_v1
     WHERE semantic_edit_v1.semantic_key = p_semantic.semantic_key;
    IF ROW(stored_semantic.profile, stored_semantic.sequence_sha256,
           stored_semantic.start_interbase, stored_semantic.end_interbase,
           stored_semantic.replacement)
       IS DISTINCT FROM
       ROW(p_semantic.profile, p_semantic.sequence_sha256,
           p_semantic.start_interbase, p_semantic.end_interbase,
           p_semantic.replacement) THEN
        RAISE EXCEPTION 'semantic key collision: full GN-edit tuple differs';
    END IF;

    IF p_context.semantic_key IS NOT NULL THEN
        IF p_context.semantic_key <> p_semantic.semantic_key THEN
            RAISE EXCEPTION 'edit context semantic key differs from supplied identity';
        END IF;
        INSERT INTO wes_wgs.edit_context_v1
            (semantic_key, reference_sequence_id, release_id, contig_name)
        VALUES
            (p_context.semantic_key, p_context.reference_sequence_id,
             p_context.release_id, p_context.contig_name)
        ON CONFLICT ON CONSTRAINT edit_context_v1_pkey DO NOTHING;
        SELECT * INTO STRICT stored_context
          FROM wes_wgs.edit_context_v1
         WHERE edit_context_v1.semantic_key = p_context.semantic_key
           AND edit_context_v1.reference_sequence_id = p_context.reference_sequence_id
           AND edit_context_v1.contig_name = p_context.contig_name;
        IF stored_context.release_id IS DISTINCT FROM p_context.release_id THEN
            RAISE EXCEPTION 'edit context already exists with a different release';
        END IF;
    END IF;

    INSERT INTO wes_wgs.normalization_request_v2 (
        analysis_id, request_id, request_bytes, request_sha256, profile,
        algorithm_version, operation, source_extraction_id, source_artifact_id,
        parser_execution_id, source_record_id, source_allele_id, alt_index,
        declared_build, source_contig, source_position, source_ref, source_alt,
        reference_sequence_id, release_id, reference_contig_name,
        reference_validation_id, supersedes_link_id
    ) VALUES (
        p_request.analysis_id, p_request.request_id, p_request.request_bytes,
        p_request.request_sha256, p_request.profile, p_request.algorithm_version,
        p_request.operation, p_request.source_extraction_id, p_request.source_artifact_id,
        p_request.parser_execution_id, p_request.source_record_id, p_request.source_allele_id,
        p_request.alt_index, p_request.declared_build, p_request.source_contig,
        p_request.source_position, p_request.source_ref, p_request.source_alt,
        p_request.reference_sequence_id, p_request.release_id,
        p_request.reference_contig_name, p_request.reference_validation_id,
        p_request.supersedes_link_id
    )
    ON CONFLICT ON CONSTRAINT normalization_request_v2_pkey DO NOTHING;
    GET DIAGNOSTICS affected_rows = ROW_COUNT;
    request_was_present := affected_rows = 0;

    SELECT * INTO STRICT stored_request
      FROM wes_wgs.normalization_request_v2
     WHERE normalization_request_v2.analysis_id = p_request.analysis_id
       AND normalization_request_v2.request_id = p_request.request_id;
    IF ROW(stored_request.request_bytes, stored_request.request_sha256,
           stored_request.profile, stored_request.algorithm_version, stored_request.operation,
           stored_request.source_extraction_id, stored_request.source_artifact_id,
           stored_request.parser_execution_id, stored_request.source_record_id,
           stored_request.source_allele_id, stored_request.alt_index, stored_request.declared_build,
           stored_request.source_contig, stored_request.source_position, stored_request.source_ref,
           stored_request.source_alt, stored_request.reference_sequence_id, stored_request.release_id,
           stored_request.reference_contig_name, stored_request.reference_validation_id,
           stored_request.supersedes_link_id)
       IS DISTINCT FROM
       ROW(p_request.request_bytes, p_request.request_sha256,
           p_request.profile, p_request.algorithm_version, p_request.operation,
           p_request.source_extraction_id, p_request.source_artifact_id,
           p_request.parser_execution_id, p_request.source_record_id,
           p_request.source_allele_id, p_request.alt_index, p_request.declared_build,
           p_request.source_contig, p_request.source_position, p_request.source_ref,
           p_request.source_alt, p_request.reference_sequence_id, p_request.release_id,
           p_request.reference_contig_name, p_request.reference_validation_id,
           p_request.supersedes_link_id) THEN
        RAISE EXCEPTION 'request ID replay has different canonical request evidence';
    END IF;

    INSERT INTO wes_wgs.normalization_attempt_v2 (
        attempt_id, analysis_id, request_id, retry_of_attempt_id, outcome_schema,
        outcome_text, outcome_sha256, status, semantic_key, reference_sequence_id,
        release_id, contig_name
    ) VALUES (
        p_attempt.attempt_id, p_attempt.analysis_id, p_attempt.request_id,
        p_attempt.retry_of_attempt_id, p_attempt.outcome_schema, p_attempt.outcome_text,
        p_attempt.outcome_sha256, p_attempt.status, p_attempt.semantic_key,
        p_attempt.reference_sequence_id, p_attempt.release_id, p_attempt.contig_name
    )
    ON CONFLICT ON CONSTRAINT normalization_attempt_v2_pkey DO NOTHING;
    GET DIAGNOSTICS affected_rows = ROW_COUNT;
    attempt_was_present := affected_rows = 0;

    SELECT * INTO STRICT stored_attempt
      FROM wes_wgs.normalization_attempt_v2
     WHERE normalization_attempt_v2.attempt_id = p_attempt.attempt_id;
    IF ROW(stored_attempt.analysis_id, stored_attempt.request_id,
           stored_attempt.retry_of_attempt_id, stored_attempt.outcome_schema,
           stored_attempt.outcome_text, stored_attempt.outcome_sha256, stored_attempt.status,
           stored_attempt.semantic_key, stored_attempt.reference_sequence_id,
           stored_attempt.release_id, stored_attempt.contig_name)
       IS DISTINCT FROM
       ROW(p_attempt.analysis_id, p_attempt.request_id,
           p_attempt.retry_of_attempt_id, p_attempt.outcome_schema,
           p_attempt.outcome_text, p_attempt.outcome_sha256, p_attempt.status,
           p_attempt.semantic_key, p_attempt.reference_sequence_id,
           p_attempt.release_id, p_attempt.contig_name) THEN
        RAISE EXCEPTION 'attempt ID replay has different immutable attempt evidence';
    END IF;

    semantic_key := p_semantic.semantic_key;
    analysis_id := p_request.analysis_id;
    request_id := p_request.request_id;
    attempt_id := p_attempt.attempt_id;
    replayed := request_was_present OR attempt_was_present;
    RETURN NEXT;
END;
$$;

REVOKE ALL ON FUNCTION wes_wgs.persist_normalization_v2(
    wes_wgs.semantic_edit_v1, wes_wgs.edit_context_v1,
    wes_wgs.normalization_request_v2, wes_wgs.normalization_attempt_v2
) FROM PUBLIC;
