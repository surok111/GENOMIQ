# 45. Gene-specific phenotype rules

Accessed 23 November 2026. These are assignment rules. They are not dosing instructions. Where a paper also contains a dose, that dose is out of scope here.

Label key: `official_guideline`, `official_database_assignment`, `published_research`, `secondary_source`, `local_unverified_rule`.

## How CPIC assigns function, then phenotype

`official_guideline`. CPIC Pharmacogene Curation Expert Panel framework, Clin Pharmacol Ther, PMC12766749, `https://pmc.ncbi.nlm.nih.gov/articles/PMC12766749/`.

Allele clinical function is one of: increased, normal, decreased, no function, uncertain, unknown. Uncertain and unknown alleles are not actionable. An activity value is optional and is a bin, not a percent of normal activity. The activity score is the sum of the values of the two alleles. Uncertain and unknown alleles receive no activity value, so no score is calculated and the phenotype is indeterminate, with gene-specific exceptions that use “possible” or “likely.”

“Possible” is for a no-function allele plus an uncertain or unknown allele when experts still want the high-risk precaution, as with TPMT possible intermediate metabolizer. “Likely” is for a probable phenotype that is not fully distinguished, with the framework’s example CYP2C19*2/*9 as likely poor metabolizer.

A gene that was not tested has no phenotype. The framework does not convert a missing test into normal function.

## CYP2C9

`official_guideline`. Karnes et al., CPIC phenytoin update, Clin Pharmacol Ther 2021, PDF `https://files.cpicpgx.org/data/guideline/publication/phenytoin/2020/32779747.pdf`. The same boundaries are Table 1 of the 2022 statin guideline, PMC9035072.

Activity values used for the score: 1 normal, 0.5 decreased, 0 no function. Clinical function can differ from biochemical function. CYP2C9*3 is no function clinically and decreased biochemically. The score uses the clinical value.

| Activity score | Phenotype | Examples in the 2020 table |
|---|---|---|
| 2 | Normal metabolizer | *1/*1 |
| 1.5 or 1 | Intermediate metabolizer | *1/*2, *1/*3, *2/*2 |
| 0.5 or 0 | Poor metabolizer | *2/*3, *3/*3 |
| no score | Indeterminate | *1/*7, *1/*10, *7/*10 |

There is no rapid or ultrarapid class. The 2020 paper states that *2/*2 was previously translated as poor metabolizer and is now intermediate, because *1/*3 and *2/*2 behaved alike for the substrates they reviewed. That is a version change, not two current rules.

The phenotype is single-gene. Warfarin dose and phenytoin action use additional inputs. Those inputs do not change the CYP2C9 label.

From the October 2026 function workbook read in document 29: *2 activity 0.5, *3 activity 0, *5 activity 0.5. *1/*5 is therefore AS 1.5, intermediate, on that database assignment. *5/*5 would be AS 1, intermediate. The local file does not contain *5/*5.

## CYP2C19

`official_guideline` for the category names and the examples that were read. Framework Table 4: *17/*17 ultrarapid, *1/*17 rapid, *1/*1 normal, *1/*2 intermediate, *2/*2 poor, *2/*9 likely poor, *1/*12 indeterminate.

The full diplotype-phenotype file was not downloaded in this pass. Decreased-function alleles exist in the CPIC function workbook. Their exact combinations are not restated here beyond the framework examples. PharmCAT’s phenotype list (`secondary_source`, `https://pharmcat.clinpgx.org/Phenotypes-List/`) includes likely intermediate and likely poor in addition to the terms above. That list is an implementation catalog, not the guideline table.

*38 is the genomic reference and is normal function. *1 differs from *38 by p.Ile331Val and is also normal function. A result reported as *1/*1 is a normal metabolizer only when the assayed alleles support two normal-function alleles. It is not a statement that every untested position matched *38.

## CYP2D6

`official_guideline`. Caudle et al., Clin Transl Sci 2020, published online 24 October 2019, PMC6951851. Joint CPIC and DPWG consensus. The 2020 CPIC opioid supplement uses the same translation: `https://files.cpicpgx.org/data/guideline/publication/opioids/2020/33387367-supplement.pdf`.

Activity score = sum of the activity values of the alleles. If a counted copy number is known, the allele’s value is multiplied by that count. The supplement’s example: *1 value 1 plus *17 value 0.5 = score 1.5.

| Activity score | Phenotype | Consensus examples |
|---|---|---|
| 0 | Poor metabolizer | *4/*4, *5/*5 |
| greater than 0 and less than 1.25 | Intermediate metabolizer | *1/*5 (score 1), *4/*10, *10/*10, *41/*41 |
| 1.25 through 2.25 inclusive | Normal metabolizer | *1/*1 (2), *1/*41 (listed at 1.5), *1/*10 (listed at 1.25) |
| greater than 2.25 | Ultrarapid metabolizer | *1/*1xN when the multiplication makes the score greater than 2.25 |

There is no rapid metabolizer class. The experts rejected one.

Version change, same paper, Table 3: previous CPIC called score 1–2 normal and 0.5 intermediate. Previous DPWG called greater than 2.5 ultrarapid, 1.5–2.5 normal, and 0.5–1 intermediate. The consensus replaced both. A local row written to the old CPIC map is not the current map.

`official_database_assignment`. The 26 October 2026 CPIC function workbook, read in document 29, gives *10 and *41 activity 0.25, *1 and *2 activity 1, *3, *4, and *5 activity 0, *1x2 value 2, *1x≥3 value at least 3. Under the consensus thresholds, *1/*41 is 1.25 and remains normal. *41/*41 is 0.5 and is intermediate. *1/*4 is 1 and is intermediate. The 2019 paper’s example still shows *1/*41 at 1.5, which means *41 was 0.5 in that example. The later workbook value 0.25 changes the score and not the normal call for *1/*41.

Copy number: xN is not a number. The consensus footnote says N stands for a count such as x2 or x3. The paper also says laboratories sometimes default an unknown copy number to x2. That practice is described, not adopted here as a rule. A hybrid or a tandem (*36+*10, *68+*4, *13) is not a simple two-star string. Document 42.

## CYP1A2

No CPIC allele-definition or function file was found (HTTP 404, task 28). No DPWG phenotype table was opened. The local AA / AC / CC metabolizer names are `local_unverified_rule`.

## SLCO1B1

`official_guideline`. Cooper-DeHoff et al., CPIC statin guideline, PMC9035072, Table 1.

| Phenotype | Genotype rule | Examples |
|---|---|---|
| Increased function | two increased-function alleles | *14/*14 |
| Normal function | two normal, or one normal plus one increased | *1/*1, *1/*14 |
| Decreased function | one normal or increased plus one no-function | *1/*5, *1/*15 |
| Possible decreased function | one no-function plus one uncertain or unknown | *5/*6, *15/*10 |
| Poor function | two no-function alleles | *5/*5, *5/*15, *15/*15 |
| Indeterminate | normal plus uncertain, or uncertain combinations | *1/*7, *1/*10 |

No activity score. rs4149056 (521T>C) is in *5 and in *15. A TC or CC call does not name the diplotype. The statin recommendation also uses ABCG2 and CYP2C9. Those genes do not rewrite the SLCO1B1 phenotype. ABCG2 is not a GenomIQ gene. Its own map in the same table is normal, decreased, or poor function from rs2231142.

## NAT2

`official_guideline`. Eadon et al., CPIC hydralazine guideline, Clin Pharmacol Ther 2025, `https://ascpt.onlinelibrary.wiley.com/doi/10.1002/cpt.70071`, Table 1. Tibben et al. 2026 repeats the same map.

| Phenotype | Legacy acetylator word in that table | Rule | Examples |
|---|---|---|---|
| Rapid metabolizer | rapid or fast | two increased-function alleles | *1/*1, *1/*4, *4/*4 |
| Intermediate metabolizer | intermediate | one increased and one decreased | *1/*5, *4/*6, *1/*7 |
| Poor metabolizer | slow | two decreased-function alleles | *5/*5, *5/*6, *7/*7 |
| Indeterminate | none | one or two uncertain or unknown alleles | *10/*27, *5/*51 |

There is no normal-function category and no activity score. *1 and *4 are both increased function. A sentence that calls *4/*4 “normal speed” does not match this table. *6A and *7B are legacy names whose SNP lists are not the PharmVar cores (document 36). They are not safe inputs to this table until that map is reviewed.

## DPYD

`official_guideline` for the 2017 boundaries. Medical Genetics Summaries table adapted from CPIC 2017, `https://www.ncbi.nlm.nih.gov/books/NBK395610/table/fluorouracil.T.assignment_of_likely_dpd/`. The table says the score is the sum of the two lowest variant activity values, on NM_000110.3 in that printing. Later AMP text uses NM_000110.4. The bin edges below are the ones in that table.

| Activity score | Phenotype | Examples |
|---|---|---|
| 2 | Normal metabolizer | two normal-function alleles, including c.85T>C and c.1627A>G |
| 1 or 1.5 | Intermediate metabolizer | one normal plus one no-function or decreased; or two decreased |
| 0 or 0.5 | Poor metabolizer | two no-function, or one no-function plus one decreased |

`official_database_assignment`. October 2026 workbook: c.1905+1G>A and c.1679T>G value 0; c.2846A>T and c.1129-5923C>G and the HapB3 pair value 0.5; c.85T>C and c.1627A>G value 1. Reference genotype activity 2 only if those sites were tested and were reference.

`published_research` relative to the database, and not yet a database assignment: ClinPGx blog, 9 July 2026, says the unpublished update will set c.1129-5923C>G to 0.75 and will not change other 0.5 alleles until publication. Document 36.

`official_guideline` from another organization, in conflict for compound genotypes. DPWG fluoropyrimidine table, European Journal of Human Genetics, `https://www.nature.com/articles/s41431-019-0540-0/tables/2`: one decreased allele gives gene activity score 1.5; one no-function allele gives 1; two no-function alleles give 0; two decreased alleles, or one decreased plus one no-function, are not given a score. The table says enzyme activity cannot be predicted and phenotyping is required. CPIC does score those combinations as 1 or 0.5.

## TPMT

`official_guideline`. Maillard et al., CPIC thiopurine 2025 update, Clin Pharmacol Ther, Table 1, `https://ascpt.onlinelibrary.wiley.com/doi/10.1002/cpt.70209`.

| TPMT phenotype | Rule | Examples in that table |
|---|---|---|
| Normal metabolizer | two normal, or one normal plus one decreased | *1/*1, *1/*8 |
| Intermediate metabolizer | one normal plus one no-function, or two decreased | *1/*2, *1/*3A, *1/*3B, *1/*3C, *8/*8 |
| Possible intermediate metabolizer | uncertain plus no-function, or no-function plus decreased | *2/*9, *3A/*12, *3A/*8 |
| Poor metabolizer | two no-function | *3A/*3A, *2/*3A, *3C/*4 |
| Indeterminate | normal or decreased plus uncertain, or two uncertain | *1/*19, *8/*30 |

*3A is one allele that contains both the *3B and *3C variants. It is not a third nucleotide and not the sum of two scores.

The same paper has a separate NUDT15 table with its own normal, intermediate, possible intermediate, poor, and indeterminate classes. The thiopurine recommendation uses both phenotypes. NUDT15 is not among the 44 genes. A TPMT label alone is the TPMT phenotype, not the joint recommendation.

October 2026 workbook: *9 and *12 are uncertain function, evidence inadequate. They must not be treated as no function. *1/*9 is indeterminate on the 2025 rule, not intermediate.

## VKORC1

No allele-function workbook (HTTP 404, task 28). CPIC does not assign poor, intermediate, or normal metabolizer to VKORC1. The local record quotes the CPIC warfarin annotation: rs9923231 reference (C) and variant (T), and -1639 A/A as increased sensitivity. The dose is the Gage or IWPC algorithm using this genotype, CYP2C9*2 and *3, and clinical factors. Ancestry changes whether the genotype is used. That is a multi-gene calculation, not a VKORC1 phenotype.

## HLA-B and HLA-A

`official_guideline` as cited inside the local HLA-B record and inside the 2020 phenytoin guideline: HLA-B*15:02 carrier status is a risk class. Carbamazepine recommendations in the local file also branch on HLA-A*31:01. HLA-A is not its own gene record. A negative *15:02 result is meaningful only for the alleles the assay could detect. A two-field name is a group (document 43). *15:11 is a different allele and is not the *15:02 class.

## Genes without a retrieved assignment rule

SOD2, CAT, GPX1, IL6, TNF, NLRP3, CRP, MTHFD1, VDR, GC, LPL, ACTN3, FTO, PPARG, MTR, and MTRR had no phenotype calculus in the sources opened. GC isoform names are haplotypes (document 41).

NQO1, HLA-DRB1, HFE, FUT2, APOE beyond the isoform itself, F2, F5, PCSK9, CYP1A2, MCM6/LCT, COMT, MTHFR, AHCY, CBS, CYP1A1, GSTP1, GSTM1, GSTT1, and TP53 do not have a formal map that was read in this pass. Local activity words for CYP1A2, CYP1A1, GSTP1, GSTM1, and GSTT1 stay `local_unverified_rule`. APOE ε types are documented as haplotypes in documents 37 and 38. That documents the genotype, not a drug-label phenotype.
