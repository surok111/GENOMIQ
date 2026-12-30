# ADR: GENOMIQ object identity and canonical representation

- Status: Proposed
- Scope: Reference Core, TIM-68
- Depends on: genomic object domain contracts and PostgreSQL object registry
- Date: 2026-12-31

## Context

GENOMIQ must distinguish a durable domain object from the many ways that object can be represented by tools, standards, databases, reference releases, and coordinate systems. An external accession, display coordinate, VCF row, or representation hash is not a durable GENOMIQ identity.

The registry stores caller-supplied object_id and versioned object_representation records. Its current payload_sha256 is an integrity check for a stored payload; it is not a semantic identity key.

## Decision

### 1. Durable object identity

- genomiq_object_id is an opaque UUID assigned once when a new GENOMIQ object is created.
- It is immutable and never derived from an external database identifier, coordinate string, display label, or mutable canonicalization algorithm.
- An object's type is immutable. A type change requires an explicit domain migration (for example, merge/split) with provenance.
- IDs are never recycled. Merge, split, deprecation, and supersession preserve historical IDs and are represented as explicit lifecycle/relationship events.
- Repeated creation requests may reuse an existing ID only when the caller has established that the request targets that object. UUID idempotency is not semantic deduplication.

### 2. Representation identity and versioning

Each representation is an immutable, typed, versioned statement of how an object is described. A representation retains its UUID, owning object UUID, object type, representation kind, schema/canonicalization version, complete typed payload, reference context where applicable, timestamps, supersession link, and payload integrity digest.

A changed payload, reference context, or canonicalization schema creates a new representation record, not a new object by itself. Existing representation records are never rewritten in place. The payload digest answers whether stored content is unchanged; it does not establish biological/domain equivalence.

### 3. Reference context

For sequence-coordinate-dependent representations, identity-sensitive canonical input includes assembly/release where available, sequence accession and version, sequence digest plus algorithm where available, and coordinate convention/normalization profile version.

Sequence accession alone is insufficient where versions or sequence content can differ. Assembly labels are descriptive, not proof of sequence equivalence. If required context is absent or unresolved, matching must not silently assume a build or sequence.

For gene/transcript/protein entities, include the relevant namespace, accession, and version policy. Versionless and versioned accessions are not silently interchangeable.

### 4. Canonical serialization

Canonicalization is typed and versioned per representation kind, not a generic sort-all-fields operation.

For profile genomiq-c14n-json-v1:

1. Validate the payload against its declared object and representation schema before serialization.
2. Serialize a JSON data model as UTF-8, normalize strings to Unicode NFC, order object keys deterministically, omit insignificant whitespace, and use deterministic escaping.
3. Preserve array order unless the representation contract explicitly declares the collection unordered. For unordered collections, canonicalize members first and sort by canonical UTF-8 bytes; reject semantically invalid duplicates.
4. Encode integers as integers. Decimal quantities use a declared decimal encoding. Binary floating-point values, NaN, and infinities are prohibited in canonical identity payloads.
5. Preserve distinctions between absent, unknown, not-applicable, and explicitly empty values wherever the domain contract distinguishes them.
6. Include reference context and every field affecting semantic interpretation. Exclude ingestion timestamps, database row IDs, source display formatting, and external labels unless declared semantically relevant.
7. Prefix serialized bytes with a domain/version/type envelope before hashing.

Canonical digest: SHA-256("GENOMIQ:CANONICAL-REPRESENTATION:v1\\0" || object_type || "\\0" || profile_id || "\\0" || canonical_bytes). Persist the exact envelope and profile identifier. Digests from different profiles/versions are not directly comparable. The digest identifies a canonical representation under a profile, not the durable object.

### 5. Matching outcomes

Every matching request returns exactly one outcome:

- exact: same stored representation under the same canonicalization profile and reference context.
- equivalent: an approved deterministic equivalence rule establishes the same semantic object despite representational differences; return the rule and evidence.
- ambiguous: multiple candidates or insufficient context prevent a unique decision. Return candidate IDs and reasons; do not select one automatically.
- unsupported: object/representation kind or requested transformation is outside supported matching capability.
- not_found: supported matching completed and no candidate met the contract.

A match result includes rule/profile version, reference context considered, candidate set, and reason codes. Callers may request exact-only or approved-equivalence matching. No fuzzy coordinate or identifier matching is implicit.

### 6. New object versus new representation

Create a new object when no candidate is found under supported deterministic rules, or domain review establishes a distinct semantic entity.

Create a new representation version on an existing object when the semantic object is unchanged and only its normalization, schema, reference projection, or source-specific form changes, and the link to the existing object is established by an approved deterministic rule or explicit reviewed decision.

Never merge objects solely because external IDs, labels, coordinates, or payload digests match. Never split or merge automatically when reference contexts disagree or mapping is ambiguous.

### 7. External cross-references

ClinVar, dbSNP, Ensembl, RefSeq, HGNC, and other external identifiers are namespaced cross-references, never primary keys.

A cross-reference retains source namespace and supplied identifier, normalized identifier only when a namespace-specific rule exists, source release/version and retrieval provenance where available, target GENOMIQ object ID, and mapping status/evidence.

The same external identifier may map to multiple objects, and multiple identifiers may map to one object. Uniqueness is scoped to the source namespace/release and actual source constraints, not assumed globally. Collisions and one-to-many mappings remain explicit and cannot overwrite or silently redirect an existing mapping.

## Consequences

- Caller-supplied UUIDs in the existing registry remain valid durable identifiers.
- Existing payload_sha256 remains an integrity digest only. A separate canonical digest/profile is required for semantic matching.
- Reference context needs a typed, validated contract rather than arbitrary unversioned JSON for identity-sensitive operations.
- TIM-69 should implement representation history and cross-reference persistence without making external identifiers or canonical hashes primary keys.
- Canonicalization profiles and equivalence rules must be versioned, test-fixtured, and reproducible.

## Required fixtures and tests

1. Same typed payload and reference context produce identical canonical bytes and digest across repeated runs.
2. Object-key insertion order and equivalent Unicode NFC forms do not change the digest.
3. Ordered haplotype components remain order-sensitive when phase/order semantics require it; explicitly unordered components canonicalize deterministically.
4. Different sequence versions, sequence digests, assemblies, or coordinate profiles do not silently collide.
5. A representation schema/profile upgrade creates a new representation version while preserving object ID.
6. Same external accession in different namespaces or releases does not collide.
7. One external identifier mapping to multiple GENOMIQ objects remains representable and yields ambiguous when queried without disambiguating context.
8. Equivalent representations map deterministically only through a registered, versioned equivalence rule.
9. Unsupported representation kinds return unsupported; supported no-match searches return not_found.
10. Repeated registration with the same caller-supplied UUID and identical content is idempotent; reusing it for different content is a conflict.

## Implementation boundary

This ADR specifies identity semantics; it does not introduce clinical interpretation, pathogenicity inference, or medical decision support. It does not authorize probabilistic identity resolution. Any future probabilistic candidate ranking must remain separate from deterministic identity matching and must never silently assign an object ID.
