# GENOMIQ — Variant normalization engineering backlog

Planning only. Tasks are proposals, not approved tickets. Read [L](L-implementation-blueprint.md) for the architecture and decision register, [I](I-conformance.md) for T01–T42, and [the historical audit](../wes-wgs/TIM-58-post-audit-verification.md) for prior evidence. No effort estimates are assigned before the decisions and resource constraints are known.

Each task lists its objective and scope, expected locations, dependencies, acceptance and tests, risks, completion evidence and independence. Paths are proposed unless identified as existing. All implementation tasks require authorization before work begins.

## First implementation milestone

Start with **P1-01 — Define and validate release manifest**. It needs the existing `validate.py` manifest format and reference tables, plus synthetic fixtures. No production FASTA or completed decision register is required to start. Reuse the current release, contig and alias contract. Add trust and file/index evidence only where that contract lacks it.

The first working slice runs a bounded VCF through the existing sealed extraction, parser and reference validation path, then normalizes precise SNVs and pure 1–50 bp indels against a pinned verified reference. Persist versioned canonical identity, request, link and trace atomically. Preserve source, ALT order, GT and raw annotations. Replay returns the same result and competing requests resolve one identity. Missing, mismatching or ambiguous reference and unsupported alleles never create a canonical identity.

The slice comprises P1-01–03, P2-01–02 plus the sequence-invariant checks from P2-03, P3-01–02, the minimal source-preserving views from P4-01–02, P5-01–03 and P6-01. P7-01 supplies independent fixtures and P7-02 supplies the end-to-end, integrity and concurrency evidence. Exercise the new coordinator explicitly over the current extraction/parser APIs, with no default CLI cutover. P6-02 legacy deprecation, SPDI/VRS export, cross-reference mapping, lossy genotype export and production rollout are outside this first milestone. P7-03 and Phase 8 remain release activities.

Use the proposed defaults in L for the disabled, versioned implementation. P0-01 and P0-02 record owner decisions in parallel and gate production policy or schema approval where relevant. They do not prevent synthetic contract and pure-core work. Before persistent writes, the database owner must approve the forward schema and write boundary. Before a real reference is used, TIM-53 must supply approved provenance and verified bytes. Do not silently publish provisional identity as an approved production profile.

## Phase 0 — Scientific and architectural decisions

### P0-01 — Approve scientific profile
**Type** Scientific decision. **Objective and scope** Review GN-edit/1, supported SNV and pure indel limits, leftmost versus fully justified representation, N handling, compound edits and equivalence levels. Resolve D01, D02, D06, D07 and D09 in [L](L-implementation-blueprint.md). **Locations** A–J and L as review inputs, no code. **Dependencies** None. **Acceptance and tests** Signed decision record with exact repeat, ambiguity and genotype examples, including explicit unsupported cases. **Risk** A leftmost key may be mistaken for biological identity. **Done** Approved scope and unresolved exclusions recorded. **Independent** Yes, can run with P0-02.

### P0-02 — Approve resource and persistence boundaries
**Type** Architecture decision. **Objective and scope** Resolve D03–D05, D08 and D10 with TIM-53, TIM-54, TIM-56 and TIM-58 owners. Select trusted release policy, identity ownership, database write boundary, request scope and legacy compatibility. Reconcile Linear decisions when access is available. **Locations** L, TIM-53/54/56 contracts and schema review. **Dependencies** None. **Acceptance and tests** Record approved interfaces, migration strategy, access roles, failure semantics and concurrency test plan. **Risk** Unverified Linear decisions or unsupported trust assumptions. **Done** Owners approve or explicitly defer each gate. **Independent** Yes, with P0-01.

## Phase 1 — Trusted reference infrastructure

### P1-01 — Define and validate release manifest
**Implementation** Contract, verification and transactional release binding are implemented in `reference_manifest.py`, `validate.py` and migration 0006. Synthetic contract and PostgreSQL persistence tests cover approval, integrity, conflict and concurrent registration. Approval requires an independently managed digest allowlist. Production resource approval and verified file access remain separate work.
**Type** Engineering, TIM-53. **Objective and scope** Reuse the existing manifest and reference tables, adding only missing immutable release, origin and file/index evidence. Validate naming collisions and membership. **Locations** `validate.py`, existing repository reference models and reference tests. **Dependencies** Existing manifest contract and synthetic fixtures. Track D03 with P0-02 for real resources. **Acceptance and tests** Valid synthetic manifest round-trips; reject duplicate aliases, wrong lengths, alphabet and conflicting builds. **Risk** Hashes can be correct for untrusted bytes. **Done** Compatible versioned manifest contract and negative tests reviewed. **Independent** Yes, start immediately in parallel with P2-01.

### P1-02 — Implement verified read-only FASTA access
**Implementation** `reference_resources.py` opens registered releases read-only,
verifies FASTA and FAI content and geometry, and provides bounded zero-based
half-open slices. Pinned file metadata and block digests detect changes.
Synthetic tests cover file integrity, aliases, coordinates and bounded I/O.
Real-resource performance and operational approval remain separate gates.
**Type** Engineering, TIM-53. **Objective and scope** Load pinned local resources, verify file/index and sequence digests, provide bounded zero-based slices and distinguish unavailable ranges. Prevent replacement after verification. **Locations** Proposed reference resource adapter and `tests/test_wes_wgs_reference_resources.py`. **Dependencies** P1-01. **Acceptance and tests** Corrupt file/index, wrong release, partial coverage and boundary reads fail safely. Same bytes produce identical digests on supported environments. **Risk** Large resources and time-of-check/time-of-use changes. **Done** Verified handle contract and measured memory behavior on representative resources. **Independent** No, depends on manifest contract.

### P1-03 — Connect existing reference validation
**Implementation** `validate_execution` accepts an approved release ID and
FASTA/FAI locations. It uses the P1-02 reader, preserves comparison rules and
separates verified reuse from controlled in-memory results. Resource failures
roll back partial results. Synthetic PostgreSQL tests cover trust, lifecycle,
coordinates and concurrency.
**Type** Engineering, TIM-53/58. **Objective and scope** Adapt `validate_execution` and contig resolution to the verified handle without creating a second registry. Avoid hashing entire contigs per allele. Preserve validation IDs and comparison profile. **Locations** `validate.py`, `reference.py`, `test_wes_wgs_validate.py`. **Dependencies** P1-02. **Acceptance and tests** Wrong build, unknown alias, REF mismatch, unavailable sequence and mitochondrial gates have distinct outcomes. Existing validation reuse stays reproducible. **Risk** Changing reuse behavior for completed validations. **Done** Compatibility and resource tests pass. **Independent** No.

## Phase 2 — Normalization core

### P2-01 — Define pure edit and outcome contracts
**Implementation** `edit.py` and `test_wes_wgs_edit.py` define and test immutable
sequence, source, edit, outcome, diagnostic and trace contracts. The D model
states map to existing link statuses as described in L. JSON is versioned and
deterministic. Scientific approval of N handling and identity ownership remains
open. P2-02 implementation is recorded below. Later work remains pending.
**Type** Engineering, TIM-58. **Objective and scope** Define interbase intervals, sequence identity, source references, reason codes, versioned outcomes and transformation trace. Keep pure computation independent of SQL. **Locations** Proposed `src/wes_wgs_ingest/edit.py` and `test_wes_wgs_edit.py`; consult E and D. **Dependencies** Proposed conservative profile in L, with owner review tracked in P0-01. **Acceptance and tests** Reject invalid bounds, no-op edits and ambiguous states; non-success cannot carry a key. Assert serialization and version stability. **Risk** Mixing source identity with semantic identity. **Done** Contract and unit tests reviewed. **Independent** Yes, can use synthetic references alongside P1-01.

### P2-02 — Implement trimming and left alignment
**Implementation complete for the synthetic, reference-bound core.**
`sequence_normalize.py` implements suffix-then-prefix trimming and repeat-aware
left alignment in zero-based half-open coordinates. It checks the original and
final REF, exact release and sequence context, bounded haplotype equivalence,
and resource stability. It preserves source and validation provenance.
SNVs and pure 1–50 bp indels are supported. Ambiguous bases, unavailable
context, mitochondrial and complex edits cannot succeed. The legacy adapter
has an input guard. See [L](L-implementation-blueprint.md#p2-02-implementation)
for behavior and performance limitations.

Verification on 2026-12-25 used synthetic fixtures and a disposable PostgreSQL
instance. The focused normalization, reference, validation, classification and
execution regression run passed all 140 tests. The full WES/WGS suite ran
259 tests, with 258 passing and one
pre-existing error in `persist.py` inserting `record_state` into
`source_record`. This unrelated legacy failure remains open. The new tests
include exhaustive short indels compared with an independent haplotype oracle.
P2-03 verification is recorded below.

**Type** Engineering, TIM-58. **Objective and scope** Implement [F](F-algorithm.md) over verified slices, including rotation, true contig boundaries and missing context. Guard or privatize unchecked `left_align`. **Locations** Proposed edit module, `normalize.py`, `classify.py` eligibility boundary and unit tests. **Dependencies** P2-01 and approved slice interface from P1-01. **Acceptance and tests** T01–T26 supported cases conserve edited sequence, converge on repeat placements and remain idempotent. Explicitly block N and unsupported classes per approved policy. **Risk** Repeat rotation and anchor edge cases. **Done** Independent expected-sequence tests pass. **Independent** Yes after contracts, using an in-memory slice fixture.

### P2-03 — Verify semantic invariants and adapters
**Implementation complete for the current P2 boundaries.** The reference-bound
verifier checks conservation, minimality, the left stopping base and
re-normalization equality. The VCF adapter verifies REF in both directions
and uses a right anchor at contig start. Whole-contig deletion has no VCF
anchor and is rejected. Source and validation lineage remain separate.
Synthetic tests cover invalid inputs, sibling indices, diagnostics, JSON,
legacy VCF compatibility and negative equivalence. The focused P1/P2
regression run passed 146 tests, followed by 38 P2 tests after the missing
reader guard was added. P2 is complete for the bounded pure core. Production
approval and the unrelated legacy ingestion error remain open.

**Type** Engineering, TIM-58. **Objective and scope** Compare original and derived edits in a common window, require leftmost stopping evidence and re-normalization equality. Verify VCF anchor conversion. SPDI/VRS views are optional follow-up work. **Locations** Proposed edit and format adapter modules and tests. **Dependencies** P2-02. **Acceptance and tests** T37 and negative unequal haplotypes pass, including contig boundaries and VCF round trips. No local digest is labeled a VRS ID. **Risk** External normalization conventions differ in repeats. **Done** Reviewed sequence-conservation and idempotency evidence. **Independent** Adapter tests can be prepared after P2-01, integration waits for P2-02.

## Phase 3 — Canonical identity and provenance

### P3-01 — Define semantic key and request fingerprint
**Implementation complete for in-memory encodings.** `identity.py` implements
the GN-edit/1 byte contract, verifies normalized outcomes before deriving the
semantic tuple, and compares full tuples on key conflicts. The separate
versioned request payload preserves source, reference, validation and
operation inputs with explicit nulls. Replay checking compares the bytes
even when hashes collide, including for failed requests. Golden vectors and
v1 compatibility tests are in `test_wes_wgs_identity.py`. Migration requires
revalidation and explicit mapping. Persistent uniqueness and replay enforcement
remain deferred to P5. P0-02 owner approval is required before production
persistence. P3-02 remains pending.
The nine P3-01 tests passed. The final WES/WGS run executed 274 tests,
with 273 passing and the existing `persist.py` / `record_state` error.
No database migration or persistent identity was introduced for P3-01.

**Type** Engineering, TIM-58. **Objective and scope** Implement the approved key serialization and separate request fingerprint with explicit nulls, validation ID, source index, resource, profile and operation. Version both encodings. **Locations** Proposed identity module, `normalize.py` and unit tests. **Dependencies** P2-01 and proposed D04/D10 defaults; P0-02 reviews persistence before production. **Acceptance and tests** Golden byte vectors, collision checks and changed failed-request payload rejection pass. Document compatibility with v1 hashes. **Risk** Hash ambiguity or accidentally including transient metadata. **Done** Stable vectors and migration policy reviewed. **Independent** Yes, after contracts, parallel with P2-02.

### P3-02 — Define immutable attempt history
**Implemented in memory.** `attempts.py` retains immutable request,
outcome, diagnostics and trace values. A retry has a distinct attempt and
request ID and links to the earlier attempt. Replay returns the original
result and rejects changed payloads. Versioned JSON round trips revalidate
all fields. Focused tests cover failure, retry, immutability and invalid data.
Retention and redaction for persistent or external use await P0-02 owner
approval. No database or observation writes were added.
The in-memory retention rule preserves the supplied evidence unchanged.
External redaction and storage retention remain unapproved.

**Type** Engineering, TIM-58. **Objective and scope** Capture source, reference validation, algorithm/profile, reasons, ordered steps and result for every attempt. Keep observations separate. **Locations** `normalize.py`, `repository.py`, proposed trace value types and tests. **Dependencies** P3-01 and P0-02 retention decision. **Acceptance and tests** Success, blocked and failed histories retain lineage; replay returns the original result, changed input is rejected. **Risk** Sensitive data in trace or unbounded trace size. **Done** Retention and redaction rules plus round-trip tests reviewed. **Independent** Can develop trace types alongside P3-01; persistence waits for Phase 5.

## Phase 4 — Multiallelic and genotype preservation

### P4-01 — Implement indexed ALT projection
**Implemented for the existing single-sample parser.** `projection.py`
retains the original record and all ALT indices, including unsupported
siblings. GT slots retain original indices, phase separators and missingness.
Lossy missing-other displays require opt-in. Overlapping records remain
separate without inferred phase. Synthetic parser-facing tests cover the
T12–T15, T27 and T30 preservation cases.

**Type** Engineering, TIM-58. **Objective and scope** Produce views referencing the source ALT index, retain joint GT, ploidy, phase and missing slots. A different ALT remains an other-allele state. **Locations** Proposed projection module, `classify.py`, parser-facing tests. **Dependencies** P2-01 and the conservative D06 default. **Acceptance and tests** T12–T15, T27 and T30 preserve original order and phase; lossy display is explicitly labeled. Mixed unsupported siblings are retained. **Risk** Mapping other ALT to REF invents a genotype. **Done** Projection tests and source round-trip pass. **Independent** Yes after contract, parallel with key work.

### P4-02 — Preserve annotations and cardinalities
**Implemented for explicit header definitions.** The parser retains INFO
and FORMAT declaration lines. A/R projections retain the raw field and
source index. G cardinality is checked when sample ploidy is known, and G,
PL and GQ remain source-scoped. Fixed fields require explicit scope.
Malformed, duplicate and unknown fields retain reasons and original values.
Lossless projection is refused when joint or unrepresentable data would
be lost. Tests cover T28–T29 and T42 with haploid, diploid and polyploid
fixtures. No likelihood, depth or quality is recomputed.
The focused P3/P4 run passed 24 tests. The full WES/WGS run executed
289 tests, with 288 passing and the pre-existing
`PersistTests.test_round_trip_on_disposable_database` error caused by the
missing `source_record.record_state` column. The earlier targeted P1–P4
regression passed 169 tests before the final additional projection case.

**Type** Engineering, TIM-58. **Objective and scope** Handle A/R/G and fixed or unknown field scope. Keep original PL and GQ. Refuse unrepresentable lossless exports and avoid synthesizing depth. **Locations** Projection module, `classify.py` field checks and proposed projection tests. **Dependencies** P4-01. **Acceptance and tests** T28–T29 and T42 cover diploid, haploid, polyploid, malformed lengths and unknown fields. AD views retain source vector. **Risk** Likelihood subsetting misrepresented as marginalization. **Done** Cardinality and loss declaration tests pass. **Independent** Field fixtures can be prepared in parallel, integration follows P4-01.

## Phase 5 — Database and persistence integration

### P5-01 — Review forward schema design

**Status — PARTIALLY COMPLETE.** The [forward schema review](P5-01-forward-schema.md)
defines the proposed additive model, write boundary and compatibility plan.
The installed schema remains migrations 0001–0006; no v2 normalization
tables, restricted writer, or persistent replay have been implemented.
Database-owner approval of the schema and write boundary remains outstanding,
as do D08/D10 decisions.

**Evidence and baseline correction.** The test counts below are historical
evidence from the P5-01 review, not a fresh run on the current repository
head. That review recorded 5/5 forward-schema tests and a full WES/WGS run
of 293 passed, 1 error. The sole error was the legacy
`PersistTests.test_round_trip_on_disposable_database` path that used the
pre-0002 writer contract. Commit
`7b2d530a49fb97d8ddb9111e8bb275ddf67c348f` subsequently changed
`persist.py` to use the current `publish_extraction()` /
`run_parser()` architecture and added current-schema ingestion integration
tests. This supersedes the old writer implementation; it does **not** by
itself prove the historical test suite was rerun or that P5 persistence is
complete. No v2 normalization round trip, restricted-role bypass test, or
v2 concurrency guarantee is evidenced by that commit. See
[N — P5/P6 execution readiness](N-P5-P6-execution-readiness.md)
for the current handoff and required evidence.

P5-02 remains gated on database-owner approval of the additive schema,
runtime write boundary, compatibility, and retention/replay policy.

**Type** Architecture and engineering, TIM-54. **Objective and scope** Specify additive versioned identity, request, evidence and trace representation with FKs, uniqueness, immutable history and role permissions. Assess legacy tuple collisions and 0002/0003 deferred triggers. **Locations** Proposed new SQL migration after 0005, `repository.py` and migration tests. **Dependencies** P3-01, P3-02 and database owner approval of the write boundary. **Acceptance and tests** Review upgrade and rollback strategy, existing rows and identity mapping; demonstrate no invented reference digests. **Risk** Old rows may lack verifiable sequence identity. **Done** Database owner approves design and compatibility plan. **Independent** Design review can run while core is built.

### P5-02 — Implement integrity enforcement
**Status — PARTIAL; migration, role bootstrap and PostgreSQL bypass test implemented; final CI evidence pending.** Owner authorization to implement the additive P5-01 schema and choose conservative D08/D10 defaults was given on 2026-12-28. Migration `0007_gn_edit_v2_persistence.sql` adds immutable GN-edit/1 semantic identity, reference context, exact canonical request bytes, and immutable attempt history. Composite lineage FKs bind parser execution, selected sealed extraction, artifact, record, allele/ALT index, validation, reference sequence, release and contig. SQL checks recompute semantic-key, request-byte and outcome-byte SHA-256; validate request/outcome provenance; enforce edit shape and reference metadata; and require completed parser plus passed record and exact-allele validation for successful attempts. Retry checks require a prior committed attempt with identical request bytes. Legacy migrations 0001–0006 and clinical/adoption tables are untouched; no legacy backfill is performed.

The migration revokes PUBLIC DML on v2 evidence. `ops/postgres/wes_wgs_roles.sql` creates a dedicated NOLOGIN runtime group with schema USAGE only and no direct table or sequence DML. The actual service login is deliberately not guessed; deployment maps it explicitly with a role membership grant. P5-03 must expose a narrowly scoped trusted writer before the runtime group receives EXECUTE. The new migration test assumes a temporary role and proves direct INSERT is denied. This is a database-group boundary, not a production login deployment.

**D08 decision:** preserve the legacy API/CLI unchanged; add normalization through a versioned v2 entry point. P6-02 inventories callers and performs a tested, announced cutover. Do not restore removed source-row columns or silently adapt the legacy writer.
**D10 decision:** retain exact request bytes and versioned outcome/trace for the owning analysis lifetime, without automatic expiry or payload logging. Restrict reads to the DB owner and trusted service. Any legally required purge is a separately audited operation removing linked request/attempt evidence together. Exact replay is unavailable after authorized purge; a new request requires recoverable source and a new request ID. This is a technical default, not a regulatory-compliance claim.

**Verification in progress.** Tests cover clean upgrade/repeatability, semantic digest, immutable identity, lineage FK rejection, PUBLIC grants and runtime-group direct-write denial. A malformed PL/pgSQL function delimiter was found from CI and corrected in commit `7ac0f7ee535af9a455db3f611e53d1f4a6f19464`. The latest migration/test changes are under PostgreSQL 16 GitHub Actions run `52340847325`; it was still running at this update. No production database connection is available in this workspace, so no production migration has been executed.

**Remaining acceptance:** fresh CI success on the latest commit; populated legacy-row preservation; rollback and repeatability; verify the role bootstrap on a deployment-like restricted principal; actual production login membership and read policy; writer implementation in P5-03. SQL metadata checks do not replace FASTA byte verification, REF comparison, leftmost equivalence or P2 invariants. **Risk** SQL shape checks cannot prove sequence equivalence. **Independent** No.
### P5-03 — Resolve identity atomically and replay requests
**Type** Engineering, TIM-58/54. **Objective and scope** Resolve unique semantic tuple with conflict-safe insert and reread, persist attempt/link and trace atomically, implement versioned replay and bounded transient retry. **Locations** `normalize.py`, `repository.py`, proposed identity concurrency tests. **Dependencies** P5-02, P2-03, P3-01, P3-02. **Acceptance and tests** T38–T41, two connections with different caller UUIDs, conflicting request payloads and rollback. One identity, distinct source links, no partial success. **Risk** Deadlock or uniqueness race. **Done** Concurrent and direct integrity tests pass. **Independent** No.

## Phase 6 — Ingestion integration

### P6-01 — Add versioned normalization coordinator

**Current baseline.** Commit `7b2d530` establishes the current sealed
extraction and parser execution boundary, but the parser profile still
declares `reference-validation=not-run` and `normalization=not-run`.
The ingestion result reports `normalization_status="not_run"` and
`analysis_ready=False`. There is no normalization coordinator in the
ingestion path yet. Do not place normalization inside the parser or mutate
immutable source rows. The coordinator must run after completed parsing
and use the approved P5 persistence boundary. See
[N — P5/P6 execution readiness](N-P5-P6-execution-readiness.md).

**Type** Engineering, TIM-56/58. **Objective and scope** Coordinate sealed extraction, completed parser, pinned reference validation and stable per-ALT requests. Report complete, partial and blocked runs. Keep source immutable. **Locations** Proposed coordinator module, `execute.py` integration boundary, `__main__.py` only after compatibility approval. **Dependencies** P1-03, P4-02, P5-03. **Acceptance and tests** Mixed ALT, missing resource, interrupted batch and replay preserve counts and source. No success without passed validation. **Risk** Partial commits mistaken for complete analysis. **Done** Integration tests on isolated DB pass. **Independent** Coordinator design and mocks can be prepared earlier, live wiring is sequential.

### P6-02 — Reconcile legacy entry and adoption
**Type** Engineering, TIM-56. **Objective and scope** Inventory callers of `persist.py`, provide explicit versioned entry point and define deprecation. Keep observation and acceptance evaluation separate. **Locations** `persist.py`, `__main__.py`, `evaluate.py`, `observe.py` and workflow tests. **Dependencies** P0-02 D08, P6-01. **Acceptance and tests** Legacy behavior is documented; new path honors 0003 and does not mark readiness on a single success. Failure cannot create observation. **Risk** Breaking CLI consumers or clinical adoption constraints. **Done** Compatibility and adoption tests reviewed. **Independent** Caller inventory can run in parallel, cutover waits for P6-01.

## Phase 7 — Conformance, regression and independent validation

### P7-01 — Build independent conformance fixtures
**Type** Engineering and scientific review. **Objective and scope** Encode all T01–T42 with reference, input, expected sequence, status, identity and preservation assertions. Include repeat and negative cases. **Locations** Proposed conformance and property test modules and synthetic fixtures. **Dependencies** Proposed profile for synthetic fixtures, then integrate P2-03 and P4-02. Owner decisions govern production expectations. **Acceptance and tests** Independent slice-and-concatenate oracle, deterministic generated cases and no canonical key on failure. Mark future mapping cases separately. **Risk** Testing against the implementation's own output. **Done** Reviewed fixture inventory and passing supported cases. **Independent** Fixture authoring can start after P0-01.

### P7-02 — Run isolated workflow and database regression suite
**Type** Engineering verification. **Objective and scope** Validate source preservation, migration upgrade, SQL bypass, concurrent requests, failures, retries, observation and evaluation. **Locations** Existing `test_wes_wgs_*.py` and new integrity, concurrency and flow tests. **Dependencies** P5-03, P6-02, P7-01. **Acceptance and tests** Run on Python 3.12 and disposable PostgreSQL with explicit test URL. Record commit, versions and results. No production connection. **Risk** Test cleanup touching shared databases. **Done** Mandatory suites pass with reproducible logs and no unexplained failures. **Independent** Test harness preparation can proceed early, execution requires integration.

### P7-03 — Compare independent tools and review discrepancies
**Type** Scientific verification. **Objective and scope** Compare pinned tools on matched references and options. Analyze sequence equality separately from textual differences and record excluded classes. **Locations** Proposed optional tool comparison tests and evidence reports. **Dependencies** P2-03, P7-01. **Acceptance and tests** Reproducible repeat, boundary and multiallelic comparisons with documented discrepancies. No installation in this planning task. **Risk** Tool policies differ, especially atomization and fully justified edits. **Done** Scientific reviewer accepts evidence or blocks release. **Independent** Can run parallel with P7-02 after prerequisites.

## Phase 8 — Controlled rollout

### P8-01 — Shadow and reconcile
**Type** Operations and engineering. **Objective and scope** Configure disabled-by-default flag, run shadow without publishing, compare outcomes and lineage, monitor resource integrity, mismatch and latency. **Locations** Versioned coordinator configuration, monitoring and operational runbook. **Dependencies** P7-02 and P7-03. **Acceptance and tests** Approved representative dataset, no source changes or clinical writes, reviewed discrepancies and bounded resource usage. **Risk** Sensitive data leakage or unbounded load. **Done** Shadow report and rollback rehearsal approved. **Independent** No production enablement before evidence.

### P8-02 — Controlled enablement and rollback
**Type** Operations decision. **Objective and scope** Enable a limited cohort, reconcile attempts to source, monitor alerts and disable on invariant failure. Plan any backfill separately with checkpoints and approval. **Locations** Deployment configuration and runbook. **Dependencies** P8-01, release owner approval. **Acceptance and tests** Demonstrate flag disable, recovery from partial runs, preserved historical identities and versioned upgrade behavior. **Risk** Silent identity drift and irreversible downstream adoption. **Done** Release evidence and rollback record signed off. Clinical use requires separate validation and governance. **Independent** No.

## Critical path and parallel work

The first reference path is P1-01 → P1-02 → P1-03. The scientific path is P2-01 → P2-02 → the invariant checks in P2-03. Persistence requires P3-01/P3-02 → P5-01 → P5-02 → P5-03. Projection requires P4-01 → P4-02. These paths converge at P6-01 and the bounded P7-01/P7-02 end-to-end checks for the first milestone. P6-02, P7-03 and broader conformance precede production rollout, not the first working slice. P8-02 follows approved shadow evidence.

P0 decisions can be reviewed together. After contracts are frozen, synthetic core work, reference manifest work, key serialization and projection fixtures can proceed in parallel. Keep schema ownership with P5-01/P5-02 and coordinator wiring with P6-01 to avoid conflicting edits. Test authors can prepare independent fixtures early. Do not merge a production entry point before the database, resource and conformance gates pass.

## Release gates

Scientific approval covers the canonical convention, ambiguity policy, scope and genotype semantics. Architecture approval covers reference trust, identity ownership, database privileges, request compatibility and the legacy entry point. Production enablement additionally requires pinned resource evidence, successful isolated migration and concurrency tests, full supported conformance, reviewed tool comparisons and a rollback rehearsal. Clinical use remains subject to independent validation and approval.
