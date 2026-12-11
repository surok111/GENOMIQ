# NQO1

Source note: group1.md. Accessed 2026-11-23. Research only. Not an approved change to GenomIQ.

### Current GenomIQ coverage

OMIM-style row `.0001`. Two identical supplement genotype tables: `CC (Pro/Pro)`, `CT (Pro/Ser)`, `TT (Ser/Ser)`. Six pharmacogenomic tables, 50 rows, including warfarin, imatinib, fluorouracil, platinum agents, and anthracyclines. Nineteen recommendation bullets.

### External findings

NQO1 is in the CPIC gene table. Eight pairs were returned; the non-removed pairs are CPIC level D, and none have `usedforrecommendation` true. No CPIC guideline names NQO1. FDA associations table: no NQO1 row.

### Gap class

The common protein variant is represented. CPIC does not translate it into a phenotype or a dose. Fifty annotation rows are not fifty guidelines. Warfarin dosing in GenomIQ belongs to CYP2C9 and VKORC1, not to NQO1.

### Conflicts

No CPIC-versus-FDA conflict. There is a presentation risk: a level D annotation can be read as if it modified the warfarin algorithm.

### Limitations

PharmVar was not queried. NQO1 is not a PharmVar star-allele gene on the sources used here. DPWG and EMA pages were not retrieved for NQO1.

### Proposed addition, not approved

No dose text. Separate NQO1 annotations from the warfarin recommendation path.

### Review

Required before any NQO1 row is allowed to change a warfarin, fluorouracil, or imatinib sentence.
