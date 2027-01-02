# ADR — Variant Model ownership and persistence

**Status:** Proposed; not approved. **Work item:** TIM-83. **Parser boundary:** unchanged; the Parser → Variant Model contract remains owned by the tech lead. No parser, schema, or persistence code is changed by this ADR.

Related: [Variant Model domain](README.md), [source persistence audit](source-persistence-audit.md), [parser contract gap assessment](parser-contract-gap-assessment.md), [TIM-53 contract](../wes-wgs/TIM-53-vcf-input-contract.md).

## 1. Context

GENOMIQ needs a loss-aware immutable representation of parsed VCF data before reference-dependent normalization and annotation. Existing WES/WGS tables already own source artifact, source record, source ALT, extraction and normalization identities. Reference Core separately owns external-source staging and canonical genomic object/representation identity. Creating parallel source-record or canonical-object tables would duplicate identity and lifecycle.

The audit found a P0 discrepancy: TIM-53 v1.9 says the uploaded byte string is retained as the stored object, while current WES/WGS SQL and extraction persist digest/size and source-record text but not uploaded bytes. Complete raw VCF headers are not durably stored either. This ADR does not silently redefine the binding contract to match implementation.

## 2. Decisions

1. **Single source identity owner.** WES/WGS `source_artifact`, `source_record` and `source_allele` remain authoritative for user-imported WES/WGS VCF sources. Variant Model is an immutable typed domain projection, not a second source store.
2. **Bytes separate from metadata.** `source_artifact` remains content identity metadata (SHA-256, exact byte size and import attributes). Original bytes belong in a dedicated immutable artifact-blob service with primary/archive tiers, durable locator and lifecycle metadata. This service is not implemented yet.
3. **Header at artifact/extraction scope.** Persist one immutable, versioned header snapshot per artifact/extraction-contract context, including raw header lines, columns, sample order and declarations. Do not copy it into every record. This is a persistence gap; exact schema follows parser and storage review.
4. **Reuse record/ALT identity.** `source_record` owns source record identity; `source_allele` owns original ALT identity/index. Do not add parallel `variant_record` or `variant_allele` tables.
5. **Interpretations are versioned.** Parser execution, typed projections and diagnostics are associated with source extraction and parser implementation/contract version. They never rewrite original bytes, retained line, POS, REF, ALT order or sample order.
6. **Canonical identity stays downstream.** `ref_core.genomic_object`, `object_representation` and `canonical_identity` own canonical biological/genomic object identity. A source ALT may link to a canonical object/representation through provenance; canonical identity is not source identity.
7. **Normalization stays derived.** Existing normalized variant and normalization-link owners remain authoritative. Normalized alleles never replace source ALTs and cannot reconstruct original VCF spelling, header, samples or compression bytes.
8. **No parser duplication.** Variant Model consumes a versioned parser output contract. It does not decode VCF/BCF or independently retokenize/revalidate. No adapter before tech-lead sign-off.
9. **Text VCF MVP.** Retain TIM-53 v1.9 analysis scope: VCF 4.2–4.5, text or gzip text, one sample or sites-only. BCF and multisample analysis are not silently added. Preservation-only support does not imply interpretability.
10. **No clinical interpretation.** This is data representation and quality processing only.

## 3. Domain-to-storage mapping

| Domain concept | Existing owner | Decision / gap |
|---|---|---|
| SourceArtifact identity | `wes_wgs.source_artifact` | Reuse. Digest identifies content, not project access or retention. Add blob locator/tier/lifecycle metadata only with approved storage design. |
| Project/analysis association | `wes_wgs.analysis_source` | Reuse. Keep ownership, authorization and retention distinct from content deduplication. |
| Original bytes | No current durable WES/WGS owner | New immutable blob-store service. Verify SHA-256 on ingest, archive/move and read. P0 implementation gap; no exact recovery claim until done. |
| VCFHeader | No complete current WES/WGS persistence | New single immutable snapshot per artifact/extraction contract; raw lines, columns, sample order, typed declarations. Must bind to exact artifact and parser/header contract. |
| Extraction | `wes_wgs.source_extraction`, `extraction_profile` | Reuse lifecycle and versioned profile. Bind header snapshot to extraction. |
| SourceVariantRecord | `wes_wgs.source_record` | Reuse identity. Retained text is not byte-exact file storage. No duplicate record table. |
| VariantAllele | `wes_wgs.source_allele` | Reuse identity and original 1-based ALT index. Preserve malformed tokens in source evidence even if no usable allele row exists. |
| SampleCall / GenotypeCall | Existing parser execution/interpretation plus raw FORMAT/sample text | Typed calls are versioned parser outputs keyed by source record, parser execution and sample identity. Current MVP is single sample/sites-only; do not invent multisample semantics. |
| VCFFieldValue | Raw INFO/FORMAT text in source record; no complete typed field store identified | Raw token is source evidence; typed value is interpretation bound to header declaration/parser version. Add typed projection storage only when query needs justify it. Unknown fields remain preserved. |
| ReferenceContext | `wes_wgs.reference_sequence`, `reference_contig`, `reference_contig_alias`; canonical representation context | Reuse pinned reference manifest/digests. Alias resolution only through manifest; build label alone does not prove sequence identity. |
| Diagnostic | Parser findings / execution and evaluation findings | Preserve parser findings per execution. Model validation findings have explicit origin/version. Do not replace parser codes or invent parser scope. |
| Normalized representation | `wes_wgs.normalized_variant`, `normalization_link`; appropriate Reference Core typed representation | Reuse existing owners; preserve source-to-derived provenance, reference and method version. |
| Canonical GenomicObject | `ref_core.genomic_object`, `object_representation`, `canonical_identity` | Reuse only for canonical genomic identity. Source artifact/record are not genomic objects. |
| External knowledge staging | `ref_core.ingestion_run`, `staged_artifact`, `staged_source_record` | Keep for rights-scoped external ingestion. Do not repurpose as user VCF storage or duplicate WES/WGS records. |

### Identity hierarchy

- Artifact content: SHA-256 of exact uploaded bytes and byte size.
- Import association: project/analysis relationship and authorization/retention scope.
- Source record: retained record within artifact/extraction; line number is provenance, not biological identity.
- Source ALT: original ALT token within a source record, with stable original 1-based index.
- Parser interpretation: one execution under parser implementation, version, contract and configuration.
- Canonical genomic identity: typed biological/genomic representation under a versioned canonicalization profile.
- Normalized representation: reference-dependent derived allele under a reference and normalization method/version.

These identities are not interchangeable. Digest deduplication must not collapse project associations or retention rights.

## 4. Immutable source and raw/typed invariants

- Retained original bytes are authoritative and immutable; verify SHA-256 on ingest and every storage transition/read.
- Never rewrite source line or field tokens to make them parseable.
- Preserve original POS token; validated integer POS is a separate interpretation. Source VCF POS is 1-based; conversion to internal 0-based half-open intervals is explicit.
- Preserve ALT order/index. GT indexes always refer to the original ALT list.
- Keep raw INFO/FORMAT tokens alongside typed values and declared Number/Type context. Unknown fields remain preserved and uninterpreted, never guessed or silently dropped as junk.
- Keep zero, missing, unknown, not-reported, unsupported, ambiguous and error states distinct. Zero is a present value.
- Duplicate/conflicting header declarations are diagnosed; no arbitrary declaration is selected.
- Typed values are projections, not replacements. Never silently truncate, pad, repair or normalize source values.

## 5. Multiallelic, genotype and cardinality

A source record remains the parent; each ALT projection links to it with its original 1-based index. Failure of one ALT does not invalidate independent siblings. Record-wide structural failure blocks dependent projections.

GT preserves raw spelling, allele indexes, ploidy, each phase separator, partial missingness and phase set where supplied. Missing alleles are not rewritten as reference. INFO/FORMAT Number=A, R, G and fixed cardinality use original ALT count and, for Number=G, sample ploidy. Number=. is variable. Mismatches produce field/sample diagnostics; no silent truncation or padding. Do not decompose MNPs if compound/cis context may be lost. SV, BND, symbolic ALT, spanning deletion and gVCF remain explicitly classified/preserved even if downstream unsupported.

## 6. Error isolation

Diagnostics are scoped to file, header, record, allele, sample and field. Every problem is user-visible with stable code, severity, location, processing impact and corrective action where applicable.

- Isolated field errors may coexist with safe fields/records.
- Invalid ALT may block that ALT, not a valid sibling.
- Record structural failure blocks that record.
- File-level failure blocks downstream work only for cascading/unsafe conditions.
- Partial result must include warning state, counts by status/severity and linked diagnostics.
- Unreadable or invalid data is never silently treated as valid or silently dropped.

Exact parser finding scope and cascade semantics remain subject to tech-lead sign-off; this ADR does not define the parser interface.

## 7. DRAGEN-derived reference principles

These are principles inspired by public DRAGEN behavior and GENOMIQ's existing reference design, not claims about proprietary internals:

1. Pin explicit reference sequence manifest and verify sequence/contig identity; build label alone is insufficient.
2. Resolve contig aliases only through selected manifest; unknown/ambiguous aliases remain unresolved and diagnosed.
3. Apply parsimony and left alignment only when reference-backed equivalence is established; preserve source coordinates/alleles.
4. Preserve multiallelic source context and cardinality before per-ALT projection.
5. Do not automatically decompose MNPs if compound/cis context could be erased.
6. Treat normalization, decomposition, representation conversion and annotation as versioned derived operations with provenance.
7. Unsupported SV/BND/gVCF/repeat/haplotype forms are never forced into SNV/indel shape.

## 8. Storage, streaming and resource policy

Stream input; do not load an entire VCF into memory. Enforce bounded line/header/record/field/sample/token/diagnostic counts and decompression expansion before large allocations. Use bounded buffers and batch DB writes. Indexes are derived artifacts tied to exact file digest. Bound parallelism by CPU, memory and database capacity; avoid unbounded queues and long-lived HTSlib proxy objects.

Small originals may stay in primary storage within project quota; large originals may move to cheaper archive/object storage. Deletion only under explicit retention/quota policy or user action. Keep digest and lifecycle audit history after archive/deletion. **Numeric thresholds are not fixed here**: they require representative real-file benchmarks and deployment budgets. Production enablement requires versioned hard limits and user-facing quota behavior; arbitrary values are not invented.

## 9. Alternatives rejected

- One wide table for source and typed data: couples immutable identity to parser-versioned interpretations.
- New parallel source-record/ALT tables: duplicates existing WES/WGS identity.
- Reuse Reference Core staging as VCF store: wrong bounded context and lifecycle.
- Reconstruct source from typed/normalized data: non-unique; headers, ordering, missing tokens and compression are lost.
- Re-parse independently in Variant Model: duplicates parser and creates divergent validation.
- Store only canonical objects: loses source formatting, samples, GT and VCF evidence.

## 10. Consequences and sequencing

Benefits: single identity owner, versioned interpretations, reusable canonical identity, explicit partial processing and storage-tier independence. Costs: blob storage and header snapshot are missing; typed sample/field persistence requires approved DTO; migrations must not fabricate missing original bytes; quotas require benchmarking.

Sequence: (1) resolve TIM-53 byte-retention discrepancy and approve blob owner/lifecycle; (2) tech lead confirms parser DTO/diagnostics (TIM-82); (3) approve ADR/mapping (TIM-83); (4) complete domain invariants (TIM-84); (5) implement adapter (TIM-85); (6) add only proven missing persistence, reusing source identities (TIM-86); (7) integrate per-ALT normalization (TIM-87); (8) real/adversarial/resource validation (TIM-88).

## 11. Out of scope

Parser changes; BCF codec; automatic liftover/build guessing; clinical interpretation; forced MNP decomposition; unsupported SV/BND/gVCF interpretation; unbounded PostgreSQL payload duplication; arbitrary numeric quotas without benchmarks; production migration before review and backfill plan.

## 12. Approval checklist

- [x] Existing source artifact/record/ALT and canonical identity owners mapped.
- [x] No duplicate source-record/ALT or GenomicObject tables proposed.
- [x] Exact byte/header gaps recorded.
- [x] Raw/typed, multiallelic, genotype, cardinality, diagnostic and provenance invariants captured.
- [x] DRAGEN-derived reference/normalization principles captured.
- [x] Text VCF MVP retained; BCF not silently included.
- [ ] Tech lead confirms parser DTO, header/sample/field and diagnostic guarantees (TIM-82).
- [ ] Architecture review approves blob-store owner/lifecycle and project retention rules.
- [ ] Architecture review approves header snapshot schema and source-to-derived association keys.
- [ ] Resource/quota limits backed by benchmark and deployment budgets.
- [ ] ADR formally approved before persistence migration.

**Conclusion:** concrete ADR proposal and domain-to-storage mapping for review. TIM-83 is not complete until approval gates are met. No schema migration, parser change or persistence implementation is included.