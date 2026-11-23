# 36. NAT2 and DPYD resolution

Accessed 23 November 2026. Legacy names are kept. They are not silently replaced.

## NAT2

### Sources

- Hein et al., PharmVar GeneFocus: NAT2, Clin Pharmacol Ther, published 23 December 2025. PMC12997514. `https://pmc.ncbi.nlm.nih.gov/articles/PMC12997514/`
- Legacy arylamine N-acetyltransferase list, updated May 2024, marked as no longer updated: `https://nat.mbg.duth.gr/Human_NAT2_alleles.htm`
- CPIC NAT2 function workbook, Last-Modified 26 October 2026, already quoted in document 29.
- NAT2 was moved to PharmVar on 11 March 2024. The GeneFocus says a lookup table on the PharmVar gene page crosswalks names. That page was not opened, because the interactive PharmVar site does not return allele content. The GeneFocus table is the crosswalk that was read.

### Reference switch

NG_012246.1 and NM_000015.3 match NAT2*1.001. Historical X14672.1 matches NAT2*4.001. They differ at c.803 (rs1208). On the old reference, this site was often written c.803A>G. On NG_012246.1 the G is reference, so the variant is c.803G>A (p.Arg268Lys). The GeneFocus calls this variant switching: alleles that had been described as carrying 803A>G lost that variant, and other alleles gained c.803G>A.

### *6A and *7B

Status: **Partially resolved. Not an exact SNP-for-SNP identity.**

GeneFocus Table 1:

- Haplotypes with c.590G>A and c.803G>A, and no extra nonsynonymous variant, are PharmVar *6. The text says this includes former *6A, *6B, *6D, *6E, and *6L.
- Haplotypes with c.590G>A and no other nonsynonymous variant are *34, formerly *6C.
- Haplotypes with c.803G>A and c.857G>A, and no extra nonsynonymous variant, are PharmVar *7, including former *7A and *7B.
- c.857G>A alone is *40, formerly *7C.

The legacy page lists:

- NAT2*6A as c.282C>T (rs1041983, p.Tyr94=) plus c.590G>A (rs1799930, p.Arg197Gln). It does not list c.803 on that row.
- NAT2*7B as c.282C>T plus c.857G>A (rs1799931, p.Gly286Glu). It does not list c.803 on that row.
- NAT2*7A as c.857G>A alone.

The CPIC definition sheet read in document 29 defines *6 as 590G>A plus 803G>A, and *7 as 857G>A plus 803G>A, against *1. Synonymous c.282C>T is not in those core rows.

So:

- PharmVar’s expert statement puts the legacy names *6A and *7B into *6 and *7.
- The legacy SNP list and the current core list are not the same set of bases.
- A test that only saw c.590G>A, without c.803 and without phase, is compatible with *6 or with *34.
- A test that only saw c.857G>A is compatible with *7 or with *40.
- c.282C>T does not by itself choose the PharmVar star.

The local tokens *6A and *7B stay legacy designations. They are not rewritten as *6 and *7.

Clinical function of PharmVar *6 and *7 in the CPIC workbook is Decreased function, biochemical status Slow, evidence Definitive. That is an allele-function assignment. It is not a hydralazine dose. The GeneFocus and the CPIC hydralazine guideline also say decreased-function alleles are not further split for clinical function even though *6 and *5 can differ in enzyme assays.

### Other NAT2 tokens in GenomIQ

The local file uses *4, *5, and *6 as well as *6A and *7B. PharmVar *4 is c.803G>A relative to *1, and both *1 and *4 are increased function. *5 is c.341T>C. Those three match the CPIC core rows. *6 in the local file, if it means the PharmVar core, is not the same string as *6A.

## DPYD

### Sources

- Pratt et al., J Mol Diagn, accepted 21 May 2024, published online 17 July 2024. AMP genotyping recommendations. `https://www.jmdjournal.org/article/S1525-1578(24)00154-5/fulltext`
- AMP/CPIC slide table, August 2024: `https://cpicpgx.org/wp-content/uploads/2024/08/CPIC-AMP-DPYD-PGx-recommendations.pdf`
- CPIC 2013/2014 supplement, which still used an older *7 description: `https://files.cpicpgx.org/data/guideline/publication/fluoropyrimidines/2013/23988873-supplement.pdf`
- ClinPGx blog, Michelle Whirl-Carrillo, 9 July 2026: `https://blog.clinpgx.org/cpic-comment-on-pending-dpyd-guideline-update/`
- CPIC function workbook, 26 October 2026, activity 0.5 for the HapB3 rows (document 29).

PharmVar’s DPYD rule, as stated in the JMD paper: the gene is about 843 kb and recombines, so star haplotypes across the gene were rejected. Stars *2 through *13 are legacy names of single variants. Current description is HGVS on NM_000110.4. The live PharmVar DPYD grid was not opened.

### *7 and *8

Status: **Verified from authoritative secondary source** (AMP recommendations citing CPIC function and RefSeq). The interactive PharmVar page was not the source.

| Legacy name in GenomIQ | Current description | rs | Activity value in the AMP table | Clinical function in that table | Coordinates in that table |
|---|---|---|---|---|---|
| *7 | NM_000110.4:c.299_302del. The paper also notes the older writing c.295_298delTCAT. Protein p.Phe100Serfs*15 / p.Phe100fs | rs72549309 | 0 | No function | NG_008807.2:g.185642TCAT[1]; NC_000001.11:g.97740411ATGA[1] |
| *8 | NM_000110.4:c.703C>T, p.Arg235Trp | rs1801266 | 0 | No function | NG_008807.2:g.234284C>T; NC_000001.11:g.97691776G>A |

The 2014 CPIC supplement wrote *7 as c.302delTinsTCAT on NM_000110.3 and warned about strand. The 2024 AMP table is the later HGVS. Both are cited. The name *7 is the legacy label, not a haplotype of several exons.

The local tier-2 line already says c.295_298delTCAT (*7) and c.703C>T (*8). The gap was the reference sequence and the frameshift wording, which the AMP table supplies. Activity 0 is a CPIC function value quoted by AMP. It is not a new dose.

### *2A, *5, *9A, *13, c.2846A>T

Status: **Verified from the CPIC function workbook** (document 29) and consistent with the AMP tier table for the tier-1 variants.

- *2A = NM_000110.4:c.1905+1G>A, rs3918290, no function, activity 0.
- *13 = c.1679T>G, rs55886062, p.Ile560Ser, no function, activity 0.
- *5 = c.1627A>G, normal function, activity 1.0.
- *9A = c.85T>C, normal function, activity 1.0.
- c.2846A>T, decreased function, activity 0.5.

These are single-variant legacy stars or HGVS names, not multi-exon haplotypes.

### HapB3, 0.5 versus 0.75

Status: **Conflicting evidence.** The conflict is a version difference, not two different variants.

The October 2026 CPIC function workbook, and the AMP 2024 table, assign activity 0.5 and decreased function to:

- c.1129-5923C>G (rs75017182), and
- the pair c.1129-5923C>G with c.1236G>A (rs56038477), called HapB3.

The AMP paper says c.1236G>A is a tag. It is not in complete linkage with c.1129-5923C>G in every population. The intronic variant is the functional one they discuss. Using the synonymous variant alone can mis-assign the haplotype.

The ClinPGx blog of 9 July 2026, by a CPIC author, says the guideline still in development will assign allele value 0.75 to c.1129-5923C>G only. A heterozygote would then have activity score 1.75. The same note says the website and database stay at 0.5 until that guideline is published, and that 0.75 must not be copied onto other variants that currently share 0.5.

The local GenomIQ sentence that says 0.75 is the same announcement. It is not the value in the published function table. Both numbers refer to allele activity value, which is a CPIC functional concept, not a second molecular definition. The molecular definition of the causal variant remains c.1129-5923C>G on NM_000110.4.

No value is selected here. Until the announced guideline is published, the database value that was read is 0.5, and 0.75 is a stated future assignment.
