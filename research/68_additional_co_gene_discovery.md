# 68. Additional co-gene findings

Accessed 23 November 2026. Candidates were taken from the 44 local records and from CPIC guidelines already opened. A pathway or a local sentence was not upgraded to a clinical rule.

## Formal joint rules that are not the original four

### CYP2C9 then HLA-B*15:02, phenytoin

Both genes are in the panel. Karnes et al. 2020, PMID 32779747, Table 3 and Figure 1. Order is fixed: HLA-B*15:02 first, then CYP2C9 activity score. *15:02 positive overrides the metabolizer result for a naive patient. *15:02 negative leaves a CYP2C9 dose rule. CYP2C9 unknown after a negative HLA-B result falls back to standard dosing, which the paper states explicitly. That fallback is not permission to treat an untested HLA-B as negative.

HLA-A*31:01 is not part of this rule. The paper says no association with phenytoin SJS/TEN had been found. Fosphenytoin follows phenytoin in Table 3.

Status: `guideline_supported_combination`. It is an ordered pair of independent risks, not a sum.

### CYP2D6 and CYP2C19, amitriptyline

Both genes are in the panel. Hicks et al., CPIC 2016 update, Clinical Pharmacology and Therapeutics 2017, DOI 10.1002/cpt.597, PMID 27997040. Table 4 is a joint dose table for higher initial doses used in depression. The paper also keeps single-gene tables.

Cells read from Table 4:

- CYP2C19 normal and CYP2D6 normal: recommended starting dose. Strong.
- CYP2C19 normal and CYP2D6 intermediate: consider 25% lower starting dose. Moderate.
- CYP2C19 normal and CYP2D6 poor: avoid, or 50% lower if amitriptyline is still used. Strong.
- CYP2C19 normal and CYP2D6 ultrarapid: avoid, or titrate toward a higher target if it is still used. Strong.
- CYP2C19 poor and CYP2D6 normal: avoid, or 50% lower. Moderate.
- Most other mixed non-normal pairs: avoid or use an alternative, classification Optional, because the paper says clinical and pharmacokinetic data are sparse.

The table applies to higher starting doses. Neuropathic-pain doses are a different consideration and were not copied. Extension to clomipramine, doxepin, imipramine, and trimipramine is Optional in the paper, not Strong. Nortriptyline and desipramine are the alternatives that are not major CYP2C19 substrates.

If either phenotype is indeterminate, including CYP2D6 xN and a collapsed CYP2C19 *1/*17 versus *17/*17 label, the joint cell is not selected. A single-gene recommendation can still be discussed only for the gene that has a determinate phenotype. The other gene is not assumed normal.

Status: `guideline_supported_combination`.

SSRI recommendations were not re-opened as a joint table. Citalopram and escitalopram are CYP2C19 drugs in the local file. Paroxetine is a CYP2D6 drug. This pass does not claim a CPIC SSRI grid that multiplies the two phenotypes.

## Independent risks, not a combined rule

F2 rs1799963 and F5 Leiden are each carrier genotypes with published thrombosis associations. The local file says contraceptive decisions should weigh them together and with family history. No CPIC or equivalent combined genotype score was retrieved. Status: `independent_clinical_risk_factors`. Reporting one carrier result does not require the other gene, and it does not imply the other gene is normal.

HLA-B*57:01 (abacavir) and HLA-B*58:01 (allopurinol) are named in the phenytoin 2020 paper as separate CPIC guidelines. They are single-allele rules. They are not co-gene conditions. Status for a combination: `not_applicable`.

Oxcarbazepine avoidance when HLA-B*15:02 is positive is a one-gene statement in the local row and in the phenytoin cross-reference. Status for pairing it with HLA-A: `not_applicable` on the evidence read. The oxcarbazepine PDF was not re-opened.

## Biological relationships only

MTHFR, MTR, MTRR, MTHFD1, AHCY, and CBS sit on one-carbon and transsulfuration pathways. The local interaction table in `data/group7_folate.txt` asserts synergy for MTHFR TT plus MTRR GG, and a critical thrombosis risk for MTHFR TT plus F2 or F5. No formula, threshold, or guideline table was retrieved for those sums. ACMG 2013 recommends against using MTHFR polymorphisms as a thrombophilia test. Status of the pathway: `biological_relationship_only`. Status of the local thrombosis sum: `insufficient_evidence`, and `not_applicable` as an MTHFR thrombophilia rule.

MCM6 and LCT are one regulatory relationship already stored as a single record. They are not two panel genes. Status: `not_applicable` as a co-gene pair.

HFE disease expression can involve a second iron gene. GeneReviews NBK1440, read in task 49, says people with p.Cys282Tyr/p.His63Asp or p.His63Asp homozygosity who develop clinical disease are believed to have another mutation or an environmental factor. The other genes (HJV, HAMP, TFR2, SLC40A1) were not genotyped here and no joint algorithm was read. Status: `biological_relationship_only`. Not a reason to call a second gene normal, and not a panel-expansion recommendation.

CYP2C9, VKORC1, and CYP4F2 share the vitamin K cycle. That biology is why the warfarin guideline adds CYP4F2 when known. The biological sentence alone is not the dosing rule. The rule is the one in document 67.

## Statistical associations only

HLA-DRB1 alleles with phenytoin, carbamazepine, or lamotrigine SJS are stored as ClinPGx literature rows in `data/group2_immune.txt`, including both positive and negative studies. They do not override the HLA-B phenytoin rule. Status: `statistical_association_only`.

GSTM1 null plus GSTT1 null is described in the local GSTT1 recommendation as a higher risk of imatinib failure, with p values. No CPIC table was retrieved. The copy-number calls themselves are not validated in the local rows. Status: `statistical_association_only`.

APOE isoform associations with LDL-C, Alzheimer disease, and amyloid-antibody risk are single-locus observations. No second gene from this panel is required by a rule that was read. Status for a co-gene: `not_applicable`.

Local CYP1A1, CYP1A2, NAT2, and GST cancer or caffeine sentences are single-variant associations. Smoking and drug dose are exposures, not partner genes. Status: `not_applicable` as co-gene rules.

## Examined and not promoted

COMT with MTHFR, VDR with GC, IL6 with TNF or CRP, SOD2 with CAT or GPX1, FTO with PPARG, PCSK9 with LPL or APOE, TP53 with a metabolism gene, and NLRP3 with TNF were not found as formal joint clinical rules in the sources opened. They stay off the specification. A biological plausibility argument is not an entry.
