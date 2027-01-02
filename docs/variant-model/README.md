# GENOMIQ Variant Model

## Purpose and boundary

The Variant Model is the typed, immutable representation of **parsed source VCF data**. It sits between the file parser and downstream normalization/analysis.

It is deliberately separate from:
- the parser, which owns file decoding, streaming, syntax parsing and parser diagnostics;
- the canonical `GenomicObject` registry, which models biological/genomic entities and versioned representations;
- the Normalization Engine, which creates reference-dependent derived representations;
- the source-artifact storage boundary. The current WES/WGS path stores artifact metadata and source-record text, but does not yet provide byte-exact original-file storage; see `source-persistence-audit.md`.

The initial implementation is parser-independent. It defines domain values and invariants only. No new parser and no Parser → Variant Model adapter are introduced until the tech lead's parser output contract is confirmed.

## Source model objects

| Type | Responsibility |
|---|---|
| `SourceArtifact` | Immutable artifact identity metadata: SHA-256, size, format and import metadata. It is not a byte store; exact recovery requires the separately implemented artifact-storage service. |
| `VCFHeader` | Raw header lines in source order, fixed columns, sample order and typed header declarations. |
| `HeaderFieldDefinition` | One INFO/FORMAT/FILTER/ALT/contig declaration, retaining the original declaration line and Number/Type tokens. |
| `SourceVariantRecord` | One source record, raw line/fields, original POS, ordered ALT tokens, typed INFO/FORMAT/sample projection and diagnostics. |
| `VariantAllele` | One ALT projection linked to the parent record, retaining its original one-based ALT index. |
| `GenotypeCall` | One sample's GT, original allele indexes, ploidy, exact phase separators and phase-set value. |
| `VCFFieldValue` | Raw field token plus typed value and explicit interpretation state. |
| `Diagnostic` | Stable code, severity, scope, source location and processing impact. |

## Critical invariants

1. If retained, the source artifact's original bytes are authoritative. The typed model is an interpretation, never a replacement. Current WES/WGS persistence does not yet guarantee that byte retention.
2. Exact original-file recovery is possible only when the original bytes are retained and their SHA-256 is verified. Current WES/WGS persistence stores the digest but not the uploaded bytes. Re-serializing typed objects or retained line text is not byte-exact recovery.
3. VCF POS remains one-based in the source model. Internal intervals use zero-based half-open coordinates in the appropriate downstream model and require explicit adapters.
4. ALT indexes are one-based and stable. Splitting a multiallelic record must not renumber genotype indexes or detach them from the original ALT list.
5. GT preserves raw spelling, ploidy, missing alleles and each phase separator. Partial missing calls are not converted to reference calls.
6. INFO/FORMAT values retain raw tokens and their declared Number/Type context. Number=G cardinality depends on allele count and ploidy.
7. Numeric zero is a present value (`PRESENT` with typed value `0`), not missingness.
8. Unknown fields remain preserved and uninterpreted. No guessed schema or fabricated value is introduced.
9. Header/record mismatches produce diagnostics. The model never silently repairs header or record values.
10. Errors are scoped to file/header/record/allele/sample/field. Safe independent data may proceed, but every issue remains visible.
13. A VCF header with a FORMAT column must contain at least one sample; sample identifiers must be non-empty and unique.
14. A source record must retain at least the eight fixed VCF columns. A record line is not treated as an original-file byte store.
15. A PRESENT field value must retain its raw token; non-present states cannot carry a typed value.
16. Empty or non-text GT tokens are invalid domain values; missing GT is represented explicitly as null, not an empty string.
11. The canonical GenomicObject and normalized representation are linked as derived objects. They do not overwrite the source record.
12. The model does not claim that a representable object is supported by normalization or annotation.

## Cardinality

For a record with N ALT alleles:
- Number=A expects N values.
- Number=R expects N+1 values (REF plus each ALT).
- Number=G expects the number of possible genotypes for the sample's ploidy: `choose(N + ploidy, ploidy)`.
- A fixed integer expects that exact number.
- Number=. has variable cardinality.
- VCF 4.5 Number=LA/LR/LG/P/M tokens are recognized but preserved-uninterpreted in this domain slice. Their cardinality is not guessed: LA/LR/LG require local-allele semantics, P depends on GT allele values, and M requires base-modification-specific structure. Version-aware parser/validation owns whether these tokens are permitted by the declared VCF version.
- Values requiring VCF 4.5 base-modification interpretation retain their raw token with an explicit unsupported/uninterpreted state; they are not coerced into a generic typed string.

The source model records the declaration and observed value count. The parser/adapter supplies the parsed value and diagnostics. It must not silently truncate, pad or redistribute values during ALT projection.

## Implementation status

- [x] Initial immutable source-domain primitives.
- [x] Header and artifact identity values.
- [x] Genotype and original ALT-index preservation.
- [x] Explicit value states and structured diagnostics.
- [x] Header/record binding diagnostics.
- [x] Tightened structural invariants for sample/header shape, source record minimum columns, field raw-token presence and GT representation.
- [x] Validate the new invariants on the latest PR head in CI (commit `71dfc04442b9b710d3017c6e57e68b9b43468769`; CI run [#53321863310](https://github.com/surok111/GENOMIQ/actions/runs/53321863310) passed).
- [ ] Review and align the Parser → Variant Model contract with the tech lead.
- [ ] Add the adapter for the agreed parser output.
- [ ] Implement/confirm a byte-retention artifact store and persistence mapping after the existing WES/WGS and Reference Core schemas are reconciled.
- [ ] Add round-trip integration and real-file/adversarial validation.

## Current implementation limitation

The first slice is a pure domain layer. It does not read VCF/BCF files, does not persist records, does not reconstruct original bytes, and does not normalize or annotate. Those responsibilities remain with their existing owning components.

Both `raw_line` and `raw_fields` are retained, but this slice does not verify that `raw_fields` is a lossless split of `raw_line`. That consistency validation is deliberately deferred to the later VCF Analysis Engine validation stage. Downstream consumers must not treat the two representations as cross-validated merely because a `SourceVariantRecord` exists.

## Latest invariant validation

The subsequent invariant hardening on code head `07ca06a8a8f005b199529101b2ff1397eb29f27c` is CI-verified. Run [#53322528448](https://github.com/surok111/GENOMIQ/actions/runs/53322528448) passed; dependency checks, application imports, Repository tests and Gateway tests all succeeded.
