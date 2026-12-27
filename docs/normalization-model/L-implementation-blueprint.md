# GENOMIQ — Variant normalization implementation blueprint

Planning artifact. No change to runtime behavior is authorized by this document. The design in [A–K](00-index.md) is a proposal, with unresolved approvals in [J](J-open-decisions.md). In particular, GN-edit/1 is not an implemented or approved identifier scheme. The repository baseline inspected is `5626aea2fc6014b01bd66868bdae303fd0a398d7` on main. The design documents and the post-audit report were untracked at inspection. Linear issue decisions were not independently accessible.

## 1. Executive architecture

Start with the existing Python modules and caller-owned PostgreSQL transaction contracts. Add small functions and typed values at the boundaries below. A resource adapter and an orchestration entry point are justified by missing responsibilities. A separate service deployment or general-purpose event bus is unnecessary for the first release.

| Component and state | Responsibility, inputs and outputs | Dependencies and invariants | Failure behavior |
| --- | --- | --- | --- |
| Reference Resource Manager — partial | Resolve approved assembly and dataset release to an immutable manifest and read-only sequence access. Input is an explicit release ID. Output is a pinned handle. | TIM-53 owns resource registration, FASTA access and lifecycle. Never infer a build from a contig name. | Missing release or inaccessible resource blocks normalization. |
| Manifest and Integrity Validator — partial | Verify trusted manifest, file checksum, contig lengths and sequence digests. Return verified resource evidence. | Depends on trusted acquisition and manifest registration. A digest of arbitrary bytes does not authenticate their origin. | Reject corruption, mismatched release or incomplete verification. |
| Contig and Sequence Resolver — partial | Resolve a declared contig or registered alias within one release. Return sequence identity, length and bounded slice access. | Depends on verified manifest. Aliases cannot cross contig membership or collapse alternate loci. | Unknown or conflicting alias yields unresolved or blocked. |
| Input and Record Validator — partial | Check source envelope, position, REF, ALT index, header cardinality and record gates. Return findings and preserved source references. | Uses sealed extraction and parser interpretations. Validate original REF before trimming. | Malformed input is invalid. Reference mismatch blocks success. |
| Variant Classifier — exists | `classify_token` classifies each ALT and residual indel length. Return class and reasons. | Uses parser and record gates. Retain all original ALT indices. | Symbolic, complex, long indel and excluded records remain explicit outcomes. |
| Normalization Engine — partial | Transform a verified precise SNV or pure indel into a minimal leftmost edit. Return edit, invariant evidence and trace. | Uses resolver slices and [F](F-algorithm.md). Preserve edited sequence and be idempotent. | Missing context, ambiguity or invariant failure prevents identity. |
| Canonical Identity Resolver — partial | Resolve a versioned semantic tuple to one stored identity. Return the winning UUID. | Requires verified edit and database uniqueness. Identity excludes sample and source metadata. | Conflict or unequal tuple on digest collision fails the transaction. |
| Multiallelic Projection — partial | Create indexed views for each ALT without discarding the joint source record. | Uses original allele order and classification. A view is not an independent genotype. | Unsupported sibling remains visible; invalid index prevents projection. |
| Genotype and Annotation Preservation — partial | Preserve GT, phase, header cardinalities and raw INFO/FORMAT values. Return explicitly scoped projections. | Uses source envelope and [H](H-decomposition.md). Never map another ALT to REF. | Mark lossy or unprojectable fields; refuse lossless export when impossible. |
| Provenance and Execution History — partial | Record source, execution, validation, method, profile, resource, result and transformations. Return immutable attempt links. | Uses existing request/link/observation model. Preserve failed attempts and original data. | Reject conflicting request fingerprints or invalid lineage. |
| Ingestion Integration — absent as an end-to-end normalization path | Coordinate sealed extraction, parsing, reference validation and per-ALT normalization. Return a run summary. | Uses existing transaction-aware functions; evaluation and observation remain separate. | Roll back incomplete writes; report blocked, failed and unsupported outcomes separately. |
| Conformance and Regression Framework — partial | Compare outputs to independent sequence fixtures and database invariants. Return reproducible evidence by baseline. | Uses isolated test resources and versioned fixtures. Proposed scenarios are not executed evidence. | Failed mandatory checks prevent rollout. |

## 2. Current-to-target mapping

The following observations come from source inspection. The [post-audit report](../wes-wgs/TIM-58-post-audit-verification.md) contains a separate historical run and synthetic probes. Its 185 passes and one error are not a new test run.

| Existing location | Verified behavior and limitation | Proposed change, dependencies and compatibility |
| --- | --- | --- |
| `src/wes_wgs_ingest/classify.py` | `classify_token` recognizes literal SNV, pure 1–50 bp indel, symbolic, breakend and other classes. Equal-length multi-base records are complex. ACGTN permits N. | Keep parser classification stable. Add an explicit normalization eligibility gate for ambiguous bases. Any change to padded substitutions needs a parser/profile compatibility decision. |
| `normalize.py` | `normalize_allele` requires an open transaction, completed execution and validation, checks supplied bases and REF, and calls `left_align`. It accepts caller UUIDs, uses an advisory lock and a build/contig/POS/REF/ALT tuple. The helper itself does not verify REF. Failed request hashes omit validation ID. | Separate pure edit computation from persistence, guard helper preconditions, resolve identity internally, version fingerprints and retain full lineage. Preserve the v1 API during transition or explicitly version its replacement. |
| `validate.py` | `register_reference` hashes supplied in-memory contigs and manifest; `validate_execution` compares supplied sequences against registration and writes per-record/allele results. This does not authenticate a FASTA origin. | TIM-53 supplies approved pinned resources through a narrow read interface. Retain current validation IDs and comparison profile; extend evidence only via a versioned contract. Cache verified access outside per-allele calls. |
| `reference.py` | In-memory reference comparison helpers, explicitly not a FASTA reader; ingestion does not call the gate. | Avoid a second registry. Reuse comparison semantics where appropriate after comparing behavior with `validate.py`; keep historical helpers compatible. |
| `extract.py`, `stream.py`, `parse.py`, `execute.py` | Extraction seals source data, parser checks file fingerprint and writes interpretations. Parser does not normalize; `execute.py` declares reference validation and normalization not run in its profile. | Keep parsing immutable. Invoke a coordinator after a completed parser execution, not inside parsing. Record a separate normalization run and do not claim readiness from parsing alone. |
| `persist.py`, `__main__.py` | CLI imports legacy `ingest_vcf`. The legacy writer targets columns removed by 0002, per the prior failed round trip. It reports no normalization. | Plan a versioned entry point over the current extraction/parser path. Do not silently route old clients to new semantics. Deprecate or adapt legacy entry after compatibility review. |
| `observe.py`, `evaluate.py` | Observation requires a succeeded link. Evaluation reads normalization and writes separate acceptance decisions. | Preserve those boundaries. A normalization success is not a clinical classification. Define evaluation timing and supersession before rollout. |
| `src/wes_wgs_schema/repository.py`, `model.py` | Repository exposes typed rows and insert/read helpers. Ingest result defaults to not-run and not-ready. | Add versioned persistence helpers and result summaries only after schema review. Do not reinterpret existing fields or statuses in place. |
| `src/wes_wgs_schema/sql/0001–0005` | 0001 defines identity and provenance; 0002 adds manifests, validation and analysis-scoped requests; 0003 permits success before adoption. 0004 and 0005 concern acceptance findings and file rejection. | Use a new forward migration only if approved. Preserve historical migrations. Add constraints and privilege boundaries for verified identity, request fingerprints and trace history. Test existing upgrade paths. |
| `docs/wes-wgs/TIM-53-vcf-input-contract.md`, `TIM-56-*`, `TIM-54-data-model.md` | Local contracts describe eligibility, ingestion and persistence. | Reconcile proposed contracts with owners and Linear before changing behavior. Treat local docs as evidence of intent. |
| `tests/test_wes_wgs_*.py` | Existing tests cover parsing, validation, normalization, schema, migrations, observation and evaluation. Historical audit identified missing cases and unsafe paths. | Extend owning test modules and add focused resource, coordinator and conformance tests. Use isolated PostgreSQL only. |

## 3. Trusted reference resources

TIM-53 owns acquisition, licensing/provenance approval, immutable release manifests, indexing, verification, storage location and replacement. TIM-58 consumes a verified handle, validates the source REF and uses slices for normalization. TIM-58 never downloads or registers a human reference on its own.

The manifest identifies assembly accession and version, dataset name and release, origin, approval evidence, FASTA file digest, index digest, canonical contig name, accession/version when available, length, sequence SHA-256, aliases and mitochondrial/alternate membership. Sequence digest is over uppercase ASCII bases with FASTA formatting removed, per [E](E-canonical-semantics.md). Preserve original file digest separately. Reject duplicate names, alias collisions, invalid alphabet, length mismatch and inconsistent assembly membership. Do not infer chr aliases or merge alternate contigs.

Load a local approved FASTA read-only using a verified index. Validate the file and index against the manifest and verify contig digests before marking the release usable. Pin immutable bytes or verify again when opening to avoid a file changing after validation. Cache by manifest and sequence digest, with bounded memory. A slice interface uses zero-based half-open coordinates and returns a distinct unavailable result for missing regions. A partial resource cannot prove a leftmost result unless the search reaches a known stopping base or the true contig boundary. Never treat a partial digest as a whole-sequence digest.

Record resource release and digest in every attempt. A replacement is a new release, never an in-place mutation. Retain old resources or an approved recoverable copy for reproducibility. Retire access for new runs without deleting provenance. Verify the same digest and slice behavior on every environment. Literal N is not a wildcard. Proposed MVP blocks canonical success when N occurs in the edit or necessary shift context, pending scientific approval.

Reuse `reference_sequence`, `reference_contig`, `reference_contig_alias` and the manifest checks in `validate.py`. They already bind a release to contig lengths and digests, but `register_reference` accepts in-memory bases and cannot authenticate their origin. Add only the trusted local FASTA adapter and approved manifest binding missing from that contract. Supply uppercase ASCII bases so the existing UTF-8 digest agrees with the proposed sequence digest. Verify once per immutable resource handle, never once per allele. Reject changed files or indexes before serving slices. A caller-supplied digest is not approval.

P1-01 adds `genomiq-reference-release/1` in `reference_manifest.py` and
`register_reference_release` in `validate.py`. The canonical representation is
sorted compact ASCII JSON followed by LF. Resource IDs are logical identifiers
and paths are excluded. The release digest covers metadata, inventory, file
hashes and uppercase sequence hashes. The caller supplies an independently
controlled allowlist of approved manifest digests. This is an operator approval
boundary and does not authenticate a publisher or verify signatures.

Migration 0006 stores the immutable release envelope and approval policy ID
beside the existing registry. The 0002 manifest has a fixed format reconstructed
by database triggers, so it cannot carry the new provenance and resource evidence
without changing historical data. Existing references are not promoted or
backfilled. Registration checks supplied bytes and contigs before writing and
serializes conflicting registrations by release ID. Restrict database writes and
policy configuration to trusted operators. Local file handles, bounded access
and replacement protection are provided by P1-02 in
`reference_resources.py`. The reader opens only releases present in the
approved registry and checks the registered FASTA and selected FAI digests.
It derives contig geometry and sequence hashes from authenticated FASTA blocks,
then compares the complete FAI against that geometry. It returns uppercase
bases in zero-based half-open intervals, including empty intervals.

The reader keeps read-only descriptors open and checks descriptor and path
metadata. FASTA reads authenticate each touched 64 KiB block against hashes
captured during full verification. Each slice also rechecks the pinned FAI
bytes. A detected change invalidates the handle. Requests are limited to
1 MiB, FAI files to 16 MiB and FASTA files to 128 GiB. Opening scans the
FASTA twice with bounded buffers. Block hashes require 32 bytes per 64 KiB.
Index rechecking adds I/O per slice. The implementation supports uncompressed
ASCII A/C/G/T/N FASTA with regular LF or CRLF wrapping and standard five-column
FAI. Compressed FASTA and index generation are outside this contract.

P1-03 connects `validate_execution` to the registered FASTA reader when
the release ID and resource locations are supplied. It converts VCF POS to
zero-based half-open intervals and preserves the existing record and allele
rules. The comparison profile remains unchanged. The software version
distinguishes verified results from the controlled in-memory path, so a
legacy result cannot authorize verified reuse. Resources close on every exit.
An access failure rolls back result rows and marks the attempt failed. Initial
resolution failures raise a typed error with a safe code.

The existing validation still materializes records and alleles. Bounded FASTA
reads do not bound the entire execution. The caller owns the transaction.
A completed validation alone does not establish a passed allele.

## 4. Normalization engine

P2-01 defines the pure contracts in `src/wes_wgs_ingest/edit.py`.
`SequenceContext` retains assembly, release and manifest identity, complete
sequence SHA-256, contig, length and explicit aliases. It carries supplied
evidence and performs no verification or resource access. `GenomicEdit`
uses zero-based half-open coordinates and explicit deleted and replacement
states. Empty states represent insertions or deletions. Bounds, alphabet,
reference length and no-op edits are checked. Actual reference agreement and
sequence equivalence are checked by the P2-02 implementation below.

`SourceLocator` and `SourceAllele` preserve the original VCF spelling,
one-based POS and ALT index. Explicit `to_edit` conversion checks the declared
build and registered names, uppercases literal states and retains padding.
`NormalizationOutcome` separates input, result, reference, validation ID,
diagnostics and ordered `TransformationStep` values. It requires evidence
for success and forbids a result edit for non-success. Its versioned JSON uses
sorted compact ASCII with explicit nulls and one LF. Collection hashes are
not canonical allele identifiers.

The model states follow D and the legacy link status is exposed as the
proposed mapping below. Thus missing or unresolved evidence maps to
`NOT_ASSESSED` without introducing a second persisted status. Cross-context
comparison remains a separate operation. The proposed conservative profile
does not permit success with N or mitochondrial context. N remains literal
in input values and final scientific policy remains open under P0-01.
No UUID, semantic key or normalization algorithm is created by these contracts.

Input is a sealed source record locator, original ALT index, declared build and resolved verified resource, comparison evidence, algorithm and profile versions. Output is a typed status, optional edit, reason codes and trace. The pure engine does not write SQL. Existing `normalize_allele` remains a persistence workflow until the versioned boundary is approved.

1. Validate syntax, record gates, ALT index and supported class. Preserve raw fields even if a gate fails. Treat symbolic, breakend, spanning deletion, gVCF, mitochondrial and complex cases according to the current MVP policy.
2. Resolve a single pinned sequence. For VCF POS, set start to POS minus one and end to start plus REF length. Require bounds and exact REF match against the original slice. Do not infer build or repair REF.
3. Trim common suffix then prefix, updating interbase boundaries. Reject no-op edits. An empty deleted state is an insertion and an empty replacement is a deletion. A nonempty one-base pair is an SNV. Leave other residual replacements unsupported in the first profile.
4. For a pure indel, inspect the preceding reference base before comparing it with the final base of the nonempty state. When equal, rotate that state right and decrement both boundaries. Repeat until a verified A/C/G/T mismatch or start zero. Missing or ambiguous required context returns unresolved, including N at the stopping boundary. A compute limit is not proof of leftmost position.
5. Apply original and derived edits to the same covering reference window. Require equal resulting strings, valid bounds, matching deleted slice, minimality and leftmost stopping condition. Re-normalize the result and compare semantic tuples. Record each operation and the reference evidence.
6. Emit the versioned semantic tuple and only then resolve identity. Use the statuses in [D](D-normalization-architecture.md), mapped explicitly to existing database statuses and detailed reasons. An internal invariant failure is FAILED, not an unsupported allele.

VCF export restores a legal anchor, using a right anchor at the start when needed. A whole-contig deletion or another unrepresentable VCF edit cannot be exported as a normal anchored allele. SPDI and VRS adapters must pin their specifications and verify sequence equivalence after conversion. Fully justified VRS representation may differ from the leftmost internal form.

Scientific review is needed for N at repeat boundaries, padded multi-base substitutions, complex delins, adjacent phased edits, transcript projection, and incomplete or gapped cross-reference mappings. Do not infer a haplotype from unphased calls. The initial profile excludes automatic MNP atomization and liftover.

### P2-02 implementation

`sequence_normalize.normalize(edit, reference_context, *, reader, validation_id,
source=None)` returns a P2-01 `NormalizationOutcome`. The reader must supply
manifest-derived `sequence_context`, bounded `read` and `check_unchanged`.
`VerifiedReference` implements this interface. The caller supplies the
validation ID as provenance and must establish the passed validation and source
record gates before calling. The pure function does not query the database.
The source is optional and, when supplied, must describe the input edit.

Coordinates are zero-based and half-open. VCF POS conversion is performed by
`SourceAllele.to_edit`. The algorithm checks the complete original REF before
trimming, removes the common suffix first and then the common prefix, moving
the end and start respectively. Empty interbase states are valid. A no-op is
rejected by the P2-01 contract. Source VCF anchors remain in the source value.
Equal-length multi-base substitutions and mixed residual replacements remain
unsupported. The profile accepts SNVs and pure 1–50 bp indels.

For an indel, compare the preceding reference base with the final base of
the rotating state. Shift one position and rotate right when they match.
Stop at a verified different base or contig start. There is no shift-distance
limit. Reads use call-local windows of at most 4096 bases. Only bases needed
for the decision must be unambiguous. The final REF is checked and the two
edited haplotypes are compared over their common covering interval in
bounded chunks. The unchanged flanks outside that interval are identical by
construction. The reader is checked for resource changes before and after
successful verification. No build inference or network access occurs.

Success retains input, result, context, validation ID and a deterministic
trace of checks and actual transformations. Reference conflict and missing
validation block success, a REF mismatch reports REFERENCE_MISMATCH,
ambiguous bases report UNRESOLVED, unavailable slices report
REFERENCE_UNAVAILABLE, and integrity or invariant failures fail closed.
Unsupported classes retain the input without a result. The legacy VCF
`left_align` remains available with an input REF and bounds guard.

Synthetic tests cover anchors, boundaries, repeat rotation, missing context,
identity conflicts, ambiguous bases, distinct source records, serialization,
negative equivalence checks and exhaustive short indels against an independent
haplotype oracle. A 100,000-base synthetic repeat took approximately 0.028 s
with 75 reads and a maximum slice of 4096 bases on the development machine.
Verified FASTA reads authenticate physical blocks and recheck index bytes,
which can dominate runtime. No production genome benchmark was performed.
P2-03 adds reference-bound minimality, leftmost and re-normalization checks in
`verify_normalized`. The `vcf_edit` adapter checks REF on both conversion
directions and supplies an anchor where possible. Original source spelling
remains separate from the derived VCF view. P2 is complete for this bounded
pure core. SPDI/VRS and persistent identity remain outside P2.

## 5. Identity and equivalence

Proposed GN-edit/1 tuple is profile, complete sequence digest, start, end and uppercase replacement. The deleted sequence is implied by the verified slice. Use the exact UTF-8/LF encoding in [E](E-canonical-semantics.md), SHA-256 and the local namespace. Compare the full tuple on conflict. Assembly membership, reference manifest, software version, source and sample belong in provenance. A local digest is not a GA4GH identifier. Algorithm implementation versions may change without changing profile semantics only after conformance proves compatibility.

Resolve the UUID in the persistence boundary using the unique semantic tuple or key. Use an atomic insert with conflict handling and reread the winning row, checking the full tuple and reference identity. The current advisory lock prevents some races but rejects a different caller UUID for an existing key. Maintain a database unique constraint as the final arbiter. Use a consistent lock order and bounded retry for deadlocks or serialization failures.

The semantic key identifies an edit on a complete sequence, not a locus or a patient event. Identical complete sequences in different assembly memberships can share that key. Keep release, contig and source membership on each contextual representation and validation link. Different sequence digests must never share a key even when build, contig and VCF tuple match. No cross-reference mapping is implied.

### P3-01 implementation

`identity.semantic_identity(outcome, *, reader)` verifies the normalized
outcome against the bound reference and returns the full `SemanticIdentity`.
Its bytes follow E exactly, with UTF-8, LF separators and a final LF. Its key
is `genomiq:edit1:sha256:` plus the lowercase SHA-256 digest.
`require_same_identity` compares the key and complete tuple, including
when digests collide. Reference membership stays on the outcome.

`request_fingerprint(RequestFingerprintInput)` returns canonical bytes and
a `genomiq:request1:sha256:` key. The bytes are sorted compact ASCII JSON
with schema `genomiq-request/1` and one final LF. They include analysis,
extraction, original source and locator including ALT index, full reference
context or null, validation ID or null, profile, algorithm version, operation
and superseded link ID or null. Request IDs are separate analysis-scoped
lookup keys. Generated IDs, timestamps and results are excluded.
`require_same_request` compares both bytes and digest for any stored
outcome, including failure. It provides a pure conflict check only.

The legacy v1 payload hash and caller-ID behavior remain unchanged.
There is no automatic conversion from a v1 hash to a v2 key. A future
persistence migration must revalidate the original source against its
approved complete reference, retain the old record and record an explicit
mapping. Missing evidence prevents promotion. Database uniqueness, atomic
replay and production approval remain P5 and owner-review work.

Request identity is separate from semantic identity. Define a versioned canonical serialization with explicit nulls and unambiguous field encoding. Include analysis, source artifact/extraction, parser execution, source allele and ALT index, validation ID or null, reference manifest, method/profile, requested operation and supersession intent. Store the fingerprint for every outcome. Stable retry IDs identify one request, and replay with changed inputs is rejected. Decide whether caller-provided link IDs remain part of the v2 contract before rollout. Never recompute an old request under a new profile and present it as the old result.

For the first slice, propose server-generated link and variant IDs, excluded from the input fingerprint. Check the analysis-scoped request key and fingerprint before recomputing; use the stored result on an identical replay. Include explicit nulls for missing validation and reference inputs. Keep the v1 fingerprint and caller-ID contract unchanged for existing callers. A retry of a transient failure uses the same request only if no result committed. A committed failed result is immutable and a new attempt gets a new request ID.

Text equality only compares source strings. Normalized tuple equality is scoped to one profile and sequence. Local sequence equivalence compares edited strings over a common reference window. Cross-reference correspondence needs a versioned unique alignment, orientation, validated REF on both sides and edited-sequence agreement. Mapping is not necessarily transitive. Biological origin requires independent evidence and is outside canonical identity. Release one supports same-sequence comparison. Cross-reference proofs and biological origin are separate future work.

### P3-02 attempt history

`attempts.py` stores immutable in-memory attempts with caller-supplied
attempt and request IDs. A retry uses a new request ID and cites its earlier
attempt. Replay of a committed request returns its original outcome after
checking the fingerprint. Changed inputs are rejected. The versioned JSON
round trip preserves request provenance, outcome, diagnostics and trace.

The in-memory contract retains the complete supplied payload. It does not
silently redact or truncate evidence. Retention duration, access control,
redaction for external views and persistent storage require the P0-02
owner decision. No storage or observation writes are enabled here.

## 6. Multiallelic and genotype preservation

Retain source bytes or a digest plus retrievable immutable artifact, record locator, header definitions, ordered ALT list, GT separators, phase sets and complete INFO/FORMAT fields. Store per-ALT links to original indices. Normalize each eligible ALT independently without changing its siblings. A record-level blocking gate still applies to all.

For REF=A, ALT=C,G, GT=1|2, the C view retains original index 1 and the G view index 2. An explicitly lossy biallelic display may show 1|. and .|1 respectively. It must retain the original GT and cannot claim two independent complete genotypes. Preserve ploidy, missing slots and phase. Unknown phase remains unknown.

Number=A selects the original ALT value. Number=R selects REF and the selected ALT, keeping the full vector. AD=[10,4,6] yields [10,4] or [10,6] only as scoped views. Never add other ALT depth to REF. Number=G depends on allele count and ploidy. Keep PL and GQ at source scope by default. A future derived likelihood requires a documented conditioning or marginalization model and independent quality calculation. Unknown cardinality or invalid lengths are reported, with raw values retained. Copy fixed fields only when their scope is known. Reject exports that require unrepresentable lossless values.

### P4 implementation

`projection.py` freezes the parsed single-sample record and supplied header
declarations. The parser exposes original INFO and FORMAT declaration lines
through `HeaderInfo.field_lines`. Indexed views retain all siblings, including
unsupported alleles, and the original genotype, separators and other-allele
indices. A missing-other display requires explicit lossy opt-in. Overlapping
records are not composed.

Field views retain record ID, ALT index, definition and raw value.
Declared A/R values are selected by original index. G values are checked
against known sample ploidy and retained at source scope. A lone missing GT
does not establish ploidy. PL and GQ remain source-scoped. Fixed fields
require an explicitly supplied record or sample scope. Unknown, malformed
and duplicate fields remain visible with a reason. No depth or likelihood
is recalculated. INFO Number=G remains unprojected without independent
ploidy evidence.

## 7. Database and persistence design

The [P5-01 forward schema review](P5-01-forward-schema.md) is the
current proposed storage contract. Database-owner approval remains open.
Migrations 0001–0006 are unchanged. The proposal keeps legacy links and
observations intact and adds parallel versioned semantic identities,
context memberships, requests and immutable attempts after approval.
This replaces the earlier proposal to change legacy variant uniqueness.

Source and parser interpretation remain owned by extraction and parsing.
Reference registration owns release evidence. ALT projections are derived
views of the original record and header, with no independent genotype
assertion. GN-edit/1 identifies the complete sequence and edit tuple.
Request identity is analysis scoped and uses the exact P3 bytes. Attempt
identity is distinct and retains the complete outcome and trace.

One allele request is one transaction. Lock analysis and lineage, check
the request, resolve the unique semantic key with a full-tuple comparison,
and insert the complete result and attempt together. Replay returns the
stored result. A committed failure has no semantic identity and a retry
uses a new request and attempt ID. Roll back infrastructure failures.
The writer cannot change clinical pointers or existing evidence.

P5-02 owns approved schema enforcement and restricted privileges.
P5-03 owns conflict-safe resolution and persisted replay. SQL checks
cannot verify external sequence content. The trusted writer must verify
the reference and P2 invariants. Legacy migration, automatic identity
mapping and production writes remain unauthorized. See the review for
retention, compatibility, failure and recovery decisions.

## 8. Ingestion integration

Safest seam is after `run_parser` has completed for the selected sealed extraction. The existing CLI still uses the legacy writer. Introduce a versioned coordinator over the newer path rather than adding side effects to `parse.py` or `execute.py`.

1. Fingerprint source bytes, register/reuse artifact and select sealed extraction through the current owning APIs. Complete parser execution and retain its ID.
2. Resolve the declared build to an approved pinned release. Verify resource integrity, then call `validate_execution` for that execution and release. A missing resource is an explicit blocked run, not a successful empty result.
3. Enumerate source alleles in stable record/ALT order. Call the engine for eligible alleles, retain unsupported outcomes and persist each attempt through the atomic identity boundary. Preserve all source rows and original fields.
4. Record per-run counts for success, warnings, unsupported, mismatch, unavailable and failure. Distinguish invalid source from transient infrastructure failure. Retry with the same fingerprint and request IDs. Resume only committed work and report partial completion.
5. Invoke acceptance evaluation and observation only through their existing separate contracts after the required attempt set is complete. Confirm 0003 deferred constraints and supersession behavior before adoption. Do not mark an analysis ready merely because one allele succeeded.

Bound transaction sizes and memory use. A crash before commit leaves no success; a crash after commit is recovered through replay. Keep the old path available while the new path is shadowed. No automatic changes to source or clinical decisions.

The existing CLI describes source bytes as not stored. A digest alone cannot recover a lost input. Require an approved retrievable artifact or explicitly retained immutable source before claiming reproducibility. Verify the digest again when reading it. The retention and access policy is a release gate.

### Proposed outcome mapping

| Model result | Existing link status | Required reason or action |
| --- | --- | --- |
| NORMALIZED | SUCCEEDED | Verified identity and completed validation |
| NORMALIZED_WITH_WARNINGS | SUCCEEDED | Only non-identity warnings, stored separately in versioned evidence |
| UNSUPPORTED | BLOCKED | Class or record policy reason, no variant ID |
| REFERENCE_UNAVAILABLE or UNRESOLVED | NOT_ASSESSED | Missing or ambiguous evidence, no variant ID |
| REFERENCE_MISMATCH | FAILED | Exact REF mismatch, no variant ID |
| INVALID or BLOCKED | BLOCKED | Invalid input or policy/integrity gate, distinct reason |
| FAILED | FAILED | Invariant failure, no variant ID; alert and retain trace |
| EQUIVALENCE_NOT_ESTABLISHED | Separate comparison outcome | Never erase a valid local identity because a mapping is unresolved |

These are proposed mappings, not new values accepted by the current schema. A resource checksum failure or infrastructure exception must not be disguised as an ordinary source mismatch. Review the reason vocabulary and how to persist interrupted attempts before adopting the mapping.

## 9. Testing architecture

| Category | Fixtures and assertions | Existing and proposed location |
| --- | --- | --- |
| Unit | First/last base, trim, repeat rotation, N, mismatch, class and GT cardinality. Assert exact tuple and reason. | Extend `test_wes_wgs_normalize.py`, parser/classifier tests; propose `test_wes_wgs_edit.py`. |
| Property | Generate short ACGT references and valid padded/shifted edits. Independently apply each edit by slicing and concatenation. Assert equal edited strings, idempotency and negative non-equivalence. | Propose `test_wes_wgs_edit_properties.py` using deterministic standard-library generation if no property library exists. |
| Conformance | Implement T01–T42 from [I](I-conformance.md), including exact expected sequence, status, tuple and source preservation. Mapping tests use explicit synthetic alignments. | Propose `test_wes_wgs_conformance.py` with versioned fixtures. |
| Reference integration | Trusted manifest, wrong file/index digest, alias collision, wrong build, partial context and resource replacement. | Extend `test_wes_wgs_validate.py`; propose `test_wes_wgs_reference_resources.py`. |
| Workflow integration | Sealed extraction to parser, validation, mixed ALT, retry, interruption and separate evaluation. Assert unchanged source and counts. | Extend `test_wes_wgs_extract.py`, `test_wes_wgs_execute.py`; propose `test_wes_wgs_normalization_flow.py`. |
| Database integrity | Reject direct invalid identity, wrong validation lineage, illegal status/key combinations, mutation and orphan rows. Test forward migration on old data. | Extend schema and migration tests, propose `test_wes_wgs_identity_integrity.py`. |
| Concurrency | Two independent connections race on same tuple, conflicting request payload and rollback. Assert one identity and distinct source links. | Extend normalization tests, propose `test_wes_wgs_identity_concurrency.py`. |
| Regression | Existing parsing, rejection, observation, evaluation and legacy compatibility behavior. Assert no changed source or unintended readiness. | Existing `test_wes_wgs_*.py`, including migration 0002–0005 tests. |
| Independent tools | Compare pinned bcftools or another approved tool on matched reference, options and supported scope. Compare edited sequence and policy-specific representation. | Propose `test_wes_wgs_tool_comparison.py` as optional separately provisioned CI job. Record tool versions and disagreements. |

Use independent expected calculations. On CAAAAG, deleting one A at different positions yields CAAAG and canonical [1,2) with empty replacement. On ACGT, 2 C>G yields AGGT and [1,2) G. A different replacement must not compare equal. Test the oracle independently from the production normalizer. Include contig boundaries and tandem repeat rotations.

Before enabling production ingestion, require all supported T01–T42 cases or documented scope-specific exclusions, negative integrity tests, real concurrent database tests, trusted resource verification and end-to-end rollback/replay tests. Run on project Python 3.12 and isolated PostgreSQL. Never use a production database for tests. The historical run used Python 3.13.8 and disposable PostgreSQL 16, so it cannot substitute for the release baseline.

### Coverage assignment

| Fixture IDs | Primary verification |
| --- | --- |
| T01–T10, T14–T16 | Unit and property tests for edits, bounds, supported classes and independent sequence expectations |
| T11, T18–T26 | Reference, parser and gate integration tests, including corrupt resources and explicit failure reasons |
| T12–T13, T17, T27–T30, T42 | Projection and workflow tests for mixed ALT, field cardinality, phasing and loss declarations |
| T31–T33 | Adapter round trips and independent tool comparison with pinned conventions |
| T34–T36 | Separate mapping conformance fixtures; first-release comparison returns unresolved when mapping evidence is unavailable |
| T37–T41 | Property, request replay, concurrent database and provenance regression tests |

The T34–T36 mapping implementation is outside the first-release normalization scope. Test that it is not implicitly invoked. The mapping proof fixtures remain requirements for a later separately approved comparison feature.

## 10. Rollout and operational safety

Start disabled. Gate by explicit profile and deployment configuration, with no automatic activation on a new release. First run synthetic conformance and database tests, then shadow on approved representative data without publishing identities or changing observations. Compare status distributions, tuple differences, edited sequences and lineage. Review every unexpected difference and retain evidence without exposing patient data in logs.

Enable a limited cohort only after approval and resource verification. Monitor counts by reason, mismatch rate, unresolved context, duplicate conflicts, retry rate, latency, memory and resource digest failures. Separate permanent source errors from transient I/O or database errors. Alert on any invariant violation or changed identity for the same profile.

Reconcile source counts against attempts and successful links. A backfill requires a separate plan, approval, capacity controls and checkpoints. Never overwrite source or existing identities. Rollback disables the new entry point and preserves committed versioned attempts. A profile upgrade produces new versioned results and an explicit correspondence review. Reproducibility requires the exact input digest, resource release, profile, software version and request fingerprint.

## 11. Decision register

| ID and question | Options and implications | Recommendation and evidence needed | Owner and gate |
| --- | --- | --- | --- |
| D01 Canonical convention | Leftmost edit or fully justified interval. Different repeat representations produce different keys. | Prefer versioned leftmost MVP; compare repeat fixtures against VRS and review external exchange. | Scientific owner and TIM-58. Blocks identity publication. |
| D02 Ambiguous bases | Allow literal N with limited meaning or block uncertain edits. | Block success when required bases are ambiguous. Review N in REF, ALT and shift context. | Scientific owner, TIM-58. Blocks success policy. |
| D03 Reference trust | Accept caller bases or approved pinned releases. Caller hashes cannot prove origin. | Require approved manifests and verified resources. Provide acquisition and integrity evidence. | TIM-53 and source governance. Blocks production reference use. |
| D04 Identity ownership | Caller UUID or service-resolved UUID. Caller coordination complicates races. | Prefer atomic service resolution. Review API and conflict tests. | Architecture and database owner. Blocks persistent v2 identity. |
| D05 Database trust | Restricted write role plus evidence checks, or additional database derivation checks. SQL alone cannot read external sequence safely. | Restrict direct writes and enforce structural constraints; evaluate trusted derivation proof at boundary. Demonstrate bypass rejection. | Database owner and security. Blocks production writes. |
| D06 Genotype projection | Preserve joint record, or offer lossy displays. Mapping other ALT to REF changes meaning. | Preserve originals; opt-in labeled missing-other views. Verify A/R/G examples. | Scientific owner and format owner. Blocks lossy export, not core. |
| D07 Complex classes | Preserve unsupported or add phase-aware atomization. Atomization can lose joint meaning. | Preserve unsupported in MVP. Require independent compound semantics before expansion. | Scientific owner. Does not block bounded MVP. |
| D08 Legacy compatibility | Version new entry point or replace existing CLI. Replacement may break callers. | Add explicit versioned entry point and compare outputs. Inventory callers and verify migration. | Ingestion owner. Blocks cutover. |
| D09 Cross-reference equivalence | Coordinate lift or validated sequence mapping. Coordinate lift alone is insufficient. | Defer mapping to separate versioned comparison with unique alignment evidence. | Scientific owner and TIM-53. Does not block same-sequence MVP. |
| D10 Request and retention | Reuse v1 hash or version full payload; retain bytes or immutable retrievable source. | Version full fingerprint and require recoverable source. Decide retention and old-request handling. | Architecture and data governance. Blocks v2 replay contract. |

## 12. Readiness assessment

| Subsystem | Classification | Remaining gate |
| --- | --- | --- |
| Scientific scope and basic edit algorithm | Specified for review | D01, D02, D07 and edge-case review |
| Reference contract | Design specified, infrastructure absent | TIM-53 trusted resource and D03 |
| Parser and source preservation | Existing foundation | Legacy path and compatibility verification |
| Identity and provenance | Partial implementation | D04, D10 and new fingerprint/lineage checks |
| Database integrity | Blocked for production | D05, forward schema review and bypass/concurrency tests |
| Multiallelic projection | Design specified, implementation partial | D06 and cardinality conformance |
| Ingestion integration | Not ready | Coordinator, D08, rollback and adoption tests |
| Clinical use | Not established | Independent scientific validation, approved resources, end-to-end evidence and separate clinical governance |

No implementation approval is implied. [M](M-implementation-backlog.md) orders the work and identifies safe parallel tasks. The previous audit and proposed fixtures are evidence inputs, not clinical validation.

### Bounded review disposition

| Classification | Concrete impact and correction |
| --- | --- |
| CRITICAL | Existing validation can reuse a completed result made without the required sequences. The new path must inspect per-allele evidence and rerun when incomplete, then require a passed result. A completed execution alone cannot authorize identity. |
| CRITICAL | Existing normalization rehashes whole contigs per allele and validation materializes records. Reuse verified immutable handles, avoid repeated whole-sequence hashes and bound the first input size. Otherwise even a small batch can repeatedly scan a chromosome or exhaust memory. |
| CRITICAL | The legacy build/contig tuple cannot distinguish changed sequence releases or profile identities. Use the versioned semantic identity and contextual representation described in section 7, with atomic uniqueness and validation linkage. Preserve legacy rows without unverified promotion. |
| CRITICAL | The current CLI calls the legacy writer and a completed parser does not run normalization. Invoke the coordinator explicitly after the current sealed extraction/parser path. Persist only passed, supported alleles and preserve joint source fields. Exercise the entire path with replay and rollback. |
| NON-BLOCKING | SPDI/VRS export, cross-reference mapping, lossy genotype export and legacy CLI deprecation can follow the first slice. Keep them disabled or unsupported. |
| NON-BLOCKING | Production resource approval, full-scale performance and clinical use require their own evidence. Synthetic development can start with the conservative profile and disabled production writes. |

**READY TO START IMPLEMENTATION.** Begin P1-01 in [M](M-implementation-backlog.md) using the existing reference manifest contract and synthetic fixtures. The proposed conservative defaults remain subject to owner approval before production identity publication. No additional review cycle is required to begin the bounded implementation.
