# 132. Pharmacogenomic use-case matrix

Accessed 23 November 2026. Research only. This matrix is the pharmacogenomic half of document 131. It does not restate every allele table from documents 45, 57, and 70. It records, for each use case, which layer fails first.

Statuses and the shared assay and software gaps are defined in document 131. A genotype row in the knowledge base is not, by itself, support.

## Layer key

| Layer | What “present” means here |
|---|---|
| Identity | The allele or genotype the rule uses is defined in a source that was read, and the local token matches that definition |
| Phenotype rule | A retrieved map assigns a class, and the local label matches it for the token in question |
| Evidence | The primary output’s source was opened, and document 78 permits that use |
| Co-gene or context | Every mandatory partner and covariate is identified |
| Assay | Document 62’s fields for this conclusion are specified. They are not stored on a result |
| Software | A check withholds the output when a precondition fails. The current matcher does not do this |

## Matrix

| ID | Identity | Phenotype rule | Evidence for the primary output | Co-gene or context | First failure | Status |
|---|---|---|---|---|---|---|
| UC-PGX-01 | *2, *3, *17 defined. *1 is not a default for untested sites | Normal, intermediate, and poor tokens in the computable set match. Rapid and ultrarapid are collapsed locally | Phenotype bins were read in S01 and S02. The bleeding sentence contradicts S01 Table 2. PPI and other drug rows are a different use case | None for the phenotype. Clopidogrel action was not separated from the contradicted warning | Local class collapse and the warning | `partially_supported` |
| UC-PGX-02 | CYP2C9 *2 and *3, and rs9923231, are identified as inputs. *2/*2’s local poor label is stale | CYP2C9 has a phenotype. VKORC1 has no metabolizer phenotype | S04 describes Gage or IWPC. Coefficients were not recopied. S23 is a different method | Covariates mandatory. CYP4F2 and rs12777823 optional and external | Missing covariates, and an unexecutable equation | `blocked_by_missing_input` |
| UC-PGX-03 | Named TPMT stars, including *3A as one haplotype when phased | 2025 classes match the diplotypes document 57 called computable | Document 78 permits the name | NUDT15 is not an input to the name | Dose text sits in the same file and is not gated | `partially_supported` |
| UC-PGX-04 | NUDT15 alleles were not re-copied | Each gene keeps its own phenotype. There is no combined name | Three cells were quoted. The rest of the grid was not extracted | NUDT15 mandatory for the dose | Partner absent | `blocked_by_missing_input` |
| UC-PGX-05 | *15:02 is a two-field group, not one sequence. HLA-A has no record | Carrier status, not a metabolizer class | Positive-avoidance branch is the local quotation of PMID 29392710. The PDF was not re-opened. FDA wording differs. Q-05 | HLA-A mandatory for both-negative and for *31:01-positive. History mandatory for the tolerance row | Full table lacks HLA-A. Positive branch is a partial output | `partially_supported` |
| UC-PGX-06 | Same *15:02 identity | Carrier status | Local row only. Dedicated PDF not re-opened | HLA-A was not added on the text that was read | Evidence is a quotation, and a negative needs an assay menu | `partially_supported` |
| UC-PGX-07 | Both genes are internal. HLA-A is not an input | CYP2C9 score after a real HLA-B result. *2/*2 is intermediate in S03 and poor in the local cell | Table 3 was read. Document 78 permits the order when HLA-B negativity is real | Naive status or the three-month history | Untested HLA-B, and the stale *2/*2 label | `partially_supported` |
| UC-PGX-08 | Both genes are internal | Each phenotype must be determinate. Rapid is not ultrarapid. xN has no score | Table 4 Strong and Moderate cells were read. Optional cells are sparse by the paper’s own statement | Both phenotypes mandatory. Depression dose context mandatory | Local labels do not supply those phenotypes for the rows that were wrong | `partially_supported` |
| UC-PGX-09 | rs4149056 is real and is not a diplotype | 2022 function classes. No “intermediate” | S05 was read. Local 521 sentences are Q-10 | No second gene for these drugs. Phase and rs2306283 are mandatory before a star | Diplotype absent | `blocked_by_missing_input` |
| UC-PGX-10 | ABCG2 rs2231142 is defined in S05 and is not stored | Two separate phenotypes | The poor-function rosuvastatin limit was read. Supplement cells were not copied in full | ABCG2 mandatory for its half. Ancestry note is context, not a genotype | Partner absent, and SLCO1B1 diplotype absent | `blocked_by_missing_input` |
| UC-PGX-11 | CYP2C9 stars used by the score are defined. SLCO1B1 diplotype is not | Two separate phenotypes | S05 assigns fluvastatin to both | Both mandatory for a complete fluvastatin reading | SLCO1B1 diplotype absent | `blocked_by_missing_input` |
| UC-PGX-12 | HGVS is the stable name. Transcript version must be named | Computable heterozygotes and two no-function homozygotes match published values. Compounds are CF-02 | CPIC bins were read. FDA partial-deficiency wording differs. 0.75 is unpublished | Tested-site list mandatory before score 2 | Site list absent, and the dose conflict is open | `partially_supported` |
| UC-PGX-13 | Cores for the computable diplotypes were read. *5 is a deletion class. xN is not a count | 2019 consensus bins for those integer diplotypes. *1/*41 is normal under both activity values and intermediate in the local row | The phenotype map was read. No drug recommendation is the objective of this row | Copy number, hybrid identity, and a dropout statement are mandatory before *1/*1 or a duplication is complete | Those assay facts are not stored. The matching integer tokens remain a partial output | `partially_supported` |
| UC-PGX-14 | Depends on UC-PGX-13 | The phenotype is not the drug sentence | CPIC and FDA statements that were retrieved do not match the local attribution | Q-09 | The drug sentence | `blocked_by_missing_evidence` |
| UC-PGX-15 | c.803 is required and is absent locally | 2025 table has rapid, intermediate, poor, indeterminate. No normal and no ultra-slow | Hydralazine is the actionable CPIC drug in the catalog that was read. The local isoniazid percentages were not tied to an opened 2022 document | Core identity mandatory | Allele crosswalk absent | `blocked_by_missing_knowledge` |
| UC-PGX-16 | *57:01 was not stored as a genotype | No local phenotype | Other CPIC and FDA texts exist and were not loaded as rows | The allele itself | No row to match | `blocked_by_missing_knowledge` |
| UC-PGX-17 | *58:01 was not stored as a genotype | No local phenotype | Same | The allele itself | No row to match | `blocked_by_missing_knowledge` |
| UC-PGX-18 | Both sites on NM_000041.4. Phase when both are heterozygous | Isoform, not a metabolizer | Document 78 permits the five isoforms as identity | Phase is conditional | E2/E4 and the reversed line 59 | `partially_supported` |
| UC-PGX-19 | Depends on UC-PGX-18 | The isoform is not the label rule | The label PDF was not read | Drug context | Unopened label | `blocked_by_missing_evidence` |
| UC-PGX-20 | Same CYP2C19 identity as UC-PGX-01 | Phenotype bins exist. The local dose row groups drugs | FDA sections differ by drug. CPIC PPI Table 1 was used for bins, not copied as one universal dose | Drug identity mandatory | Grouped attribution | `blocked_by_missing_evidence` |
| UC-PGX-21 | F2 rs1799963 alleles were read. F5 T is not one HGVS allele | No metabolizer model. `not_applicable` for that request | F2 descriptive content is permitted. Multiples in the cells were not a retrieved scale | The other gene is not required. Family history is context in an alert, not a stored input | F5 identity, and the contraceptive sentence | `partially_supported` |
| UC-PGX-22 | C677T and A1298C were verified externally | No metabolizer bins. ACMG says activity is lower and advises against this testing use | The negative recommendation was read | A second folate gene does not repair the use | The use itself | `not_in_scope` |

## What a partial row still allows

For the ten `partially_supported` rows, the allowed slice is the one document 78 or document 57 already limited:

- UC-PGX-01: normal, intermediate, or poor for a token that was called computable. The combined rapid/ultrarapid label and the bleeding sentence stay out.
- UC-PGX-03: the TPMT name. The dose stays in UC-PGX-04.
- UC-PGX-05: a positive *15:02 avoidance statement from the local quotation, at the resolution the assay actually reported. Both-negative stays out.
- UC-PGX-06: the local one-gene sentence, identified as a local quotation.
- UC-PGX-07: the order of HLA-B then CYP2C9 when HLA-B is a real result and the CYP2C9 token is one the 2020 map and the local file agree on. *2/*2 is not that token.
- UC-PGX-08: no joint cell from the current local labels. A single gene can be discussed only when that gene’s phenotype is one of the determinate computable tokens.
- UC-PGX-12: the computable DPYD patterns under the published activity values. Score 2, 0.75, and the unscored DPWG compounds stay out.
- UC-PGX-13: the integer diplotypes document 57 listed as computable. xN and *1/*41’s local intermediate label stay out.
- UC-PGX-18: the five isoform strings. Disease and drug text stay out.
- UC-PGX-21: an F2 carrier genotype as description. A summed F2-plus-F5 score stays out.

None of these slices is emitted by a precondition check today. The matcher can still return the surrounding cell.

## Drug rules that share a phenotype and do not share an action

CYP2C19 phenotype is an input to UC-PGX-01, UC-PGX-08, and UC-PGX-20. The three actions are different tables. CYP2C9 phenotype is an input to UC-PGX-02, UC-PGX-07, and UC-PGX-11. VKORC1, HLA-B, and SLCO1B1 are not interchangeable partners. CYP2D6 phenotype is an input to UC-PGX-08, UC-PGX-13, and UC-PGX-14. A cleared phenotype token does not clear the drug sentence.

No production file was changed.
