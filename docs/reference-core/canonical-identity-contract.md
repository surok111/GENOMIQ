# TIM-68 — Stable GENOMIQ identity and canonical representation

**Status:** Implementation draft, profile `genomiq-object/1`  
**Base:** TIM-66 typed domain contract and TIM-67 PostgreSQL registry  
**Scope:** deterministic identity for typed object representations. This is a research/data identity contract, not a clinical interpretation contract.

## 1. Separate identities

GENOMIQ MUST keep these identifiers separate:

| Value | Meaning | Stable across representation revisions? |
|---|---|---:|
| `genomic_object.object_id` | Registry-owned UUID for an object record | Yes, unless an explicit audited merge/split lifecycle operation occurs |
| `object_representation.representation_id` | UUID for one immutable representation row | No; each representation revision has its own UUID |
| Canonical key | Digest of the versioned inherent representation tuple | Stable only while the profile and tuple remain unchanged |
| Request fingerprint | Identity of an incoming operation/request | No; includes request and algorithm inputs |
| Source/provider accession | External cross-reference or source locator | Provider-controlled; never a GENOMIQ primary key |

A canonical key does not replace the registry UUID. The registry UUID is the durable application handle; the canonical key supports deterministic lookup and semantic comparison. A payload-integrity digest (such as TIM-67's `payload_sha256`) is not a canonical key.

## 2. Profile and byte encoding

Profile identifier: `genomiq-object/1`.

The canonical document is UTF-8 JSON followed by exactly one LF. JSON rules:

- Object keys sorted lexicographically.
- No insignificant whitespace: separators are `,` and `:`.
- ASCII escaping enabled.
- Non-finite numbers forbidden.
- Nulls are explicit where part of the profile.
- Arrays preserve semantic order; no implicit sorting.
- UUIDs, timestamps, lifecycle state, source IDs, provider aliases, ingestion order and audit metadata are excluded unless explicitly listed as inherent fields below.

Canonical key:

`genomiq:object1:sha256:` + lowercase hexadecimal SHA-256 of the canonical bytes.

The profile name, object type, representation type and representation schema version are included in the canonical document. A future semantic change requires a new profile (not a silent change to profile 1). Store/return canonical bytes or the complete tuple alongside the digest; compare full bytes after digest lookup to detect a theoretical collision.

## 3. Type-specific inherent fields

| Object type | Profile 1 canonical fields | Excluded fields / constraints |
|---|---|---|
| SNV | Sequence identity, `start0`, deleted base, inserted base | Registry UUIDs, source VCF padding and aliases |
| SMALL_INDEL | Sequence identity, `start0`, deleted sequence, inserted sequence | Source representation and normalization provenance |
| MNV | Sequence identity, `start0`, deleted sequence, inserted sequence | Implicit decomposition is forbidden |
| SV | Event type, optional interval, ordered breakends with sequence identity, position, orientation and uncertainty | Source IDs and unsupported inferred partner breakends |
| CNV | Reference sequence identity and interval | Copy number and method are observation/method attributes, not locus identity |
| REPEAT_EXPANSION | Reference sequence identity, locus, motif, count semantics | Sample-specific observed repeat count |
| HAPLOTYPE | Not emitted by profile 1 | Requires recursively resolved component canonical keys; UUID-based hashing is forbidden |
| GENE | Stable accession | Symbol is an alias, not primary identity |
| GENOMIC_REGION | Reference sequence identity, interval, region kind | Display labels and aliases |
| TRANSCRIPT | Accession and version | Parent registry UUID is relationship metadata |
| PROTEIN | Accession and version | Parent registry UUID is relationship metadata |

The profile does not claim all representations of a type are biologically equivalent. It identifies the explicit typed representation under the declared schema version. In particular, profile 1 does not normalize sequence edits or infer equivalence between different edit tuples.

## 4. Reference identity

For sequence-dependent objects, profile 1 uses one of two explicit sequence identity forms:

1. `{"kind":"sha256","value":"<lowercase 64-hex sequence digest>"}` when an immutable sequence digest is available.
2. `{"kind":"accession_version","accession":"...","version":"..."}` when both accession and version are present.

Sequence digest takes precedence over accession/version. Assembly display names and contig aliases are provenance and do not alter the key when the sequence digest is the same. An unversioned accession without a sequence digest is unresolved. A human-readable assembly label alone is never sufficient.

For a multi-sequence SV, each breakend carries its own sequence identity. A single-sequence reference context cannot silently stand in for another breakend's sequence. Missing/conflicting reference identity returns unresolved rather than fabricating a key.

## 5. Matching contract

Profile 1 has two related APIs:

**Pair comparison** (`compare_representations`):
- `EXACT`: same object type and identical canonical bytes.
- `DIFFERENT`: both sides have valid canonical identities but canonical tuples differ, or object types differ.
- `UNRESOLVED`: one or both sides cannot be canonically identified under profile 1.

**Candidate lookup** (`match_candidates`):
- `EXACT`: exactly one candidate has identical canonical bytes.
- `AMBIGUOUS`: multiple registry objects have the same canonical identity; return all candidate object UUIDs and do not choose a winner.
- `UNSUPPORTED`: the query or a potentially relevant candidate cannot be identified under profile 1.
- `NOT_FOUND`: no exact candidate exists and all relevant candidates were evaluable.
- `EQUIVALENT`: reserved for a future evidence-backed mapping resolver; profile 1 never emits it.

No automatic cross-reference, cross-assembly, coordinate-liftover or biological-event equivalence is inferred. The previous normalization subsystem's GN-edit/1 key is a distinct sequence-edit profile and must not be conflated with `genomiq-object/1`.

## 6. Composite identity

Haplotype identity cannot include component GENOMIQ UUIDs: UUIDs are storage handles and can differ for semantically identical components. A future profile must resolve each component to its canonical key, include phase status and order semantics, and define deterministic component ordering only where order is not biologically meaningful. If any component is unresolved, the haplotype identity is unresolved. Profile 1 therefore returns `component_canonical_keys_required` for haplotypes.

Transcript/protein parent UUIDs are excluded because accession+version is the intrinsic identity in profile 1. Relationship consistency is validated separately by the domain and registry contracts.

## 7. Persistence and API rules

- Keep `payload_sha256` for payload integrity; do not repurpose it.
- Canonical key is derived and versioned. Persisting it in a later migration must retain profile, canonical bytes (or reconstructible canonical tuple), and collision-check behavior.
- Canonical-key lookup must be atomic when introduced. A key collision with different canonical bytes is a hard conflict, never an overwrite.
- Do not merge registry objects solely because a key matches if lifecycle or historical assertion semantics require a separate audited merge operation.
- A representation update is append-only and creates a new representation UUID. It does not mutate the old canonical payload.
- Provider accessions remain cross-references and are not used to override a canonical identity conflict.

## 8. Conformance tests

The profile is accepted only when tests prove:

- Stable bytes/key for repeated serialization and different registry UUIDs.
- Alias/display metadata does not alter keys when sequence digest is equal.
- Sequence digest, coordinates, allele state, type and schema/profile version do alter keys.
- Unversioned sequence accessions without digest are unresolved.
- Pair comparison and candidate lookup return deterministic exact/different/unresolved and exact/ambiguous/unsupported/not-found outcomes.
- Haplotype UUIDs are never hashed as component identity.
- CNV copy number/method do not change locus identity.
- Full canonical bytes are retained for collision comparison.

## 9. Explicit non-goals

Profile 1 does not normalize variants, establish equivalence across assemblies, infer biological event identity, interpret clinical significance, or assert that an object is supported by an annotation engine. Those operations require separate versioned algorithms and evidence.
