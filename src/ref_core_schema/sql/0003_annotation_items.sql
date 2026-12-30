-- TIM-71 typed, append-only, non-clinical annotation storage.
CREATE TABLE ref_core.annotation_item (
    annotation_id uuid PRIMARY KEY,
    object_id uuid NOT NULL REFERENCES ref_core.genomic_object(object_id) ON DELETE RESTRICT,
    taxonomy_version text NOT NULL CHECK (btrim(taxonomy_version) <> ''),
    category text NOT NULL CHECK (category IN (
        'gene_context','transcript_context','functional_consequence',
        'protein_consequence','population_frequency','population_specific_frequency',
        'database_assertion','research_evidence','prediction','genomic_context','source_metadata'
    )),
    kind text NOT NULL CHECK (kind IN ('OBSERVED','COMPUTED','SOURCE_ASSERTION','CURATED')),
    applicability text NOT NULL CHECK (
        applicability IN ('APPLICABLE','CONDITIONAL','NOT_APPLICABLE','UNRESOLVED')
    ),
    value_state text NOT NULL CHECK (value_state IN (
        'PRESENT','ZERO','UNKNOWN','NOT_REPORTED','NOT_APPLICABLE','NOT_FOUND',
        'NOT_ASSESSED','UNSUPPORTED','AMBIGUOUS','CONFLICTING','ERROR'
    )),
    value_payload jsonb,
    provenance jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(provenance) = 'object'),
    reason_code text,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    CHECK (
        (value_state IN ('PRESENT','ZERO') AND value_payload IS NOT NULL
            AND jsonb_typeof(value_payload) = 'object'
            AND value_payload <> '{}'::jsonb)
        OR
        (value_state NOT IN ('PRESENT','ZERO') AND value_payload IS NULL)
    ),
    CHECK (value_state NOT IN ('UNSUPPORTED','AMBIGUOUS','CONFLICTING','ERROR')
        OR (reason_code IS NOT NULL AND btrim(reason_code) <> '')),
    CHECK (reason_code IS NULL OR btrim(reason_code) <> ''),
    CHECK (value_state <> 'ZERO' OR (
        value_payload ? 'number'
        AND value_payload->>'number' ~ '^-?([0-9]+)(\\.[0-9]+)?$'
        AND (value_payload->>'number')::numeric = 0
    ))
);
CREATE INDEX annotation_item_object_history
    ON ref_core.annotation_item(object_id, created_at, annotation_id);
CREATE INDEX annotation_item_category_state
    ON ref_core.annotation_item(category, value_state, object_id);
CREATE INDEX annotation_item_provenance_gin
    ON ref_core.annotation_item USING gin(provenance);
CREATE TRIGGER annotation_item_immutable
    BEFORE UPDATE OR DELETE ON ref_core.annotation_item
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
