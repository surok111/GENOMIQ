# GENOMIQ Annotation System — MVP contract

**Status:** initial implementation contract; subject to product-owner confirmation of the first customer-facing annotation set.  
**Work branch:** `codex/annotation-mvp-2026-12-28`  
**Baseline:** normalization execution branch at `bdc3fc42386a9f762e60d21c5f24f8cc336118b6`.  
**Release objective:** deliver a usable, evidence-backed annotation workflow in weeks, not a broad research platform.

## 1. Purpose and product boundary

The Annotation System enriches a normalized genomic finding with versioned, source-attributed biological and clinical knowledge. It consumes normalization output; it does not normalize variants, reinterpret source VCF fields, or silently change a normalized identity.

The system must keep three concepts separate:

1. **Normalized variant/edit** — the versioned sequence-level object produced by the normalization pipeline.
2. **Annotation assertion** — a source-specific statement about that object, with its own evidence, release, date and interpretation.
3. **Analysis-level interpretation** — a later, separately governed synthesis that may consider sample context, genotype, phenotype and multiple assertions.

An annotation is not, by itself, a clinical classification, diagnosis, treatment recommendation, or proof of biological causality.

## 2. First-release scope

### In scope for MVP

- Attach annotations to an exact normalized identity and its reference-sequence context; never attach by coordinate alone.
- Store multiple assertions from multiple sources without overwriting or collapsing disagreements.
- Preserve provider accession, provider/release version, source record identifier, evidence/review status, retrieval time, and a digest of the imported source artifact or response.
- Expose annotation coverage and explicit states: `PENDING`, `RUNNING`, `COMPLETED`, `PARTIAL`, `BLOCKED`, `FAILED`, `UNSUPPORTED`.
- Make annotation runs repeatable and idempotent for the same normalized input, source release and annotation profile.
- Keep raw source annotations and source VCF fields immutable and available alongside derived annotations.
- Provide a read API and a compact user-facing view showing the assertion, source, evidence/review status, version and limitations.
- Begin with the repository's existing ClinVar and CPIC ingestion assets where their records can be mapped under explicit, tested rules. Existing ingestion code is not assumed to be a validated variant-annotation adapter; mapping and provenance must be demonstrated before enabling it.

### Explicitly out of scope for the first commercial slice

- Automatic clinical classification, diagnosis, treatment selection or patient-specific recommendations.
- Inferring a ClinVar assertion from a gene name, coordinate-only match or similar text.
- Treating CPIC gene–drug guidance as a variant-level assertion without an exact supported genotype/haplotype mapping.
- Haplotype reconstruction, complex-variant atomization, liftover or cross-assembly identity inference.
- AI-generated evidence presented as a curated database assertion.
- Silent conflict resolution, automatic source ranking, or destructive replacement of older annotations.
- Backfilling every historical analysis before a separately approved, bounded migration plan.

Unsupported cases must be visible, not guessed.

## 3. Contract with normalization

Every annotation target must carry:

- `semantic_key` and semantic profile/version;
- reference sequence identity/digest and reference release/context;
- normalized edit coordinates and replacement, read from the authoritative normalized record;
- normalization attempt/link and validation lineage sufficient to trace the source;
- annotation profile version.

The annotation service must reject or mark `BLOCKED` any target that lacks a successful supported normalization outcome or exact reference context. It must never reconstruct the target from a display coordinate or free-text HGVS string.

A new normalization profile creates a new target version or explicit correspondence record; it must not mutate existing annotation history. If a normalized identity is superseded, existing annotations remain attached to the identity they actually describe. Any migration to a replacement identity is an explicit, auditable operation with its own evidence.

## 4. Assertion and provenance model

The initial logical model is:

- **annotation_run** — immutable run identity, analysis/target scope, profile version, status, start/end timestamps and summary counts.
- **annotation_assertion** — one source-specific claim; includes target identity, annotation type, normalized value, source accession, source release, evidence/review status and assertion status.
- **annotation_evidence** — source artifact/response digest, source URL or stable locator, retrieval timestamp, relevant source version, and evidence metadata.
- **annotation_run_item** — per-target/per-source outcome, including unsupported, not-found, conflict and error reasons.

Assertions are append-only. A corrected or withdrawn source statement creates a new assertion/version linked to the prior one; it does not rewrite history. Multiple conflicting assertions coexist and are displayed as conflicts.

Do not store patient identifiers or raw patient payloads in shared source-knowledge tables. Analysis-specific links belong in the analysis boundary and must follow existing access and retention policy.

## 5. Source adapter contract

Each source adapter must declare:

- stable source name and source release/version;
- supported annotation types and target identity level;
- license/redistribution constraints and attribution requirements;
- deterministic parser/adapter version;
- source record accession and source artifact/response digest;
- explicit mapping outcome: `MATCHED`, `NOT_FOUND`, `AMBIGUOUS`, `UNSUPPORTED`, or `ERROR`.

A source adapter may return several assertions for one target. It may not invent a match when identifiers are absent or ambiguous. Network failures are retryable; a valid source response that contains no match is a completed negative lookup, not a system failure.

## 6. API and behavior

The first API surface should be small:

- start or replay an annotation run for a completed normalized analysis/target set and explicit profile;
- retrieve run status and per-target outcomes;
- retrieve all assertions for a normalized target, including superseded/withdrawn/conflicting assertions;
- retrieve source/release and evidence provenance for an assertion.

Writes are service-owned and transactionally bounded. Clients cannot directly edit imported assertions. Manual curation, if included in the first release, must be a separate audited assertion source with actor, timestamp, rationale and review state.

## 7. Persistence and safety rules

- Additive, forward-only PostgreSQL migrations; do not rewrite migrations 0001–0008.
- Foreign keys bind assertions to the exact normalized identity/context and to their annotation run.
- Unique/idempotency key includes target identity, source, source release, adapter version and annotation profile.
- Immutable history; updates/deletes of imported assertions are prohibited except through a separately audited retention operation.
- No annotation write may update normalization rows, source records, observations, acceptance evaluations, adoption state or clinical file outcome.
- A failed source adapter must not roll back successful, independently committed source results; run summary must report partial completion accurately.
- No production database, service-login mapping, external source credential or real patient dataset is used in CI.
- Source license and redistribution approval is a release gate, not an implementation assumption.

## 8. Minimum acceptance evidence

1. Exact target binding: same coordinate on another reference sequence cannot match.
2. Provenance: every assertion resolves to a source record/release and content digest.
3. Conflict preservation: two contradictory source assertions coexist and are both visible.
4. Versioning: changed source release creates new evidence without overwriting the old assertion.
5. Idempotency: replay of the same request creates no duplicate assertion; changed request/profile is distinct and traceable.
6. Partial run: one adapter failure does not hide successful results or report full completion.
7. Negative lookup: no match is distinguishable from unsupported, ambiguous and transient error.
8. Normalization isolation: annotation writes cannot mutate normalized identity, source, validation, observation or evaluation rows.
9. Unsupported biology: unsupported haplotype/complex/cross-assembly cases remain explicitly unsupported.
10. PostgreSQL 16 integration tests use disposable databases and independent connections for concurrent duplicate runs.

## 9. Delivery sequence — time-boxed

**Week 1 — Contract and vertical-slice foundation**
- Confirm the customer-visible annotation fields and supported use cases.
- Inventory existing ClinVar/CPIC schemas, identifiers, licenses and tests.
- Freeze the target/provenance contract and additive database design.
- Implement a single end-to-end vertical slice with synthetic fixtures and one source adapter whose mapping is proven.

**Week 2 — Source coverage and product integration**
- Add the second approved source path or complete the first source's release/update handling.
- Implement run status, idempotency, conflict and partial-result behavior.
- Add read API and the first usable annotation view.
- Run PostgreSQL 16 integration and regression tests.

**Week 3 — Release hardening**
- Validate representative, non-production fixtures and source attribution.
- Complete security, license, performance and failure-mode checks.
- Produce release notes, operator instructions, monitoring and rollback procedure.
- Enable only the explicitly approved product scope; keep unsupported domains disabled.

The schedule is a target, not a claim that unknown data-source or licensing work is already solved. Any scope change must trade off against this release window rather than silently extending it.

## 10. Decisions to close immediately

Only decisions that materially change the MVP are release-blocking:

1. Which annotation types are customer-visible in v1 (for example: gene/transcript consequence, ClinVar assertions, population frequency, pharmacogenomic evidence)?
2. Which sources and releases are licensed and approved for display/redistribution?
3. Is v1 informational/research-use only, or is a separately governed clinical workflow explicitly in scope?

Until answered, implement the stable target/provenance/run contracts and synthetic end-to-end path; keep source-specific claims and clinical actions disabled.

## 11. Relationship to existing P6 work

In the existing normalization backlog, **P6-01 means the normalization coordinator** and **P6-02 means legacy entry-point reconciliation**. This Annotation System is a separate product workstream and must not reuse those identifiers or be mistaken for their completion. The annotation coordinator consumes the successful, versioned normalization output once that boundary is available.
