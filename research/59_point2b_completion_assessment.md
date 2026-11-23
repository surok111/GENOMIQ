# 59. Point 2B completion assessment

Accessed 23 November 2026. Point 2 is the phenotype-rule layer. Point 2B asks whether the stored records can carry those rules. Point 3 would implement a calculator. It is not started.

## What was audited

44 genes, 12 source files, 12 parser groups. Numbered sections in those files: 163, plus the unnumbered genotype-table blocks. The historical count of 176 sections was not reproduced as a separate object.

203 phenotype-class records are in the readiness matrix. They are the genotype, diplotype, isoform, and function rows, split where one cell mixed tokens that the rule treats differently. 567 literature-association rows were located and left as non-phenotype citations.

## Readiness counts

| Outcome | Records |
|---|---|
| computable | 41 |
| conditionally_computable | 15 |
| insufficient_data | 12 |
| conflicting_evidence | 2 |
| incorrect_local_classification | 11 |
| unsupported_local_classification | 116 |
| not_applicable | 6 |
| Total | 203 |

## Incorrect local classifications

- CYP2C9 `*2/*2` stored as poor. Score 1 is intermediate under the 2020 CPIC rule. `*2/*3` and `*3/*3` in the same cell are poor and match.
- CYP2C19 `*1/*17` and `*17/*17` share one rapid/ultrarapid label. The 2022 table makes the first rapid and the second ultrarapid. The bleeding-risk sentence on that row does not match the 2022 implication cell.
- CYP2D6 `*1/*41` stored as intermediate. It is normal whether `*41` is 0.5 or 0.25.
- CYP2D6 `*1/*1xN` and `*1/*2xN` stored as ultrarapid. No integer copy number is present.
- SLCO1B1 521 TT, TC, and CC stored as normal, intermediate, and poor function. Intermediate is not a CPIC term, and 521 is not a diplotype.
- HFE C282Y heterozygote stored as no risk.
- APOE recommendation that calls ε2 the C allele of rs7412. The isoform table itself matches the two-site rule for the five genotypes it lists.

## Unsupported local classifications

116 rows. They include every activity, percent, secretor, warrior, and disease-risk label on genes that have no retrieved assignment table, the NAT2 ultra-slow row, the HFE clinical-risk grades other than the heterozygote “no risk” line, the CYP1A1 activity rows, and the TP53 Pro72Arg rows. CYP1A2 also contradicts itself: the bullet calls AC slow and the table calls AC intermediate. MTHFD1 contradicts itself: the genotype rows say more methotrexate toxicity and a pharmacogenomics row says protection.

## Computable from what is already stored

41 records. CYP2C9 except `*2/*2`. CYP2C19 except the collapsed `*17` row. CYP2D6 except `*1/*41` and the two `xN` strings. The ten named TPMT diplotypes, as TPMT phenotypes only. Five APOE isoforms. Three DPYD patterns whose published scores are not in the DPWG non-score set: a single `*2A` or `*13`, a single c.2846A>T or HapB3, and homozygotes of `*2A` or `*13`.

## Additional data or another test

15 records are computable only with a stated extra input: NAT2 cores need c.803 before the star is trusted; activity score 2 needs the tested-site list; HLA-B combined rows need a real HLA-A result or clinical history; VKORC1 needs CYP2C9 and the algorithm variables.

12 records lack an input that is not in the file: the TPMT possible-intermediate row has no diplotype; GC letters are strand-ambiguous; GSTM1 and GSTT1 need a copy-number assay with a control; HLA-DRB1 `*07:01` has no retrieved label table.

New laboratory work or a new panel gene is required for NUDT15, HLA-A as its own result, ABCG2, CYP2D6 copy number and hybrids, GSTM1, GSTT1, iron studies before an HFE clinical class, and a DPYD activity assay where DPWG refuses a score. A missing partner is not normal function.

## Conflicts that remain

DPYD two decreased-function alleles, and DPYD one no-function allele plus one decreased-function allele. CPIC assigns scores 1 and 0.5. DPWG does not score them. HapB3 stays at the published 0.5. The 0.75 value is still an unpublished author conclusion. The local note says that, and the genotype table does not use 0.75.

## Prior research conclusions

Documents 28–53 were not rewritten. Gene-level statuses from document 53 stay as they were: five verified rules, five partial, DPYD conflicting, 17 unresolved, 16 not applicable.

This pass added record-level findings that those documents did not list as separate rows: the APOE C-allele sentence, the HFE “no risk” heterozygote line, the TP53 protein labels that contradict the genotype cell, the MTHFD1 toxicity-versus-protection contradiction, and the CYP1A2 bullet that calls AC slow. None of those findings creates a phenotype system for a gene that did not have one. The May 2026 TPMT sentence in the local file was not re-retrieved, so the 2025 possible-intermediate class was not moved.

## Point 3

Point 2 is not ready to proceed to Point 3.

Forty-one records have a genotype and a published rule that agree. One hundred sixteen local labels have no rule to implement. Eleven local labels contradict the rule that would be implemented. Two DPYD patterns have two organizational answers. A calculator that read the phenotype cells would repeat the incorrect rows. A calculator that ignored those cells would still have to refuse every missing-input case in document 58. That refusal is described. It is not built.

No production file, parser, source table, or database was modified.
