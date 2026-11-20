-- Baseline knowledge-base schema.
-- Forward-only: creates missing tables and indexes. Does not remove tables
-- or load clinical rows.

CREATE TABLE IF NOT EXISTS kb_groups (
    id            BIGSERIAL PRIMARY KEY,
    ord           INTEGER NOT NULL,
    group_name    TEXT NOT NULL,
    source_file   TEXT,
    intro         TEXT,
    interactions  JSONB NOT NULL DEFAULT '[]'::jsonb
);

CREATE TABLE IF NOT EXISTS kb_genes (
    id          BIGSERIAL PRIMARY KEY,
    group_id    BIGINT NOT NULL REFERENCES kb_groups(id) ON DELETE CASCADE,
    ord         INTEGER NOT NULL,
    gene_num    INTEGER,
    gene_name   TEXT NOT NULL,
    header      TEXT NOT NULL,
    intro       TEXT
);

CREATE TABLE IF NOT EXISTS kb_sections (
    id         BIGSERIAL PRIMARY KEY,
    gene_id    BIGINT NOT NULL REFERENCES kb_genes(id) ON DELETE CASCADE,
    ord        INTEGER NOT NULL,
    code       TEXT,
    title      TEXT,
    body_text  TEXT
);

CREATE TABLE IF NOT EXISTS kb_genotypes (
    id          BIGSERIAL PRIMARY KEY,
    section_id  BIGINT NOT NULL REFERENCES kb_sections(id) ON DELETE CASCADE,
    table_ord   INTEGER NOT NULL,
    row_ord     INTEGER NOT NULL,
    headers     JSONB NOT NULL,
    genotype    TEXT,
    phenotype   TEXT,
    risk        TEXT,
    acmg        TEXT,
    row_data    JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS kb_pgx (
    id          BIGSERIAL PRIMARY KEY,
    section_id  BIGINT NOT NULL REFERENCES kb_sections(id) ON DELETE CASCADE,
    table_ord   INTEGER NOT NULL,
    row_ord     INTEGER NOT NULL,
    headers     JSONB NOT NULL,
    row_data    JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS kb_recommendations (
    id          BIGSERIAL PRIMARY KEY,
    section_id  BIGINT NOT NULL REFERENCES kb_sections(id) ON DELETE CASCADE,
    ord         INTEGER NOT NULL,
    body        TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS kb_genes_name_idx ON kb_genes (gene_name);
CREATE INDEX IF NOT EXISTS kb_genotypes_gt_idx ON kb_genotypes (genotype);
CREATE INDEX IF NOT EXISTS kb_genotypes_section_idx ON kb_genotypes (section_id, table_ord, row_ord);
CREATE INDEX IF NOT EXISTS kb_pgx_section_idx ON kb_pgx (section_id, table_ord, row_ord);

CREATE TABLE IF NOT EXISTS clinvar_staging (
    clinvar_variation_id BIGINT PRIMARY KEY,
    rcv_accession TEXT,
    gene_symbol TEXT,
    gene_id INTEGER,
    clinical_significance TEXT,
    content_sha256 CHAR(64),
    raw_payload JSONB,
    source_retrieved_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS cpic_guideline (
    id                 BIGINT PRIMARY KEY,
    version            INTEGER NOT NULL,
    clinpgxid          TEXT,
    name               TEXT,
    url                TEXT,
    publication_pmid   TEXT,
    publication_year   INTEGER,
    raw_payload        JSONB NOT NULL,
    source_retrieved_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS cpic_recommendation (
    recommendationid   BIGINT PRIMARY KEY,
    lookupkey          JSONB,
    drugname           TEXT,
    guidelinename      TEXT,
    guidelineurl       TEXT,
    raw_payload        JSONB NOT NULL,
    source_retrieved_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS cpic_recommendation_drug_idx
    ON cpic_recommendation (drugname);
CREATE INDEX IF NOT EXISTS cpic_recommendation_guideline_idx
    ON cpic_recommendation (guidelinename);

CREATE TABLE IF NOT EXISTS cpic_drug_sync (
    drugname   TEXT PRIMARY KEY,
    synced_at  TIMESTAMPTZ NOT NULL
);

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
