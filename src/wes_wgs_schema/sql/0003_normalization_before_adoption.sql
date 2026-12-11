-- A completed normalization may commit before clinical adoption.
-- Migration 0002 remains unchanged. These replacements remove only the
-- rejection of a current SUCCEEDED link while file_outcome is null.
-- BLOCKED and REJECTED still reject a current SUCCEEDED link.
-- ACCEPTED still requires a SUCCEEDED link of the cited execution.
-- file_outcome still requires a current evaluation.
-- Normalization does not write either clinical field.

CREATE OR REPLACE FUNCTION wes_wgs.analysis_pointers_at_commit()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    current_analysis UUID;
    selected UUID;
    latest UUID;
    current_evaluation UUID;
    outcome TEXT;
    extraction_status TEXT;
    extraction_artifact UUID;
    analysis_artifact UUID;
    latest_status TEXT;
    latest_analysis UUID;
    latest_extraction UUID;
    evaluation_analysis UUID;
    evaluation_execution UUID;
    evaluation_decision TEXT;
    evaluation_extraction UUID;
    execution_status TEXT;
    success_count INTEGER;
BEGIN
    SELECT selected_source_extraction_id, latest_parser_execution_id, current_evaluation_id, file_outcome
      INTO selected, latest, current_evaluation, outcome
    FROM wes_wgs.analysis
    WHERE analysis_id = NEW.analysis_id;
    IF selected IS NULL AND latest IS NULL AND current_evaluation IS NULL AND outcome IS NULL THEN
        RETURN NULL;
    END IF;
    SELECT source_artifact_id INTO analysis_artifact
    FROM wes_wgs.analysis_source
    WHERE analysis_id = NEW.analysis_id;
    IF selected IS NOT NULL THEN
        SELECT attempt.extraction_status, attempt.source_artifact_id
          INTO extraction_status, extraction_artifact
        FROM wes_wgs.source_extraction AS attempt
        WHERE attempt.source_extraction_id = selected;
        IF extraction_status IS DISTINCT FROM 'sealed'
           OR extraction_artifact IS DISTINCT FROM analysis_artifact THEN
            RAISE EXCEPTION 'selected extraction must be a sealed attempt of the analysis artifact';
        END IF;
    END IF;
    IF latest IS NOT NULL THEN
        SELECT execution.execution_status, execution.analysis_id, execution.source_extraction_id
          INTO latest_status, latest_analysis, latest_extraction
        FROM wes_wgs.parser_execution AS execution
        WHERE execution.parser_execution_id = latest;
        IF latest_analysis IS DISTINCT FROM NEW.analysis_id
           OR latest_status NOT IN ('completed', 'failed')
           OR latest_extraction IS DISTINCT FROM selected THEN
            RAISE EXCEPTION 'latest execution must be a terminal execution of the selected extraction';
        END IF;
    END IF;
    IF current_evaluation IS NULL THEN
        IF outcome IS NOT NULL THEN
            RAISE EXCEPTION 'file_outcome requires a current evaluation';
        END IF;
        RETURN NULL;
    END IF;
    SELECT evaluation.analysis_id, evaluation.parser_execution_id, evaluation.decision
      INTO evaluation_analysis, evaluation_execution, evaluation_decision
    FROM wes_wgs.analysis_acceptance_evaluation AS evaluation
    WHERE evaluation.analysis_acceptance_evaluation_id = current_evaluation;
    SELECT execution.execution_status, execution.source_extraction_id
      INTO execution_status, evaluation_extraction
    FROM wes_wgs.parser_execution AS execution
    WHERE execution.parser_execution_id = evaluation_execution;
    IF evaluation_analysis IS DISTINCT FROM NEW.analysis_id
       OR execution_status IS DISTINCT FROM 'completed'
       OR evaluation_extraction IS DISTINCT FROM selected
       OR outcome IS DISTINCT FROM evaluation_decision THEN
        RAISE EXCEPTION 'file_outcome must equal the current evaluation of the selected extraction';
    END IF;
    SELECT count(*) INTO success_count
    FROM wes_wgs.normalization_link
    WHERE analysis_id = NEW.analysis_id
      AND parser_execution_id = evaluation_execution
      AND normalization_status = 'SUCCEEDED';
    IF evaluation_decision = 'ACCEPTED' AND success_count < 1 THEN
        RAISE EXCEPTION 'ACCEPTED requires a SUCCEEDED link of the cited execution';
    END IF;
    IF evaluation_decision = 'BLOCKED' AND success_count <> 0 THEN
        RAISE EXCEPTION 'BLOCKED requires no SUCCEEDED link of the cited execution';
    END IF;
    IF evaluation_decision IN ('REJECTED') AND success_count <> 0 THEN
        RAISE EXCEPTION 'a current SUCCEEDED link cannot remain on REJECTED';
    END IF;
    current_analysis := NEW.analysis_id;
    RETURN NULL;
END;
$$;

CREATE OR REPLACE FUNCTION wes_wgs.succeeded_link_matches_file_outcome()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    target_analysis UUID;
    outcome TEXT;
    evaluation_execution UUID;
    success_count INTEGER;
BEGIN
    target_analysis := COALESCE(NEW.analysis_id, OLD.analysis_id);
    SELECT file_outcome INTO outcome
    FROM wes_wgs.analysis
    WHERE analysis_id = target_analysis;
    IF outcome IN ('BLOCKED', 'REJECTED')
       AND EXISTS (
            SELECT 1
            FROM wes_wgs.normalization_link
            WHERE analysis_id = target_analysis
              AND normalization_status = 'SUCCEEDED'
       ) THEN
        RAISE EXCEPTION 'a current SUCCEEDED link cannot remain when file_outcome is BLOCKED or REJECTED';
    END IF;
    IF outcome = 'ACCEPTED' THEN
        SELECT parser_execution_id INTO evaluation_execution
        FROM wes_wgs.analysis_acceptance_evaluation
        WHERE analysis_acceptance_evaluation_id = (
            SELECT current_evaluation_id FROM wes_wgs.analysis WHERE analysis_id = target_analysis
        );
        SELECT count(*) INTO success_count
        FROM wes_wgs.normalization_link
        WHERE analysis_id = target_analysis
          AND parser_execution_id = evaluation_execution
          AND normalization_status = 'SUCCEEDED';
        IF success_count < 1 THEN
            RAISE EXCEPTION 'ACCEPTED requires a SUCCEEDED link of the cited execution';
        END IF;
    END IF;
    RETURN NULL;
END;
$$;
