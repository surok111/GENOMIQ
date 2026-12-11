# 29. Allele definitions by gene

Date: 23 November 2026.

Molecular definition and function are separate. Activity values and the words “Normal function”, “No function”, “Decreased function”, and “Increased function” are CPIC clinical-function assignments from the 26 October 2026 function workbooks. They are not doses.

Blank cells in a CPIC definition sheet mean “same as the reference row” for that column. The reference row is the row that fills the variant columns: `*1` for CYP2C9, CYP2D6, SLCO1B1, TPMT, and NAT2; `*38` for CYP2C19; `Reference` for DPYD; `rs9923231 reference (C)` for VKORC1.

Only alleles named in GenomIQ, plus the CYP2C19 `*38` reference row required to read `*1`, are written out. Each workbook has more alleles. Count of allele rows read from the definition sheets: CYP2C9 94, CYP2C19 49, CYP2D6 184, SLCO1B1 47, DPYD 84, TPMT 49, NAT2 59, VKORC1 2. Absence of an allele from this document is not absence from the workbook.

PharmVar’s website did not return these rows. The source for every table below is the CPIC workbook URL in document 31.

## CYP2C9

Reference sequences on the sheet: NG_008385.2, NP_000762.2, NC_000010.11 (GRCh38.p2).

| Allele | Core variant against `*1` | rs | Protein effect on the sheet | Clinical function | Activity | Evidence strength |
|---|---|---|---|---|---|---|
| `*1` | none (reference) | — | — | Normal function | 1.0 | sheet leaves strength blank on this row |
| `*2` | 3608C>T | rs1799853 | p.R144C | Decreased function | 0.5 | Definitive |
| `*3` | 42614A>C | rs1057910 | p.I359L | No function | 0.0 | Definitive |
| `*5` | 42619C>G | rs28371686 | p.D360E | Decreased function | 0.5 | Strong |

Biochemical status for `*3` is Decreased function. Clinical status is No function. Those two columns are not the same assignment. GenomIQ has the star names and no NG accession, no activity value, and no suballele.

## CYP2C19

Reference sequences: NG_008384.3, NP_000760.1, NC_000010.11 (GRCh38.p2). The filled reference row is `*38`, not `*1`.

| Allele | Core variants against `*38` | rs | Effect on the sheet | Clinical function | Evidence strength |
|---|---|---|---|---|---|
| `*38` | none | — | — | Normal function | file text `Definitve` |
| `*1` | 80161A>G | rs3758581 | p.I331V | Normal function | `Definitve` |
| `*2` | 19154G>A | rs4244285 | splicing defect | No function | `Definitve` |
| `*3` | 17948G>A and 80161A>G | rs4986893 and rs3758581 | p.W212X and p.I331V | No function | `Definitve` |
| `*17` | -806C>T and 80161A>G | rs12248560 and rs3758581 | expression, p.I331V | Increased function | Definitive |

`*2` also has ambiguous bases in three other columns. Those mark suballele differences. They were not expanded to `*2.001` style names. GenomIQ lists `*1`, `*2`, `*3`, and `*17` and does not mention `*38` or p.I331V. Calling local `*1` “the reference sequence” would disagree with this workbook.

## CYP2D6

Reference sequences: NG_008376.4, NP_000097.3, NC_000022.11 (GRCh38.p2).

| Allele | Core variants against `*1` | rs | Effect on the sheet | Clinical function | Activity | Evidence strength |
|---|---|---|---|---|---|---|
| `*1` | none | — | — | Normal function | 1.0 | blank on the row |
| `*2` | 2851C>T and 4181G>C | rs16947 and rs1135840 | p.R296C and p.S486T | Normal function | 1.0 | Moderate |
| `*3` | 2550delA | rs35742686 | p.R259fs | No function | 0.0 | Limited |
| `*4` | 1847G>A | rs3892097 | splicing defect | No function | 0.0 | Strong |
| `*5` | no nucleotide cell differs from `*1` | — | — | No function | 0.0 | file text `Definitve` |
| `*41` | 1662G>C, 2851C>T, 2989G>A, 4181G>C | rs1058164, rs16947, rs28371725, rs1135840 | splicing defect at 2989G>A | Decreased function | 0.25 | Strong |

`*4` has 19 additional ambiguous columns. The single unambiguous core change in the row is 1847G>A. Older papers number this site 1846G>A. This pass did not open a PharmVar numbering note, so both numbers are not reconciled here. The workbook’s number is 1847G>A.

`*5` has clinical function and no breakpoint in the SNP grid. The structural definition is incomplete in the table that was read.

Copy number is a separate column of the function workbook: `*1x2` activity 2.0, increased function, evidence Limited; `*1x≥3` activity ≥3.0, increased function, Limited; `*2x2` and `*2x≥3` are increased function. GenomIQ writes `*1/*1xN` and `*1/*2xN` without an integer N. `xN` is not one of those rows.

`*3` also has an ambiguous base at one other column. Hybrids such as `*13+*1` and `*36+*10` exist in the function workbook and do not appear in GenomIQ.

## SLCO1B1

Reference sequences: NG_011745.1, NP_006437.3, NC_000012.12.

| Allele | Core variants against `*1` | rs | Protein effect | Biochemical status | Clinical function | Evidence |
|---|---|---|---|---|---|---|
| `*1` | none | — | — | — | Normal function | Definitive |
| `*5` | 37041T>C | rs4149056 | p.V174A | — | No function | Definitive |
| `*15` | 35230A>G and 37041T>C | rs2306283 and rs4149056 | p.N130D and p.V174A | Decreased function | No function | Definitive |
| `*23` | 31202G>A | rs373327528 | p.G71R | Decreased function | No function | Limited |

rs4149056 defines `*5` and is also one of the two variants in `*15`. A lone 521C call does not decide between them. GenomIQ uses both the rs id and the star names in different rows. The biochemical and clinical columns disagree in wording for `*15` and `*23` (decreased versus no function). Both are copied here. Neither is a dose.

## DPYD

Reference sequences: NG_008807.2, NP_000101.2, NC_000001.11. The allele key is the HGVS string.

| Allele row | Activity | Clinical function | Evidence |
|---|---|---|---|
| Reference | 1.0 | Normal function | blank |
| c.85T>C (`*9A`) | 1.0 | Normal function | Strong |
| c.1627A>G (`*5`) | 1.0 | Normal function | Strong |
| c.1679T>G (`*13`) | 0.0 | No function | Moderate |
| c.1905+1G>A (`*2A`) | 0.0 | No function | Strong |
| c.2846A>T | 0.5 | Decreased function | Strong |
| c.1129-5923C>G | 0.5 | Decreased function | Strong |
| c.1129-5923C>G, c.1236G>A (HapB3) | 0.5 | Decreased function | Strong |

GenomIQ already writes several of these HGVS strings and the stars `*2A`, `*5`, `*9A`, and `*13`. It also writes `*7` and `*8`. Those two strings are not row names in the function sheet that was scanned. Their molecular definition is unresolved. The NG accession is not in the knowledge base. Activity values are not stored as data. A July 2026 note in the local DPYD file about HapB3 activity 0.75 was not in the 26 October 2026 function row, which still shows 0.5. Both figures are recorded. This pass does not pick a winner.

## TPMT

Reference sequences: NG_012137.3, NP_000358.1, NC_000006.12.

| Allele | Core variant against `*1` | rs | Protein effect | Clinical function | Evidence |
|---|---|---|---|---|---|
| `*1` | none | — | — | Normal function | Definitive |
| `*2` | 238G>C | rs1800462 | p.A80P | No function | Definitive |
| `*3B` | 460G>A | rs1800460 | p.A154T | No function | Definitive |
| `*3C` | 719A>G | rs1142345 | p.Y240C | No function | Definitive |
| `*3A` | 460G>A and 719A>G | rs1800460 and rs1142345 | p.A154T and p.Y240C | No function | Definitive |
| `*4` | 626-1G>A | rs1800584 | splice | No function | Strong |
| `*6` | 539A>T | rs75543815 | p.Y180F | No function | Moderate |
| `*9` | 356A>C | rs151149760 | p.K119T | Uncertain function | Inadequate |
| `*12` | 374C>T | rs200220210 | p.S125L | Uncertain function | Inadequate |

`*3A` is the combination of the `*3B` and `*3C` variants, not a third nucleotide. `*9` and `*12` are listed in GenomIQ annotations. Their clinical function in this workbook is uncertain, not no function. The knowledge base does not store that distinction.

## NAT2

Reference sequences: NG_012246.1, NP_000006.2, NC_000008.11.

| Allele | Core variants against `*1` | rs | Protein effect | Biochemical status | Clinical function | Evidence |
|---|---|---|---|---|---|---|
| `*1` | none | — | — | Rapid | Increased function | Definitive |
| `*4` | 803G>A | rs1208 | p.R268K | Rapid | Increased function | Definitive |
| `*5` | 341T>C | rs1801280 | p.I114T | Slow | Decreased function | Definitive |
| `*6` | 590G>A and 803G>A | rs1799930 and rs1208 | p.R197Q and p.R268K | Slow | Decreased function | Definitive |
| `*7` | 857G>A and 803G>A | rs1799931 and rs1208 | p.G286E and p.R268K | Slow | Decreased function | Definitive |

GenomIQ says `*6A` and `*7B`, not `*6` and `*7`. The workbook has no `*6A` or `*7B` row. Legacy names often add further SNPs, including c.282C>T, that are not the core rows above. This pass did not open the legacy haplotype paper, so `*6A` is not recorded as identical to `*6`, and `*7B` is not recorded as identical to `*7`.

`*4` is not the reference row. It differs from `*1` by 803G>A and both are increased function. Biochemical “Rapid” and clinical “Increased function” are the workbook’s two columns.

## VKORC1

Definition workbook only. Function workbook: HTTP 404.

| Row | Variant | rs | Region on NP_076869.1 | NG_011564.1 | NC_000016.10 |
|---|---|---|---|---|---|
| rs9923231 reference (C) | -1639G | rs9923231 | 5' region | g.3588G | g.31096368C |
| rs9923231 variant (T) | -1639A | rs9923231 | 5' region | g.3588A | g.31096368T |

There is no clinical-function term such as “no function” in a function workbook for this variant. It is a warfarin-sensitivity marker. GenomIQ’s C/C, C/T, and T/T rows match these two alleles and do not cite NG_011564.1. Stars printed near VKORC1 in the local file are CYP2C9 alleles. The local file already says VKORC1 `*2` and `*3` were not found.

## HLA-B and HLA-DRB1

System: IPD-IMGT/HLA, not PharmVar. Fields that matter are the gene, the allele digits, the resolution (two-field `*15:02` versus three-field `*15:02:01`), and expression suffixes. GenomIQ uses two-field names.

The allele page `https://www.ebi.ac.uk/ipd/imgt/hla/alleles/allele/?allele=B*15:02:01` returned HTML that does not contain `15:02`. Sequence, G-group, and P-group were not read. `*15:02`, `*15:11`, HLA-A `*31:01`, and HLA-DRB1 `*07:01` remain nomenclature-only. The long DRB1 list in group 2 was not looked up allele by allele.

## CYP1A1 and CYP1A2

CPIC allele-definition URLs for both genes returned HTTP 404. PharmVar HTML did not list them. CYP1A1 `*2A`, `*2B`, and `*2C` stay legacy local names without a retrieved definition. CYP1A2 is stored as rs762551. dbSNP esummary confirms rs762551 is CYP1A2. No HGVS and no star assignment were taken from that summary.

## GC, APOE, and the single-variant genes

GC `*1F`, `*1S`, and `*2` are isoform names in the local file, tied there to rs7041 and rs4588. No isoform reference was opened.

APOE E2, E3, and E4 are two-SNP haplotypes of rs429358 and rs7412. dbSNP confirms both ids are APOE records. The phase rule that turns the two unphased SNPs into an isoform was not re-derived from a nomenclature paper in this pass. The local table already prints the combined genotypes it uses.

For the remaining genes the knowledge base uses an rs id, a protein nickname, or a present/null label. dbSNP esummary confirmed the anchor rs on the expected gene where document 31 lists it. The esummary did not supply a reference sequence. Aggregated clinical-significance labels from that call conflict inside single rs records (for example F5 rs6025 returns both pathogenic and benign strings). Those labels are not allele-function assignments and are not repeated here as GenomIQ classifications.

Genes in that set: SOD2, CAT, GPX1, NQO1, IL6, TNF, NLRP3, CRP, MTHFD1, VDR, HFE, FUT2, F2, F5, LPL, PCSK9, ACTN3, MCM6/LCT, COMT, FTO, PPARG, MTHFR, MTR, MTRR, AHCY, CBS, GSTP1, GSTM1, GSTT1, TP53.

MTHFR C677T and A1298C, AHCY Y328C, and CBS 844ins68 do not carry an rs id on the genotype row. Only C677T was tied to rs1801133 by the dbSNP call. Y328C and 844ins68 were not given an rs id in this pass.

GSTM1 and GSTT1 nulls are gene-content alleles. No copy-number breakpoint or assay definition was retrieved.

## Co-genes that are not records

NUDT15 and ABCG2 have CPIC definition and function workbooks. They were not transcribed, because they are not among the 44 records. CYP4F2 has a definition workbook and no function workbook (HTTP 404). Document 30 records them as external tables the current gene list does not contain. No allele from those files was added to a GenomIQ gene.
