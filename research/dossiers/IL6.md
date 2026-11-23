# IL6

Source note: group2.md. Accessed 2026-11-23. Research only. Not an approved change to GenomIQ.

### Current GenomIQ coverage

`data/group2_immune.txt`. OMIM-style rows `.0001` and `.0002`. Supplement genotypes `GG`, `GC`, `CC`. Fourteen pharmacogenomic tables, 40 rows. Thirty-three recommendation bullets. Drugs in the extracted sample include TNF-alpha inhibitors, DPP-4 inhibitors, NSAIDs, thiopurines, and several cytotoxic regimens.

### External findings

IL6 is absent from the CPIC gene table, pair extract, guideline list, and the FDA Table of Pharmacogenetic Associations retrieved 2026-11-23.

### Gap class

Known: IL6 is a cytokine gene, and the local file stores study associations. Not known from this pass: which of the 40 rows would survive a fresh ClinPGx level check. No genotype-to-dose map was found in CPIC or FDA.

### Conflicts

None between CPIC and FDA.

### Limitations

Promoter nomenclature (−174G>C and others) was not re-derived from a reference sequence in this pass. The supplement does not name the rsID in the genotype column.

### Proposed addition, not approved

Do not add a drug recommendation. If the genotype table is kept, attach the rsID and the study level to each row that is currently only a bullet.

### Review

Required if recommendation bullets are displayed as clinical actions.
