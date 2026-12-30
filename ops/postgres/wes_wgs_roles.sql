-- Cluster-level role bootstrap for the WES/WGS normalization boundary.
-- Run once as a PostgreSQL cluster administrator after reviewing the target.
-- This creates a NOLOGIN group only; map the actual service login explicitly
-- with GRANT genomiq_wes_wgs_runtime TO <service_login>.
-- The runtime group has schema USAGE only and no direct table/sequence DML.
-- A separate NOLOGIN, non-superuser owner holds the writer's table DML.
-- Runtime receives EXECUTE only; never grant the owner role to service logins.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'genomiq_wes_wgs_runtime') THEN
        CREATE ROLE genomiq_wes_wgs_runtime NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'genomiq_wes_wgs_writer_owner') THEN
        CREATE ROLE genomiq_wes_wgs_writer_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;
    END IF;
END;
$$;

GRANT USAGE ON SCHEMA wes_wgs TO genomiq_wes_wgs_writer_owner;
GRANT SELECT, INSERT ON TABLE
    wes_wgs.semantic_edit_v1,
    wes_wgs.edit_context_v1,
    wes_wgs.normalization_request_v2,
    wes_wgs.normalization_attempt_v2
TO genomiq_wes_wgs_writer_owner;

-- SELECT is limited to rows needed by the existing lineage and integrity
-- triggers. The writer owner receives no DML on source or reference tables.
GRANT SELECT ON TABLE
    wes_wgs.analysis,
    wes_wgs.parser_execution,
    wes_wgs.source_extraction,
    wes_wgs.source_record,
    wes_wgs.source_allele,
    wes_wgs.parser_allele_interpretation,
    wes_wgs.reference_release_manifest,
    wes_wgs.reference_sequence,
    wes_wgs.reference_contig,
    wes_wgs.reference_contig_alias,
    wes_wgs.reference_validation,
    wes_wgs.reference_validation_record,
    wes_wgs.reference_validation_allele
TO genomiq_wes_wgs_writer_owner;

ALTER FUNCTION wes_wgs.persist_normalization_v2(
    wes_wgs.semantic_edit_v1, wes_wgs.edit_context_v1,
    wes_wgs.normalization_request_v2, wes_wgs.normalization_attempt_v2
) OWNER TO genomiq_wes_wgs_writer_owner;

GRANT USAGE ON SCHEMA wes_wgs TO genomiq_wes_wgs_runtime;

REVOKE ALL ON TABLE
    wes_wgs.semantic_edit_v1,
    wes_wgs.edit_context_v1,
    wes_wgs.normalization_request_v2,
    wes_wgs.normalization_attempt_v2
FROM genomiq_wes_wgs_runtime;

REVOKE ALL ON ALL SEQUENCES IN SCHEMA wes_wgs FROM genomiq_wes_wgs_runtime;

GRANT EXECUTE ON FUNCTION wes_wgs.persist_normalization_v2(
    wes_wgs.semantic_edit_v1, wes_wgs.edit_context_v1,
    wes_wgs.normalization_request_v2, wes_wgs.normalization_attempt_v2
) TO genomiq_wes_wgs_runtime;
