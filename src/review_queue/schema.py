"""PostgreSQL review queue.

Created with the knowledge-base migration and by ingestion. The migration
drops and reloads the clinical tables; it does not drop ``pending_changes``.
"""

PENDING_CHANGES_SQL = """
CREATE TABLE IF NOT EXISTS pending_changes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source TEXT NOT NULL CHECK (source IN ('clinvar', 'cpic')),
    source_record_id TEXT NOT NULL,
    change_type TEXT NOT NULL CHECK (change_type IN ('insert', 'update', 'delete', 'conflict')),
    before_json JSONB,
    after_json JSONB,
    diff_json JSONB NOT NULL,
    risk_score NUMERIC NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (review_status IN ('pending', 'approved', 'rejected', 'auto_accepted')),
    content_sha256 CHAR(64) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    reviewer_id TEXT,
    reviewed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS pending_changes_review_status_idx
    ON pending_changes (review_status);

CREATE INDEX IF NOT EXISTS pending_changes_risk_score_idx
    ON pending_changes (risk_score DESC);

CREATE UNIQUE INDEX IF NOT EXISTS pending_changes_open_dedup
    ON pending_changes (source, source_record_id, content_sha256)
    WHERE review_status IN ('pending', 'auto_accepted');
"""


def ensure_review_schema(conn) -> None:
    """Create the review queue when it is missing. Does not touch existing rows."""
    import psycopg

    try:
        conn.execute(PENDING_CHANGES_SQL)
    except psycopg.Error as exc:
        raise RuntimeError("Could not create pending_changes") from exc
