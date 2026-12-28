# GENOMIQ variant normalization model

Design proposal, version 0.1. No source code, database design, migration, ingestion change or external annotation integration is authorized by this document.

## Status and evidence boundary

This is a **proposed model** for review. ARTICLE and IDEAS were retrieved in full through the configured Notion MCP in the requested workspace. The repository baseline was checked locally. Linear was not connected, so issue decisions and comments remain independently unverified. See [source reconciliation](C-integration-matrix.md) for the evidence boundary.

## Deliverables

| Document | Scope |
| --- | --- |
| [A — Scientific problems](A-scientific-problems.md) | Six questions, requirements and dependencies |
| [B — DRAGEN principles](B-dragen-principles.md) | Evidence and limits of each principle |
| [C — Integration](C-integration-matrix.md) | Scientific requirements mapped to existing capabilities and proposals |
| [D — Architecture](D-normalization-architecture.md) | Stages, contracts, gates and outcomes |
| [E — Semantics](E-canonical-semantics.md) | Formal representation and identity |
| [F — Algorithm](F-algorithm.md) | Deterministic procedure and pseudocode |
| [G — References and equivalence](G-reference-equivalence.md) | Reference context and comparison levels |
| [H — Decomposition](H-decomposition.md) | Genotype, annotations and provenance |
| [I — Conformance](I-conformance.md) | Synthetic fixtures and expected results |
| [J — Decisions](J-open-decisions.md) | Approval questions and evidence gaps |
| [K — Workspace context](K-workspace-context.md) | Notion workspace map and dependencies |
| [N — P5/P6 execution readiness](N-P5-P6-execution-readiness.md) | Handoff scope, implementation order, database gates, ingestion boundary and acceptance evidence |

## Evidence notation

**Brief** means the six problem statements in the supplied task. **Public** means a linked primary source, with the particular version named. **Local** means inspected repository behavior at commit 5626aea2fc6014b01bd66868bdae303fd0a398d7. **Proposal** means a new design choice awaiting approval. The previous [TIM-58 verification](../wes-wgs/TIM-58-post-audit-verification.md) contains executed test evidence and known failures. No new tests were run for this design.

## Primary sources

- S1 [Tan, Abecasis and Kang, Unified representation of genetic variants](https://academic.oup.com/bioinformatics/article/31/13/2202/196142) describes VCF normalization through parsimony and left alignment. ARTICLE discusses this work.
- S2 [Illumina DRAGEN 4.3 Small Variant Calling](https://help.dragen.illumina.com/dragen-v4.3/product-guide/dragen-v4.3/dragen-dna-pipeline/small-variant-calling) documents output representation and limitations.
- S3 [Illumina DRAGEN 4.3 Reference Support](https://help.dragen.illumina.com/dragen-v4.3/product-guide/dragen-v4.3/dragen-reference-support) describes supported reference resources.
- S4 [Holmes et al., SPDI data model](https://pmc.ncbi.nlm.nih.gov/articles/PMC7523648/) defines contextual and canonical aggregation.
- S5 [GA4GH VRS 2.0 normalization](https://vrs.ga4gh.org/en/2.0/conventions/normalization.html) and [computed identifiers](https://vrs.ga4gh.org/en/2.0/conventions/computed_identifiers.html) describe VRS rules. Pin the specification version for exchange.
- S6 [VCF 4.5 specification](https://samtools.github.io/hts-specs/VCFv4.5.pdf) defines allele indices and field cardinalities.
- S7 [bcftools norm documentation](https://samtools.github.io/bcftools/bcftools.html#norm) distinguishes splitting, atomization and reference-based normalization.
- S8 [GATK LeftAlignAndTrimVariants](https://gatk.broadinstitute.org/hc/en-us/articles/360036466152-LeftAlignAndTrimVariants) documents trimming, reference windows and optional multiallelic splitting.
- S9 [DRAGEN 4.2 Variant Normalization](https://support-docs.illumina.com/SW/dragen_v42/Content/SW/DRAGEN/VarNorm.htm) describes left alignment, parsimony and MNP decomposition.

Notion sources are [ARTICLE](https://app.notion.com/p/4413c57d09d180cb9857e769d87320bb) and [IDEAS](https://app.notion.com/p/43c3c57d09d1808798b8f144f8f52705). The latter is a proposal inspired by DRAGEN. Public vendor documentation establishes only the behaviors it explicitly describes.


## Current execution handoff

For the current repository baseline and the bounded P5/P6 implementation contract, see [N — P5/P6 execution readiness](N-P5-P6-execution-readiness.md). This handoff is scoped to persistence and ingestion integration of the existing GN-edit/1 core; it does not authorize or claim completion of haplotype-aware normalization, SPDI/VOCA, VRS Full Justification, or cross-assembly liftover.
