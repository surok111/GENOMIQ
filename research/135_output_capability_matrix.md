# 135. Output capability matrix

Accessed 23 November 2026. Research only. An output is classified by the evidence already audited. The runtime column is the same for every cell: the current matcher can quote a stored string, and it does not evaluate the preconditions in document 134.

## Words

| Word | Meaning |
|---|---|
| `permitted` | Document 57 or 78 allows this output for a named determinate input |
| `conditional` | A retrieved rule allows it only when an extra input is actually present |
| `informational_only` | The text may be shown as a citation, a pathway sentence, or an unresolved local claim |
| `blocked` | The output is withheld. The reason is the use-case status or the shared assay and software gaps |
| `not_applicable` | This domain does not produce that output |

A candidate ranking is not a diagnosis. A genotype string is not an allele definition. An association row is not a recommendation. Regulatory information is blocked for every use case because the label PDFs were not opened. Document 78.

## Pharmacogenomic outputs

| ID | Raw observation | Allele or carrier identity | Diplotype | Function value | Phenotype or carrier class | Association report | Guideline interpretation | Regulatory information | Recommendation | Diagnostic conclusion |
|---|---|---|---|---|---|---|---|---|---|---|
| UC-PGX-01 | `permitted` as the laboratory’s reported stars | `conditional` on the assayed sites. Untested sequence is not *1 | `conditional` on phase | `conditional` on the workbook value for the called stars | `permitted` for computable normal, intermediate, and poor tokens. Rapid versus ultrarapid is `blocked` while the local row is collapsed | `informational_only` | `blocked` while SX-01 and the collapsed row are in the same gene text | `blocked` | `blocked` | `not_applicable` |
| UC-PGX-02 | `permitted` for a reported CYP2C9 diplotype or rs9923231 genotype | `conditional` | `conditional` for CYP2C9 | `conditional` for CYP2C9 clinical activity | CYP2C9 class `conditional`. VKORC1 metabolizer `not_applicable` | `informational_only` | `blocked` | `blocked` | `blocked` | `not_applicable` |
| UC-PGX-03 | `permitted` | `conditional` on phase for *3A | `conditional` | `conditional` | `permitted` for the computable TPMT diplotypes | `informational_only` | `permitted` for the name only | `blocked` | `blocked` on this row. The dose is UC-PGX-04 | `not_applicable` |
| UC-PGX-04 | TPMT observation as UC-PGX-03. NUDT15 observation `blocked` | NUDT15 `blocked` | NUDT15 `blocked` | NUDT15 `blocked` | TPMT class may remain. NUDT15 class `blocked` | `informational_only` for the quoted cells | `conditional` on both phenotypes and only for the three quoted cells | `blocked` | `blocked` | `not_applicable` |
| UC-PGX-05 | `permitted` for a reported *15:02 string | `conditional` on stated two-field resolution | `not_applicable` as a metabolizer diplotype | `not_applicable` | `conditional` carrier class | `informational_only` | `conditional` for the positive-avoidance branch from the local quotation. Other rows `blocked` | `blocked` | `blocked` pending Q-05 | `not_applicable` |
| UC-PGX-06 | `permitted` for a reported positive string | `conditional` | `not_applicable` | `not_applicable` | `conditional` | `informational_only` | `informational_only` until the PDF is re-opened | `blocked` | `blocked` | `not_applicable` |
| UC-PGX-07 | `permitted` for each gene that was reported | `conditional` | CYP2C9 `conditional` | CYP2C9 `conditional` | CYP2C9 `permitted` only for tokens the 2020 map and the local file agree on. *2/*2 is `blocked` as a current poor label | `informational_only` | `conditional` on a real HLA-B result | `blocked` | `conditional` on that same HLA-B result. It is not a CYP2C9-only clearance | `not_applicable` |
| UC-PGX-08 | `permitted` for each reported diplotype string | `conditional` | `conditional` | `conditional` | `permitted` only for computable tokens of one gene. The joint class `blocked` | `informational_only` | `conditional` on both determinate phenotypes, and only for Strong and Moderate cells | `blocked` | `blocked` from current local labels | `not_applicable` |
| UC-PGX-09 | `permitted` for 521 bases | `blocked` as a star | `blocked` | `blocked` | `blocked` | `informational_only` | `blocked` | `blocked` | `blocked` | `not_applicable` |
| UC-PGX-10 | SLCO1B1 bases as UC-PGX-09. ABCG2 `blocked` | ABCG2 `blocked` | SLCO1B1 `blocked` | Both `blocked` | Both `blocked` | `informational_only` | `blocked` | `blocked` | `blocked` | `not_applicable` |
| UC-PGX-11 | SLCO1B1 bases `permitted`. CYP2C9 string `permitted` | CYP2C9 `conditional`. SLCO1B1 star `blocked` | CYP2C9 `conditional` | CYP2C9 `conditional` | CYP2C9 as in UC-PGX-07. SLCO1B1 `blocked` | `informational_only` | `blocked` as a fluvastatin pair | `blocked` | `blocked` | `not_applicable` |
| UC-PGX-12 | `permitted` for a reported HGVS genotype | `conditional` on transcript version | `conditional` on the tested-site list before a normal call | `permitted` for the published 0, 0.5, and 1 values on the computable examples. 0.75 `blocked` | `permitted` for those computable patterns. Compounds in CF-02 `blocked` | `informational_only` | `conditional` on one chosen rule set | `blocked` | `blocked` while Q-13 is open | `not_applicable` |
| UC-PGX-13 | `permitted` for a reported star string | `conditional` | `conditional` on integer copy number | `conditional` on the named workbook date | `permitted` for the computable integer diplotypes. xN and local *1/*41 `blocked` | `informational_only` | `not_applicable` for this phenotype-only objective | `blocked` | `not_applicable` | `not_applicable` |
| UC-PGX-14 | As UC-PGX-13 | As UC-PGX-13 | As UC-PGX-13 | As UC-PGX-13 | Phenotype does not authorize the drug row | `informational_only` | `blocked` | `blocked` | `blocked` | `not_applicable` |
| UC-PGX-15 | `informational_only` for the legacy name | `blocked` as a current core | `blocked` | `blocked` | `blocked` | `informational_only` | `blocked` | `blocked` | `blocked` | `not_applicable` |
| UC-PGX-16 | `blocked`. *15:02 is a different observation | `blocked` | `not_applicable` | `not_applicable` | `blocked` | `informational_only` that another guideline exists | `blocked` | `blocked` | `blocked` | `not_applicable` |
| UC-PGX-17 | `blocked` | `blocked` | `not_applicable` | `not_applicable` | `blocked` | `informational_only` | `blocked` | `blocked` | `blocked` | `not_applicable` |
| UC-PGX-18 | `permitted` for the two genotypes | `conditional` on phase | `conditional` | `not_applicable` as a metabolizer function | `permitted` for five isoforms | `informational_only` for disease sentences | `not_applicable` | `blocked` | `blocked` | `not_applicable` |
| UC-PGX-19 | As UC-PGX-18 | As UC-PGX-18 | As UC-PGX-18 | `not_applicable` | Isoform `permitted` does not extend to the label | `informational_only` | `blocked` | `blocked` | `blocked` | `not_applicable` |
| UC-PGX-20 | As UC-PGX-01 | As UC-PGX-01 | As UC-PGX-01 | As UC-PGX-01 | Phenotype token as UC-PGX-01 | `informational_only` | `blocked` | `blocked` | `blocked` | `not_applicable` |
| UC-PGX-21 | F2 `permitted` as a described genotype. F5 bare T `blocked` as an allele | F2 `conditional`. F5 `blocked` | `not_applicable` | `not_applicable` | Metabolizer `not_applicable` | `informational_only` for the risk multiples | `blocked` | `blocked` | `blocked` | `not_applicable` |
| UC-PGX-22 | `informational_only` for the two genotypes | `conditional` on the external HGVS that was read | `not_applicable` | `informational_only` that activity is lower, inside the ACMG wording | Thrombophilia phenotype `not_applicable` | `informational_only` | `blocked` | `blocked` | `blocked` | `not_applicable` |

Candidate ranking is `not_applicable` for every pharmacogenomic row. A metabolizer class is not a rank.

## Diagnostic outputs

For UC-DX-01 through UC-DX-10 the cells are uniform.

| Output | Classification | Why |
|---|---|---|
| Raw variant observation from a clinical VCF | `blocked` | No reader implements document 90 |
| Allele identification | `blocked` | No pinned transcript or allele definition is applied to a VCF |
| Diplotype | `blocked` | Phase and genotype contracts are not executed |
| Functional assignment | `blocked` | No consequence annotator is pinned |
| Phenotype in the HPO sense | `blocked` | No HPO release |
| Association report | `blocked` | ClinVar was not pinned. A local literature row is not this report |
| Guideline-based interpretation | `not_applicable` | CPIC tables are not diagnostic guidelines. They stay in the pharmacogenomic use cases |
| Regulatory information | `blocked` | Labels were not opened, and they are not a diagnostic classification |
| Candidate ranking | `blocked` | Document 95 is an inspection order. It was not run. It is not a probability |
| Clinical recommendation | `blocked` | The draft does not recommend a drug, and it does not choose a result class |
| Diagnostic conclusion | `blocked` | Document 97 forbids a software-chosen diagnosis. The scope decision is also unmade, so the use case is `not_in_scope` |

An observed variant that a laboratory has already named in a text report can be quoted as that laboratory’s string under the pharmacogenomic rules above. That quotation does not become a WES candidate list.

## Runtime

Every `permitted` and `conditional` cell is a knowledge permission. The interpreter does not enforce it. Until the rule layer exists, a permitted token and a blocked sentence in the same stored cell can be returned together. That is why document 131 marks no use case `supported_for_limited_reporting`.

No production file was changed.
