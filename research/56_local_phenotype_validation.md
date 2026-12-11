# 56. Local phenotype validation

Accessed 23 November 2026. Calculations use the rules in documents 45, 49, and 50. A phenotype is calculated only when the allele values and the genotype are both in those documents. Values are activity contributions, not percents of normal enzyme.

Established evidence is the cited table. The sentence that a local word does or does not match that table is the comparison, not a new rule.

## CYP2C9

Rule: CPIC phenytoin 2020 update. Activity *1 = 1, *2 = 0.5, *3 = 0, *5 = 0.5. Score 2 = normal; 1 or 1.5 = intermediate; 0 or 0.5 = poor. No rapid or ultrarapid class.

| Diplotype | Calculation | Expected | Local | Comparison |
|---|---|---|---|---|
| *1/*1 | 1+1 = 2 | NM | NM, group5:32 | Matches |
| *1/*2 | 1+0.5 = 1.5 | IM | IM, inside group5:33 | Matches |
| *1/*3 | 1+0 = 1 | IM | IM, same cell | Matches. *3 is no function, not merely decreased. The phenotype bin is still IM |
| *1/*5 | 1+0.5 = 1.5 | IM | IM, same cell | Matches |
| *2/*2 | 0.5+0.5 = 1 | IM | PM, group5:34 and bullet group5:26 | Contradicts the 2020 rule. The older translation called this poor |
| *2/*3 | 0.5+0 = 0.5 | PM | PM, same cell | Matches |
| *3/*3 | 0+0 = 0 | PM | PM, same cell | Matches |

No local row uses an uncertain-function CYP2C9 allele. Those would be indeterminate and are not represented.

## CYP2C19

Rule: CPIC clopidogrel 2022 Table 1, PMID 35034351, and the same bins in the 2020 PPI Table 1. *17 increased, *1 normal, *2 and *3 no function.

| Diplotype | Expected | Local | Comparison |
|---|---|---|---|
| *1/*1 | NM | NM, group5:77 | Matches |
| *1/*2 | IM | IM, group5:78 | Matches |
| *1/*3 | IM | IM, same cell | Matches |
| *2/*17 | IM. Increased function does not cancel no function | IM, same cell | Phenotype matches. Function cell “одна нормальная + одна сниженная” does not describe *2/*17 |
| *2/*2, *2/*3, *3/*3 | PM | PM, group5:79 | Matches |
| *1/*17 | RM, not UM | RM/UM, group5:80 | The shared label is not the 2022 class |
| *17/*17 | UM, not RM | RM/UM, same cell | The shared label is not the 2022 class |

Likely intermediate (*1/*9, *9/*17, *9/*9), likely poor (*2/*9, *3/*9), and indeterminate (*1/*12 and any uncertain allele) are in Table 1. None of those diplotypes is a local row. That is a missing branch, not a wrong row.

Bleeding sentence, group5:80 and bullet group5:69: the 2022 implication cell for ultrarapid and rapid metabolizers says no association with higher bleeding risk. The local risk cell says there is a bleeding risk. The phenotype collapse and the bleeding sentence are separate disagreements with the same table. This audit does not replace either sentence with a dose.

## CYP2D6

Thresholds, Caudle et al. 2019, Table 3, also used in the 2020 opioid supplement: 0 poor; greater than 0 and less than 1.25 intermediate; 1.25 through 2.25 normal; greater than 2.25 ultrarapid. There is no rapid class.

Allele values used for the score: *1 = 1, *2 = 1, *3 = 0, *4 = 0, *5 = 0. *41 = 0.5 in the 2019 worked example and 0.25 in the function workbook last modified 26 October 2026. Both are shown where they matter.

| Diplotype | Score | Expected | Local | Comparison |
|---|---|---|---|---|
| *1/*1, *1/*2, *2/*2 | 2 | NM | NM, group5:119 | Matches |
| *1/*4, *2/*4 | 1+0 = 1 | IM | IM, group5:120 | Matches |
| *1/*5 | 1+0 = 1 | IM | IM, same cell | Matches. *5 must be a detected deletion, not an untested gene |
| *1/*41 | 1.5 if *41 is 0.5; 1.25 if *41 is 0.25 | NM under both | IM, same cell | Contradicts both versions. The value conflict does not move the bin |
| *4/*4, *4/*5, *5/*5, *3/*4 | 0 | PM | PM, group5:121 | Matches |
| *1/*1xN, *1/*2xN | Cannot be summed. N is not an integer | No class | UM, group5:122 | The ultrarapid label is not allowed. *1x2 plus *1 would be 3 and would be ultrarapid. *1x2 plus a no-function allele would not. The stored string specifies neither N nor that contrast |

No local row contains a hybrid or *83. Nothing was scored as one.

## SLCO1B1

Rule: CPIC statin guideline 2022, Table 1. Categories are increased, normal, decreased, possible decreased, poor, and indeterminate. There is no intermediate category and no activity score.

*1/*5 and *1/*15 are decreased. *5/*5, *5/*15, and *15/*15 are poor. rs4149056 is in *5 and in *15. rs2306283 distinguishes them. A TT, TC, or CC call was not given a phenotype in that table.

| Local row | What was calculated | Comparison |
|---|---|---|
| group5:212 TT, Normal function | Not calculated | 521T does not prove *1/*1. *14 is an increased-function allele that is not 521C |
| group5:213 TC, Intermediate function | Not calculated | The word intermediate is not a CPIC class. TC is not automatically *1/*5 |
| group5:214 CC, Poor function | Not calculated | CC is the usual genotype of two 521C alleles, and those alleles still need to be named |
| group5:220–221 | Not calculated | Writing *5/*15 in parentheses after 521 CC states a diplotype the assay line does not contain |

## NAT2

Rule: CPIC hydralazine 2025, Table 1. Two increased-function alleles = rapid. One increased and one decreased = intermediate. Two decreased = poor, for which the table prints the legacy word slow. Uncertain = indeterminate. There is no normal class and no ultra-slow class.

| Tokens | Expected if they are PharmVar cores | Local | Comparison |
|---|---|---|---|
| *1/*1, *4/*4 | Rapid | Rapid acetylator, and “нормальная скорость”, group8:91 | The phenotype word matches. The function cell does not. c.803 is not in the local SNP list, so the cores are not demonstrated |
| *4/*5, *4/*6 | Intermediate | Intermediate, group8:92 | The word matches only if *6 is PharmVar *6, not *6A |
| *5/*5, *6/*6, *5/*6 | Poor, legacy name slow | Slow acetylator, group8:93 | The legacy word is the one CPIC prints. Same c.803 limit |
| *6A/*6A, *6A/*7B, *7B/*7B | Not calculated | Ultra-slow, group8:94 | No such class. The legacy names are not the cores |

## TPMT

Rule: CPIC 2025 Table 1, as read for document 45. *1 normal. *2, *3A, *3B, *3C no function. Two normal, or one normal plus one decreased, = normal metabolizer. One normal plus one no function = intermediate. Two no function = poor. No-function plus decreased, or no-function plus uncertain, = possible intermediate in that table. Normal or decreased plus uncertain = indeterminate.

The local prose at group9_TPMT:27 says a May 2026 clarification reclassified no-function plus decreased as intermediate. That page was not opened in this audit. The 2025 table is the rule used below. The local possible-intermediate row lists no diplotype, so the May 2026 sentence does not change any calculated row.

| Diplotype | Calculation | Expected | Local |
|---|---|---|---|
| *1/*1 | normal + normal | NM | NM, group9_TPMT:30. Matches |
| *1/*2, *1/*3A, *1/*3B, *1/*3C | normal + no function | IM | IM, group9_TPMT:31. Matches |
| *2/*2, *2/*3A, *3A/*3A, *3A/*3C, *3C/*3C | no function + no function | PM | PM, group9_TPMT:32. Matches |
| Possible IM row | No alleles to add | Not calculated | The class exists in the 2025 table. This row has no genotype |

The dose sentences are the azathioprine recommendations written for NUDT15 normal metabolizer. They are not the TPMT phenotype. NUDT15 is not in the 44 genes. The local text states the condition. It does not store a NUDT15 result.

*1/*8 would be normal metabolizer under the 2025 table. It is not a local row. *8/*8 would be intermediate. *1/*9 would be indeterminate because *9 is uncertain. Those absences are missing branches.

## DPYD

Published values, October 2026 workbook and the 2017 bins: *2A and *13 = 0; c.2846A>T and c.1129-5923C>G = 0.5; *9A and *5 = 1. Score = sum of the two alleles. Bins: 2 normal; 1 or 1.5 intermediate; 0 or 0.5 poor. The unpublished 0.75 was not used.

| Example in the local row | Score | CPIC bin | Local bin | DPWG |
|---|---|---|---|---|
| c.[=];[=], *9A het, *5 het | 2 | NM | NM | Agrees that two normal alleles are not deficient. A score of 2 still requires that the relevant sites were tested |
| *2A het, *13 het | 1 | IM | IM | DPWG scores one no-function allele as gene activity 1. Organizational numbers differ. Both call it reduced |
| c.2846A>T het, HapB3 het | 1.5 | IM | IM | DPWG scores one decreased allele as 1.5 |
| c.2846A>T hom, HapB3 hom | 1 | IM | IM, if “гомозиготы по этим сниженным вариантам” means the decreased variants | DPWG does not score two decreased alleles. It asks for phenotyping. Conflict |
| *2A hom, *13 hom | 0 | PM | PM | Both score two no-function alleles as 0 |
| *2A with c.2846A>T, *2A with HapB3 | 0.5 | PM | PM | DPWG does not score no-function plus decreased. It asks for phenotyping. Conflict |

The local July 2026 note correctly says the 0.75 value is not in the database. It is not an adopted score.

## VKORC1

No metabolizer phenotype was found. Local C/C, C/T, and T/T are rs9923231 genotypes and are described as Gage/IWPC inputs together with CYP2C9. That description matches CPIC 2017. It is not a phenotype calculation. DPWG’s 60 percent dose for -1639 AA is a different method and is not what these rows implement. Increased sensitivity on the T/T row is the guideline’s description of -1639 A/A, not a metabolizer bin.

## HLA-B

The four rows are carrier classes for carbamazepine, not metabolizer phenotypes. *15:02 positive is the two-field class the local CPIC citation uses. The negative-and-HLA-A-negative row and the HLA-A-positive row need HLA-A*31:01, which has no gene record. A missing HLA-A result is not HLA-A negative. The row that allows reconsideration after three months of tolerance needs clinical history, not another genotype.

## APOE

Isoform rule from the NCBI Medical Genetics Summary already recorded: ε2 is rs429358 T plus rs7412 T; ε3 is T plus C; ε4 is C plus C. The five local rows match that pairing if the header order is rs429358 then rs7412. Phase is fixed because only one site is heterozygous or both are homozygous. The functional-effect cells (LDL binding, Alzheimer disease, atherosclerosis) are associations. They are not an additional functional-phenotype system. The recommendation that calls ε2 the C allele of rs7412 contradicts the same isoform rule.

## HFE

GeneReviews, NBK1440, accessed in task 49: p.Cys282Tyr homozygosity is the genotype used to establish HFE hemochromatosis in people who already have clinical or laboratory features. Clinical, biochemical, and non-penetrant are iron phenotypes. Most p.Cys282Tyr homozygotes do not have clinical disease. Compound heterozygosity and p.His63Asp homozygosity have lower penetrance.

| Local row | Comparison |
|---|---|
| C282Y (+/+) called high risk and loss of function | The genotype can be recognized. The clinical phenotype cannot be assigned from it |
| C282Y (+/-) called “нет риска” | Stronger than GeneReviews, which describes elevated iron in some heterozygotes and rare complications |
| H63D rows and the compound row | Risk grades are local. They are not the GeneReviews phenotype classes |
| Both sites negative | A negative genotype for two variants. Not a proof of normal iron |

## Genes with no formal assignment system in the retrieved sources

For each of these, the local words normal, increased, decreased, fast, slow, warrior, secretor, or percent activity were compared with documents 49 and 53. No genotype-to-phenotype table was found. The local label is not confirmed and is not corrected.

SOD2, CAT, GPX1, NQO1, IL6, TNF, CRP, NLRP3, MTHFD1, VDR, GC, FUT2, F2, F5, LPL, PCSK9, CYP1A2, ACTN3, MCM6, COMT, FTO, PPARG, MTHFR, MTR, MTRR, AHCY, CBS, CYP1A1, GSTP1, GSTM1, GSTT1, TP53, HLA-DRB1.

Particular local problems that are internal, not a new external rule:

- CYP1A2 bullet group5:167 calls AC and CC slow. Table row group5:174 calls AC intermediate. The file itself says CYP1A2 is not a CPIC gene.
- MTHFD1 genotype rows say increased methotrexate toxicity. Row group3:27 says AA+AG are protected from that toxicity.
- MTHFR percents (100, 60–65, 30, 40–50) are not ACMG bins. The same file says ACMG does not recommend routine testing. The ACMG class “Pathogenic / Risk factor” on the TT row is a local label on a polymorphism ACMG said not to use as a thrombophilia test.
- GC “сродство” is a functional scale on top of an unresolved haplotype string.
- GSTM1 and GSTT1 “нормальная детоксикация” and “снижение активности” treat copy number as a metabolizer score. No such score was retrieved.
- FUT2 secretor and non-secretor are blood-group words. The allele table that would justify rs601338 CC/TT as Se/se was not retrieved.
- MCM6 CC as adult hypolactasia is the European reading of one variant. The primary paper was not opened. It is not applied here as a verified rule.
- TP53 hotspot rows name Li-Fraumeni alleles. That is a disease-gene context, not a metabolizer phenotype, and the classification papers were not re-opened.

## Multi-gene records

| Record | Partner | Can the gene phenotype stand alone? | Does the local text assume the partner is normal? |
|---|---|---|---|
| TPMT dose rows | NUDT15 | The TPMT metabolizer label, yes. The dose, no | It conditions the dose on normal NUDT15. It does not store that result |
| VKORC1 rows | CYP2C9 *2 and *3, plus clinical variables and ancestry for CPIC | There is no VKORC1 metabolizer phenotype to stand alone | It says the algorithm includes CYP2C9. It does not assume CYP2C9 is *1/*1 |
| HLA-B rows 30 and 32 | HLA-A*31:01 | *15:02-positive avoidance can be stated from HLA-B. The two combined rows cannot | A row that says HLA-A negative is a result, not an assumption. A missing HLA-A gene must not be filled in as negative |
| SLCO1B1 statin action | ABCG2 rs2231142 and CYP2C9 | The transporter phenotype needs a diplotype first. The statin combination needs the partners | The local rows do not mention ABCG2. They also do not assume it is normal. They give statin actions from 521 alone, which is a different error |
| F2 EVRA row | MTHFR | Carrier status of rs1799963 does not need MTHFR | The contraindication sentence adds MTHFR. ACMG recommends against using MTHFR polymorphisms as a thrombophilia test. The label PDF was not re-read |
| group7 interaction table | MTHFR with MTRR, and MTHFR with F2/F5 | Not a phenotype rule | It assigns a combined clinical risk. No formula for that sum was retrieved |
