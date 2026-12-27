# A — Scientific problem analysis

The six questions come from [ARTICLE](https://app.notion.com/p/4413c57d09d180cb9857e769d87320bb), read in full through Notion MCP. Its discussion of Tan, GATK, VRS, SPDI and bcftools motivates the requirements below. S1 and S4–S6 in the [index](00-index.md) provide public scientific and specification context.

| Problem | Scientific issue | Required contract | Dependencies |
| --- | --- | --- | --- |
| P1 — Unambiguous representation | A sequence change in a repeat can be written at several positions. Anchors and contig aliases introduce further variation. | Define a reproducible representation on one identified sequence. Preserve the source and verify the resulting sequence. | P2 algorithm, P5 reference identity, P6 equivalence |
| P2 — Algorithm | Parsimony and left alignment solve a bounded class of representation ambiguity. They do not prove reference correctness, preserve genotype fields or solve arbitrary complex variants. | Validate REF first, normalize supported alleles deterministically, test idempotence and sequence conservation, return explicit unresolved outcomes. | P1, P3, P5 |
| P3 — Controlled decomposition | Splitting ALT changes the indexing of GT, AD and genotype likelihoods. Splitting an MNP can destroy a joint haplotype assertion. | Separate allele projection from biological decomposition. Retain the original record, phase and field cardinality. Permit only declared lossless operations or explicitly labeled projections. | P2, P4, P6 |
| P4 — Format-independent semantics | VCF anchors, SPDI edits and VRS locations encode related information differently. Text equality is format dependent. | Define an edit on a named sequence using an interval and replacement state. Keep source syntax and evidence outside the identity. | P1, P3, P5 |
| P5 — Reference context | Coordinates have meaning only on a particular sequence version. Assembly labels alone do not guarantee identical contig sequences. | Pin sequence identity and reference provenance. Validate REF. Compare different contexts only through validated correspondence. | P1, P2, P6 |
| P6 — Equivalence and biological identity | Equivalent local sequence outcomes can arise from different representations or events. A common normalized key does not establish a shared biological origin. | Report the level and evidence of equivalence, including unresolved cases. Keep cross-context mappings versioned and reversible where justified. | P2–P5 |

## Correctness obligations

P1 is partly implemented in the existing left-alignment workflow. Its scientific sufficiency is limited to the supported simple allele domain and verified references. The previous audit found gaps in resource loading, SQL trust boundaries and request hashing. Passing synthetic tests does not establish correctness for every repeat or complex haplotype.

For P2, the invariant is equality of the edited sequence on the same reference, with a deterministic minimal leftmost representation for the supported domain. For P3, a reconstructed source must retain its original ALT order, genotype and field meaning. For P4, an adapter must round-trip the edit without silently changing reference or coordinate convention. For P5, unresolved reference identity blocks canonical success. For P6, each equivalence assertion names its scope, comparison method and evidence.

Tan et al. formalize one VCF normalization convention. SPDI contextual alleles and VRS normalization address repeat ambiguity using different conventions. Their identifiers cannot be equated merely because all three systems use the word normalization.
