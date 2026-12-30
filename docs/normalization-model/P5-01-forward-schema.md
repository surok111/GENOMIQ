# P5-01 forward schema review

## Status and scope

**Partially complete; additive schema authorized.** The owner authorized implementation of this additive design on 2026-12-28. Migration 0007 now installs the v2 semantic identity, context, request and attempt tables. P5-02 remains partial until CI evidence, populated-schema preservation, actual runtime-role bypass tests and least-privilege grants are verified. No application writer or legacy data conversion is enabled. P5-03 owns atomic semantic resolution and replay. P0-02 and D08/D10 remain open.

## Current evidence

0001 introduced source and legacy variant/link rows. 0002 deliberately
removed record and allele processing states from source rows, moved them
to execution-scoped interpretations, and required source extraction and
lineage. Its preflight refuses populated source/link/observation/variant
tables and non-null file outcomes. It does not backfill them. 0003 allows
normalization success before clinical adoption but still requires an
evaluation for a file outcome. 0004 and 0005 preserve additional acceptance
and file-rejection evidence. 0006 binds a versioned release manifest to
immutable reference rows and seals membership. Migration checksums must
remain unchanged.

The legacy writer in `persist.py` still inserts and updates removed
`source_record.record_state`, genotype columns and
`source_allele.allele_state`. Its inserts also lack the required extraction
identity, and it writes `analysis.file_outcome` without the evaluation
required by 0003. The failing round-trip test expects this old batch
publication contract. Reinstating columns would conflate raw source with
multiple parser executions and would not repair the other constraints.
The existing extraction/parser/evaluation APIs have different ownership
and commit boundaries. A transparent replacement would change interruption,
batch callback, recovery and adoption behavior.

Owner-approved technical default (D08): retain the legacy ingestion API/CLI
contract unchanged and introduce normalization only through a separate
versioned v2 entry point. Do not silently adapt or cut over callers. P6-02
must inventory callers and deliver an announced, tested migration before any
retirement. P6-01 owns new orchestration. The legacy writer remains
unsupported against schema 0002+; do not restore removed columns to make its
old round-trip test pass.

## Relationships and ownership

Existing tables stay authoritative for source and reference evidence.
New v2 names below describe additive relations installed by migration 0007; legacy tables remain unchanged.

| Entity | Identity and ownership | Relationships and lifetime |
| --- | --- | --- |
| Reference release | Existing release ID and reference sequence UUID. Reference registration owns the immutable manifest, contigs and aliases. | 0006 binds manifest digest and sequence membership. Verified file access is separate from SQL metadata. Retain while cited. |
| Source artifact / extraction | Existing artifact UUID and extraction UUID, with content digest and extraction profile. Extraction owns publication. | Artifact → extraction → record. One sealed extraction per artifact/profile. Original bytes are external. A digest alone does not provide recovery. |
| Source record / allele | Existing record UUID and allele UUID. Record is unique by extraction and line and an allele by record and original one-based ALT index. | Raw line and fields are immutable evidence. Unsupported tokens and gaps remain visible. No per-execution state belongs on these rows. |
| Parser interpretation | Existing parser execution plus record or allele UUID. Parser owns classification and GT state. | Composite FKs bind execution, artifact, extraction and source. Each execution has its own interpretation. Completed evidence is retained. |
| ALT projection | P4 view keyed by source record and original ALT index, with parser context when read. No new table. | Derive from the original joint record and pinned header definitions. GT, phase, ploidy, A/R/G, PL and GQ remain recoverable in the source. Unknown or invalid fields remain raw. |
| Semantic edit | Proposed immutable identity row keyed by GN-edit/1 key, with unique full tuple (profile, complete sequence SHA-256, start, end, replacement). Service allocates any surrogate ID. | Same sequence and tuple can be shared across releases. Deleted bases are implied by the verified sequence. Never infer identity from build or a legacy key. |
| Contextual representation | Proposed immutable membership of semantic key, registered reference sequence and canonical contig. Unique on those three fields. | Composite FK to reference contig and FK to semantic edit. Require the contig digest to match the semantic tuple. Bounds and reference witness must be verified. No cross-reference mapping is implied. |
| Request | Proposed immutable row keyed by (analysis UUID, request ID). Store P3 canonical bytes and fingerprint, source/extraction/parser/allele lineage and optional validation and reference membership. | FKs to the existing analysis, parser interpretation, extraction and validation where supplied. Request ID is not a semantic key. Conflicting bytes under the same key are rejected. |
| Attempt and evidence | Proposed immutable row with unique caller-supplied attempt ID and unique (analysis, request ID). Retain P3 versioned outcome JSON, status, optional contextual representation and optional retry-of ID. | FK to request. The retry FK to a prior attempt with equal request fingerprint and different request ID. Store diagnostics and ordered trace in the outcome rather than independently mutable copies. Non-success has no representation. |
| Operational pointers | Existing analysis selection and evaluation pointers remain owned by their existing workflows. | Normalization does not write file outcome, acceptance or observation. No new mutable current-result flag is proposed. |

The source locator includes artifact, parser execution, record, allele and
ALT index. Composite FKs must prevent mixing those identities, including
analysis and extraction membership. Use existing candidate keys where
available and add only necessary candidate keys in P5-02. A supplied
validation must belong to the same parser execution. A successful result
also requires completed validation for the exact release and allele, a
sealed release manifest, and source REF verification. A failure may retain
a conflicting reference as evidence without asserting success. Missing
validation or reference is represented by null, never a fabricated ID.
Unknown database IDs are rejected at the persistence boundary.

## Integrity and identity

Use the exact P3 bytes in `identity.py` and outcome schema
`genomiq-normalization-outcome/1` from `edit.py`. Do not reserialize JSONB
to recover fingerprint bytes. Store canonical request bytes and verify
their SHA-256 and namespace. Compare bytes after a digest match. Store
the complete semantic tuple and verify its versioned key. On conflict
compare all tuple fields. Do not equate requests, attempts, samples or
biological events merely because the semantic key matches.

Installed structural checks include lowercase digest format, nonnegative
half-open interval, uppercase ACGT replacement, GN-edit/1 size and
shape limits, status membership, and success if and only if a contextual
representation is present. Required columns are NOT NULL. Optional
references are explicitly nullable. A deferred constraint must verify
the final success/representation/validation relationship and matching
reference digest and interval bounds. A retry must reference an earlier
committed attempt in the same analysis with identical fingerprint bytes.
Do not use a foreign key alone to assert completed validation or sequence
equivalence. The trusted writer must verify the bound resource and run
the P2 invariants before accepting a semantic identity. SQL cannot prove
FASTA content or leftmost equivalence.

### Candidate relational contract

The following keys are installed by migration 0007. The migration remains partial pending PostgreSQL CI, populated-row preservation, and restricted-role bypass evidence.

| Relation | Required key and constraints |
| --- | --- |
| `semantic_edit_v1` | PK semantic key and UNIQUE (profile, sequence_sha256, start, end, replacement). All fields required. Check key against the exact GN-edit/1 bytes, shape and interval. No release label in this key. |
| `edit_context_v1` | PK (semantic key, reference_sequence_id, contig_name). FK semantic key and composite FK (reference_sequence_id, contig_name) to reference_contig. Check sequence digest and bounds against that contig in the trusted boundary and deferred validation. |
| `normalization_request_v2` | PK (analysis_id, request_id). Required canonical bytea and fingerprint. FK to analysis and composite parser/source-allele interpretation, with extraction and artifact consistency. Optional validation FK paired with parser execution. Optional resolved release/contig membership FK. Store requested context even on failure. |
| `normalization_attempt_v2` | PK attempt_id, UNIQUE (analysis_id, request_id), FK to request. Optional retry_of FK to attempt. Optional contextual edit FK, all-or-none across its columns. Required versioned outcome JSON text and status. Validate agreement with request, status and context. |

Use the existing UUID identifiers for existing entities. Request and attempt
identifiers follow the P3 identifier grammar and are supplied by the
caller. Candidate composite keys for lineage must include the execution,
analysis, extraction, artifact, record and allele as appropriate. Verify
the ALT index against the source allele. A supplied supersedes link must
be resolved under an explicitly approved legacy/v2 namespace before a
foreign key can be finalized. Reject unsupported supersession rather than
guessing the target. For retry, compare the complete canonical bytes with
the referenced request, require the same analysis and a different request
ID, and require an already committed predecessor. The owner must approve
the link namespace and supersession rules.

Index request and attempt keys, semantic key and tuple, contextual
membership, retry target and all non-leading FK lookup paths used for
deletion checks and lineage queries. Enforce uniqueness in PostgreSQL.
Use non-cascading FKs and reject updates and deletes on sealed evidence
and committed attempts. Operational pointers remain governed by their
existing lifecycle. Privileged retention actions require separate owner
approval and an audited procedure.

## Write boundary and transactions

Extraction publishes source rows in the caller transaction using its
savepoint. Parsing writes execution-specific interpretations. Reference
registration owns release metadata. The future normalization writer may
read those rows and insert only its own immutable identity, membership,
request and attempt rows. It must not rewrite source, parser, validation,
legacy link, observation or clinical state. The approved role model keeps migration execution under the database deployment owner and maps a dedicated non-login runtime group to the actual service login at deployment. The runtime group receives no direct DML on evidence tables. P5-03 must expose a narrow SECURITY DEFINER write operation with a fixed search_path and strict input validation; no application writer is enabled before that operation exists. Migration 0007 revokes PUBLIC DML. The deployment bootstrap and direct-SQL bypass tests must verify that the runtime group cannot write around the trusted boundary.

One allele request is one database transaction. Lock analysis first, then
the relevant execution and source lineage in a consistent order. Check
the analysis-scoped request before recomputing. An identical committed
request returns the original attempt. Changed bytes raise a conflict.
Resolve semantic identity with a unique insert and reread the winner,
checking the full tuple. Insert membership, request and complete attempt
with evidence in the same transaction. Commit only after deferred checks.
No successful row or partial trace may survive rollback.

Record a domain failure as a complete immutable attempt without a semantic
link. An infrastructure exception rolls back. A retry may use the same
request ID only if nothing committed. After an uncertain commit, replay
first. A deliberate retry of a committed failure uses a new request ID,
new attempt ID and retry-of link. Never overwrite the earlier result.
Concurrent equal requests converge under the analysis lock and unique
keys. Different analyses may race on the same semantic key. At READ
COMMITTED use a fresh statement to reread the winning insert. Retry the
whole transaction with bounded backoff on serialization failure or deadlock,
never on a payload conflict. Recovery resumes only committed requests.

## Compatibility, migration and recovery

Legacy normalized_variant uniqueness uses build, contig, position, REF
and ALT. That tuple cannot distinguish different sequence revisions under
one build label. Conversely, identical complete sequences in distinct
releases may share a GN-edit/1 identity. Legacy normalization_link and
observation FKs, the one-success index and deferred triggers in 0002/0003
remain intact. They cannot be treated as v2 attempt history or bypassed
by writing clinical pointers.

Prefer additive parallel v2 tables. No automatic mapping or backfill is
authorized. A separately approved mapping would require original source,
verified complete release and sequence, fresh normalization and explicit
legacy-to-v2 evidence. Ambiguous or unavailable evidence remains unmapped.
Do not invent sequence digests. A future migration must test populated
legacy rows, conflicting tuples and existing observations, and must
preserve all existing rows and checksums. Introduce structures before
enabling writers. Roll back application enablement first. Retain new
evidence. Repair schema defects with a forward migration. Destructive
rollback or data deletion requires owner approval and a recovery plan.

## Sensitive data and decisions

Source sample fields, genotype, annotations, locators, identifiers and
request/outcome payloads may be sensitive. Existing source rows retain
VCF fields. P3 canonical payloads and outcomes contain source provenance.
Avoid additional copies in projected tables, logs and diagnostics.
Header definitions and full original file bytes are not retained by the
extraction tables. Reconstruct views only with a digest-verified retrievable
artifact. Restrict reads as well as writes. Reference metadata and semantic
keys can still reveal information in context.

Owner-approved technical default (D10): retain exact request bytes and the
complete versioned outcome/trace for the owning analysis lifetime, with no
automatic expiry and no payload logging. Read access is limited to the DB
owner and future trusted normalization service. A legally required purge is
a separately audited retention operation removing linked request/attempt
evidence together. Exact replay is unavailable after such purge; a new
request requires recoverable source bytes and a new request ID. This is a
technical default, not a statement of regulatory compliance or a substitute
for the organisation's statutory retention schedule.

The owner has authorized the additive schema. Actual runtime role grants, the
transaction and failure boundary, and additive compatibility still require
review before writer enablement. Data governance must decide source
recoverability, access, retention, deletion and old-request replay after
retention expiry. The ingestion owner must
decide legacy adapter versus cutover. These decisions may affect whether
replay remains possible. Do not silently redact or delete evidence while
claiming exact replay.

## Validation evidence and limits

`tests.test_wes_wgs_forward_schema` exercises the installed migration
chain, upgrade from the previous head with an existing subject, repeated
upgrade, FK rejection, execution-scoped columns, extraction rollback and
a source/ALT/GT/field read-back using an externally retained header.
P3 and P4 serialization and projection tests cover pure contracts.
The v2 migration test now exercises clean upgrade/repeatability,
semantic-key digest enforcement, immutability, composite lineage rejection,
PUBLIC privilege revocation and direct-write denial under a temporary
runtime-group role. A full success/non-success outcome round trip, concurrent
semantic resolution and persistent replay remain P5-03 work. Test results
are recorded in [the backlog](M-implementation-backlog.md).

### Executed commands

The commands below use the project virtual environment. Set
`TEST_DATABASE_URL` to an isolated loopback PostgreSQL instance on a
non-default port with permission to create disposable test databases.
No production connection was used. The test driver was installed in a
temporary dependency directory for this run.

```powershell
$python = '.\venv\Scripts\python.exe'
& $python -m unittest tests.test_wes_wgs_forward_schema -v
# 5 passed
& $python -m unittest tests.test_wes_wgs_attempts tests.test_wes_wgs_identity tests.test_wes_wgs_projection -q
# 24 passed
& $python -m unittest tests.test_wes_wgs_edit tests.test_wes_wgs_sequence_normalize tests.test_wes_wgs_semantic_invariants tests.test_wes_wgs_reference_manifest tests.test_wes_wgs_reference_resources tests.test_wes_wgs_reference_release tests.test_wes_wgs_validate tests.test_wes_wgs_verified_validation -q
# 85 passed
& $python -m unittest tests.test_wes_wgs_schema tests.test_wes_wgs_repository tests.test_wes_wgs_migration_0002 tests.test_wes_wgs_migration_0003 tests.test_wes_wgs_migration_0004 tests.test_wes_wgs_migration_0005 -q
# 75 passed
& $python -m unittest tests.test_wes_wgs_execute tests.test_wes_wgs_evaluate tests.test_wes_wgs_rejection -q
# 35 passed
& $python -m unittest tests.test_wes_wgs_ingest -q
# 37 passed, 1 error
& $python -m unittest discover -s tests -p 'test_wes_wgs*.py' -q
# 293 passed, 1 error, 0 skipped
git diff --check
```

The full run emitted two psycopg ResourceWarnings about connections
released while open. Their originating tests were not established.
The sole error was
`PersistTests.test_round_trip_on_disposable_database`, caused by
`UndefinedColumn: source_record.record_state`. The new tests do not
change or suppress that failure.
