# 70. Co-gene condition specifications

Accessed 23 November 2026. Only dependencies with a retrieved guideline table are specified as conditions. Each condition is a statement of what a future interpreter would need. It is not that interpreter.

Shared missing-input behavior, unless a row says otherwise: not tested, not covered, no-call, low quality, ambiguous allele, unknown phase, unknown copy number, incompatible resolution, and conflicting evidence stop the joint conclusion. A partial result is reported only at the level named. Normal function is never filled in.

## CG-01. TPMT phenotype, single gene

Participating gene: TPMT, internal. NUDT15 is not an input. Output: TPMT normal, intermediate, possible intermediate, poor, or indeterminate, from the 2025 function table. Direction: genotype to TPMT phenotype. Clinical context: none yet. Missing NUDT15 does not change this output and does not authorize a dose.

## CG-02. Thiopurine dose, TPMT plus NUDT15

Genes: TPMT internal, NUDT15 external. Drugs: azathioprine, mercaptopurine, thioguanine. Inputs: both phenotypes, the starting-dose context (the local example is at least 2 mg/kg/day for autoimmune disease), and the guideline version. No combined phenotype name. The relationship is directional: each phenotype is computed first, then the table is read. Symmetric only in the sense that both poor or both intermediate are looked up as a pair, not that the genes are interchangeable.

Read cells: NUDT15 normal plus TPMT normal, standard dose, Strong. NUDT15 normal plus TPMT intermediate or possible intermediate, 30–80%, Strong. Both intermediate, 20–50%, Moderate. Other cells were not re-extracted and must not be guessed.

Missing NUDT15: report CG-01 if TPMT is determinate. Do not emit a dose. Evidence: CPIC text as quoted in `data/group9_TPMT.txt`, PMID 41618934. Limitation: the full grid is not in this specification.

## CG-03. Warfarin algorithm, CYP2C9 plus VKORC1

Genes: both internal. Optional external: CYP4F2*3 when known; rs12777823 when the 2017 African-ancestry condition applies. Inputs: CYP2C9 diplotype for the alleles the chosen equation uses, rs9923231 genotype, and every clinical covariate that equation lists. Output: a suggested stable daily dose for INR 2–3, or no dose. Not a metabolizer class. Direction: both genotypes and covariates point at one dose. They are not symmetric.

Missing genotype or covariate: no dose. Do not assume CYP2C9 *1/*1 or VKORC1 C/C. If CYP4F2 was not tested, do not apply a CYP4F2 adjustment. DPWG percents are a different condition and are not computed here. Source: Johnson et al. 2017, PMC5546947. Limitation: coefficients were not recopied, so this condition cannot be executed from this document alone.

## CG-04. Carbamazepine, HLA-B*15:02 and HLA-A*31:01

Genes: HLA-B internal, HLA-A external. Context: naive patient, unless the three-month tolerance exception is documented. Resolution: two-field carrier status, assay scope stated. Output: one of the four local table rows. Not a score. *15:02 positive is sufficient for avoidance even when HLA-A is missing. Both-negative and *31:01-positive require both results. History missing: do not use the tolerance row.

Source: local quotation of CPIC PMID 29392710. Limitation: the guideline PDF was not re-opened in this pass. The local table is the text this condition follows.

## CG-05. Phenytoin and fosphenytoin, HLA-B*15:02 then CYP2C9

Genes: both internal. HLA-A is not an input. Order: if *15:02 positive and the patient is naive, do not use phenytoin or fosphenytoin, regardless of CYP2C9. If *15:02 negative or the patient has taken the drug continuously for more than 3 months without a cutaneous reaction, CYP2C9 activity score may adjust the dose. If HLA-B is negative and CYP2C9 is unknown, the 2020 paper allows standard dosing. If HLA-B was not tested, CYP2C9 must not be described as an HLA-negative clearance.

Source: Karnes et al. 2020, PMID 32779747, Table 3. Strength Strong for the *15:02-positive avoidance row that was read.

## CG-06. Amitriptyline, CYP2D6 plus CYP2C19

Genes: both internal. Context: higher starting doses, as in depression. Inputs: a determinate CYP2D6 activity-score phenotype and a determinate CYP2C19 phenotype, with rapid and ultrarapid kept apart. Output: the Table 4 cell. Extension to other tertiary amines is Optional and is not part of the default condition.

Missing either phenotype: do not pick a cell. Do not assume the missing gene is normal. Source: Hicks et al. 2017, DOI 10.1002/cpt.597, Table 4. Limitation: Optional cells rest on sparse data, which the paper states.

## CG-07. Statin, gene chosen by drug

Not one condition for all statins.

- Simvastatin, atorvastatin, lovastatin, pravastatin, pitavastatin: SLCO1B1 phenotype only, after a real diplotype. ABCG2 and CYP2C9 are not required.
- Rosuvastatin: SLCO1B1 phenotype and ABCG2 rs2231142 phenotype are separate recommendations. Missing ABCG2 blocks only the ABCG2 half.
- Fluvastatin: SLCO1B1 and CYP2C9. Missing CYP2C9 blocks only the CYP2C9 half.
- No drug uses all three genes as one score.

Source: Cooper-DeHoff et al. 2022, DOI 10.1002/cpt.2557. A 521-only local genotype does not satisfy the SLCO1B1 half. Clinical limits in the tables include kidney, liver, drug interactions, and, for rosuvastatin, ancestry-related dosing notes.

## Conditions deliberately not specified

F2 with F5, MTHFR with anything, GSTM1 with GSTT1, HFE with a second iron gene, and HLA-DRB1 with HLA-B. Evidence categories are in document 68. They have no joint output.
