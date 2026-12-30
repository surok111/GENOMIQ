# P5/P6 execution readiness — normalization persistence and ingestion

## Purpose

This document is a handoff contract for the engineering owner before implementation of P5/P6. It narrows the work to persistence of the existing GN-edit/1 result and its controlled execution from the current WES/WGS ingestion architecture.

It is not authorization to implement haplotype-aware normalization, SPDI/VOCA, VRS Full Justification, liftover, clinical interpretation, or clinical adoption. Those require separate scientific and architectural scope.

## Baseline inspected

Repository: `surok111/GENOMIQ`  
Default branch at handoff: `main`  
Baseline commit: `7b2d530a49fb97d8ddb9111e8bb275ddf67c348f` — `Fix WES/WGS ingestion on current schema`.

The baseline already contains:

- Immutable source artifact and sealed source extraction publication through `publish_extraction()`.
- Parser execution against a selected sealed extraction through `run_parser()`.
- Source byte identity checks before and after ingestion/parsing.
- Execution-scoped parser interpretations, separate from immutable source rows.
- Reference release manifest, verified read-only FASTA/FAI access, and explicit reference validation.
- GN-edit/1 pure contracts, semantic identity/request fingerprinting, normalization core, projections, and in-memory attempt history.

The baseline does **not** yet contain:

- Installed v2 normalization persistence tables or a database writer for GN-edit/1 outcomes.
- Persistent semantic identity resolution and request replay.
- A normalization coordinator called from ingestion.
- Automatic normalization after parser completion.

The parser profile in `src/wes_wgs_ingest/execute.py` explicitly records `reference-validation=not-run` and `normalization=not-run`. The ingestion result in `persist.py` still defaults to `normalization_status="not_run"` and `analysis_ready=False`. Treat this as the current runtime boundary unless later commits prove otherwise.

## Scope of P5

**Current branch evidence (2026-12-28):** PostgreSQL 16 PR workflow #89 (commit `1209d90252e5e1bf7535491289fc869305219a56`) and #90 (commit `2dec01bd522ce29f05fe905776a13ac8b3cd47b3`) both completed successfully. #88 failed on a stale migration-list assertion, which was corrected. These CI results verify the repository test suite, not a production deployment or real service-login mapping.

### P5-02 — Forward migration and integrity boundary

Owner authorization to implement the additive P5-01 design and use the following engineering defaults was given on 2026-12-28. These defaults govern implementation; they do not replace the organisation's formal data-governance, security or retention approval:
- **D08:** keep the legacy ingestion API/CLI behavior unchanged; normalization is introduced through a separate versioned v2 entry point. Do not silently adapt or cut over legacy callers. P6-02 inventories callers and performs an announced, tested cutover. The known legacy persistence writer remains unsupported against schema 0002+ and is not repaired by restoring removed columns.
- **D10:** retain exact canonical request bytes and the complete versioned outcome/trace for the lifetime of the owning analysis; no automatic expiry or payload logging. Read access is limited to the database owner and the future trusted normalization service. Deletion, if legally required, is a separately audited retention operation that removes the request/attempt evidence as one unit. After an authorized purge, exact replay is unavailable; a new request requires recoverable source bytes and a new request ID. This is a conservative technical default, not a claim of regulatory compliance or a substitute for the organisation's statutory retention schedule.
- **Role model:** keep migration execution under the database deployment owner; use a dedicated non-login runtime group mapped to the actual service login during deployment. The runtime group receives no direct DML on evidence tables. P5-03 will expose only a narrow trusted write operation; until then no application writer is enabled. No guessed login, password, production role membership or grant is created.
Migration 0007, the non-login runtime-group bootstrap and restricted-role bypass test are in the execution branch. PostgreSQL 16 PR workflows #89 and #90 completed successfully. Production login mapping and deployment remain environment-specific.

Implementation must be additive. Do not edit or checksum-rewrite migrations 0001–0006. Do not restore removed source-row state columns. Do not weaken existing 0002/0003 triggers or route normalization through clinical evaluation/adoption tables.

Acceptance evidence (repository implementation verified; deployment binding remains environment-specific):

- Clean install and upgrade from the current schema head; repeatability.
- Existing source, extraction, parser, validation, evaluation, and observation rows remain unchanged.
- Foreign-key and check-constraint negative tests.
- Restricted-role direct-write bypass test against a disposable instance of the dedicated non-login runtime group; actual production login membership remains a deployment step.
- Rollback and migration repeatability tests on disposable PostgreSQL.
- No successful normalization row can exist without the required completed reference validation and exact source lineage.

Migration 0007 is additive and revokes PUBLIC DML on the new v2 tables. `ops/postgres/wes_wgs_roles.sql` creates only a dedicated NOLOGIN runtime group; it grants schema USAGE and explicitly revokes direct table/sequence access. The disposable-role test verifies direct INSERT is denied. No production login membership is guessed or created. P5-02's repository-side schema and bypass-test work is implemented; production role mapping remains a deployment gate. P5-03 must add the trusted write operation before any application writes can be enabled.

### P5-03 — Persistent semantic resolution and replay

Implement the database boundary only after P5-02 is approved and installed.

Requirements:

- Persist exact versioned request bytes and their digest; do not reconstruct identity bytes from JSONB.
- Resolve semantic identity using the exact GN-edit/1 byte contract and compare the complete semantic tuple after digest matches.
- Persist source-specific request and immutable attempt history separately from shared semantic identity.
- Make retry a new attempt with explicit retry lineage; never overwrite prior attempts.
- Reject changed request bytes under an existing request identity.
- Resolve concurrent requests safely with database uniqueness and conflict-safe reread.
- Commit identity, request, attempt, diagnostics, and transformation trace atomically.
- Preserve non-success outcomes without creating a successful semantic edit.
- Do not write clinical acceptance, adoption, observation, or file outcome.

Acceptance evidence:

- Database round-trip tests for success and non-success outcomes.
- Replay tests for identical and changed requests.
- Two-connection concurrency tests for the same semantic edit and distinct source requests.
- Forced failure tests proving no partial success rows remain.
- Exact serialization/version golden tests.

## Scope of P6

### P6-01 — Versioned normalization coordinator

Add a separate coordinator that runs after a completed parser execution and before any clinical evaluation or adoption workflow.

Expected input is an analysis, its selected sealed extraction, completed parser execution, an explicit registered reference release, and a versioned normalization profile.

Expected flow:

1. Load immutable source and parser interpretation rows for the selected execution.
2. Resolve the exact registered reference release and verified sequence access.
3. Validate each eligible source ALT against the actual reference.
4. Invoke the existing GN-edit/1 pure normalization core.
5. Persist each request and outcome through the approved P5 writer.
6. Aggregate per-allele outcomes into a run summary.
7. Persist immutable run/attempt provenance and return explicit status.

The coordinator must not be embedded inside parsing, must not mutate source records, and must not make clinical decisions.

Required statuses must distinguish at least: pending, running, completed, completed-with-limitations, partially-completed, blocked, failed, and unsupported. A run must never be reported as fully normalized when eligible alleles were skipped or failed.

The first release is limited to the already implemented GN-edit/1 support envelope: precise SNVs and pure 1–50 bp insertions/deletions with verified reference context. Unsupported alleles remain visible with explicit reasons. Do not silently atomize MNPs or complex alleles.

Acceptance evidence:

- End-to-end disposable-PostgreSQL test from sealed extraction through parser, validation, normalization and persistent outcome.
- Mixed supported/unsupported ALT test preserving original ALT indices and GT.
- Missing reference, REF mismatch, ambiguous sequence, and resource mutation tests.
- Interrupted run, retry, idempotent replay, and concurrent invocation tests.
- Source immutability assertions.
- Proof that normalization does not create clinical evaluation, observation, acceptance, adoption, or clinical file outcome.

### P6-02 — Legacy entry-point compatibility

Inventory all callers of `persist.py` and `__main__.py` before changing their behavior.

The ingestion redesign in commit `7b2d530` uses the current extraction/parser APIs. Do not reintroduce the historical writer contract that depended on columns removed by migration 0002. Decide explicitly whether a legacy API is retained through a separately tested adapter or deprecated through a versioned cutover. Preserve caller-visible batch/progress, interruption, cleanup, and recovery semantics where they are part of the supported interface.

## Required implementation order

1. Owner authorization for the additive P5-01 schema and technical D08/D10 defaults has been received; apply and test the dedicated runtime-group boundary.
2. Complete and verify P5-02 additive migration and restricted write boundary.
3. Implement and test P5-03 atomic identity resolution and replay.
4. Implement P6-01 coordinator over the existing extraction/parser/reference APIs.
5. Inventory and resolve P6-02 legacy entry points.
6. Run P7 conformance and end-to-end database regression before any rollout.

A coordinator mock or in-memory persistence substitute is not completion evidence.

## Explicit exclusions

This P5/P6 handoff does not implement:

- Haplotype-aware multi-variant normalization.
- SPDI/VOCA contextual normalization.
- GA4GH VRS identifiers or Full Justification.
- GRCh37/GRCh38 liftover or cross-assembly equivalence.
- CNV/SV normalization.
- Clinical classification, phenotype matching, prioritization, reporting, or adoption.
- Production rollout or claims of clinical readiness.

These remain separately scoped follow-on work. Do not mark them complete as a side effect of P5/P6.

## Completion report

For each of P5-02, P5-03, P6-01, and P6-02, report COMPLETE, PARTIAL, BLOCKED, or NOT STARTED. Include commit SHA, migration IDs, exact test commands, PostgreSQL version, test counts, concurrency evidence, known limits, and links to the changed files. Never report a test as passed unless it was executed.
