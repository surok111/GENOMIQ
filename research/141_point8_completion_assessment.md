# 141. Point 8 completion assessment

Accessed 23 November 2026. Point 8 is the clinical use-case coverage and knowledge-readiness audit. It evaluates workflows. It does not count a gene as a supported use case, and it does not add a recommendation.

## What was used

Tasks 28–88: allele definitions, phenotype rules, assay requirements, co-gene conditions, evidence classes, permitted uses, and the dependency graph. Tasks 89–109: the VCF contract, the WES/WGS capability matrix, filtering, HPO, inheritance, prioritization, the review draft, and the knowledge-representation boundary. Documents numbered 110–130 were not in `research/`. Their absence is recorded. It is not filled with a second review of the same sources.

The live system remains a genotype-string matcher. Document 109. The assay fields in document 62 are not inputs. The rule shell in document 105 is not built.

## Counts

| Item | n |
|---|---|
| Use cases | 32 |
| Pharmacogenomic | 22, UC-PGX-01 through UC-PGX-22 |
| WES/WGS and diagnostic | 10, UC-DX-01 through UC-DX-10 |
| `supported_for_limited_reporting` | 0 |
| `supported_for_guideline_based_interpretation` | 0 |
| `partially_supported` | 10 |
| `blocked_by_missing_input` | 5 |
| `blocked_by_missing_evidence` | 3 |
| `blocked_by_missing_knowledge` | 3 |
| `blocked_by_missing_assay_capability` as the primary status | 0. Assay gaps are recorded inside partial use cases and as shared gap SH-01 |
| `informational_only` as the primary status | 0. Informational outputs are cells in document 135 |
| `not_in_scope` | 11 |

The ten partial use cases are UC-PGX-01, UC-PGX-03, UC-PGX-05, UC-PGX-06, UC-PGX-07, UC-PGX-08, UC-PGX-12, UC-PGX-13, UC-PGX-18, and UC-PGX-21. Each has a permitted or conditional slice in document 135 and a blocked companion output. The slice is not a live checked report.

The five input blocks are warfarin covariates, NUDT15, and the SLCO1B1 diplotype in three statin use cases. The three evidence blocks are tamoxifen and metoprolol, the amyloid-antibody label, and grouped PPI doses. The three knowledge blocks are NAT2 cores, HLA-B*57:01, and HLA-B*58:01. The eleven out-of-scope rows are MTHFR thrombophilia testing and the ten diagnostic workflows.

## Blocked outputs, in brief

A complete guideline interpretation is blocked for every pharmacogenomic use case. The common reasons are an unstored assay envelope, an unbuilt rule check, and at least one case-specific gap in document 137. Diagnostic conclusions are blocked because the domain is not in scope and because the pins and the reader in document 99 do not exist. Regulatory text is blocked because the labels were not opened. Candidate ranking is specified as an inspection order and was not run. It is not a diagnosis.

## Reusable components

The assay failure states, the provenance shape, the CYP2C9 score, the CYP2C19 bins, the CYP2D6 score, and the HLA-B*15:02 carrier name can each serve more than one pharmacogenomic use case. The drug action on top of each of those is specific. Document 139. The only pieces that a future diagnostic review can share are identity, versioned sequences, assay capability, evidence links, and an empty-capable rule shell. HPO, inheritance, and diagnostic result classes stay in the diagnostic extension.

## Domain-specific requirements

Pharmacogenomics requires star or HLA identity, activity values, drug identity, and the joint conditions CG-02 through CG-07. Diagnostic review requires a scope decision, a VCF contract, pinned frequency and phenotype sources, per-disease validity, and a human result class. A warfarin row does not satisfy a cardiovascular Mendelian review. A DPYD score does not satisfy hereditary-cancer predisposition review. A *15:02 result does not satisfy abacavir or allopurinol.

## Highest-priority gaps

Shared: SH-01 assay envelope, SH-02 rule runner, SH-03 version binding on the report, SH-04 unopened labels. Case-specific, in the order they unblock Tier 1 and then Tier 2: the collapsed CYP2C19 classes and the bleeding sentence, the stale CYP2C9 *2/*2 label, CYP2D6 copy number and xN, the DPYD tested-site list, HLA resolution for any negative, NUDT15, the SLCO1B1 diplotype, HLA-A, and warfarin covariates. Diagnostic pins stay behind the unmade scope decision.

## Initial laboratory-facing capabilities

Document 138 Tier 1, and only as checked outputs after SH-01 and SH-02: TPMT name, CYP2D6 class for computable integer diplotypes, CYP2C19 normal/intermediate/poor for computable tokens, CYP2C9 class where the local token agrees with the 2020 map, DPYD class for computable patterns, five APOE isoforms, the *15:02-positive avoidance quotation with resolution attached, and an F2 descriptive genotype. Doses, PPI text, statin function from 521, and every diagnostic conclusion stay out of that first slice.

## Pilot measurements

Document 140 lists seven measurements: withheld thiopurine doses when NUDT15 is absent, token-level phenotype concordance including refusals, HLA negatives that carry an allele menu, SLCO1B1 results that stay bases, reviewer time against a baseline, inconclusive wording of empty diagnostic lists if that domain is ever piloted, and regeneration under a changed workbook date. None of these was measured. No patient file was read.

## Production integrity

This task created only these research documents:

- `research/131_clinical_use_case_catalogue.md`
- `research/132_pharmacogenomic_use_case_matrix.md`
- `research/133_wes_wgs_use_case_matrix.md`
- `research/134_use_case_dependency_specifications.md`
- `research/135_output_capability_matrix.md`
- `research/136_laboratory_method_compatibility.md`
- `research/137_cross_use_case_gap_register.md`
- `research/138_use_case_prioritization.md`
- `research/139_shared_vs_domain_specific_capabilities.md`
- `research/140_laboratory_value_assessment.md`
- `research/141_point8_completion_assessment.md`

No production source, parser, database, knowledge-base file, phenotype assignment, or clinical recommendation was changed. No rule was generated. No AI or LLM runtime was added. No market-demand figure was invented.
