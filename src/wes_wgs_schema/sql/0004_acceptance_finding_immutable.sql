-- Acceptance findings are append-only.
-- Migrations 0001, 0002, and 0003 are unchanged.
-- INSERT stays allowed. The catalog check on finding_code stays in place.

CREATE FUNCTION wes_wgs.reject_acceptance_finding_update()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'an acceptance finding is immutable';
END;
$$;

CREATE TRIGGER analysis_acceptance_finding_immutable
    BEFORE UPDATE OR DELETE ON wes_wgs.analysis_acceptance_finding
    FOR EACH ROW
    EXECUTE PROCEDURE wes_wgs.reject_acceptance_finding_update();
