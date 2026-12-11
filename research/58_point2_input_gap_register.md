# 58. Point 2 input-gap register

Accessed 23 November 2026. Gaps are what a deterministic assignment still lacks. They are not filled from a neighboring row.

## Recoverable from text that is already stored

| Gap | Where the other piece sits | What it does not fix |
|---|---|---|
| CYP2C9 *2/*2 is in a cell with two poor diplotypes | The star tokens are already in group5:34 | The phenotype cell still says poor. No edit is made here |
| CYP2C19 *1/*17 and *17/*17 are both written | group5:80 contains both strings | The phenotype cell does not say which one was meant |
| CYP2D6 *1/*41 is written next to true intermediate diplotypes | group5:120 | The phenotype cell says intermediate for the whole cell |
| NAT2 *6 versus *6A | Both strings exist, in different rows | They are not a crosswalk |
| DPYD HGVS and the legacy star | The same cells contain both | The tested-site list is still absent |
| TPMT *3A versus *3B and *3C | All three names are stored | Phase of a raw *3B-plus-*3C genotype is not stored, because the row already uses the star |
| APOE five isoform rows | The two rs columns are in the header | E2/E4 is not stored. The C-allele sentence contradicts ε2 |

None of these recoveries requires a new assay. They also do not authorize a file change.

## Needs the existing molecular result to be reprocessed

| Input | Records blocked | Why reprocessing, not a new gene |
|---|---|---|
| Which nucleotide of rs7041 and rs4588 was read, and on which strand | GC | The letters in the table are not a unique haplotype |
| Which allele of rs1042522 was called Pro | TP53 Pro72Arg | The two cells in the same row disagree |
| Which of the three rs6025 alleles was called T | F5 | Leiden is one allele at that rs |
| Whether c.803 and c.282 were assayed when a NAT2 star was assigned | NAT2 *1, *4, *6, *6A, *7B | The four-SNP list omits them. A stored VCF could answer this. The knowledge-base text cannot |
| Whether 521C was phased with rs2306283 | SLCO1B1 | Both variants are the definition of *15. Only one is stored |
| Integer CYP2D6 copy number and confirmation of which allele is duplicated | *1/*1xN, *1/*2xN | The allele name is present. The count is not. If the laboratory already measured N, it was not copied |

## Needs a new laboratory test

| Test | Records that stay non-computable without it |
|---|---|
| CYP2D6 copy number, if it was never measured | xN rows, and any future hybrid |
| CYP2D6 hybrid assay (*13, *36, *61, *63, *68). *83 is not defined well enough to order from the local text | No local row, and no future call should invent them |
| GSTM1 copy number with an amplification control | All three GSTM1 rows |
| GSTT1 copy number with a control | All three GSTT1 rows |
| HLA-B resolution beyond two-field, only if a sequence-level allele is required | Not required for the CPIC *15:02 carrier class as cited. Required before writing B*15:02:01:01 |
| DPYD phenotyping | The two genotype patterns DPWG will not score |
| Iron studies | Any HFE clinical, biochemical, or non-penetrant label |
| Homocysteine or vitamin levels | MTHFR, MTR, and MTRR activity sentences. Those sentences are still not a formal phenotype even after the laboratory value exists |

## Needs a gene that is not in the 44

| Gene | Used by | Local status |
|---|---|---|
| NUDT15 | Thiopurine dose. Not the TPMT phenotype | No record. The TPMT dose text conditions on NUDT15 normal and does not contain the result. Do not insert normal |
| HLA-A | Carbamazepine rows that name *31:01 | Named inside the HLA-B file. Not a gene record. A missing file is not a negative result |
| ABCG2 | Statin guideline combination, rs2231142 | Not mentioned locally. Not assumed normal. The local statin sentences are already invalid because they start from 521 alone |

CYP2C9 is in the panel and is required for a VKORC1 warfarin calculation. The VKORC1 rows name it. They do not contain the patient’s CYP2C9 diplotype. CYP4F2 and rs12777823 are optional additions in the 2017 CPIC text, not silent normal alleles.

## Still unresolved after this audit

| Item | Status |
|---|---|
| DPYD 0.75 | Unpublished. Not used |
| DPYD two-decreased and no-function-plus-decreased | CPIC scores them. DPWG does not |
| CYP2D6 *41 activity 0.5 versus 0.25 | Both give *1/*41 normal. The local intermediate label is wrong under both |
| TPMT May 2026 sentence that no-function plus decreased is intermediate | Not re-retrieved. Not used to move the 2025 possible-intermediate class |
| PharmVar interactive pages, most DPWG monographs, FDA label PDFs | Not opened as primary files. Their absence is not evidence that no rule exists |
| FUT2 secretor table, MCM6 primary persistence paper, HLA-DRB1 lapatinib label, CYP1A2 DPWG monograph | Not retrieved. Local labels stay unsupported or insufficient |
| AHCY Y328C | No cysteine definition. Not renamed |
| MTHFD1 methotrexate direction | The local genotype table and the local pharmacogenomics row disagree. No external rule was found to settle them |
