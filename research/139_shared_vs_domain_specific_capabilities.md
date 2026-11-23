# 139. Shared and domain-specific capabilities

Accessed 23 November 2026. Research only. Document 106 already split a core from a pharmacogenomic extension and a disease-review extension. This file says which of those pieces the use cases in document 131 actually share, and which look shared because they mention the same gene.

## Reusable across pharmacogenomic use cases

| Component | Use cases that share it | Limit on reuse |
|---|---|---|
| Assay envelope and the fifteen emission states | All UC-PGX rows | The envelope is specified and not stored. Sharing the specification does not fill it |
| Version binding | All UC-PGX rows | Workbook date, guideline date, and transcript version are different bindings. One date does not cover the others |
| Provenance shape from document 79 | All rows | A claim without a link is not guideline-backed. The shape is shared. The links are not |
| CYP2C9 activity score and bins | UC-PGX-02, UC-PGX-07, UC-PGX-11 | The phenotype can be shared. The drug action cannot. *2/*2’s stale local label contaminates every one of these until G-08 is closed |
| CYP2C19 bins | UC-PGX-01, UC-PGX-08, UC-PGX-20 | Same split. The collapsed rapid/ultrarapid row contaminates all three |
| CYP2D6 score and 2019 thresholds | UC-PGX-08, UC-PGX-13, UC-PGX-14 | UC-PGX-13 is the phenotype. The other two add different drug rules and, for amitriptyline, a second gene |
| HLA-B*15:02 two-field carrier status | UC-PGX-05, UC-PGX-06, UC-PGX-07 | Positive *15:02 does not mean the same action for carbamazepine, oxcarbazepine, and phenytoin. HLA-A is mandatory only for some carbamazepine rows |
| Missing-partner refusal | UC-PGX-04, UC-PGX-05, UC-PGX-10, UC-PGX-02 | The refusal is shared. The partner is not. NUDT15 normal is not an HLA-A negative and is not a warfarin covariate |
| Quotation versus derived result | All rows | The matcher’s quotation is the current behavior. It is not the reusable rule |

TPMT’s phenotype rule is not reused by another use case. The dose in UC-PGX-04 consumes it and adds NUDT15. DPYD’s score is not a CYP activity score. APOE’s isoform rule is not a metabolizer rule. NAT2 has no normal-function class to share with the CYP genes.

## Reusable between pharmacogenomics and a future diagnostic review

Only the core in document 106:

- A variant on a named sequence, distinct from an allele definition.
- Assembly, transcript, and HGVS as versioned names.
- Assay capability and the failure states.
- Claim, source, and evidence.
- A rule shell that is allowed to return an empty clinical output.

HFE can be cited by both extensions. The genotype observation is the shared part. The iron-disease class is the diagnostic extension and still needs iron studies. It is not a pharmacogenomic phenotype.

A mitochondrial variant, a copy-number state, and a structural allele can be named in the core. No current pharmacogenomic or diagnostic use case has a rule that interprets a mitochondrial variant. CYP2D6 copy number and GSTM1 copy number are different rules. They share the idea of an integer. They do not share a phenotype.

## Domain-specific to pharmacogenomics

Star-allele definitions, HLA names at a stated resolution, activity values, metabolizer and transporter classes, drug identity, and the CG joint conditions. Document 106. A diagnostic HPO term does not enter these rules. A CPIC strength word does not enter a diagnostic draft.

These conditions are specific to one drug even when the phenotype is shared:

| Phenotype | Drug-specific rule |
|---|---|
| CYP2C19 | Clopidogrel implications, PPI doses, and amitriptyline cells are three rules |
| CYP2C9 | Warfarin algorithm, phenytoin order, and fluvastatin half are three rules |
| CYP2D6 | The phenotype, the amitriptyline cell, and the unresolved tamoxifen and metoprolol sentences are three rules |
| HLA-B*15:02 | Carbamazepine table, oxcarbazepine local row, and phenytoin order |
| SLCO1B1 | Five statins without a second gene, rosuvastatin with ABCG2, fluvastatin with CYP2C9 |
| TPMT | The name, then the thiopurine table |
| DPYD | Fluoropyrimidine score. Tegafur was already recorded as not actionable. That exception is specific |

## Domain-specific to diagnostic review

HPO identifiers and the rule that missing phenotypes turn ranking off. Inheritance and the single-sample limit. Gene-disease validity per disease. The inspection order in document 95. The result classes in document 97. Secondary findings as an opted-in policy. None of these is required to report a TPMT phenotype. None of them is supplied by having reported one.

Indication-specific lists are not interchangeable. A neurodevelopmental HPO set does not prioritize a cancer panel. A definitive validity for one disease does not transfer to another disease on the same gene. Document 95.

## Similar use cases with different rules

| Pair | Shared surface | Different rule |
|---|---|---|
| UC-PGX-01 and UC-PGX-20 | CYP2C19 phenotype | Clopidogrel table versus per-drug PPI evidence |
| UC-PGX-03 and UC-PGX-04 | TPMT phenotype | Name versus two-gene dose |
| UC-PGX-05 and UC-PGX-06 | *15:02 positive | Four-row table with HLA-A versus a one-gene local row |
| UC-PGX-05 and UC-PGX-07 | *15:02 | HLA-A is in one and not the other. CYP2C9 is in the other |
| UC-PGX-09, UC-PGX-10, UC-PGX-11 | The word statin | Three gene sets |
| UC-PGX-13 and UC-PGX-14 | CYP2D6 class | Phenotype versus an unresolved drug attribution |
| UC-PGX-18 and UC-PGX-19 | Isoform | Identity versus an unread label |
| UC-PGX-02 and UC-DX-03 | Cardiovascular words | A dose algorithm versus Mendelian review |
| UC-PGX-12 and UC-DX-04 | A cancer drug and a cancer-risk review | An activity score versus germline predisposition |
| UC-PGX-21 and UC-DX-06 | Clotting genes | Two carrier descriptions versus an inheritance review |
| UC-DX-01 and UC-DX-07 | A candidate list | A named indication versus a list that cannot start without HPO |
| UC-DX-09 and UC-PGX-13 | Copy number | A diagnostic structural call versus a CYP2D6 multiplier |

Combining any of these pairs because they share a gene would attach the wrong mandatory input. The dependency specifications in document 134 are the boundary.

No production file was changed.
