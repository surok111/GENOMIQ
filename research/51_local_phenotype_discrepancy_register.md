# 51. Local phenotype discrepancy register

Accessed 23 November 2026. Locations are the current knowledge-base text. Nothing in those files was edited.

Dispositions: retain the text as written; flag it; supersede only in a future approved update; specialist review. This document does not approve an update.

## Previously listed mismatches

| Local record | File | Authoritative assignment | Source and version | What the local value is | Can current molecular data fix it? | Still needed | Disposition |
|---|---|---|---|---|---|---|---|
| CYP2C9 *2/*2 grouped with *2/*3 and *3/*3 as poor metabolizer | `data/group5_pharmaco.txt`, genotype table, the PM row | *2/*2 is activity score 1, intermediate. *2/*3 is 0.5, poor. *3/*3 is 0, poor | CPIC phenytoin 2020 update | Outdated for *2/*2. The other two diplotypes in the same cell match the current poor bin | The star tokens are defined. The phenotype cell mixes two bins | A future edit would split the row. Not done here | Flag. Supersede *2/*2 only after an approved update |
| CYP2D6 *1/*41 inside the intermediate row with *1/*4, *1/*5, and *2/*4 | `data/group5_pharmaco.txt`, CYP2D6 IM row | *1/*4, *1/*5, and *2/*4 are score 1, intermediate. *1/*41 is 1.5 in the 2019 example and 1.25 if *41 is 0.25. Both are normal | Caudle 2019; CPIC function workbook 26 Oct 2026 | *1/*41 is incorrect relative to both values. The other three diplotypes match the consensus | *41’s variants were defined in document 29. The phenotype cell is wrong for that one diplotype | Do not wait on the 0.25 versus 0.5 question. Both call *1/*41 normal | Flag *1/*41. Specialist review is not required to see that it is outside the intermediate bin |
| CYP2D6 *1/*1xN and *1/*2xN as ultrarapid | `data/group5_pharmaco.txt`, UM row | Ultrarapid requires score >2.25 and an integer copy count. xN has no integer. A duplicated no-function allele is not ultrarapid | Caudle 2019; document 42 | Ambiguous. Ultrarapid is true for some integer N and false for others | No. The token does not contain N | Integer copy number and which allele is duplicated | Flag. Cannot be superseded from the stored string |
| CYP2C19 *1/*17 and *17/*17 in one rapid/ultrarapid row | `data/group5_pharmaco.txt`, CYP2C19 RM/UM row | *1/*17 rapid. *17/*17 ultrarapid | CPIC 2022 clopidogrel Table 1; CPIC 2020 PPI Table 1 | Ambiguous. Each diplotype is a real class. The shared label is not | The star names are defined. The row collapses them | A split row in a future update | Flag. Supersede only after approval |
| SLCO1B1 521 TC called intermediate function, TT normal, CC poor | `data/group5_pharmaco.txt`, SLCO1B1 genotype rows | Decreased function is the CPIC term for one no-function allele. Poor function is two no-function alleles. 521C is in *5 and *15 | CPIC statin guideline 2022, Table 1 | Unsupported term, and insufficient genotype | No. Phase and rs2306283 are absent | Diplotype, not the single rs | Flag. Do not map TC to decreased function automatically |
| NAT2 *1/*1 and *4/*4 described as normal speed, and also as rapid | `data/group8_onco.txt`, NAT2 genotype table | Two increased-function alleles are rapid. There is no normal class | CPIC hydralazine 2025, Table 1 | “Быстрые / Rapid acetylator” matches. “Нормальная скорость ацетилирования” does not | *1 and *4 are defined as increased function | The sentence, not the allele names | Flag the normal-speed wording |
| AHCY Y328C as a deficiency variant | `data/group7_folate.txt`, AHCY section | No cysteine allele at 328 was found. p.Tyr328Asp is NM_000687.4:c.982T>G | Document 41; ClinGen CA9820806 | Unsupported name. It is not a confirmed synonym of Y328D | No | Specialist review before any rename | Specialist review. Retain the local name |

## Additional mismatches found this pass

| Local record | File | Authoritative assignment | What the local value is | Disposition |
|---|---|---|---|---|
| NAT2 *6A/*6A, *6A/*7B, *7B/*7B called ultra-slow, with activity about 30% below ordinary slow | `data/group8_onco.txt`, the ultra-slow row | CPIC has one poor/slow class for two decreased-function alleles. No ultra-slow bin. *6A and *7B are not exact PharmVar cores | Unsupported class, and the allele names are legacy | Specialist review. Do not rename and do not score |
| CYP2C19 rapid/ultrarapid row says bleeding risk on clopidogrel | Same CYP2C19 row as above | 2022 Table 2 says ultrarapid and rapid metabolizers have no association with higher bleeding risk in that table’s implication cell | The phenotype collapse is already flagged. The bleeding sentence is a separate local claim | Flag. Do not treat it as the 2022 implication. No dose text is added here |
| CYP1A2 AA, AC, and CC as fast, intermediate, and slow metabolizer | `data/group5_pharmaco.txt`, CYP1A2 genotype table | No CPIC phenotype map. Allele file was HTTP 404 | local_unverified_rule | Retain as local text. Do not calculate |
| CYP1A1 *2A/*2A and *2B/*2B as increased activity | `data/group8_onco.txt`, CYP1A1 genotype rows | Legacy page defines the variants. It does not define those diplotype phenotypes. *2A’s activity cell is blank | Unsupported phenotype | Flag |
| GSTM1 and GSTT1 null/null as a toxicity class | `data/group8_onco.txt` | Copy number is the molecular result. No phenotype scale was retrieved. A failed assay is not null | Unsupported phenotype on a partial molecular class | Flag |
| TPMT normal metabolizer shown only as *1/*1 | `data/group9_TPMT.txt` | 2025 table also calls one normal plus one decreased allele, such as *1/*8, normal metabolizer | The stored *1/*1 row is correct. The table is incomplete, not wrong for that row | Flag the missing branch. Do not add *8 here |
| DPYD local note that HapB3 will be 0.75 | `data/group9_DPYD.txt` | Matches the July 2026 author note. The published value remains 0.5 | The note is accurate as a pending statement and misleading if read as the current score | Flag. Keep both values |

## Rows that match the current rule

These were re-read so they are not swept into the mismatch list.

- CYP2C9 *1/*1 normal; *1/*2, *1/*3, and *1/*5 intermediate, using *2 and *5 at 0.5 and *3 at 0.
- CYP2C9 *2/*3 and *3/*3 poor.
- CYP2C19 *1/*1 normal; *1/*2, *1/*3, and *2/*17 intermediate; *2/*2, *2/*3, and *3/*3 poor.
- CYP2D6 *1/*1, *1/*2, and *2/*2 normal; *1/*4, *1/*5, and *2/*4 intermediate; *4/*4, *4/*5, *5/*5, and *3/*4 poor.
- NAT2 *4/*5 and *4/*6 intermediate, and *5/*5, *6/*6, and *5/*6 slow, if those stars are the CPIC cores and not *6A.
- TPMT *1/*1 normal; *1/*2 and *1/*3 alleles intermediate; two no-function alleles poor.
- DPYD activity-score bins 2, 1 or 1.5, and 0 or 0.5, using allele value 0.5 for HapB3.
- VKORC1 C/C, C/T, and T/T as the two alleles of rs9923231. The sensitivity wording is a description, not a mismatched metabolizer class.
- HLA-B *15:02 as a carrier present or absent. It is not a metabolizer row.
