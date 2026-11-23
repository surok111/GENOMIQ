# 31. Allele-definition source register

Accessed 23 November 2026. Nothing in this register was written into the knowledge base.

## How to read the status

- **Confirmed from primary collaborative table:** the CPIC allele-definition or allele-function workbook was downloaded and the named row was read.
- **Partially verified:** a page or summary endpoint responded, but the molecular definition was not in the response.
- **Source inaccessible:** the request did not return the allele table.
- These CPIC workbooks are not a silent substitute for PharmVar. CPIC publishes them as its allele-definition and allele-function references. PharmVar’s own site did not return allele rows in this session.

## Sources

### PharmVar site

- Organization: Pharmacogene Variation Consortium.
- URL opened: `https://www.pharmvar.org/genes` and `https://www.pharmvar.org/gene/CYP2D6`, `CYP2C19`, `DPYD`, `NAT2`.
- Result: HTTP 200, HTML about 1.5 KB, title “PharmVar”, no allele table and no gene symbol in the CYP2D6 document body. The page is a script shell.
- API used in the previous session: `https://www.pharmvar.org/api-service/genes` returned HTTP 401, “API Key is invalid or missing”.
- Accessed: 23 November 2026.
- Information obtained: none of the allele definitions.
- Status: source inaccessible for allele content.

### CPIC allele-definition workbooks

- Organization: Clinical Pharmacogenetics Implementation Consortium, file host `files.cpicpgx.org`.
- URL pattern: `https://files.cpicpgx.org/data/report/current/allele_definition/{GENE}_allele_definition_table.xlsx`
- Genes that returned HTTP 200, Last-Modified Monday 26 October 2026, about 22:17 GMT: CYP2C9, CYP2C19, CYP2D6, SLCO1B1, DPYD, TPMT, NAT2, VKORC1. Also downloaded because they are co-genes named in prior research, not because they are GenomIQ records: NUDT15, ABCG2, CYP4F2.
- HTTP 404: CYP1A2, CYP1A1, CYP2A6, CYP3A4.
- What was read: gene symbol row, legacy or common-name row, protein-effect row with the NP accession printed on that row, genomic position row with the NC accession, RefSeqGene position row with the NG accession, rsID row, and the allele rows needed for names that appear in GenomIQ.
- Assembly text printed on the sheets: GRCh38.p2 for CYP2C9, CYP2C19, and CYP2D6 (`NC_000010.11`, `NC_000022.11`). Other genes print an NC accession on the position row (SLCO1B1 `NC_000012.12`, DPYD `NC_000001.11`, TPMT `NC_000006.12`, NAT2 `NC_000008.11`, VKORC1 `NC_000016.10`).
- Status: confirmed from this CPIC table for the alleles cited in document 29. The workbook contains many more alleles than GenomIQ names. Those extra rows were counted, not copied.

### CPIC allele-function workbooks

- URL pattern: `https://files.cpicpgx.org/data/report/current/allele_function_reference/{GENE}_allele_functionality_reference.xlsx`
- HTTP 200, Last-Modified 26 October 2026, for CYP2C9, CYP2C19, CYP2D6, SLCO1B1, DPYD, TPMT, NAT2, NUDT15, ABCG2.
- HTTP 404: VKORC1, CYP4F2, CYP1A2, CYP1A1.
- Columns read from the definition sheet inside the workbook: Allele/cDNA/rsID, Activity Value, Allele Biochemical Functional Status, Allele Clinical Functional Status, Strength of Evidence. The workbook’s own definition sheet says clinical function uses standard terminology and is separate from biochemical function (the column-definition text cites PMID 27441996 for the terminology).
- CYP2C19 strength cells for *1, *2, *3, and *38 are stored as the string `Definitve`. That spelling is what the file contains.
- Change-log sheet exists (Excel serial dates). It was not converted into a narrative history.
- Status: confirmed from this CPIC table for the function values quoted in document 29.

### ClinPGx pharmacogene page

- URL: `https://www.clinpgx.org/page/pgxGeneRef`
- Result: HTTP 200 HTML. The allele grids were taken from the CPIC workbooks above, not transcribed out of this landing page.
- Status: page reached; not the table that supplied the variant columns.

### IPD-IMGT/HLA

- URL requested: `https://www.ebi.ac.uk/ipd/imgt/hla/alleles/allele/?allele=B*15:02:01`
- Result: HTTP 200, about 24 KB HTML. The word “exon” occurs. The string `15:02` does not occur in that response.
- Status: source inaccessible for the HLA-B*15:02 sequence. The nomenclature system is still the IPD-IMGT/HLA system; the sequence was not read.

### NCBI dbSNP esummary

- URL: `https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=snp&id=...&retmode=json`
- Accessed: 23 November 2026.
- rs numbers that returned a record on the expected gene: 1801133 and 1801131 (MTHFR), 6025 (F5), 1799963 (F2), 429358 and 7412 (APOE), 4149056 (SLCO1B1), 9923231 (VKORC1), 762551 (CYP1A2), 4988235 (MCM6), 4680 (COMT), 1815739 (ACTN3), 9939609 (FTO), 1801282 (PPARG), 4880 (SOD2), 1800566 (NQO1), 1050450 (GPX1), 1001179 (CAT), 1800795 (IL6), 1800629 (TNF), 1800562 and 1799945 (HFE), 601338 (FUT2), 328 (LPL), 11591147 (PCSK9), 1695 (GSTP1), 1042522 (TP53).
- What was obtained: the rs id exists and the summary names that gene. The summary also returns a blended clinical-significance string from many submitters. Those strings disagree inside a single rs record. They were not used as allele function and not used as HGVS.
- What was not obtained from this call: genomic coordinates, reference alleles, or a chosen transcript.
- Status: partially verified identity of the rs id. Not a molecular allele definition.

### HGVS nomenclature site

- URL: `https://hgvs-nomenclature.org/`
- Not used to invent descriptions. HGVS strings quoted in document 29 are the strings already printed in a CPIC row or in a GenomIQ source file.

## Not opened

PharmVar release notes, IPD-IMGT/HLA sequence alignments, dbSNP variation pages for every literature rs id in groups 1–3 and 8, GC isoform papers, and the legacy NAT2 haplotype papers that define `*6A` and `*7B` as names. Where a GenomIQ name depends on those papers, document 29 marks the name unresolved.
