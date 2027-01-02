# Variant Model — source persistence and identity audit

**Scope:** TIM-81, read-only audit of existing GENOMIQ source persistence and identity boundaries.  
**Repository ref audited:** `feat/variant-model-source-domain` (PR #47 head `d0a5a8a1356a728efe644a0251b4f40ce727526e`).  
**No schema, parser, or persistence code is changed by this audit.**

## Executive result

GENOMIQ already has a durable relational representation of source records and ALT tokens, plus separate parser-execution and normalization histories. It does **not** currently have a complete durable source-artifact byte store or a full VCF header/sample-schema snapshot in the WES/WGS database.

The current source identity is therefore stronger than a filename but weaker than byte-recoverable source preservation: SHA-256 and byte size are persisted, while the original uploaded VCF/VCF.GZ bytes are explicitly not stored by the WES/WGS extraction path. This is also a contract/implementation discrepancy: TIM-53 v1.9 says the original bytes are retained and that the uploaded byte string is the stored object, while the current SQL schema and extraction implementation explicitly say the VCF bytes are not written to PostgreSQL.

This is the principal gap against the Variant Model decisions: exact source recovery must be backed by immutable original bytes (or an explicitly unavailable state), not inferred from normalized or parsed records.

## Existing components and their ownership

### 1. WES/WGS source identity and extraction

Relevant files:
- `src/wes_wgs_schema/sql/0001_wes_wgs_foundation.sql`
- `src/wes_wgs_schema/sql/0002_reference_validation_and_analysis_scope.sql`
- `src/wes_wgs_ingest/extract.py`
- `src/wes_wgs_ingest/parse.py`
- `src/wes_wgs_ingest/persist.py`

Observed model:

| Existing object | Current responsibility | Identity / lifecycle |
| --- | --- | --- |
| `wes_wgs.source_artifact` | SHA-256, byte size, VCF version, declared build, ingestion profile version | Immutable artifact metadata; digest is globally unique in this schema |
| `wes_wgs.analysis_source` | Links an analysis to a source artifact and original filename | Analysis-to-artifact association |
| `wes_wgs.source_extraction` | One extractor/profile attempt over an artifact | Running → sealed/failed; sealed extraction is reused for the same artifact/profile |
| `wes_wgs.source_record` | One data line, line number, retained text and split field text | Linked to artifact and extraction; unique by artifact and line number in the initial schema |
| `wes_wgs.source_allele` | One storable ALT token and its original one-based index | Child of source record; unique by record and ALT index |
| Parser execution / interpretation tables | Versioned parser outcomes and record/allele classifications | Analysis/execution scoped; not the source identity itself |
| Normalization links / observations | Derived normalized allele and observation relationships | Linked to source allele; must not replace source record |

The extraction code streams the file and writes source-record rows and ALT-token rows. The source rows do not store parser classifications; those are kept in parser-execution/interpretation records.

### 2. What is and is not preserved today

**Preserved in the current WES/WGS relational path:**
- source SHA-256 and uncompressed/compressed input byte size as measured from the uploaded file;
- VCF version and declared build when recognized by the current parser;
- data-record line numbers and retained line text;
- split source fields for parsed records;
- ordered ALT tokens and one-based ALT indexes;
- extraction profile and lifecycle;
- parser execution and derived normalization history.

**Not preserved by this path:**
- original uploaded file bytes (the SQL schema explicitly says they are not stored);
- original compressed VCF.GZ byte stream;
- complete raw header lines and their exact source spelling/order;
- durable typed header declarations for INFO, FORMAT, FILTER, ALT and contigs;
- a complete per-sample genotype/value model for arbitrary multisample VCFs.

The bounded line reader removes LF and an optional preceding CR when returning a line. Consequently, retained line text is not sufficient to reproduce the original byte stream, including exact line endings. The source header is read by the parser but is not written by the current extraction writer to `source_record`.

The current parser's `RecordView` is an ingestion/inspection result, not a complete durable source-level domain object. Its existing contract must remain owned by the tech lead; this audit does not define or alter the Parser → Variant Model contract.

### 3. Reference Core and canonical identity

Relevant files:
- `src/ref_core_schema/sql/0004_ingestion_staging.sql`
- `src/ref_core_schema/ingestion_domain.py`
- `src/ref_core_schema/ingestion_store.py`
- `src/ref_core_schema/identity.py`
- `src/ref_core_schema/identity_store.py`
- `src/genomic_domain`

Reference Core staging stores artifact metadata and structured JSON payloads for source records. It is a generic, rights-scoped ingestion/staging boundary; it is not the uploaded VCF byte store and should not become a duplicate copy of the WES/WGS source-record store.

The canonical `GenomicObject` registry and canonical representation identity describe typed genomic objects and versioned representations. They are distinct from source-artifact identity and source-record identity. A normalized representation can be linked to a source ALT, but cannot recreate the unique original VCF spelling, header, sample columns, compression stream or line endings.

## Findings

| ID | Severity | Finding | Consequence |
| --- | --- | --- | --- |
| SP-01 | P0 | No durable original-byte storage is implemented in the WES/WGS ingestion path. | Exact source recovery is not guaranteed even though SHA-256 and size are retained. |
| SP-02 | P0 | The complete raw VCF header and typed header schema are not persisted with the source artifact/extraction. | Header declarations, sample order and exact header reconstruction can be lost. |
| SP-03 | P1 | Data-record text is stored in PostgreSQL, but original line terminators and compressed bytes are not retained. | Retained line text is not byte-exact source preservation. |
| SP-04 | P1 | The current WES/WGS source model stores ALT tokens but not a general typed INFO/FORMAT/per-sample model. | Variant Model must add typed interpretation without duplicating source-record identity or claiming current parser support it does not have. |
| SP-05 | P1 | There is no artifact primary/archive/deleted lifecycle, storage locator, verification-on-read/move, retention policy or project quota in the inspected source schema. | The agreed hybrid storage policy is not yet implementable or auditable. |
| SP-06 | P1 | Artifact digest identity and project/analysis association are separate concepts; source artifact uniqueness is global within the WES/WGS schema. | Deduplication must not be confused with ownership, authorization or project retention. |
| SP-07 | P0 | TIM-53 v1.9 normatively says original uploaded bytes are retained, but the current WES/WGS SQL and extraction implementation explicitly do not store them. | The implementation does not currently satisfy the binding source-retention contract; exact recovery and auditability are not guaranteed. |

## Recommended boundary (decision proposal for TIM-83)

1. **Artifact identity:** retain one immutable content identity (SHA-256, exact byte size, media/format, compression and import metadata). A filename is metadata, never identity.
2. **Artifact bytes:** introduce a separately owned immutable blob-storage abstraction with explicit states such as PRIMARY, ARCHIVED, UNAVAILABLE and integrity-verification status. Store a durable locator and storage tier, not the file bytes inside ordinary domain rows.
3. **Hybrid retention:** keep small originals in primary storage within project quota; permit large originals to move to cheaper archive/object storage; deletion only under an explicit retention/quota/user policy. Keep digest and audit history after archival or deletion. Never claim byte recovery when the blob is unavailable.
4. **Header and source records:** persist a versioned immutable header snapshot (raw header lines, fixed columns, sample order and declarations) and keep source-record identity separate from parser/interpretation executions. Do not silently rewrite retained source data.
5. **No duplicate stores:** reconcile the existing WES/WGS source record/ALT tables with Variant Model persistence before adding tables. Reference Core staging remains a separate bounded context.
6. **Derived representations:** normalization and canonical genomic representations remain versioned derived data linked to source ALT identity and provenance. They never overwrite source POS/REF/ALT or serve as a substitute for original bytes.
7. **Diagnostics:** keep file/header/record/allele/sample/field issues separately scoped. A partial result is acceptable only when independent data can safely proceed and every issue is reported.

## DRAGEN-derived engineering principles applied

The public DRAGEN material reviewed in `docs/normalization-model/B-dragen-principles.md` supports these GENOMIQ requirements (without claiming knowledge of proprietary internals):
- pin and verify an explicit reference sequence; a build label alone does not prove sequence equality;
- resolve contig aliases only through an explicit registered reference manifest;
- use parsimony and left alignment only when reference-backed equivalence is proven;
- preserve original multiallelic ALT indexes and field cardinalities before creating per-ALT projections;
- do not automatically decompose MNPs where doing so could discard compound/cis context;
- keep explicit diagnostics when a reference or local context is insufficient.

These are transformation and quality-control requirements. They do not justify rewriting or discarding source data.

## Acceptance evidence for TIM-81

- [x] Existing source artifact, source record, source allele and extraction identities mapped.
- [x] Parser execution, canonical GenomicObject and normalization ownership boundaries mapped.
- [x] Exact source-byte and header preservation gaps identified.
- [x] Hybrid storage-policy gap identified without inventing storage quotas or thresholds.
- [x] No parser contract, parser code, schema or persistence code changed.
- [ ] Tech lead confirms parser output boundary separately under TIM-82.
- [ ] Domain-to-storage ADR and migration mapping are approved under TIM-83 before persistence changes.

**Conclusion:** TIM-81 can close as a read-only audit once this report is reviewed. The immediate implementation blocker is not a new Variant Model table: it is an explicit, agreed source-artifact byte-retention/storage boundary and a durable header snapshot that do not duplicate the existing source-record/ALT store. The TIM-53 contract/implementation discrepancy must be resolved explicitly; do not silently weaken the contract to match current storage.
