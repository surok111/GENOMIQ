# 46. Phenotype conflicts and gaps

Accessed 23 November 2026. Both values are kept. A later announcement is not treated as the current rule unless it is published as the rule.

## Version changes that are already settled

**CYP2C9 *2/*2.** `official_guideline`. The 2020 phenytoin update says this diplotype, activity score 1, is intermediate metabolizer. The same paper says the earlier translation was poor metabolizer. The current rule is intermediate. The local group5 row still says *2/*2, *2/*3, and *3/*3 are poor metabolizer. *2/*3 (score 0.5) and *3/*3 (score 0) match the current poor-metabolizer bin. *2/*2 does not.

**CYP2D6 score of 1.** `official_guideline`. Before the 2019 consensus, CPIC called activity score 1–2 normal metabolizer, so *1/*4 was normal. The consensus calls greater than 0 and less than 1.25 intermediate, so *1/*4 is intermediate. DPWG’s previous cut was also different: ultrarapid above 2.5, normal 1.5–2.5, intermediate 0.5–1. The joint consensus replaced both. The local *1/*4, *1/*5, and *2/*4 rows match the consensus, not the pre-2019 CPIC map.

## Conflicts that are not settled

**DPYD HapB3 activity value.** `official_database_assignment` on 26 October 2026 is 0.5 for c.1129-5923C>G and for the HapB3 pair. `published_research` / author note of 9 July 2026 says 0.75 will be assigned to c.1129-5923C>G when the next guideline is published, and that the database stays at 0.5 until then. A heterozygote would move from activity score 1.5 to 1.75 if 0.75 were adopted. Both 1.5 and 1.75 sit in the current intermediate bin of 1 or 1.5 only if the bin edges stay put. The announcement does not say the bin edges will change. The value itself is unpublished. Status for this item: `conflicting`.

**DPYD compound genotypes, CPIC versus DPWG.** CPIC assigns activity score 1 or 0.5, and a phenotype, to two decreased-function alleles and to one decreased plus one no-function allele. The DPWG table that was opened does not assign a score to those genotypes and says phenotyping is required. Two no-function alleles are score 0 in both. One decreased allele is 1.5 in the DPWG table and can be 1.5 in CPIC. This is an organizational conflict, not a version note inside one organization.

**CYP2D6*41 activity value.** The 2019 consensus example calculates *1/*41 as 1.5, which uses 0.5 for *41. The October 2026 function workbook assigns *41 the value 0.25. *1/*41 is then 1.25. Both 1.5 and 1.25 are normal metabolizer under the consensus thresholds. *41/*41 changes from 1.0 (intermediate on the consensus map) at value 0.5 to 0.5 (still intermediate) at value 0.25. The local row calls *1/*41 intermediate. That matches neither 1.5 nor 1.25.

**NAT2 category names.** The 2025 CPIC table has rapid, intermediate, poor, and indeterminate. It has no normal metabolizer. The legacy words rapid and slow acetylator are printed beside the new terms. The local table calls *1/*1 and *4/*4 both “быстрые” and “нормальная скорость.” Rapid matches the guideline. Normal speed does not, because CPIC’s increased-function alleles are the top class, not a normal class.

**SLCO1B1 words.** CPIC uses decreased function and poor function. The local rows say intermediate function and poor function for 521 TC and CC. Intermediate is a metabolizer word. Decreased is the transporter word. A 521 TC result is also not automatically *1/*5.

## Local rows that cannot take the authoritative label

| Local row | Why it does not match |
|---|---|
| CYP2C9 *2/*2 as poor metabolizer | Current CPIC activity score 1 is intermediate. |
| CYP2D6 *1/*41 as intermediate | Consensus examples and the 0.25 value both land on normal (1.5 or 1.25). |
| CYP2D6 *1/*1xN and *1/*2xN as ultrarapid | Ultrarapid requires a score above 2.25. N is not an integer in the local token. A duplicated no-function allele is not ultrarapid. |
| CYP2C19 *1/*17 and *17/*17 in one rapid/ultrarapid row | CPIC separates rapid (*1/*17) and ultrarapid (*17/*17). |
| SLCO1B1 521 TT / TC / CC as normal, intermediate, and poor function | 521 does not distinguish *5 from *15. *1/*14 is normal function and does not depend on 521. The CPIC middle class is decreased function. |
| NAT2 *6A and *7B used as if they were *6 and *7 | Document 36: the legacy SNP lists are not the current cores. |
| NAT2 *1/*1 described as normal speed | CPIC calls two increased-function alleles rapid. |
| DPYD HapB3 if read as activity 0.75 | The published table that was read still says 0.5. |
| TPMT phenotype used as the whole thiopurine class | The 2025 guideline also assigns a NUDT15 phenotype. NUDT15 is not stored. |
| CYP1A2 AA, AC, CC as fast, intermediate, and slow metabolizer | No CPIC or DPWG map was retrieved. |
| CYP1A1 *2A/*2A and *2B/*2B as increased activity | The legacy nomenclature page does not give a diplotype phenotype. *2A’s activity cell is blank. |
| GSTM1 and GSTT1 null/null as a toxicity class | The molecular state is copy number. No phenotype scale was retrieved, and a failed assay is not null. |
| AHCY Y328C as a deficiency allele | The retrieved variant at residue 328 is p.Tyr328Asp. |
| VKORC1 T/T as if it were a single-gene phenotype | It is one input to a CYP2C9-plus-clinical-factor algorithm. |

## Rules that need inputs GenomIQ does not store

- CYP2D6 integer copy number, hybrid identity, and which allele is duplicated.
- CYP2C19 separation of rapid from ultrarapid, and uncertain-function alleles that become indeterminate or likely poor.
- SLCO1B1 phase, so that 521C can be *5 or *15, plus *14 if increased function is in the test.
- NAT2 c.803 and c.282 before a legacy *6A or *7B is placed on the 2025 map.
- DPYD phase when two variants are present, and a statement of which sites were tested before activity score 2 is used.
- TPMT uncertain alleles *9 and *12, and the NUDT15 diplotype.
- HLA two-field versus four-field identity, and HLA-A*31:01 as a separate carrier result.
- APOE phase of rs429358 and rs7412.
- HFE phase of C282Y and H63D, if a compound-heterozygote class is ever used. That class was not retrieved here.
- GSTM1 and GSTT1 measured copy number and an internal control.

## Missing molecular definitions that block a phenotype

From documents 39–43, a phenotype rule cannot be applied where the allele itself is still undefined: CYP1A1 current downstream HGVS and *2B phase, AHCY Y328C, CBS on NM_000071.3, CYP2D6*83 switch, GSTM1 and GSTT1 breakpoints, and every rs whose transcript was not opened. Those gaps are listed in document 39. They remain phenotype gaps because function is not inferred from an unfinished molecular identity.

## What was not retrieved

DPWG full guidelines other than the DPYD activity-score table and the historical CYP2D6 cuts inside the 2019 consensus paper were not opened. FDA phenotype definitions were not re-read from label PDFs in this pass. Absence of those files is not evidence that they contain no rule. PharmVar’s interactive allele grid remained inaccessible; allele function used here is the CPIC workbook and the papers above, not a fresh PharmVar export.
