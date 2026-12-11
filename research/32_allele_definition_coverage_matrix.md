# 32. Allele-definition coverage matrix

Date: 23 November 2026.

One row per gene record. “Located” means a source opened in this pass contains that object. It does not mean GenomIQ stores it.

Source quality:

- **CPIC workbook** — definition or function xlsx downloaded 23 November 2026, Last-Modified 26 October 2026.
- **dbSNP summary** — esummary confirmed the rs id and gene only.
- **Nomenclature only** — naming system identified, sequence not read.
- **Local name only** — the token exists in GenomIQ and no external definition was retrieved.

| Gene | File | Nomenclature | Official definitions located | Defining variants located | Reference sequence | Function assignment | Structural allele | Missing | Source quality | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| SOD2 | group1 | rs / letter genotype | rs4880 exists | no HGVS | no | not taken from dbSNP blend | no | definition, transcript | dbSNP summary | partial |
| CAT | group1 | rs | rs1001179 exists | no | no | no | no | definition | dbSNP summary | partial |
| GPX1 | group1 | rs; local `*2` | rs1050450 exists | no | no | no | no | `*2` undefined | dbSNP summary | partial |
| NQO1 | group1 | rs; local `*2` | rs1800566 exists | no | no | no | no | `*2` undefined | dbSNP summary | partial |
| IL6 | group2 | rs | rs1800795 exists | no | no | no | no | other literature rs not checked | dbSNP summary | partial |
| TNF | group2 | rs | rs1800629 exists | no | no | no | no | other literature rs not checked | dbSNP summary | partial |
| HLA-DRB1 | group2 | IPD-IMGT/HLA | no sequence | no | no | no | no | `*07:01` sequence; prose allele list | nomenclature only | unresolved |
| NLRP3 | group2 | rs / protein name | no | no | no | no | no | Q705K not resolved to rs here | local name only | unresolved |
| CRP | group2 | rs | no anchor fetched | no | no | no | no | rs1205 not in the esummary batch | local name only | unresolved |
| MTHFD1 | group3 | rs | no | no | no | no | no | rs2236225 not in the esummary batch | local name only | unresolved |
| VDR | group3 | rs | no | no | no | no | no | BsmI/TaqI/FokI rs not re-fetched | local name only | unresolved |
| GC | group3 | isoform `*1F` `*1S` `*2` | no | no | no | no | no | isoform paper not opened | local name only | unresolved |
| HFE | group3 | protein nickname / rs | rs1800562 and rs1799945 exist | no HGVS | no | no | no | C282Y/H63D not given NM version | dbSNP summary | partial |
| FUT2 | group3 | rs | rs601338 exists | no | no | no | no | secretor label is a phenotype | dbSNP summary | partial |
| APOE | group4 | two-SNP isoform | rs429358 and rs7412 exist | no | no | no | no | phase rule not re-derived | dbSNP summary | partial |
| F2 | group4 | rs | rs1799963 exists | no | no | no | no | rs5896 not in the batch | dbSNP summary | partial |
| F5 | group4 | rs | rs6025 exists | no | no | no | no | dbSNP blend is not a class | dbSNP summary | partial |
| LPL | group4 | rs | rs328 exists | no | no | no | no | other named variants not fetched | dbSNP summary | partial |
| PCSK9 | group4 | rs | rs11591147 exists | no | no | no | no | E670G rs505151 not in the batch | dbSNP summary | partial |
| CYP2C9 | group5 | PharmVar/CPIC star | `*1` `*2` `*3` `*5` | yes | NG_008385.2, NP_000762.2, NC_000010.11 | yes, clinical and activity | no | suballeles; not stored in KB | CPIC workbook | confirmed |
| CYP2C19 | group5 | PharmVar/CPIC star | `*1` `*2` `*3` `*17` `*38` | yes | NG_008384.3, NP_000760.1, NC_000010.11 | yes | no | KB omits `*38` and p.I331V; suballeles | CPIC workbook | confirmed, with reference-allele conflict |
| CYP2D6 | group5 | star and copy number | `*1` `*2` `*3` `*4` `*41`; `*5` function only | yes except `*5` breakpoints | NG_008376.4, NP_000097.3, NC_000022.11 | yes, including x2 and x≥3 | `*5` deletion not sequenced here; hybrids exist in the workbook | `xN` is not a workbook row; 1846 vs 1847 | CPIC workbook | confirmed for SNP cores; structural incomplete |
| CYP1A2 | group5 | rs762551 | rs exists; CPIC definition file 404 | no | no | no | no | no star assigned | dbSNP summary | partial |
| SLCO1B1 | group5 | star and rs4149056 | `*1` `*5` `*15` `*23` | yes | NG_011745.1, NP_006437.3, NC_000012.12 | yes; biochemical ≠ clinical for `*15` and `*23` | no | lone 521C ≠ `*15` | CPIC workbook | confirmed |
| ACTN3 | group6 | rs | rs1815739 exists | no | no | no | no | R577X transcript | dbSNP summary | partial |
| MCM6 / LCT | group6 | rs in MCM6; LCT is an alias | rs4988235 exists on MCM6 | no | no | no | no | LCT is not a second gene | dbSNP summary | partial |
| COMT | group6 | rs | rs4680 exists | no | no | no | no | Val158Met transcript | dbSNP summary | partial |
| FTO | group6 | rs | rs9939609 exists | no | no | no | no | definition | dbSNP summary | partial |
| PPARG | group6 | rs | rs1801282 exists | no | no | no | no | Pro12Ala transcript | dbSNP summary | partial |
| MTHFR | group7 | nucleotide nickname | rs1801133 exists; not on the genotype row | no | no | no | no | A1298C not confirmed here | dbSNP summary | partial |
| MTR | group7 | rs | no | no | no | no | no | rs1805087 not in the batch | local name only | unresolved |
| MTRR | group7 | rs | no | no | no | no | no | rs1801394 not in the batch | local name only | unresolved |
| AHCY | group7 | protein nickname | no | no | no | no | no | Y328C not resolved | local name only | unresolved |
| CBS | group7 | insertion name | no | no | no | no | indel, undefined | 844ins68 not resolved | local name only | unresolved |
| CYP1A1 | group8 | legacy star | no; CPIC file 404 | no | no | no | no | `*2A` `*2B` `*2C` undefined | local name only | unresolved |
| NAT2 | group8 | CPIC star; local legacy names | `*1` `*4` `*5` `*6` `*7` | yes for those five | NG_012246.1, NP_000006.2, NC_000008.11 | yes | no | `*6A` and `*7B` are not row names | CPIC workbook | confirmed for CPIC names; legacy names unresolved |
| GSTP1 | group8 | rs | rs1695 exists | no | no | no | no | Ile105Val transcript | dbSNP summary | partial |
| GSTM1 | group8 | present / null | no | no | no | no | null not sequenced | breakpoint and assay | local name only | unresolved |
| GSTT1 | group8 | present / null | no | no | no | no | null not sequenced | breakpoint and assay | local name only | unresolved |
| TP53 | group8 | rs | rs1042522 exists | no | no | no | no | other TP53 rs not fetched | dbSNP summary | partial |
| DPYD | group9 | HGVS, legacy star in parentheses | rows listed in document 29 | yes for those HGVS keys | NG_008807.2, NP_000101.2, NC_000001.11 | yes | no | `*7` and `*8` not found; HapB3 0.5 vs local 0.75 | CPIC workbook | confirmed for named HGVS; two stars unresolved |
| HLA-B | group9 | IPD-IMGT/HLA | page did not contain `15:02` | no | no | no | no | sequence and resolution | nomenclature only | unresolved |
| TPMT | group9 | star haplotype | `*1` `*2` `*3A` `*3B` `*3C` `*4` `*6` `*9` `*12` | yes | NG_012137.3, NP_000358.1, NC_000006.12 | yes; `*9` and `*12` uncertain | no | KB does not store uncertain vs no function | CPIC workbook | confirmed |
| VKORC1 | group9 | rs9923231 C/T | both rows | yes, -1639G>A | NG_011564.1, NP_076869.1, NC_000016.10 | no function workbook (404) | no | clinical function term not assigned by CPIC allele-function file | CPIC definition only | confirmed as a variant, not as a function class |

## File and group coverage

| File | Group | Genes in the matrix |
|---|---|---|
| group1_detox.txt | Detoxification | SOD2, CAT, GPX1, NQO1 |
| group2_immune.txt | Immune | IL6, TNF, HLA-DRB1, NLRP3, CRP |
| group3_vitamins.txt | Vitamins | MTHFD1, VDR, GC, HFE, FUT2 |
| group4_lipids.txt | Lipids | APOE, F2, F5, LPL, PCSK9 |
| group5_pharmaco.txt | Pharmacogenetics | CYP2C9, CYP2C19, CYP2D6, CYP1A2, SLCO1B1 |
| group6_nutrigen.txt | Nutrigenetics | ACTN3, MCM6/LCT, COMT, FTO, PPARG |
| group7_folate.txt | Folate | MTHFR, MTR, MTRR, AHCY, CBS |
| group8_onco.txt | Oncology and carcinogen metabolism | CYP1A1, NAT2, GSTP1, GSTM1, GSTT1, TP53 |
| group9_DPYD.txt | DPYD | DPYD |
| group9_HLA-B.txt | HLA-B | HLA-B |
| group9_TPMT.txt | TPMT | TPMT |
| group9_VKORC1.txt | VKORC1 | VKORC1 |

44 rows. 12 files. No production file was edited.

## What “confirmed” excludes

A confirmed row still means the definition lives in the CPIC workbook, not in GenomIQ. Suballeles, full CYP2D6 hybrid structures, HLA sequences, and transcript-level HGVS for rs-only genes were not completed. The matrix is a status board, not a claim that allele knowledge for these genes is finished.

## Revision 23 November 2026

Documents 33–38 continue this matrix. The table above is unchanged. The cells below replace the status of the named gaps. They do not delete the earlier reading.

| Gene | Earlier cell | Revision status | Where |
|---|---|---|---|
| CYP2D6 | 1846 vs 1847 open; `xN` open; *5 breakpoints open | 1846/1847 verified as M33388 versus NG_008376 numbering of rs3892097. *5 is a whole-gene deletion; breakpoints are not universal. `xN` is still not *1x2 or *1x≥3. | 33, 34 |
| NAT2 | `*6A` and `*7B` unresolved | Partially resolved. PharmVar places former *6A in *6 and former *7A/B in *7 after the c.803 reference switch. Legacy SNP lists differ. Names are not renamed. | 36 |
| DPYD | `*7` and `*8` not found; HapB3 0.5 vs 0.75 | *7 and *8 verified as NM_000110.4 single variants. HapB3 remains conflicting: published activity 0.5, announced future 0.75 for c.1129-5923C>G only. | 36 |
| HLA-B | page did not contain 15:02; unresolved | Partially resolved. Release 3.66.0 lists B*15:02:01:01 as HLA00165 and many longer alleles. Sequence bases not read. | 35 |
| HLA-DRB1 | nomenclature only | Partially resolved at the same release. DRB1*07:01:01:01 is HLA00719. Other two-field tokens not extracted one by one. | 35 |
| APOE | phase rule not retrieved | ε2, ε3, and ε4 verified on NM_000041.4 from NCBI Medical Genetics Summaries and dbSNP build 157. | 37, 38 |
| MTHFR | A1298C not confirmed | C677T verified as NM_005957.5:c.665C>T, with two extra alleles at the same rs. A1298C still unread. | 38 |
| GC | isoform rules not retrieved | Supported by publication as rs7041/rs4588 haplotypes. Strand not locked on a RefSNP page. | 37 |
| CYP4F2 | not a gene record | Definition workbook exists; function workbook 404. Not added as a 45th gene. | 37 |
| GSTM1, GSTT1 | unresolved | Still no single breakpoint. | 37 |
| AHCY, CBS, CYP1A1 | unresolved | Still no authoritative definition in this pass. | 37 |
| Other rs-only rows | partial or unresolved | Unchanged, except that document 38 lists which rs pages were not opened. | 38 |

## Revision 23 November 2026, task 39

Documents 39–43. The tables above are unchanged.

| Item | Revision status | Where |
|---|---|---|
| CYP1A1 *2A, *2B, *2C | Partially verified. Legacy PharmVar page, frozen 2017, defines them. dbSNP build 157 maps rs1048943 to NM_000499.5:c.1384A>G and rs4646903 to a downstream variant. Current c.* number and *2B phase remain open. | 39, 40 |
| CYP1A2 rs762551 | Partially verified. NM_000761.5:c.-9-154C>A on GRCh38. The local -163 label is an older count. | 40 |
| MTHFR A1298C | Verified as NM_005957.5:c.1286A>C, with two other alleles at rs1801131. | 40 |
| MTR rs1805087, MTRR rs1801394, CRP rs1205, HFE rs1800562 and rs1799945, F2 rs1799963, F5 rs6025 | Verified on dbSNP build 157 for the transcript named in document 40. GRCh37 not copied. | 40 |
| VDR FokI | Partially verified on NM_000376.3. Other VDR rs ids not opened. | 40 |
| GC isoforms | Partially verified. Coding and genomic-forward alleles reconciled. Codon 416/420 versus 432/436 not collapsed. | 41 |
| GSTM1 null | Partially verified as a whole-gene deletion whose breakpoint is not a single base. | 41 |
| GSTT1 null | Partially verified from a secondary description. Primary junction not opened. | 41 |
| AHCY Y328C | No authoritative cysteine definition found. The retrieved residue-328 variant is p.Tyr328Asp. | 41 |
| CBS 844ins68 | Partially verified as NM_000071.2:c.832_833ins68. Current NM_000071.3 not re-mapped. | 41 |
| CYP2D6 *5 and hybrids | *5 remains a deletion class with conflicting published lengths. *13, *36, *61, *63, and *68 have structural descriptions. *83 switch not retrieved. | 42 |
| HLA sequences | Coding, genomic, and protein sequences retrieved for HLA00165, HLA00174, HLA00719, and HLA00097 in release 3.66.0. Other two-field names not sequenced. | 43 |
| Remaining key rs ids | Still unresolved. Listed individually in document 40. | 40 |
