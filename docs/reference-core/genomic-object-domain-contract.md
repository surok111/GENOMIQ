# GENOMIQ Genomic Object Domain Contract

**Status:** Draft — M1 / TIM-66  
**Scope:** domain vocabulary and typed representation contracts. Identity/canonical hashing is specified separately in TIM-68; PostgreSQL persistence in TIM-67.

## 1. Design invariants

1. A `GenomicObject` is a GENOMIQ-owned domain entity. Provider identifiers (ClinVar, dbSNP, Ensembl, RefSeq, HGNC and others) are cross-references, never the primary GENOMIQ identity.
2. The common envelope does not replace type-specific payloads. A type discriminator must resolve to exactly one compatible representation.
3. A biological object, one of its representations, an observation, a source assertion and a computational result are distinct concepts. This contract models objects and representations only.
4. Reference context is explicit whenever sequence coordinates or alleles depend on it. Never merge objects across assemblies/sequences by coordinate coincidence.
5. Unsupported object classes remain representable as declared domain types, but are not thereby supported by normalization, annotation or ingestion engines.
6. No diagnosis, pathogenicity classification, clinical risk or treatment recommendation fields are part of this domain.

## 2. Common object envelope

Conceptual Python contract:

```python
class GenomicObject:
    id: UUID                    # GENOMIQ-owned, stable after assignment
    object_type: ObjectType     # closed, versioned vocabulary
    lifecycle_state: ObjectState
    created_at: datetime
    representations: tuple[ObjectRepresentation, ...]
    relationships: tuple[ObjectRelationship, ...]
```

`ObjectType` values:
- `SNV`
- `SMALL_INDEL`
- `MNV`
- `SV`
- `CNV`
- `REPEAT_EXPANSION`
- `HAPLOTYPE`
- `GENE`
- `GENOMIC_REGION`
- `TRANSCRIPT`
- `PROTEIN`

The envelope deliberately excludes a universal `chromosome/start/ref/alt` tuple: those fields are not meaningful for every object type.

`ObjectState` describes registry lifecycle only (for example active, deprecated, merged, split). It must not encode evidence quality, clinical status or source availability. Merge/split operations retain audit history and old identifiers as resolvable aliases; they do not silently rewrite historical assertions.

## 3. Representation envelope and reference context

```python
class ObjectRepresentation:
    id: UUID
    object_id: UUID
    representation_type: str
    schema_version: str
    reference_context: ReferenceContext | None
    payload: TypedRepresentation
    valid_from: datetime
    supersedes_representation_id: UUID | None
    created_at: datetime

class ReferenceContext:
    assembly_accession: str | None
    assembly_name: str | None
    sequence_accession: str | None
    sequence_version: str | None
    sequence_digest: str | None
```

A coordinate-bearing representation must identify its reference sequence unambiguously using an accession/version or a release-pinned sequence digest. A human-readable assembly label alone is insufficient for canonical identity. Non-coordinate objects may omit sequence context where the relevant accession/version is sufficient.

Representation changes are append-only. A new normalization algorithm, reference release or canonical form creates a new representation version; it does not overwrite the prior representation.

## 4. Typed representation contracts

| Object type | Required typed payload | Important constraints |
|---|---|---|
| SNV | sequence edit with one deleted and one inserted nucleotide | Both alleles are one valid base; reference context required; no symbolic alleles |
| SMALL_INDEL | sequence edit with insertion, deletion or delins | At least one of deleted/inserted sequence is non-empty; not both; sequence alphabet and bounds validated |
| MNV | sequence edit replacing a contiguous sequence with a different sequence | Both sequences non-empty; lengths may differ only if explicitly allowed by the selected MNV definition; must not collapse into multiple independent objects without an explicit decomposition relation |
| SV | structural event type plus one or more breakends/intervals | Event type and breakend cardinality are explicit; orientation and uncertainty are retained; symbolic event is not coerced into small variant |
| CNV | genomic interval plus copy-number observation/representation | Interval and reference context required; copy number is not assumed to be integer unless source/method says so; ploidy/sample context belongs to an observation, not object identity |
| REPEAT_EXPANSION | repeat locus, motif and repeat-unit representation | Motif normalization rules and count semantics are versioned; observed repeat count belongs to a sample observation, not the locus object |
| HAPLOTYPE | ordered/phased set of component object references | Phase set, haplotype membership and ordering semantics explicit; unresolved phase is not fabricated |
| GENE | gene locus/accession identity and optional genomic location representation | Gene symbol is an alias, not a stable primary key; transcript membership is represented by typed relationships |
| GENOMIC_REGION | reference sequence plus interval | Interval convention and reference context explicit; region kind is optional controlled vocabulary |
| TRANSCRIPT | transcript accession/version and gene relationship | Version is retained; transcript-to-gene relation is explicit; coordinates use the transcript's reference context |
| PROTEIN | protein accession/version and transcript/gene relationship where known | Protein sequence/version context retained; amino-acid positions are not genomic coordinates |

### 4.1 Sequence edit primitive

For SNV, SMALL_INDEL and MNV, the domain-level edit primitive is:

```python
class SequenceEdit:
    sequence_accession: str
    sequence_version: str | None
    start0: int          # zero-based interbase coordinate
    deleted_sequence: str
    inserted_sequence: str
```

The edit is applied to the identified reference sequence at `start0`. Insertion has an empty deleted sequence; deletion has an empty inserted sequence; delins has both non-empty. SNV requires both lengths to equal one. The primitive is not a replacement for the existing VCF/normalization API: adapters must explicitly translate its coordinate and anchoring conventions and prove round-trip equivalence with fixtures before integration.

### 4.2 SV breakend primitive

A breakend records sequence identity, interbase position, orientation and optional uncertainty interval. An SV payload contains a controlled event type and the required breakends or interval. The contract must support events whose full biological structure cannot be reduced to a single interval. Missing partner breakends remain explicitly unresolved rather than inferred.

### 4.3 Haplotype primitive

A haplotype representation references component GENOMIQ object IDs and carries phase semantics. It must not duplicate component variant payloads as independent authoritative records. Partial or uncertain phase is represented as such; ordering is meaningful only where the source or method establishes it.

## 5. Typed relationships

```python
class ObjectRelationship:
    id: UUID
    subject_object_id: UUID
    predicate: RelationshipType
    object_object_id: UUID
    context: dict | None
    valid_from: datetime
    supersedes_relationship_id: UUID | None
```

Initial controlled predicates and direction:

- `PART_OF`: component → containing object (for example variant → haplotype).
- `LOCATED_IN`: genomic object → genomic region.
- `TRANSCRIPT_OF`: transcript → gene.
- `PROTEIN_PRODUCT_OF`: protein → transcript (or gene only where transcript is unknown and that limitation is explicit).
- `COMPONENT_OF`: component → composite structural object.
- `MEMBER_OF`: member → collection/group where the group type permits membership.
- `OVERLAPS`: symmetric interval relation; query-derived unless deliberately persisted with method/context.

Each predicate has declared allowed subject/object types, direction, cardinality and temporal semantics. Do not use a generic untyped edge to bypass these constraints. Inverse traversal is derived from the predicate definition, not stored as a second contradictory edge. Relationship context may carry phase or method details but not arbitrary replacement semantics.

## 6. Annotation applicability

Applicability is a capability matrix, not a claim that data exists. A category can be applicable while no source has assessed it. Annotation values and missingness states are defined in TIM-70.

| Category | SNV / small indel / MNV | SV / CNV | Repeat | Haplotype | Gene / region | Transcript | Protein |
|---|---:|---:|---:|---:|---:|---:|---:|
| Functional consequence | Yes | Yes, event-aware | Yes, repeat-aware | Conditional | Contextual | Yes | Yes |
| Population frequency | Yes | Yes, method-aware | Conditional | Conditional | No generic allele frequency | No | No |
| Gene/context | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| Transcript/protein consequence | Yes | Conditional | Conditional | Conditional | Via relationships | Yes | Yes |
| Structural attributes | No | Yes | Repeat structure | Composite structure | Region attributes | Transcript structure | Protein structure |
| Repeat attributes | No | No | Yes | Conditional | Locus context | Conditional | No |
| Haplotype/phase | Conditional | Conditional | Conditional | Yes | No | No | No |
| Source assertions | If source supports object/context | If source supports object/context | If source supports object/context | If source supports object/context | If source supports object/context | If source supports object/context | If source supports object/context |
| Research evidence | If evidence explicitly concerns object | Same | Same | Same | Same | Same | Same |

“Conditional” means the category requires a declared method, context or relationship; it must not be silently treated as generally applicable. “No” means the object type does not accept that category directly; a related object may carry it.

## 7. Capability status (separate from domain existence)

| Object type | Domain contract | Current engine support |
|---|---|---|
| SNV | Defined here | Existing small-variant normalization/annotation path; verify exact supported contract |
| SMALL_INDEL | Defined here | Existing small-variant normalization path within its documented limits |
| MNV | Defined here | Model-only until exact normalization/projection support is verified |
| SV | Defined here | Planned |
| CNV | Defined here | Planned |
| REPEAT_EXPANSION | Defined here | Planned |
| HAPLOTYPE | Defined here | Planned |
| GENE | Defined here | Existing gene catalogue; not yet universal object registry |
| GENOMIC_REGION | Defined here | Model-only |
| TRANSCRIPT | Defined here | Existing VEP/MANE transcript context; not yet universal object registry |
| PROTEIN | Defined here | Model-only |

This table is intentionally conservative. “Existing” means a related implementation exists, not that it already persists a GENOMIQ object ID under this contract. Engine capabilities must be recorded separately and tested per operation.

## 8. Validation rules

- Discriminator and payload type must match exactly.
- Coordinates are non-negative; interval end is greater than or equal to start, with empty interval permitted only for insertion edits.
- Sequence alphabets are validated by molecule type; ambiguous symbols are retained only when the selected representation schema allows them.
- Coordinate-bearing payloads must resolve to the declared sequence and remain within its known length.
- Cross-reference identifiers do not substitute for reference context or GENOMIQ identity.
- Relationships must satisfy predicate-specific type/cardinality constraints and must not introduce invalid cycles where the predicate forbids them.
- Missing, unknown, unsupported and not-applicable are not encoded as zero, empty allele or fabricated relationship.
- Raw provider payloads are not embedded in typed domain fields; they belong to source artifact/record storage under the rights policy.

## 9. Boundary with adjacent work

- **TIM-67:** additive PostgreSQL object registry and type-specific representation tables; this contract does not prescribe migration filenames or legacy-table rewrites.
- **TIM-68:** stable GENOMIQ identity, equivalence, canonical serialization/hash, collision and ambiguity rules. This document intentionally does not define a final hash algorithm.
- **TIM-70:** annotation taxonomy, value states and applicability semantics; the matrix above is a domain-level starting contract.
- **Normalization Engine:** existing small-variant behavior remains unchanged. Integration is through an adapter and regression fixtures, not a silent rewrite.
- **Source rights:** source identifiers and payloads remain subject to dataset/release rights; this domain contract grants no copying or redistribution rights.

## 10. M1 decisions (resolved for schema version 1)

The following decisions are normative for the first implementation. Any later change requires a new representation schema version and migration/compatibility review.

1. **Sequence alphabet:** nucleotide edit and repeat-motif fields accept uppercase `A`, `C`, `G`, `T`, `N` only in schema v1. Lowercase is rejected rather than silently normalized. Protein sequence payloads are not introduced in v1; protein objects retain accession/version and parent references.
2. **MNV boundary:** MNV is a contiguous replacement with two non-empty, unequal-to-each-other sequences of equal length and at least two bases. Any length-changing replacement is SMALL_INDEL. Decomposition into multiple objects is explicit and never implicit.
3. **SV vocabulary/cardinality:** `DELETION`, `DUPLICATION`, `INVERSION`, and `TRANSLOCATION` require two breakends when represented by breakends; `INSERTION` permits one or two; `BREAKEND` requires one; `OTHER` permits one or more. An interval-only representation is permitted where the event can be represented by a bounded interval. Multi-sequence events use assembly-level reference context (sequence accession omitted) or an explicitly versioned sequence digest; a single sequence accession must not be used to imply both sides of a translocation.
4. **Haplotype uncertainty:** component membership is retained as explicit GENOMIQ object references. `PHASED`, `PARTIALLY_PHASED`, `UNPHASED`, and `UNKNOWN` are distinct states. Component order is authoritative only for a representation whose source/method explicitly establishes order; no phase or order is inferred from tuple position. Sample-specific phase observations remain outside object identity.
5. **Relationship semantics:** `TRANSCRIPT_OF` is the only transcript-to-gene predicate. Haplotype components use `PART_OF`. `MEMBER_OF` is reserved and rejects all pairs until a typed collection/group object is introduced. `PART_OF`, `LOCATED_IN`, `TRANSCRIPT_OF`, `PROTEIN_PRODUCT_OF`, and `COMPONENT_OF` are acyclic independently by predicate; `OVERLAPS` is symmetric/query-derived and is not cycle-checked. Inverse edges are derived, not duplicated.
6. **Reference validation:** coordinate-bearing payloads require reference context. Where a single sequence accession is supplied, it must match the payload sequence accession; sequence versions must match where both sides provide one. Multi-sequence structural events require assembly-level context or a digest and retain each breakend's sequence accession.
7. **Numeric values:** copy number is a finite, non-negative numeric value when present. `NaN`, positive/negative infinity, booleans and negative values are invalid.
8. **Capability claims:** the capability map is conservative and describes current operation support, not mere object representability. Any `SUPPORTED` entry must be backed by an existing tested operation; MNV remains model-only until exact normalization/projection support is demonstrated.

## 11. Acceptance checklist for TIM-66

- [ ] Every listed object type has a distinct typed payload contract.
- [ ] Invalid discriminator/payload combinations are rejected.
- [ ] Relationship predicates have explicit semantics and allowed type pairs.
- [ ] Applicability matrix is machine-testable and does not imply data availability.
- [ ] Supported/model-only/planned capability status is distinct from object type.
- [ ] Fixtures cover supported and unsupported types and missing/ambiguous context.
- [ ] Existing small-variant normalization contract remains unchanged.
- [ ] No clinical interpretation fields are introduced.
