# 28. Allele-definition inventory

Date: 23 November 2026.

This inventory covers every current gene record. It does not add alleles to the knowledge base.

## Recount

Read from `data/parsed_knowledge_base_clean.json` and `data/group*.txt` on this date:

| Object | Count |
|---|---|
| Source files | 12 |
| Parser groups | 12 |
| Gene records | 44 |
| Sections | 176 |
| Genotype-table rows | 291 |
| Pharmacogenomic-table rows | 497 |

`LCT` remains an alias on the `MCM6 / LCT` record. It is not a 45th gene.

## What an allele is in this audit

| Concept | Meaning here | Where GenomIQ puts it |
|---|---|---|
| Gene | HGNC symbol of the record | Header |
| Variant | A sequence change at a site | Often only an rs id or a letter pair |
| Allele | A named haplotype or a single defined variant used as a unit | Star token, HLA token, or one rs genotype |
| Haplotype | Phased combination that defines an allele | Not stored as phase |
| Diplotype | Two alleles | Strings such as `*1/*2` or `C/T` |
| Star group | `*4` as a group | The token only |
| Suballele | `*4.001` and similar | Absent |
| HLA allele | IPD-IMGT/HLA name | `*15:02`, `*07:01`, plus a long DRB1 list in prose |
| Copy-number allele | Duplication, deletion, hybrid | `*1xN`, `*5`, GSTM1/GSTT1 null, as labels |

A star token in the parser output is not always an allele. The same regular expression also hits OMIM numbers such as `*115500`. Those are not alleles and are ignored below.

## Nomenclature by gene

PharmVar-style star alleles, with a CPIC definition workbook retrieved:

| Gene | File | Allele names in the knowledge base | System |
|---|---|---|---|
| CYP2C9 | group5 | `*1`, `*2`, `*3`, `*5` | CPIC/PharmVar star. Suballeles not in the file. |
| CYP2C19 | group5 | `*1`, `*2`, `*3`, `*17` | CPIC/PharmVar star. The workbook’s reference row is `*38`, which the knowledge base does not mention. |
| CYP2D6 | group5 | `*1`, `*2`, `*3`, `*4`, `*5`, `*41`, and `*1xN` / `*2xN` | Star plus copy number. `xN` is not a CPIC allele name. CPIC writes `*1x2` and `*1x≥3`. |
| SLCO1B1 | group5 | `*1`, `*5`, `*15`, `*23`, and rs4149056 | Star haplotypes. `*5` and `*15` both carry rs4149056 and are not the same haplotype. |
| DPYD | group9 | `*2A`, `*5`, `*7`, `*8`, `*9A`, `*13`, plus HGVS | CPIC’s table is HGVS-first, with a legacy star in parentheses for some rows. |
| TPMT | group9 | `*1`, `*2`, `*3A`, `*3B`, `*3C`, `*4`, `*6`, `*9`, `*12` | Star. `*3A` is a haplotype of the `*3B` and `*3C` variants. |
| NAT2 | group8 | `*4`, `*5`, `*6`, `*6A`, `*7B` | CPIC star table uses `*1`, `*4`, `*5`, `*6`, `*7`. It has no rows named `*6A` or `*7B`. |

rs or specialist names, no CPIC allele-definition workbook (HTTP 404 or not a star gene):

| Gene | File | What the file actually uses |
|---|---|---|
| SOD2 | group1 | rs4880 and letter genotypes. A `*2` mention is not a retrieved PharmVar allele. |
| CAT | group1 | rs1001179 and related rs ids. |
| GPX1 | group1 | rs1050450. A local `*2` is not in a CPIC allele table. |
| NQO1 | group1 | rs1800566. A local `*2` is not in a CPIC allele table. |
| IL6 | group2 | rs1800795 and other rs ids in prose. |
| TNF | group2 | rs1800629 and other rs ids. |
| HLA-DRB1 | group2 | IPD-IMGT/HLA names. The genotype table uses `*07:01`. Dozens of other DRB1 names appear in prose. |
| NLRP3 | group2 | rs ids and protein names such as Q705K. |
| CRP | group2 | rs1205 and other rs ids. |
| MTHFD1 | group3 | rs2236225. |
| VDR | group3 | rs1544410, rs731236, rs2228570, and other rs ids. |
| GC | group3 | Isoform names `*1F`, `*1S`, `*2` plus rs7041 and rs4588. This is a protein-isoform nomenclature, not PharmVar. The isoform paper was not opened. |
| HFE | group3 | C282Y (rs1800562), H63D (rs1799945), and other rs ids. |
| FUT2 | group3 | rs601338 and other rs ids. Secretor/non-secretor is a phenotype label. |
| APOE | group4 | Isoforms E2, E3, E4 from rs429358 and rs7412. A two-site haplotype, not a star allele. |
| F2 | group4 | rs1799963 (G20210A) and rs5896. |
| F5 | group4 | rs6025 (Leiden). |
| LPL | group4 | rs328 (S447X) and other named variants. |
| PCSK9 | group4 | rs11591147 (R46L) and rs505151 (E670G). |
| CYP1A2 | group5 | rs762551 genotypes AA, AC, CC. CPIC allele-definition file: HTTP 404. The file does not use `*1F`. This audit does not rename it. |
| ACTN3 | group6 | rs1815739 (R577X). |
| MCM6 / LCT | group6 | rs4988235. The variant sits in MCM6 and is used for the LCT persistence trait. One record, two symbols. |
| COMT | group6 | rs4680 (Val158Met). |
| FTO | group6 | rs9939609. |
| PPARG | group6 | rs1801282 (Pro12Ala). |
| MTHFR | group7 | C677T and A1298C. The parsed JSON did not store rs1801133 because the source cell does not write the rs id. dbSNP confirms rs1801133 is an MTHFR record. The knowledge base itself does not carry that id on the genotype row. |
| MTR | group7 | rs1805087. |
| MTRR | group7 | rs1801394. |
| AHCY | group7 | Y328C as a protein name. No rs id on the genotype row. |
| CBS | group7 | 844ins68 as an insertion name. |
| CYP1A1 | group8 | Legacy stars `*1`, `*2A`, `*2B`, `*2C`. CPIC allele-definition file: HTTP 404. |
| GSTP1 | group8 | rs1695 (Ile105Val). |
| GSTM1 | group8 | Present/null gene. A copy-number state, not a star allele. |
| GSTT1 | group8 | Present/null gene. |
| TP53 | group8 | rs1042522 (Pro72Arg) and other rs ids. |
| HLA-B | group9 | IPD-IMGT/HLA. Genotype cell `*15:02`. Prose also names `*15:11` and HLA-A `*31:01`. |
| VKORC1 | group9 | rs9923231 reference C and variant T. The file says VKORC1 star alleles `*2` and `*3` were not found. Stars `*2`, `*3`, `*5`, `*6`, `*8`, `*11` in that file are CYP2C9 alleles named inside the warfarin paragraph. |

## Research status

| Status | Meaning in this pass |
|---|---|
| CPIC table read | Core variant columns and clinical function were read for the named allele. |
| rs id confirmed | dbSNP esummary returned that rs on the expected gene. Coordinates were not taken. |
| Nomenclature only | The naming system is known. The sequence definition was not retrieved. |
| Unresolved name | The local token is not a row name in the table that was read. |

Every gene record has one of these statuses in document 32. No gene was left without a row.

## Separation that the knowledge base does not make

GenomIQ stores a genotype string and a sentence. It does not store:

- the variant set that defines the allele;
- the reference sequence accession and version;
- a suballele;
- a CPIC activity value;
- a biochemical function distinct from a clinical function.

Those objects, where a workbook supplied them, are recorded in document 29 as external findings. They are not recommendations and they are not phenotype algorithms.
