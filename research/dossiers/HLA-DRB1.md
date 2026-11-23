# HLA-DRB1

Source note: group2.md. Accessed 2026-11-23. Research only. Not an approved change to GenomIQ.

### Current GenomIQ coverage

OMIM-style rows `.0001` and `.0002`. Thirty-four pharmacogenomic tables, 125 rows. The supplement genotype table is only `*07:01 Negative` and `*07:01 Positive`. The positive row's clinical-risk cell combines lapatinib hepatotoxicity, azathioprine pancreatitis, and reduced hepatitis B vaccine response. A separate FDA-shaped row in the same file says lapatinib / HLA-DRB1 / `*07:01` positive: higher hepatotoxicity risk, and monitor liver function tests regardless of genotype. The file also says a local CPIC export did not list HLA-DRB1 guidelines.

### External findings

HLA-DRB1 is in the CPIC gene table. Two pairs were returned, levels B/C and C, neither `usedforrecommendation`. No CPIC guideline lists HLA-DRB1. CPIC abacavir, allopurinol, and carbamazepine guidelines retrieved the same day name HLA-B or HLA-A, not HLA-DRB1.

FDA Table of Pharmacogenetic Associations, section 2, retrieved 2026-11-23: lapatinib, HLA-DRB1, `*07:01` allele positive, higher adverse-reaction risk (hepatotoxicity). The same sentence says to monitor liver function tests regardless of genotype. A second section 2 row names HLA-DQA1 `*02:01` for lapatinib. HLA-DQA1 is not a GenomIQ gene.

### Gap class

`*07:01` is present and is the FDA allele. The positive genotype cell is incomplete because it merges three associations of different evidence classes. The FDA monitoring sentence is present elsewhere in the file and is absent from the genotype-risk cell. Azathioprine pancreatitis and vaccine response were not FDA therapeutic-management rows in the table retrieved. CPIC thiopurine recommendations retrieved for TPMT do not use HLA-DRB1.

### Conflicts

The genotype cell says high risk on lapatinib. The FDA row, which the same file also stores, says monitor liver tests regardless of genotype. Those statements do not authorize the same action. CPIC does not currently make this an actionable pair.

### Limitations

Allele resolution for HLA-DRB1 depends on typing method. A single `*07:01` positive/negative assay does not genotype the other alleles named in the annotation tables. Population frequency of `*07:01` was not retrieved. DPWG was not retrieved.

### Proposed addition, not approved

Split the positive row into separate sourced statements. Keep the FDA lapatinib statement as regulatory labeling evidence, including "monitor regardless of genotype." Keep the azathioprine and vaccine statements as study annotations with their PMIDs, which are already in the file. Do not connect `*07:01` to the CPIC abacavir or allopurinol rules.

### Review

Required. This gene can currently match `*07:01 Positive` to a blended risk sentence.
