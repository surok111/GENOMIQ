-- Forward-only lookup support for snapshot versions.
-- Adds an index. Does not rewrite knowledge-base rows.

CREATE INDEX IF NOT EXISTS kb_version_snapshot_idx
    ON kb_version (snapshot_version_id);
