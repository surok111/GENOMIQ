# 57. Deterministic readiness matrix

Accessed 23 November 2026. One outcome per phenotype record. A stored phenotype word is not evidence that the record is computable. Multi-diplotype cells are split so that a wrong token is not hidden by its neighbors. Prose that only repeats a table row is not a second record. The APOE allele sentence and the DPYD July note are separate because they are not copies of a genotype row.

Counts for this matrix: computable 41, conditionally computable 15, insufficient data 12, conflicting evidence 2, incorrect local classification 11, unsupported local classification 116, not applicable 6. Total 203.

## Computable

The expected class is calculated in document 56. The local phenotype word matches. The dose text, where present, is not what makes the row computable.

| Record | Expected | Why this is enough |
|---|---|---|
| CYP2C9 *1/*1, *1/*2, *1/*3, *1/*5 | NM or IM as calculated | Stars and activity values are defined. Scores 2, 1.5, 1, 1.5 |
| CYP2C9 *2/*3, *3/*3 | PM | Scores 0.5 and 0 |
| CYP2C19 *1/*1 | NM | Two normal |
| CYP2C19 *1/*2, *1/*3, *2/*17 | IM | Includes increased plus no function |
| CYP2C19 *2/*2, *2/*3, *3/*3 | PM | Two no-function |
| CYP2D6 *1/*1, *1/*2, *2/*2 | NM | Score 2 |
| CYP2D6 *1/*4, *1/*5, *2/*4 | IM | Score 1 |
| CYP2D6 *4/*4, *4/*5, *5/*5, *3/*4 | PM | Score 0 |
| TPMT *1/*1 | NM | TPMT phenotype only |
| TPMT *1/*2, *1/*3A, *1/*3B, *1/*3C | IM | TPMT phenotype only |
| TPMT *2/*2, *2/*3A, *3A/*3A, *3A/*3C, *3C/*3C | PM | TPMT phenotype only |
| APOE E2/E2, E2/E3, E3/E3, E3/E4, E4/E4 | The isoform in the first column | Letters match the two-site rule and phase is fixed. The disease-effect column is not part of the isoform result |
| DPYD *2A het and *13 het | IM, score 1 | Published activity 0 |
| DPYD c.2846A>T het and HapB3 het | IM, score 1.5 | Published activity 0.5. Not 0.75 |
| DPYD *2A hom and *13 hom | PM, score 0 | Agreed by the CPIC bin and the DPWG score of 0 |

That is 6 + 7 + 10 + 10 + 5 + 3 = 41.

## Conditionally computable

| Record | Condition that is not in the row |
|---|---|
| NAT2 *1/*1, *4/*4, *4/*5, *4/*6, *5/*5, *6/*6, *5/*6 | The phenotype word matches the 2025 class only if the star is the PharmVar core. c.803 is not in the local SNP list. *1/*1 and *4/*4 also carry the function words “нормальная скорость”, which are not a CPIC class |
| DPYD activity score 2 examples | True for those named genotypes. Not true for an untested DPYD gene. The row does not list every site that was required to be reference |
| HLA-B *15:02 positive | Computable as the two-field carrier class if the assay’s positive call is that group. Not a sequence-level allele. Not a metabolizer phenotype |
| HLA-B negative and HLA-A negative | Computable only when an HLA-A*31:01 result is actually present. Absence of an HLA-A gene record is not a negative |
| HLA-B negative and HLA-A positive | Same partner requirement |
| HLA-B positive after three months without a skin reaction | Needs the clinical history, not another genotype |
| VKORC1 C/C, C/T, T/T | Usable as rs9923231 inputs to Gage or IWPC when CYP2C9 *2/*3, the clinical variables, and the ancestry condition are supplied. Not a metabolizer phenotype |

That is 7 + 1 + 4 + 3 = 15.

## Incorrect local classification

| Record | Local class | Rule result |
|---|---|---|
| CYP2C9 *2/*2, group5:34 and the same claim in the bullet at group5:26 | PM | Score 1, IM, CPIC 2020 |
| CYP2C19 *1/*17 | RM/UM | RM only, CPIC 2022 Table 1 |
| CYP2C19 *17/*17 | RM/UM | UM only |
| CYP2D6 *1/*41 | IM | NM at either 0.5 or 0.25 for *41 |
| CYP2D6 *1/*1xN and *1/*2xN | UM | No score without an integer N |
| SLCO1B1 521 TT, TC, CC | Normal, intermediate, poor | No diplotype, and intermediate is not a CPIC function word |
| HFE C282Y heterozygote, group3:882 | Нет риска | GeneReviews does not say heterozygotes have no iron abnormality |
| APOE recommendation, group4:59 | E2 called the C allele of rs7412 | ε2 is rs7412 T |

That is 1 + 2 + 3 + 3 + 1 + 1 = 11. The CYP2C19 bleeding sentence is an additional false statement on the same *1/*17 and *17/*17 rows. It is not an extra row.

## Conflicting evidence

| Record | Conflict |
|---|---|
| DPYD two decreased-function alleles, including the decreased-variant homozygotes named in the intermediate row | CPIC score 1, intermediate. DPWG does not score them and asks for phenotyping |
| DPYD one no-function plus one decreased, the last two examples in the poor row | CPIC score 0.5, poor. DPWG does not score them |

The July 2026 note is not this conflict. It says 0.75 is unpublished. The genotype table does not use it.

## Insufficient data

| Record | What is missing |
|---|---|
| TPMT possible-intermediate row | No diplotype |
| GC three rows, group3:871–873 | Strand, genomic versus coding letters, and phase. The affinity phenotype has no retrieved scale |
| GSTM1 three rows | A measured copy number and a control. null is not a phenotype score |
| GSTT1 three rows | Same |
| HLA-DRB1 *07:01 negative and positive | The label table was not retrieved. Two-field is a group, not one sequence |

That is 1 + 3 + 3 + 3 + 2 = 12.

## Unsupported local classification

116 rows. Each assigns normal, increased, decreased, percent activity, secretor, warrior, or a disease risk as if it were a genotype-derived phenotype. No authoritative assignment table for that label was retrieved. They are not listed again genotype by genotype; the original strings are in document 54. The genes and row counts:

| Gene | Rows | Locator block |
|---|---|---|
| SOD2 | 3 | group1:691–693 |
| CAT | 3 | group1:699–701 |
| GPX1 | 3 | group1:707–709 |
| NQO1 | 6 | two copies of the same three genotypes |
| IL6 | 3 | group2:1380–1382 |
| TNF | 3 | group2:1388–1390 |
| CRP | 3 | group2:1396–1398 |
| NLRP3 | 3 | group2:1411–1413 |
| MTHFD1 | 8 | section 1.2 has two rows and omits GG; two later tables have three each. The pharmacogenomics row contradicts the toxicity direction |
| VDR | 6 | FokI and BsmI |
| FUT2 | 3 | secretor words without a retrieved allele table |
| F2 | 3 | carrier genotypes with local risk multiples |
| F5 | 3 | same, and the T allele is not an HGVS name |
| LPL | 6 | S447X plus three variant-effect rows |
| PCSK9 | 6 | R46L plus three gain-of-function rows |
| CYP1A2 | 3 | AA/AC/CC. The bullet also calls AC slow while the table calls it intermediate |
| ACTN3 | 3 | group6:33–35 |
| MCM6 | 3 | European persistence reading not opened as a primary rule |
| COMT | 3 | Warrior and worrier |
| FTO | 3 | group6:125–127 |
| PPARG | 3 | group6:154–156 |
| MTHFR | 4 | three genotypes plus the compound-heterozygote sentence. Percents are not an ACMG scale |
| MTR | 3 | group7:67–69 |
| MTRR | 3 | group7:93–95 |
| AHCY | 4 | prose Y328C plus three letter genotypes. The cysteine allele was not defined |
| CBS | 5 | two prose claims plus three 844ins68 rows |
| CYP1A1 | 4 | activity claims the legacy page does not make |
| GSTP1 | 3 | percent-style activity words |
| NAT2 *6A/*6A, *6A/*7B, *7B/*7B | 3 | ultra-slow |
| HFE, four rows | 4 | H63D heterozygote, H63D homozygote, compound heterozygote, C282Y homozygote. Genotype can be read. The clinical phenotype cannot |
| TP53 Pro72Arg | 3 | genotype cell and protein cell disagree, and no phenotype system was retrieved |

3+3+3+6+3+3+3+3+8+6+3+3+3+6+6+3+3+3+3+3+3+4+3+3+4+5+4+3+3+4+3 = 116.

## Not applicable

| Record | Why no phenotype is calculated |
|---|---|
| HFE both targeted variants negative | A negative two-variant genotype. Not an iron phenotype |
| TP53 R175H, R248Q, R273H, R282W | Disease-allele names. Not a metabolizer system. The classification papers were not re-opened, so no pathogenicity call is confirmed or denied here |
| DPYD July 2026 note | States that 0.75 is not yet the database value. It is not a genotype to score |

Literature association rows, 567 of them, are also not phenotype calculations. They are outside this 203 because they do not assign a local class. Document 54 locates them.
