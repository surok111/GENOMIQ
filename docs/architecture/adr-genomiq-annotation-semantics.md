# ADR: GENOMIQ annotation taxonomy, applicability and value states

- Status: Proposed
- Scope: Reference Core, TIM-70
- Depends on: TIM-66 object domain contracts, TIM-68 identity contract
- Date: 2026-12-31

## Context

GENOMIQ annotation results combine values produced by algorithms, observations extracted from user data, assertions published by external sources, curated knowledge, and source metadata. These are not interchangeable. A missing row from a provider is not proof that a biological fact is absent; a measured numeric zero is not missing; a category that does not apply to an object is not unsupported by an implementation.

The existing code has useful but overlapping concepts: `src/genomic_domain` defines typed object classes and an applicability enum; `src/annotation/domain.py` defines annotation categories, kinds and output states; WES/WGS annotation persistence stores provider artifacts, runs and claims. This ADR makes their semantics explicit for Reference Core without silently changing existing public APIs or treating legacy engine output as authoritative.

## Decision

### 1. Orthogonal dimensions

Every annotation item MUST keep these dimensions separate:

1. **Category** — what domain of information the item belongs to.
2. **Kind** — how the item came to exist (observed, computed, source-asserted or curated).
3. **Applicability** — whether the category can meaningfully apply to this object in the declared context.
4. **Value state** — what is known about this particular value or attempted lookup.
5. **Provenance** — source/artifact/release, method and version, parameters, reference context and retrieval/run identity.
6. **Value** — a typed payload, present only when the state permits one.

A value state MUST NOT be inferred from kind, provider availability, category, or run status. A run can complete successfully while some categories are not reported or not found. An item can be conflicting while the run itself completed successfully.

### 2. Controlled annotation taxonomy

Categories are stable semantic namespaces, not provider-specific table names. A source may contribute to more than one category; a category may contain items from multiple sources.

| Category key | Meaning | Typical value shape |
|---|---|---|
| `gene_context` | Gene association and gene-level context | GENOMIQ gene object reference, relation, role |
| `transcript_context` | Transcript association, transcript selection and transcript-level context | transcript object reference, selection rationale |
| `functional_consequence` | Consequence terms derived from a declared transcript/reference context | Sequence Ontology term, affected feature |
| `protein_consequence` | Protein-level change or consequence | protein object reference, amino-acid change, position |
| `population_frequency` | Allele or genotype frequency in a named population/dataset | decimal frequency, count and denominator |
| `population_specific_frequency` | Frequency stratified by population or cohort | population identifier, decimal frequency, count and denominator |
| `database_assertion` | A statement published by a named external database | assertion, classification as source-authored text/code, record reference |
| `research_evidence` | Publications, experiments, functional studies and supporting evidence references | evidence type, citation, observation, effect direction where reported |
| `prediction` | Output of a computational prediction method | method/version, score, scale and interpretation supplied by that method |
| `genomic_context` | Local sequence, region, overlap and positional context | interval/object references, relation |
| `source_metadata` | Metadata describing the source record or annotation artifact | namespace, accession, release, retrieval metadata |

The category key is not a claim that the content is correct or clinically meaningful. In particular, `database_assertion` stores what a source asserted, not a GENOMIQ conclusion. `prediction` stores tool output without converting it into evidence or a recommendation.

Provider-specific fields MUST remain namespaced in their source payload or mapping metadata. Do not add a new top-level category for every provider or every score. A new category requires a stable semantic definition, typed payload expectations, applicability rules and migration/versioning review.

### 3. Annotation kind

Use exactly one primary kind per item:

- `OBSERVED`: directly observed in an input sample, file or experiment, with the observation context retained.
- `COMPUTED`: deterministically or algorithmically derived by a named method. Retain method, version, parameters and input identities.
- `SOURCE_ASSERTION`: transcribed or normalized from a named external source. Preserve the source's wording/code and release; do not restate it as GENOMIQ truth.
- `CURATED`: manually curated by an identified process/actor with a decision record and provenance.

Kind describes origin, not confidence, applicability, quality or clinical status. A computed result is not automatically more authoritative than a source assertion. Evidence references may accompany any kind but do not change the item's kind.

### 4. Applicability

Applicability is evaluated for a category against an object type and, where required, an explicit context (for example reference assembly, transcript selection, variant class, population dataset or analysis method).

Allowed values:

- `APPLICABLE`: the category is meaningful for this object in the evaluated context.
- `CONDITIONAL`: it may apply, but a declared condition must be satisfied or resolved before a value can be expected.
- `NOT_APPLICABLE`: the category is semantically inapplicable to this object/context.
- `UNRESOLVED`: applicability cannot yet be determined because required context is absent or ambiguous.

The first three are the result of an explicit, versioned applicability rule. `UNRESOLVED` is not equivalent to `NOT_APPLICABLE`. An unsupported implementation capability is not an applicability value.

Rules MUST be keyed by taxonomy version, object type, category and optional condition profile. Conditional rules MUST name the condition and the context fields required to evaluate it. Do not infer applicability from whether a provider returned a row.

Initial baseline guidance (not a substitute for versioned executable rules):

| Category | SNV / small indel / MNV | SV / CNV / repeat | Haplotype | Gene / region | Transcript / protein |
|---|---|---|---|---|---|
| gene_context | CONDITIONAL | CONDITIONAL | CONDITIONAL | APPLICABLE | APPLICABLE |
| transcript_context | CONDITIONAL | CONDITIONAL | CONDITIONAL | CONDITIONAL | APPLICABLE |
| functional_consequence | CONDITIONAL | CONDITIONAL | CONDITIONAL | NOT_APPLICABLE | CONDITIONAL |
| protein_consequence | CONDITIONAL | CONDITIONAL | CONDITIONAL | NOT_APPLICABLE | CONDITIONAL |
| population_frequency | CONDITIONAL | CONDITIONAL | CONDITIONAL | NOT_APPLICABLE | NOT_APPLICABLE |
| population_specific_frequency | CONDITIONAL | CONDITIONAL | CONDITIONAL | NOT_APPLICABLE | NOT_APPLICABLE |
| database_assertion | CONDITIONAL | CONDITIONAL | CONDITIONAL | CONDITIONAL | CONDITIONAL |
| research_evidence | CONDITIONAL | CONDITIONAL | CONDITIONAL | CONDITIONAL | CONDITIONAL |
| prediction | CONDITIONAL | CONDITIONAL | CONDITIONAL | CONDITIONAL | CONDITIONAL |
| genomic_context | APPLICABLE | APPLICABLE | CONDITIONAL | APPLICABLE | CONDITIONAL |
| source_metadata | APPLICABLE | APPLICABLE | APPLICABLE | APPLICABLE | APPLICABLE |

This matrix intentionally uses CONDITIONAL where a dataset, method, source coverage or relationship may determine whether a result exists. A more specific rule may refine the condition but MUST NOT silently change the meaning of the category. The baseline is not a promise that a provider or algorithm supports every object class.

### 5. Value states

Use exactly one state for a category-level coverage result or an individual annotation value:

| State | Meaning | Value allowed? |
|---|---|---|
| `PRESENT` | A value or item was returned/recorded | Yes, required |
| `ZERO` | A measured or computed numeric value is exactly zero | Yes, required and numeric |
| `UNKNOWN` | The value is explicitly unknown; no claim was made | No |
| `NOT_REPORTED` | The applicable source/run did not report this field/item | No |
| `NOT_APPLICABLE` | The field does not apply under the evaluated context | No |
| `NOT_FOUND` | A supported, completed lookup searched the declared scope and found no matching item | No |
| `NOT_ASSESSED` | No assessment was attempted or the relevant stage was deliberately not run | No |
| `UNSUPPORTED` | The requested operation/category/object type is outside the declared capability | No |
| `AMBIGUOUS` | Multiple candidates or unresolved context prevent a unique value | No; candidates/reasons may be attached separately |
| `CONFLICTING` | Two or more retained claims disagree under the declared comparison rule | No single resolved value; retain all claims |
| `ERROR` | Evaluation or retrieval failed | No |

State semantics and constraints:

- `ZERO` is a present numeric observation, never a synonym for null, empty, missing or below detection limit. A below-limit result needs a typed qualifier and the source's measurement semantics.
- `NOT_REPORTED` says only that the relevant source/run did not provide the item. It does not imply `NOT_FOUND`.
- `NOT_FOUND` requires a completed search with recorded scope, source/release and query semantics. A failed request cannot produce `NOT_FOUND`.
- `NOT_ASSESSED` means no assessment was performed; it must not be used when an assessment was performed and returned no result.
- `UNSUPPORTED` describes capability, not biological applicability. It should normally be accompanied by a capability/reason code.
- `AMBIGUOUS` and `CONFLICTING` preserve candidate/claim sets and reasons; do not collapse them to a selected value.
- `UNKNOWN` is an explicit knowledge state, not a catch-all for missing fields.
- `ERROR` carries a safe machine-readable error code and retryability; it must not contain secrets or raw user payloads.

For a category-level coverage summary, `PRESENT` means at least one item exists. If multiple items exist, item-level states remain authoritative. Category coverage MUST NOT hide a conflict or error on an individual item.

### 6. Canonical value envelope

The logical contract for a value is:

```json
{
  "taxonomy_version": "genomiq-annotation-v1",
  "category": "population_frequency",
  "kind": "OBSERVED",
  "applicability": "APPLICABLE",
  "state": "ZERO",
  "value": {
    "number": "0",
    "unit": "fraction"
  },
  "provenance": {
    "source_namespace": "example-cohort",
    "dataset": "release-name",
    "artifact_sha256": "…",
    "run_id": "…"
  },
  "reason_code": null
}
```

This is illustrative, not a mandate to store arbitrary JSON. Implementations MUST use typed value payloads or category-specific schemas. Decimal values MUST use a deterministic decimal representation; binary floating-point is not permitted in canonical identity-sensitive values. The envelope's taxonomy version, category, kind, applicability, state, provenance and typed value must be validated together.

For states that do not permit a value, `value` MUST be absent/null according to the storage schema; it MUST NOT contain a placeholder such as 0, empty string or empty object. For `PRESENT` and `ZERO`, a typed value is required. `reason_code` is required for `UNSUPPORTED`, `AMBIGUOUS`, `CONFLICTING` and `ERROR`, and recommended for other non-present states.

### 7. Provenance and conflict handling

Every source assertion and computed item must be traceable to an immutable source artifact or reproducible run. Retain source namespace, dataset, release, artifact digest, retrieval time, adapter/parser version, method/version, parameters and reference context as applicable.

Do not overwrite a source assertion when a later release disagrees. Retain both assertions with their source/release context. A conflict is a derived comparison result under a named comparison rule, not a destructive update. A curated resolution, if later introduced, is a separate item with its own actor/process and evidence links.

### 8. Compatibility and migration

- This ADR defines Reference Core semantics; it does not authorize an unreviewed change to existing WES/WGS response fields or public APIs.
- Existing `src/annotation/domain.py` enums are legacy adapter vocabulary. Map them explicitly: `ASSERTED` to `SOURCE_ASSERTION`; preserve `OBSERVED`, `COMPUTED`, `CURATED`; map legacy `ABSENT` to `NOT_REPORTED` only when its original meaning is known. Do not mechanically map `ABSENT` to `NOT_FOUND`.
- Existing `CONFLICT` maps to `CONFLICTING`. Keep legacy spelling at adapter boundaries if compatibility requires it; canonical Reference Core storage uses the names above.
- Existing applicability values may be reused only after adding `UNRESOLVED` and binding each rule to a taxonomy version and explicit condition context.
- TIM-71 implements typed models and non-clinical persistence. It must not be folded into TIM-70's design-only deliverable.

## Consequences

- Annotation coverage can distinguish inapplicable, unassessed, unreported, unsupported and genuinely not-found data.
- Numeric zero remains a real value.
- Provider claims, computed results, observations and curated records remain distinguishable and auditable.
- Consumers must handle non-present states explicitly rather than testing only for null or empty arrays.
- Taxonomy and applicability rules become versioned contracts and can evolve without rewriting historical assertions.

## Required conformance fixtures

1. A measured frequency of zero serializes as `ZERO` with a numeric zero value.
2. A source response omitting a field serializes as `NOT_REPORTED`, not `NOT_FOUND`.
3. A completed supported lookup with no matching record may serialize as `NOT_FOUND`.
4. A skipped stage serializes as `NOT_ASSESSED`; a failed provider call serializes as `ERROR`.
5. An inapplicable category serializes as `NOT_APPLICABLE`; missing reference/transcript context yields `UNRESOLVED` applicability.
6. Unsupported method capability serializes as `UNSUPPORTED`, not `NOT_APPLICABLE`.
7. Ambiguous candidate sets and conflicting source claims retain all candidate/claim references and reason codes.
8. Source assertions from different releases remain append-only and independently traceable.
9. Every category/object-type applicability rule is complete for the declared taxonomy version.
10. Invalid state/value combinations (for example `ZERO` with a string, or `NOT_FOUND` with a value) are rejected.

## Boundary

This contract is for research data organization, annotation provenance and genomic data processing. It does not define pathogenicity interpretation, clinical risk, diagnosis, treatment recommendations or medical decision support.
