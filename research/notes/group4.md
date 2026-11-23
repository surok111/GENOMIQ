# Group 4 dossiers — lipids and cardiovascular risk

Accessed 2026-11-23. APOE has a new regulatory drug context that the statin paragraphs do not capture. F2 and F5 are thrombophilia genes, not CPIC dosing genes.

## APOE

### Current GenomIQ coverage

`data/group4_lipids.txt`. Genotypes `E2/E2`, `E2/E3`, `E3/E3`, `E3/E4`, `E4/E4`. Statin text says carriers of the rs7412 C allele (E2) may have a smaller LDL-C reduction on atorvastatin, pravastatin, and simvastatin, with a level cited as 2B. No CPIC-style recommendation table.

### External findings

APOE is in the CPIC gene table. One pair, level D, not used for a recommendation. No CPIC guideline lists APOE.

FDA Table of Pharmacogenetic Associations, section 1, retrieved 2026-11-23:

- Donanemab-azbt, APOE, ε4/ε4 homozygotes: higher risk of amyloid-related imaging abnormalities (ARIA). Consider benefit and the risk of serious adverse events associated with ARIA when deciding to initiate treatment.
- Lecanemab-irmb, APOE, ε4/ε4 homozygotes: the same class of statement for ARIA.

These rows are regulatory therapeutic-management associations. They are not statin dose algorithms. The FDA table retrieved does not use APOE to set a statin dose.

### Gap class

Isoforms E2/E3/E4 are present. The ARIA associations are missing. The statin LDL-response sentence is a different evidence class and was not re-checked against its paper in this pass.

### Conflicts

No direct numerical conflict. There is a category error if E4 is described only as a lipid allele and the amyloid-antibody risk is omitted, or if a level 2B statin association is presented as if it had the same standing as the FDA ARIA rows.

### Limitations

This pass did not open the donanemab or lecanemab prescribing labels beyond the FDA associations table. Label sections, imaging schedules, and heterozygote wording were not copied. APOE ε4 and Alzheimer disease risk outside those two drugs was not researched as a diagnostic claim. DPWG was not retrieved.

### Proposed addition, not approved

Add two sourced FDA statements, restricted to ε4/ε4 and to the named antibodies, with the table's own wording and section 1 status. Keep the statin association in a separate evidence class. Do not add a statin dose change.

### Review

Required before either ARIA sentence is shown to a clinician. The decision to start these antibodies is a specialist decision.

## F2

### Current GenomIQ coverage

Genotypes `GG` (wild type), `GA`, `AA` for the prothrombin variant used by the file. No pharmacogenomic drug table in the extract.

### External findings

F2 is absent from the CPIC gene table and from the FDA pharmacogenetic-associations table retrieved 2026-11-23. CPIC has no anticoagulant dosing guideline for F2.

### Gap class

A thrombophilia genotype table is present. Drug-selection rules for estrogen, surgery, or anticoagulation were not in the sources retrieved and must not be inferred. ACMG or ACOG thrombophilia testing statements were not re-fetched in this pass.

### Conflicts

None in CPIC or FDA.

### Limitations

The historical name c.*97G>A / G20210A was not re-checked against a reference sequence here. Penetrance and testing indications remain unverified in this pass.

### Proposed addition, not approved

None for prescribing. A later testing-indication statement needs the primary ACMG or specialty guideline, not a pharmacogenetic phenotype.

### Review

Required if the report turns a heterozygous result into a drug or anticoagulant instruction.

## F5

### Current GenomIQ coverage

Genotypes `CC`, `CT`, `TT` for the factor V Leiden assay used by the file. No drug table in the extract.

### External findings

F5 is in the CPIC gene table. Two pairs, both level C, neither used for a recommendation. No CPIC guideline lists F5. FDA associations table: no F5 row.

### Gap class

The Leiden genotype is present. CPIC's own pairs are not recommendations. No verified drug dose was found.

### Conflicts

None between a recommendation and a label, because no recommendation was retrieved.

### Limitations

Same thrombophilia-guideline gap as F2. Resistance to activated protein C is an assay, not an allele definition, and it was not reconciled here.

### Proposed addition, not approved

Do not add a warfarin or contraceptive rule from F5 alone. Warfarin initiation in GenomIQ is the CYP2C9 / VKORC1 / CYP4F2 problem.

### Review

Required if a Leiden result is displayed as a dosing instruction.

## LPL

### Current GenomIQ coverage

Genotypes `CC (S/S)`, `CG (S/X)`, `GG (X/X)`, plus `D36N`, `rs268`, and a rare loss-of-function row. Statin response annotations are present at study level. No CPIC recommendation table.

### External findings

LPL is absent from the CPIC gene table and the FDA associations table retrieved 2026-11-23.

### Gap class

Common and rare variants are named. They are not a statin dosing guideline. Familial chylomicronemia is a disease phenotype and was not re-documented from a primary source here.

### Conflicts

None in CPIC or FDA.

### Limitations

The S447X haplotype shorthand in the genotype labels was not re-mapped to rs328 in this pass.

### Proposed addition, not approved

No dose. Separate rare loss-of-function disease variants from the common polymorphism.

### Review

Required before a statin dose is attached to LPL.

## PCSK9

### Current GenomIQ coverage

Common `GG/GT/TT` genotypes, plus `E670G`, gain-of-function examples `S127R` and `D374Y`, and a rare gain-of-function row. A local recommendation sentence says rs11591147 T-allele carriers have a greater LDL-C reduction on atorvastatin and that a dose reduction may be considered. The extracted association level for that statin row is 3.

### External findings

PCSK9 is absent from the CPIC gene table and from the FDA associations table retrieved 2026-11-23. No CPIC statin guideline uses PCSK9. The CPIC statin guideline retrieved the same day uses SLCO1B1, ABCG2, and CYP2C9.

### Gap class

The biological distinction between loss-of-function and gain-of-function is started in the file. The dose-reduction sentence is not supported by CPIC or by the FDA associations table. The figure of a 55.6 percent greater LDL-C reduction was not re-opened from its paper in this pass and is not confirmed here.

### Conflicts

Local recommendation versus absence of a CPIC or FDA dose rule. That is an evidence-class conflict, not a disagreement between two guidelines.

### Limitations

Monoclonal antibodies and siRNA against PCSK9 are drugs aimed at the protein. Their labels were not retrieved. Genotype-guided use of those drugs must not be invented.

### Proposed addition, not approved

Remove the dose-reduction sentence from any future clinical display until a primary study and a specialist review support it. Keep level 3 text labeled as an association. Do not import the CPIC statin algorithm into PCSK9.

### Review

Required. A dose suggestion is already in the authored file.
