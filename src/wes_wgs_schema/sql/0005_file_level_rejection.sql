-- Durable file-level rejection provenance.
-- Migrations 0001, 0002, 0003, and 0004 are unchanged.
-- derivation is the writer's stored classification. The database does not
-- prove that content came from byte inspection or that suffix came from a name.

CREATE TABLE wes_wgs.file_level_rejection (
    file_level_rejection_id  UUID PRIMARY KEY,
    source_artifact_id       UUID NOT NULL REFERENCES wes_wgs.source_artifact (source_artifact_id),
    extraction_profile_id    UUID NOT NULL REFERENCES wes_wgs.extraction_profile (extraction_profile_id),
    rejection_code           TEXT NOT NULL,
    derivation               TEXT NOT NULL,
    suffix_class             TEXT NOT NULL,
    CHECK (wes_wgs.finding_codes_are_catalog(ARRAY[rejection_code])),
    CHECK (rejection_code IN ('VCF_NOT_VCF', 'VCF_HEADER_COLUMNS', 'VCF_NO_DATA_RECORDS')),
    CHECK (derivation IN ('content', 'suffix')),
    CHECK (
        (
            derivation = 'content'
            AND suffix_class = ''
            AND rejection_code IN ('VCF_NOT_VCF', 'VCF_HEADER_COLUMNS', 'VCF_NO_DATA_RECORDS')
        )
        OR (
            derivation = 'suffix'
            AND rejection_code = 'VCF_NOT_VCF'
            AND suffix_class IN ('bam', 'cram', 'fastq', 'fq', 'fasta', 'fa', 'sam')
        )
    ),
    CONSTRAINT file_level_rejection_identity_key
        UNIQUE (source_artifact_id, extraction_profile_id, derivation, suffix_class)
);

COMMENT ON TABLE wes_wgs.file_level_rejection IS
    'Immutable file-level rejection for one artifact and extraction profile. The checksum stays on source_artifact. No filename is stored.';

COMMENT ON COLUMN wes_wgs.file_level_rejection.derivation IS
    'Stored writer classification: content with an empty suffix_class, or suffix with a normalized suffix class. This column is not proof of how the writer classified the file.';

COMMENT ON COLUMN wes_wgs.file_level_rejection.suffix_class IS
    'Empty string when derivation is content. A suffix class when derivation is suffix. Never NULL.';

CREATE FUNCTION wes_wgs.reject_file_level_rejection_update()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'a file-level rejection is immutable';
END;
$$;

CREATE TRIGGER file_level_rejection_immutable
    BEFORE UPDATE OR DELETE ON wes_wgs.file_level_rejection
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.reject_file_level_rejection_update();

CREATE FUNCTION wes_wgs.file_level_rejection_matches_extraction()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    sealed_id UUID;
    record_count INTEGER;
BEGIN
    PERFORM 1
    FROM wes_wgs.source_artifact
    WHERE source_artifact_id = NEW.source_artifact_id
    FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'file-level rejection does not match the sealed extraction';
    END IF;
    IF NEW.derivation = 'suffix' THEN
        RETURN NEW;
    END IF;
    SELECT extraction.source_extraction_id INTO sealed_id
    FROM wes_wgs.source_extraction AS extraction
    WHERE extraction.source_artifact_id = NEW.source_artifact_id
      AND extraction.extraction_profile_id = NEW.extraction_profile_id
      AND extraction.extraction_status = 'sealed';
    IF NEW.rejection_code IN ('VCF_NOT_VCF', 'VCF_HEADER_COLUMNS') THEN
        IF sealed_id IS NOT NULL THEN
            RAISE EXCEPTION 'file-level rejection does not match the sealed extraction';
        END IF;
        RETURN NEW;
    END IF;
    IF NEW.rejection_code = 'VCF_NO_DATA_RECORDS' THEN
        IF sealed_id IS NULL THEN
            RAISE EXCEPTION 'file-level rejection does not match the sealed extraction';
        END IF;
        SELECT count(*) INTO record_count
        FROM wes_wgs.source_record
        WHERE source_extraction_id = sealed_id;
        IF record_count <> 0 THEN
            RAISE EXCEPTION 'file-level rejection does not match the sealed extraction';
        END IF;
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'file-level rejection does not match the sealed extraction';
END;
$$;

CREATE TRIGGER file_level_rejection_matches_extraction
    BEFORE INSERT ON wes_wgs.file_level_rejection
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.file_level_rejection_matches_extraction();

-- PostgreSQL locks the source_extraction row before this BEFORE ROW trigger.
-- publish_extraction locks source_artifact and only then the extraction.
-- Locking the artifact here would invert that order and deadlock an
-- extraction UPDATE against publication. This trigger therefore does not
-- lock source_artifact. The rejection INSERT trigger locks the artifact
-- first and does not lock the extraction. The deferred trigger below
-- repeats this read at commit.
CREATE FUNCTION wes_wgs.source_extraction_sealed_respects_early_rejection()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF TG_OP <> 'UPDATE'
       OR OLD.extraction_status IS DISTINCT FROM 'running'
       OR NEW.extraction_status IS DISTINCT FROM 'sealed' THEN
        RETURN NEW;
    END IF;
    IF EXISTS (
        SELECT 1
        FROM wes_wgs.file_level_rejection AS rejection
        WHERE rejection.source_artifact_id = NEW.source_artifact_id
          AND rejection.extraction_profile_id = NEW.extraction_profile_id
          AND rejection.derivation = 'content'
          AND rejection.rejection_code IN ('VCF_NOT_VCF', 'VCF_HEADER_COLUMNS')
    ) THEN
        RAISE EXCEPTION 'a sealed extraction contradicts an early file-level rejection';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER source_extraction_sealed_respects_early_rejection
    BEFORE UPDATE ON wes_wgs.source_extraction
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.source_extraction_sealed_respects_early_rejection();

CREATE FUNCTION wes_wgs.source_extraction_sealed_rejection_at_commit()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF OLD.extraction_status IS DISTINCT FROM 'running'
       OR NEW.extraction_status IS DISTINCT FROM 'sealed' THEN
        RETURN NULL;
    END IF;
    IF EXISTS (
        SELECT 1
        FROM wes_wgs.file_level_rejection AS rejection
        WHERE rejection.source_artifact_id = NEW.source_artifact_id
          AND rejection.extraction_profile_id = NEW.extraction_profile_id
          AND rejection.derivation = 'content'
          AND rejection.rejection_code IN ('VCF_NOT_VCF', 'VCF_HEADER_COLUMNS')
    ) THEN
        RAISE EXCEPTION 'a sealed extraction contradicts an early file-level rejection';
    END IF;
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER source_extraction_sealed_rejection_at_commit
    AFTER UPDATE ON wes_wgs.source_extraction
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.source_extraction_sealed_rejection_at_commit();

CREATE FUNCTION wes_wgs.file_level_rejection_sealed_at_commit()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.derivation IS DISTINCT FROM 'content'
       OR NEW.rejection_code NOT IN ('VCF_NOT_VCF', 'VCF_HEADER_COLUMNS') THEN
        RETURN NULL;
    END IF;
    IF EXISTS (
        SELECT 1
        FROM wes_wgs.source_extraction AS extraction
        WHERE extraction.source_artifact_id = NEW.source_artifact_id
          AND extraction.extraction_profile_id = NEW.extraction_profile_id
          AND extraction.extraction_status = 'sealed'
    ) THEN
        RAISE EXCEPTION 'file-level rejection does not match the sealed extraction';
    END IF;
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER file_level_rejection_sealed_at_commit
    AFTER INSERT ON wes_wgs.file_level_rejection
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.file_level_rejection_sealed_at_commit();

ALTER TABLE wes_wgs.analysis_acceptance_evaluation
    ALTER COLUMN parser_execution_id DROP NOT NULL,
    ADD COLUMN file_level_rejection_id UUID
        REFERENCES wes_wgs.file_level_rejection (file_level_rejection_id),
    ADD CONSTRAINT analysis_acceptance_evaluation_artifact_source_fkey
        FOREIGN KEY (analysis_id, source_artifact_id)
        REFERENCES wes_wgs.analysis_source (analysis_id, source_artifact_id),
    ADD CONSTRAINT analysis_acceptance_evaluation_provenance_present
        CHECK (parser_execution_id IS NOT NULL OR file_level_rejection_id IS NOT NULL),
    ADD CONSTRAINT analysis_acceptance_evaluation_rejection_only_rejected
        CHECK (
            parser_execution_id IS NOT NULL
            OR (decision = 'REJECTED' AND reference_validation_id IS NULL)
        ),
    ADD CONSTRAINT analysis_acceptance_evaluation_validation_requires_execution
        CHECK (reference_validation_id IS NULL OR parser_execution_id IS NOT NULL);

CREATE OR REPLACE FUNCTION wes_wgs.reject_evaluation_update()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    execution_status TEXT;
    execution_contract TEXT;
    execution_version TEXT;
    execution_shape TEXT;
    execution_build TEXT;
    execution_artifact UUID;
    execution_extraction UUID;
    analysis_contract TEXT;
    analysis_version TEXT;
    validation_status TEXT;
    rejection_code TEXT;
    rejection_derivation TEXT;
    rejection_artifact UUID;
    rejection_profile UUID;
    extraction_profile UUID;
BEGIN
    IF TG_OP = 'UPDATE' OR TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'an acceptance evaluation is immutable';
    END IF;
    SELECT contract_id, contract_version
      INTO analysis_contract, analysis_version
    FROM wes_wgs.analysis
    WHERE analysis_id = NEW.analysis_id;
    IF NEW.contract_id IS DISTINCT FROM analysis_contract
       OR NEW.contract_version IS DISTINCT FROM analysis_version THEN
        RAISE EXCEPTION 'an evaluation cites a completed execution of its analysis contract';
    END IF;
    IF NEW.parser_execution_id IS NULL THEN
        IF NEW.file_level_rejection_id IS NULL
           OR NEW.decision IS DISTINCT FROM 'REJECTED'
           OR NEW.reference_validation_id IS NOT NULL THEN
            RAISE EXCEPTION 'file-level rejection provenance does not match the evaluation';
        END IF;
        SELECT rejection.rejection_code, rejection.derivation, rejection.source_artifact_id
          INTO rejection_code, rejection_derivation, rejection_artifact
        FROM wes_wgs.file_level_rejection AS rejection
        WHERE rejection.file_level_rejection_id = NEW.file_level_rejection_id;
        IF rejection_code IS NULL
           OR rejection_artifact IS DISTINCT FROM NEW.source_artifact_id
           OR rejection_code NOT IN ('VCF_NOT_VCF', 'VCF_HEADER_COLUMNS')
           OR rejection_derivation NOT IN ('content', 'suffix')
           OR (rejection_derivation = 'suffix' AND rejection_code IS DISTINCT FROM 'VCF_NOT_VCF') THEN
            RAISE EXCEPTION 'file-level rejection provenance does not match the evaluation';
        END IF;
        RETURN NEW;
    END IF;
    SELECT execution.execution_status, execution.contract_id, execution.contract_version,
           execution.header_shape, execution.build_result, execution.source_artifact_id,
           execution.source_extraction_id
      INTO execution_status, execution_contract, execution_version,
           execution_shape, execution_build, execution_artifact, execution_extraction
    FROM wes_wgs.parser_execution AS execution
    WHERE execution.parser_execution_id = NEW.parser_execution_id;
    IF execution_status IS DISTINCT FROM 'completed'
       OR NEW.contract_id IS DISTINCT FROM execution_contract
       OR NEW.contract_version IS DISTINCT FROM execution_version THEN
        RAISE EXCEPTION 'an evaluation cites a completed execution of its analysis contract';
    END IF;
    IF NEW.file_level_rejection_id IS NULL THEN
        IF execution_shape = 'not_mvp' THEN
            RAISE EXCEPTION 'the execution does not store the file-level rejection code';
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
    END IF;
    SELECT rejection.rejection_code, rejection.derivation,
           rejection.source_artifact_id, rejection.extraction_profile_id
      INTO rejection_code, rejection_derivation, rejection_artifact, rejection_profile
    FROM wes_wgs.file_level_rejection AS rejection
    WHERE rejection.file_level_rejection_id = NEW.file_level_rejection_id;
    SELECT extraction.extraction_profile_id INTO extraction_profile
    FROM wes_wgs.source_extraction AS extraction
    WHERE extraction.source_extraction_id = execution_extraction;
    IF NEW.decision IS DISTINCT FROM 'REJECTED'
       OR rejection_code IS DISTINCT FROM 'VCF_NO_DATA_RECORDS'
       OR rejection_derivation IS DISTINCT FROM 'content'
       OR execution_shape IS DISTINCT FROM 'not_mvp'
       OR execution_build IS DISTINCT FROM 'not_applicable'
       OR rejection_artifact IS DISTINCT FROM NEW.source_artifact_id
       OR rejection_artifact IS DISTINCT FROM execution_artifact
       OR extraction_profile IS DISTINCT FROM rejection_profile THEN
        RAISE EXCEPTION 'file-level rejection provenance does not match the evaluation';
    END IF;
    RETURN NEW;
END;
$$;

CREATE FUNCTION wes_wgs.acceptance_finding_matches_file_rejection()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    rejection_id UUID;
    rejection_code TEXT;
    existing INTEGER;
BEGIN
    SELECT evaluation.file_level_rejection_id INTO rejection_id
    FROM wes_wgs.analysis_acceptance_evaluation AS evaluation
    WHERE evaluation.analysis_acceptance_evaluation_id = NEW.analysis_acceptance_evaluation_id
    FOR UPDATE;
    IF NOT FOUND OR rejection_id IS NULL THEN
        RETURN NEW;
    END IF;
    SELECT rejection.rejection_code INTO rejection_code
    FROM wes_wgs.file_level_rejection AS rejection
    WHERE rejection.file_level_rejection_id = rejection_id;
    SELECT count(*) INTO existing
    FROM wes_wgs.analysis_acceptance_finding AS finding
    WHERE finding.analysis_acceptance_evaluation_id = NEW.analysis_acceptance_evaluation_id;
    IF NEW.finding_code IS DISTINCT FROM rejection_code OR existing <> 0 THEN
        RAISE EXCEPTION 'acceptance finding does not match the file-level rejection';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER acceptance_finding_matches_file_rejection
    BEFORE INSERT ON wes_wgs.analysis_acceptance_finding
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.acceptance_finding_matches_file_rejection();

CREATE FUNCTION wes_wgs.evaluation_has_one_rejection_finding()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    matching INTEGER;
BEGIN
    IF NEW.file_level_rejection_id IS NULL THEN
        RETURN NULL;
    END IF;
    SELECT count(*) INTO matching
    FROM wes_wgs.analysis_acceptance_finding AS finding
    JOIN wes_wgs.file_level_rejection AS rejection
      ON rejection.file_level_rejection_id = NEW.file_level_rejection_id
    WHERE finding.analysis_acceptance_evaluation_id = NEW.analysis_acceptance_evaluation_id
      AND finding.finding_code = rejection.rejection_code;
    IF matching IS DISTINCT FROM 1 THEN
        RAISE EXCEPTION 'a rejection evaluation cites one matching finding';
    END IF;
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER evaluation_has_one_rejection_finding
    AFTER INSERT ON wes_wgs.analysis_acceptance_evaluation
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.evaluation_has_one_rejection_finding();
