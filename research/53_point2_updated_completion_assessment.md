# 53. Point 2 updated completion assessment

Accessed 23 November 2026. Point 2 is the phenotype-rule layer. Point 3 would implement it. Point 3 is not started.

## Status counts

| Rule status | Previous | Updated | Genes |
|---|---|---|---|
| verified | 1 | 5 | CYP2C9, CYP2C19, SLCO1B1, NAT2, TPMT |
| partially_verified | 8 | 5 | CYP2D6, VKORC1, HLA-B, APOE, HFE |
| conflicting | 1 | 1 | DPYD |
| unresolved | 18 | 17 | NQO1, HLA-DRB1, FUT2, F2, F5, PCSK9, CYP1A2, MCM6/LCT, COMT, MTHFR, AHCY, CBS, CYP1A1, GSTP1, GSTM1, GSTT1, TP53 |
| not_applicable | 16 | 16 | SOD2, CAT, GPX1, IL6, TNF, NLRP3, CRP, MTHFD1, VDR, GC, LPL, ACTN3, FTO, PPARG, MTR, MTRR |

44 genes. HFE moved from unresolved to partially_verified because GeneReviews defines genotype-in-context classes and states that iron phenotype is not genotype alone. The other 16 not-applicable genes stayed not applicable: they are outside the CPIC guideline set used in this project, and this pass did not find a disease-classification calculus that should be turned into a metabolizer phenotype. That is a scoped finding, not a proof that no paper exists.

## What closed

CYP2C19 Table 1 is now read from the 2022 clopidogrel guideline and the 2020 PPI guideline. Rapid and ultrarapid are separate. Likely intermediate, likely poor, and indeterminate are defined by function combinations.

SLCO1B1’s six function categories and the *5/*15 problem are confirmed against the 2022 table. The local word “intermediate” is not that system.

NAT2’s four classes are confirmed, including the absence of normal and of ultra-slow.

TPMT’s five classes are confirmed, and they are separated from the NUDT15 decision.

CYP2C9 *2/*2 is confirmed as a settled version change to intermediate.

CYP2D6 score thresholds are confirmed as the settled 2019 consensus. *1/*41 is normal under both activity values that were read.

## What did not close

DPYD 0.75 is still an unpublished author conclusion. A secondary page says it was unpublished on 17 November 2026. No guideline PDF with 0.75 was found on 23 November 2026. The database value remains 0.5. DPWG still withholds a score for some compound genotypes.

CYP2D6 integer copy number, hybrid identity, and *83 remain open. The *41 value differs by source version and does not change the *1/*41 bin.

VKORC1 still has no metabolizer phenotype. CPIC uses an algorithm. DPWG uses percents. Both need CYP2C9.

HLA-B two-field carrier status is the clinical class. It is not one sequence. HLA-A*31:01 is still required for the combined carbamazepine table and is not a gene record.

APOE isoform assignment still needs phase. A drug-label phenotype was not read from the label.

The 17 unresolved genes still have no assignment formula that was retrieved. MTHFR now has an ACMG statement that the polymorphisms should not be used as a thrombophilia test. That is a negative recommendation, not a phenotype scale.

PharmVar’s interactive grid, most DPWG monographs, and FDA label PDFs were not retrieved as primary files this pass. The DPWG warfarin percents were read from a Medical Genetics Summaries reprint. The DPWG DPYD table was read from the journal page in the previous pass.

## What the current panel can calculate

From stored diplotype tokens, using the published rule rather than the local phenotype cell:

- CYP2C9: the stars in the genotype table, including *2/*2 as intermediate even though the cell says poor.
- CYP2C19: *1/*1, *1/*2, *1/*3, *2/*17, *2/*2, *2/*3, *3/*3. Not the combined *1/*17 and *17/*17 cell.
- CYP2D6: *1/*1, *1/*2, *2/*2, *1/*4, *1/*5, *2/*4, *4/*4, *4/*5, *5/*5, *3/*4, and *1/*41 as normal. Not xN.
- NAT2: *1/*1, *4/*4, *4/*5, *4/*6, *5/*5, *6/*6, *5/*6, if those names are the CPIC cores. Not *6A, *7B, or ultra-slow.
- TPMT: the diplotypes written in the table, as TPMT phenotypes only.
- DPYD: the written HGVS examples, at the published 0.5 value, and only as a CPIC score.
- HLA-B*15:02: carrier present or absent, at two-field resolution, with the assay limit.
- VKORC1: the rs9923231 genotype as an algorithm input, not a phenotype.
- APOE: only if the two rs genotypes are phased. They are not stored as a phased diplotype.
- HFE: C282Y homozygosity can be recognized from the rs. The clinical phenotype cannot.

## What needs more testing or another gene

CYP2D6 copy number and hybrids. SLCO1B1 phase and rs2306283. NAT2 c.803 before legacy names are used. DPYD, a list of sites tested. NUDT15 for any joint thiopurine call. ABCG2 for the statin combination. HLA-A for the carbamazepine combination. Iron studies for an HFE clinical class. A GSTM1 or GSTT1 assay with a control before a null call.

## Point 3

Point 2 is not ready to proceed to Point 3.

The rules for five genes are documented. Several stored phenotype cells contradict those rules. DPYD is unpublished on the point that would change a score. Copy number, phase, and partner genes are missing for the systems that need them. An implementation that read the local phenotype cells would repeat the *2/*2, *1/*41, xN, collapsed CYP2C19, SLCO1B1, and ultra-slow errors. An implementation that ignored those cells and scored only the tokens above would still have to refuse every missing-input case in document 52. That refusal logic is specified. It has not been built, and this task does not build it.

No production file, parser, or database was changed.
