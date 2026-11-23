# Group 6 dossiers — nutrigenetics and sport

Accessed 2026-11-23. Forcing these genes into a pharmacogenetic dosing model would misrepresent the evidence that was retrieved.

## ACTN3

### Current GenomIQ coverage

`data/group6_nutrigen.txt`. Genotypes `RR`, `RX`, `XX` for the R577X sports polymorphism. No drug table.

### External findings

ACTN3 is absent from the CPIC gene table and the FDA associations table retrieved 2026-11-23.

### Gap class

A sports genotype is present. No drug, dose, or clinical-performance guideline was retrieved. Muscle performance associations are not pharmacogenetic recommendations.

### Conflicts

None in CPIC or FDA.

### Limitations

The primary sports literature was not re-reviewed. Population differences in 577X frequency were not retrieved.

### Proposed addition, not approved

Label the record as non-pharmacogenetic. No drug content.

### Review

Required only if a report presents RR/XX as a medical or training prescription.

## MCM6 / LCT

### Current GenomIQ coverage

One gene header covers MCM6 and LCT. Genotypes `CC`, `CT`, `TT`. No drug table. The usual clinical story is lactase persistence, regulated from MCM6, with the enzyme encoded by LCT.

### External findings

Neither MCM6 nor LCT is in the CPIC gene table or the FDA associations table retrieved 2026-11-23.

### Gap class

A persistence genotype is present. The rsID and the European-centric nature of the −13910 assay are not secured by a source in this pass. Other population-specific lactase variants were not retrieved and may be absent from a single-SNP test. That is a known limitation of this assay class, stated here as a limitation rather than as a new variant list.

### Conflicts

None in prescribing sources.

### Limitations

This pass did not document which allele is the persistence allele in the local `CC/CT/TT` table. Until the rsID and the strand are cited, the phenotype direction should be treated as unverified.

### Proposed addition, not approved

Cite rs4988235 only when a sequence source is attached. State that a negative European persistence test does not exclude other persistence alleles. No drug dose.

### Review

Required if dietary advice is generated automatically from this genotype.

## COMT

### Current GenomIQ coverage

Val158Met genotypes `Val/Val`, `Val/Met`, `Met/Met`. No drug table in group 6. The gene is nutrigenetic in this group.

### External findings

COMT is in the CPIC gene table. Nineteen pairs were returned, levels C or C/D, and none have `usedforrecommendation` true. COMT is named in the guideline `CYP2D6, OPRM1, COMT, and Opioids`, id 100416, version 73. The 15 unique opioid recommendation rows downloaded for that guideline are keyed by CYP2D6 phenotype in the extract. They do not supply a Val158Met dose. OPRM1 is not a GenomIQ gene.

### Gap class

The amino-acid genotype is present. A CPIC opioid dose based on COMT was not found. The guideline title is easy to over-read.

### Conflicts

None between a COMT dose and another source, because no COMT dose was retrieved. The conflict would be created if the guideline title were implemented as a COMT recommendation.

### Limitations

Pain-sensitivity literature was not re-reviewed. It is not a prescribing guideline.

### Proposed addition, not approved

Add an explicit note that the CPIC opioid guideline does not make COMT Val158Met actionable in the pair table retrieved on 2026-11-23. Do not add an opioid dose.

### Review

Required if COMT is ever moved into the opioid report.

## FTO

### Current GenomIQ coverage

rs9939609 genotypes `TT`, `TA`, `AA`. Two recommendation bullets. No drug table.

### External findings

FTO is absent from the CPIC gene table and the FDA associations table retrieved 2026-11-23.

### Gap class

An obesity-associated genotype is present. No pharmacogenetic recommendation was found. Lifestyle sentences in the local file were not re-validated against a trial.

### Conflicts

None in CPIC or FDA.

### Limitations

Effect sizes and population differences were not retrieved.

### Proposed addition, not approved

No drug content. Keep any lifestyle text out of the prescribing engine.

### Review

Required if weight-loss medication choice is inferred from FTO.

## PPARG

### Current GenomIQ coverage

Pro12Ala genotypes `CC`, `CG`, `GG`. Recommendation bullets concern insulin sensitivity and type 2 diabetes risk. No drug table.

### External findings

PPARG is absent from the CPIC gene table and the FDA associations table retrieved 2026-11-23. Thiazolidinedione labels were not retrieved. No source in this pass ties Pro12Ala to a pioglitazone or rosiglitazone dose.

### Gap class

A diabetes-risk genotype is present. Drug response is not established here.

### Conflicts

None found.

### Limitations

The strand of `CC/CG/GG` relative to Pro12Ala was not re-verified.

### Proposed addition, not approved

No diabetes-drug dose.

### Review

Required if a PPARG genotype is used to choose a glucose-lowering drug.
