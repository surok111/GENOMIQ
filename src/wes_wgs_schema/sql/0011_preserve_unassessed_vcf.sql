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
