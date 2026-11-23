# SOD2

Source note: group1.md. Accessed 2026-11-23. Research only. Not an approved change to GenomIQ.

### Current GenomIQ coverage

Source file `data/group1_detox.txt`. Sections 1.1–1.4 plus a genotype supplement. Section 1.1 has no parsed text. Section 1.2 has an OMIM-style variant table (`.0001`, `.0002`) and free text. Section 1.3 has six pharmacogenomic tables (27 rows) with ClinPGx-style annotation identifiers, drugs, and phenotypes. Section 1.4 has 24 recommendation bullets. The supplement genotypes are `CC`, `CT`, and `TT`.

### External findings

CPIC gene table, retrieved 2026-11-23 from `https://api.cpicpgx.org/v1/gene`: SOD2 is present (`clinpgxid` PA134, lookup method not a diplotype gene in the way CYP genes are; see the saved `research/sources/cpic_genes.json`). CPIC pair table: one non-removed pair, CPIC level D, `usedforrecommendation` false. No CPIC guideline lists SOD2. The FDA Table of Pharmacogenetic Associations retrieved the same day does not name SOD2.

### Gap class

The antioxidant function and the common genotype table are present. Allele-function assignments, diplotype-to-phenotype translation, and dose recommendations are not applicable on the sources retrieved. The 27 annotation rows are curated study associations, not guidelines. This pass did not re-adjudicate each PMID.

### Conflicts

None between CPIC and FDA, because neither source issues a SOD2 prescribing rule.

### Limitations

Mitochondrial SOD2 variants that cause disease are a different evidence class from a common coding polymorphism. The file's OMIM-style rows and the `CC/CT/TT` supplement are not linked to a retrieved OMIM page in this pass. OMIM narrative was not re-opened.

### Proposed addition, not approved

Keep the gene as an annotation-only record. Add a source-class field so level D and study rows cannot be displayed as a dose change. No new drug recommendation.

### Review

No prescribing change. Specialist review is needed only if a future edit promotes any SOD2 annotation to a recommendation.
