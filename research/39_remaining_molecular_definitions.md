# 39. Remaining molecular definitions

Accessed 23 November 2026. This continues documents 33–38. Molecular identity is kept separate from function, from clinical interpretation, and from what a laboratory assay can detect. No production file was changed.

## CYP1A1 *2A, *2B, and *2C

Status: **partially verified.**

Source: PharmVar legacy page “CYP1A1 allele nomenclature,” `https://www.pharmvar.org/htdocs/cyp1a1.htm`. The page states that the table is legacy content of the Human P450 Nomenclature database, last updated 8 February 2017, and that PharmVar curation is pending. These are historical star alleles on that frozen list. They are not a current PharmVar-curated catalog.

| Allele | Definition on that page | Protein effect on that page | Trivial name |
|---|---|---|---|
| *2A | 3798T>C (MspI) only | same protein as *1 | m1 |
| *2C | 2454A>G only | I462V | m2 |
| *2B | both 2454A>G and 3798T>C | I462V | — |

The same page records a second naming system, Garte and Crosti 1999. In that system *2A was called *2 and *2C was called *3. The page says the authors agreed in July 2000 that the homepage names are the recommended ones. A local *2A must not be rewritten as *2.

dbSNP build 157, released 3 September 2024, maps the two rs ids named in the local file:

- rs1048943, the *2C site: GRCh38.p14 chr15:74720644, forward alleles T>A, T>C, and T>G. On NM_000499.5 and NM_001319217.2 the A>G allele is c.1384A>G, p.Ile462Val. The same rs also encodes Ile462Phe and Ile462Leu. The star *2C is the valine allele, not every base at the rs. Page: `https://www.ncbi.nlm.nih.gov/snp/rs1048943`.
- rs4646903, the *2A site: GRCh38.p14 chr15:74719300, forward alleles A>G and A>T. On NM_000499.5 the placement is a downstream transcript variant. The current c.* number was not filled in the extracted row. Page: `https://www.ncbi.nlm.nih.gov/snp/rs4646903`.

The legacy numbers 2454 and 3798 are not the numbers on NM_000499.5. Martínez-Labarga et al., Collegium Antropologicum 2019, table 2, already writes the newer c.1384A>G for *2C and c.*1189T>C for *2A, with GRCh37 positions g.75012985T>C and g.75011641A>G. That paper is a secondary mapping. The c.*1189 string was not re-read from dbSNP.

*2B is a two-site haplotype. One rs does not define it. Phase was not established from these pages.

## What this pass verified elsewhere

The gene-by-gene detail is in documents 40–43. Short dispositions:

| Item | Disposition |
|---|---|
| CYP1A2 rs762551 | partially verified. The rs, GRCh38 coordinate, and NM_000761.5 change were read. The local label -163C>A is an older count. |
| VDR FokI rs2228570 | partially verified on NM_000376.3. BsmI, TaqI, ApaI, and Cdx2 pages were not opened. |
| MTR rs1805087, MTRR rs1801394, CRP rs1205, HFE C282Y and H63D, F2 rs1799963, F5 rs6025, MTHFR A1298C | verified at the dbSNP build 157 page for the stated transcript. GRCh37 coordinates were not copied. |
| GC Gc1f, Gc1s, Gc2 | partially verified. Coding-strand and genomic-forward alleles now match. Codon 416/420 versus 432/436 remains a numbering difference. |
| GSTM1 null | partially verified. A whole-gene deletion class, not one breakpoint. |
| GSTT1 null | partially verified from a secondary paper. The primary breakpoint paper was not opened. |
| AHCY Y328C | no authoritative definition found for cysteine at 328. The published residue-328 variant that was found is aspartate. |
| CBS 844ins68 | partially verified as NM_000071.2:c.832_833ins68. The inserted bases and the NM_000071.3 coordinate were not re-read. |
| CYP2D6 *5, xN, hybrids | partially verified. See document 42. *83 switch region was not retrieved. |
| HLA four-field sequences | verified for four accessions. Other two-field names in the knowledge base were not sequenced. See document 43. |

## Still unresolved after this pass

Each of these was looked for or was a known gap, and the molecular definition is still incomplete:

- CYP1A1 current c.* HGVS for rs4646903, and phase of *2B
- CYP1A2 star name, if any, for rs762551
- VDR rs1544410, rs731236, rs7975232, rs11568820
- Every other key rs whose dbSNP page was not opened, listed in document 40
- HFE S65C: the local line does not give it its own rs id
- FUT2 se2, se3, se4, se5, and the FUT2–FUT2P fusion
- NLRP3 protein nicknames, including any Q705K
- AHCY Y328C as cysteine
- CBS inserted sequence and the coordinate on NM_000071.3
- GSTM1 and GSTT1 single-base breakpoints
- CYP2D6*83 switch region, and a single breakpoint for *5 or for *1/*2 duplications
- HLA sequences for every two-field name other than the four accessions in document 43
- GRCh37 coordinates for the rs ids whose GRCh38 pages were opened

Allele-definition research is not complete.
