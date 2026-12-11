# 73. Evidence-bearing claim inventory

Accessed 23 November 2026. Read-only. Baseline, unchanged: 44 genes, 12 source files, 12 parser groups, 163 numbered sections, 203 phenotype-class records, 567 literature-association rows. The older figure of 176 sections is not used.

## How claims were counted

A claim is one statement that can be checked against a source. A table cell that states a phenotype and a dose is two claims. They share a locator.

Three layers were counted differently, because the material is not equally extractable.

| Layer | Unit | Count | What was done |
|---|---|---|---|
| L1 | Phenotype-class record from document 57 | 203 | Each record is one phenotype or function claim. Where document 60 split a cell, the extra clinical or molecular sentence is a second claim and is listed below |
| L2 | Literature-association row | 567 | Located by file and header line in the task 54 count. Effect size, interval, sample size, and population were not extracted for each row. They are not 567 verified claims |
| L3 | Co-gene conditions CG-01 through CG-16 | 16 | Specified in documents 70 and 71 |
| L4 | Molecular-identity claims that are not themselves one of the 203 | 18 | Listed below. They come from documents 55 and 60 |
| L5 | Extra sentences inside L1 rows | 14 | The bleeding sentence, the APOE allele sentence, the TP53 protein contradictions, the MTHFD1 direction pair, the CYP1A2 bullet, and the SLCO1B1 star-equivalence |

L1 + L3 + L4 + L5 = 203 + 16 + 18 + 14 = 251 claims classified individually. L2 adds 567 located, unverified association rows. Adding those as if they had been read would overstate the audit. The limitation is the audit boundary, not a missing file.

Laboratory-field and failure-state text in documents 62–65 is a specification for a future interpreter. It is not a claim that GenomIQ already makes. It is outside this inventory.

Paragraphs of background biology in the gene files were not split into atomic claims. They are descriptive content. Their permitted use is in document 78 as a class, not as 251 more identifiers.

## Identifier scheme

- `PC-001` through `PC-203` follow the readiness matrix in document 57, in the order listed there: 41 computable, 15 conditional, 11 incorrect, 2 conflicting, 12 insufficient, 116 unsupported, 6 not applicable.
- `SX-01` through `SX-14` are the extra sentences.
- `CG-01` through `CG-16` are the co-gene claims.
- `MI-01` through `MI-18` are molecular-identity claims.
- `LA-set` is the 567-row set. No per-row identifier is assigned until a row is opened against its paper.

## L1, by readiness, as the phenotype claim

The exact genotype strings and line numbers are in document 54. This inventory does not repeat all 203 strings. The claim type for each block:

| IDs | n | Claim type | Current local use | Evidence class used in document 75 |
|---|---|---|---|---|
| PC-001–PC-041 | 41 | Genotype-to-phenotype, matching a retrieved rule | Phenotype label | Clinical guideline |
| PC-042–PC-056 | 15 | Genotype-to-phenotype, only if an extra input is true | Phenotype label | Clinical guideline, partial |
| PC-057–PC-067 | 11 | Local phenotype or risk label that contradicts a retrieved rule | Phenotype or risk | Conflict with a guideline or a reference summary |
| PC-068–PC-069 | 2 | DPYD compound patterns | Phenotype bin | Conflicting guidelines |
| PC-070–PC-081 | 12 | Class asserted without the molecular input | Phenotype or copy-number label | Insufficient |
| PC-082–PC-197 | 116 | Local function, risk, or nickname | Phenotype-like label | See document 61. Mostly not a guideline |
| PC-198–PC-203 | 6 | Not a phenotype calculation | Various | Not applicable or a pending note |

PC-057–PC-067 are the 11 incorrect classifications: CYP2C9 `*2/*2`; CYP2C19 `*1/*17` and `*17/*17`; CYP2D6 `*1/*41`, `*1/*1xN`, `*1/*2xN`; SLCO1B1 TT, TC, and CC; HFE C282Y heterozygote “нет риска”; APOE line 59. Document 60 is the record-level wording.

## Extra sentences

| ID | Locator | Claim | Type | Use |
|---|---|---|---|---|
| SX-01 | group5:80 and bullet group5:69 | Rapid and ultrarapid CYP2C19 have a bleeding risk on clopidogrel | Clinical | Warning |
| SX-02 | group5:220–221 | 521 CC equals SLCO1B1 `*5/*15` and 521 TC equals `*1/*5` or `*1/*15` | Molecular | Recommendation key |
| SX-03 | group4:59 | ε2 is the C allele of rs7412 | Molecular | Recommendation |
| SX-04 | group4:42 | rs7412 C allele, reduced LDL-C response to three statins, level 2B | Association | Descriptive drug note |
| SX-05 | group4:62–63 | ε2 carriers and fenofibrate or ritonavir | Clinical text | Recommendation |
| SX-06 | group8:289 | CC is Pro/Pro in one cell and Arg/Arg in the other | Molecular | Phenotype |
| SX-07 | group8:291 | GG is Arg/Arg in one cell and Pro/Pro in the other | Molecular | Phenotype |
| SX-08 | group8:321 | GG (Pro/Pro) and reduced capecitabine or paclitaxel response | Clinical text | Recommendation |
| SX-09 | group8:315–316 | CC Pro/Pro and GG Arg/Arg, the opposite pairing from SX-08 | Clinical text | Recommendation |
| SX-10 | group3:20–21 and 898–907 | MTHFD1 A genotypes increase methotrexate toxicity | Clinical | Risk |
| SX-11 | group3:27 | The same genotypes protect from methotrexate toxicity | Clinical | Risk, opposite |
| SX-12 | group5:167–168 | CYP1A2 AC and CC are slow | Phenotype | Descriptive |
| SX-13 | group5:174 | CYP1A2 AC is intermediate | Phenotype | Phenotype label |
| SX-14 | group9_TPMT:27 | A May 2026 CPIC note moved no-function plus decreased from possible intermediate to intermediate | Guideline citation | Explanatory |

## Molecular-identity claims

| ID | Claim | Locator or research home | Use |
|---|---|---|---|
| MI-01 | CYP2C9 `*1`, `*2`, `*3`, `*5` are the defined stars used in the score | Research 29 and group5 | Phenotype input |
| MI-02 | CYP2C19 `*38` is the genomic reference and `*1` is also normal. Untested sites are not `*1` | Research 29 | Not stored as a local row |
| MI-03 | CYP2D6 `*5` is a deletion. `*4` is rs3892097. 1846 and 1847 are one variant on different references | Research 34 and 42 | Allele definition |
| MI-04 | `xN` is not an integer copy number | group5:122 | Phenotype, incorrectly |
| MI-05 | NAT2 c.803 is required after the PharmVar reference switch. `*6A` and `*7B` are not the cores | group8:85 and :94 | Phenotype |
| MI-06 | DPYD stars `*2A`, `*5`, `*9A`, `*13` are single-variant legacy labels. HGVS is the stable name | group9_DPYD | Phenotype |
| MI-07 | HapB3 causal base is c.1129-5923C>G. c.1236G>A is a proxy, not the same base | group9_DPYD | Phenotype |
| MI-08 | TPMT `*3A` is one haplotype of the `*3B` and `*3C` variants | group9_TPMT | Phenotype |
| MI-09 | No cysteine allele at AHCY residue 328 was found. p.Tyr328Asp is a different change | group7:107 | Disease claim |
| MI-10 | 844ins68 is a historical name. Phase with T833C is not stored | group7 | Descriptive |
| MI-11 | APOE ε2, ε3, ε4 pairings for the five stored rows match rs429358 then rs7412 | group4:32–36 | Isoform |
| MI-12 | E2/E4 is absent and would be ambiguous without phase | Absence, not a row | Not used |
| MI-13 | GC rs letters have no strand. Genomic TT is not an allele pair of rs7041 | group3:871–873 | Phenotype-like |
| MI-14 | rs6025 has more than one alternate allele. Local F5 T is not an HGVS name | group4:146–148 | Risk |
| MI-15 | F2 GG/GA/AA matches plus-strand rs1799963 G>A as read in document 38 | group4:87–89 | Carrier |
| MI-16 | CYP1A2 “-163C>A” is an older count. The transcript form is c.-9-154C>A. No `*1F` is stored | group5 | Descriptive |
| MI-17 | HLA-B `*15:02` is a two-field group, not one genomic sequence. `*15:11` is a different allele | group9_HLA-B | Carrier |
| MI-18 | VKORC1 C/T genotypes are rs9923231, equated locally with -1639 | group9_VKORC1 | Algorithm input |

## Co-gene claims

CG-01 through CG-16 are the claims in document 71. Their current use is research specification, except where the local file already states the pair: TPMT doses conditioned on NUDT15, the HLA-B carbamazepine table, the warfarin algorithm sentences, and the group7 folate sums. Those local sentences are the GenomIQ claims. The CG identifiers are the evidence assessment of those sentences, not new recommendations.

## What was not given a claim identifier

Drug-recommendation rows in group5 that cite FDA, EMA, or HCSC were not opened as label PDFs. They are a set, `RX-set`, counted in the task 54 table dump and not given per-row identifiers. Using them as regulatory statements is assessed as not permitted in document 78.

Background “функция” paragraphs that restate RefSeq or NCBI Gene summaries are descriptive. They were not atomized.
