# 80. Point 4 completion assessment

Accessed 23 November 2026. Point 4 is the evidence and provenance model. It does not store provenance and it does not score evidence with one number.

## Coverage

All 44 genes are inside the 203 phenotype-class records and the 12 source files. Numbered sections remain 163. The 176 figure is not restored.

Not every sentence in those sections became an identifier. Background pathway paragraphs were classed as descriptive and not atomized. The 567 literature rows were located and not re-read. Drug-label citations were not opened. That boundary is the count below.

## Counts

| Set | n | How counted |
|---|---|---|
| Phenotype-class claims | 203 | One per document 57 record |
| Extra sentences inside or beside those records | 14 | Document 73, SX-01–SX-14 |
| Molecular-identity claims | 18 | MI-01–MI-18 |
| Co-gene claims | 16 | CG-01–CG-16 |
| Individually classified | 251 | Sum of the four rows |
| Literature rows located, not extracted | 567 | LA-set |
| Sources registered | 26 | S01–S26 in document 74 |

## Evidence classes present

Clinical guideline, for the CPIC tables that were opened. Functional statements, mostly local and unrated. Statistical and clinical associations, largely unverified at the paper. Regulatory strings, unopened. Expert notes, including the unpublished DPYD comment and this research series. Biological pathway text. Conflicts, kept as a cross-cutting flag rather than a replacement class.

## Direct, indirect, unknown

Direct for the phenotype tokens that match a table that was read, and for the isoform pairing, the TPMT name, and the phenytoin order when both inputs exist. Partial for conditional phenotypes, two-field HLA, and ancestry-specific warfarin additions. Indirect for local risk multiples, unopened Bastaki-style citations, and secondary DPWG reprints. Unknown for all 567 literature rows, all unopened labels, GC strand, F5 HGVS, TP53 protein, and MTHFD1 direction.

## Use that exceeds evidence

The 11 incorrect phenotype labels, the bleeding sentence, the SLCO1B1 function words, the HFE clinical grades, the APOE C-allele sentence, NAT2 normal and ultra-slow, CYP1A2 metabolizer words, thiopurine doses without NUDT15, warfarin as a metabolizer class, and any FDA cell treated as a quotation. The 116 unsupported phenotype classes are not actionable. Their association sentences stay unconfirmed.

## Unresolved conflicts

CF-01 through CF-12, except that CF-13 is a settled CPIC version change the file has not followed, and CF-14 is a settled terminology change that still cannot be applied to 521 alone. The live scientific or identity conflicts are DPYD 0.5 versus unpublished 0.75, CPIC versus DPWG on two DPYD patterns, `*41` activity value without a threshold change, NAT2 legacy names, AHCY Y328C, GC strand, F5 alleles, TP53 bases, MTHFD1 direction, CYP1A2 words, the unread May 2026 TPMT note, and CPIC versus DPWG warfarin methods.

## Sources not fully in hand

PharmVar interactive grid and API. CYP1A1 and CYP1A2 CPIC definition files, HTTP 404. Carbamazepine guideline PDF, not re-opened. Full TPMT 2025 PDF and the May 2026 note, not re-opened. DPWG monograph PDFs. FDA and EMA label PDFs. The 567 primary papers. DPYD guideline that would carry 0.75, not found published. Box 1 warfarin coefficients, not recopied.

## Deterministic versus informational

Suitable later as phenotype rules, and only as those rules: the 41 matching tokens, the TPMT phenotype name, and the five APOE isoforms. Suitable later as guideline interpretations when inputs exist: phenytoin order, HLA-B*15:02-positive avoidance, and the Strong or Moderate amitriptyline cells.

Informational only: the 567 rows, unopened labels, pathway text, folate sums, GST combinations, optional amitriptyline cells, unread thiopurine grid cells, warfarin until covariates exist, and every conflict that has no chosen rule.

## Provenance model

Document 79 defines Claim, Source, Evidence, ClaimEvidence, Applicability, Conflict, GuidelineRecommendation, RegulatoryStatement, ReviewEvent, and Version. Many-to-many links support one source to many claims and one claim to many sources. Immutability and successor links support history. Forward and reverse trace are both specified. They are not implemented. A missing link means the interpretation is not guideline-backed.

## Point 4

The model and the audit boundary are complete. A row-by-row verification of 567 papers and of the regulatory labels is not complete, and it is recorded as not complete. No production file, parser, or database was modified.
