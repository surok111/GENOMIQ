-- Canonical identity index and namespaced external cross-references.
-- Canonical bytes are retained and compared on every digest-key lookup.
CREATE TABLE ref_core.canonical_identity (
    identity_id uuid PRIMARY KEY,
    representation_id uuid NOT NULL,
    object_id uuid NOT NULL,
    object_type text NOT NULL,
    profile_id text NOT NULL CHECK (btrim(profile_id) <> ''),
    canonical_key text NOT NULL CHECK (
        canonical_key ~ '^genomiq:c14n:v[0-9]+:sha256:[0-9a-f]{64}$'
    ),
    canonical_bytes bytea NOT NULL CHECK (octet_length(canonical_bytes) > 0),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    FOREIGN KEY (representation_id, object_id, object_type)
        REFERENCES ref_core.object_representation(representation_id, object_id, object_type)
        ON DELETE RESTRICT,
    UNIQUE (representation_id, profile_id)
);
CREATE INDEX canonical_identity_lookup
    ON ref_core.canonical_identity(profile_id, object_type, canonical_key);
CREATE INDEX canonical_identity_object_history
    ON ref_core.canonical_identity(object_id, profile_id, created_at);

CREATE TABLE ref_core.external_cross_reference (
    cross_reference_id uuid PRIMARY KEY,
    object_id uuid NOT NULL REFERENCES ref_core.genomic_object(object_id) ON DELETE RESTRICT,
    source_namespace text NOT NULL CHECK (btrim(source_namespace) <> ''),
    supplied_identifier text NOT NULL CHECK (btrim(supplied_identifier) <> ''),
    normalized_identifier text,
    source_release text,
    mapping_status text NOT NULL CHECK (mapping_status IN (
        'CONFIRMED', 'PENDING', 'AMBIGUOUS', 'REJECTED', 'UNRESOLVED'
    )),
    evidence jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(evidence) = 'object'),
    retrieved_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    CHECK (normalized_identifier IS NULL OR btrim(normalized_identifier) <> ''),
    CHECK (source_release IS NULL OR btrim(source_release) <> '')
);
-- Deliberately non-unique: source identifiers can have one-to-many mappings.
CREATE INDEX external_cross_reference_lookup
    ON ref_core.external_cross_reference(source_namespace, supplied_identifier, source_release);
CREATE INDEX external_cross_reference_object
    ON ref_core.external_cross_reference(object_id, source_namespace);

-- Identity records and source mappings are historical evidence, not mutable state.
CREATE TRIGGER canonical_identity_immutable
    BEFORE UPDATE OR DELETE ON ref_core.canonical_identity
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
CREATE TRIGGER external_cross_reference_immutable
    BEFORE UPDATE OR DELETE ON ref_core.external_cross_reference
    FOR EACH ROW EXECUTE FUNCTION ref_core.reject_immutable_mutation();
