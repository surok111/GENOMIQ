# 191. Multi-gene rule model

Accessed 23 November 2026. Design only. Dose text below is limited to cells earlier documents already quoted. Missing cells are not invented. A missing partner is never stored as normal.

A multi-gene rule is one rule version with two or more required phenotype or observation inputs. It is not a set of single-gene recommendation rows that happen to mention each other.

## Shared shape

```text
rule_version
  inputs[]: { name, kind, required|optional, missing_behavior }
  preconditions[]: drug, population, history, assay capabilities
  conditions[]: closed map from input states to output
  outputs: phenotype? recommendation? evidence_status, missing_state, explanation
  conflicts_with: other rule versions that remain in force
  non_goals[]
```

`missing_behavior` for a required partner is `partner_gene_missing` and stop. It is never “use the single-gene row that assumed the partner was normal.”

An optional input that is absent is omitted. The base rule runs only if its own required inputs are present. The optional branch does not run. Absence is not the reference genotype.

## Specified combinations

### TPMT and NUDT15

| Item | Specification |
|---|---|
| Required | TPMT phenotype from the TPMT system. NUDT15 phenotype from an NUDT15 system. Drug in {azathioprine, mercaptopurine, thioguanine} |
| Optional | None for the dose |
| Index phenotype | TPMT class does not read NUDT15. The reverse is also true |
| Evidence | CPIC guideline record “TPMT, NUDT15 and Thiopurines”. FDA section 1 names both genes. DPWG 2026 paper, Coenen et al., Eur J Hum Genet 34:152–160, calls genotyping both essential and uses different percents |
| Missing partner | `partner_gene_missing`. TPMT class may still be emitted by the TPMT rule. The dose output is empty |
| Conflict | CPIC and DPWG percents both stored. A caller that asks for one number receives `evidence_conflict` unless a review decision selected an organization. No review decision exists |
| Output | Evidence status plus either a recommendation slot citing one organization’s row, or a missing state. The both-intermediate CPIC band quoted in the local file and in document 67 is 20–50% of a standard starting dose, strength Moderate, for the azathioprine context that file quoted. That quotation is not re-derived here and is not a DPWG cell |

### CYP2C9, VKORC1, and warfarin covariates

| Item | Specification |
|---|---|
| Required for a CPIC dose | CYP2C9 diplotype limited to the alleles the chosen algorithm uses, VKORC1 rs9923231, and the clinical covariates that algorithm lists. Document 67 did not recopy the coefficient list. Those covariates are `clinical_input_missing` until the list is stored from the paper |
| Optional | CYP4F2*3 when the result exists. rs12777823 only inside the African-ancestry condition the 2017 paper states |
| Not a phenotype | VKORC1 genotype is an input. It is not a metabolizer class |
| Missing | Any required genotype or covariate stops the dose. Optional variants are left out. They are not `*1/*1` or `GG` |
| Conflict | DPWG percent method is a different rule version. Both can be published as alternatives. They are not averaged |
| Output | An algorithm identifier and a missing state, until coefficients are entered under a review. This model does not compute a milligram dose |

### HLA-B and CYP2C9 for phenytoin

| Item | Specification |
|---|---|
| Required to enter the ordered rule | HLA-B*15:02 carrier status on a stated menu, then CYP2C9 phenotype if the HLA result is negative |
| Order | *15:02 positive and phenytoin-naive: the avoidance output does not need CYP2C9. Document 68 |
| *15:02 negative | CYP2C9 dose branch if the phenotype is known. Document 68 records that the 2020 paper allows standard dosing if CYP2C9 is unknown after a true negative HLA-B. That fallback is a stated output, not a default of normal CYP2C9, and it is not available when HLA-B itself was not tested |
| HLA-A | Not an input. Document 68 |
| Missing HLA-B | `partner_gene_missing` for this ordered rule. A CYP2C9 class from the single-gene system may still exist and must be labeled as not the phenytoin sequence |
| History | More than three months of tolerance is `clinical_input_missing` when the reconsideration row is requested |

### CYP2D6 and CYP2C19 for amitriptyline

| Item | Specification |
|---|---|
| Required | Both phenotypes, determinate, for the depression starting-dose table extracted in document 68 |
| Optional | None |
| Scope | Higher initial doses for depression. Neuropathic-pain doses are a different rule and were not copied |
| Indeterminate | If either phenotype is `indeterminate`, `copy_number_unknown`, or a collapsed *1/*17 versus *17/*17, the joint cell is not selected. The single-gene rule may still speak for the gene that is determinate. The other gene is not assumed normal |
| Strength | Document 68: some mixed cells are Optional because the paper says data are sparse. Optional cells are stored with that strength. They are not promoted |
| Other tricyclics | Not this rule. Document 68 left the extension Optional and unread as a grid |

### SLCO1B1, ABCG2, and CYP2C9 for statins

Three rules, not one score. Document 67.

| Rule | Required | Drug scope | Missing behavior |
|---|---|---|---|
| SLCO1B1 function | Phased SLCO1B1 diplotype | The statins that guideline assigns to SLCO1B1 | 521-only input is `ambiguous_diplotype`. No function class |
| ABCG2 | rs2231142 genotype | Rosuvastatin | Missing ABCG2 does not block the SLCO1B1 rule for a different statin. It blocks the rosuvastatin ABCG2 output. Not normal function |
| CYP2C9 | CYP2C9 phenotype | Fluvastatin | Missing CYP2C9 blocks only that arm |

CYP3A4, CYP3A5, and HMGCR are not inputs. The 2022 paper gives them no recommendation.

### HLA-B and HLA-A for carbamazepine

| Item | Specification |
|---|---|
| Required for the both-negative row and the *31:01-positive row | HLA-B*15:02 status and HLA-A*31:01 status |
| Required for *15:02-positive avoidance | HLA-B*15:02 only |
| Missing HLA-A | `partner_gene_missing` for any row that names *31:01. It does not block the *15:02-positive row |
| Not negative | An absent HLA-A record is not *31:01 negative |
| Resolution | Two-field, plus the assay menu. A sequence-level allele is a different observation |
| FDA | Section 1 and section 2 differ for these alleles. The rule cites the section it actually uses. It does not merge them |

Oxcarbazepine was not given an HLA-A input. Document 67. The dedicated table was not re-opened, so absence of HLA-A from this rule is not a claim that every oxcarbazepine document omits it.

## Output states

Every combination can return:

- `ok`, with evidence status and a recommendation slot that quotes a retrieved row;
- `partner_gene_missing`;
- `clinical_input_missing`;
- `evidence_conflict`;
- `indeterminate` when a required phenotype is indeterminate;
- `not_covered` when the assay cannot support a required call;
- `not_applicable` when the drug is outside the rule.

`ok` is unavailable for warfarin milligrams and for any joint cell that was not read. The structural result is then `rule_not_available` for the unfilled cells, which is honest.

## What this forbids

Representing these combinations as unrelated single-gene recommendations. Multiplying two phenotype words into a third phenotype. Using a folate-pathway table as a joint clinical rule. Filling NUDT15, HLA-A, ABCG2, CYP4F2, or rs12777823 with the reference genotype when the laboratory did not report them.
