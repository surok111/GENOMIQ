# H — Controlled decomposition and preservation

## Three operations

**Projection** creates a view for each original ALT index. It does not assert an independent genotype or change the source record. **Normalization** changes the representation of one precise edit while preserving its sequence outcome. **Atomization** divides a compound edit into multiple edits. The initial profile permits projection and normalization for supported alleles. It forbids automatic atomization of MNPs, delins or overlapping variants.

Retain the complete source record, ordered ALT list, header definitions, sample fields, phase separators, phase-set identifiers, annotations and original values. Each derived view cites its parent, original ALT index, operation and version. Multiple derived edits may share one source. Never discard an unsupported sibling or silently replace it with reference.

## Genotype mapping

For a selected ALT k, map original allele 0 to 0 and k to 1. Other ALT indices are **other alleles**. In a projected biallelic display they may become missing only under an explicitly lossy policy, with the original index map retained. Mapping them to 0 would assert a reference allele that was not observed. Preserve ploidy, ordering, phase and missing slots.

For source REF=A, ALT=C,G and GT=1|2, the C view has GT=1|. and the G view has GT=.|1 under the missing-other display policy. Both retain original GT=1|2 and phase-set evidence. These displays are not complete independent diploid calls. An unphased 1/2 remains unphased. No phase is inferred from separate records.

If a target requires a fully specified genotype, refuse export unless the original genotype is representable without loss. Sites-only input has no genotype. Partial calls, haploid and polyploid calls preserve their original ploidy and missingness. Their sequence edits may be normalized independently when reference gates pass.

## Field cardinality

| VCF declaration | Projection rule | Failure condition |
| --- | --- | --- |
| Number=A | Select the value for original ALT k | Wrong length or unknown semantics |
| Number=R | Select REF and ALT k entries, retaining original vector | Dropped other-ALT counts must remain recoverable |
| Number=G | Interpret using allele count, ploidy and VCF genotype ordering | Unknown ploidy or unavailable lossless mapping |
| Number=1 or fixed count | Copy only if the field is documented as record or sample scoped | Ambiguous scope |
| Number=. or absent declaration | Preserve raw value and mark unprojected | No safe automatic remapping |

For AD=[10,4,6] the C view may display [10,4] and the G view [10,6]. Neither sum equals original total depth. Do not add the other ALT depth to REF. Preserve DP as the original sample field with its original scope. Do not synthesize a new depth or allele fraction without an explicit method.

For diploid three-allele likelihoods, the VCF order is 00, 01, 11, 02, 12, 22. Selecting the 00,01,11 entries for ALT 1 discards likelihoods involving ALT 2. Such a subset is conditional and is not the original likelihood distribution. Default to keeping Number=G unprojected. An optional derived view must specify whether it conditions or marginalizes, the probability model, scaling and normalization, and must not reuse original GQ as a new quality estimate. For other ploidies use the specification's ordering, not a diploid shortcut.

## Safe handling

Project only when ALT indexing is unambiguous. Normalize each supported precise allele against its own reference context. Preserve overlapping edits and phase relationships. MNP atomization requires an explicit use case and a compound parent that retains the joint assertion. If phase is unknown, do not claim cis or trans. Symbolic alleles, breakends, spanning deletions, gVCF blocks and ambiguous overlaps require specialized handling. Keep their source representation and reasons.

Allele-specific annotations must remain attached to the original allele and reference context. Recalculate or validate annotations after coordinate changes. A record-level value must not be copied as an allele-specific assertion. Unknown annotations remain raw.
