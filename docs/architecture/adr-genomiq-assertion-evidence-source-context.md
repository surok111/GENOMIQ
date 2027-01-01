# ADR: Immutable Assertions, Evidence and Source Context

- Status: Proposed
- Work item: TIM-74
- Scope: design contract only; implementation is TIM-75.

## Context

GENOMIQ stores research annotations and source-ingested records. An annotation is a typed statement attached to a genomic object; an assertion is a versioned, attributable claim about an object or annotation. Evidence records explain what source material and processing context support or qualify that claim. The model preserves historical statements rather than silently overwriting them, and keeps source assertions distinct from computed or curated assertions.

This is a research data model, not a clinical interpretation or decision-support system.

## Core invariants

1. Assertions, evidence records, and source-context snapshots are append-only.
2. Corrections, retractions, supersession, and reassessment create new records or explicit relation events; they never rewrite prior content.
3. Every assertion has an explicit subject, predicate/type, typed value, assertion kind, applicability, value state, provenance, and creation time.
4. Evidence is independently addressable and may support, refute, qualify, or contextualize an assertion. Evidence does not imply truth.
5. Every source-derived assertion is bound to an immutable source-context snapshot, including dataset/release/artifact identity and rights assessment context.
6. Missing, unknown, not reported, not assessed, unsupported, ambiguous, conflicting, and error states remain distinct; no placeholder values are fabricated.
7. Identity is resolved through the canonical identity contract (TIM-68/69), not by source identifiers or display labels.
8. No probabilistic identity assignment, implicit object merge, or clinical interpretation is introduced.

## Assertion model

An assertion is an immutable statement with:
- assertion_id: registry UUID.
- subject_object_id: GENOMIQ object UUID; optional subject_annotation_id for a statement about an annotation item, with exactly one subject form required by the assertion profile.
- assertion_type: namespaced, versioned predicate identifier.
- assertion_kind: OBSERVED, COMPUTED, SOURCE_ASSERTION, or CURATED.
- value_state: the TIM-70/71 value-state vocabulary.
- value_payload: typed JSON value, required only for PRESENT or ZERO as defined by annotation semantics.
- applicability: APPLICABLE, CONDITIONAL, NOT_APPLICABLE, or UNRESOLVED.
- taxonomy_version / schema_version: explicit semantic and serialization versions.
- created_at, created_by, and optional run_manifest_id.
- supersedes_assertion_id or explicit relation rows for lineage; never mutate the predecessor.

Assertions are immutable snapshots. A later source release or computation creates a new assertion even if the value is unchanged. Exact duplicate registration may be idempotent under a deterministic content key, but it must not collapse distinct provenance or source contexts.

## Evidence model

Evidence is a separately stored immutable record:
- evidence UUID and evidence type (source excerpt/record, computed artifact, curated rationale, or external reference);
- content locator and/or immutable content digest;
- media type and structured metadata;
- captured timestamp and capture method;
- optional excerpt/structured payload, subject to source rights and storage policy;
- integrity digest over the exact stored bytes or canonical evidence payload;
- source-context reference where applicable.

Evidence links are first-class immutable relations:
- assertion ID and evidence ID;
- relation: SUPPORTS, REFUTES, QUALIFIES, CONTEXTUALIZES, or DERIVED_FROM;
- optional role, ordinal, and non-clinical explanatory note;
- link provenance and creation time.

A single evidence record can be linked to multiple assertions. The same assertion can have multiple evidence links with different relations. Link changes are represented by additional relation/event records, not destructive updates. Evidence absence must be explicit and must not be interpreted as negative evidence.

## Source-context snapshot

A source context freezes the exact ingestion context used to make an assertion:
- provider, dataset, release and record namespace;
- artifact ID, URI/locator, media type, exact-byte SHA-256, byte size, and retrieval timestamp;
- ingestion run ID, adapter name/version, parser/normalizer version and parameters;
- source record identifier, ordinal, and staged-record payload digest;
- rights assessment ID, rights policy version, assessment status and relevant restrictions;
- reference assembly/accession and coordinate convention where relevant;
- capture timestamp and context schema version.

The snapshot references existing immutable catalogue, rights and staging records (TIM-72/73) and stores any mutable external metadata needed for reproducibility as a frozen value. A source URL alone is not sufficient provenance. If a rights assessment changes, the old context remains intact and a new assessment/context is created.

## Provenance and reproducibility

Provenance distinguishes:
- source-originated assertions (what a provider states);
- computed assertions (algorithm and exact input/run context);
- curated assertions (who curated and the recorded rationale);
- directly observed research assertions (who/what observed and under which protocol).

Computed assertions must reference a run manifest and the exact input representation identities, software/tool version, parameters, and relevant reference release. Provenance must not imply validation beyond the evidence actually recorded.

## Lifecycle and relations

Permitted relation types include SUPERSEDES, RETRACTS, DUPLICATES, DERIVED_FROM, and CORRECTS. These are append-only relation records with actor, timestamp, and reason code. Retraction is a new assertion/event that marks a prior assertion as retracted; the original remains queryable. Supersession does not automatically delete or invalidate evidence. Consumers must be able to query the as-recorded history and derive a current view under an explicit policy.

## Integrity and constraints

- Foreign keys bind assertion subjects, evidence links, source contexts, and run manifests.
- Check constraints enforce valid enums, subject exclusivity, required payload/state combinations, and valid relation endpoints.
- Digests are algorithm-labelled and validated; full canonical bytes or immutable payloads remain available for collision checking where identity depends on a digest.
- Unique constraints are used only for deterministic idempotency keys within a declared profile; never impose global uniqueness on source identifiers.
- Append-only database triggers reject UPDATE/DELETE on immutable records. Administrative repair must be an auditable migration, not an ordinary application path.
- Rights policy controls whether evidence bytes, excerpts, or only metadata/digests may be retained or redistributed.

## Query semantics

Queries must expose assertion state, provenance, evidence relations, source release/context, and temporal lineage. A consumer must be able to distinguish:
- assertion not present vs assertion with NOT_FOUND/NOT_REPORTED/NOT_ASSESSED state;
- source claim vs GENOMIQ-computed result;
- supporting vs refuting vs qualifying evidence;
- evidence unavailable due to rights vs evidence never captured;
- latest recorded assertion vs a policy-derived current assertion.

No query endpoint may silently convert missing evidence into a negative assertion or rank assertions as clinical significance.

## Non-goals and safety boundary

This ADR does not define pathogenicity classification, clinical validity, penetrance, patient risk, diagnosis, treatment, or medical decision support. ClinVar/CPIC or other external sources, if represented later, remain source assertions with explicit release and rights provenance; their presence does not authorize GENOMIQ to issue clinical recommendations.

## Conformance scenarios

1. Two releases publish different values: both assertions and contexts remain queryable.
2. A source record is corrected: create a new assertion and CORRECTS/SUPERSEDES relation.
3. An assertion is retracted: record a retraction event; preserve original assertion and evidence.
4. One evidence item supports one assertion and qualifies another without being duplicated.
5. Evidence digest mismatch is rejected.
6. A source URL changes or disappears: frozen artifact and record identity remain usable.
7. Rights prohibit storing payload bytes: retain only permitted metadata/digest and mark payload availability explicitly.
8. A rights assessment changes: prior context is unchanged; new context records the new assessment.
9. Computed assertion lacks tool version or exact input identity: reject as incomplete.
10. Unknown value state or unversioned predicate: reject rather than infer.
11. Two assertions share the same value but have different provenance: preserve both.
12. A query distinguishes absent assertion from explicit NOT_ASSESSED and from evidence unavailable under rights.

## Implementation boundary for TIM-75

TIM-75 implements PostgreSQL tables, constraints, append-only triggers, persistence/query functions, and tests for assertions, evidence, evidence links, source-context snapshots, and lineage relations. It must reuse TIM-66–73 contracts and must not redefine their vocabularies or identity rules.
