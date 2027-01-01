-- Preserve original VCF header text for files imported in preservation-only mode.
-- This is additive: no existing source artifact or extraction is rewritten.

ALTER TABLE wes_wgs.source_artifact
    DROP CONSTRAINT source_artifact_vcf_version_check;

ALTER TABLE wes_wgs.source_artifact
    ADD CONSTRAINT source_artifact_vcf_version_check
    CHECK (vcf_version IS NULL OR vcf_version IN ('4.1', '4.2', '4.3', '4.4', '4.5'));

ALTER TABLE wes_wgs.parser_execution
    DROP CONSTRAINT parser_execution_header_shape_check;

ALTER TABLE wes_wgs.parser_execution
    ADD CONSTRAINT parser_execution_header_shape_check
    CHECK (header_shape IN ('single_sample', 'sites_only', 'not_mvp', 'unassessed'));

CREATE OR REPLACE FUNCTION wes_wgs.parser_execution_coverage()
RETURNS trigger
LANGUAGE plpgsql
AS $preservation$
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
    IF NEW.header_shape = 'unassessed' THEN
        IF allele_count <> 0 OR allele_interpretations <> 0
           OR EXISTS (
                SELECT 1
                FROM wes_wgs.source_record AS source
                JOIN wes_wgs.parser_record_interpretation AS interpretation
                  ON interpretation.source_record_id = source.source_record_id
                 AND interpretation.parser_execution_id = NEW.parser_execution_id
                WHERE source.source_extraction_id = NEW.source_extraction_id
                  AND (
                      source.retention <> 'unparsed'
                      OR interpretation.structural_disposition <> 'unparsed'
                      OR interpretation.record_state NOT IN ('NOT_ASSESSED', 'INVALID')
                      OR interpretation.gt_key_disposition <> 'absent'
                      OR interpretation.genotype_state <> 'MISSING'
                      OR interpretation.genotype_text IS NOT NULL
                  )
           ) THEN
            RAISE EXCEPTION 'unassessed header shape requires only unparsed source records and no allele interpretations';
        END IF;
        RETURN NULL;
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
$preservation$;

CREATE TABLE wes_wgs.source_header_line (
    source_header_line_id UUID PRIMARY KEY,
    source_artifact_id    UUID NOT NULL REFERENCES wes_wgs.source_artifact (source_artifact_id),
    source_extraction_id  UUID NOT NULL,
    line_number           INTEGER NOT NULL CHECK (line_number > 0),
    line_text             TEXT NOT NULL,
    retained_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (source_extraction_id, line_number),
    FOREIGN KEY (source_extraction_id, source_artifact_id)
        REFERENCES wes_wgs.source_extraction (source_extraction_id, source_artifact_id)
        ON DELETE CASCADE
);

CREATE INDEX wes_wgs_source_header_artifact_idx
    ON wes_wgs.source_header_line (source_artifact_id, line_number);

COMMENT ON TABLE wes_wgs.source_header_line IS
    'Immutable original VCF header lines retained for provenance, including metadata and #CHROM.';
