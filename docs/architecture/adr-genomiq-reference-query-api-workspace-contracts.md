# ADR: Reference Query API and Workspace Research Result Contracts

- Status: Proposed
- Issue: TIM-78
- Scope: design contract; implementation follows in TIM-79.
- Boundary: research/data access only; no clinical interpretation or medical decision support.

## Context

GENOMIQ reference data is persisted independently from user-owned Workspace state. The API must expose stable, versioned reads across genomic objects, immutable representations, canonical identities, source cross-references, annotations, assertions, evidence, reference releases, and provenance. Workspace projects, files, imports, operations, runs, and user-facing result views must not be stored in reference-source tables or treated as reference facts.

## Decision

### 1. API versioning and compatibility

- Public contracts are versioned under `/api/v1`; changes that alter meaning or wire shape require a new major API version.
- Every response includes `api_version` and a request/correlation identifier.
- Enum values and taxonomy/profile versions are explicit data, not inferred from display labels.
- Clients tolerate additive response fields and unknown enum values by preserving them as unsupported/unknown.
- Serialization preserves distinctions among numeric zero, absent values, explicit unknown states, not-reported, not-found, not-assessed, unsupported, ambiguous, conflicting, and error.

### 2. Reference Query surface

The read API is organized around these resources:

- `objects`: stable object UUID, object type, identity status, and available representations.
- `representations`: immutable representation UUID, profile/version, canonical digest, payload-integrity digest, and reference context.
- `identities`: canonical identity and deterministic match outcomes; no probabilistic identity assignment or implicit object merge.
- `cross-references`: namespaced external identifiers, source release, mapping status, and recorded evidence.
- `annotations`: typed annotation items with category, kind, applicability, value state, typed value, taxonomy version, and provenance.
- `assertions`: immutable source/computed/curated assertions, subject, predicate, applicability, value state, provenance, and lifecycle relations.
- `evidence`: evidence metadata, integrity digest, evidence type, links to assertions, and rights-aware availability; restricted bytes are not exposed by default.
- `releases`: immutable reference release identity, version, status, member artifacts, rights context, validation and supersession metadata.
- `provenance`: source-context snapshots and run manifests sufficient to trace a returned fact to its captured inputs and software context.

Queries may expand related resources, but must return stable identifiers and explicit links rather than embedding unbounded graphs. Pagination uses opaque cursors with deterministic ordering and a documented stable tie-breaker. Filters are typed, composable, and reject unsupported operators rather than silently ignoring them. Sorting is allow-listed and deterministic.

### 3. Query response envelope and semantics

A successful response contains:
- `api_version`, `request_id`, and `data`;
- optional `page` metadata (`next_cursor`, `has_more`);
- optional `included` related resources keyed by resource type and stable ID;
- explicit `warnings` for partial or rights-limited results.

A resource is never omitted merely because its value is unknown. Annotation/assertion value-state fields remain explicit. An empty collection means no matching records were found in the queried scope; it does not mean a measured value of zero. Missing provenance is reported as unknown/not captured, never reconstructed or fabricated.

Errors use a stable envelope with machine-readable `code`, safe `message`, `request_id`, and optional field-level details. Distinguish invalid query, unsupported filter, not found, conflict/ambiguous match, unavailable release, forbidden/rights-restricted data, and internal processing failure. Do not leak restricted source payloads in error details.

### 4. Core query operations

The contract defines these logical operations (transport may be REST endpoints or equivalent typed handlers):

- Retrieve one object by registry UUID; list/search objects by supported typed identifiers and filters.
- Retrieve object representations and representation history.
- Resolve a namespaced external cross-reference with explicit outcomes: exact, equivalent (only with registered evidence-backed rule), ambiguous, unsupported, not_found.
- List annotations for an object/representation with filters for category, kind, applicability, value state, source, release, and taxonomy version.
- Retrieve assertions for a subject/predicate and expand evidence and provenance.
- Retrieve evidence metadata and rights-aware content availability.
- Retrieve reference release metadata and determine whether a requested release is available and valid.
- Retrieve run manifests and compare runs without mutating either run.

Every query that can depend on reference data accepts an explicit release selector or returns the exact release context used. It must never silently substitute the latest release when a pinned release was requested.

### 5. Workspace entities are a separate bounded context

Workspace-owned entities are distinct from reference-domain entities:

- Project and project membership.
- Imported file and immutable file/blob metadata.
- Import job and import validation report.
- Operation/tool definition and pinned tool version.
- Run/operation execution linked to a run manifest.
- Result set, result item, table/chart view state, and export job/artifact.
- User preferences, Researcher/Student presentation mode, and saved filters.

Workspace records reference reference-domain objects, representations, releases, and run manifests by stable IDs. They do not duplicate or mutate reference facts. Imported user files remain user-owned artifacts; ingestion into the reference catalogue is a separate, rights-governed workflow.

### 6. Research result contract

A result item carries:
- stable result and subject identifiers;
- operation/tool name, version, and run-manifest ID;
- pinned input identifiers and reference release;
- typed output fields with units/coordinate conventions where applicable;
- annotation/assertion/evidence references;
- provenance completeness and explicit warnings;
- status and machine-readable reason codes for unsupported, partial, blocked, failed, or ambiguous outcomes.

Tables and charts are projections of the same typed result records. Sorting, filtering, grouping, and export must not alter underlying values or suppress uncertainty/provenance. A view may collapse details visually, but the complete semantics remain accessible.

### 7. Researcher and Student modes

Both modes use the same API, engine, identifiers, values, uncertainty states, provenance, and reference releases. Student mode may add explanations, guided workflows, and simplified presentation. It must not change scientific facts, remove uncertainty, relabel missing data as negative, or hide provenance in a way that changes meaning. Presentation mode is a Workspace preference, not an engine or data-model fork.

### 8. Local-first and package model

Projects and user files are local-first Workspace data. Reference data may be installed or cached as immutable, versioned packages. Package metadata includes release identity, member digests, rights assessment/policy, validation status, and compatibility requirements. Cache absence, stale packages, and unavailable releases are explicit states. Offline queries may use an installed pinned release and must identify it in every response; no online/offline substitution is implicit.

### 9. Export contract

Initial export formats:
- JSON for lossless structured results and provenance.
- CSV/TSV for tabular projections, with a companion schema/metadata file documenting column types, units, coordinate conventions, null/value-state semantics, and provenance references.
- Annotated VCF only when a versioned field mapping defines exact INFO/FORMAT semantics, cardinality, escaping, coordinate conventions, and source/provenance representation. Unsupported or lossy fields must be reported; no silent dropping or invented values.

Every export records the source result set, operation/run manifest, reference release, export schema/version, and generation time. Rights restrictions are enforced for evidence content and source-derived material. Export must not imply clinical validity or recommendations.

### 10. Security, rights, and audit

- Authorization is evaluated for Workspace project/file access and separately for source/evidence content access.
- Rights policy applies to storage, processing, caching, commercial use, and redistribution independently.
- Query metadata may indicate that evidence exists while content is unavailable due to rights; this is distinct from evidence not captured.
- All mutating Workspace operations and exports are auditable. Reference resources remain append-only and are changed only through new versioned records/releases.
- API responses avoid exposing local filesystem paths, secrets, or restricted source payloads.

## Contract examples

### Object query response (illustrative)

```json
{
  "api_version": "v1",
  "request_id": "req_example",
  "data": {
    "id": "object-uuid",
    "object_type": "SNV",
    "identity_status": "EXACT",
    "representations": [
      {
        "id": "representation-uuid",
        "profile_id": "genomiq-c14n-json-v1",
        "canonical_digest": "sha256:...",
        "reference_context": {
          "assembly_accession": "GCA_...",
          "coordinate_system": "0-based-half-open"
        }
      }
    ]
  }
}
```

### Annotation result (illustrative)

```json
{
  "id": "annotation-uuid",
  "category": "population_frequency",
  "kind": "OBSERVED",
  "applicability": "APPLICABLE",
  "value_state": "ZERO",
  "value": { "type": "decimal", "value": "0" },
  "taxonomy_version": "genomiq-annotation-v1",
  "provenance": {
    "source_context_id": "source-context-uuid",
    "release_id": "release-uuid"
  }
}
```

The example is a data-contract illustration, not a clinical interpretation.

## Consequences

- API and Workspace storage boundaries remain explicit and independently evolvable.
- Query results can be traced to immutable source and run context.
- Student and Researcher modes cannot diverge scientifically.
- Export correctness becomes testable against versioned schemas and typed semantics.
- TIM-79 must implement the Workspace integration, local-first persistence, history, and export workflows against these contracts.

## Conformance scenarios

1. Query an object and verify stable object/representation IDs and exact reference context.
2. Resolve a namespaced cross-reference and preserve ambiguous/unsupported/not-found outcomes.
3. Query annotations and prove ZERO differs from UNKNOWN, NOT_REPORTED, and NOT_FOUND.
4. Query an assertion and retrieve its evidence links, source context, rights passport, and run manifest.
5. Pin an older reference release and verify no latest-release substitution occurs.
6. Paginate a filtered query and verify deterministic ordering with no duplicates or gaps.
7. Reject unsupported filters and sort keys with stable error codes.
8. Return partial results with explicit warnings when evidence content is rights-restricted.
9. Verify Student and Researcher views expose identical underlying values, states, and provenance.
10. Export JSON and round-trip all typed values and provenance references.
11. Export CSV/TSV with companion schema preserving units, null semantics, and coordinate conventions.
12. Reject or explicitly report unsupported annotated-VCF mappings rather than silently dropping fields.
13. Verify Workspace projects/files/imports/runs/results are not persisted in reference-source tables.
14. Verify offline query identifies the exact installed release and reports unavailable packages explicitly.
15. Verify error responses do not leak restricted payload bytes or local filesystem paths.
16. Verify no endpoint or result field provides diagnosis, pathogenicity classification, patient risk, treatment recommendations, or medical decision support.
