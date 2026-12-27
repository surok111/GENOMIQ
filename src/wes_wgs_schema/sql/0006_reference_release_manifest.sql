-- The original reference manifest is a fixed, database-reconstructed format.
-- Keep it intact and attach the separately versioned release envelope.
CREATE TABLE wes_wgs.reference_release_manifest (
    release_id TEXT PRIMARY KEY CHECK (release_id ~ '^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$'),
    reference_sequence_id UUID NOT NULL UNIQUE
        REFERENCES wes_wgs.reference_sequence(reference_sequence_id),
    schema_version TEXT NOT NULL CHECK (schema_version = 'genomiq-reference-release/1'),
    manifest_text TEXT NOT NULL,
    content_sha256 TEXT NOT NULL CHECK (content_sha256 ~ '^[0-9a-f]{64}$'),
    approval_policy_id TEXT NOT NULL
        CHECK (approval_policy_id ~ '^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$'),
    CHECK (content_sha256 = encode(public.digest(convert_to(manifest_text, 'UTF8'), 'sha256'), 'hex'))
);

-- Check the release envelope against the existing immutable reference rows.
-- Publisher approval is an application/operator boundary, not a SQL assertion.
CREATE FUNCTION wes_wgs.check_reference_release_manifest()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    doc JSONB;
    ref wes_wgs.reference_sequence%ROWTYPE;
    c JSONB;
    stored wes_wgs.reference_contig%ROWTYPE;
    aliases JSONB;
BEGIN
    doc := NEW.manifest_text::jsonb;
    SELECT * INTO STRICT ref FROM wes_wgs.reference_sequence
        WHERE reference_sequence_id = NEW.reference_sequence_id FOR UPDATE;
    IF doc->>'schema_version' IS DISTINCT FROM NEW.schema_version
       OR doc->>'release_id' IS DISTINCT FROM NEW.release_id
       OR doc->>'assembly' IS DISTINCT FROM ref.assembly
       OR doc->>'release_id' IS DISTINCT FROM ref.dataset_name
       OR doc->>'source_version' IS DISTINCT FROM ref.dataset_version
       OR jsonb_typeof(doc->'contigs') IS DISTINCT FROM 'array' THEN
        RAISE EXCEPTION 'release manifest does not match reference identity';
    END IF;
    IF jsonb_array_length(doc->'contigs') <> ref.contig_count
       OR (SELECT count(*) FROM wes_wgs.reference_contig
           WHERE reference_sequence_id = NEW.reference_sequence_id) <> ref.contig_count
       OR (SELECT count(DISTINCT value->>'name') FROM jsonb_array_elements(doc->'contigs')) <> ref.contig_count THEN
        RAISE EXCEPTION 'release manifest contig inventory mismatch';
    END IF;
    FOR c IN SELECT value FROM jsonb_array_elements(doc->'contigs') LOOP
        SELECT * INTO stored FROM wes_wgs.reference_contig
            WHERE reference_sequence_id = NEW.reference_sequence_id AND contig_name = c->>'name';
        IF NOT FOUND THEN
            RAISE EXCEPTION 'release manifest contains unknown contig';
        END IF;
        SELECT coalesce(jsonb_agg(alias ORDER BY alias COLLATE "C"), '[]'::jsonb) INTO aliases
            FROM wes_wgs.reference_contig_alias
            WHERE reference_sequence_id = NEW.reference_sequence_id AND contig_name = stored.contig_name;
        IF c->>'length' IS DISTINCT FROM stored.contig_length::text
           OR c->>'sha256' IS DISTINCT FROM stored.sequence_sha256::text
           OR c->>'checksum_algorithm' IS DISTINCT FROM 'sha256'
           OR c->>'mitochondrial' IS DISTINCT FROM stored.mitochondrial::text
           OR c->'aliases' IS DISTINCT FROM aliases THEN
            RAISE EXCEPTION 'release manifest contig metadata mismatch';
        END IF;
    END LOOP;
    RETURN NEW;
END;
$$;

CREATE TRIGGER reference_release_manifest_check
    BEFORE INSERT ON wes_wgs.reference_release_manifest
    FOR EACH ROW EXECUTE PROCEDURE wes_wgs.check_reference_release_manifest();

CREATE TRIGGER reference_release_manifest_immutable
    BEFORE UPDATE OR DELETE ON wes_wgs.reference_release_manifest
    FOR EACH ROW EXECUTE PROCEDURE wes_wgs.reject_reference_update();

-- The legacy tables permit inserts after registration. Seal membership once a
-- release is bound, using the same parent lock as the binding trigger.
CREATE FUNCTION wes_wgs.reject_sealed_reference_insert()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM 1 FROM wes_wgs.reference_sequence
        WHERE reference_sequence_id = NEW.reference_sequence_id FOR UPDATE;
    IF EXISTS (SELECT 1 FROM wes_wgs.reference_release_manifest
               WHERE reference_sequence_id = NEW.reference_sequence_id) THEN
        RAISE EXCEPTION 'reference release membership is sealed';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER reference_release_contig_sealed
    BEFORE INSERT ON wes_wgs.reference_contig
    FOR EACH ROW EXECUTE PROCEDURE wes_wgs.reject_sealed_reference_insert();
CREATE TRIGGER reference_release_alias_sealed
    BEFORE INSERT ON wes_wgs.reference_contig_alias
    FOR EACH ROW EXECUTE PROCEDURE wes_wgs.reject_sealed_reference_insert();
