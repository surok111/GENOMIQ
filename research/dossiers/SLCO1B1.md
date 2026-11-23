# SLCO1B1

Source note: group5.md. Accessed 2026-11-23. Research only. Not an approved change to GenomIQ.

### Current GenomIQ coverage

Genotypes `TT`, `TC`, and `CC` at position 521. Drug text is centered on simvastatin, with atorvastatin and rosuvastatin mentioned. The phenotype is still easy to misread as a metabolizer phenotype. SLCO1B1 is a hepatic uptake transporter.

### External findings

Actionable CPIC drugs: atorvastatin, fluvastatin, lovastatin, pitavastatin, pravastatin, rosuvastatin, simvastatin. Guideline `SLCO1B1, ABCG2, CYP2C9, and Statins`, id 100426, version 73. Ninety-one unique recommendation rows were stored, with classifications Strong, Moderate, Optional, No Recommendation, and `n/a`. ABCG2 and the fluvastatin-related CYP2C9 component are not GenomIQ genes.

FDA table retrieved 2026-11-23: simvastatin, SLCO1B1, 521 TC or 521 CC, intermediate or poor function, higher concentrations and higher myopathy risk, with higher risk on 80 mg than on lower doses. That row is in section 2. Atorvastatin, SLCO1B1, 521 CC only, is in section 3: may result in higher concentrations, and the section introduction says a safety or response effect has not been established. A simvastatin myopathy sentence must not be copied onto atorvastatin.

### Gap class

Simvastatin is present. The other six CPIC statins are not stored as phenotype-specific recommendations. Transporter-function terms are only partly aligned with the FDA wording. `*5` and other star alleles were not defined from PharmVar. The local `T/T` genotype is the reference function class only if 521T is the reference allele; that convention should stay explicit.

### Conflicts

No contradiction was found between "521C increases simvastatin exposure" in the local file and the FDA row. The conflict is completeness and phenotype vocabulary, plus the absence of ABCG2. A high statin dose recommendation must not be copied from simvastatin onto every other statin.

### Limitations

DPWG statin text was not retrieved. CPIC and DPWG have differed in statin scope in earlier published guidelines; that was not re-checked here. Population frequency of 521C was not retrieved.

### Proposed addition, not approved

Add the CPIC statin recommendations drug by drug, with transporter phenotype, classification, and the co-genes named as out of scope when those genotypes are unavailable. Keep the FDA 80 mg simvastatin statement as an FDA statement.

### Review

Required before statin text changes.
