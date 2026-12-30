# ADR: GENOMIQ source catalogue and dataset rights passport

- Status: Proposed
- Scope: Reference Core, TIM-72
- Depends on: TIM-66 object domain, TIM-67 registry, TIM-68 identity, TIM-70 annotation semantics
- Date: 2026-12-31

## Context

GENOMIQ consumes reference datasets, database records, sequence resources, literature metadata and permitted external services. Technical availability does not establish a right to download, retain, transform, bundle, redistribute or use a resource commercially. A provider may expose multiple datasets under different terms; a single dataset may change terms between releases; a composite package may contain components with incompatible obligations.

A provider-level "open" label or a source allowlist is therefore insufficient. Rights must be represented at the narrowest known scope and evaluated for a declared operation, product, territory and time. The catalogue is a provenance and policy input, not legal advice and not a substitute for review of source terms.

## Decision

### 1. Separate catalogue entities and scope

The logical model contains distinct records:

- **Provider**: organization or service operating a source. Provider identity and homepage are descriptive; they do not imply common rights across its resources.
- **Dataset**: named resource or collection with a stable GENOMIQ identifier and provider relationship.
- **Dataset release**: immutable, source-specific release/version or dated snapshot. Rights assessments attach to a release, not merely to a provider or mutable dataset label.
- **Source artifact**: downloaded file, API response batch, archive member or other acquired unit. Retain source URI/locator, media/format, retrieval time, byte size where known, cryptographic digest, and the dataset release it belongs to.
- **Record namespace**: source-defined identifier space and record-level scope. Retain supplied identifiers and namespace version; do not treat them as GENOMIQ primary keys.
- **Rights assessment**: versioned decision about one dataset release or narrower component/artifact/record scope, with evidence, reviewer, policy version, validity interval and explicit permitted operations.
- **Rights evidence**: immutable reference or captured snapshot of the applicable license/terms, notices, API terms, data-use agreement, permission correspondence or review record.

A rights assessment may cover a dataset release by default, with narrower component, artifact or record assessments overriding it. Scope inheritance is explicit and inspectable. A parent permission MUST NOT override a more restrictive child assessment. If multiple applicable assessments conflict, use the most restrictive effective permission and require review; never select the more permissive interpretation automatically.

### 2. Source classes are operational categories, not licenses

Use source classes only to describe the integration mode:

- **A — Open reference data**: candidate for local acquisition and reproducible packaging, subject to the actual license, notices, database rights and scope assessment.
- **B — Licensed data**: access or use depends on a license, subscription, data-use agreement or other documented permission; obligations and limits must be retained.
- **C — Permitted external connector**: data is accessed through an approved service/API under its applicable terms; local persistence, caching, bulk extraction and redistribution are separately evaluated.

A class is not a legal conclusion. Class A does not mean public domain or unrestricted commercial use. Class C does not imply permission to retain response bodies. Candidate source names (including HGNC, NCBI, Ensembl, ClinVar, dbSNP, gnomAD, DGV, repeat resources, PharmVar, CPIC and literature services) are not approved merely by appearing in documentation. Each dataset and release needs its own assessment.

### 3. Rights dimensions

A rights passport MUST record each dimension independently, using explicit allowed, denied, conditional or unknown values:

| Dimension | Question to preserve |
|---|---|
| access | Is acquisition/access permitted, and under what credentials or agreement? |
| automated_access | Are automated, bulk or scheduled requests permitted, with what rate/endpoint limits? |
| transient_processing | May content be processed in memory for the permitted purpose? |
| local_storage | May raw content be stored locally, and for how long/where? |
| caching | Are caches, mirrors, backups and derived indexes permitted, and for what retention period? |
| modification | May content be normalized, transformed, annotated or otherwise modified? |
| derivative_database | May transformed or combined data be included in a database/index, and under what conditions? |
| redistribution_raw | May source artifacts or raw records be redistributed? |
| redistribution_derived | May normalized records, summaries or derived outputs be redistributed? |
| commercial_use | Is the specified use/product permitted commercially? |
| attribution | Required notice, attribution text, placement and machine-readable form. |
| share_alike | Whether reciprocal terms apply, to which covered material and under what trigger. |
| third_party_content | Whether records contain third-party material with separate rights or exclusions. |
| database_rights | Whether sui generis/database rights or extraction restrictions have been assessed. |
| territory | Jurisdictions where the permission applies or is restricted. |
| purpose | Allowed purposes, user groups, research restrictions or field-of-use limits. |

Each dimension supports ALLOWED, DENIED, CONDITIONAL and UNKNOWN. CONDITIONAL requires a machine-readable condition reference and human-readable explanation; it MUST NOT be treated as ALLOWED until all required conditions are satisfied and recorded. UNKNOWN is not permission.

Attribution and share-alike are obligations, not simple booleans. Store the exact obligation text/reference, covered scope, trigger, required notices and propagation instructions. Preserve third-party exclusions and component-level obligations rather than flattening them into a single dataset license label.

### 4. Assessment status and evidence

Assessment status is one of:

- DRAFT — incomplete and not usable for release decisions.
- REVIEW_REQUIRED — evidence exists but review is pending or incomplete.
- APPROVED — reviewed for the stated scope, operations, territory and validity period.
- CONDITIONAL — approved only when named conditions are met.
- REJECTED — requested use is not permitted by the assessment.
- SUSPENDED — temporarily blocked pending a source/legal change or investigation.
- EXPIRED — validity period ended; a fresh review is required.

Every assessment records reviewer/authority, review timestamp, effective-from and effective-until (when known), jurisdiction, scope, policy version, rationale, evidence references, and a digest of captured terms when a snapshot is retained. Record the source terms' publication/effective dates separately from the date GENOMIQ reviewed them.

A mutable URL alone is weak evidence. Where legally and technically permitted, retain a timestamped terms snapshot or exact quoted clauses and a content digest. Otherwise retain the URL, access/retrieval time, relevant section/locator, source version and reviewer note. Do not copy restricted terms or data into an artifact where the agreement prohibits it.

Rights evidence and assessments are append-only. A changed license, new release, corrected review or changed interpretation creates a new assessment/evidence version and preserves prior decisions. Do not rewrite history to make an earlier ingestion appear authorized retroactively.

### 5. Rights evaluation and release gate

Rights are evaluated for an explicit requested action, not as a single global "usable" flag. The evaluator input includes dataset release, all included components/records, action, product/package, commercial context, territory, purpose, date, and policy version.

The evaluator returns exactly one outcome:

- ALLOWED — every applicable requirement is explicitly satisfied.
- DENIED — at least one applicable rule explicitly prohibits the action.
- CONDITIONAL — a documented condition remains to be satisfied.
- UNKNOWN — required evidence or scope is missing, ambiguous or unreviewed.
- EXPIRED — the relied-upon assessment is outside its validity interval.
- REVIEW_REQUIRED — the request requires human/legal review or evidence reconciliation.

The result includes the assessment IDs, evidence references, rule/policy version, evaluated scope, failed or unmet dimensions and human-readable reason codes. It must be reproducible from immutable inputs.

A distributable package is eligible only when every included component passes the requested distribution and product-use checks. Commercial eligibility is a separate evaluation from non-commercial/research eligibility. Attribution and share-alike obligations must be emitted into package metadata and notices. If a package combines components, obligations are retained per component and the package-level result reflects all applicable constraints.

Unknown, expired, suspended, draft, unreviewed or conditional-with-unmet-requirements assessments block packaging and redistribution. Missing rights are not interpreted as open rights. A permissive parent dataset assessment cannot clear a restrictive child record or third-party component.

### 6. Conservative composition

For a composite dataset, index or package:

1. Expand the complete component manifest, including nested and third-party components where known.
2. Resolve effective assessments at the narrowest applicable scope.
3. Evaluate each requested operation independently for each component.
4. Preserve attribution, notice, share-alike, retention, territory and purpose obligations per component.
5. Produce an explainable aggregate decision.

The aggregate decision is no more permissive than the most restrictive applicable component. A component with UNKNOWN rights blocks the relevant distributable action even if all other components are approved. Do not assume that a provider's umbrella license covers third-party records, linked datasets, annotations or downstream aggregations.

### 7. Data model invariants

- Provider, dataset, release, artifact and record namespace have distinct stable identifiers and explicit relationships.
- Release identity is source-defined and immutable; a changed release or snapshot creates a new release record.
- Artifact integrity digest identifies acquired bytes, not license validity or semantic equivalence.
- Rights assessment scope is explicit and cannot silently broaden from one release to all releases.
- Permission is operation-, purpose-, territory- and time-sensitive.
- Each permission/obligation is explicit; absent fields are UNKNOWN, never permissive defaults.
- Record-level restrictions can narrow but cannot silently broaden inherited permissions.
- Every acquisition and publication decision links to the exact release, artifact/record scope, assessment and policy version used.
- Re-importing an artifact does not erase prior releases, assessments, evidence or decisions.

### 8. Compatibility and implementation boundary

This ADR defines the source catalogue and rights passport contract. TIM-73 implements ingestion contracts, staging and adapters against this boundary. Existing ingestion code in `src/genedb`, `src/clinvar_ingest` and `src/cpic_ingest` should be wrapped/reused; this ADR does not require replacing working parsers.

The catalogue must not claim that ClinVar, CPIC, gnomAD or any other aggregator/source grants blanket rights to all linked or embedded content. Source-specific notices and third-party restrictions remain attached to their own scope.

This contract is for research data provenance, source governance and data processing. It does not provide legal advice, clinical interpretation, diagnosis, risk assessment or treatment recommendations.

## Required conformance fixtures

1. A provider with two datasets can have different rights assessments for each dataset.
2. Two releases of one dataset can have different effective terms and assessment histories.
3. An approved dataset release with a restricted child artifact/record denies the affected operation for that child.
4. UNKNOWN, REVIEW_REQUIRED, SUSPENDED and EXPIRED assessments block distributable release.
5. Conditional permission is denied until every named condition is evidenced as satisfied.
6. Commercial use is evaluated independently and cannot be inferred from local storage or research access.
7. Raw redistribution, derived redistribution, local storage, caching and derivative-database inclusion are independent dimensions.
8. Composite package evaluation preserves per-component attribution and share-alike obligations.
9. A third-party component with unknown rights blocks the relevant package operation.
10. Conflicting applicable assessments resolve conservatively and produce REVIEW_REQUIRED or DENIED with traceable reasons.
11. An updated terms snapshot creates a new evidence/assessment version without rewriting the previous decision.
12. The same evaluator inputs and policy version produce the same decision and explanation.

## Consequences

- Source availability and rights permission become separate, auditable facts.
- Ingestion and packaging can be gated before restricted content is acquired or redistributed.
- Legal obligations can be propagated into package manifests without flattening component-specific terms.
- Rights decisions are reproducible and explainable, and can be re-evaluated when terms or intended use change.
- Implementations must explicitly handle unknown and conditional rights rather than relying on permissive defaults.
