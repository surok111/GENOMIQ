# Group 3 dossiers — vitamins and micronutrients

Accessed 2026-11-23. These are not CPIC guideline genes. HFE is a disease-risk gene that also has drug annotations in the local file.

## MTHFD1

### Current GenomIQ coverage

`data/group3_vitamins.txt`. Genotype rows in the extract are `AG (R/Q)` and `AA (Q/Q)`. No pharmacogenomic drug rows were extracted. The wild-type homozygote is not a separate row in that extract.

### External findings

MTHFD1 is absent from the CPIC gene table and the FDA associations table retrieved 2026-11-23.

### Gap class

One missense genotype is present. The reference homozygote, the rsID, allele function, and any drug association were not found in CPIC or FDA. The local file should not be extended by inference from the folate pathway.

### Conflicts

None found.

### Limitations

Functional studies of p.Arg653Gln were not re-read. Frequency by population was not retrieved.

### Proposed addition, not approved

Add the reference genotype and rsID only with a cited sequence source. Do not add a folate-prescription rule from this gene alone.

### Review

Not required for prescribing until a drug claim is added.

## VDR

### Current GenomIQ coverage

Eight OMIM-style variant rows. Multiple ClinPGx-style drug rows, including vitamin D analogues, bisphosphonates, and biologics. A genotype supplement exists. Recommendation bullets exist.

### External findings

VDR is in the CPIC gene table. Two pairs, both level D, neither used for a recommendation. No CPIC guideline. FDA associations table: no VDR row.

### Gap class

Vitamin D biology is represented as disease and association text. CPIC does not assign a metabolizer phenotype or a dose. Study rows should remain associations.

### Conflicts

None between CPIC and FDA.

### Limitations

Restriction-site haplotypes (FokI, BsmI, ApaI, TaqI) are a known nomenclature problem. This pass did not map each local row to an rsID and a reference sequence.

### Proposed addition, not approved

A variant crosswalk, if built later, needs one rsID per row and no new dose.

### Review

Required before a VDR genotype changes a drug dose.

## GC

### Current GenomIQ coverage

OMIM-style rows `.0001`–`.0003`. Few drug rows (bevacizumab, cetuximab, deferasirox in the extract). Group 3 places GC with vitamin D binding.

### External findings

GC is absent from the CPIC gene table and the FDA associations table retrieved 2026-11-23.

### Gap class

No prescribing association was verified. The gene is not a conventional pharmacogene.

### Conflicts

None found.

### Limitations

Gc isoform nomenclature (Gc1s, Gc1f, Gc2) was not reconciled to the three OMIM-style rows in this pass.

### Proposed addition, not approved

None for dosing.

### Review

Not required unless a drug sentence is promoted.

## HFE

### Current GenomIQ coverage

Eight OMIM-style variant rows. Drug annotations in the extract include iron, erythropoietin, anthracyclines, adalimumab, atenolol, and pazopanib. The clinically used genotypes for hereditary hemochromatosis are not given as a clean C282Y / H63D diplotype table in the extracted genotype sample.

### External findings

HFE is absent from the CPIC gene table and from the FDA Table of Pharmacogenetic Associations retrieved 2026-11-23. CPIC does not provide a drug guideline. ACMG or EASL hemochromatosis guidance was not retrieved in this pass, so no diagnostic recommendation is proposed here.

### Gap class

The gene is present. A source-backed genotype-to-diagnosis table for p.Cys282Tyr and p.His63Asp was not verified from a primary guideline in this pass, and it is not a CPIC phenotype. Drug annotations are a separate, weaker class.

### Conflicts

None in CPIC or FDA. There is a category conflict inside the product if HFE disease genotypes and drug annotations are shown as one pharmacogenetic result.

### Limitations

Penetrance of C282Y homozygosity, family testing, and phlebotomy indications were not re-read from a current liver or genetics guideline. They must not be filled in from memory.

### Proposed addition, not approved

After a specialist retrieves a current hemochromatosis guideline, represent diagnosis and drug annotations as separate record types. Do not invent a drug dose now.

### Review

Required. HFE is a disease gene, and the current drug annotations are not a substitute for that guideline.

## FUT2

### Current GenomIQ coverage

OMIM-style rows `.0001`–`.0003`. Supplement genotypes include `CC (FF)`, `CT (Ff)`, `TT (ff)`, and a second `CC/CT` table. One extracted drug association is ethanol.

### External findings

FUT2 is absent from the CPIC gene table and the FDA associations table retrieved 2026-11-23. Secretor status is a carbohydrate-antigen phenotype, not a metabolizer phenotype.

### Gap class

A secretor-style genotype table is present. No drug recommendation was found in CPIC or FDA. Vitamin B12 and infection associations are epidemiological and were not re-retrieved as guidelines.

### Conflicts

None in the prescribing sources retrieved.

### Limitations

The two genotype tables may not be the same variant. This pass did not confirm that `FF/ff` and the second `CC/CT` table share one rsID.

### Proposed addition, not approved

Identify the variant before adding any phenotype sentence. No drug dose.

### Review

Required only if secretor status is reported as a clinical action.
