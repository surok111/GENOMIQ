# 22. Knowledge-domain inventory

Audit date: 23 November 2026.

This inventory describes the knowledge already present in GenomIQ and the domains that are absent or only narrative. It is a structural audit of the current repository. It is not a catalog of all human genetics, and it does not certify the clinical text.

## What was inspected

- Authored sources: 12 files, `data/group1_detox.txt` through `data/group9_VKORC1.txt`.
- Parsed artifact: `data/parsed_knowledge_base_clean.json`.
- Parser: `src/md_parser.py`. A file becomes one group. A gene is `num`, `header`, `intro`, and `sections`. A section is `code`, `title`, `tables`, `pharmacogenomics`, `bullets`, and `text`. Tables are classified as genotype, pharmacogenomic, or other. Other tables are dropped.
- Group field `interactions`: filled only when a heading matches “Взаимодействия”. That heading exists in `data/group7_folate.txt`. The other eleven groups still have the field, with an empty parsed body.
- Matcher and alerts: `src/interpreter.py`, including `KNOWN_VARIANTS` and hardcoded notes for F2, F5, CYP2C19, MTHFR, and SLCO1B1.
- Prior research `01` through `21`, including the 23 November 2026 baseline: 12 parser groups, 44 gene records, 176 sections, `LCT` as an alias on `MCM6 / LCT`.

Counted from the clean JSON in this audit, without rewriting it:

| Object | Count |
|---|---|
| Groups | 12 |
| Gene records | 44 |
| Sections | 176 |
| Genotype-table rows | 291 |
| Pharmacogenomic-table rows | 497 |
| Bullets | 583 |

Representation labels used below:

1. **Explicit** — a field or stable column carries the fact.
2. **Unstructured** — the fact is in prose or a free-text cell.
3. **Partial** — some genes or some instances have it.
4. **Code-implied** — the matcher or a dictionary assumes it, and the knowledge base does not store it as data.
5. **Absent** — not found as a usable knowledge object.

A developer can often infer a relationship by reading a paragraph. That paragraph is unstructured knowledge. It is not a relationship the software can traverse.

## Current record shape

The unit of knowledge is a gene inside a thematic group. The unit of interpretation is a genotype string matched to a row, or a pharmacogenomic row matched by drug and genotype text. Recommendations are sentences in cells. There is no entity for a variant independent of a gene section, no entity for a drug independent of a row, and no entity for a relationship independent of a sentence.

Provenance inside the clean JSON is the source file name, the gene header, and the section code. Source, version, and evidence class are not fields. Many cells name CPIC, FDA, ClinPGx, or a paper inside the sentence.

## Domain A — gene and molecular biology

| Topic | State | Where it appears |
|---|---|---|
| Gene symbol | Explicit, partial | Header text. `LCT` is an alias, not a 45th record. |
| Aliases | Partial, unstructured | Some general-information tables (“другие символы”). |
| HGNC id | Partial | Rare. CYP1A1 records HGNC-style identity in prose; most genes do not. |
| NCBI Gene id | Partial | Group 9 files store NCBI Gene ids. Many group 1–8 records do not. |
| Ensembl id | Partial | Present for some vitamin and cancer genes (for example CYP1A1 `ENSG00000140465`). Not a required field. |
| Genomic coordinates and build | Partial, unstructured | A minority of records mention a locus, GRCh38, or a chromosome band. Builds are not paired with every variant. |
| Clinically chosen transcript | Absent as a rule | A few HGVS strings use a transcript (`NM_000110.4` on DPYD ClinVar lines). There is no transcript-selection policy. |
| Gene and protein function | Unstructured | General-information cells and bullets, often a short mechanism. |
| Expression and tissue | Unstructured, rare | Example: HFE transcript distribution in prose. Not a dataset. |
| Pathways | Unstructured, local | Folate cycle, antioxidant enzymes, warfarin algorithm, statin transport. No pathway identifier and no shared reaction objects. |
| Gene-gene interaction | Unstructured, one section | Folate interaction table. Other joint effects are sentences (TPMT with NUDT15, VKORC1 with CYP2C9, HLA-B with HLA-A). |
| Regulatory variants | Partial, unstructured | VKORC1 c.-1639, MCM6 upstream of LCT, some promoter notes. Not typed as regulatory. |
| Loss- and gain-of-function | Partial, unstructured | PCSK9 and LPL rows use LOF/GOF words. Most variants are “risk” or “function” prose. |
| Dominant-negative and other mechanisms | Absent | Not a represented class. |

## Domain B — genetic variation

| Topic | State | Limit |
|---|---|---|
| SNV | Partial | Usually a genotype letter pair (`C/T`) or an rs id in prose or in `KNOWN_VARIANTS`. |
| Small indel | Partial, code-implied | `844ins68` is a name in the folate table and a token in `KNOWN_VARIANTS`. It is not a structured allele. |
| Synonymous, missense, nonsense | Unstructured | Amino-acid names appear (`R46L`, `Ile462Val`) without a consequence ontology. |
| Splice | Partial | DPYD `c.1905+1G>A` is stored and, for `*2A`, mapped in code. Splice effect is not a typed consequence. |
| Regulatory variant | Partial | See domain A. |
| Structural variant, CNV, gene deletion | Absent as a class | ClinVar copy-number lines are pasted into group 9 notes. They are not matchable variants. |
| CYP2D6 copy number | Partial string | `*1/*1xN` is a genotype label. Copy number, tandem structure, and which allele is duplicated are not data. |
| GSTM1 / GSTT1 null | Partial | Presence and null are genotype labels in group 8, not a copy-number measurement. |
| Repeat expansion | Absent | No locus. |
| Mitochondrial variant | Absent | SOD2 is a nuclear gene whose product is mitochondrial. No mtDNA variant. |
| Mosaicism | Absent | — |
| Complex allele and haplotype | Partial, unstructured | APOE isoforms are two-SNP combinations in one cell. CYP star alleles are names. Defining variants are not a table. |
| Star allele | Partial string | Common in groups 5 and 9. PharmVar was not available (HTTP 401 on 23 November 2026). |
| Diplotype | Partial string | `*1/*2` style cells. Phase is assumed by the slash, not recorded. |
| Phased versus unphased | Absent | — |

`KNOWN_VARIANTS` in the interpreter maps a subset of names to a reference and alternate base, or, for three DPYD stars, to an HGVS string. That dictionary is code. It is not a variant catalog, and it does not state transcript or genome build.

## Domain C — functional and clinical consequence

| Topic | State |
|---|---|
| Molecular and protein consequence | Unstructured inside “function” cells. |
| Residual activity and activity score | Partial. DPYD activity scores 2, 1.5, 1, 0.5, and 0 are prose. CYP activity values are not stored per allele. |
| Metabolizer phenotype | Explicit as a column on some tables (groups 5 and 9). The column is a label on a row, not a rule that computes the label. |
| Pathogenicity | Partial and unsafe as a class. An `ACMG` column exists on many genotype tables. Closure question 2 found that this header is a local label. MTHFR TT “Pathogenic” is not an ACMG classification. |
| Clinical significance versus actionability | Collapsed. The same cell can mix a biochemical effect, a disease word, and a prescribing verb. |
| Penetrance and expressivity | Rare prose. FUT2 and Norwalk virus is one narrative example. No penetrance field. |
| Disease association | Unstructured, wide, and uneven. OMIM-style numbers appear in some vitamin and immune tables. Validity, inheritance, and action are not separated. |
| Risk association | The dominant content of groups 1–4, 6, and 8. Often a direction of effect plus a level number. |
| Phenotype uncertainty | Rare. TPMT “Possible Intermediate” and “Not found” appear as words. No uncertainty type. |

## Domain D — inheritance and genetic architecture

| Topic | State |
|---|---|
| Autosomal recessive | Unstructured examples: AHCY, VDR VDDR2A, LPL familial chylomicronemia, HFE compound heterozygote in an OMIM note. |
| Autosomal dominant | Unstructured examples: PCSK9 gain-of-function, FUT2 secretor described as dominant. |
| X-linked | Absent. |
| Mitochondrial inheritance | Absent. |
| Compound heterozygosity | One HFE narrative. DPYD diplotypes imply it without a zygosity model. |
| Homozygosity and heterozygosity | Implicit in genotype strings (`TT`, `*4/*4`). Not linked to an inheritance model. |
| De novo, segregation, parental origin | Absent. |
| Incomplete penetrance, variable expressivity | Absent as data. |
| Oligogenic and polygenic models | Absent. Multi-gene folate bullets are narrative risk statements, not a model. |
| Gene dosage | Only as star-duplication strings and null-genotype labels. |
| Allele-specific effect | Partial in star-function words (“no function”, “decreased”). Not queryable. |

The matcher does not implement recessive versus dominant logic. Two variants in one gene do not produce a compound-heterozygote object.

## Domain E — pharmacogenomics

Present in strength for nine genes that have CPIC pairs marked for recommendation in the 23 November 2026 catalog: CYP2C9, CYP2C19, CYP2D6, SLCO1B1, NAT2, DPYD, HLA-B, TPMT, VKORC1. Group 5 and group 9 hold most of the prescribing sentences. Many other genes have pharmacogenomic tables that are curated associations (ClinPGx-style levels in the text), not guideline rules.

| Connection | State |
|---|---|
| Gene to drug | Rows. The drug is a cell, not a drug entity. |
| Variant or star to metabolizer label | Row lookup. |
| Allele function to activity score to phenotype | Not computed. DPYD scores are written out. CYP scores are not. |
| Enzyme or transporter activity to exposure | Prose (“concentration rises”). |
| Exposure to response or toxicity | Often the same sentence as the exposure claim. |
| Dosing recommendation | A sentence. Conditions are inside the sentence. |
| Contraindication | Words such as “не назначать” or “противопоказан” in cells. Source strength is inside the same cell. |
| Multi-gene recommendation | Unstructured conditions: NUDT15 on TPMT, CYP2C9 on VKORC1, HLA-A*31:01 beside HLA-B*15:02. ABCG2 and CYP4F2 are not records. |
| Drug-drug-gene | Rare phrases (eliglustat, CYP3A4 inhibitors). No medication list is an input. |
| CPIC versus FDA versus DPWG | Not separate statements. Closure document 20 showed these sources disagree for several current sentences. |

The system can display a stored sentence for a matched genotype. It cannot derive a phenotype from allele functions, then derive an exposure direction, then select a recommendation that applies only when a second gene was tested.

## Domain F — disease and phenotype

| Topic | State |
|---|---|
| Gene-disease | Unstructured. OMIM numbers in some tables. |
| Variant-disease | The genotype row’s clinical-risk cell. |
| Phenotype terminology (HPO) | Absent. |
| Feature combinations and differential diagnosis | Absent. |
| Age of onset and progression | Absent. |
| Overlapping phenotypes | Narrative only, where two diseases share a sentence. |
| Conflicting phenotype evidence | Not represented. One cell is one string. |

A report cannot take a set of clinical findings and return candidate genes. It can take a gene result and return the row text.

## Domain G — population and ancestry

Frequencies appear as text in some genotype tables, sometimes labeled Europe, sometimes unlabeled. They are not gnomAD counts, not tied to a dataset version, and not marked as unsuitable for phenotype assignment.

Ancestry is a clinical condition in one VKORC1 paragraph (CPIC warfarin 2017). The closure document approved a fuller quotation of that paragraph for later implementation. The knowledge base still stores the shorter paragraph. Ancestry is not a general constraint type. Broad ancestry labels are not treated as genotypes anywhere else in a structured way.

Founder variants and reference-population limits are not objects.

## Domain H — laboratory and testing

Absent as knowledge: assay method, gene panel content, coverage, analytical sensitivity, no-call, allele dropout, phase method, CNV detection capability, genome build of the test, transcript version used by the test, and quality metrics.

The matcher has a few negative rules that are code, not laboratory knowledge: a bare MTHFR `TT` is not treated as C677T unless the result text identifies the variant; Factor V Leiden identity is required before the Leiden alert. Those guards show that nucleotide identity is unsafe. They do not describe what the laboratory did not interrogate.

Group 9 files record that some OMIM pages did not open. That is a provenance note, not a test limitation.

## Domain I — clinical context

The knowledge base does not store a patient. Some sentences depend on context that is not a condition object:

- carbamazepine-naive versus prior tolerant use;
- adult versus child (pantoprazole in the FDA table, outside the current PPI sentence);
- pregnancy and neural-tube-defect prevention;
- concomitant inhibitors;
- organ function and indication;
- family history in the F2 and F5 interpreter alerts.

Those dependencies sit inside sentences or inside interpreter strings. Patient context and genetic facts are not separate inputs.

## Evidence classes currently collapsed

The authored text mixes five kinds of knowledge that a reasoning system has to keep apart:

| Class | Examples in the current files | Usable as a prescribing rule |
|---|---|---|
| Mechanism | Enzyme function, “loss of function”, pathway prose | No |
| Statistical or curated association | ClinPGx level 3 rows, risk directions | No |
| Guideline recommendation | CPIC strength words in group 9 | Only with drug, phenotype, and co-gene conditions |
| Regulatory labeling | FDA section named inside some group 5 cells | Only for the section that was actually retrieved |
| Local synthesis | Group introductions, folate interaction advice, interpreter alerts | No, until a specialist and a source agree |

Document 20 left most disputed prescribing sentences unresolved. This inventory does not reopen those decisions. It records that the data shape cannot hold the distinction those decisions require.

## Source status for this audit

Reviewed earlier in this project, and used here as evidence of scope rather than re-fetched in full:

- CPIC gene, pair, and recommendation extracts, 23 November 2026 (`research/sources/`).
- FDA Table of Pharmacogenetic Associations snapshot, 23 November 2026.
- CPIC warfarin guideline PDF, 2017.
- ACMG MTHFR statement, 2013, PMID 23288205. Erratum not opened.
- ClinPGx annotations of three DPWG recommendations. KNMP PDFs not opened.

Identified as the right authorities and not reviewed as databases in this pass:

- HGNC, NCBI Gene, Ensembl, RefSeq, ClinVar, ClinGen, OMIM, Orphanet, HPO, gnomAD, PharmVar (HTTP 401), DPWG primary files, EMA, HCSC, Swissmedic product texts, AMP/ACMG sequence-interpretation criteria (Richards et al. 2015 and later ClinGen updates).

A failed or unread source is not evidence that the domain is empty in the world. It is evidence that GenomIQ does not yet contain that knowledge.

## What this inventory refuses to conclude

The 44 records are the current database. They are not a declared ceiling on GenomIQ. Adding genes without allele definitions, evidence classes, laboratory limits, and multi-entity relationships would enlarge the same lookup table. The missing layer is the relationship substrate described in documents 23 through 26.
