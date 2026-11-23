# 60. Incorrect phenotype correction register

Accessed 23 November 2026. Read-only. Nothing in `data/` was edited.

Baseline check against documents 54 and 59: 44 genes, 12 source files, 12 parser groups, 203 phenotype-class records, and 567 literature-association rows still match. Numbered `###` sections are 163, plus unnumbered genotype-table blocks. The figure 176 was not found as a count of those files. It is recorded here as a difference. It is not replaced by a new silent total.

This register covers every record that document 57 called `incorrect_local_classification`, then the additional integrity problems named in the task. A proposed disposition is not an edit.

## The 11 incorrect classifications

| ID | Locator | Original | What is wrong | Authoritative result | Issue type | Disposition | Specialist review |
|---|---|---|---|---|---|---|---|
| C01 | `data/group5_pharmaco.txt:34`, token `*2/*2`. Same claim at line 26 | Cell phenotype: Poor Metabolizer. Function: «Две сниженные / отсутствие функции» | `*2` is activity 0.5. `*2/*2` is 0.5+0.5 = 1 | Intermediate, CPIC phenytoin 2020 update. Earlier CPIC had called this poor | Phenotype | Split the cell in a future approved edit. Change only `*2/*2` to intermediate. Do not relabel the cell as a whole | No, for this bin. The 2020 table is the rule |
| C02 | same cell, token `*2/*3` | Poor Metabolizer | Not wrong | 0.5+0 = 0.5, poor | Phenotype | Leave this token as poor | No |
| C03 | same cell, token `*3/*3` | Poor Metabolizer | Not wrong | 0+0 = 0, poor | Phenotype | Leave this token as poor | No |
| C04 | `data/group5_pharmaco.txt:80`, token `*1/*17` | «Rapid / Ultra-rapid Metabolizer (RM/UM)» | One label for two classes | Rapid only. CPIC clopidogrel 2022 Table 1, PMID 35034351, file `https://files.cpicpgx.org/data/guideline/publication/clopidogrel/2022/35034351.pdf`. Same split in the 2020 PPI Table 1 | Phenotype | Split. `*1/*17` becomes rapid. Do not keep the combined label | No |
| C05 | same cell, token `*17/*17` | same combined label | Same | Ultrarapid only | Phenotype | Split. `*17/*17` becomes ultrarapid | No |
| C06 | same cell, risk text | «Риск кровотечений на клопидогреле». Bullet at line 69 says the same for `*17` | Explanatory text, not the phenotype name | 2022 Table 2 implication for ultrarapid and rapid: no association with higher bleeding risk. Standard dose if clopidogrel is considered | Clinical text | Remove this bleeding claim from phenotype use. Do not replace it with a dose sentence in this task | No, relative to Table 2. Any future dose text needs its own guideline row |
| C07 | `data/group5_pharmaco.txt:120`, token `*1/*41` | Intermediate Metabolizer, inside a cell with `*1/*4`, `*1/*5`, `*2/*4` | `*41` is 0.5 in the 2019 worked example and 0.25 in the CPIC function workbook last modified 26 October 2026. Scores 1.5 and 1.25 are both normal | Normal. Caudle et al. 2019, Clin Transl Sci, PMC6951851, Table 3 thresholds | Phenotype | Correct this token to normal. Leave the other three tokens intermediate. Do not flip the whole cell | No, for the bin. Record which activity value was used. Both give normal |
| C08 | `data/group5_pharmaco.txt:122`, `*1/*1xN` | Ultra-rapid Metabolizer | `xN` is not an integer. Some integer values would be ultrarapid and some would not | No phenotype | Phenotype and molecular | Do not assign a replacement phenotype. Mark `copy_number_unknown`. The ultrarapid label comes off phenotype use | No, to refuse the call. Yes, if a laboratory later supplies N and the duplicated allele |
| C09 | same cell, `*1/*2xN` | Ultra-rapid Metabolizer | Same | No phenotype | Phenotype and molecular | Same as C08. `*1` and `*2` are both activity 1, which still does not make an unknown N ultrarapid | Same as C08 |
| C10 | `data/group5_pharmaco.txt:212–214` | TT normal function; TC intermediate function; CC poor function | rs4149056 is not a diplotype. Intermediate is not a CPIC function word. `*5` and `*15` both carry 521C | CPIC statin guideline 2022, Table 1, PMC9035072: decreased and poor are diplotype classes. No intermediate class | Phenotype | Keep TT/TC/CC as a molecular observation of rs4149056 only. Remove the three function labels from phenotype use. Do not infer `*1/*5` or `*5/*5` | No, to stop the inference. Yes, before any future diplotype call |
| C11a | `data/group5_pharmaco.txt:220–221` | `*5/*5`, `*15/*15`, `*5/*15` written as equal to 521 CC; `*1/*5`, `*1/*15` written as equal to 521 TC | Equivalence is not in the genotype | Same 2022 table. `*15` also needs rs2306283 and phase | Molecular | Remove the equivalence. Do not leave the star names attached to a 521 genotype | No |
| C11 | `data/group3_vitamins.txt:882` | C282Y (+/-). Phenotype «Гетерозигота». Risk «Нет риска (при отсутствии второй мутации)» | «Нет риска» is a clinical claim | GeneReviews NBK1440, HFE-related hemochromatosis, read in task 49: some heterozygotes have elevated iron; complications are uncommon. Clinical disease is not assigned from genotype | Clinical text | Remove «нет риска». Do not write a replacement risk grade. Report the genotype only. Clinical iron phenotype stays indeterminate without iron studies | Yes, before any susceptibility sentence is restored |
| C12 | `data/group4_lipids.txt:59` | «носители E2 (C-аллель rs7412)» | ε2 is rs7412 T, with rs429358 T. rs7412 C is the reference base in ε3 and ε4 | NCBI Medical Genetics Summary, lecanemab and APOE, NBK605938, revised 25 November 2024. NM_000041.4. Documents 37–38 | Molecular and clinical text | Correct the allele identity in a future edit: do not call rs7412 C ε2. Do not change the five isoform rows. They match the two-site rule | No, for the base identity. Yes, before any statin-response sentence is attached to ε2 |

The task’s count of 11 is C01, C04, C05, C07, C08, C09, the three SLCO1B1 rows as one finding C10, C11, and C12. C02 and C03 are the neighboring tokens that must not be swept into C01. C06 and C11a are part of those same findings, separated so a phenotype error is not confused with a sentence error.

Neighboring tokens that are not incorrect: CYP2C19 `*1/*2`, `*1/*3`, and `*2/*17` are intermediate and stay intermediate. The function sentence «одна нормальная + одна сниженная» does not describe `*2/*17`. That is a function-text fix on an otherwise valid phenotype, not a reason to relabel `*1/*2` or `*1/*3`. CYP2D6 `*1/*4`, `*1/*5`, and `*2/*4` stay intermediate.

## What can be corrected from text already stored

C01, C04, C05, C07, and C12. The genotype tokens and the published rules are enough. No new assay is required to say what the label should have been. C07 does not need a choice between 0.25 and 0.5.

## What must not be given a replacement phenotype

C08 and C09 stay `copy_number_unknown`. C10 stays a single-variant observation. C11 stays genotype-only. C06 is deleted as a claim, not replaced by a bleeding or a no-bleeding recommendation in the knowledge base during this task. The guideline implication is the evidence that the local sentence is wrong. Writing a new recommendation is out of scope.

## Additional incorrect or contradictory records

These were not in the 11. They are not given a fabricated correct phenotype.

| Locator | Original | Problem | Disposition | Issue type |
|---|---|---|---|---|
| `data/group8_onco.txt:289` | Genotype cell `CC (Pro/Pro)`; phenotype cell `Arg/Arg (по белку)` | The two cells name opposite residues. rs1042522 protein HGVS was not in documents 37–43 | Remove both protein labels from phenotype use. Do not choose Pro or Arg. `ambiguous_variant` until the transcript strand is cited | Molecular |
| `data/group8_onco.txt:291` | Genotype cell `GG (Arg/Arg)`; phenotype cell `Pro/Pro (по белку)` | Same contradiction | Same | Molecular |
| `data/group8_onco.txt:321` | «носители GG (Pro/Pro)» | A third pairing, agreeing with the phenotype cell of line 291 and disagreeing with its genotype cell | Do not use this sentence to break the tie | Clinical text |
| `data/group8_onco.txt:315–316` | CC called Pro/Pro; GG called Arg/Arg | Agrees with the genotype cells and disagrees with line 321 | Same refusal | Clinical text |
| `data/group3_vitamins.txt:20–21` and `:898–907` | Increased methotrexate toxicity for A-carrying genotypes | Contradicts the next row | `evidence_conflict` inside the local file. Do not pick a direction | Clinical text |
| `data/group3_vitamins.txt:27` | rs2236225 AA+AG «Защита от токсичности» | The opposite direction, PharmGKB level 3 wording | Same. Retain both only as conflicting local citations, not as a phenotype | Clinical text |
| `data/group5_pharmaco.txt:167–168` | AC and CC called slow | Contradicts line 174, which calls AC intermediate | Remove both metabolizer words from phenotype use. Do not choose slow or intermediate. CYP1A2 has no CPIC phenotype table; the allele file was HTTP 404 | Phenotype |
| `data/group5_pharmaco.txt:174` | AC «Промежуточный метаболизатор» | The other side of the same contradiction | Same | Phenotype |
| `data/group4_lipids.txt:42` | rs7412 C allele, reduced LDL-C response to statins, level 2B | This row does not say ε2. Line 59 then equates ε2 with that C allele | Keep line 42 as an association about the C allele only. Do not let line 59 rename it to ε2. The study PDF was not re-opened | Clinical text |
| `data/group4_lipids.txt:26` | «rs7412 (E2/E3)» | Does not assign C or T | No change. It is not evidence for line 59 | Molecular |
| `data/group4_lipids.txt:62–63` | «носители E2» for fenofibrate and ritonavir | The matching pharmacogenomics rows name rs7412 without an allele or an isoform | Do not inherit the C=ε2 error. `requires_specialist_review` before those sentences are treated as isoform claims | Clinical text |

## Evidence not used to force a correction

The July 2026 DPYD note of allele value 0.75 remains unpublished. It is not a correction to the local activity-score rows, which still use 0.5. The May 2026 TPMT sentence in `data/group9_TPMT.txt:27` was not re-retrieved. It is not used to move possible-intermediate diplotypes.

Sources for the 11 are the ones named in the table. Access date for this register is 23 November 2026. Page-level quotes for Table 1 and Table 2 of the 2022 clopidogrel guideline were read from the CPIC PDF in task 49. The phenytoin 2020 activity-score statement was read in tasks 44–45. GeneReviews and the APOE summary were read in tasks 44–49.
