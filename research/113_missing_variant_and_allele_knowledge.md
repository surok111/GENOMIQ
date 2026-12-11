# 113. Missing variant and allele knowledge

Accessed 23 November 2026. Research only. This list is definitional. It does not authorize a phenotype, a dose, or a pathogenicity call. Documents 28–43 remain the allele inventory for names the knowledge base already uses. This document adds what those inventories still block, and the allele systems a new candidate would require.

## What “defined” means

An allele or variant is defined here only when all of the following are identified:

- the gene, without an unresolved alias;
- the reference sequence and version, or an explicit statement that the name is a two-field HLA group rather than one sequence;
- the distinguishing variants, or an explicit statement that the allele is structural and the breakpoints were not in the source;
- phase, when more than one variant defines the allele;
- copy number and which haplotype is copied, when the name contains a duplication or a deletion.

A star printed in a cell does not meet that test. PharmVar was not opened (HTTP 401 on the earlier attempt the same day). CPIC allele-function workbooks used in documents 30 and 46 are the pharmacogenetic function source this project actually read. They are not re-fetched here.

## Missing pieces that apply to every current variant

| Piece | Status |
|---|---|
| Genome build on the variant | Absent as a field. |
| Transcript version as a policy | Absent. Isolated HGVS strings exist, for example DPYD NM_000110.4 on some lines. |
| Suballele identifiers (`*4.001` and the like) | Absent. |
| Phase | Absent. This blocks APOE, NAT2, SLCO1B1 *15, TPMT *3A, MTHFR compound genotypes, and HFE C282Y with H63D. |
| Reference versus alternate on a stated sequence | Absent for the rs anchors whose esummary did not return HGVS (document 30). |
| Structural breakpoints | Absent for CYP2D6 *5, GSTM1 null, and GSTT1 null. |

## Existing genes: definitions that still block a rule

Carried forward from documents 30 and 46. Not restated as new discoveries.

| Item | What is missing | Why interpretation stops |
|---|---|---|
| CYP2C19 *1 versus *38 | *38 is the filled reference. *1 carries p.I331V relative to it. Both are clinical normal. GenomIQ has no *38. | A laboratory that reports *38 is unmatched. Calling *1 “reference” is the wrong sequence relationship. |
| CYP2C9 *3 function columns | Biochemical decreased, clinical no function, activity 0.0. | A single “function” word collapses the two columns. |
| CYP2C9 *5, *6, *8, *11 | Named by the warfarin guideline when known. Not a local definition set. | An ancestry-relevant allele is invisible, and *1/*1 must not be assumed in its place. |
| SLCO1B1 *5, *15, *14 | *5 is rs4149056 alone. *15 adds rs2306283. *14 is a different function story. | A 521C result is not a diplotype. |
| CYP2D6 *4 numbering | 1847G>A in the workbook versus 1846G>A in older papers. PharmVar note not opened. | Two HGVS strings may be one variant or a real offset. Unresolved. |
| CYP2D6 *5 and hybrids | Function without a nucleotide row. Hybrids absent. | Copy number and hybrid identity are part of the allele, not a comment. |
| CYP2D6 duplications | Workbook rows are *1x2, *1x≥3, *2x2, *2x≥3, with different activities. Local token is `xN`. | Ultrarapid cannot be assigned. A duplicated no-function allele is not ultrarapid. |
| NAT2 *4, *5, *6, *7 versus *6A and *7B | Core SNPs differ. *4 is not the reference. c.803 is required and is not in the local SNP list. | A legacy name must not be placed on the 2025 map. |
| DPYD *7 and *8 | Not found as function-sheet row names. | The names are not alleles in the source that was read. |
| DPYD HapB3 | Activity 0.5 on the 26 October 2026 function row. Local note says 0.75 is future. | One activity value is not available. Both statements stand. |
| DPYD tested-site list | Score 2 requires knowing which decreased-function sites were reference. | An absent site is not reference. |
| TPMT *3A | Two variants in cis. Phase is not stored. | *3B plus *3C in trans is a different genotype. |
| TPMT *9 and *12 | Uncertain function, inadequate evidence. | They are not no-function alleles. |
| HLA-B *15:02, *57:01, *58:01 | Two-field names. IPD-IMGT/HLA sequence was not retrieved. | A negative is limited to alleles the assay resolves. Four-field identity is not what the guideline table used. |
| HLA-DRB1 *07:01 | Same two-field limit. The FDA lapatinib pair also needs HLA-DQA1 *02:01, which is another locus. | A DRB1 row is not the lapatinib genotype. |
| VKORC1 | No function workbook. Definition is rs9923231 on NG_011564.1. | Stars in that file are CYP2C9. |
| APOE | rs429358 and rs7412. Phase required. Local ε2 base call is wrong (document 57). | An unphased pair is not an isoform. ε4/ε4 for the FDA antibody rows needs the same phase. |
| HFE p.Cys282Tyr | ACMG names NM_000410.3. Local files do not store that transcript as a rule. p.His63Asp is a different allele and is outside the SF reporting rule. | Homozygous C282Y is the only SF genotype. Phase still matters for any compound-heterozygote claim, and that claim is not the SF rule. |
| MTHFR C677T and A1298C | C677T is not tied to rs1801133 on the genotype row. | A bare TT is ambiguous. The interpreter already guards this in code, which shows the knowledge is missing. |
| AHCY Y328C | Retrieved residue-328 change was p.Tyr328Asp, not the nickname. | No function may be assigned. |
| CBS 844ins68 | Not resolved to an rs id or a transcript. | Not an allele definition. |
| GSTM1 and GSTT1 null | No breakpoint, no control assay. | Null and “no result” are different. |
| CYP1A1 *2A and *2B, CYP1A2 rs762551 as a star | No definition workbook. | No diplotype phenotype. |
| F5 Leiden and F2 rs1799963 | The risk alleles are identified well enough for a named test. Other alleles of F5 and F2 are not. | Deficiency interpretation has no variant list. |

## Allele systems required for candidates

None of these catalogs was imported. The gap is the catalog, not a suggestion to invent rows.

| System | Genes that need it | What this pass established | What is still missing |
|---|---|---|---|
| CPIC / PharmVar star alleles | NUDT15, CYP4F2, CYP2B6, CYP3A5, and the existing CYP and DPYD genes | Guideline records exist. CYP4F2 *3 was identified earlier as rs2108622, c.1297G>A, p.Val433Met. | Full definition grids. PharmVar not accessed. |
| Single-SNP transporter allele | ABCG2 | rs2231142 c.421C>A. C/C, heterozygous, A/A are the function classes in the statin guideline as read in document 67. No star name. | Other ABCG2 alleles are not defined and must not be folded into this SNP. |
| IPD-IMGT/HLA | HLA-A *31:01, plus the existing HLA-B alleles | Two-field is the resolution in the carbamazepine table that was quoted. | Sequence, expression suffix, and ambiguous-call rules. |
| UGT repeat alleles | UGT1A1 | DPWG text read this pass: *1 is TA6, *28 is TA7, *36 is TA5, *37 is TA8, *6 is a reduced-function variant described as comparable to *28 and noted as important in Asian ancestry groups. | Genomic coordinates and the CPIC atazanavir allele table. Repeat length is the allele. A SNV caller that does not measure the TA tract does not define *28. |
| WHO / CPIC G6PD classes | G6PD | Disease validity is Definitive and X-linked. | Allele names, classes, and which variants are A− versus Mediterranean versus others. Not opened. |
| Malignant-hyperthermia variant list | RYR1, CACNA1S | The guideline and the FDA row say “pathogenic variant carriers,” not a star system. | Which variants are gain of function for anesthesia versus other RYR1 mechanisms. EMHG or CPIC supplemental tables were not opened. |
| Mitochondrial allele | MT-RNR1 | FDA row specifies m.1555A>G. | rCRS versus other numbering, heteroplasmy, and m.1494C>T or similar variants were not in the row that was read. Do not add them from memory. |
| CFTR legacy names | CFTR | CPIC gene catalog notes “Legacy Name/Class” for CFTR. The ivacaftor guideline record exists. | The variant-to-drug table. Legacy names and HGVS both circulate. |
| BCHE alleles | BCHE | FDA uses metabolizer words. | No allele list was retrieved. |
| FH alleles | LDLR, APOB, PCSK9 | Gene–disease pairs and inheritance. PCSK9 already needs LOF versus GOF at variant level. | No variant catalog. Large LDLR deletions are part of the allele spectrum and were not listed. |
| Globin alleles | HBB, HBA1, HBA2 | Gene–disease validity. | HbS (Glu6Val), HbC, beta-thalassemia point alleles, and alpha deletions (--MED, -α3.7, and others) were not taken from a nomenclature source this pass. They are the reason a gene symbol is not an allele. |
| GBA1 recombinant alleles | GBA1 | Two diseases, one gene, pseudogene GBAP1. | Gene-conversion alleles are not defined here. A mismatch with the pseudogene is not automatically a pathogenic variant. |
| ACMG “all P and LP” | SF genes | The reporting rule is a class, not a list. | The actual P/LP variants live in ClinVar and in VCEP specifications. ClinGen’s statistics page, read 23 November 2026, reported 13,906 variant-pathogenicity curations. That file was not downloaded. A class rule without a variant identity is not a callable allele. |

## Variant classes that have no representation

| Class | Where it would matter | Current state |
|---|---|---|
| Star allele with defining variants | All CYP calls | Names only. |
| HLA allele group | HLA-B, HLA-A | Names only. |
| TA repeat | UGT1A1 *28 | Absent. |
| Whole-gene deletion | GSTM1, GSTT1, UGT2B17 if ever added | Labels or nothing. |
| Hybrid / gene conversion | CYP2D6, GBA1, CYP2A6 if ever considered | Absent. |
| Complex haplotype | APOE, NAT2, SLCO1B1 *15, TPMT *3A | Printed as one token. |
| Mobile-element or inversion allele | F8 intron 22 inversion is the example laboratories know; the protocol was not opened | Absent. Not asserted as a retrieved breakpoint. |
| Truncating-only rule | TTN secondary finding | The rule is in ACMG Table 1. No transcript and no exon-boundary definition. |
| Mitochondrial SNV | MT-RNR1 | Absent. |
| Repeat expansion | Neurological loci named but not sourced in document 111 | Absent. |
| Somatic allele fraction | Not in scope | Absent, correctly. |

## Conflicts that are allele facts, not clinical choices

These stay unresolved. Picking one would be a clinical decision.

- CYP2D6 *4 position 1846 versus 1847, until the PharmVar numbering note is opened.
- CYP2D6 *41 activity 0.5 versus 0.25. Both were read. They change some diplotype scores and not the *1/*41 phenotype bin.
- DPYD HapB3 0.5 versus the unpublished 0.75 note.
- NAT2 legacy haplotype SNP sets versus CPIC cores.
- HLA two-field name versus a single IMGT/HLA sequence.
- APOE ε2 base identity in the local recommendation versus the two-SNP definition.

## What not to add

- Every extra star in a CPIC workbook that GenomIQ never mentions. Document 30: those show the local lists are samples. They are not automatic gaps to fill in prose.
- dbSNP “clinical significance” strings. Document 30 already found them blended and conflicting. They are not function assignments.
- A pathogenic label copied from a ClinVar sentence inside a group 9 note. That note is not an allele record.
- Population-specific alleles invented to “complete” ancestry. Only alleles a retrieved guideline names (*5, *6, *8, *11, rs12777823, UGT1A1 *6 as described in the DPWG text) are gaps. Others wait for a source.
