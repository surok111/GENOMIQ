# 131. Clinical use-case catalogue

Accessed 23 November 2026. Research only. A use case is a laboratory workflow with one primary output. It is not a clinical recommendation, and this catalogue does not authorize that output.

Tasks 28–88 supply allele identity, phenotype rules, co-gene conditions, evidence limits, and dependency status. Tasks 89–109 specify a future sequencing-review workflow and a knowledge representation. They are not implemented. No documents numbered 110–130 were in `research/` for this audit. This file does not reopen those source reviews.

The live interpreter matches a genotype string to stored text. Document 109 records that it does not represent alleles, phase, copy number, partners, or provenance. Document 78 permits a narrow set of phenotype tokens and a narrower set of guideline statements, only when their own inputs exist. Permission in a research document is not a running check.

## How status is assigned

The status is the readiness of the primary output. A use case is only as ready as its weakest mandatory dependency.

| Status | When it is used |
|---|---|
| `supported_for_limited_reporting` | Every mandatory input for a quotation or a permitted phenotype token is stored, and a check exists that withholds the companion sentence document 78 does not permit |
| `supported_for_guideline_based_interpretation` | A retrieved guideline table defines the output, every mandatory input can be evaluated, conflicts that touch the output are closed, and the check above exists |
| `partially_supported` | At least one output is permitted by document 57 or 78 for a determinate input, and at least one mandatory part of the same use case is blocked |
| `informational_only` | The local text can be shown as a citation or a pathway sentence. It is not an interpretation |
| `blocked_by_missing_knowledge` | The allele, diplotype, or phenotype rule required for the primary output is undefined or contradicted in the local record |
| `blocked_by_missing_assay_capability` | The primary output depends on a laboratory capability that is not an input |
| `blocked_by_missing_evidence` | The sentence the laboratory would need was not retrieved, or two authorities disagree and no choice is recorded |
| `blocked_by_missing_input` | A mandatory gene, diplotype, covariate, or history is absent. Absence is not filled with a normal or negative value |
| `not_in_scope` | The product decision that would include this output has not been made, or a retrieved guideline advises against the use |

No use case meets either `supported_*` bar. Two shared gaps apply to every row and are registered once in document 137: the assay envelope in document 62 is not an input, and the deterministic rule layer in documents 105 and 109 is not built. Those gaps are why nothing is marked supported. They are not used to erase the difference between a permitted phenotype token and a missing partner gene. That difference is the status below.

Intended user, unless a row says otherwise: a laboratory scientist or a clinical reviewer using GenomIQ as a draft. The signing clinician remains outside the software. Document 97 keeps that split for any future diagnostic draft. The same split applies here to pharmacogenomics.

## Pharmacogenomic use cases

| ID | Primary objective | Status | Weakest case-specific dependency | Anchor |
|---|---|---|---|---|
| UC-PGX-01 | CYP2C19 phenotype, then a clopidogrel statement | `partially_supported` | Computable normal, intermediate, and poor tokens exist. The local row collapses rapid and ultrarapid. SX-01 asserts a bleeding risk that S01 Table 2 does not support. Labels were not opened | Documents 57, 60, 74 S01, 78 |
| UC-PGX-02 | Warfarin dose from CYP2C9, VKORC1, and covariates | `blocked_by_missing_input` | Covariates are mandatory and are not stored. Coefficients were not recopied. DPWG percents are a second method | Documents 67, 70 CG-03, 76 CF-12, 82 pattern 2 |
| UC-PGX-03 | TPMT metabolizer name | `partially_supported` | Named diplotypes match the 2025 table. The same file carries dose text that assumes NUDT15 | Documents 57, 78, CG-01 |
| UC-PGX-04 | Thiopurine starting dose from TPMT and NUDT15 | `blocked_by_missing_input` | NUDT15 is not a gene record. The full dose grid was not re-extracted. Q-06 is unsigned | Documents 70 CG-02, 78, 12 Q-06 |
| UC-PGX-05 | Carbamazepine decision from HLA-B*15:02 and HLA-A*31:01 | `partially_supported` | The *15:02-positive avoidance branch is the local CPIC quotation. Both-negative and *31:01-positive need HLA-A. The guideline PDF was not re-opened. Q-05 is unsigned | Documents 70 CG-04, 78, 12 Q-05 |
| UC-PGX-06 | Oxcarbazepine avoidance when HLA-B*15:02 is positive | `partially_supported` | The local row is a one-gene statement. The oxcarbazepine PDF was not re-opened. A negative is only as wide as an assay menu that is not stored | Documents 68, 82 pattern 16, 63 |
| UC-PGX-07 | Phenytoin and fosphenytoin, HLA-B then CYP2C9 | `partially_supported` | Table 3 was read. An untested HLA-B must not be treated as negative. The local CYP2C9 *2/*2 cell still says poor | Documents 68, 78, 60, S03 |
| UC-PGX-08 | Amitriptyline starting dose from CYP2D6 and CYP2C19 | `partially_supported` | Strong and Moderate cells were read. The local file does not keep rapid apart from ultrarapid, and xN is not an integer copy number | Documents 68, 70 CG-06, 60 |
| UC-PGX-09 | SLCO1B1 function for simvastatin, atorvastatin, lovastatin, pravastatin, and pitavastatin | `blocked_by_missing_input` | The 2022 classes require a phased diplotype. The local rows are 521 genotypes | Documents 45, 63, 78, S05 |
| UC-PGX-10 | Rosuvastatin, SLCO1B1 and ABCG2 kept separate | `blocked_by_missing_input` | ABCG2 is not a record. The SLCO1B1 half has the same diplotype gap as UC-PGX-09 | Documents 69, 82 pattern 6 |
| UC-PGX-11 | Fluvastatin, SLCO1B1 and CYP2C9 kept separate | `blocked_by_missing_input` | The SLCO1B1 half is blocked as in UC-PGX-09. A CYP2C9 phenotype does not repair it | Documents 82 pattern 7, CG-07c |
| UC-PGX-12 | Fluoropyrimidine phenotype from DPYD activity score | `partially_supported` | Simple patterns in the computable set match published 0.5 and 0 values. Score 2 needs a tested-site list. Two compound patterns are an evidence conflict. The partial-deficiency dose is Q-13 | Documents 57, 50, 12 Q-13 |
| UC-PGX-13 | CYP2D6 metabolizer class for an integer diplotype in the computable set | `partially_supported` | *1/*1, *1/*2, *2/*2, *1/*4, *1/*5, *2/*4, and the poor diplotypes match the 2019 bins. xN, *1/*41, hybrids, and an unproven *1/*1 do not | Documents 57, 60, 63 |
| UC-PGX-14 | Tamoxifen or metoprolol action from CYP2D6 | `blocked_by_missing_evidence` | Local sentences cite CPIC and FDA for claims the retrieved sources do not share. Q-09 is unsigned | Documents 12 Q-09, 13 C-13, C-14 |
| UC-PGX-15 | NAT2 phenotype and a hydralazine or isoniazid action | `blocked_by_missing_knowledge` | Legacy *6A and *7B are not shown to be the 2025 cores. Local isoniazid percentages cite a 2022 document that was not opened | Documents 36, 50, 12 Q-14 |
| UC-PGX-16 | Abacavir and HLA-B*57:01 | `blocked_by_missing_knowledge` | The allele is named in prose. There is no genotype row and no local result | Documents 12 Q-04, 68, 71 CG-13 |
| UC-PGX-17 | Allopurinol and HLA-B*58:01 | `blocked_by_missing_knowledge` | Same as UC-PGX-16 for the other allele | Documents 12 Q-04, 71 CG-13 |
| UC-PGX-18 | APOE isoform from rs429358 and rs7412 | `partially_supported` | Five stored pairings match the two-site rule when phase is fixed. E2/E4 is absent. Line 59 reverses the ε2 base | Documents 57, 78 MI-11, 60 |
| UC-PGX-19 | Amyloid-antibody labeling and APOE | `blocked_by_missing_evidence` | FDA section 1 names two drugs for ε4/ε4. The label PDF was not read. Q-15 is unsigned | Documents 12 Q-15, 78 |
| UC-PGX-20 | PPI dose text for CYP2C19 | `blocked_by_missing_evidence` | The local row groups drugs whose FDA sections differ. Q-08 is unsigned | Documents 12 Q-08, 13 C-10 |
| UC-PGX-21 | F2 and F5 as separate carrier observations | `partially_supported` | F2 plus-strand genotype may be described. F5 local T does not name one alternate. No joint score exists. The contraceptive alert is Q-16 | Documents 64, 78 MI-15, 68 |
| UC-PGX-22 | MTHFR polymorphisms as a thrombophilia test | `not_in_scope` | ACMG 2013 recommends against that use. Local sums were not retrieved as a rule | Documents 68, 75, S16 |

## Diagnostic use cases

These are representative workflows for constitutional review. They are not gene panels, and they are not pharmacogenomic rules with a different label. Document 26 leaves the decision to interpret Mendelian disease unresolved. Document 89 specifies the workflow that would be required if that decision were made, and it does not authorize the workflow. Document 99 records that no VCF reader, no HPO file, and no ClinVar or ClinGen release was pinned.

Every diagnostic use case has status `not_in_scope`. If that scope were later accepted, the same use cases would still be blocked by the unpinned sources and by the unimplemented stages in documents 89–97. A phenotype group does not change that status. Cardiovascular disease in this list is Mendelian or phenotype-driven review. It is not the warfarin use case.

| ID | Primary objective | Status | What the specification already requires | Anchor |
|---|---|---|---|---|
| UC-DX-01 | Review rare Mendelian SNV and small-indel candidates | `not_in_scope` | Validated intervals, pinned annotation, gene-disease validity, reviewer sign-off | Documents 89, 91, 95, 97 |
| UC-DX-02 | The same review for a neurological or neurodevelopmental indication | `not_in_scope` | HPO terms for that indication. Missing phenotype turns ranking off | Documents 93, 95 |
| UC-DX-03 | The same review for a cardiovascular indication | `not_in_scope` | Gene-disease validity is per disease. A pharmacogenomic row is not that validity | Documents 95, 106 |
| UC-DX-04 | Hereditary cancer predisposition review | `not_in_scope` | Somatic and germline samples stay separate. TP53 protein labels in the local file contradict each other | Documents 63, 76 CF-08, 97 |
| UC-DX-05 | Metabolic-disease review | `not_in_scope` | HFE genotype is not an iron-disease class. Other metabolic genes were not curated here | Documents 63, 68 |
| UC-DX-06 | Hematological-disease review | `not_in_scope` | No inheritance model is stored. F2 and F5 carrier text is not this review | Documents 22, 94 |
| UC-DX-07 | Undiagnosed disease with phenotype-driven analysis | `not_in_scope` | No HPO release was loaded. An empty list is inconclusive, not a negative genome | Documents 93, 97, 99 |
| UC-DX-08 | Trio or other segregation analysis | `not_in_scope` | A single sample cannot establish de novo, parent of origin, or trans. A trio is optional and absent | Document 94 |
| UC-DX-09 | CNV and structural-variant review | `not_in_scope` | Allowed in the specification only when the assay claims the class. No claim is stored | Documents 91, 62 |
| UC-DX-10 | Mitochondrial variant analysis | `not_in_scope` | No record in the 44 is a mitochondrial variant. SOD2 is nuclear | Documents 22, 91, 106 |

## Count

Thirty-two use cases. Twenty-two are pharmacogenomic. Ten are diagnostic. Zero are `supported_for_limited_reporting`. Zero are `supported_for_guideline_based_interpretation`. Ten are `partially_supported`. Five are `blocked_by_missing_input`. Three are `blocked_by_missing_evidence`. Three are `blocked_by_missing_knowledge`. Eleven are `not_in_scope`. None is `informational_only` as its primary status. Informational outputs inside other use cases are listed in document 135.

No production file was changed.
