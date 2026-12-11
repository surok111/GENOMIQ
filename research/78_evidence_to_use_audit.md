# 78. Evidence-to-use audit

Accessed 23 November 2026. A citation string does not make a sentence actionable. Each use is separate. The local files were not changed.

## Uses that the evidence supports

| Claims | Permitted use | Not permitted |
|---|---|---|
| PC-001–PC-041 phenotype words that match the retrieved table | `permitted_for_phenotype_assignment` for that token only | A dose, a contraindication, or a bleeding warning in the same cell, unless that sentence is itself the guideline sentence |
| CG-01 TPMT name | `permitted_for_phenotype_assignment` | The thiopurine dose |
| MI-11 five APOE isoform rows | `permitted_for_phenotype_assignment` only as isoform identity | Alzheimer disease, lipid effect, or a drug-label phenotype as if they were the isoform rule |
| MI-15 F2 alleles as plus-strand genotype | `permitted_for_descriptive_content` as a carrier genotype | The 30% and 3x figures as a formal scale |
| MI-18 VKORC1 C/T as rs9923231 | `permitted_for_descriptive_content` as an algorithm input | A metabolizer phenotype |
| CG-05, the order HLA-B then CYP2C9, as a research statement of S03 | `permitted_for_guideline_based_interpretation` only when both results exist and HLA-B negativity is a real assay result | Using an absent HLA-B file as negative |
| Class A pathway sentences | `permitted_for_biological_explanation` | Any dose |

The 41 phenotype permissions are token-level. Where a token shares a cell with a wrong token, the cell is not cleared for use as a whole. CYP2C9 `*2/*3` and `*3/*3` may be read as poor. `*2/*2` in that cell may not.

## Uses that exceed the evidence

| Local use | Claims | Why it exceeds | Disposition |
|---|---|---|---|
| Poor metabolizer for CYP2C9 `*2/*2` | PC in the incorrect set | Contradicts S03 | `unsupported` for that token. The old translation is historical, not current |
| One label for CYP2C19 `*1/*17` and `*17/*17` | Same | Contradicts S01 and S02 | `unsupported` as a phenotype. Split would be required before use |
| Bleeding risk for those two classes | SX-01 | S01 Table 2 says the opposite implication | `unsupported` as a warning |
| Intermediate for CYP2D6 `*1/*41` | Same | Both activity values give normal | `unsupported` |
| Ultrarapid for xN | Same | Copy number is absent | `unsupported`. The state is insufficient data, not a different metabolizer |
| SLCO1B1 function words and the star equivalence | PC and SX-02 | S05 does not define those words for 521 alone | `unsupported` as phenotype. The bases are `permitted_for_descriptive_content` |
| HFE “нет риска” and the other clinical risk grades | HFE PC rows | S15 does not assign those clinical phenotypes from genotype | `unsupported` as diagnosis. Genotype text can stay descriptive |
| ε2 equals rs7412 C | SX-03 | Contradicts S17 | `unsupported` |
| TP53 protein labels | SX-06 through SX-09 | The file contradicts itself. No source was opened that settles the base | `conflicting` |
| MTHFD1 both directions | SX-10, SX-11 | `conflicting` |
| CYP1A2 metabolizer words | SX-12, SX-13 and the three PC rows | No guideline. The two local words disagree | `unsupported` |
| NAT2 normal speed and ultra-slow | NAT2 PC rows | S12 has neither class | `unsupported` as phenotype. “Rapid” and “slow” as the legacy word for poor are the guideline words only if the stars are the cores, which is unproven |
| 116 unsupported phenotype labels | PC-082–PC-197 | Document 61 | Association or mechanism rows may be `informational_only` or `permitted_for_association_reporting` only after the paper is opened. Until then `requires_review`. Nickname and invented activity classes are `unsupported` as phenotypes |
| FDA, EMA, HCSC cells | RX-set | Labels not opened | `requires_review`. Not `permitted_for_regulatory_statement` |
| 567 literature rows | LA-set | Papers not re-read | `informational_only` as stored citations. Not `permitted_for_association_reporting` as verified findings |
| Thiopurine dose | CG-02 | Needs NUDT15 | `permitted_for_guideline_based_interpretation` only when both phenotypes exist. Otherwise the dose use is `unsupported` |
| Warfarin dose from VKORC1 alone | Local rows | S04 needs CYP2C9 and covariates | `informational_only` as a pointer to the algorithm |
| Carbamazepine both-negative | CG-04 | Needs a real HLA-A result | The *15:02-positive branch can be guideline-based. The both-negative branch cannot, if HLA-A is missing |
| Group7 thrombosis sum | CG-09 | ACMG is against the MTHFR use. No joint rule | `unsupported` as a recommendation. Pathway text may stay biological |
| DPYD 0.75 as a current score | Local note, if read as current | S10 says it is not in the database | `informational_only` as a pending note. `unsupported` as the score |
| DPYD compounds DPWG will not score | PC-068, PC-069 | `conflicting` | Neither organization’s action is selected |

## Claims restricted to description

MI-02, MI-04, MI-09, MI-10, MI-12, MI-13, MI-14, MI-16, and MI-17 are identity limits. They may be stated as limits. They may not be turned into a normal allele, a null call, or a phenotype.

PC-198–PC-203, including the DPYD pending note and the TP53 hotspot names, are `out_of_scope` as metabolizer rules. The hotspot names are not confirmed or denied as disease alleles, because those papers were not opened.

## Suitable later for a deterministic phenotype rule

Only PC-001–PC-041, CG-01, and MI-11, and only as the narrow output named above. CG-05 and the Strong or Moderate cells of CG-06 can be guideline interpretations after the phenotype inputs are determinate. Everything else in the exceeding-use table stays out of a calculator.

No new clinical recommendation is created by calling a use permitted. Permission means the existing sentence matches a source that was read. It is not approval to publish a change.
