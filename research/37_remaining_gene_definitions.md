# 37. Remaining gene definitions

Accessed 23 November 2026. This covers gene records that documents 28–32 left without a retrieved star catalog, plus the aliases. Star nomenclature is not forced onto them.

## CYP1A1

Status: **No authoritative definition found** in PharmVar or CPIC. The CPIC allele-definition URL returned HTTP 404 in the previous session. The PharmVar gene grid did not load.

The local file uses legacy stars *1, *2A, *2B, and *2C. Those tokens stay local names. A historical P450 nomenclature list was not opened, so the SNPs that older papers attached to *2A and *2C are not copied here.

## CYP1A2

Status: **Partially resolved.**

The record is rs762551, genotypes AA, AC, and CC. dbSNP esummary in the previous session returned rs762551 as CYP1A2. A full RefSNP page with HGVS was not opened in this session. CPIC has no allele-definition workbook (HTTP 404). The name *1F is not in the knowledge base and is not added.

Structural variation is not part of this record. The AC phenotype contradiction remains a phenotype problem, not an allele-definition problem.

## CYP4F2

Status: **Partially resolved.**

CYP4F2 is not a GenomIQ gene record. It appears only as a co-gene in the warfarin literature. The CPIC allele-definition workbook exists (document 29 counted its rows). The function workbook returned HTTP 404. The definition sheet’s *1 row and the V433M column (rs2108622, p.V433M, NP_001073.3, NG_007971.2, NC_000019.10) were visible in the header read earlier. A clinical-function term was not in a function workbook. PharmVar’s live page was not compared gene by gene.

## VKORC1

Status: **Verified from authoritative secondary source** for the variant, **not applicable** for a star allele.

The CPIC definition workbook defines two rows only: rs9923231 reference (C) and variant (T), common name -1639G>A, 5' region on NP_076869.1, NG_011564.1:g.3588, NC_000016.10:g.31096368. There is no function workbook. “No function” is the wrong concept. This is an upstream warfarin-sensitivity variant. Local C/C, C/T, and T/T match these two rows. Local mentions of *2 and *3 are CYP2C9 alleles, which the VKORC1 file already says are not VKORC1 stars.

## GC

Status: **Supported by publication.**

The local names *1F, *1S, and *2 are DBP isoform names, not PharmVar stars. Papers opened this session describe three haplotypes of rs7041 and rs4588:

- Gc1f: rs7041 T with rs4588 C
- Gc1s: rs7041 G with rs4588 C
- Gc2: rs7041 T with rs4588 A

Sources: Rozmus-style summary in Int J Mol Sci 2022 (`https://www.mdpi.com/1422-0067/23/2/933`) and the Gambian cohort paper PMC4366041, which also writes the protein changes rs7041 Asp432Glu and rs4588 Thr436Lys. A preprint uses the opposite strand letters (A/C/G/T). Strand must be taken from dbSNP before enrichment. This pass did not open the rs7041 RefSNP page, so the genomic coordinate is not locked. The G+A combination is described as unobserved. That is a haplotype fact, not a function assignment by CPIC. CPIC has no GC function workbook.

## APOE

Status: **Verified from authoritative secondary source.**

NCBI Medical Genetics Summaries, “Lecanemab Therapy and APOE Genotype,” created 12 August 2024, revised 25 November 2024. `https://www.ncbi.nlm.nih.gov/books/NBK605938/`

Transcript NM_000041.4, protein NP_000032.1:

| Allele | rs429358 | rs7412 | HGVS |
|---|---|---|---|
| ε2 | T (c.388T) | T | c.526C>T, p.Arg176Cys |
| ε3 | T | C | reference at both sites |
| ε4 | C | C | c.388T>C, p.Cys130Arg |

dbSNP build 157 pages, released 3 September 2024, were opened:

- rs429358: GRCh38.p14 chr19:44908684, T>C, NM_000041.4:c.388T>C, NP_000032.1:p.Cys130Arg, also NM_001302689.2. GRCh37 NC_000019.9:g.45411941T>C. NG_007084.2:g.7903T>C.
- rs7412: GRCh38.p14 chr19:44908822, C>T, NM_000041.4:c.526C>T, p.Arg176Cys. GRCh37 NC_000019.9:g.45412079C>T. NG_007084.2:g.8041C>T.

Mature-protein numbers Cys112 and Arg158 are the older count. They are not the NP_000032.1 numbers. The Matsunaga review (J Atheroscler Thromb 2025) states that confusion explicitly. ε3 is the reference haplotype, not a single rs id. Phase is required. Two unphased heterozygotes can be ε2/ε4 or ε1-like combinations; the Medical Genetics Summaries table is the minimum definition of each allele, not a phasing algorithm.

## GSTM1 and GSTT1

Status: **No authoritative single-sequence definition found** for “null.”

Both records use presence versus null. That is gene content, a copy-number state. No breakpoint, no CNV accession, and no CPIC star table were retrieved. A null call depends on the assay. A negative PCR is not the same as a sequenced deletion. No specialist function table equivalent to CPIC allele function was opened.

## Single-variant and nickname genes

For these, the appropriate nomenclature is HGVS plus rs id, not a star allele. Document 38 holds the transcript work. Summary of what this pass could and could not establish:

| Gene | Nomenclature that fits | Structural variation | Function assignment by a specialist PGx source | Limit |
|---|---|---|---|---|
| SOD2 | rs4880 | Not indicated by the record | None retrieved | HGVS page not opened this session |
| CAT | rs1001179 | No | None | Same |
| GPX1 | rs1050450. Local *2 is not a retrieved allele | No | None | *2 undefined |
| NQO1 | rs1800566. Local *2 undefined | No | None | *2 undefined |
| IL6 | rs1800795 and other rs ids in prose | No | None | Only the anchor was in the earlier esummary |
| TNF | rs1800629 and other rs ids | No | None | Same |
| NLRP3 | Protein nicknames such as Q705K | No | None | rs not resolved this session |
| CRP | rs1205 and other rs ids | No | None | Anchor not in the esummary batch |
| MTHFD1 | rs2236225 | No | None | Page not opened |
| VDR | rs1544410, rs731236, rs2228570, restriction-site nicknames | No | None | Pages not opened |
| HFE | C282Y = rs1800562, H63D = rs1799945, confirmed as HFE ids earlier | Missense, not a structural allele in the local table | None from CPIC | HGVS pages not opened this session |
| FUT2 | rs601338. Secretor is a phenotype, not an allele name | Nonsense alleles exist in the literature; the local row was not re-defined | None | Page not opened |
| F2 | rs1799963, G20210A, a 3' UTR variant | No | None | Page not opened |
| F5 | rs6025, factor V Leiden | No | None | Page not opened. dbSNP clinical-significance strings conflict and are not used |
| LPL | rs328, S447X | No | None | Page not opened |
| PCSK9 | rs11591147, R46L. rs505151 is a second local variant | No | None from CPIC. PCSK9 is absent from the CPIC gene table retrieved earlier | Page not opened |
| ACTN3 | rs1815739, R577X | Nonsense | None | Page not opened |
| MCM6 / LCT | rs4988235 in MCM6. LCT is an alias on the same record | Regulatory variant upstream of LCT, not an LCT coding star | None | Page not opened. Do not make a second gene |
| COMT | rs4680, Val158Met | No | None | Page not opened. Membrane versus soluble transcripts can shift the codon number |
| FTO | rs9939609 | Intronic association SNP | None | Page not opened |
| PPARG | rs1801282, Pro12Ala | No | None | Page not opened |
| MTHFR | C677T and A1298C | No | No CPIC function | C677T page opened; see document 38. A1298C not opened |
| MTR | rs1805087 | No | None | Page not opened |
| MTRR | rs1801394 | No | None | Page not opened |
| AHCY | Y328C protein nickname | No | None | rs and transcript not retrieved. **No authoritative definition found** this session |
| CBS | 844ins68 | Insertion | None | Breakpoint and reference sequence not retrieved. **No authoritative definition found** this session |
| GSTP1 | rs1695, Ile105Val | No | None | Page not opened |
| TP53 | rs1042522, Pro72Arg, plus other rs ids | No | None | Page not opened |
| HLA-DRB1 and HLA-B | IPD two-field groups | Sequence alleles, not SNPs | Not a CPIC function class | Document 35 |

Common haplotypes beyond APOE and GC were not established for these genes. Where the local file shows only one rs, one site is not a haplotype.

## What cannot be established yet

- HGVS and transcript version for every rs above except MTHFR rs1801133 and the two APOE sites.
- A PharmVar or CPIC function class for any gene in this list except the VKORC1 variant definition, which has no function class.
- A single molecular allele called GSTM1 null or GSTT1 null.
- Y328C and 844ins68 as sequence.
- CYP1A1 star definitions.
