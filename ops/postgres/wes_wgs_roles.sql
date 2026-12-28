-- Cluster-level role bootstrap for the WES/WGS normalization boundary.
-- Run once as a PostgreSQL cluster administrator after reviewing the target.
-- This creates a NOLOGIN group only; map the actual service login explicitly
-- with GRANT genomiq_wes_wgs_runtime TO <service_login>.
-- The runtime group has schema USAGE only and no direct table/sequence DML.
-- The runtime group receives EXECUTE on the single SECURITY DEFINER writer only.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'genomiq_wes_wgs_runtime') THEN
        CREATE ROLE genomiq_wes_wgs_runtime NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;
    END IF;
END;
$$;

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
