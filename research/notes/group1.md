# Group 1 dossiers — detoxification and antioxidant defense

Accessed 2026-11-23. These four genes are in GenomIQ. They are not CPIC prescribing genes. Star-allele nomenclature does not apply.

## SOD2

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

## CAT

### Current GenomIQ coverage

`data/group1_detox.txt`. OMIM-style rows `.0001`–`.0003`, supplement genotypes `CC/CT/TT`, four pharmacogenomic tables (9 rows), 23 recommendation bullets. The authored file already records a local check that CAT is absent from a CPIC guideline export and that anthracyclines, ethanol, atorvastatin, and hydroxyurea were not guideline drugs in that export.

### External findings

CAT is absent from the CPIC gene table retrieved 2026-11-23. No CPIC pair and no CPIC guideline. FDA pharmacogenetic-associations table: no CAT row.

### Gap class

Confirmed: no CPIC or FDA therapeutic-management association was found. The local negative CPIC check agrees with the live gene table. Study annotations remain informational.

### Conflicts

None found in the sources retrieved.

### Limitations

A negative CPIC result is not evidence that no paper exists. It is evidence that CPIC has not published a gene record or guideline.

### Proposed addition, not approved

Do not add a dose rule. Label the existing drug rows as curated associations.

### Review

Not required for a prescribing change.

## GPX1

### Current GenomIQ coverage

OMIM-style row `.0001`. Supplement genotypes `CC (Pro/Pro)`, `CT (Pro/Leu)`, `TT (Leu/Leu)`. One pharmacogenomic table, two rows (aspirin, beta blockers, clopidogrel, statins, clozapine appear in the extracted drug sample). Fifteen recommendation bullets.

### External findings

GPX1 is absent from the CPIC gene table and from the FDA associations table retrieved 2026-11-23. No star alleles.

### Gap class

The Pro/Leu genotype labels are a single-variant model. No authoritative genotype-to-drug recommendation was retrieved. Existing drug rows should stay informational.

### Conflicts

None found.

### Limitations

Population frequencies and the functional effect of rs1050450 were not re-measured from gnomAD or a functional study in this pass. Do not treat the local activity wording as newly verified.

### Proposed addition, not approved

None as a dosing rule. Record rs1050450 only if a primary functional paper is attached later.

### Review

Not required unless the recommendation bullets are later treated as prescribing advice.

## NQO1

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
