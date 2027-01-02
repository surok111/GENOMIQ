# Variant Model — existing parser contract gap assessment

**Work item:** TIM-82  
**Purpose:** prepare a precise review packet for the tech lead. This is an observation of the existing contract and implementation, **not** a proposed replacement or an approved Parser → Variant Model interface. No parser code or contract was changed.

## Existing binding contract

The repository contains `docs/wes-wgs/TIM-53-vcf-input-contract.md`, contract `genomiq-wes-wgs-vcf-input`, version 1.9.

The binding input scope is:
- text VCF 4.2–4.5 and gzip-compressed text VCF;
- one sample column or sites-only input;
- BCF, multisample VCF and other versions are not analysis inputs under this contract;
- original ALT ordering is retained; ALT indexes are one-based;
- malformed lines can be retained as unparsed records and findings;
- independent ALT siblings are classified separately where safe;
- source POS remains source text at the ingestion layer; normalization is a later stage;
- no silent repair of source text.

This is a binding **input/validation contract**, not a complete typed DTO schema for all VCF header, INFO, FORMAT and sample values.

## Existing parser-facing structures

### `Inspection`

The parser's returned `Inspection` includes:
- file and structural outcomes;
- file-level findings;
- `RecordView` tuple;
- VCF version and declared build;
- sites-only flag and external germline assertion;
- source SHA-256 and byte size;
- record/allele counts, streaming buffer measurements and completion/identity flags;
- contract ID and version.

It does not expose a durable typed VCF header snapshot, raw header lines, complete header declarations, explicit sample IDs/order or a source-byte storage reference.

### `RecordView`

The current record view exposes:
- line number and retention/record state;
- retained source line as text;
- source text fields: CHROM, POS, ID, REF, ALT, QUAL, FILTER, INFO, FORMAT and sample text;
- genotype state and genotype text;
- ordered `AlleleView` values;
- some parser-derived fields (locus/call key/content hash/eligibility and attributes).

It is mutable and is an inspection result, not a durable immutable source-domain DTO. POS is `pos_text`, not a validated integer coordinate. The exact source line is text after the parser's line reader has removed LF and optional CR.

### `AlleleView`

The current allele view exposes:
- one-based original ALT index;
- original ALT token;
- primary class, reasons, state and storable flag.

This is useful evidence for a per-ALT projection, but the Variant Model must preserve the parent source record and must not renumber original GT allele indexes.

### `Finding`

The current finding exposes code, severity, scope, message, line number, field, a bounded value and a rule reference. It does not expose all the proposed Variant Model diagnostic coordinates (for example a first-class ALT index and sample identifier) or a structured processing-impact field. These gaps must be discussed, not silently patched in the adapter.

## Contract gap matrix

| Concern | Existing parser/contract evidence | Variant Model need | Tech-lead confirmation required |
| --- | --- | --- | --- |
| Artifact identity | SHA-256 and byte size in Inspection; artifact ID in persistence | Stable artifact identity and exact source-byte availability state | Confirm artifact ID/reference and byte-retention owner |
| Header | Parser reads header; Inspection exposes version/build/sites-only, not raw header snapshot | Raw header lines, fixed columns, sample order and typed declarations | Confirm whether parser will expose header DTO or header snapshot reference |
| Record raw data | RecordView has retained line text and source text fields | Immutable source record with exact raw bytes or durable source-line reference | Confirm byte/text encoding and retention guarantees |
| Coordinates | RecordView has `pos_text`; source VCF POS is 1-based | Preserve original POS token and validated 1-based numeric value separately | Confirm malformed POS representation and coordinate guarantees |
| ALT ordering | AlleleView has one-based index and original token | Preserve every original ALT index and parent linkage | Confirm indexes include invalid/empty tokens and how whole-field ALT='.' is represented |
| GT | RecordView has genotype state/text; parser validates MVP genotype cases | Preserve exact GT, allele indexes, ploidy, each separator, partial missingness and phase set | Confirm whether parser provides parsed GT or only raw GT; confirm support beyond diploid MVP |
| INFO/FORMAT | Raw INFO/FORMAT/sample text and checks for selected named fields | Typed values, raw tokens, declaration type and Number=A/R/G/fixed cardinality | Confirm header declaration availability and typed-value responsibility |
| Multisample | Contract 1.9 rejects >1 sample | Model can represent ordered samples without dropping them | Confirm whether parser scope remains single-sample or will expand |
| BCF | Contract 1.9 rejects BCF | Preserve/interpret BCF only under an explicit format contract | Confirm whether BCF remains deferred |
| Diagnostics | Finding has code/severity/scope/line/field/value/rule | Stable code, scope, source coordinates, severity and processing impact | Confirm error isolation semantics and versioned finding schema |
| Partial results | Contract permits retained malformed lines and accepted-with-warnings cases | Keep independent valid records/alleles processable with every issue visible | Confirm record-level and file-level cascade rules |
| Versioning | Parser contract ID/version and execution implementation/version exist | Adapter compatibility must be explicit | Confirm DTO schema version and compatibility policy |

## Non-negotiable boundaries for the handoff

1. The tech lead owns the parser and the Parser → Variant Model contract.
2. Variant Model consumes parser output; it does not add a second VCF/BCF parser or re-interpret source text independently.
3. The adapter may map parser-provided values and diagnostics into immutable domain values, but must not invent missing header/sample/INFO/FORMAT semantics.
4. Original ALT indexes and source POS remain stable. Normalization is a separate, reference-dependent derived operation.
5. The original source bytes are not currently guaranteed by the WES/WGS database path. The adapter must not claim byte-exact source recovery from retained line text.
6. DRAGEN-derived principles apply after the parser boundary: explicit reference identity, verified contig alias mapping, reference-backed parsimony/left alignment, safe per-ALT projection and no automatic MNP decomposition that loses compound/cis context.

## Questions for tech-lead sign-off

- Which exact DTO/schema is the adapter allowed to consume: `Inspection`/`RecordView`/`AlleleView`/ `Finding`, or a new versioned parser result contract?
- Can the parser expose raw header lines and typed INFO/FORMAT/FILTER/contig declarations without introducing a second parser?
- Can source records be referenced by stable persisted IDs, and what is the exact raw-byte/raw-text guarantee?
- What is the approved GT contract for ploidy, mixed separators, partial missing calls and phase set?
- Is the current single-sample VCF 4.2–4.5 boundary still the intended MVP, with multisample/BCF preservation handled separately?
- Which parser findings can be safely isolated at field/sample/allele/record scope, and which invalidate the entire artifact?

## Current status

**TIM-82 remains blocked pending tech-lead confirmation.** The current repository contract and DTOs have been inventoried, but they do not themselves constitute the required approved DTO/schema contract. No adapter is implemented and no parser contract is changed by this assessment.
