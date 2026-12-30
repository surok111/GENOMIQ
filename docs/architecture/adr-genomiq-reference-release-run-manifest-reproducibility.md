# ADR: Reference Releases, Run Manifests and Reproducibility

- Status: Proposed
- Issue: TIM-76
- Scope: design contract only; implementation is TIM-77.

## Context

GENOMIQ research results must remain interpretable after source datasets, reference assemblies, adapters, normalizers and annotation software evolve. A run must identify the exact immutable inputs and execution environment that produced its outputs. A mutable label such as "latest" is not sufficient provenance.

This contract builds on the object identity, annotation, rights, ingestion, assertion and evidence contracts (TIM-66–TIM-75). It does not introduce clinical interpretation or medical decision support.

## Core entities

### Reference release

A reference release is an immutable, versioned snapshot of the exact reference resources approved for a named research purpose. It records:
- stable release UUID and human-readable release key/version;
- assembly accession and coordinate convention where applicable;
- ordered dataset/release/artifact membership, with immutable artifact digest and byte size;
- source provider, dataset and source release identifiers;
- rights assessment, policy version and effective restrictions for every member;
- validation report, validation ruleset version and completion timestamp;
- creator, creation timestamp and optional parent/supersedes release relation.

A release may be DRAFT while being assembled. Only a validated release can become PUBLISHED. Published releases cannot be edited or have members replaced. Corrections create a new release with an explicit relation to the prior release. A release must not silently resolve a member through a mutable URL or a "latest" alias.

### Run manifest

A run manifest is an immutable declaration of the complete execution:
- run UUID, operation kind and schema version;
- exact input object/representation IDs and canonical digests;
- exact reference release UUID/version and member artifact digests;
- exact source release and ingestion-run IDs used;
- engine/package name, semantic version, build/commit digest and adapter/parser/normalizer versions;
- parameter payload in canonical JSON form and its digest;
- coordinate system, assembly and relevant interpretation profile identifiers;
- start/completion timestamps, initiating actor and execution environment fingerprint;
- output object/representation/annotation/assertion/evidence identifiers and output digest where available;
- terminal status, structured error information and warnings.

The manifest records actual resolved inputs, not merely requested aliases. Secrets and credentials must never be embedded. Any external resource that cannot be pinned by immutable ID and digest must be marked non-reproducible with an explicit reason.

## Execution and lifecycle semantics

Run statuses are CREATED, VALIDATING, READY, RUNNING, SUCCEEDED, PARTIAL, BLOCKED, FAILED and CANCELLED. State transitions are explicit and terminal states are immutable. A terminal run is never reopened or overwritten; retries create a new run linked to the prior attempt.

- READY: all declared inputs and rights constraints are resolved and validated; execution has not started.
- BLOCKED: execution cannot proceed because a required input, permission, release or capability is unavailable.
- SUCCEEDED: all requested work completed and outputs passed declared validation.
- PARTIAL: a documented subset completed; every omitted item and reason is recorded.
- FAILED: execution did not produce a valid completed result; structured failure context is retained.
- CANCELLED: execution was intentionally stopped; completed intermediate outputs remain traceable and are not represented as a successful result.

Missing, unsupported, ambiguous, not-reported and error states remain distinct and are never collapsed into empty values or zero.

## Reproducibility operations

Three operations have different meanings:

1. **Replay** — retrieve and present the already persisted result of a prior run. It does not execute the engine or create new scientific outputs. The original manifest and output digests must be verified.
2. **Rerun** — execute again using the original pinned inputs, release, software build and parameters. If any required component is unavailable or cannot be verified, the operation is BLOCKED or explicitly marked non-reproducible; it must not silently substitute newer inputs.
3. **Compare** — compare two persisted runs/results without mutating either. The comparison identifies differences in inputs, release members, software/build, parameters, statuses and output records. It distinguishes exact match, changed output, incomparable and insufficient evidence.

A user-requested update to inputs, parameters, software or reference release is a new run, not a Rerun. It may be linked as a successor or comparative run.

## Integrity and immutability

- Canonical manifest serialization uses the registered GENOMIQ canonical JSON profile; its digest is domain-separated and versioned.
- Input and output artifact digests are computed over exact bytes; canonical semantic digests are stored separately where applicable.
- Database constraints enforce unique release versions within their namespace, unique release membership, valid lifecycle transitions and append-only published release/run records.
- Any correction is represented by a new immutable record and an explicit supersedes/corrects relation.
- Manifest digest verification is required before Replay and before accepting a Rerun as exact.
- A digest mismatch is an integrity failure, never an equivalence signal.

## Rights and availability

Rights are evaluated against the exact release members and their recorded policy versions. A run may execute only when the requested purpose is permitted. Evidence bytes or excerpts are not copied merely because a reference release includes their metadata. Rights restrictions propagate conservatively through derived/composite resources. If rights are unknown, expired or unverified, the relevant operation is BLOCKED unless a documented policy explicitly permits it.

## Query and audit requirements

The system must support:
- lookup by run UUID, release UUID/version, input object, output object, source release and time range;
- full run lineage from outputs to exact inputs, source contexts, rights assessments and software build;
- release membership and validation history;
- Replay, Rerun and Compare eligibility with explicit reasons;
- immutable status/event history and structured error/warning records.

## Compatibility and migration

Existing ingestion runs and annotation/assertion records remain valid. They are linked to a run manifest only when their actual input and software context can be established. Missing historical fields are represented as UNKNOWN/NOT_CAPTURED, not inferred. No migration may fabricate a reference release or claim reproducibility for historical runs without sufficient evidence.

## Non-goals and safety boundary

This contract concerns research data processing, provenance and reproducibility. It does not define pathogenicity interpretation, clinical validity, patient risk, diagnosis, treatment recommendations or medical decision support.

## Conformance scenarios

1. A published release cannot be updated or have an artifact replaced.
2. A release containing an artifact with unknown or prohibited rights cannot be published for a restricted purpose.
3. A run manifest resolves aliases to immutable IDs and exact digests.
4. Changing one input digest changes the manifest digest.
5. A manifest cannot contain credentials or secret tokens.
6. Replay returns persisted outputs without invoking processing.
7. Replay fails integrity validation if an output digest differs.
8. Rerun uses the exact pinned release, software build and parameters.
9. Rerun is BLOCKED when a pinned artifact or required build is unavailable; no latest-version substitution occurs.
10. A rerun creates a new run and preserves the original terminal record.
11. Compare distinguishes identical outputs from changed inputs with coincidentally identical output digests.
12. PARTIAL records identify completed and omitted work with reasons.
13. FAILED and CANCELLED runs preserve traceable intermediate outputs without claiming success.
14. Historical runs with incomplete provenance are not labelled reproducible.
15. A rights-policy change does not rewrite a prior manifest; eligibility is evaluated against recorded context and current policy where required.
16. Cross-release comparison reports changed membership and version differences without mutating either release.
