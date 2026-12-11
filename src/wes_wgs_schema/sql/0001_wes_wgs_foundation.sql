-- WES/WGS analysis store. Forward-only.
-- This schema is not part of the knowledge base. It stores no VCF payload
-- and no patient-identifying columns.

CREATE SCHEMA IF NOT EXISTS wes_wgs;

CREATE TABLE wes_wgs.subject (
    subject_id  UUID PRIMARY KEY,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

COMMENT ON TABLE wes_wgs.subject IS
    'Internal subject reference. No name, date of birth, or medical-record number.';

CREATE TABLE wes_wgs.analysis (
    analysis_id          UUID PRIMARY KEY,
    subject_id           UUID NOT NULL REFERENCES wes_wgs.subject (subject_id),
    contract_id          TEXT NOT NULL DEFAULT 'genomiq-wes-wgs-vcf-input',
    contract_version     TEXT NOT NULL CHECK (length(contract_version) > 0),
    germline_assertion   TEXT NOT NULL CHECK (germline_assertion IN ('true', 'false', 'absent')),
    file_outcome         TEXT CHECK (
        file_outcome IS NULL
        OR file_outcome IN ('REJECTED', 'BLOCKED', 'ACCEPTED', 'ACCEPTED_WITH_WARNINGS')
    ),
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now()
);

COMMENT ON COLUMN wes_wgs.analysis.germline_assertion IS
    'External assertion. It is not read from the VCF.';
COMMENT ON COLUMN wes_wgs.analysis.file_outcome IS
    'TIM-53 file outcome. It is not a genotype and not a clinical result.';

CREATE INDEX wes_wgs_analysis_subject_idx ON wes_wgs.analysis (subject_id);

CREATE TABLE wes_wgs.source_artifact (
    source_artifact_id         UUID PRIMARY KEY,
    content_sha256             CHAR(64) NOT NULL UNIQUE
        CHECK (content_sha256 ~ '^[0-9a-f]{64}$'),
    byte_size                  BIGINT NOT NULL CHECK (byte_size >= 0),
    vcf_version                TEXT CHECK (
        vcf_version IS NULL OR vcf_version IN ('4.2', '4.3', '4.4', '4.5')
    ),
    declared_build             TEXT CHECK (
        declared_build IS NULL OR declared_build IN ('GRCh37', 'GRCh38')
    ),
    ingestion_profile_version  TEXT NOT NULL CHECK (length(ingestion_profile_version) > 0),
    imported_at                TIMESTAMPTZ NOT NULL DEFAULT now()
);

COMMENT ON TABLE wes_wgs.source_artifact IS
    'Immutable source identity. The checksum and size are the artifact. File bytes are not stored.';

CREATE TABLE wes_wgs.analysis_source (
    analysis_id          UUID PRIMARY KEY REFERENCES wes_wgs.analysis (analysis_id),
    source_artifact_id   UUID NOT NULL REFERENCES wes_wgs.source_artifact (source_artifact_id),
    original_filename    TEXT,
    linked_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX wes_wgs_analysis_source_artifact_idx
    ON wes_wgs.analysis_source (source_artifact_id);

CREATE TABLE wes_wgs.source_record (
    source_record_id    UUID PRIMARY KEY,
    source_artifact_id  UUID NOT NULL REFERENCES wes_wgs.source_artifact (source_artifact_id),
    line_number         INTEGER NOT NULL CHECK (line_number > 0),
    retention           TEXT NOT NULL CHECK (retention IN ('parsed', 'unparsed')),
    chrom               TEXT,
    pos_text            TEXT,
    id_text             TEXT,
    ref_text            TEXT,
    alt_text            TEXT,
    qual_text           TEXT,
    filter_text         TEXT,
    info_text           TEXT,
    format_text         TEXT,
    sample_text         TEXT,
    retained_line       TEXT NOT NULL,
    record_state        TEXT NOT NULL CHECK (record_state IN (
        'MISSING', 'UNKNOWN', 'NOT_ASSESSED', 'UNSUPPORTED', 'INVALID', 'USABLE'
    )),
    gt_key_disposition  TEXT NOT NULL CHECK (gt_key_disposition IN (
        'absent', 'single', 'duplicated', 'sites_only'
    )),
    genotype_state      TEXT NOT NULL CHECK (genotype_state IN (
        'MISSING', 'INVALID', 'NOT_ASSESSED', 'PRESENT'
    )),
    genotype_text       TEXT,
    UNIQUE (source_artifact_id, line_number),
    CHECK (
        retention <> 'unparsed'
        OR (
            chrom IS NULL AND pos_text IS NULL AND id_text IS NULL
            AND ref_text IS NULL AND alt_text IS NULL
            AND qual_text IS NULL AND filter_text IS NULL AND info_text IS NULL
            AND format_text IS NULL AND sample_text IS NULL
        )
    ),
    CHECK (
        gt_key_disposition <> 'duplicated'
        OR (genotype_state = 'INVALID' AND genotype_text IS NULL)
    ),
    CHECK (
        gt_key_disposition <> 'sites_only'
        OR (
            genotype_state = 'NOT_ASSESSED'
            AND genotype_text IS NULL
            AND format_text IS NULL
            AND sample_text IS NULL
        )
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

COMMENT ON COLUMN wes_wgs.source_record.pos_text IS
    'Original POS text. An empty or non-integer value stays text and is not stored as zero.';
COMMENT ON COLUMN wes_wgs.source_record.genotype_text IS
    'Original text of the one assigned GT subfield. A duplicated GT key stores no text.';
COMMENT ON COLUMN wes_wgs.source_record.record_state IS
    'Processing state. It can change after alleles exist. The retained line and its parsed columns cannot.';

CREATE INDEX wes_wgs_source_record_artifact_idx
    ON wes_wgs.source_record (source_artifact_id);

CREATE TABLE wes_wgs.source_allele (
    source_allele_id  UUID PRIMARY KEY,
    source_record_id  UUID NOT NULL REFERENCES wes_wgs.source_record (source_record_id),
    alt_index         INTEGER NOT NULL CHECK (alt_index >= 1),
    alt_token         TEXT NOT NULL
        CONSTRAINT source_allele_alt_token_present
        CHECK (length(alt_token) > 0 AND alt_token <> '.'),
    allele_state      TEXT NOT NULL CHECK (allele_state IN (
        'USABLE', 'UNSUPPORTED', 'INVALID', 'NOT_ASSESSED'
    )),
    UNIQUE (source_record_id, alt_index)
);

COMMENT ON COLUMN wes_wgs.source_allele.alt_token IS
    'One ALT token. Empty text and the token . are rejected. A symbolic token such as <DEL> is stored as given; allele_state is not inferred from the token.';
COMMENT ON COLUMN wes_wgs.source_allele.allele_state IS
    'Allele state. It is independent of sibling alleles, genotype state, and clinical interpretation. Successful normalization history keeps the state USABLE.';

CREATE TABLE wes_wgs.normalized_variant (
    normalized_variant_id  UUID PRIMARY KEY,
    reference_build        TEXT NOT NULL CHECK (reference_build IN ('GRCh37', 'GRCh38')),
    contig                 TEXT NOT NULL CHECK (length(contig) > 0),
    position               BIGINT NOT NULL CHECK (position >= 1),
    ref_allele             TEXT NOT NULL CHECK (ref_allele ~ '^[ACGTN]+$'),
    alt_allele             TEXT NOT NULL CHECK (alt_allele ~ '^[ACGTN]+$'),
    UNIQUE (reference_build, contig, position, ref_allele, alt_allele),
    UNIQUE (normalized_variant_id, reference_build)
);

COMMENT ON TABLE wes_wgs.normalized_variant IS
    'Build-aware allele identity. Every update is rejected. A delete is possible only while no link or observation references the row.';

CREATE TABLE wes_wgs.normalization_link (
    normalization_link_id   UUID PRIMARY KEY,
    source_allele_id        UUID NOT NULL REFERENCES wes_wgs.source_allele (source_allele_id),
    normalized_variant_id   UUID,
    reference_build         TEXT CHECK (
        reference_build IS NULL OR reference_build IN ('GRCh37', 'GRCh38')
    ),
    method_name             TEXT NOT NULL CHECK (length(method_name) > 0),
    method_version          TEXT NOT NULL CHECK (length(method_version) > 0),
    normalization_status    TEXT NOT NULL CHECK (normalization_status IN (
        'NOT_ASSESSED', 'SUCCEEDED', 'SUPERSEDED', 'FAILED', 'BLOCKED'
    )),
    UNIQUE (source_allele_id, method_name, method_version),
    CHECK (
        (
            normalization_status IN ('SUCCEEDED', 'SUPERSEDED')
            AND normalized_variant_id IS NOT NULL
            AND reference_build IS NOT NULL
        )
        OR (
            normalization_status IN ('NOT_ASSESSED', 'FAILED', 'BLOCKED')
            AND normalized_variant_id IS NULL
            AND reference_build IS NULL
        )
    ),
    FOREIGN KEY (normalized_variant_id, reference_build)
        REFERENCES wes_wgs.normalized_variant (normalized_variant_id, reference_build)
);

COMMENT ON COLUMN wes_wgs.normalization_link.normalization_status IS
    'NOT_ASSESSED, FAILED, and BLOCKED are attempts with no variant and may be deleted. SUCCEEDED is the one current success: it cannot be deleted, and it can change only to SUPERSEDED, with every other column unchanged. SUPERSEDED is a retained former success: the row cannot be updated or deleted.';

CREATE UNIQUE INDEX wes_wgs_normalization_one_current_success_idx
    ON wes_wgs.normalization_link (source_allele_id)
    WHERE normalization_status = 'SUCCEEDED';

CREATE TABLE wes_wgs.observation (
    observation_id          UUID PRIMARY KEY,
    analysis_id             UUID NOT NULL REFERENCES wes_wgs.analysis (analysis_id),
    source_allele_id        UUID NOT NULL REFERENCES wes_wgs.source_allele (source_allele_id),
    normalized_variant_id   UUID NOT NULL REFERENCES wes_wgs.normalized_variant (normalized_variant_id),
    normalization_link_id   UUID NOT NULL REFERENCES wes_wgs.normalization_link (normalization_link_id),
    UNIQUE (analysis_id, source_allele_id)
);

COMMENT ON TABLE wes_wgs.observation IS
    'One analysis observing one source allele. The same normalized variant may have many observations.';

CREATE INDEX wes_wgs_observation_variant_idx
    ON wes_wgs.observation (normalized_variant_id);
CREATE INDEX wes_wgs_observation_analysis_idx
    ON wes_wgs.observation (analysis_id);

CREATE FUNCTION wes_wgs.reject_source_artifact_update()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'source_artifact is immutable';
END;
$$;

CREATE TRIGGER source_artifact_immutable
    BEFORE UPDATE ON wes_wgs.source_artifact
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.reject_source_artifact_update();

CREATE FUNCTION wes_wgs.reject_normalized_variant_update()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'normalized_variant is immutable';
END;
$$;

CREATE TRIGGER normalized_variant_immutable
    BEFORE UPDATE ON wes_wgs.normalized_variant
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.reject_normalized_variant_update();

-- Read Committed checks lock a parent before its child:
-- source_record, then source_allele, then normalization_link;
-- analysis_source, then observation.
-- An allele update already holds source_allele before it can lock a new
-- parent record. A transaction that already holds that destination record and
-- then locks the same allele forms the opposite order. PostgreSQL aborts one
-- of those transactions with SQLSTATE 40P01. The aborted transaction writes
-- nothing and can be retried. A state-only allele update does not lock the
-- record. A single record update does not lock an allele that is not yet its
-- child. A deferred constraint trigger repeats each check at commit so a row
-- committed after the statement snapshot is still rejected.

CREATE FUNCTION wes_wgs.source_allele_requires_parsed_record()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    parent_retention TEXT;
BEGIN
    -- Lock the parent before the new allele row. A record update locks the
    -- record and then its alleles, so these two operations share that order.
    -- A state-only allele update already holds the allele row; it does not
    -- lock the record again.
    IF TG_OP = 'INSERT' OR NEW.source_record_id IS DISTINCT FROM OLD.source_record_id THEN
        SELECT retention INTO parent_retention
        FROM wes_wgs.source_record
        WHERE source_record_id = NEW.source_record_id
        FOR UPDATE;
    ELSE
        SELECT retention INTO parent_retention
        FROM wes_wgs.source_record
        WHERE source_record_id = NEW.source_record_id;
    END IF;
    IF parent_retention IS DISTINCT FROM 'parsed' THEN
        RAISE EXCEPTION 'unparsed source record cannot own an allele';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER source_allele_parsed_record
    BEFORE INSERT OR UPDATE ON wes_wgs.source_allele
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.source_allele_requires_parsed_record();

CREATE FUNCTION wes_wgs.source_record_unparsed_has_no_alleles()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    child_count INTEGER;
BEGIN
    -- Children reference the id this row had when they were inserted.
    -- Counting NEW.source_record_id misses them when the primary key changes.
    -- A new allele committed after this statement started is invisible here.
    -- The deferred constraint trigger reads it again at commit.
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
        OR NEW.genotype_text IS DISTINCT FROM OLD.genotype_text
    ) THEN
        RAISE EXCEPTION 'a source record with alleles cannot change its retained content';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER source_record_unparsed_without_alleles
    BEFORE UPDATE ON wes_wgs.source_record
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.source_record_unparsed_has_no_alleles();

CREATE CONSTRAINT TRIGGER source_record_children_at_commit
    AFTER UPDATE ON wes_wgs.source_record
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.source_record_unparsed_has_no_alleles();

CREATE FUNCTION wes_wgs.source_allele_with_success_stays_usable()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    PERFORM 1
    FROM wes_wgs.normalization_link
    WHERE source_allele_id = OLD.source_allele_id
      AND normalization_status IN ('SUCCEEDED', 'SUPERSEDED')
    FOR UPDATE;
    IF FOUND THEN
        IF NEW.source_record_id IS DISTINCT FROM OLD.source_record_id
           OR NEW.alt_index IS DISTINCT FROM OLD.alt_index
           OR NEW.alt_token IS DISTINCT FROM OLD.alt_token THEN
            RAISE EXCEPTION 'a source allele with successful normalization history cannot change its identity';
        END IF;
        IF NEW.allele_state IS DISTINCT FROM 'USABLE' THEN
            RAISE EXCEPTION 'a source allele with successful normalization history must remain USABLE';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER source_allele_success_stays_usable
    BEFORE UPDATE ON wes_wgs.source_allele
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.source_allele_with_success_stays_usable();

CREATE CONSTRAINT TRIGGER source_allele_success_at_commit
    AFTER UPDATE ON wes_wgs.source_allele
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.source_allele_with_success_stays_usable();

CREATE CONSTRAINT TRIGGER source_allele_parent_at_commit
    AFTER INSERT OR UPDATE ON wes_wgs.source_allele
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.source_allele_requires_parsed_record();

CREATE FUNCTION wes_wgs.normalization_requires_usable_allele()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    parent_state TEXT;
    declared TEXT;
BEGIN
    IF NEW.normalization_status IN ('SUCCEEDED', 'SUPERSEDED') THEN
        SELECT allele.allele_state, artifact.declared_build
          INTO parent_state, declared
        FROM wes_wgs.source_allele AS allele
        JOIN wes_wgs.source_record AS record
          ON record.source_record_id = allele.source_record_id
        JOIN wes_wgs.source_artifact AS artifact
          ON artifact.source_artifact_id = record.source_artifact_id
        WHERE allele.source_allele_id = NEW.source_allele_id
        FOR UPDATE OF allele;
        IF parent_state IS DISTINCT FROM 'USABLE' THEN
            RAISE EXCEPTION 'only a usable source allele can be normalized';
        END IF;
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

CREATE TRIGGER normalization_usable_allele
    BEFORE INSERT OR UPDATE ON wes_wgs.normalization_link
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.normalization_requires_usable_allele();

CREATE CONSTRAINT TRIGGER normalization_parent_at_commit
    AFTER INSERT OR UPDATE ON wes_wgs.normalization_link
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.normalization_requires_usable_allele();

CREATE FUNCTION wes_wgs.normalization_superseded_from_success()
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
           OR NEW.method_version IS DISTINCT FROM OLD.method_version THEN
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

CREATE TRIGGER normalization_link_supersede_transition
    BEFORE INSERT OR UPDATE OR DELETE ON wes_wgs.normalization_link
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.normalization_superseded_from_success();

CREATE FUNCTION wes_wgs.observation_matches_provenance()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    link_allele UUID;
    link_variant UUID;
    link_status TEXT;
    artifact UUID;
    linked_analysis UUID;
BEGIN
    SELECT source_allele_id, normalized_variant_id, normalization_status
      INTO link_allele, link_variant, link_status
    FROM wes_wgs.normalization_link
    WHERE normalization_link_id = NEW.normalization_link_id;
    IF link_status IS DISTINCT FROM 'SUCCEEDED'
       OR link_allele IS DISTINCT FROM NEW.source_allele_id
       OR link_variant IS DISTINCT FROM NEW.normalized_variant_id THEN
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

CREATE TRIGGER observation_provenance
    BEFORE INSERT OR UPDATE ON wes_wgs.observation
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.observation_matches_provenance();

CREATE FUNCTION wes_wgs.observation_provenance_still_holds()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    current_analysis UUID;
    current_allele UUID;
    current_variant UUID;
    current_link UUID;
    link_allele UUID;
    link_variant UUID;
    link_status TEXT;
    artifact UUID;
    linked_analysis UUID;
BEGIN
    -- NEW is the row from the original statement. A later statement in this
    -- transaction may retarget or delete the observation before commit.
    SELECT analysis_id, source_allele_id, normalized_variant_id, normalization_link_id
      INTO current_analysis, current_allele, current_variant, current_link
    FROM wes_wgs.observation
    WHERE observation_id = NEW.observation_id;
    IF NOT FOUND THEN
        RETURN NULL;
    END IF;
    SELECT source_allele_id, normalized_variant_id, normalization_status
      INTO link_allele, link_variant, link_status
    FROM wes_wgs.normalization_link
    WHERE normalization_link_id = current_link;
    IF link_status IS DISTINCT FROM 'SUCCEEDED'
       OR link_allele IS DISTINCT FROM current_allele
       OR link_variant IS DISTINCT FROM current_variant THEN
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

CREATE CONSTRAINT TRIGGER observation_provenance_at_commit
    AFTER INSERT OR UPDATE ON wes_wgs.observation
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.observation_provenance_still_holds();

CREATE FUNCTION wes_wgs.analysis_source_keeps_observations()
RETURNS trigger
LANGUAGE plpgsql
AS $$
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
    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER analysis_source_observation_provenance
    BEFORE UPDATE OR DELETE ON wes_wgs.analysis_source
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.analysis_source_keeps_observations();

CREATE CONSTRAINT TRIGGER analysis_source_observation_at_commit
    AFTER UPDATE OR DELETE ON wes_wgs.analysis_source
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.analysis_source_keeps_observations();

CREATE FUNCTION wes_wgs.assert_variant_provenance(target UUID)
RETURNS void
LANGUAGE plpgsql
AS $$
DECLARE
    qualifying INTEGER;
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM wes_wgs.normalized_variant
        WHERE normalized_variant_id = target
    ) THEN
        RETURN;
    END IF;
    SELECT COUNT(*) INTO qualifying
    FROM wes_wgs.normalization_link
    WHERE normalized_variant_id = target
      AND normalization_status IN ('SUCCEEDED', 'SUPERSEDED');
    IF qualifying < 1 THEN
        RAISE EXCEPTION 'normalized variant has no successful provenance';
    END IF;
END;
$$;

CREATE FUNCTION wes_wgs.variant_provenance_from_variant()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    PERFORM wes_wgs.assert_variant_provenance(NEW.normalized_variant_id);
    RETURN NULL;
END;
$$;

CREATE FUNCTION wes_wgs.variant_provenance_from_link()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF TG_OP IN ('UPDATE', 'DELETE') AND OLD.normalized_variant_id IS NOT NULL THEN
        PERFORM wes_wgs.assert_variant_provenance(OLD.normalized_variant_id);
    END IF;
    IF TG_OP IN ('INSERT', 'UPDATE') AND NEW.normalized_variant_id IS NOT NULL THEN
        PERFORM wes_wgs.assert_variant_provenance(NEW.normalized_variant_id);
    END IF;
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER normalized_variant_has_provenance
    AFTER INSERT ON wes_wgs.normalized_variant
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.variant_provenance_from_variant();

CREATE CONSTRAINT TRIGGER normalization_link_keeps_provenance
    AFTER INSERT OR UPDATE OR DELETE ON wes_wgs.normalization_link
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.variant_provenance_from_link();

CREATE FUNCTION wes_wgs.observation_requires_current_success()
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
          link.normalization_status IS DISTINCT FROM 'SUCCEEDED'
          OR link.source_allele_id IS DISTINCT FROM observation.source_allele_id
          OR link.normalized_variant_id IS DISTINCT FROM observation.normalized_variant_id
      );
    IF bad > 0 THEN
        RAISE EXCEPTION 'observation references a normalization link that is not the current success';
    END IF;
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER observation_current_on_observation
    AFTER INSERT OR UPDATE ON wes_wgs.observation
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.observation_requires_current_success();

CREATE CONSTRAINT TRIGGER observation_current_on_link
    AFTER UPDATE OR DELETE ON wes_wgs.normalization_link
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.observation_requires_current_success();
