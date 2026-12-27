"""Immutable knowledge-base versions.

The live ``kb_*`` tables stay the current clinical store. This schema does not
drop or rewrite them. A version points at one snapshot of those tables and at
the source records published in that version.
"""

KB_VERSION_SQL = """
CREATE TABLE IF NOT EXISTS kb_version (
    id UUID PRIMARY KEY,
    version_number BIGINT NOT NULL UNIQUE,
    parent_version_id UUID REFERENCES kb_version(id),
    snapshot_version_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    published_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    reviewer_id TEXT,
    kind TEXT NOT NULL CHECK (kind IN ('baseline', 'publication', 'rollback')),
    source TEXT,
    source_record_id TEXT,
    pending_change_id UUID UNIQUE,
    rolled_back_to UUID,
    content_sha256 CHAR(64)
);

CREATE TABLE IF NOT EXISTS kb_current (
    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
    version_id UUID NOT NULL REFERENCES kb_version(id)
);

CREATE TABLE IF NOT EXISTS kb_audit (
    id UUID PRIMARY KEY,
    version_id UUID NOT NULL REFERENCES kb_version(id),
    action TEXT NOT NULL,
    reviewer_id TEXT,
    source TEXT,
    source_record_id TEXT,
    entity_type TEXT NOT NULL,
    entity_key TEXT NOT NULL,
    change_type TEXT,
    before_json JSONB,
    after_json JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS kb_audit_version_idx ON kb_audit (version_id, created_at);

CREATE TABLE IF NOT EXISTS kb_snapshot_entity (
    version_id UUID NOT NULL REFERENCES kb_version(id),
    entity_type TEXT NOT NULL CHECK (
        entity_type IN ('group', 'gene', 'section', 'genotype', 'pgx', 'recommendation')
    ),
    entity_id TEXT NOT NULL,
    payload JSONB NOT NULL,
    PRIMARY KEY (version_id, entity_type, entity_id)
);

CREATE TABLE IF NOT EXISTS kb_published_record (
    version_id UUID NOT NULL REFERENCES kb_version(id),
    source TEXT NOT NULL,
    source_record_id TEXT NOT NULL,
    change_type TEXT NOT NULL,
    present BOOLEAN NOT NULL,
    payload JSONB,
    content_sha256 CHAR(64) NOT NULL,
    PRIMARY KEY (version_id, source, source_record_id)
);

ALTER TABLE pending_changes ADD COLUMN IF NOT EXISTS base_version_id UUID;
"""


def ensure_version_schema(conn) -> None:
    """Create version tables when they are missing. Does not touch ``kb_*`` rows.

    Existing tables are left alone. Repeating the ``ALTER TABLE`` inside an open
    transaction would lock ``pending_changes`` until that transaction commits.
    """
    import psycopg

    with conn.cursor() as cur:
        cur.execute("SELECT to_regclass(format('%I.kb_current', current_schema()))")
        ready = cur.fetchone()[0] is not None
        if ready:
            cur.execute(
                """
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'pending_changes'
                  AND column_name = 'base_version_id'
                """
            )
            ready = cur.fetchone() is not None
    if ready:
        return
    try:
        conn.execute(KB_VERSION_SQL)
    except psycopg.Error as exc:
        raise RuntimeError("Could not create knowledge-base version tables") from exc
