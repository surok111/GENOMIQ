# 133. WES and WGS use-case matrix

Accessed 23 November 2026. Research only. Diagnostic review and pharmacogenomics stay separate. A CYP star allele that is ready as a phenotype token does not make a Mendelian candidate list ready. A VCF does not make either one ready.

Documents 89–99 specify the workflow. Document 109 records that disease review is not an accepted product scope. This matrix uses that specification as the requirement list. It does not add indications, gene panels, or rankings.

## Status

All ten use cases are `not_in_scope`.

The shared reason is document 26’s unresolved product decision, restated in documents 89 and 109. The specification also withholds a diagnostic conclusion even after that decision: software may refuse a class the evidence does not support, and it may not choose the class. Document 97 reserves established diagnosis for a named reviewer.

If the scope were accepted later, every row would remain blocked until the pins in document 99 exist: a tested VCF reader, one annotator, one frequency release on the matching assembly, and pinned HPO, ClinVar, and ClinGen releases. Those pins were not downloaded. No synthetic VCF was run.

## Matrix

| ID | Indication shape | Primary output a laboratory would expect | What documents 89–97 already require | What is absent now | Status |
|---|---|---|---|---|---|
| UC-DX-01 | Rare Mendelian disease, proband | An inspectable candidate list and an inconclusive result when the list is empty | Stages 1–14. Variant identity, assay class, gene-disease validity per disease | No reader, no validity release, no reviewer record | `not_in_scope` |
| UC-DX-02 | Neurological or neurodevelopmental | The same list, filtered by the stated HPO terms | Document 93. Missing phenotype turns phenotype ranking off. It does not impute a textbook phenotype | No HPO release | `not_in_scope` |
| UC-DX-03 | Cardiovascular Mendelian disease | The same list for that indication | Validity does not transfer from a different disease or from a pharmacogenomic row | No per-disease curation was loaded. Warfarin remains UC-PGX-02 | `not_in_scope` |
| UC-DX-04 | Hereditary cancer predisposition | Germline candidates, with somatic samples refused | Sample type. Conflicting local TP53 protein labels are not a cancer interpretation | Sample type is not stored. ACMG SF v3.3 gene list was not copied | `not_in_scope` |
| UC-DX-05 | Metabolic disease | Candidates, plus the distinction between genotype and clinical class where a gene such as HFE is involved | Iron studies stay outside the VCF. Second iron genes are not a calculator | No metabolic gene-disease release | `not_in_scope` |
| UC-DX-06 | Hematological disease | Candidates under an inheritance statement the samples support | Document 94. Two heterozygous sites without phase stay phase-unknown | No inheritance engine | `not_in_scope` |
| UC-DX-07 | Undiagnosed, phenotype-driven | A review order that shows matched and unmatched HPO terms | Document 95. Rank is an inspection order, not a probability | No phenotype file, so this mode cannot start | `not_in_scope` |
| UC-DX-08 | Trio or segregation | De novo, parent of origin, or phase in trans, only when the parental genotypes exist | A single sample supports zygosity and a limited compatibility statement | No family genotypes are an input. A trio does not repair an unvalidated variant class | `not_in_scope` |
| UC-DX-09 | CNV or structural variant | A review limited to classes the assay validated | Document 91. Short-read WES and WGS can support a caller only when that caller is named | No structural claim is stored. GSTM1 and CYP2D6 labels in the pharmacogenomic files are not this review | `not_in_scope` |
| UC-DX-10 | Mitochondrial variant | Heteroplasmy only when the assay claims the mitochondrial genome | WGS may include mtDNA. WES generally does not. The fraction is the assay’s rule | No mitochondrial gene in the 44. SOD2 is nuclear | `not_in_scope` |

## Stages that are specified and not available

| Stage in document 89 | Use cases that need it | Current state |
|---|---|---|
| Input validation and VCF contract | All ten | Specified in document 90. No clinical reader was written |
| Sample, build, and contig identity | All ten | Mandatory in the contract. Not attached to a GenomIQ result |
| Normalization | All ten | Specified. Not run |
| Quality control against the laboratory’s own thresholds | All ten | A missing filter is not a pass. No laboratory threshold table is stored |
| Population frequency | UC-DX-01 through UC-DX-07 when a frequency screen is requested | Document 92. No gnomAD release is pinned. Common is not benign. Rare is not pathogenic |
| Consequence annotation | All ten | No pinned transcript set. MANE notes were not downloaded |
| Clinical evidence annotation | All ten | ClinVar was not pinned. An external assertion is not the laboratory class |
| HPO comparison | UC-DX-02, UC-DX-07, and any row that uses phenotype to order review | No HPO file |
| Inheritance | UC-DX-01, UC-DX-06, UC-DX-08 | Specified. Parental data absent |
| Prioritization | All ten, as an inspection order | Document 95. Not a score. Not executed |
| Review surface and draft | All ten | Documents 96 and 97. A draft is not a signed report |
| Human sign-off | All ten | Required. No reviewer role is named |

## Method is not indication

WES and WGS share the stages. Document 91 says they do not share detection. Exome capture can miss deep intronic and regulatory sites. A short-read genome does not, by that name, resolve HLA, CYP2D6, or a repeat expansion. Those limits apply inside every indication above. They are detection limits, not reasons to prefer one disease category.

Pharmacogenomic star calling from a VCF is not one of these ten use cases. It would still have to satisfy UC-PGX-13, UC-PGX-09, and the HLA rows, including copy number and resolution. Document 86 records that a VCF does not contain those facts by default.

## Outputs this domain does not produce

A candidate’s place in the inspection order is not a diagnosis. An HPO match is not a diagnosis. A ClinVar star rating, were it later pinned, would be a quotation. Zygosity is not a recessive conclusion. An empty list is inconclusive. Document 97 forbids wording that empty list as a negative genome.

No production file was changed.
