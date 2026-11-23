# 50. Phenotype-rule conflict resolution

Accessed 23 November 2026. A conflict is closed only when one value is the published, current assignment and the other is an identified older version. Unpublished and cross-organization differences stay open.

## DPYD HapB3, 0.5 and 0.75

Not resolved. Both values stay visible.

| Item | 0.5 | 0.75 |
|---|---|---|
| What it applies to | c.1129-5923C>G and the HapB3 pair c.1129-5923C>G with c.1236G>A | The July 2026 note limits the change to c.1129-5923C>G. It says not to copy 0.75 onto other variants that now share 0.5 |
| Status | `official_database_assignment` | Proposed future assignment. Not adopted |
| Where read | CPIC function workbook, Last-Modified 26 October 2026, document 29. AMP 2024 table uses the same 0.5 | Michelle Whirl-Carrillo, ClinPGx blog, 9 July 2026, `https://blog.clinpgx.org/cpic-comment-on-pending-dpyd-guideline-update/` |
| What the note says | The website and database stay at allele value 0.5 until the guideline is published | Authors have concluded the allele value will be 0.75. A heterozygote would have activity score 1.75. The full guideline was expected in fall 2026 |
| Publication check | The October 2026 workbook still shows 0.5 | A secondary protocol page states that on 17 November 2026 the update had not been published (`https://onco.cc/protocols/dpyd-testing-before-fluoropyrimidines/`). That page is `secondary_source`. No published guideline PDF with 0.75 was found on 23 November 2026 |
| ARUP handout | — | An educational PDF cites a “CPIC Aug. 2026 working draft (not final)” and prints dose percents, including 1.75 and 0.75. A draft is not the guideline. Those percents are not adopted here |

Activity score 2 remains the sum of two normal-function alleles only when the relevant sites were tested and matched the reference. A missing DPYD result is not score 2.

The published CPIC bins stay: 2 normal, 1 or 1.5 intermediate, 0 or 0.5 poor. If 0.75 were later adopted, a heterozygote for c.1129-5923C>G would score 1.75. The current published bins do not list 1.75. This audit does not invent a bin for it.

## DPYD compound genotypes, CPIC and DPWG

Not resolved. Different organizations.

CPIC, 2017 table: two decreased-function alleles score 1 and are intermediate; one no-function plus one decreased scores 0.5 and is poor. Source: Medical Genetics Summaries table adapted from CPIC, document 45.

DPWG table in European Journal of Human Genetics, `https://www.nature.com/articles/s41431-019-0540-0/tables/2`: those two patterns are not given a gene activity score. The table says activity cannot be predicted and phenotyping is required. Two no-function alleles score 0 in both. One decreased allele scores 1.5 in that DPWG table.

A GenomIQ row that already follows the CPIC bins is a CPIC result. It is not a DPWG result.

## CYP2D6 thresholds

Resolved as a version change. Current rule is the 2019 consensus.

Previous CPIC: score 1–2 normal, 0.5 intermediate, greater than 2 ultrarapid. Previous DPWG: greater than 2.5 ultrarapid, 1.5–2.5 normal, 0.5–1 intermediate. Consensus, Caudle et al. 2019, Table 3: 0 poor; greater than 0 and less than 1.25 intermediate; 1.25 through 2.25 normal; greater than 2.25 ultrarapid. The 2020 opioid supplement uses that translation.

## CYP2D6*41 value

Not fully resolved, and it does not change the *1/*41 phenotype.

The 2019 paper’s example puts *1/*41 at score 1.5, so *41 was 0.5 in that example. The 26 October 2026 function workbook assigns *41 the value 0.25, so *1/*41 is 1.25. Both scores are normal metabolizer. *41/*41 is intermediate under both values (1.0 or 0.5, both below 1.25). The local intermediate label for *1/*41 matches neither.

## CYP2C9 *2/*2

Resolved as a version change. Current rule is intermediate.

The 2020 phenytoin update says *2/*2, score 1, is intermediate, and that the earlier translation was poor. *2/*3 remains poor (0.5). *3/*3 remains poor (0).

## NAT2 “normal” and “ultra-slow”

Resolved against the local words, not as a conflict inside CPIC.

The 2025 CPIC table has rapid, intermediate, poor, and indeterminate. It has no normal metabolizer and no ultra-slow class. Two increased-function alleles (*1/*1, *1/*4, *4/*4) are rapid. Two decreased-function alleles are poor, including combinations that the local file calls ultra-slow. The legacy word “slow” is printed in the CPIC table as the old name for poor. “Ultra-slow” is not.

## SLCO1B1 “intermediate”

Resolved as a terminology error relative to CPIC, and as an input error.

The 2022 table’s class for one no-function allele is decreased function, not intermediate. Poor function is two no-function alleles. rs4149056 does not choose *5 versus *15. The local TT/TC/CC labels cannot be mapped onto those classes without the second variant and phase.

## VKORC1 dose method

Not resolved into one phenotype, because neither organization defines a metabolizer phenotype.

CPIC 2017 (PMC5546947) puts rs9923231 into the Gage or IWPC algorithm with CYP2C9 and clinical variables. It does not publish a VKORC1-only percent. DPWG, as reprinted in Medical Genetics Summaries with a 2025 table title, gives -1639 AA 60% of the standard initial dose, gives -1639 GA no action, and multiplies that percent by the CYP2C9 percent when both apply. Increased sensitivity is a description of the A allele. It is not a formal phenotype bin.

## CYP2C19 rapid and ultrarapid

Resolved. They are different classes.

2022 clopidogrel guideline Table 1, and the 2020 PPI guideline Table 1: *17/*17 is ultrarapid; *1/*17 is rapid; *2/*17 is intermediate. A shared local row is ambiguous. It is not a conflict between guidelines. The same Table 1 assigns likely intermediate, likely poor, and indeterminate. Those branches were missing from document 45 and are now read.
