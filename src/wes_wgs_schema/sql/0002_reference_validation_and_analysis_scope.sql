-- TIM-56 migration 0002. Forward-only. Migration 0001 is not edited.
-- The file aborts unless the source, link, observation, and variant tables
-- are empty and every analysis.file_outcome is null. It does not backfill.

DO $$
DECLARE
    violations TEXT[] := ARRAY[]::TEXT[];
BEGIN
    IF EXISTS (SELECT 1 FROM wes_wgs.source_record) THEN
        violations := array_append(violations, 'source_record is not empty');
    END IF;
    IF EXISTS (SELECT 1 FROM wes_wgs.source_allele) THEN
        violations := array_append(violations, 'source_allele is not empty');
    END IF;
    IF EXISTS (SELECT 1 FROM wes_wgs.normalization_link) THEN
        violations := array_append(violations, 'normalization_link is not empty');
    END IF;
    IF EXISTS (SELECT 1 FROM wes_wgs.observation) THEN
        violations := array_append(violations, 'observation is not empty');
    END IF;
    IF EXISTS (SELECT 1 FROM wes_wgs.normalized_variant) THEN
        violations := array_append(violations, 'normalized_variant is not empty');
    END IF;
    IF EXISTS (SELECT 1 FROM wes_wgs.analysis WHERE file_outcome IS NOT NULL) THEN
        violations := array_append(violations, 'analysis.file_outcome is not null');
    END IF;
    IF cardinality(violations) > 0 THEN
        RAISE EXCEPTION 'migration 0002 precondition failed: %', array_to_string(violations, '; ');
    END IF;
END $$;

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE FUNCTION wes_wgs.finding_codes_are_catalog(codes TEXT[])
RETURNS BOOLEAN
LANGUAGE sql
IMMUTABLE
AS $$
    SELECT codes IS NOT NULL
       AND NOT EXISTS (
            SELECT 1
            FROM unnest(codes) AS code
            WHERE code NOT IN (
                'VCF_NOT_VCF', 'VCF_BCF_UNSUPPORTED', 'VCF_PEDIGREE_UNSUPPORTED',
                'VCF_FILEFORMAT_MISSING', 'VCF_VERSION_UNSUPPORTED', 'VCF_GVCF_UNSUPPORTED',
                'VCF_MULTISAMPLE', 'VCF_NOT_GERMLINE', 'VCF_GERMLINE_NOT_DECLARED',
                'VCF_GERMLINE_MALFORMED', 'VCF_SITES_ONLY', 'VCF_NO_DATA_RECORDS',
                'VCF_HEADER_COLUMNS', 'VCF_BUILD_MISSING', 'VCF_BUILD_AMBIGUOUS',
                'VCF_BUILD_NOT_CONFIRMED', 'VCF_REFERENCE_NOT_CONFIGURED',
                'VCF_REFERENCE_BUILD_MISMATCH', 'VCF_LIFTOVER_FORBIDDEN',
                'REC_COLUMNS', 'REC_NO_ALTERNATE', 'REC_ALLELE_INVALID', 'REC_GT_INVALID',
                'REC_GT_MISSING', 'REC_GT_PLOIDY_UNSUPPORTED', 'REC_GT_PHASE_UNSUPPORTED',
                'REC_GT_CALLS_INVALID', 'REC_GT_CALLS_UNSUPPORTED', 'REC_REF_MISMATCH',
                'REC_POS_OUT_OF_RANGE', 'REC_REF_INTERVAL_OUT_OF_RANGE', 'REC_CONTIG_UNKNOWN',
                'REC_IDENTICAL_SOURCE', 'REC_REPEATED_CALL', 'REC_CONFLICT', 'REC_UNSUPPORTED',
                'REC_CONTIG_MITO', 'REC_FORMAT_UNDECLARED', 'REC_FIELD_TYPE',
                'REC_ALLELE_DECOMPOSED', 'REC_NORMALIZED_EQUIVALENT'
            )
       );
$$;

CREATE FUNCTION wes_wgs.allele_reasons_are_catalog(reasons TEXT[])
RETURNS BOOLEAN
LANGUAGE sql
IMMUTABLE
AS $$
    SELECT reasons IS NOT NULL
       AND NOT EXISTS (
            SELECT 1
            FROM unnest(reasons) AS reason
            WHERE reason NOT IN (
                'spanning_deletion', 'symbolic', 'complex', 'long_indel',
                'structural_variant', 'cnv', 'repeat_expansion'
            )
       );
$$;

CREATE TABLE wes_wgs.extraction_profile (
    extraction_profile_id       UUID PRIMARY KEY,
    extractor_implementation    TEXT NOT NULL CHECK (length(extractor_implementation) > 0),
    extractor_version           TEXT NOT NULL CHECK (length(extractor_version) > 0),
    extraction_contract_id      TEXT NOT NULL CHECK (length(extraction_contract_id) > 0),
    extraction_contract_version TEXT NOT NULL CHECK (length(extraction_contract_version) > 0),
    configuration_sha256        CHAR(64) NOT NULL CHECK (configuration_sha256 ~ '^[0-9a-f]{64}$'),
    UNIQUE (
        extractor_implementation,
        extractor_version,
        extraction_contract_id,
        extraction_contract_version,
        configuration_sha256
    )
);

CREATE FUNCTION wes_wgs.reject_extraction_profile_update()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'extraction_profile is immutable';
END;
$$;

CREATE TRIGGER extraction_profile_immutable
    BEFORE UPDATE OR DELETE ON wes_wgs.extraction_profile
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.reject_extraction_profile_update();

CREATE TABLE wes_wgs.source_extraction (
    source_extraction_id   UUID PRIMARY KEY,
    extraction_profile_id  UUID NOT NULL REFERENCES wes_wgs.extraction_profile (extraction_profile_id),
    source_artifact_id     UUID NOT NULL REFERENCES wes_wgs.source_artifact (source_artifact_id),
    extraction_status      TEXT NOT NULL CHECK (extraction_status IN ('running', 'sealed', 'failed')),
    started_at             TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    finished_at            TIMESTAMPTZ,
    CHECK (
        (extraction_status = 'running' AND finished_at IS NULL)
        OR (extraction_status IN ('sealed', 'failed') AND finished_at IS NOT NULL)
    ),
    UNIQUE (source_extraction_id, source_artifact_id)
);

CREATE UNIQUE INDEX wes_wgs_source_extraction_one_running_idx
    ON wes_wgs.source_extraction (source_artifact_id)
    WHERE extraction_status = 'running';

CREATE UNIQUE INDEX wes_wgs_source_extraction_one_sealed_idx
    ON wes_wgs.source_extraction (source_artifact_id, extraction_profile_id)
    WHERE extraction_status = 'sealed';

CREATE FUNCTION wes_wgs.source_extraction_lifecycle()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    IF EXISTS (
        SELECT 1
        FROM wes_wgs.source_extraction
        WHERE source_artifact_id = NEW.source_artifact_id
          AND extraction_profile_id = NEW.extraction_profile_id
          AND extraction_status = 'sealed'
          AND source_extraction_id <> NEW.source_extraction_id
    ) THEN
        RAISE EXCEPTION 'a sealed extraction for this artifact and profile is reused';
    END IF;
    IF TG_OP = 'INSERT' THEN
        IF NEW.extraction_status <> 'running' THEN
            RAISE EXCEPTION 'a source extraction starts running';
        END IF;
        RETURN NEW;
    END IF;
    IF NEW.source_extraction_id IS DISTINCT FROM OLD.source_extraction_id
       OR NEW.extraction_profile_id IS DISTINCT FROM OLD.extraction_profile_id
       OR NEW.source_artifact_id IS DISTINCT FROM OLD.source_artifact_id
       OR NEW.started_at IS DISTINCT FROM OLD.started_at THEN
        RAISE EXCEPTION 'source extraction identity is immutable';
    END IF;
    IF OLD.extraction_status = 'running'
       AND NEW.extraction_status IN ('sealed', 'failed')
       AND NEW.finished_at IS NOT NULL THEN
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'source extraction status can only leave running';
END;
$$;

CREATE TRIGGER source_extraction_lifecycle_guard
    BEFORE INSERT OR UPDATE OR DELETE ON wes_wgs.source_extraction
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.source_extraction_lifecycle();

-- Replace bodies that read columns this migration drops, before those columns go.
CREATE OR REPLACE FUNCTION wes_wgs.source_record_unparsed_has_no_alleles()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    child_count INTEGER;
BEGIN
    PERFORM 1
    FROM wes_wgs.source_allele
    WHERE source_record_id = OLD.source_record_id
    FOR UPDATE;
    GET DIAGNOSTICS child_count = ROW_COUNT;
    IF child_count > 0 AND NEW.retention = 'unparsed' THEN
        RAISE EXCEPTION 'unparsed source record cannot own an allele';
    END IF;
    IF child_count > 0 AND (
        NEW.source_record_id IS DISTINCT FROM OLD.source_record_id
        OR NEW.source_artifact_id IS DISTINCT FROM OLD.source_artifact_id
        OR NEW.line_number IS DISTINCT FROM OLD.line_number
        OR NEW.retained_line IS DISTINCT FROM OLD.retained_line
        OR NEW.chrom IS DISTINCT FROM OLD.chrom
        OR NEW.pos_text IS DISTINCT FROM OLD.pos_text
        OR NEW.id_text IS DISTINCT FROM OLD.id_text
        OR NEW.ref_text IS DISTINCT FROM OLD.ref_text
        OR NEW.alt_text IS DISTINCT FROM OLD.alt_text
        OR NEW.qual_text IS DISTINCT FROM OLD.qual_text
        OR NEW.filter_text IS DISTINCT FROM OLD.filter_text
        OR NEW.info_text IS DISTINCT FROM OLD.info_text
        OR NEW.format_text IS DISTINCT FROM OLD.format_text
        OR NEW.sample_text IS DISTINCT FROM OLD.sample_text
    ) THEN
        RAISE EXCEPTION 'a source record with alleles cannot change its retained content';
    END IF;
    RETURN NEW;
END;
$$;

CREATE OR REPLACE FUNCTION wes_wgs.source_allele_with_success_stays_usable()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.source_record_id IS DISTINCT FROM OLD.source_record_id
       OR NEW.alt_index IS DISTINCT FROM OLD.alt_index
       OR NEW.alt_token IS DISTINCT FROM OLD.alt_token THEN
        RAISE EXCEPTION 'source allele identity is immutable';
    END IF;
    RETURN NEW;
END;
$$;

CREATE OR REPLACE FUNCTION wes_wgs.normalization_requires_usable_allele()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    declared TEXT;
BEGIN
    IF NEW.normalization_status IN ('SUCCEEDED', 'SUPERSEDED') THEN
        SELECT artifact.declared_build
          INTO declared
        FROM wes_wgs.source_allele AS allele
        JOIN wes_wgs.source_record AS record
          ON record.source_record_id = allele.source_record_id
        JOIN wes_wgs.source_artifact AS artifact
          ON artifact.source_artifact_id = record.source_artifact_id
        WHERE allele.source_allele_id = NEW.source_allele_id
        FOR UPDATE OF allele;
        IF declared IS NULL THEN
            RAISE EXCEPTION 'successful normalization requires a declared source build';
        END IF;
        IF declared IS DISTINCT FROM NEW.reference_build THEN
            RAISE EXCEPTION 'normalization build must match the declared source build';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

DO $$
DECLARE
    constraint_name TEXT;
BEGIN
    FOR constraint_name IN
        SELECT con.conname
        FROM pg_constraint AS con
        JOIN pg_class AS rel ON rel.oid = con.conrelid
        JOIN pg_namespace AS nsp ON nsp.oid = rel.relnamespace
        WHERE nsp.nspname = 'wes_wgs'
          AND rel.relname = 'source_record'
          AND con.contype = 'c'
          AND pg_get_constraintdef(con.oid) ~ 'genotype_|record_state|gt_key_disposition'
    LOOP
        EXECUTE format('ALTER TABLE wes_wgs.source_record DROP CONSTRAINT %I', constraint_name);
    END LOOP;
    SELECT con.conname INTO constraint_name
    FROM pg_constraint AS con
    JOIN pg_class AS rel ON rel.oid = con.conrelid
    JOIN pg_namespace AS nsp ON nsp.oid = rel.relnamespace
    WHERE nsp.nspname = 'wes_wgs'
      AND rel.relname = 'source_record'
      AND con.contype = 'u'
      AND pg_get_constraintdef(con.oid) LIKE '%line_number%';
    IF constraint_name IS NULL THEN
        RAISE EXCEPTION 'migration 0002 could not find source record line uniqueness';
    END IF;
    EXECUTE format('ALTER TABLE wes_wgs.source_record DROP CONSTRAINT %I', constraint_name);
    SELECT con.conname INTO constraint_name
    FROM pg_constraint AS con
    JOIN pg_class AS rel ON rel.oid = con.conrelid
    JOIN pg_namespace AS nsp ON nsp.oid = rel.relnamespace
    WHERE nsp.nspname = 'wes_wgs'
      AND rel.relname = 'normalization_link'
      AND con.contype = 'u'
      AND pg_get_constraintdef(con.oid) LIKE '%method_name%';
    IF constraint_name IS NULL THEN
        RAISE EXCEPTION 'migration 0002 could not find the method uniqueness constraint';
    END IF;
    EXECUTE format('ALTER TABLE wes_wgs.normalization_link DROP CONSTRAINT %I', constraint_name);
    SELECT con.conname INTO constraint_name
    FROM pg_constraint AS con
    JOIN pg_class AS rel ON rel.oid = con.conrelid
    JOIN pg_namespace AS nsp ON nsp.oid = rel.relnamespace
    WHERE nsp.nspname = 'wes_wgs'
      AND rel.relname = 'observation'
      AND con.contype = 'u'
      AND pg_get_constraintdef(con.oid) LIKE '%source_allele_id%';
    IF constraint_name IS NULL THEN
        RAISE EXCEPTION 'migration 0002 could not find observation uniqueness';
    END IF;
    EXECUTE format('ALTER TABLE wes_wgs.observation DROP CONSTRAINT %I', constraint_name);
    SELECT con.conname INTO constraint_name
    FROM pg_constraint AS con
    JOIN pg_class AS rel ON rel.oid = con.conrelid
    JOIN pg_namespace AS nsp ON nsp.oid = rel.relnamespace
    WHERE nsp.nspname = 'wes_wgs'
      AND rel.relname = 'analysis'
      AND con.contype = 'c'
      AND pg_get_constraintdef(con.oid) LIKE '%germline_assertion%';
    IF constraint_name IS NULL THEN
        RAISE EXCEPTION 'migration 0002 could not find the germline assertion check';
    END IF;
    EXECUTE format('ALTER TABLE wes_wgs.analysis DROP CONSTRAINT %I', constraint_name);
END $$;

ALTER TABLE wes_wgs.source_record
    DROP COLUMN record_state,
    DROP COLUMN gt_key_disposition,
    DROP COLUMN genotype_state,
    DROP COLUMN genotype_text;

ALTER TABLE wes_wgs.source_allele
    DROP COLUMN allele_state;

DROP INDEX wes_wgs.wes_wgs_normalization_one_current_success_idx;

ALTER TABLE wes_wgs.analysis
    ADD CONSTRAINT analysis_germline_assertion_check
        CHECK (germline_assertion IN ('true', 'false', 'absent', 'malformed')),
    ADD COLUMN next_execution_sequence BIGINT NOT NULL DEFAULT 1
        CHECK (next_execution_sequence >= 1),
    ADD COLUMN selected_source_extraction_id UUID,
    ADD COLUMN latest_parser_execution_id UUID,
    ADD COLUMN current_evaluation_id UUID;

ALTER TABLE wes_wgs.analysis_source
    ADD CONSTRAINT analysis_source_analysis_artifact_key
        UNIQUE (analysis_id, source_artifact_id);

ALTER TABLE wes_wgs.source_record
    ADD COLUMN source_extraction_id UUID NOT NULL
        REFERENCES wes_wgs.source_extraction (source_extraction_id),
    ADD CONSTRAINT source_record_extraction_line_key
        UNIQUE (source_extraction_id, line_number),
    ADD CONSTRAINT source_record_id_artifact_key
        UNIQUE (source_record_id, source_artifact_id),
    ADD CONSTRAINT source_record_id_extraction_key
        UNIQUE (source_record_id, source_extraction_id);

ALTER TABLE wes_wgs.source_allele
    ADD CONSTRAINT source_allele_id_record_key
        UNIQUE (source_allele_id, source_record_id);

CREATE TABLE wes_wgs.reference_sequence (
    reference_sequence_id  UUID PRIMARY KEY,
    assembly               TEXT NOT NULL CHECK (assembly IN ('GRCh37', 'GRCh38')),
    dataset_name           TEXT NOT NULL,
    dataset_version        TEXT NOT NULL,
    contig_count           INTEGER NOT NULL CHECK (contig_count >= 1),
    manifest_text          TEXT NOT NULL,
    content_sha256         CHAR(64) NOT NULL CHECK (content_sha256 ~ '^[0-9a-f]{64}$')
);

CREATE TABLE wes_wgs.reference_contig (
    reference_sequence_id  UUID NOT NULL REFERENCES wes_wgs.reference_sequence (reference_sequence_id),
    contig_name            TEXT NOT NULL,
    contig_length          BIGINT NOT NULL CHECK (contig_length >= 1),
    mitochondrial          BOOLEAN NOT NULL,
    sequence_sha256        CHAR(64) NOT NULL CHECK (sequence_sha256 ~ '^[0-9a-f]{64}$'),
    alias_count            INTEGER NOT NULL CHECK (alias_count >= 0),
    PRIMARY KEY (reference_sequence_id, contig_name)
);

CREATE TABLE wes_wgs.reference_contig_alias (
    reference_sequence_id  UUID NOT NULL,
    contig_name            TEXT NOT NULL,
    alias                  TEXT NOT NULL,
    PRIMARY KEY (reference_sequence_id, alias),
    FOREIGN KEY (reference_sequence_id, contig_name)
        REFERENCES wes_wgs.reference_contig (reference_sequence_id, contig_name),
    CHECK (alias <> contig_name)
);

CREATE TABLE wes_wgs.parser_execution (
    parser_execution_id        UUID PRIMARY KEY,
    analysis_id                UUID NOT NULL,
    source_artifact_id         UUID NOT NULL,
    source_extraction_id       UUID NOT NULL,
    parser_implementation      TEXT NOT NULL CHECK (length(parser_implementation) > 0),
    parser_version             TEXT NOT NULL CHECK (length(parser_version) > 0),
    parser_profile             TEXT NOT NULL CHECK (length(parser_profile) > 0),
    contract_id                TEXT NOT NULL CHECK (length(contract_id) > 0),
    contract_version           TEXT NOT NULL CHECK (length(contract_version) > 0),
    ingestion_profile_version  TEXT NOT NULL CHECK (length(ingestion_profile_version) > 0),
    content_sha256             CHAR(64) NOT NULL CHECK (content_sha256 ~ '^[0-9a-f]{64}$'),
    byte_size                  BIGINT NOT NULL CHECK (byte_size >= 0),
    header_shape               TEXT NOT NULL CHECK (header_shape IN ('single_sample', 'sites_only', 'not_mvp')),
    build_result               TEXT NOT NULL CHECK (build_result IN (
        'confirmed', 'missing', 'not_confirmed', 'ambiguous', 'not_applicable'
    )),
    execution_status           TEXT NOT NULL CHECK (execution_status IN ('running', 'completed', 'failed')),
    stream_finished            BOOLEAN NOT NULL,
    started_at                 TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    completed_at               TIMESTAMPTZ,
    failure_reason             TEXT,
    execution_sequence         BIGINT NOT NULL CHECK (execution_sequence >= 1),
    CHECK (
        (execution_status = 'completed' AND stream_finished AND completed_at IS NOT NULL AND failure_reason IS NULL)
        OR (execution_status = 'failed' AND NOT stream_finished AND completed_at IS NOT NULL
            AND failure_reason IS NOT NULL AND length(failure_reason) > 0)
        OR (execution_status = 'running' AND NOT stream_finished AND completed_at IS NULL AND failure_reason IS NULL)
    ),
    UNIQUE (parser_execution_id, analysis_id),
    UNIQUE (analysis_id, parser_execution_id),
    UNIQUE (parser_execution_id, analysis_id, source_artifact_id),
    UNIQUE (parser_execution_id, source_extraction_id),
    UNIQUE (analysis_id, execution_sequence),
    FOREIGN KEY (analysis_id, source_artifact_id)
        REFERENCES wes_wgs.analysis_source (analysis_id, source_artifact_id),
    FOREIGN KEY (source_extraction_id, source_artifact_id)
        REFERENCES wes_wgs.source_extraction (source_extraction_id, source_artifact_id)
);

CREATE UNIQUE INDEX wes_wgs_parser_execution_one_running_idx
    ON wes_wgs.parser_execution (analysis_id, source_extraction_id, parser_profile)
    WHERE execution_status = 'running';

CREATE TABLE wes_wgs.parser_record_interpretation (
    parser_execution_id      UUID NOT NULL,
    source_record_id         UUID NOT NULL,
    analysis_id              UUID NOT NULL,
    source_artifact_id       UUID NOT NULL,
    source_extraction_id     UUID NOT NULL,
    structural_disposition   TEXT NOT NULL CHECK (structural_disposition IN ('parsed', 'unparsed')),
    record_state             TEXT NOT NULL CHECK (record_state IN (
        'MISSING', 'UNKNOWN', 'NOT_ASSESSED', 'UNSUPPORTED', 'INVALID', 'USABLE'
    )),
    gt_key_disposition       TEXT NOT NULL CHECK (gt_key_disposition IN (
        'absent', 'single', 'duplicated', 'sites_only'
    )),
    genotype_state           TEXT NOT NULL CHECK (genotype_state IN (
        'MISSING', 'INVALID', 'NOT_ASSESSED', 'PRESENT'
    )),
    genotype_text            TEXT,
    blocking_svtype          BOOLEAN NOT NULL,
    finding_codes            TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    PRIMARY KEY (parser_execution_id, source_record_id),
    UNIQUE (parser_execution_id, source_record_id, source_artifact_id),
    FOREIGN KEY (parser_execution_id, analysis_id, source_artifact_id)
        REFERENCES wes_wgs.parser_execution (parser_execution_id, analysis_id, source_artifact_id),
    FOREIGN KEY (parser_execution_id, source_extraction_id)
        REFERENCES wes_wgs.parser_execution (parser_execution_id, source_extraction_id),
    FOREIGN KEY (source_record_id, source_artifact_id)
        REFERENCES wes_wgs.source_record (source_record_id, source_artifact_id),
    FOREIGN KEY (source_record_id, source_extraction_id)
        REFERENCES wes_wgs.source_record (source_record_id, source_extraction_id),
    CHECK (wes_wgs.finding_codes_are_catalog(finding_codes)),
    CHECK (
        gt_key_disposition <> 'duplicated'
        OR (genotype_state = 'INVALID' AND genotype_text IS NULL)
    ),
    CHECK (
        gt_key_disposition <> 'sites_only'
        OR (genotype_state = 'NOT_ASSESSED' AND genotype_text IS NULL)
    ),
    CHECK (
        gt_key_disposition <> 'absent'
        OR (genotype_state = 'MISSING' AND genotype_text IS NULL)
    ),
    CHECK (genotype_state <> 'PRESENT' OR genotype_text IS NOT NULL),
    CHECK (genotype_state <> 'NOT_ASSESSED' OR gt_key_disposition = 'sites_only'),
    CHECK (genotype_state <> 'MISSING' OR genotype_text IS DISTINCT FROM '0/0'),
    CHECK (genotype_state <> 'MISSING' OR genotype_text IS DISTINCT FROM '0|0')
);

CREATE TABLE wes_wgs.parser_allele_interpretation (
    parser_execution_id   UUID NOT NULL,
    source_allele_id      UUID NOT NULL,
    source_record_id      UUID NOT NULL,
    analysis_id           UUID NOT NULL,
    source_artifact_id    UUID NOT NULL,
    source_extraction_id  UUID NOT NULL,
    allele_state          TEXT NOT NULL CHECK (allele_state IN (
        'USABLE', 'UNSUPPORTED', 'INVALID', 'NOT_ASSESSED'
    )),
    primary_class         TEXT NOT NULL CHECK (primary_class IN (
        'snv', 'small_indel', 'long_indel', 'complex', 'symbolic',
        'breakend', 'spanning_deletion', 'invalid'
    )),
    allele_reasons        TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    finding_codes         TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    PRIMARY KEY (parser_execution_id, source_allele_id),
    FOREIGN KEY (parser_execution_id, source_record_id)
        REFERENCES wes_wgs.parser_record_interpretation (parser_execution_id, source_record_id),
    FOREIGN KEY (parser_execution_id, analysis_id, source_artifact_id)
        REFERENCES wes_wgs.parser_execution (parser_execution_id, analysis_id, source_artifact_id),
    FOREIGN KEY (parser_execution_id, source_extraction_id)
        REFERENCES wes_wgs.parser_execution (parser_execution_id, source_extraction_id),
    FOREIGN KEY (source_allele_id, source_record_id)
        REFERENCES wes_wgs.source_allele (source_allele_id, source_record_id),
    CHECK (wes_wgs.allele_reasons_are_catalog(allele_reasons)),
    CHECK (wes_wgs.finding_codes_are_catalog(finding_codes))
);

CREATE TABLE wes_wgs.reference_validation (
    reference_validation_id  UUID PRIMARY KEY,
    parser_execution_id      UUID NOT NULL,
    analysis_id              UUID NOT NULL,
    source_artifact_id       UUID NOT NULL,
    reference_sequence_id    UUID NOT NULL REFERENCES wes_wgs.reference_sequence (reference_sequence_id),
    execution_status         TEXT NOT NULL CHECK (execution_status IN ('running', 'completed', 'failed')),
    comparison_profile       TEXT NOT NULL CHECK (comparison_profile = 'genomiq-ref-compare/1.8'),
    software_version         TEXT NOT NULL CHECK (length(software_version) > 0),
    UNIQUE (reference_validation_id, parser_execution_id),
    FOREIGN KEY (parser_execution_id, analysis_id, source_artifact_id)
        REFERENCES wes_wgs.parser_execution (parser_execution_id, analysis_id, source_artifact_id)
);

CREATE TABLE wes_wgs.reference_validation_record (
    reference_validation_id  UUID NOT NULL REFERENCES wes_wgs.reference_validation (reference_validation_id),
    source_record_id         UUID NOT NULL,
    result                   TEXT NOT NULL CHECK (result IN ('passed', 'failed', 'unverified')),
    mitochondrial            BOOLEAN NOT NULL,
    internal_disposition     TEXT CHECK (
        internal_disposition IS NULL OR internal_disposition = 'no_reference_base'
    ),
    finding_codes            TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    PRIMARY KEY (reference_validation_id, source_record_id),
    CHECK (wes_wgs.finding_codes_are_catalog(finding_codes))
);

CREATE TABLE wes_wgs.reference_validation_allele (
    reference_validation_id  UUID NOT NULL REFERENCES wes_wgs.reference_validation (reference_validation_id),
    source_allele_id         UUID NOT NULL,
    result                   TEXT NOT NULL CHECK (result IN ('passed', 'failed', 'unverified')),
    PRIMARY KEY (reference_validation_id, source_allele_id)
);

CREATE TABLE wes_wgs.analysis_acceptance_evaluation (
    analysis_acceptance_evaluation_id  UUID PRIMARY KEY,
    analysis_id                        UUID NOT NULL REFERENCES wes_wgs.analysis (analysis_id),
    parser_execution_id                UUID NOT NULL,
    source_artifact_id                 UUID NOT NULL,
    reference_validation_id            UUID,
    decision                           TEXT NOT NULL CHECK (decision IN (
        'REJECTED', 'BLOCKED', 'ACCEPTED', 'ACCEPTED_WITH_WARNINGS'
    )),
    contract_id                        TEXT NOT NULL CHECK (length(contract_id) > 0),
    contract_version                   TEXT NOT NULL CHECK (length(contract_version) > 0),
    UNIQUE (analysis_id, analysis_acceptance_evaluation_id),
    FOREIGN KEY (parser_execution_id, analysis_id, source_artifact_id)
        REFERENCES wes_wgs.parser_execution (parser_execution_id, analysis_id, source_artifact_id),
    FOREIGN KEY (reference_validation_id, parser_execution_id)
        REFERENCES wes_wgs.reference_validation (reference_validation_id, parser_execution_id)
);

CREATE TABLE wes_wgs.analysis_acceptance_finding (
    analysis_acceptance_finding_id     UUID PRIMARY KEY,
    analysis_acceptance_evaluation_id  UUID NOT NULL
        REFERENCES wes_wgs.analysis_acceptance_evaluation (analysis_acceptance_evaluation_id),
    finding_code                       TEXT NOT NULL,
    CHECK (wes_wgs.finding_codes_are_catalog(ARRAY[finding_code]))
);

CREATE TABLE wes_wgs.adoption_request (
    analysis_id          UUID NOT NULL REFERENCES wes_wgs.analysis (analysis_id),
    adoption_request_id  TEXT NOT NULL CHECK (length(adoption_request_id) > 0),
    payload_sha256       CHAR(64) NOT NULL CHECK (payload_sha256 ~ '^[0-9a-f]{64}$'),
    evaluation_id        UUID NOT NULL,
    PRIMARY KEY (analysis_id, adoption_request_id),
    FOREIGN KEY (analysis_id, evaluation_id)
        REFERENCES wes_wgs.analysis_acceptance_evaluation (analysis_id, analysis_acceptance_evaluation_id)
);

ALTER TABLE wes_wgs.analysis
    ADD CONSTRAINT analysis_selected_extraction_fkey
        FOREIGN KEY (selected_source_extraction_id)
        REFERENCES wes_wgs.source_extraction (source_extraction_id),
    ADD CONSTRAINT analysis_latest_execution_fkey
        FOREIGN KEY (analysis_id, latest_parser_execution_id)
        REFERENCES wes_wgs.parser_execution (analysis_id, parser_execution_id),
    ADD CONSTRAINT analysis_current_evaluation_fkey
        FOREIGN KEY (analysis_id, current_evaluation_id)
        REFERENCES wes_wgs.analysis_acceptance_evaluation (analysis_id, analysis_acceptance_evaluation_id);

ALTER TABLE wes_wgs.normalization_link
    ADD COLUMN analysis_id UUID,
    ADD COLUMN parser_execution_id UUID,
    ADD COLUMN reference_validation_id UUID;

ALTER TABLE wes_wgs.normalization_link
    ALTER COLUMN analysis_id SET NOT NULL,
    ALTER COLUMN parser_execution_id SET NOT NULL,
    ADD CONSTRAINT normalization_link_execution_fkey
        FOREIGN KEY (parser_execution_id, analysis_id)
        REFERENCES wes_wgs.parser_execution (parser_execution_id, analysis_id),
    ADD CONSTRAINT normalization_link_interpretation_fkey
        FOREIGN KEY (parser_execution_id, source_allele_id)
        REFERENCES wes_wgs.parser_allele_interpretation (parser_execution_id, source_allele_id),
    ADD CONSTRAINT normalization_link_validation_fkey
        FOREIGN KEY (reference_validation_id, parser_execution_id)
        REFERENCES wes_wgs.reference_validation (reference_validation_id, parser_execution_id);

CREATE UNIQUE INDEX wes_wgs_normalization_one_current_success_per_analysis_idx
    ON wes_wgs.normalization_link (analysis_id, source_allele_id)
    WHERE normalization_status = 'SUCCEEDED';

CREATE TABLE wes_wgs.normalization_request (
    analysis_id              UUID NOT NULL REFERENCES wes_wgs.analysis (analysis_id),
    normalization_request_id TEXT NOT NULL CHECK (length(normalization_request_id) > 0),
    payload_sha256           CHAR(64) NOT NULL CHECK (payload_sha256 ~ '^[0-9a-f]{64}$'),
    normalization_link_id    UUID NOT NULL,
    PRIMARY KEY (analysis_id, normalization_request_id)
);

ALTER TABLE wes_wgs.normalization_request
    ADD CONSTRAINT normalization_request_link_fkey
        FOREIGN KEY (normalization_link_id)
        REFERENCES wes_wgs.normalization_link (normalization_link_id)
        DEFERRABLE INITIALLY DEFERRED;

ALTER TABLE wes_wgs.observation
    ADD COLUMN parser_execution_id UUID NOT NULL,
    ADD CONSTRAINT observation_link_key UNIQUE (normalization_link_id),
    ADD CONSTRAINT observation_execution_fkey
        FOREIGN KEY (parser_execution_id, analysis_id)
        REFERENCES wes_wgs.parser_execution (parser_execution_id, analysis_id);

CREATE FUNCTION wes_wgs.reject_reference_update()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'reference rows are immutable';
END;
$$;

CREATE TRIGGER reference_sequence_immutable
    BEFORE UPDATE OR DELETE ON wes_wgs.reference_sequence
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.reject_reference_update();

CREATE TRIGGER reference_contig_immutable
    BEFORE UPDATE OR DELETE ON wes_wgs.reference_contig
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.reject_reference_update();

CREATE TRIGGER reference_contig_alias_immutable
    BEFORE UPDATE OR DELETE ON wes_wgs.reference_contig_alias
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.reject_reference_update();

CREATE FUNCTION wes_wgs.reference_manifest_is_canonical()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    rebuilt TEXT;
    digest TEXT;
    contig_rows INTEGER;
    alias_rows INTEGER;
BEGIN
    IF TG_OP <> 'INSERT' THEN
        RAISE EXCEPTION 'reference rows are immutable';
    END IF;
    IF NEW.manifest_text LIKE '%' || E'\r' || '%'
       OR left(NEW.manifest_text, 3) = E'\\xEF\\xBB\\xBF'
       OR right(NEW.manifest_text, 1) <> E'\n'
       OR right(NEW.manifest_text, 2) = E'\n\n' THEN
        RAISE EXCEPTION 'reference manifest text is not canonical';
    END IF;
    SELECT count(*) INTO contig_rows
    FROM wes_wgs.reference_contig
    WHERE reference_sequence_id = NEW.reference_sequence_id;
    -- Rows are inserted after the sequence. The deferred trigger checks them.
    SELECT encode(public.digest(convert_to(NEW.manifest_text, 'UTF8'), 'sha256'), 'hex')
      INTO digest;
    IF digest IS DISTINCT FROM NEW.content_sha256 THEN
        RAISE EXCEPTION 'reference manifest digest does not match';
    END IF;
    rebuilt := NULL;
    alias_rows := 0;
    RETURN NEW;
END;
$$;

CREATE TRIGGER reference_sequence_manifest
    BEFORE INSERT ON wes_wgs.reference_sequence
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.reference_manifest_is_canonical();

CREATE FUNCTION wes_wgs.reference_manifest_still_matches()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    stored TEXT;
    rebuilt TEXT := '';
    contig RECORD;
    alias_name TEXT;
    seen_contigs INTEGER := 0;
    header RECORD;
BEGIN
    SELECT manifest_text, assembly, dataset_name, dataset_version, contig_count, content_sha256
      INTO header
    FROM wes_wgs.reference_sequence
    WHERE reference_sequence_id = NEW.reference_sequence_id;
    IF NOT FOUND THEN
        RETURN NULL;
    END IF;
    stored := header.manifest_text;
    rebuilt := 'genomiq-reference-manifest/1' || E'\n'
        || 'assembly=' || header.assembly || E'\n'
        || 'dataset_name=' || header.dataset_name || E'\n'
        || 'dataset_version=' || header.dataset_version || E'\n'
        || 'contig_count=' || header.contig_count::TEXT || E'\n'
        || 'contigs:' || E'\n';
    FOR contig IN
        SELECT contig_name, contig_length, mitochondrial, sequence_sha256, alias_count
        FROM wes_wgs.reference_contig
        WHERE reference_sequence_id = NEW.reference_sequence_id
        ORDER BY convert_to(contig_name, 'UTF8')
    LOOP
        seen_contigs := seen_contigs + 1;
        rebuilt := rebuilt
            || 'contig' || E'\t' || contig.contig_name || E'\t' || contig.contig_length::TEXT
            || E'\t' || CASE WHEN contig.mitochondrial THEN '1' ELSE '0' END
            || E'\t' || rtrim(contig.sequence_sha256) || E'\t' || contig.alias_count::TEXT || E'\n';
        IF (
            SELECT count(*)
            FROM wes_wgs.reference_contig_alias
            WHERE reference_sequence_id = NEW.reference_sequence_id
              AND contig_name = contig.contig_name
        ) IS DISTINCT FROM contig.alias_count THEN
            RAISE EXCEPTION 'reference alias count does not match alias rows';
        END IF;
        FOR alias_name IN
            SELECT alias
            FROM wes_wgs.reference_contig_alias
            WHERE reference_sequence_id = NEW.reference_sequence_id
              AND contig_name = contig.contig_name
            ORDER BY convert_to(alias, 'UTF8')
        LOOP
            rebuilt := rebuilt || 'alias' || E'\t' || alias_name || E'\n';
        END LOOP;
    END LOOP;
    IF seen_contigs IS DISTINCT FROM header.contig_count OR rebuilt IS DISTINCT FROM stored THEN
        RAISE EXCEPTION 'reference manifest does not match its rows';
    END IF;
    IF encode(public.digest(convert_to(stored, 'UTF8'), 'sha256'), 'hex')
       IS DISTINCT FROM header.content_sha256 THEN
        RAISE EXCEPTION 'reference manifest digest does not match';
    END IF;
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER reference_sequence_manifest_at_commit
    AFTER INSERT ON wes_wgs.reference_sequence
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.reference_manifest_still_matches();

CREATE FUNCTION wes_wgs.source_record_requires_running_extraction()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    parent_status TEXT;
    parent_artifact UUID;
BEGIN
    IF TG_OP = 'UPDATE' AND NEW.source_extraction_id IS DISTINCT FROM OLD.source_extraction_id THEN
        RAISE EXCEPTION 'source record extraction is immutable';
    END IF;
    IF TG_OP <> 'INSERT' THEN
        RETURN NEW;
    END IF;
    SELECT extraction_status, source_artifact_id
      INTO parent_status, parent_artifact
    FROM wes_wgs.source_extraction
    WHERE source_extraction_id = NEW.source_extraction_id
    FOR UPDATE;
    IF parent_status IS DISTINCT FROM 'running' OR parent_artifact IS DISTINCT FROM NEW.source_artifact_id THEN
        RAISE EXCEPTION 'source records are inserted only into the running extraction of their artifact';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER source_record_running_extraction
    BEFORE INSERT OR UPDATE ON wes_wgs.source_record
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.source_record_requires_running_extraction();

CREATE OR REPLACE FUNCTION wes_wgs.source_allele_requires_parsed_record()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    parent_retention TEXT;
    parent_status TEXT;
BEGIN
    IF TG_OP = 'INSERT' OR NEW.source_record_id IS DISTINCT FROM OLD.source_record_id THEN
        SELECT record.retention, extraction.extraction_status
          INTO parent_retention, parent_status
        FROM wes_wgs.source_record AS record
        JOIN wes_wgs.source_extraction AS extraction
          ON extraction.source_extraction_id = record.source_extraction_id
        WHERE record.source_record_id = NEW.source_record_id
        FOR UPDATE OF record;
    ELSE
        SELECT retention INTO parent_retention
        FROM wes_wgs.source_record
        WHERE source_record_id = NEW.source_record_id;
    END IF;
    IF parent_retention IS DISTINCT FROM 'parsed' THEN
        RAISE EXCEPTION 'unparsed source record cannot own an allele';
    END IF;
    -- The immediate BEFORE INSERT trigger is the seal gate. The deferred
    -- AFTER INSERT trigger repeats the parsed-parent check at commit, after
    -- the same transaction may have sealed the extraction.
    IF TG_OP = 'INSERT' AND TG_WHEN = 'BEFORE' AND parent_status IS DISTINCT FROM 'running' THEN
        RAISE EXCEPTION 'a sealed extraction rejects the allele insert';
    END IF;
    RETURN NEW;
END;
$$;

CREATE FUNCTION wes_wgs.source_allele_cited_cannot_be_deleted()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM wes_wgs.parser_allele_interpretation
        WHERE source_allele_id = OLD.source_allele_id
    ) OR EXISTS (
        SELECT 1 FROM wes_wgs.normalization_link
        WHERE source_allele_id = OLD.source_allele_id
    ) THEN
        RAISE EXCEPTION 'a cited source allele cannot be deleted';
    END IF;
    RETURN OLD;
END;
$$;

CREATE TRIGGER source_allele_cited_stays
    BEFORE DELETE ON wes_wgs.source_allele
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.source_allele_cited_cannot_be_deleted();

CREATE FUNCTION wes_wgs.parser_execution_allocate_sequence()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    allocated BIGINT;
    analysis_contract TEXT;
    analysis_version TEXT;
    artifact_profile TEXT;
    artifact_sha CHAR(64);
    artifact_size BIGINT;
    artifact_build TEXT;
BEGIN
    SELECT next_execution_sequence, contract_id, contract_version
      INTO allocated, analysis_contract, analysis_version
    FROM wes_wgs.analysis
    WHERE analysis_id = NEW.analysis_id
    FOR UPDATE;
    IF allocated IS NULL THEN
        RAISE EXCEPTION 'parser execution analysis does not exist';
    END IF;
    NEW.execution_sequence := allocated;
    UPDATE wes_wgs.analysis
       SET next_execution_sequence = allocated + 1
     WHERE analysis_id = NEW.analysis_id;
    SELECT ingestion_profile_version, content_sha256, byte_size, declared_build
      INTO artifact_profile, artifact_sha, artifact_size, artifact_build
    FROM wes_wgs.source_artifact
    WHERE source_artifact_id = NEW.source_artifact_id;
    IF NEW.contract_id IS DISTINCT FROM analysis_contract
       OR NEW.contract_version IS DISTINCT FROM analysis_version
       OR NEW.ingestion_profile_version IS DISTINCT FROM artifact_profile
       OR NEW.content_sha256 IS DISTINCT FROM artifact_sha
       OR NEW.byte_size IS DISTINCT FROM artifact_size THEN
        RAISE EXCEPTION 'parser execution identity does not match its analysis and artifact';
    END IF;
    IF NEW.build_result = 'confirmed' AND artifact_build NOT IN ('GRCh37', 'GRCh38') THEN
        RAISE EXCEPTION 'confirmed build result requires a declared build';
    END IF;
    IF NEW.build_result IN ('missing', 'not_confirmed', 'ambiguous') AND artifact_build IS NOT NULL THEN
        RAISE EXCEPTION 'an unconfirmed build result requires an absent declared build';
    END IF;
    IF NEW.build_result = 'not_applicable' AND NEW.header_shape IS DISTINCT FROM 'not_mvp' THEN
        RAISE EXCEPTION 'not_applicable build result requires header_shape not_mvp';
    END IF;
    IF NEW.execution_status IS DISTINCT FROM 'running' THEN
        RAISE EXCEPTION 'a parser execution starts running';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER parser_execution_sequence
    BEFORE INSERT ON wes_wgs.parser_execution
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.parser_execution_allocate_sequence();

CREATE FUNCTION wes_wgs.parser_execution_transition()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.parser_execution_id IS DISTINCT FROM OLD.parser_execution_id
       OR NEW.analysis_id IS DISTINCT FROM OLD.analysis_id
       OR NEW.source_artifact_id IS DISTINCT FROM OLD.source_artifact_id
       OR NEW.source_extraction_id IS DISTINCT FROM OLD.source_extraction_id
       OR NEW.parser_implementation IS DISTINCT FROM OLD.parser_implementation
       OR NEW.parser_version IS DISTINCT FROM OLD.parser_version
       OR NEW.parser_profile IS DISTINCT FROM OLD.parser_profile
       OR NEW.contract_id IS DISTINCT FROM OLD.contract_id
       OR NEW.contract_version IS DISTINCT FROM OLD.contract_version
       OR NEW.ingestion_profile_version IS DISTINCT FROM OLD.ingestion_profile_version
       OR NEW.content_sha256 IS DISTINCT FROM OLD.content_sha256
       OR NEW.byte_size IS DISTINCT FROM OLD.byte_size
       OR NEW.header_shape IS DISTINCT FROM OLD.header_shape
       OR NEW.build_result IS DISTINCT FROM OLD.build_result
       OR NEW.started_at IS DISTINCT FROM OLD.started_at
       OR NEW.execution_sequence IS DISTINCT FROM OLD.execution_sequence THEN
        RAISE EXCEPTION 'parser execution identity is immutable';
    END IF;
    IF OLD.execution_status = 'running' AND NEW.execution_status IN ('completed', 'failed') THEN
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'parser execution status can only leave running';
END;
$$;

CREATE TRIGGER parser_execution_status
    BEFORE UPDATE ON wes_wgs.parser_execution
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.parser_execution_transition();

CREATE FUNCTION wes_wgs.parser_execution_coverage()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    extraction_status TEXT;
    record_count INTEGER;
    allele_count INTEGER;
    record_interpretations INTEGER;
    allele_interpretations INTEGER;
    sites_only_count INTEGER;
BEGIN
    IF NEW.execution_status IS DISTINCT FROM 'completed' THEN
        RETURN NULL;
    END IF;
    SELECT extraction.extraction_status INTO extraction_status
    FROM wes_wgs.source_extraction AS extraction
    WHERE extraction.source_extraction_id = NEW.source_extraction_id;
    IF extraction_status IS DISTINCT FROM 'sealed' THEN
        RAISE EXCEPTION 'completion requires a sealed extraction';
    END IF;
    SELECT count(*) INTO record_count
    FROM wes_wgs.source_record
    WHERE source_extraction_id = NEW.source_extraction_id;
    SELECT count(*) INTO allele_count
    FROM wes_wgs.source_allele AS allele
    JOIN wes_wgs.source_record AS record
      ON record.source_record_id = allele.source_record_id
    WHERE record.source_extraction_id = NEW.source_extraction_id;
    SELECT count(*) INTO record_interpretations
    FROM wes_wgs.parser_record_interpretation
    WHERE parser_execution_id = NEW.parser_execution_id;
    SELECT count(*) INTO allele_interpretations
    FROM wes_wgs.parser_allele_interpretation
    WHERE parser_execution_id = NEW.parser_execution_id;
    IF record_count = 0 THEN
        IF NEW.header_shape IS DISTINCT FROM 'not_mvp' OR record_interpretations <> 0 OR allele_interpretations <> 0 THEN
            RAISE EXCEPTION 'an extraction with no records completes as not_mvp';
        END IF;
        RETURN NULL;
    END IF;
    IF record_interpretations IS DISTINCT FROM record_count
       OR allele_interpretations IS DISTINCT FROM allele_count
       OR EXISTS (
            SELECT 1
            FROM wes_wgs.source_record AS record
            WHERE record.source_extraction_id = NEW.source_extraction_id
              AND NOT EXISTS (
                  SELECT 1
                  FROM wes_wgs.parser_record_interpretation AS interpretation
                  WHERE interpretation.parser_execution_id = NEW.parser_execution_id
                    AND interpretation.source_record_id = record.source_record_id
              )
       )
       OR EXISTS (
            SELECT 1
            FROM wes_wgs.source_allele AS allele
            JOIN wes_wgs.source_record AS record
              ON record.source_record_id = allele.source_record_id
            WHERE record.source_extraction_id = NEW.source_extraction_id
              AND NOT EXISTS (
                  SELECT 1
                  FROM wes_wgs.parser_allele_interpretation AS interpretation
                  WHERE interpretation.parser_execution_id = NEW.parser_execution_id
                    AND interpretation.source_allele_id = allele.source_allele_id
              )
       ) THEN
        RAISE EXCEPTION 'completion requires one interpretation for every source row of the extraction';
    END IF;
    SELECT count(*) INTO sites_only_count
    FROM wes_wgs.parser_record_interpretation
    WHERE parser_execution_id = NEW.parser_execution_id
      AND gt_key_disposition = 'sites_only';
    IF sites_only_count = record_interpretations AND NEW.header_shape IS DISTINCT FROM 'sites_only' THEN
        RAISE EXCEPTION 'header_shape sites_only requires every record interpretation to be sites_only';
    END IF;
    IF sites_only_count = 0 AND NEW.header_shape IS DISTINCT FROM 'single_sample' THEN
        RAISE EXCEPTION 'header_shape single_sample requires no sites_only record interpretation';
    END IF;
    IF sites_only_count > 0 AND sites_only_count < record_interpretations THEN
        RAISE EXCEPTION 'header_shape does not match record interpretations';
    END IF;
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER parser_execution_coverage_at_commit
    AFTER INSERT OR UPDATE ON wes_wgs.parser_execution
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.parser_execution_coverage();

CREATE FUNCTION wes_wgs.interpretation_lifecycle()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    parent_status TEXT;
    extraction_status TEXT;
    record_retention TEXT;
BEGIN
    IF TG_OP = 'UPDATE' THEN
        RAISE EXCEPTION 'an interpretation cannot be updated';
    END IF;
    SELECT execution_status INTO parent_status
    FROM wes_wgs.parser_execution
    WHERE parser_execution_id = CASE WHEN TG_OP = 'DELETE' THEN OLD.parser_execution_id ELSE NEW.parser_execution_id END
    FOR UPDATE;
    IF parent_status IS DISTINCT FROM 'running' THEN
        RAISE EXCEPTION 'interpretations are written only while the execution is running';
    END IF;
    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    SELECT extraction.extraction_status INTO extraction_status
    FROM wes_wgs.source_extraction AS extraction
    JOIN wes_wgs.parser_execution AS execution
      ON execution.source_extraction_id = extraction.source_extraction_id
    WHERE execution.parser_execution_id = NEW.parser_execution_id;
    IF extraction_status IS DISTINCT FROM 'sealed' THEN
        RAISE EXCEPTION 'an interpretation is inserted only after the extraction is sealed';
    END IF;
    IF TG_TABLE_NAME = 'parser_record_interpretation' THEN
        SELECT retention INTO record_retention
        FROM wes_wgs.source_record
        WHERE source_record_id = NEW.source_record_id;
        IF NEW.structural_disposition IS DISTINCT FROM record_retention THEN
            RAISE EXCEPTION 'structural disposition must equal source record retention';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER parser_record_interpretation_lifecycle
    BEFORE INSERT OR UPDATE OR DELETE ON wes_wgs.parser_record_interpretation
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.interpretation_lifecycle();

CREATE TRIGGER parser_allele_interpretation_lifecycle
    BEFORE INSERT OR UPDATE OR DELETE ON wes_wgs.parser_allele_interpretation
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.interpretation_lifecycle();

CREATE FUNCTION wes_wgs.reference_validation_results_follow_status()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    parent_status TEXT;
    validation_id UUID;
BEGIN
    validation_id := CASE WHEN TG_OP = 'DELETE' THEN OLD.reference_validation_id ELSE NEW.reference_validation_id END;
    SELECT execution_status INTO parent_status
    FROM wes_wgs.reference_validation
    WHERE reference_validation_id = validation_id
    FOR UPDATE;
    IF parent_status IS DISTINCT FROM 'running' THEN
        RAISE EXCEPTION 'validation results are written only while the validation is running';
    END IF;
    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER reference_validation_record_status
    BEFORE INSERT OR UPDATE OR DELETE ON wes_wgs.reference_validation_record
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.reference_validation_results_follow_status();

CREATE TRIGGER reference_validation_allele_status
    BEFORE INSERT OR UPDATE OR DELETE ON wes_wgs.reference_validation_allele
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.reference_validation_results_follow_status();

CREATE FUNCTION wes_wgs.reference_validation_coverage()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    extraction_id UUID;
BEGIN
    IF NEW.execution_status IS DISTINCT FROM 'completed' THEN
        RETURN NULL;
    END IF;
    SELECT source_extraction_id INTO extraction_id
    FROM wes_wgs.parser_execution
    WHERE parser_execution_id = NEW.parser_execution_id;
    IF EXISTS (
        SELECT 1
        FROM wes_wgs.source_record AS record
        WHERE record.source_extraction_id = extraction_id
          AND NOT EXISTS (
              SELECT 1
              FROM wes_wgs.reference_validation_record AS result
              WHERE result.reference_validation_id = NEW.reference_validation_id
                AND result.source_record_id = record.source_record_id
          )
    ) OR EXISTS (
        SELECT 1
        FROM wes_wgs.source_allele AS allele
        JOIN wes_wgs.source_record AS record
          ON record.source_record_id = allele.source_record_id
        WHERE record.source_extraction_id = extraction_id
          AND NOT EXISTS (
              SELECT 1
              FROM wes_wgs.reference_validation_allele AS result
              WHERE result.reference_validation_id = NEW.reference_validation_id
                AND result.source_allele_id = allele.source_allele_id
          )
    ) THEN
        RAISE EXCEPTION 'a completed validation covers every record and allele of the extraction';
    END IF;
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER reference_validation_coverage_at_commit
    AFTER INSERT OR UPDATE ON wes_wgs.reference_validation
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.reference_validation_coverage();

CREATE OR REPLACE FUNCTION wes_wgs.normalization_requires_usable_allele()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    declared TEXT;
    execution_status TEXT;
    execution_analysis UUID;
    interpretation_state TEXT;
    interpretation_class TEXT;
    interpretation_reasons TEXT[];
    blocking BOOLEAN;
    validation_status TEXT;
    allele_result TEXT;
    mitochondrial BOOLEAN;
BEGIN
    IF NEW.normalization_status IN ('SUCCEEDED', 'SUPERSEDED') THEN
        SELECT artifact.declared_build
          INTO declared
        FROM wes_wgs.source_allele AS allele
        JOIN wes_wgs.source_record AS record
          ON record.source_record_id = allele.source_record_id
        JOIN wes_wgs.source_artifact AS artifact
          ON artifact.source_artifact_id = record.source_artifact_id
        WHERE allele.source_allele_id = NEW.source_allele_id
        FOR UPDATE OF allele;
        SELECT execution.execution_status, execution.analysis_id
          INTO execution_status, execution_analysis
        FROM wes_wgs.parser_execution AS execution
        WHERE execution.parser_execution_id = NEW.parser_execution_id;
        IF execution_status IS DISTINCT FROM 'completed' OR execution_analysis IS DISTINCT FROM NEW.analysis_id THEN
            RAISE EXCEPTION 'successful normalization cites a completed execution of its analysis';
        END IF;
        IF declared IS NULL THEN
            RAISE EXCEPTION 'successful normalization requires a declared source build';
        END IF;
        IF declared IS DISTINCT FROM NEW.reference_build THEN
            RAISE EXCEPTION 'normalization build must match the declared source build';
        END IF;
        SELECT allele_state, primary_class, allele_reasons
          INTO interpretation_state, interpretation_class, interpretation_reasons
        FROM wes_wgs.parser_allele_interpretation
        WHERE parser_execution_id = NEW.parser_execution_id
          AND source_allele_id = NEW.source_allele_id;
        SELECT interpretation.blocking_svtype
          INTO blocking
        FROM wes_wgs.parser_record_interpretation AS interpretation
        JOIN wes_wgs.source_allele AS allele
          ON allele.source_record_id = interpretation.source_record_id
        WHERE interpretation.parser_execution_id = NEW.parser_execution_id
          AND allele.source_allele_id = NEW.source_allele_id;
        IF interpretation_state IS DISTINCT FROM 'USABLE'
           OR interpretation_class NOT IN ('snv', 'small_indel')
           OR interpretation_reasons IS DISTINCT FROM ARRAY[]::TEXT[]
           OR blocking IS DISTINCT FROM FALSE THEN
            RAISE EXCEPTION 'successful normalization requires an eligible usable interpretation';
        END IF;
        SELECT validation.execution_status, compared_allele.result, record_result.mitochondrial
          INTO validation_status, allele_result, mitochondrial
        FROM wes_wgs.reference_validation AS validation
        JOIN wes_wgs.reference_validation_allele AS compared_allele
          ON compared_allele.reference_validation_id = validation.reference_validation_id
         AND compared_allele.source_allele_id = NEW.source_allele_id
        JOIN wes_wgs.source_allele AS allele
          ON allele.source_allele_id = NEW.source_allele_id
        JOIN wes_wgs.reference_validation_record AS record_result
          ON record_result.reference_validation_id = validation.reference_validation_id
         AND record_result.source_record_id = allele.source_record_id
        WHERE validation.reference_validation_id = NEW.reference_validation_id
          AND validation.parser_execution_id = NEW.parser_execution_id;
        IF validation_status IS DISTINCT FROM 'completed'
           OR allele_result IS DISTINCT FROM 'passed'
           OR mitochondrial IS DISTINCT FROM FALSE THEN
            RAISE EXCEPTION 'successful normalization requires a passed validation of its execution';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

CREATE OR REPLACE FUNCTION wes_wgs.normalization_superseded_from_success()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        IF OLD.normalization_status = 'SUPERSEDED' THEN
            RAISE EXCEPTION 'a SUPERSEDED normalization link cannot be changed or deleted';
        END IF;
        IF OLD.normalization_status = 'SUCCEEDED' THEN
            RAISE EXCEPTION 'a SUCCEEDED normalization link cannot be deleted';
        END IF;
        RETURN OLD;
    END IF;
    IF TG_OP = 'UPDATE' AND OLD.normalization_status = 'SUPERSEDED' THEN
        RAISE EXCEPTION 'a SUPERSEDED normalization link cannot be changed or deleted';
    END IF;
    IF TG_OP = 'UPDATE' AND OLD.normalization_status = 'SUCCEEDED' THEN
        IF NEW.normalization_status IS DISTINCT FROM 'SUPERSEDED'
           OR NEW.normalization_link_id IS DISTINCT FROM OLD.normalization_link_id
           OR NEW.source_allele_id IS DISTINCT FROM OLD.source_allele_id
           OR NEW.normalized_variant_id IS DISTINCT FROM OLD.normalized_variant_id
           OR NEW.reference_build IS DISTINCT FROM OLD.reference_build
           OR NEW.method_name IS DISTINCT FROM OLD.method_name
           OR NEW.method_version IS DISTINCT FROM OLD.method_version
           OR NEW.analysis_id IS DISTINCT FROM OLD.analysis_id
           OR NEW.parser_execution_id IS DISTINCT FROM OLD.parser_execution_id
           OR NEW.reference_validation_id IS DISTINCT FROM OLD.reference_validation_id THEN
            RAISE EXCEPTION 'a SUCCEEDED normalization link can only change status to SUPERSEDED';
        END IF;
    END IF;
    IF NEW.normalization_status = 'SUPERSEDED'
       AND (TG_OP = 'INSERT' OR OLD.normalization_status IS DISTINCT FROM 'SUCCEEDED') THEN
        RAISE EXCEPTION 'SUPERSEDED is permitted only by updating a SUCCEEDED normalization link';
    END IF;
    RETURN NEW;
END;
$$;

CREATE FUNCTION wes_wgs.reject_normalization_request_update()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'normalization request is immutable';
END;
$$;

CREATE TRIGGER normalization_request_immutable
    BEFORE UPDATE OR DELETE ON wes_wgs.normalization_request
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.reject_normalization_request_update();

CREATE FUNCTION wes_wgs.reject_adoption_request_update()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'adoption request is immutable';
END;
$$;

CREATE TRIGGER adoption_request_immutable
    BEFORE UPDATE OR DELETE ON wes_wgs.adoption_request
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.reject_adoption_request_update();

CREATE FUNCTION wes_wgs.reject_evaluation_update()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    execution_status TEXT;
    execution_contract TEXT;
    execution_version TEXT;
    analysis_contract TEXT;
    analysis_version TEXT;
    validation_status TEXT;
BEGIN
    IF TG_OP = 'UPDATE' OR TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'an acceptance evaluation is immutable';
    END IF;
    SELECT execution.execution_status, execution.contract_id, execution.contract_version
      INTO execution_status, execution_contract, execution_version
    FROM wes_wgs.parser_execution AS execution
    WHERE execution.parser_execution_id = NEW.parser_execution_id;
    SELECT contract_id, contract_version
      INTO analysis_contract, analysis_version
    FROM wes_wgs.analysis
    WHERE analysis_id = NEW.analysis_id;
    IF execution_status IS DISTINCT FROM 'completed'
       OR NEW.contract_id IS DISTINCT FROM analysis_contract
       OR NEW.contract_version IS DISTINCT FROM analysis_version
       OR NEW.contract_id IS DISTINCT FROM execution_contract
       OR NEW.contract_version IS DISTINCT FROM execution_version THEN
        RAISE EXCEPTION 'an evaluation cites a completed execution of its analysis contract';
    END IF;
    IF NEW.decision IN ('ACCEPTED', 'ACCEPTED_WITH_WARNINGS') THEN
        SELECT validation.execution_status INTO validation_status
        FROM wes_wgs.reference_validation AS validation
        WHERE validation.reference_validation_id = NEW.reference_validation_id
          AND validation.parser_execution_id = NEW.parser_execution_id;
        IF validation_status IS DISTINCT FROM 'completed' THEN
            RAISE EXCEPTION 'an accepted evaluation cites a completed validation of its execution';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER analysis_acceptance_evaluation_immutable
    BEFORE INSERT OR UPDATE OR DELETE ON wes_wgs.analysis_acceptance_evaluation
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.reject_evaluation_update();

CREATE OR REPLACE FUNCTION wes_wgs.observation_matches_provenance()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    link_allele UUID;
    link_variant UUID;
    link_status TEXT;
    link_analysis UUID;
    link_execution UUID;
    artifact UUID;
    linked_analysis UUID;
BEGIN
    IF TG_OP = 'UPDATE' THEN
        RAISE EXCEPTION 'observation is immutable';
    END IF;
    SELECT source_allele_id, normalized_variant_id, normalization_status, analysis_id, parser_execution_id
      INTO link_allele, link_variant, link_status, link_analysis, link_execution
    FROM wes_wgs.normalization_link
    WHERE normalization_link_id = NEW.normalization_link_id;
    IF link_status IS DISTINCT FROM 'SUCCEEDED'
       OR link_allele IS DISTINCT FROM NEW.source_allele_id
       OR link_variant IS DISTINCT FROM NEW.normalized_variant_id
       OR link_analysis IS DISTINCT FROM NEW.analysis_id
       OR link_execution IS DISTINCT FROM NEW.parser_execution_id THEN
        RAISE EXCEPTION 'observation provenance does not match the normalization link';
    END IF;
    SELECT r.source_artifact_id INTO artifact
    FROM wes_wgs.source_record AS r
    JOIN wes_wgs.source_allele AS a ON a.source_record_id = r.source_record_id
    WHERE a.source_allele_id = NEW.source_allele_id;
    SELECT analysis_id INTO linked_analysis
    FROM wes_wgs.analysis_source
    WHERE source_artifact_id = artifact
      AND analysis_id = NEW.analysis_id
    FOR UPDATE;
    IF linked_analysis IS NULL THEN
        RAISE EXCEPTION 'observation analysis is not linked to the source artifact';
    END IF;
    RETURN NEW;
END;
$$;

CREATE OR REPLACE FUNCTION wes_wgs.observation_provenance_still_holds()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    current_analysis UUID;
    current_allele UUID;
    current_variant UUID;
    current_link UUID;
    current_execution UUID;
    link_allele UUID;
    link_variant UUID;
    link_status TEXT;
    link_analysis UUID;
    link_execution UUID;
    artifact UUID;
    linked_analysis UUID;
BEGIN
    SELECT analysis_id, source_allele_id, normalized_variant_id, normalization_link_id, parser_execution_id
      INTO current_analysis, current_allele, current_variant, current_link, current_execution
    FROM wes_wgs.observation
    WHERE observation_id = NEW.observation_id;
    IF NOT FOUND THEN
        RETURN NULL;
    END IF;
    SELECT source_allele_id, normalized_variant_id, normalization_status, analysis_id, parser_execution_id
      INTO link_allele, link_variant, link_status, link_analysis, link_execution
    FROM wes_wgs.normalization_link
    WHERE normalization_link_id = current_link;
    IF link_status NOT IN ('SUCCEEDED', 'SUPERSEDED')
       OR link_allele IS DISTINCT FROM current_allele
       OR link_variant IS DISTINCT FROM current_variant
       OR link_analysis IS DISTINCT FROM current_analysis
       OR link_execution IS DISTINCT FROM current_execution THEN
        RAISE EXCEPTION 'observation provenance does not match the normalization link';
    END IF;
    SELECT r.source_artifact_id INTO artifact
    FROM wes_wgs.source_record AS r
    JOIN wes_wgs.source_allele AS a ON a.source_record_id = r.source_record_id
    WHERE a.source_allele_id = current_allele;
    SELECT analysis_id INTO linked_analysis
    FROM wes_wgs.analysis_source
    WHERE source_artifact_id = artifact
      AND analysis_id = current_analysis
    FOR UPDATE;
    IF linked_analysis IS NULL THEN
        RAISE EXCEPTION 'observation analysis is not linked to the source artifact';
    END IF;
    RETURN NULL;
END;
$$;

CREATE OR REPLACE FUNCTION wes_wgs.observation_requires_current_success()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    link_id UUID;
    bad INTEGER;
BEGIN
    IF TG_TABLE_NAME = 'observation' THEN
        IF TG_OP = 'DELETE' THEN
            RETURN NULL;
        END IF;
        link_id := NEW.normalization_link_id;
    ELSE
        link_id := COALESCE(NEW.normalization_link_id, OLD.normalization_link_id);
    END IF;
    SELECT COUNT(*) INTO bad
    FROM wes_wgs.observation AS observation
    JOIN wes_wgs.normalization_link AS link
      ON link.normalization_link_id = observation.normalization_link_id
    WHERE observation.normalization_link_id = link_id
      AND (
          link.normalization_status NOT IN ('SUCCEEDED', 'SUPERSEDED')
          OR link.source_allele_id IS DISTINCT FROM observation.source_allele_id
          OR link.normalized_variant_id IS DISTINCT FROM observation.normalized_variant_id
          OR link.analysis_id IS DISTINCT FROM observation.analysis_id
          OR link.parser_execution_id IS DISTINCT FROM observation.parser_execution_id
      );
    IF bad > 0 THEN
        RAISE EXCEPTION 'observation references a normalization link that is not retained provenance';
    END IF;
    RETURN NULL;
END;
$$;

CREATE FUNCTION wes_wgs.reject_observation_delete()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'observation is immutable';
END;
$$;

CREATE TRIGGER observation_immutable_delete
    BEFORE DELETE ON wes_wgs.observation
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.reject_observation_delete();

CREATE OR REPLACE FUNCTION wes_wgs.analysis_source_keeps_observations()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    selected UUID;
    selected_artifact UUID;
BEGIN
    IF TG_OP = 'DELETE'
       OR NEW.analysis_id IS DISTINCT FROM OLD.analysis_id
       OR NEW.source_artifact_id IS DISTINCT FROM OLD.source_artifact_id THEN
        PERFORM 1
        FROM wes_wgs.observation AS observation
        JOIN wes_wgs.source_allele AS allele
          ON allele.source_allele_id = observation.source_allele_id
        JOIN wes_wgs.source_record AS record
          ON record.source_record_id = allele.source_record_id
        WHERE observation.analysis_id = OLD.analysis_id
          AND record.source_artifact_id = OLD.source_artifact_id
        FOR UPDATE OF observation;
        IF FOUND THEN
            RAISE EXCEPTION 'analysis_source cannot be changed or deleted while an observation uses it';
        END IF;
    END IF;
    IF TG_OP <> 'DELETE' THEN
        SELECT selected_source_extraction_id INTO selected
        FROM wes_wgs.analysis
        WHERE analysis_id = NEW.analysis_id;
        IF selected IS NOT NULL THEN
            SELECT source_artifact_id INTO selected_artifact
            FROM wes_wgs.source_extraction
            WHERE source_extraction_id = selected;
            IF selected_artifact IS DISTINCT FROM NEW.source_artifact_id THEN
                RAISE EXCEPTION 'selected extraction artifact does not match analysis_source';
            END IF;
        END IF;
    END IF;
    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    RETURN NEW;
END;
$$;

CREATE FUNCTION wes_wgs.analysis_pointer_statement()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    old_started TIMESTAMPTZ;
    old_sequence BIGINT;
    new_started TIMESTAMPTZ;
    new_sequence BIGINT;
BEGIN
    IF NEW.latest_parser_execution_id IS DISTINCT FROM OLD.latest_parser_execution_id
       AND (
           NEW.current_evaluation_id IS DISTINCT FROM OLD.current_evaluation_id
           OR NEW.file_outcome IS DISTINCT FROM OLD.file_outcome
       ) THEN
        RAISE EXCEPTION 'latest execution pointer does not write the clinical pointer';
    END IF;
    IF (
           NEW.current_evaluation_id IS DISTINCT FROM OLD.current_evaluation_id
           OR NEW.file_outcome IS DISTINCT FROM OLD.file_outcome
       )
       AND NEW.latest_parser_execution_id IS DISTINCT FROM OLD.latest_parser_execution_id THEN
        RAISE EXCEPTION 'clinical pointer does not write the latest execution pointer';
    END IF;
    IF NEW.selected_source_extraction_id IS DISTINCT FROM OLD.selected_source_extraction_id
       AND (
           EXISTS (SELECT 1 FROM wes_wgs.parser_execution WHERE analysis_id = NEW.analysis_id)
           OR EXISTS (SELECT 1 FROM wes_wgs.analysis_acceptance_evaluation WHERE analysis_id = NEW.analysis_id)
           OR EXISTS (SELECT 1 FROM wes_wgs.observation WHERE analysis_id = NEW.analysis_id)
       ) THEN
        RAISE EXCEPTION 'selected extraction is immutable once an execution, evaluation, or observation exists';
    END IF;
    IF OLD.latest_parser_execution_id IS NOT NULL
       AND NEW.latest_parser_execution_id IS DISTINCT FROM OLD.latest_parser_execution_id THEN
        SELECT started_at, execution_sequence INTO old_started, old_sequence
        FROM wes_wgs.parser_execution
        WHERE parser_execution_id = OLD.latest_parser_execution_id;
        SELECT started_at, execution_sequence INTO new_started, new_sequence
        FROM wes_wgs.parser_execution
        WHERE parser_execution_id = NEW.latest_parser_execution_id;
        IF NEW.latest_parser_execution_id IS NULL
           OR (new_started, new_sequence) <= (old_started, old_sequence) THEN
            NEW.latest_parser_execution_id := OLD.latest_parser_execution_id;
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER analysis_pointer_statement_guard
    BEFORE UPDATE ON wes_wgs.analysis
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.analysis_pointer_statement();

CREATE FUNCTION wes_wgs.analysis_pointers_at_commit()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    current_analysis UUID;
    selected UUID;
    latest UUID;
    current_evaluation UUID;
    outcome TEXT;
    extraction_status TEXT;
    extraction_artifact UUID;
    analysis_artifact UUID;
    latest_status TEXT;
    latest_analysis UUID;
    latest_extraction UUID;
    evaluation_analysis UUID;
    evaluation_execution UUID;
    evaluation_decision TEXT;
    evaluation_extraction UUID;
    execution_status TEXT;
    success_count INTEGER;
BEGIN
    SELECT selected_source_extraction_id, latest_parser_execution_id, current_evaluation_id, file_outcome
      INTO selected, latest, current_evaluation, outcome
    FROM wes_wgs.analysis
    WHERE analysis_id = NEW.analysis_id;
    IF selected IS NULL AND latest IS NULL AND current_evaluation IS NULL AND outcome IS NULL THEN
        RETURN NULL;
    END IF;
    SELECT source_artifact_id INTO analysis_artifact
    FROM wes_wgs.analysis_source
    WHERE analysis_id = NEW.analysis_id;
    IF selected IS NOT NULL THEN
        SELECT attempt.extraction_status, attempt.source_artifact_id
          INTO extraction_status, extraction_artifact
        FROM wes_wgs.source_extraction AS attempt
        WHERE attempt.source_extraction_id = selected;
        IF extraction_status IS DISTINCT FROM 'sealed'
           OR extraction_artifact IS DISTINCT FROM analysis_artifact THEN
            RAISE EXCEPTION 'selected extraction must be a sealed attempt of the analysis artifact';
        END IF;
    END IF;
    IF latest IS NOT NULL THEN
        SELECT execution.execution_status, execution.analysis_id, execution.source_extraction_id
          INTO latest_status, latest_analysis, latest_extraction
        FROM wes_wgs.parser_execution AS execution
        WHERE execution.parser_execution_id = latest;
        IF latest_analysis IS DISTINCT FROM NEW.analysis_id
           OR latest_status NOT IN ('completed', 'failed')
           OR latest_extraction IS DISTINCT FROM selected THEN
            RAISE EXCEPTION 'latest execution must be a terminal execution of the selected extraction';
        END IF;
    END IF;
    IF current_evaluation IS NULL THEN
        IF outcome IS NOT NULL THEN
            RAISE EXCEPTION 'file_outcome requires a current evaluation';
        END IF;
        IF EXISTS (
            SELECT 1
            FROM wes_wgs.normalization_link
            WHERE analysis_id = NEW.analysis_id
              AND normalization_status = 'SUCCEEDED'
        ) THEN
            RAISE EXCEPTION 'a current SUCCEEDED link cannot remain when file_outcome is null';
        END IF;
        RETURN NULL;
    END IF;
    SELECT evaluation.analysis_id, evaluation.parser_execution_id, evaluation.decision
      INTO evaluation_analysis, evaluation_execution, evaluation_decision
    FROM wes_wgs.analysis_acceptance_evaluation AS evaluation
    WHERE evaluation.analysis_acceptance_evaluation_id = current_evaluation;
    SELECT execution.execution_status, execution.source_extraction_id
      INTO execution_status, evaluation_extraction
    FROM wes_wgs.parser_execution AS execution
    WHERE execution.parser_execution_id = evaluation_execution;
    IF evaluation_analysis IS DISTINCT FROM NEW.analysis_id
       OR execution_status IS DISTINCT FROM 'completed'
       OR evaluation_extraction IS DISTINCT FROM selected
       OR outcome IS DISTINCT FROM evaluation_decision THEN
        RAISE EXCEPTION 'file_outcome must equal the current evaluation of the selected extraction';
    END IF;
    SELECT count(*) INTO success_count
    FROM wes_wgs.normalization_link
    WHERE analysis_id = NEW.analysis_id
      AND parser_execution_id = evaluation_execution
      AND normalization_status = 'SUCCEEDED';
    IF evaluation_decision = 'ACCEPTED' AND success_count < 1 THEN
        RAISE EXCEPTION 'ACCEPTED requires a SUCCEEDED link of the cited execution';
    END IF;
    IF evaluation_decision = 'BLOCKED' AND success_count <> 0 THEN
        RAISE EXCEPTION 'BLOCKED requires no SUCCEEDED link of the cited execution';
    END IF;
    IF evaluation_decision IN ('REJECTED') AND success_count <> 0 THEN
        RAISE EXCEPTION 'a current SUCCEEDED link cannot remain on REJECTED';
    END IF;
    current_analysis := NEW.analysis_id;
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER analysis_pointers_commit
    AFTER INSERT OR UPDATE ON wes_wgs.analysis
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.analysis_pointers_at_commit();

CREATE FUNCTION wes_wgs.succeeded_link_matches_file_outcome()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    target_analysis UUID;
    outcome TEXT;
    evaluation_execution UUID;
    success_count INTEGER;
BEGIN
    target_analysis := COALESCE(NEW.analysis_id, OLD.analysis_id);
    SELECT file_outcome INTO outcome
    FROM wes_wgs.analysis
    WHERE analysis_id = target_analysis;
    IF (outcome IS NULL OR outcome IN ('BLOCKED', 'REJECTED'))
       AND EXISTS (
            SELECT 1
            FROM wes_wgs.normalization_link
            WHERE analysis_id = target_analysis
              AND normalization_status = 'SUCCEEDED'
       ) THEN
        RAISE EXCEPTION 'a current SUCCEEDED link cannot remain when file_outcome is null, BLOCKED, or REJECTED';
    END IF;
    IF outcome = 'ACCEPTED' THEN
        SELECT parser_execution_id INTO evaluation_execution
        FROM wes_wgs.analysis_acceptance_evaluation
        WHERE analysis_acceptance_evaluation_id = (
            SELECT current_evaluation_id FROM wes_wgs.analysis WHERE analysis_id = target_analysis
        );
        SELECT count(*) INTO success_count
        FROM wes_wgs.normalization_link
        WHERE analysis_id = target_analysis
          AND parser_execution_id = evaluation_execution
          AND normalization_status = 'SUCCEEDED';
        IF success_count < 1 THEN
            RAISE EXCEPTION 'ACCEPTED requires a SUCCEEDED link of the cited execution';
        END IF;
    END IF;
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER normalization_link_matches_file_outcome
    AFTER INSERT OR UPDATE OR DELETE ON wes_wgs.normalization_link
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.succeeded_link_matches_file_outcome();
