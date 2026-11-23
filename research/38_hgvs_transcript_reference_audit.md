# 38. HGVS, transcript, and reference audit

Accessed 23 November 2026. An rs id is an identifier, not a complete molecular definition. Pages that were opened are listed. Rows that were not opened stay incomplete.

## Pages opened in this session

### MTHFR rs1801133

dbSNP RefSNP report, current build 157, released 3 September 2024. `https://www.ncbi.nlm.nih.gov/snp/rs1801133`

- Anchor: chr1:11796321, GRCh38.p14.
- Primary coding description: NM_005957.5:c.665C>T, NP_005948.3:p.Ala222Val.
- The same rs also carries C>G (p.Ala222Gly) and C>A (p.Ala222Asp) on that transcript. A genotype of “variant” is not automatically p.Ala222Val.
- Additional transcripts on the page include XM_005263462 and several XM_04742117x models, all showing c.665 at this site in the extract that was read.
- The local name C677T is an older cDNA number. The current NM_005957.5 number is c.665. Both names refer to this rs when the source is the C>T allele. They are not interchangeable numbers on the current transcript.
- Status: **Verified from authoritative secondary source** for the C>T allele. The GRCh37 coordinate was not copied from this page extract.

### APOE rs429358 and rs7412

dbSNP build 157 pages, plus NCBI Medical Genetics Summaries (document 37).

- rs429358: NC_000019.10:g.44908684T>C (GRCh38), NC_000019.9:g.45411941T>C (GRCh37), NG_007084.2:g.7903T>C, NM_000041.4:c.388T>C, NP_000032.1:p.Cys130Arg. Also NM_001302689.2:c.388T>C.
- rs7412: NC_000019.10:g.44908822C>T, NC_000019.9:g.45412079C>T, NG_007084.2:g.8041C>T, NM_000041.4:c.526C>T, NP_000032.1:p.Arg176Cys. Also NM_001302689.2:c.526C>T.
- Status: **Verified from authoritative secondary source.** The haplotype, not either rs alone, is the allele.

### CYP2D6 rs3892097

ClinVar VCV000016889, opened this session, and PharmVar (document 33).

- MANE: NM_000106.6:c.506-1G>A.
- Second transcript: NM_001025161.3:c.353-1G>A.
- GRCh38: NC_000022.11:g.42128945C>T.
- GRCh37: NC_000022.10:g.42524947C>T.
- NG_008376.4:g.6866G>A, which is the same change as 1847G>A counted from the ATG, and as legacy 1846G>A on M33388.
- The genomic change is C>T because CYP2D6 is on the reverse strand. The coding change is G>A.
- Status: **Verified from primary and authoritative secondary sources.** Multiple mappings are real and must be stored together.

### DPYD legacy variants

AMP JMD 2024 table on NM_000110.4 and NG_008807.2 (document 36). Genomic coordinates in that table use NC_000001.11 (GRCh38). An older CPIC supplement used NM_000110.3. The transcript version is part of the definition.

- Status: **Verified from authoritative secondary source** for *7, *8, and the tier-1 HGVS strings already in the local file.

## Already defined from CPIC workbooks (document 29)

These have RefSeq genomic and protein accessions from the CPIC definition sheets. They are not re-copied. The sheets are CPIC’s rendering of PharmVar coordinates, not a live PharmVar export.

| Gene | Genomic RefSeq on the sheet | Protein | Notes |
|---|---|---|---|
| CYP2C9 | NG_008385.2; NC_000010.11 | NP_000762.2 | |
| CYP2C19 | NG_008384.3; NC_000010.11 | NP_000760.1 | Filled reference is *38 |
| CYP2D6 | NG_008376.4; NC_000022.11 | NP_000097.3 | *5 has no SNV cell |
| SLCO1B1 | NG_011745.1; NC_000012.12 | NP_006437.3 | |
| DPYD | NG_008807.2; NC_000001.11 | NP_000101.2 | HGVS-first |
| TPMT | NG_012137.3; NC_000006.12 | NP_000358.1 | |
| NAT2 | NG_012246.1; NC_000008.11 | NP_000006.2 | c.803 orientation depends on reference |
| VKORC1 | NG_011564.1; NC_000016.10 | NP_076869.1 | 5' variant; no function sheet |

## Not opened as RefSNP pages in this session

Status for each: **Partially resolved** if an earlier esummary confirmed the gene, otherwise **No authoritative definition found** for the HGVS string.

Confirmed as the named gene by the earlier esummary, HGVS still unread: rs1801131 (MTHFR A1298C), rs6025 (F5), rs1799963 (F2), rs4680 (COMT), rs1815739 (ACTN3), rs9939609 (FTO), rs1801282 (PPARG), rs4880 (SOD2), rs1800566 (NQO1), rs1050450 (GPX1), rs1001179 (CAT), rs1800795 (IL6), rs1800629 (TNF), rs1800562 and rs1799945 (HFE), rs601338 (FUT2), rs328 (LPL), rs11591147 (PCSK9), rs1695 (GSTP1), rs1042522 (TP53), rs762551 (CYP1A2), rs4988235 (MCM6), rs4149056 (SLCO1B1), rs9923231 (VKORC1).

Not in that esummary and not opened here: CRP rs1205, MTHFD1 rs2236225, the VDR rs set, MTR rs1805087, MTRR rs1801394, PCSK9 rs505151, F2 rs5896, NLRP3 Q705K, AHCY Y328C, CBS 844ins68, GC rs7041 and rs4588.

For every unread row:

- The exact base change is not locked.
- The transcript accession and version are not locked.
- Protein consequence may differ by transcript, as it does for MTHFR (three amino acids at one rs) and CYP2D6 (two cDNA numbers).
- GRCh37 and GRCh38 coordinates are not interchangeable, as CYP2D6 and APOE both show.
- dbSNP clinical-significance text is a mixture of submitter labels. It is not an HGVS definition and not an allele function.

## Source-specific transcripts to preserve

- CPIC CYP2D6 sheet uses NG_008376.4. PharmVar’s 2019 GeneFocus still mentioned NM_000106.5. The 2023 tutorial and ClinVar use NM_000106.6. Do not collapse those versions.
- DPYD current AMP text uses NM_000110.4. The 2014 supplement used NM_000110.3.
- NAT2 current text uses NM_000015.3 and NG_012246.1. Older papers use X14672.1, which flips c.803.
- APOE Medical Genetics Summaries uses NM_000041.4. A note in that chapter corrects an earlier c.526 version string. Mature-protein numbering (112 and 158) is a third system.
- HLA is not RefSeq-HGVS. It is IPD-IMGT/HLA release 3.66.0.
