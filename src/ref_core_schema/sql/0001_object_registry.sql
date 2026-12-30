-- Additive GENOMIQ reference-core object registry.
CREATE SCHEMA IF NOT EXISTS ref_core;

CREATE TABLE ref_core.object_type (
    object_type text PRIMARY KEY,
    description text NOT NULL,
    schema_version text NOT NULL DEFAULT '1',
    CHECK (object_type IN (
        'SNV','SMALL_INDEL','MNV','SV','CNV','REPEAT_EXPANSION',
        'HAPLOTYPE','GENE','GENOMIC_REGION','TRANSCRIPT','PROTEIN'
    ))
);

INSERT INTO ref_core.object_type (object_type, description) VALUES
('SNV','Single nucleotide substitution'),
('SMALL_INDEL','Small insertion, deletion or delins'),
('MNV','Contiguous multi-nucleotide substitution'),
('SV','Structural variant event'),
('CNV','Copy-number variant interval'),
('REPEAT_EXPANSION','Tandem repeat locus representation'),
('HAPLOTYPE','Phased or partially phased component set'),
('GENE','Gene entity'),
('GENOMIC_REGION','Reference-sequence interval'),
('TRANSCRIPT','Transcript accession/version'),
('PROTEIN','Protein accession/version')
ON CONFLICT (object_type) DO NOTHING;

CREATE TABLE ref_core.genomic_object (
    object_id uuid PRIMARY KEY,
    object_type text NOT NULL REFERENCES ref_core.object_type(object_type),
    lifecycle_state text NOT NULL DEFAULT 'ACTIVE'
        CHECK (lifecycle_state IN ('ACTIVE','DEPRECATED','MERGED','SPLIT')),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (object_id, object_type)
);
CREATE INDEX genomic_object_type_state
    ON ref_core.genomic_object(object_type, lifecycle_state, created_at);

CREATE TABLE ref_core.object_representation (
    representation_id uuid PRIMARY KEY,
    object_id uuid NOT NULL,
    object_type text NOT NULL,
    representation_type text NOT NULL CHECK (btrim(representation_type) <> ''),
    schema_version text NOT NULL CHECK (btrim(schema_version) <> ''),
    payload_sha256 text NOT NULL CHECK (payload_sha256 ~ '^[0-9a-f]{64}
    supersedes_representation_id uuid,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (representation_id, object_id, object_type),
    FOREIGN KEY (object_id, object_type)
        REFERENCES ref_core.genomic_object(object_id, object_type) ON DELETE RESTRICT,
    FOREIGN KEY (supersedes_representation_id, object_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_id, object_type)
        ON DELETE RESTRICT,
    CHECK (reference_context IS NULL OR jsonb_typeof(reference_context) = 'object'),
    CHECK (supersedes_representation_id IS NULL OR supersedes_representation_id <> representation_id)
);
CREATE INDEX object_representation_history
    ON ref_core.object_representation(object_id, valid_from, created_at);
CREATE INDEX object_representation_reference
    ON ref_core.object_representation USING gin(reference_context);

-- A representation has exactly one type-specific row. Composite foreign keys
-- prevent a typed payload from being attached to an incompatible object type.
CREATE TABLE ref_core.sequence_edit_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL CHECK (object_type IN ('SNV','SMALL_INDEL','MNV')),
    sequence_accession text NOT NULL CHECK (btrim(sequence_accession) <> ''),
    sequence_version text,
    start0 bigint NOT NULL CHECK (start0 >= 0),
    deleted_sequence text NOT NULL,
    inserted_sequence text NOT NULL,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (deleted_sequence <> '' OR inserted_sequence <> ''),
    CHECK (deleted_sequence !~ '[^ACGTN]' AND inserted_sequence !~ '[^ACGTN]'),
    CHECK (
        (object_type = 'SNV' AND length(deleted_sequence) = 1 AND length(inserted_sequence) = 1
            AND deleted_sequence <> inserted_sequence)
        OR (object_type = 'SMALL_INDEL' AND length(deleted_sequence) <> length(inserted_sequence))
        OR (object_type = 'MNV' AND length(deleted_sequence) >= 2
            AND length(deleted_sequence) = length(inserted_sequence)
            AND deleted_sequence <> inserted_sequence)
    )
);

CREATE TABLE ref_core.sv_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'SV' CHECK (object_type = 'SV'),
    event_type text NOT NULL CHECK (event_type IN
        ('DELETION','DUPLICATION','INSERTION','INVERSION','TRANSLOCATION','BREAKEND','OTHER')),
    interval_sequence_accession text,
    interval_start0 bigint,
    interval_end0 bigint,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (
        (interval_sequence_accession IS NULL AND interval_start0 IS NULL AND interval_end0 IS NULL)
        OR (interval_sequence_accession IS NOT NULL AND interval_start0 IS NOT NULL
            AND interval_end0 IS NOT NULL AND btrim(interval_sequence_accession) <> ''
            AND interval_start0 >= 0 AND interval_end0 > interval_start0)
    )
);

CREATE TABLE ref_core.sv_breakend (
    representation_id uuid NOT NULL REFERENCES ref_core.sv_representation(representation_id) ON DELETE RESTRICT,
    ordinal smallint NOT NULL CHECK (ordinal > 0),
    sequence_accession text NOT NULL CHECK (btrim(sequence_accession) <> ''),
    position0 bigint NOT NULL CHECK (position0 >= 0),
    orientation text NOT NULL CHECK (orientation IN ('FORWARD','REVERSE','UNKNOWN')),
    uncertainty_start0 bigint,
    uncertainty_end0 bigint,
    PRIMARY KEY (representation_id, ordinal),
    CHECK ((uncertainty_start0 IS NULL AND uncertainty_end0 IS NULL)
        OR (uncertainty_start0 IS NOT NULL AND uncertainty_end0 IS NOT NULL
            AND uncertainty_start0 >= 0 AND uncertainty_end0 >= uncertainty_start0
            AND position0 BETWEEN uncertainty_start0 AND uncertainty_end0))
);

CREATE TABLE ref_core.cnv_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'CNV' CHECK (object_type = 'CNV'),
    sequence_accession text NOT NULL CHECK (btrim(sequence_accession) <> ''),
    start0 bigint NOT NULL CHECK (start0 >= 0),
    end0 bigint NOT NULL CHECK (end0 > start0),
    copy_number double precision,
    method text,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (copy_number IS NULL OR (copy_number >= 0 AND copy_number < 'Infinity'::double precision)),
    CHECK (method IS NULL OR btrim(method) <> '')
);

CREATE TABLE ref_core.repeat_expansion_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'REPEAT_EXPANSION' CHECK (object_type = 'REPEAT_EXPANSION'),
    sequence_accession text NOT NULL CHECK (btrim(sequence_accession) <> ''),
    start0 bigint NOT NULL CHECK (start0 >= 0),
    end0 bigint NOT NULL CHECK (end0 > start0),
    motif text NOT NULL CHECK (motif <> '' AND motif !~ '[^ACGTN]'),
    count_semantics text NOT NULL CHECK (btrim(count_semantics) <> ''),
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT
);

CREATE TABLE ref_core.haplotype_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'HAPLOTYPE' CHECK (object_type = 'HAPLOTYPE'),
    phase_status text NOT NULL CHECK (phase_status IN
        ('PHASED','PARTIALLY_PHASED','UNPHASED','UNKNOWN')),
    component_order_semantics text NOT NULL DEFAULT 'UNORDERED' CHECK
        (component_order_semantics IN ('UNORDERED','SOURCE_ORDERED','METHOD_ORDERED')),
    phase_set_id text,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (phase_set_id IS NULL OR btrim(phase_set_id) <> '')
);
CREATE TABLE ref_core.haplotype_component (
    representation_id uuid NOT NULL REFERENCES ref_core.haplotype_representation(representation_id) ON DELETE RESTRICT,
    ordinal integer NOT NULL CHECK (ordinal > 0),
    component_object_id uuid NOT NULL,
    component_object_type text NOT NULL CHECK (component_object_type IN
        ('SNV','SMALL_INDEL','MNV','SV','CNV','REPEAT_EXPANSION')),
    PRIMARY KEY (representation_id, ordinal),
    UNIQUE (representation_id, component_object_id),
    FOREIGN KEY (component_object_id, component_object_type)
        REFERENCES ref_core.genomic_object(object_id, object_type) ON DELETE RESTRICT
);

CREATE TABLE ref_core.gene_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'GENE' CHECK (object_type = 'GENE'),
    accession text NOT NULL CHECK (btrim(accession) <> ''),
    symbol text,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (symbol IS NULL OR btrim(symbol) <> '')
);

CREATE TABLE ref_core.genomic_region_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'GENOMIC_REGION' CHECK (object_type = 'GENOMIC_REGION'),
    sequence_accession text NOT NULL CHECK (btrim(sequence_accession) <> ''),
    start0 bigint NOT NULL CHECK (start0 >= 0),
    end0 bigint NOT NULL CHECK (end0 > start0),
    region_kind text,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (region_kind IS NULL OR btrim(region_kind) <> '')
);

CREATE TABLE ref_core.transcript_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'TRANSCRIPT' CHECK (object_type = 'TRANSCRIPT'),
    accession text NOT NULL CHECK (btrim(accession) <> ''),
    version text NOT NULL CHECK (btrim(version) <> ''),
    gene_object_id uuid NOT NULL,
    gene_object_type text NOT NULL DEFAULT 'GENE' CHECK (gene_object_type = 'GENE'),
    FOREIGN KEY (gene_object_id, gene_object_type)
        REFERENCES ref_core.genomic_object(object_id, object_type) ON DELETE RESTRICT,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT
);

CREATE TABLE ref_core.protein_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'PROTEIN' CHECK (object_type = 'PROTEIN'),
    accession text NOT NULL CHECK (btrim(accession) <> ''),
    version text NOT NULL CHECK (btrim(version) <> ''),
    transcript_object_id uuid,
    transcript_object_type text NOT NULL DEFAULT 'TRANSCRIPT' CHECK (transcript_object_type = 'TRANSCRIPT'),
    gene_object_id uuid,
    gene_object_type text NOT NULL DEFAULT 'GENE' CHECK (gene_object_type = 'GENE'),
    FOREIGN KEY (transcript_object_id, transcript_object_type)
        REFERENCES ref_core.genomic_object(object_id, object_type) ON DELETE RESTRICT,
    FOREIGN KEY (gene_object_id, gene_object_type)
        REFERENCES ref_core.genomic_object(object_id, object_type) ON DELETE RESTRICT,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (num_nonnulls(transcript_object_id, gene_object_id) >= 1)
);

CREATE TABLE ref_core.relationship_type_rule (
    predicate text NOT NULL,
    subject_type text NOT NULL REFERENCES ref_core.object_type(object_type),
    object_type text NOT NULL REFERENCES ref_core.object_type(object_type),
    PRIMARY KEY (predicate, subject_type, object_type),
    CHECK (predicate IN ('PART_OF','LOCATED_IN','TRANSCRIPT_OF','PROTEIN_PRODUCT_OF',
        'COMPONENT_OF','MEMBER_OF','OVERLAPS'))
);
INSERT INTO ref_core.relationship_type_rule (predicate, subject_type, object_type) VALUES
('PART_OF','SNV','HAPLOTYPE'),('PART_OF','SMALL_INDEL','HAPLOTYPE'),
('PART_OF','MNV','HAPLOTYPE'),('PART_OF','SV','HAPLOTYPE'),
('PART_OF','CNV','HAPLOTYPE'),('PART_OF','REPEAT_EXPANSION','HAPLOTYPE'),
('LOCATED_IN','SNV','GENOMIC_REGION'),('LOCATED_IN','SMALL_INDEL','GENOMIC_REGION'),
('LOCATED_IN','MNV','GENOMIC_REGION'),('LOCATED_IN','SV','GENOMIC_REGION'),
('LOCATED_IN','CNV','GENOMIC_REGION'),('LOCATED_IN','REPEAT_EXPANSION','GENOMIC_REGION'),
('LOCATED_IN','GENE','GENOMIC_REGION'),('LOCATED_IN','TRANSCRIPT','GENOMIC_REGION'),
('LOCATED_IN','PROTEIN','GENOMIC_REGION'),
('TRANSCRIPT_OF','TRANSCRIPT','GENE'),
('PROTEIN_PRODUCT_OF','PROTEIN','TRANSCRIPT'),('PROTEIN_PRODUCT_OF','PROTEIN','GENE'),
('COMPONENT_OF','SNV','SV'),('COMPONENT_OF','SMALL_INDEL','SV'),
('COMPONENT_OF','MNV','SV'),('COMPONENT_OF','SV','SV'),('COMPONENT_OF','CNV','SV'),
('OVERLAPS','SV','SV'),('OVERLAPS','CNV','CNV'),
('OVERLAPS','REPEAT_EXPANSION','REPEAT_EXPANSION'),
('OVERLAPS','GENOMIC_REGION','GENOMIC_REGION');

CREATE TABLE ref_core.object_relationship (
    relationship_id uuid PRIMARY KEY,
    subject_object_id uuid NOT NULL,
    subject_type text NOT NULL,
    predicate text NOT NULL,
    object_object_id uuid NOT NULL,
    object_type text NOT NULL,
    context jsonb,
    valid_from timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    FOREIGN KEY (subject_object_id, subject_type)
        REFERENCES ref_core.genomic_object(object_id, object_type) ON DELETE RESTRICT,
    FOREIGN KEY (object_object_id, object_type)
        REFERENCES ref_core.genomic_object(object_id, object_type) ON DELETE RESTRICT,
    FOREIGN KEY (predicate, subject_type, object_type)
        REFERENCES ref_core.relationship_type_rule(predicate, subject_type, object_type) ON DELETE RESTRICT,
    CHECK (subject_object_id <> object_object_id),
    CHECK (context IS NULL OR jsonb_typeof(context) = 'object')
);
CREATE INDEX object_relationship_subject ON ref_core.object_relationship(subject_object_id, predicate);
CREATE INDEX object_relationship_object ON ref_core.object_relationship(object_object_id, predicate);

CREATE TABLE ref_core.object_alias (
    alias_id uuid PRIMARY KEY,
    object_id uuid NOT NULL REFERENCES ref_core.genomic_object(object_id) ON DELETE RESTRICT,
    namespace text NOT NULL CHECK (btrim(namespace) <> ''),
    external_identifier text NOT NULL CHECK (btrim(external_identifier) <> ''),
    source_release text,
    mapping_status text NOT NULL DEFAULT 'MATCHED'
        CHECK (mapping_status IN ('MATCHED','RETIRED')),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    CHECK (source_release IS NULL OR btrim(source_release) <> '')
);
CREATE INDEX object_alias_lookup ON ref_core.object_alias(namespace, external_identifier);
CREATE INDEX object_alias_object ON ref_core.object_alias(object_id, namespace);

-- Representation and relationship records are append-only. Object lifecycle
-- transitions remain mutable through a separately audited service boundary.
CREATE FUNCTION ref_core.reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION '% is append-only', TG_TABLE_NAME USING ERRCODE = '55000';
END;
$$;

CREATE TRIGGER object_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.object_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER object_relationship_immutable
    BEFORE UPDATE OR DELETE ON ref_core.object_relationship
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER object_alias_immutable
    BEFORE UPDATE OR DELETE ON ref_core.object_alias
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
),
    reference_context jsonb,
    valid_from timestamptz NOT NULL,
    supersedes_representation_id uuid,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (representation_id, object_id, object_type),
    FOREIGN KEY (object_id, object_type)
        REFERENCES ref_core.genomic_object(object_id, object_type) ON DELETE RESTRICT,
    FOREIGN KEY (supersedes_representation_id, object_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_id, object_type)
        ON DELETE RESTRICT,
    CHECK (reference_context IS NULL OR jsonb_typeof(reference_context) = 'object'),
    CHECK (supersedes_representation_id IS NULL OR supersedes_representation_id <> representation_id)
);
CREATE INDEX object_representation_history
    ON ref_core.object_representation(object_id, valid_from, created_at);
CREATE INDEX object_representation_reference
    ON ref_core.object_representation USING gin(reference_context);

-- A representation has exactly one type-specific row. Composite foreign keys
-- prevent a typed payload from being attached to an incompatible object type.
CREATE TABLE ref_core.sequence_edit_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL CHECK (object_type IN ('SNV','SMALL_INDEL','MNV')),
    sequence_accession text NOT NULL CHECK (btrim(sequence_accession) <> ''),
    sequence_version text,
    start0 bigint NOT NULL CHECK (start0 >= 0),
    deleted_sequence text NOT NULL,
    inserted_sequence text NOT NULL,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (deleted_sequence <> '' OR inserted_sequence <> ''),
    CHECK (deleted_sequence !~ '[^ACGTN]' AND inserted_sequence !~ '[^ACGTN]'),
    CHECK (
        (object_type = 'SNV' AND length(deleted_sequence) = 1 AND length(inserted_sequence) = 1
            AND deleted_sequence <> inserted_sequence)
        OR (object_type = 'SMALL_INDEL' AND length(deleted_sequence) <> length(inserted_sequence))
        OR (object_type = 'MNV' AND length(deleted_sequence) >= 2
            AND length(deleted_sequence) = length(inserted_sequence)
            AND deleted_sequence <> inserted_sequence)
    )
);

CREATE TABLE ref_core.sv_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'SV' CHECK (object_type = 'SV'),
    event_type text NOT NULL CHECK (event_type IN
        ('DELETION','DUPLICATION','INSERTION','INVERSION','TRANSLOCATION','BREAKEND','OTHER')),
    interval_sequence_accession text,
    interval_start0 bigint,
    interval_end0 bigint,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (
        (interval_sequence_accession IS NULL AND interval_start0 IS NULL AND interval_end0 IS NULL)
        OR (btrim(interval_sequence_accession) <> '' AND interval_start0 >= 0
            AND interval_end0 > interval_start0)
    )
);

CREATE TABLE ref_core.sv_breakend (
    representation_id uuid NOT NULL REFERENCES ref_core.sv_representation(representation_id) ON DELETE RESTRICT,
    ordinal smallint NOT NULL CHECK (ordinal > 0),
    sequence_accession text NOT NULL CHECK (btrim(sequence_accession) <> ''),
    position0 bigint NOT NULL CHECK (position0 >= 0),
    orientation text NOT NULL CHECK (orientation IN ('FORWARD','REVERSE','UNKNOWN')),
    uncertainty_start0 bigint,
    uncertainty_end0 bigint,
    PRIMARY KEY (representation_id, ordinal),
    CHECK ((uncertainty_start0 IS NULL AND uncertainty_end0 IS NULL)
        OR (uncertainty_start0 >= 0 AND uncertainty_end0 >= uncertainty_start0
            AND position0 BETWEEN uncertainty_start0 AND uncertainty_end0))
);

CREATE TABLE ref_core.cnv_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'CNV' CHECK (object_type = 'CNV'),
    sequence_accession text NOT NULL CHECK (btrim(sequence_accession) <> ''),
    start0 bigint NOT NULL CHECK (start0 >= 0),
    end0 bigint NOT NULL CHECK (end0 > start0),
    copy_number double precision,
    method text,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (copy_number IS NULL OR (copy_number >= 0 AND copy_number < 'Infinity'::double precision)),
    CHECK (method IS NULL OR btrim(method) <> '')
);

CREATE TABLE ref_core.repeat_expansion_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'REPEAT_EXPANSION' CHECK (object_type = 'REPEAT_EXPANSION'),
    sequence_accession text NOT NULL CHECK (btrim(sequence_accession) <> ''),
    start0 bigint NOT NULL CHECK (start0 >= 0),
    end0 bigint NOT NULL CHECK (end0 > start0),
    motif text NOT NULL CHECK (motif <> '' AND motif !~ '[^ACGTN]'),
    count_semantics text NOT NULL CHECK (btrim(count_semantics) <> ''),
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT
);

CREATE TABLE ref_core.haplotype_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'HAPLOTYPE' CHECK (object_type = 'HAPLOTYPE'),
    phase_status text NOT NULL CHECK (phase_status IN
        ('PHASED','PARTIALLY_PHASED','UNPHASED','UNKNOWN')),
    component_order_semantics text NOT NULL DEFAULT 'UNORDERED' CHECK
        (component_order_semantics IN ('UNORDERED','SOURCE_ORDERED','METHOD_ORDERED')),
    phase_set_id text,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (phase_set_id IS NULL OR btrim(phase_set_id) <> '')
);
CREATE TABLE ref_core.haplotype_component (
    representation_id uuid NOT NULL REFERENCES ref_core.haplotype_representation(representation_id) ON DELETE RESTRICT,
    ordinal integer NOT NULL CHECK (ordinal > 0),
    component_object_id uuid NOT NULL REFERENCES ref_core.genomic_object(object_id) ON DELETE RESTRICT,
    PRIMARY KEY (representation_id, ordinal),
    UNIQUE (representation_id, component_object_id)
);

CREATE TABLE ref_core.gene_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'GENE' CHECK (object_type = 'GENE'),
    accession text NOT NULL CHECK (btrim(accession) <> ''),
    symbol text,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (symbol IS NULL OR btrim(symbol) <> '')
);

CREATE TABLE ref_core.genomic_region_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'GENOMIC_REGION' CHECK (object_type = 'GENOMIC_REGION'),
    sequence_accession text NOT NULL CHECK (btrim(sequence_accession) <> ''),
    start0 bigint NOT NULL CHECK (start0 >= 0),
    end0 bigint NOT NULL CHECK (end0 > start0),
    region_kind text,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (region_kind IS NULL OR btrim(region_kind) <> '')
);

CREATE TABLE ref_core.transcript_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'TRANSCRIPT' CHECK (object_type = 'TRANSCRIPT'),
    accession text NOT NULL CHECK (btrim(accession) <> ''),
    version text NOT NULL CHECK (btrim(version) <> ''),
    gene_object_id uuid NOT NULL REFERENCES ref_core.genomic_object(object_id) ON DELETE RESTRICT,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT
);

CREATE TABLE ref_core.protein_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'PROTEIN' CHECK (object_type = 'PROTEIN'),
    accession text NOT NULL CHECK (btrim(accession) <> ''),
    version text NOT NULL CHECK (btrim(version) <> ''),
    transcript_object_id uuid REFERENCES ref_core.genomic_object(object_id) ON DELETE RESTRICT,
    gene_object_id uuid REFERENCES ref_core.genomic_object(object_id) ON DELETE RESTRICT,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (num_nonnulls(transcript_object_id, gene_object_id) >= 1)
);

CREATE TABLE ref_core.relationship_type_rule (
    predicate text NOT NULL,
    subject_type text NOT NULL REFERENCES ref_core.object_type(object_type),
    object_type text NOT NULL REFERENCES ref_core.object_type(object_type),
    PRIMARY KEY (predicate, subject_type, object_type),
    CHECK (predicate IN ('PART_OF','LOCATED_IN','TRANSCRIPT_OF','PROTEIN_PRODUCT_OF',
        'COMPONENT_OF','MEMBER_OF','OVERLAPS'))
);
INSERT INTO ref_core.relationship_type_rule (predicate, subject_type, object_type) VALUES
('PART_OF','SNV','HAPLOTYPE'),('PART_OF','SMALL_INDEL','HAPLOTYPE'),
('PART_OF','MNV','HAPLOTYPE'),('PART_OF','SV','HAPLOTYPE'),
('PART_OF','CNV','HAPLOTYPE'),('PART_OF','REPEAT_EXPANSION','HAPLOTYPE'),
('LOCATED_IN','SNV','GENOMIC_REGION'),('LOCATED_IN','SMALL_INDEL','GENOMIC_REGION'),
('LOCATED_IN','MNV','GENOMIC_REGION'),('LOCATED_IN','SV','GENOMIC_REGION'),
('LOCATED_IN','CNV','GENOMIC_REGION'),('LOCATED_IN','REPEAT_EXPANSION','GENOMIC_REGION'),
('LOCATED_IN','GENE','GENOMIC_REGION'),('LOCATED_IN','TRANSCRIPT','GENOMIC_REGION'),
('LOCATED_IN','PROTEIN','GENOMIC_REGION'),
('TRANSCRIPT_OF','TRANSCRIPT','GENE'),
('PROTEIN_PRODUCT_OF','PROTEIN','TRANSCRIPT'),('PROTEIN_PRODUCT_OF','PROTEIN','GENE'),
('COMPONENT_OF','SNV','SV'),('COMPONENT_OF','SMALL_INDEL','SV'),
('COMPONENT_OF','MNV','SV'),('COMPONENT_OF','SV','SV'),('COMPONENT_OF','CNV','SV'),
('OVERLAPS','SV','SV'),('OVERLAPS','CNV','CNV'),
('OVERLAPS','REPEAT_EXPANSION','REPEAT_EXPANSION'),
('OVERLAPS','GENOMIC_REGION','GENOMIC_REGION');

CREATE TABLE ref_core.object_relationship (
    relationship_id uuid PRIMARY KEY,
    subject_object_id uuid NOT NULL,
    subject_type text NOT NULL,
    predicate text NOT NULL,
    object_object_id uuid NOT NULL,
    object_type text NOT NULL,
    context jsonb,
    valid_from timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    FOREIGN KEY (subject_object_id, subject_type)
        REFERENCES ref_core.genomic_object(object_id, object_type) ON DELETE RESTRICT,
    FOREIGN KEY (object_object_id, object_type)
        REFERENCES ref_core.genomic_object(object_id, object_type) ON DELETE RESTRICT,
    FOREIGN KEY (predicate, subject_type, object_type)
        REFERENCES ref_core.relationship_type_rule(predicate, subject_type, object_type) ON DELETE RESTRICT,
    CHECK (subject_object_id <> object_object_id),
    CHECK (context IS NULL OR jsonb_typeof(context) = 'object')
);
CREATE INDEX object_relationship_subject ON ref_core.object_relationship(subject_object_id, predicate);
CREATE INDEX object_relationship_object ON ref_core.object_relationship(object_object_id, predicate);

CREATE TABLE ref_core.object_alias (
    alias_id uuid PRIMARY KEY,
    object_id uuid NOT NULL REFERENCES ref_core.genomic_object(object_id) ON DELETE RESTRICT,
    namespace text NOT NULL CHECK (btrim(namespace) <> ''),
    external_identifier text NOT NULL CHECK (btrim(external_identifier) <> ''),
    source_release text,
    mapping_status text NOT NULL DEFAULT 'MATCHED'
        CHECK (mapping_status IN ('MATCHED','AMBIGUOUS','UNSUPPORTED','NOT_FOUND','RETIRED')),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    CHECK (source_release IS NULL OR btrim(source_release) <> '')
);
CREATE INDEX object_alias_lookup ON ref_core.object_alias(namespace, external_identifier);
CREATE INDEX object_alias_object ON ref_core.object_alias(object_id, namespace);

-- Representation and relationship records are append-only. Object lifecycle
-- transitions remain mutable through a separately audited service boundary.
CREATE FUNCTION ref_core.reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION '% is append-only', TG_TABLE_NAME USING ERRCODE = '55000';
END;
$$;

CREATE TRIGGER object_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.object_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER object_relationship_immutable
    BEFORE UPDATE OR DELETE ON ref_core.object_relationship
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER object_alias_immutable
    BEFORE UPDATE OR DELETE ON ref_core.object_alias
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();


-- Deferred checks allow the parent and its typed payload to be inserted in
-- one transaction, while rejecting incomplete/mismatched representations at
-- commit time.
CREATE FUNCTION ref_core.validate_representation_payload() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    payload_count integer;
    breakend_count integer;
    phase_component_count integer;
    event text;
BEGIN
    SELECT count(*) INTO payload_count FROM (
        SELECT representation_id FROM ref_core.sequence_edit_representation WHERE representation_id = NEW.representation_id
        UNION ALL SELECT representation_id FROM ref_core.sv_representation WHERE representation_id = NEW.representation_id
        UNION ALL SELECT representation_id FROM ref_core.cnv_representation WHERE representation_id = NEW.representation_id
        UNION ALL SELECT representation_id FROM ref_core.repeat_expansion_representation WHERE representation_id = NEW.representation_id
        UNION ALL SELECT representation_id FROM ref_core.haplotype_representation WHERE representation_id = NEW.representation_id
        UNION ALL SELECT representation_id FROM ref_core.gene_representation WHERE representation_id = NEW.representation_id
        UNION ALL SELECT representation_id FROM ref_core.genomic_region_representation WHERE representation_id = NEW.representation_id
        UNION ALL SELECT representation_id FROM ref_core.transcript_representation WHERE representation_id = NEW.representation_id
        UNION ALL SELECT representation_id FROM ref_core.protein_representation WHERE representation_id = NEW.representation_id
    ) AS typed_payloads;
    IF payload_count <> 1 THEN
        RAISE EXCEPTION 'representation % must have exactly one typed payload (found %)',
            NEW.representation_id, payload_count USING ERRCODE = '23514';
    END IF;

    SELECT event_type INTO event FROM ref_core.sv_representation
     WHERE representation_id = NEW.representation_id;
    IF FOUND THEN
        SELECT count(*) INTO breakend_count FROM ref_core.sv_breakend
         WHERE representation_id = NEW.representation_id;
        IF breakend_count = 0 AND NOT EXISTS (
            SELECT 1 FROM ref_core.sv_representation
             WHERE representation_id = NEW.representation_id
               AND interval_sequence_accession IS NOT NULL
        ) THEN
            RAISE EXCEPTION 'SV representation requires breakends or an interval'
                USING ERRCODE = '23514';
        END IF;
        IF breakend_count > 0 AND NOT (
            (event IN ('DELETION','DUPLICATION','INVERSION','TRANSLOCATION') AND breakend_count = 2)
            OR (event = 'INSERTION' AND breakend_count IN (1,2))
            OR (event = 'BREAKEND' AND breakend_count = 1)
            OR (event = 'OTHER' AND breakend_count >= 1)
        ) THEN
            RAISE EXCEPTION 'invalid breakend cardinality for SV event %', event
                USING ERRCODE = '23514';
        END IF;
    END IF;

    IF EXISTS (SELECT 1 FROM ref_core.haplotype_representation
               WHERE representation_id = NEW.representation_id) THEN
        SELECT count(*) INTO phase_component_count FROM ref_core.haplotype_component
         WHERE representation_id = NEW.representation_id;
        IF phase_component_count < 1 THEN
            RAISE EXCEPTION 'haplotype representation requires at least one component'
                USING ERRCODE = '23514';
        END IF;
    END IF;
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER object_representation_payload_complete
    AFTER INSERT ON ref_core.object_representation
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION ref_core.validate_representation_payload();

CREATE TRIGGER sequence_edit_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.sequence_edit_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER sv_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.sv_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER sv_breakend_immutable
    BEFORE UPDATE OR DELETE ON ref_core.sv_breakend
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER cnv_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.cnv_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER repeat_expansion_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.repeat_expansion_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER haplotype_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.haplotype_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER haplotype_component_immutable
    BEFORE UPDATE OR DELETE ON ref_core.haplotype_component
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER gene_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.gene_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER genomic_region_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.genomic_region_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER transcript_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.transcript_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER protein_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.protein_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
),
    reference_context jsonb,
    valid_from timestamptz NOT NULL,
    supersedes_representation_id uuid,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (representation_id, object_id, object_type),
    FOREIGN KEY (object_id, object_type)
        REFERENCES ref_core.genomic_object(object_id, object_type) ON DELETE RESTRICT,
    FOREIGN KEY (supersedes_representation_id, object_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_id, object_type)
        ON DELETE RESTRICT,
    CHECK (reference_context IS NULL OR jsonb_typeof(reference_context) = 'object'),
    CHECK (supersedes_representation_id IS NULL OR supersedes_representation_id <> representation_id)
);
CREATE INDEX object_representation_history
    ON ref_core.object_representation(object_id, valid_from, created_at);
CREATE INDEX object_representation_reference
    ON ref_core.object_representation USING gin(reference_context);

-- A representation has exactly one type-specific row. Composite foreign keys
-- prevent a typed payload from being attached to an incompatible object type.
CREATE TABLE ref_core.sequence_edit_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL CHECK (object_type IN ('SNV','SMALL_INDEL','MNV')),
    sequence_accession text NOT NULL CHECK (btrim(sequence_accession) <> ''),
    sequence_version text,
    start0 bigint NOT NULL CHECK (start0 >= 0),
    deleted_sequence text NOT NULL,
    inserted_sequence text NOT NULL,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (deleted_sequence <> '' OR inserted_sequence <> ''),
    CHECK (deleted_sequence !~ '[^ACGTN]' AND inserted_sequence !~ '[^ACGTN]'),
    CHECK (
        (object_type = 'SNV' AND length(deleted_sequence) = 1 AND length(inserted_sequence) = 1
            AND deleted_sequence <> inserted_sequence)
        OR (object_type = 'SMALL_INDEL' AND length(deleted_sequence) <> length(inserted_sequence))
        OR (object_type = 'MNV' AND length(deleted_sequence) >= 2
            AND length(deleted_sequence) = length(inserted_sequence)
            AND deleted_sequence <> inserted_sequence)
    )
);

CREATE TABLE ref_core.sv_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'SV' CHECK (object_type = 'SV'),
    event_type text NOT NULL CHECK (event_type IN
        ('DELETION','DUPLICATION','INSERTION','INVERSION','TRANSLOCATION','BREAKEND','OTHER')),
    interval_sequence_accession text,
    interval_start0 bigint,
    interval_end0 bigint,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (
        (interval_sequence_accession IS NULL AND interval_start0 IS NULL AND interval_end0 IS NULL)
        OR (interval_sequence_accession IS NOT NULL AND interval_start0 IS NOT NULL
            AND interval_end0 IS NOT NULL AND btrim(interval_sequence_accession) <> ''
            AND interval_start0 >= 0 AND interval_end0 > interval_start0)
    )
);

CREATE TABLE ref_core.sv_breakend (
    representation_id uuid NOT NULL REFERENCES ref_core.sv_representation(representation_id) ON DELETE RESTRICT,
    ordinal smallint NOT NULL CHECK (ordinal > 0),
    sequence_accession text NOT NULL CHECK (btrim(sequence_accession) <> ''),
    position0 bigint NOT NULL CHECK (position0 >= 0),
    orientation text NOT NULL CHECK (orientation IN ('FORWARD','REVERSE','UNKNOWN')),
    uncertainty_start0 bigint,
    uncertainty_end0 bigint,
    PRIMARY KEY (representation_id, ordinal),
    CHECK ((uncertainty_start0 IS NULL AND uncertainty_end0 IS NULL)
        OR (uncertainty_start0 IS NOT NULL AND uncertainty_end0 IS NOT NULL
            AND uncertainty_start0 >= 0 AND uncertainty_end0 >= uncertainty_start0
            AND position0 BETWEEN uncertainty_start0 AND uncertainty_end0))
);

CREATE TABLE ref_core.cnv_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'CNV' CHECK (object_type = 'CNV'),
    sequence_accession text NOT NULL CHECK (btrim(sequence_accession) <> ''),
    start0 bigint NOT NULL CHECK (start0 >= 0),
    end0 bigint NOT NULL CHECK (end0 > start0),
    copy_number double precision,
    method text,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (copy_number IS NULL OR (copy_number >= 0 AND copy_number < 'Infinity'::double precision)),
    CHECK (method IS NULL OR btrim(method) <> '')
);

CREATE TABLE ref_core.repeat_expansion_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'REPEAT_EXPANSION' CHECK (object_type = 'REPEAT_EXPANSION'),
    sequence_accession text NOT NULL CHECK (btrim(sequence_accession) <> ''),
    start0 bigint NOT NULL CHECK (start0 >= 0),
    end0 bigint NOT NULL CHECK (end0 > start0),
    motif text NOT NULL CHECK (motif <> '' AND motif !~ '[^ACGTN]'),
    count_semantics text NOT NULL CHECK (btrim(count_semantics) <> ''),
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT
);

CREATE TABLE ref_core.haplotype_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'HAPLOTYPE' CHECK (object_type = 'HAPLOTYPE'),
    phase_status text NOT NULL CHECK (phase_status IN
        ('PHASED','PARTIALLY_PHASED','UNPHASED','UNKNOWN')),
    component_order_semantics text NOT NULL DEFAULT 'UNORDERED' CHECK
        (component_order_semantics IN ('UNORDERED','SOURCE_ORDERED','METHOD_ORDERED')),
    phase_set_id text,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (phase_set_id IS NULL OR btrim(phase_set_id) <> '')
);
CREATE TABLE ref_core.haplotype_component (
    representation_id uuid NOT NULL REFERENCES ref_core.haplotype_representation(representation_id) ON DELETE RESTRICT,
    ordinal integer NOT NULL CHECK (ordinal > 0),
    component_object_id uuid NOT NULL,
    component_object_type text NOT NULL CHECK (component_object_type IN
        ('SNV','SMALL_INDEL','MNV','SV','CNV','REPEAT_EXPANSION')),
    PRIMARY KEY (representation_id, ordinal),
    UNIQUE (representation_id, component_object_id),
    FOREIGN KEY (component_object_id, component_object_type)
        REFERENCES ref_core.genomic_object(object_id, object_type) ON DELETE RESTRICT
);

CREATE TABLE ref_core.gene_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'GENE' CHECK (object_type = 'GENE'),
    accession text NOT NULL CHECK (btrim(accession) <> ''),
    symbol text,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (symbol IS NULL OR btrim(symbol) <> '')
);

CREATE TABLE ref_core.genomic_region_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'GENOMIC_REGION' CHECK (object_type = 'GENOMIC_REGION'),
    sequence_accession text NOT NULL CHECK (btrim(sequence_accession) <> ''),
    start0 bigint NOT NULL CHECK (start0 >= 0),
    end0 bigint NOT NULL CHECK (end0 > start0),
    region_kind text,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (region_kind IS NULL OR btrim(region_kind) <> '')
);

CREATE TABLE ref_core.transcript_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'TRANSCRIPT' CHECK (object_type = 'TRANSCRIPT'),
    accession text NOT NULL CHECK (btrim(accession) <> ''),
    version text NOT NULL CHECK (btrim(version) <> ''),
    gene_object_id uuid NOT NULL,
    gene_object_type text NOT NULL DEFAULT 'GENE' CHECK (gene_object_type = 'GENE'),
    FOREIGN KEY (gene_object_id, gene_object_type)
        REFERENCES ref_core.genomic_object(object_id, object_type) ON DELETE RESTRICT,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT
);

CREATE TABLE ref_core.protein_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'PROTEIN' CHECK (object_type = 'PROTEIN'),
    accession text NOT NULL CHECK (btrim(accession) <> ''),
    version text NOT NULL CHECK (btrim(version) <> ''),
    transcript_object_id uuid,
    transcript_object_type text NOT NULL DEFAULT 'TRANSCRIPT' CHECK (transcript_object_type = 'TRANSCRIPT'),
    gene_object_id uuid,
    gene_object_type text NOT NULL DEFAULT 'GENE' CHECK (gene_object_type = 'GENE'),
    FOREIGN KEY (transcript_object_id, transcript_object_type)
        REFERENCES ref_core.genomic_object(object_id, object_type) ON DELETE RESTRICT,
    FOREIGN KEY (gene_object_id, gene_object_type)
        REFERENCES ref_core.genomic_object(object_id, object_type) ON DELETE RESTRICT,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (num_nonnulls(transcript_object_id, gene_object_id) >= 1)
);

CREATE TABLE ref_core.relationship_type_rule (
    predicate text NOT NULL,
    subject_type text NOT NULL REFERENCES ref_core.object_type(object_type),
    object_type text NOT NULL REFERENCES ref_core.object_type(object_type),
    PRIMARY KEY (predicate, subject_type, object_type),
    CHECK (predicate IN ('PART_OF','LOCATED_IN','TRANSCRIPT_OF','PROTEIN_PRODUCT_OF',
        'COMPONENT_OF','MEMBER_OF','OVERLAPS'))
);
INSERT INTO ref_core.relationship_type_rule (predicate, subject_type, object_type) VALUES
('PART_OF','SNV','HAPLOTYPE'),('PART_OF','SMALL_INDEL','HAPLOTYPE'),
('PART_OF','MNV','HAPLOTYPE'),('PART_OF','SV','HAPLOTYPE'),
('PART_OF','CNV','HAPLOTYPE'),('PART_OF','REPEAT_EXPANSION','HAPLOTYPE'),
('LOCATED_IN','SNV','GENOMIC_REGION'),('LOCATED_IN','SMALL_INDEL','GENOMIC_REGION'),
('LOCATED_IN','MNV','GENOMIC_REGION'),('LOCATED_IN','SV','GENOMIC_REGION'),
('LOCATED_IN','CNV','GENOMIC_REGION'),('LOCATED_IN','REPEAT_EXPANSION','GENOMIC_REGION'),
('LOCATED_IN','GENE','GENOMIC_REGION'),('LOCATED_IN','TRANSCRIPT','GENOMIC_REGION'),
('LOCATED_IN','PROTEIN','GENOMIC_REGION'),
('TRANSCRIPT_OF','TRANSCRIPT','GENE'),
('PROTEIN_PRODUCT_OF','PROTEIN','TRANSCRIPT'),('PROTEIN_PRODUCT_OF','PROTEIN','GENE'),
('COMPONENT_OF','SNV','SV'),('COMPONENT_OF','SMALL_INDEL','SV'),
('COMPONENT_OF','MNV','SV'),('COMPONENT_OF','SV','SV'),('COMPONENT_OF','CNV','SV'),
('OVERLAPS','SV','SV'),('OVERLAPS','CNV','CNV'),
('OVERLAPS','REPEAT_EXPANSION','REPEAT_EXPANSION'),
('OVERLAPS','GENOMIC_REGION','GENOMIC_REGION');

CREATE TABLE ref_core.object_relationship (
    relationship_id uuid PRIMARY KEY,
    subject_object_id uuid NOT NULL,
    subject_type text NOT NULL,
    predicate text NOT NULL,
    object_object_id uuid NOT NULL,
    object_type text NOT NULL,
    context jsonb,
    valid_from timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    FOREIGN KEY (subject_object_id, subject_type)
        REFERENCES ref_core.genomic_object(object_id, object_type) ON DELETE RESTRICT,
    FOREIGN KEY (object_object_id, object_type)
        REFERENCES ref_core.genomic_object(object_id, object_type) ON DELETE RESTRICT,
    FOREIGN KEY (predicate, subject_type, object_type)
        REFERENCES ref_core.relationship_type_rule(predicate, subject_type, object_type) ON DELETE RESTRICT,
    CHECK (subject_object_id <> object_object_id),
    CHECK (context IS NULL OR jsonb_typeof(context) = 'object')
);
CREATE INDEX object_relationship_subject ON ref_core.object_relationship(subject_object_id, predicate);
CREATE INDEX object_relationship_object ON ref_core.object_relationship(object_object_id, predicate);

CREATE TABLE ref_core.object_alias (
    alias_id uuid PRIMARY KEY,
    object_id uuid NOT NULL REFERENCES ref_core.genomic_object(object_id) ON DELETE RESTRICT,
    namespace text NOT NULL CHECK (btrim(namespace) <> ''),
    external_identifier text NOT NULL CHECK (btrim(external_identifier) <> ''),
    source_release text,
    mapping_status text NOT NULL DEFAULT 'MATCHED'
        CHECK (mapping_status IN ('MATCHED','RETIRED')),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    CHECK (source_release IS NULL OR btrim(source_release) <> '')
);
CREATE INDEX object_alias_lookup ON ref_core.object_alias(namespace, external_identifier);
CREATE INDEX object_alias_object ON ref_core.object_alias(object_id, namespace);

-- Representation and relationship records are append-only. Object lifecycle
-- transitions remain mutable through a separately audited service boundary.
CREATE FUNCTION ref_core.reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION '% is append-only', TG_TABLE_NAME USING ERRCODE = '55000';
END;
$$;

CREATE TRIGGER object_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.object_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER object_relationship_immutable
    BEFORE UPDATE OR DELETE ON ref_core.object_relationship
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER object_alias_immutable
    BEFORE UPDATE OR DELETE ON ref_core.object_alias
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
),
    reference_context jsonb,
    valid_from timestamptz NOT NULL,
    supersedes_representation_id uuid,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (representation_id, object_id, object_type),
    FOREIGN KEY (object_id, object_type)
        REFERENCES ref_core.genomic_object(object_id, object_type) ON DELETE RESTRICT,
    FOREIGN KEY (supersedes_representation_id, object_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_id, object_type)
        ON DELETE RESTRICT,
    CHECK (reference_context IS NULL OR jsonb_typeof(reference_context) = 'object'),
    CHECK (supersedes_representation_id IS NULL OR supersedes_representation_id <> representation_id)
);
CREATE INDEX object_representation_history
    ON ref_core.object_representation(object_id, valid_from, created_at);
CREATE INDEX object_representation_reference
    ON ref_core.object_representation USING gin(reference_context);

-- A representation has exactly one type-specific row. Composite foreign keys
-- prevent a typed payload from being attached to an incompatible object type.
CREATE TABLE ref_core.sequence_edit_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL CHECK (object_type IN ('SNV','SMALL_INDEL','MNV')),
    sequence_accession text NOT NULL CHECK (btrim(sequence_accession) <> ''),
    sequence_version text,
    start0 bigint NOT NULL CHECK (start0 >= 0),
    deleted_sequence text NOT NULL,
    inserted_sequence text NOT NULL,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (deleted_sequence <> '' OR inserted_sequence <> ''),
    CHECK (deleted_sequence !~ '[^ACGTN]' AND inserted_sequence !~ '[^ACGTN]'),
    CHECK (
        (object_type = 'SNV' AND length(deleted_sequence) = 1 AND length(inserted_sequence) = 1
            AND deleted_sequence <> inserted_sequence)
        OR (object_type = 'SMALL_INDEL' AND length(deleted_sequence) <> length(inserted_sequence))
        OR (object_type = 'MNV' AND length(deleted_sequence) >= 2
            AND length(deleted_sequence) = length(inserted_sequence)
            AND deleted_sequence <> inserted_sequence)
    )
);

CREATE TABLE ref_core.sv_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'SV' CHECK (object_type = 'SV'),
    event_type text NOT NULL CHECK (event_type IN
        ('DELETION','DUPLICATION','INSERTION','INVERSION','TRANSLOCATION','BREAKEND','OTHER')),
    interval_sequence_accession text,
    interval_start0 bigint,
    interval_end0 bigint,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (
        (interval_sequence_accession IS NULL AND interval_start0 IS NULL AND interval_end0 IS NULL)
        OR (btrim(interval_sequence_accession) <> '' AND interval_start0 >= 0
            AND interval_end0 > interval_start0)
    )
);

CREATE TABLE ref_core.sv_breakend (
    representation_id uuid NOT NULL REFERENCES ref_core.sv_representation(representation_id) ON DELETE RESTRICT,
    ordinal smallint NOT NULL CHECK (ordinal > 0),
    sequence_accession text NOT NULL CHECK (btrim(sequence_accession) <> ''),
    position0 bigint NOT NULL CHECK (position0 >= 0),
    orientation text NOT NULL CHECK (orientation IN ('FORWARD','REVERSE','UNKNOWN')),
    uncertainty_start0 bigint,
    uncertainty_end0 bigint,
    PRIMARY KEY (representation_id, ordinal),
    CHECK ((uncertainty_start0 IS NULL AND uncertainty_end0 IS NULL)
        OR (uncertainty_start0 >= 0 AND uncertainty_end0 >= uncertainty_start0
            AND position0 BETWEEN uncertainty_start0 AND uncertainty_end0))
);

CREATE TABLE ref_core.cnv_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'CNV' CHECK (object_type = 'CNV'),
    sequence_accession text NOT NULL CHECK (btrim(sequence_accession) <> ''),
    start0 bigint NOT NULL CHECK (start0 >= 0),
    end0 bigint NOT NULL CHECK (end0 > start0),
    copy_number double precision,
    method text,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (copy_number IS NULL OR (copy_number >= 0 AND copy_number < 'Infinity'::double precision)),
    CHECK (method IS NULL OR btrim(method) <> '')
);

CREATE TABLE ref_core.repeat_expansion_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'REPEAT_EXPANSION' CHECK (object_type = 'REPEAT_EXPANSION'),
    sequence_accession text NOT NULL CHECK (btrim(sequence_accession) <> ''),
    start0 bigint NOT NULL CHECK (start0 >= 0),
    end0 bigint NOT NULL CHECK (end0 > start0),
    motif text NOT NULL CHECK (motif <> '' AND motif !~ '[^ACGTN]'),
    count_semantics text NOT NULL CHECK (btrim(count_semantics) <> ''),
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT
);

CREATE TABLE ref_core.haplotype_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'HAPLOTYPE' CHECK (object_type = 'HAPLOTYPE'),
    phase_status text NOT NULL CHECK (phase_status IN
        ('PHASED','PARTIALLY_PHASED','UNPHASED','UNKNOWN')),
    component_order_semantics text NOT NULL DEFAULT 'UNORDERED' CHECK
        (component_order_semantics IN ('UNORDERED','SOURCE_ORDERED','METHOD_ORDERED')),
    phase_set_id text,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (phase_set_id IS NULL OR btrim(phase_set_id) <> '')
);
CREATE TABLE ref_core.haplotype_component (
    representation_id uuid NOT NULL REFERENCES ref_core.haplotype_representation(representation_id) ON DELETE RESTRICT,
    ordinal integer NOT NULL CHECK (ordinal > 0),
    component_object_id uuid NOT NULL REFERENCES ref_core.genomic_object(object_id) ON DELETE RESTRICT,
    PRIMARY KEY (representation_id, ordinal),
    UNIQUE (representation_id, component_object_id)
);

CREATE TABLE ref_core.gene_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'GENE' CHECK (object_type = 'GENE'),
    accession text NOT NULL CHECK (btrim(accession) <> ''),
    symbol text,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (symbol IS NULL OR btrim(symbol) <> '')
);

CREATE TABLE ref_core.genomic_region_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'GENOMIC_REGION' CHECK (object_type = 'GENOMIC_REGION'),
    sequence_accession text NOT NULL CHECK (btrim(sequence_accession) <> ''),
    start0 bigint NOT NULL CHECK (start0 >= 0),
    end0 bigint NOT NULL CHECK (end0 > start0),
    region_kind text,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (region_kind IS NULL OR btrim(region_kind) <> '')
);

CREATE TABLE ref_core.transcript_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'TRANSCRIPT' CHECK (object_type = 'TRANSCRIPT'),
    accession text NOT NULL CHECK (btrim(accession) <> ''),
    version text NOT NULL CHECK (btrim(version) <> ''),
    gene_object_id uuid NOT NULL REFERENCES ref_core.genomic_object(object_id) ON DELETE RESTRICT,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT
);

CREATE TABLE ref_core.protein_representation (
    representation_id uuid PRIMARY KEY,
    object_type text NOT NULL DEFAULT 'PROTEIN' CHECK (object_type = 'PROTEIN'),
    accession text NOT NULL CHECK (btrim(accession) <> ''),
    version text NOT NULL CHECK (btrim(version) <> ''),
    transcript_object_id uuid REFERENCES ref_core.genomic_object(object_id) ON DELETE RESTRICT,
    gene_object_id uuid REFERENCES ref_core.genomic_object(object_id) ON DELETE RESTRICT,
    FOREIGN KEY (representation_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_type) ON DELETE RESTRICT,
    CHECK (num_nonnulls(transcript_object_id, gene_object_id) >= 1)
);

CREATE TABLE ref_core.relationship_type_rule (
    predicate text NOT NULL,
    subject_type text NOT NULL REFERENCES ref_core.object_type(object_type),
    object_type text NOT NULL REFERENCES ref_core.object_type(object_type),
    PRIMARY KEY (predicate, subject_type, object_type),
    CHECK (predicate IN ('PART_OF','LOCATED_IN','TRANSCRIPT_OF','PROTEIN_PRODUCT_OF',
        'COMPONENT_OF','MEMBER_OF','OVERLAPS'))
);
INSERT INTO ref_core.relationship_type_rule (predicate, subject_type, object_type) VALUES
('PART_OF','SNV','HAPLOTYPE'),('PART_OF','SMALL_INDEL','HAPLOTYPE'),
('PART_OF','MNV','HAPLOTYPE'),('PART_OF','SV','HAPLOTYPE'),
('PART_OF','CNV','HAPLOTYPE'),('PART_OF','REPEAT_EXPANSION','HAPLOTYPE'),
('LOCATED_IN','SNV','GENOMIC_REGION'),('LOCATED_IN','SMALL_INDEL','GENOMIC_REGION'),
('LOCATED_IN','MNV','GENOMIC_REGION'),('LOCATED_IN','SV','GENOMIC_REGION'),
('LOCATED_IN','CNV','GENOMIC_REGION'),('LOCATED_IN','REPEAT_EXPANSION','GENOMIC_REGION'),
('LOCATED_IN','GENE','GENOMIC_REGION'),('LOCATED_IN','TRANSCRIPT','GENOMIC_REGION'),
('LOCATED_IN','PROTEIN','GENOMIC_REGION'),
('TRANSCRIPT_OF','TRANSCRIPT','GENE'),
('PROTEIN_PRODUCT_OF','PROTEIN','TRANSCRIPT'),('PROTEIN_PRODUCT_OF','PROTEIN','GENE'),
('COMPONENT_OF','SNV','SV'),('COMPONENT_OF','SMALL_INDEL','SV'),
('COMPONENT_OF','MNV','SV'),('COMPONENT_OF','SV','SV'),('COMPONENT_OF','CNV','SV'),
('OVERLAPS','SV','SV'),('OVERLAPS','CNV','CNV'),
('OVERLAPS','REPEAT_EXPANSION','REPEAT_EXPANSION'),
('OVERLAPS','GENOMIC_REGION','GENOMIC_REGION');

CREATE TABLE ref_core.object_relationship (
    relationship_id uuid PRIMARY KEY,
    subject_object_id uuid NOT NULL,
    subject_type text NOT NULL,
    predicate text NOT NULL,
    object_object_id uuid NOT NULL,
    object_type text NOT NULL,
    context jsonb,
    valid_from timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    FOREIGN KEY (subject_object_id, subject_type)
        REFERENCES ref_core.genomic_object(object_id, object_type) ON DELETE RESTRICT,
    FOREIGN KEY (object_object_id, object_type)
        REFERENCES ref_core.genomic_object(object_id, object_type) ON DELETE RESTRICT,
    FOREIGN KEY (predicate, subject_type, object_type)
        REFERENCES ref_core.relationship_type_rule(predicate, subject_type, object_type) ON DELETE RESTRICT,
    CHECK (subject_object_id <> object_object_id),
    CHECK (context IS NULL OR jsonb_typeof(context) = 'object')
);
CREATE INDEX object_relationship_subject ON ref_core.object_relationship(subject_object_id, predicate);
CREATE INDEX object_relationship_object ON ref_core.object_relationship(object_object_id, predicate);

CREATE TABLE ref_core.object_alias (
    alias_id uuid PRIMARY KEY,
    object_id uuid NOT NULL REFERENCES ref_core.genomic_object(object_id) ON DELETE RESTRICT,
    namespace text NOT NULL CHECK (btrim(namespace) <> ''),
    external_identifier text NOT NULL CHECK (btrim(external_identifier) <> ''),
    source_release text,
    mapping_status text NOT NULL DEFAULT 'MATCHED'
        CHECK (mapping_status IN ('MATCHED','AMBIGUOUS','UNSUPPORTED','NOT_FOUND','RETIRED')),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    CHECK (source_release IS NULL OR btrim(source_release) <> '')
);
CREATE INDEX object_alias_lookup ON ref_core.object_alias(namespace, external_identifier);
CREATE INDEX object_alias_object ON ref_core.object_alias(object_id, namespace);

-- Representation and relationship records are append-only. Object lifecycle
-- transitions remain mutable through a separately audited service boundary.
CREATE FUNCTION ref_core.reject_immutable_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION '% is append-only', TG_TABLE_NAME USING ERRCODE = '55000';
END;
$$;

CREATE TRIGGER object_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.object_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER object_relationship_immutable
    BEFORE UPDATE OR DELETE ON ref_core.object_relationship
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER object_alias_immutable
    BEFORE UPDATE OR DELETE ON ref_core.object_alias
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();


-- Deferred checks allow the parent and its typed payload to be inserted in
-- one transaction, while rejecting incomplete/mismatched representations at
-- commit time.
CREATE FUNCTION ref_core.validate_representation_payload() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    payload_count integer;
    breakend_count integer;
    phase_component_count integer;
    event text;
BEGIN
    SELECT count(*) INTO payload_count FROM (
        SELECT representation_id FROM ref_core.sequence_edit_representation WHERE representation_id = NEW.representation_id
        UNION ALL SELECT representation_id FROM ref_core.sv_representation WHERE representation_id = NEW.representation_id
        UNION ALL SELECT representation_id FROM ref_core.cnv_representation WHERE representation_id = NEW.representation_id
        UNION ALL SELECT representation_id FROM ref_core.repeat_expansion_representation WHERE representation_id = NEW.representation_id
        UNION ALL SELECT representation_id FROM ref_core.haplotype_representation WHERE representation_id = NEW.representation_id
        UNION ALL SELECT representation_id FROM ref_core.gene_representation WHERE representation_id = NEW.representation_id
        UNION ALL SELECT representation_id FROM ref_core.genomic_region_representation WHERE representation_id = NEW.representation_id
        UNION ALL SELECT representation_id FROM ref_core.transcript_representation WHERE representation_id = NEW.representation_id
        UNION ALL SELECT representation_id FROM ref_core.protein_representation WHERE representation_id = NEW.representation_id
    ) AS typed_payloads;
    IF payload_count <> 1 THEN
        RAISE EXCEPTION 'representation % must have exactly one typed payload (found %)',
            NEW.representation_id, payload_count USING ERRCODE = '23514';
    END IF;

    SELECT event_type INTO event FROM ref_core.sv_representation
     WHERE representation_id = NEW.representation_id;
    IF FOUND THEN
        SELECT count(*) INTO breakend_count FROM ref_core.sv_breakend
         WHERE representation_id = NEW.representation_id;
        IF breakend_count = 0 AND NOT EXISTS (
            SELECT 1 FROM ref_core.sv_representation
             WHERE representation_id = NEW.representation_id
               AND interval_sequence_accession IS NOT NULL
        ) THEN
            RAISE EXCEPTION 'SV representation requires breakends or an interval'
                USING ERRCODE = '23514';
        END IF;
        IF breakend_count > 0 AND NOT (
            (event IN ('DELETION','DUPLICATION','INVERSION','TRANSLOCATION') AND breakend_count = 2)
            OR (event = 'INSERTION' AND breakend_count IN (1,2))
            OR (event = 'BREAKEND' AND breakend_count = 1)
            OR (event = 'OTHER' AND breakend_count >= 1)
        ) THEN
            RAISE EXCEPTION 'invalid breakend cardinality for SV event %', event
                USING ERRCODE = '23514';
        END IF;
    END IF;

    IF EXISTS (SELECT 1 FROM ref_core.haplotype_representation
               WHERE representation_id = NEW.representation_id) THEN
        SELECT count(*) INTO phase_component_count FROM ref_core.haplotype_component
         WHERE representation_id = NEW.representation_id;
        IF phase_component_count < 1 THEN
            RAISE EXCEPTION 'haplotype representation requires at least one component'
                USING ERRCODE = '23514';
        END IF;
    END IF;
    RETURN NULL;
END;
$$;

CREATE CONSTRAINT TRIGGER object_representation_payload_complete
    AFTER INSERT ON ref_core.object_representation
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION ref_core.validate_representation_payload();

CREATE TRIGGER sequence_edit_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.sequence_edit_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER sv_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.sv_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER sv_breakend_immutable
    BEFORE UPDATE OR DELETE ON ref_core.sv_breakend
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER cnv_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.cnv_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER repeat_expansion_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.repeat_expansion_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER haplotype_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.haplotype_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER haplotype_component_immutable
    BEFORE UPDATE OR DELETE ON ref_core.haplotype_component
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER gene_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.gene_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER genomic_region_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.genomic_region_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER transcript_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.transcript_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER protein_representation_immutable
    BEFORE UPDATE OR DELETE ON ref_core.protein_representation
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
