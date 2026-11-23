# 33. Allele-definition gap resolution

Date accessed: 23 November 2026.

This continues documents 28–32. It does not change the knowledge base and it does not make prescribing rules. “Resolved” is used only when a molecular definition was read from a source. A function label without the sequence change is not a molecular definition.

## PharmVar access

The interactive pages `https://www.pharmvar.org/genes` and `https://www.pharmvar.org/gene/CYP2D6` still return a short HTML shell with no allele table. The API `https://www.pharmvar.org/api-service/genes` returned HTTP 401 in the previous session. No credentials were used.

Public PharmVar documents on the same host did open:

- `https://www.pharmvar.org/gene-support/Read%20Me_CYP2D6.pdf` — coordinate systems, including the 1846/1847 shift.
- `https://www.pharmvar.org/gene-support/Variation_CYP2D6.pdf` — CYP2D6*5 described as deletion of the entire gene; breakpoints not asserted to be identical.
- `https://www.pharmvar.org/gene-support/Change%20log_CYP2D6.pdf` — points structural detail to the structural-variation document.

These PDFs are PharmVar gene-support files. They are not a download of the live allele database. CPIC allele-definition workbooks remain a separate authoritative secondary source. Where a CPIC function workbook assigns “no function” and the definition grid has no nucleotide change, the function row does not establish the molecular allele. CYP2D6*5 is that case.

## CYP2D6 1846 versus 1847

Status: **Verified from primary source.**

PharmVar GeneFocus, Nofziger et al., Clin Pharmacol Ther 2020, PMC6925641: the splice variant that defines CYP2D6*4 is g.1846G>A on legacy M33388 and g.1847G>A on NG_008376.3. The Read Me PDF states the same cause: M33388 contains sequencing errors (601insC, 1289-90GC>CG, 1328delG, 1440delC) that shift later coordinates. NG_008376.3 matches CYP2D6*1 and is the sequence PharmVar requires for submissions. NG_008376.4 adds flanking sequence and is otherwise the same; LRG_303 matches NG_008376.4.

The 2023 structural-variation tutorial (PMID 37641248; PMC10840842) repeats the mapping: rs3892097 is 1847G>A on NG_008376.4 and 1846G>A on M33388, and NM_000106.6:c.506-1G>A. ClinVar VCV000016889, opened this session, gives the same cDNA and NG_008376.4:g.6866G>A, and lists 1846G>A among other names.

This is a reference-sequence numbering difference, not two variants. The CPIC definition workbook’s 1847G>A / rs3892097 agrees with NG_008376. The legacy 1846 label agrees with M33388. PharmVar says M33388 should not be used.

GRCh37 versus GRCh38 is a second, separate fact from the same tutorial: GRCh37 at this locus matches a CYP2D6*2 sequence, while GRCh38 and NG_008376.4 match CYP2D6*1. A coordinate on GRCh37 is not automatically a *1-background coordinate.

## What this pass changed in the gap list

| Gap | Status |
|---|---|
| CYP2D6 1846/1847 | Verified from PharmVar Read Me and GeneFocus. Representation difference caused by errors in M33388. |
| CYP2D6*5 breakpoints | Partially resolved. PharmVar defines *5 as deletion of the entire gene and states that identical breakpoints are not established. See document 34. |
| CYP2D6 xN versus x2 and x≥3 | Partially resolved. CPIC function rows distinguish them. The local `xN` token does not. |
| HLA two-field names | Partially resolved. Release 3.66.0 lists many full-length names under each two-field token. Nucleotide strings were not copied. See document 35. |
| NAT2*6A and *7B | Partially resolved. PharmVar GeneFocus places former *6A under *6 and former *7A/B under *7, after a reference-sequence switch at c.803. The legacy site lists different SNP sets. Do not silently rename. See document 36. |
| DPYD*7 and *8 | Verified from the AMP/JMD genotyping recommendations as legacy names of single HGVS variants, not haplotypes. |
| HapB3 0.5 versus 0.75 | Conflicting evidence across versions. The published tables remain 0.5. A 9 July 2026 CPIC author note says 0.75 will apply to c.1129-5923C>G when the next guideline is published, and not before. |
| APOE ε2/ε3/ε4 | Verified from NCBI Medical Genetics Summaries and dbSNP build 157 pages. |
| MTHFR C677T | Verified on dbSNP as NM_005957.5:c.665C>T, with extra alleles at the same rs. The nickname C677T is an older coordinate. |
| GC isoforms | Supported by publication. Not a PharmVar star system. |
| Remaining rs-only genes | Still incomplete at HGVS level except where document 38 says a page was opened. |

## Suitable for later enrichment

These molecular statements are source-backed and are not recommendations:

- Store CYP2D6*4 as rs3892097, NG_008376.4 position 1847G>A, and NM_000106.6:c.506-1G>A, and keep 1846G>A only as the M33388 legacy coordinate.
- Store DPYD*7 as NM_000110.4:c.299_302del and DPYD*8 as NM_000110.4:c.703C>T, with the legacy stars in a separate alias field.
- Store HLA two-field tokens as allele groups, with the IPD release, not as one sequence.
- Store NAT2*6A and *7B as legacy names with the PharmVar crosswalk, not as if the SNP lists were identical.

## Specialist review

- Whether a local NAT2*6A result that was typed only at c.282 and c.590, without c.803, may be reported as PharmVar *6.
- Whether to display HapB3 activity 0.5, 0.75, or both until the announced CPIC guideline is published.
- Which HLA field level a two-field laboratory result is allowed to imply.

## Still inaccessible

- PharmVar interactive allele grid and API.
- IPD allele HTML for B*15:02:01 (the page shell does not contain the allele name or the bases).
- FASTA sequence of each HLA allele. The allele list was read. The bases were not.
