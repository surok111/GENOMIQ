# Group 2 dossiers — immune and inflammatory genes

Accessed 2026-11-23. These genes have large ClinPGx-style annotation tables in GenomIQ. That volume is not the same thing as a prescribing guideline.

## IL6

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

## TNF

### Current GenomIQ coverage

Seven OMIM-style variant rows. A large pharmacogenomic section: 20 tables, 115 rows. Supplement genotypes include `GG` and further rows. Twenty-five recommendation bullets. The authored text already summarizes many ClinPGx annotations, including both positive and negative results.

### External findings

TNF is in the CPIC gene table. Four pairs were returned; non-removed pairs are level C, and none are `usedforrecommendation`. No CPIC guideline lists TNF. FDA associations table: no TNF row.

### Gap class

The annotation corpus is broad and already includes negative studies. It is incomplete as a guideline source because no guideline was retrieved. CPIC level C means CPIC is not using these pairs for recommendations.

### Conflicts

None between a CPIC recommendation and an FDA recommendation. Internal risk: a significant single-study row can sit beside a non-significant row for a related drug without a visible evidence class in the recommendation bullets.

### Limitations

This pass did not re-read the 115 source papers. DPWG was not retrieved.

### Proposed addition, not approved

Add evidence class and "not a CPIC recommendation" to the gene. Do not collapse the 115 rows into one phenotype.

### Review

Required before a TNF genotype changes a prescription sentence.

## HLA-DRB1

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

## NLRP3

### Current GenomIQ coverage

Eight OMIM-style variant rows. Pharmacogenomic sample drugs are TNF-alpha inhibitors (etanercept, infliximab). Recommendation text exists in the gene block. This is primarily an inflammasome gene; pathogenic variants cause distinct autoinflammatory disease and are not a star-allele pharmacogene.

### External findings

NLRP3 is absent from the CPIC gene table, pair extract, guideline list, and FDA associations table retrieved 2026-11-23.

### Gap class

Disease variants and drug-response annotations are different categories. The file has the disease-variant style rows. No prescribing guideline was found.

### Conflicts

None in CPIC or FDA.

### Limitations

OMIM and ClinGen were not re-fetched for the eight variant rows. Their pathogenicity was not re-established in this pass.

### Proposed addition, not approved

Do not add a TNF-inhibitor dose rule. Mark OMIM-style rows as disease variants, not pharmacogenetic genotypes.

### Review

Required if any NLRP3 disease variant is reported with a drug sentence.

## CRP

### Current GenomIQ coverage

Supplement genotypes `CC`, `CT`, `TT`. Pharmacogenomic drugs in the extract include NSAIDs, adalimumab, fenofibrate, rosuvastatin, tacrolimus, and warfarin. Recommendation bullets exist.

### External findings

CRP is absent from the CPIC gene table and the FDA associations table retrieved 2026-11-23. No star alleles.

### Gap class

CRP concentration is an acute-phase measurement. A genotype at one CRP SNP does not, on the sources retrieved, change warfarin or statin dose. Those drugs are already covered by other genes where a guideline exists.

### Conflicts

None between CPIC and FDA. Presentation risk if a CRP annotation is read as a warfarin adjustment.

### Limitations

The rsID for the `CC/CT/TT` table was not re-verified from a reference sequence in this pass.

### Proposed addition, not approved

No dose text. Identify the variant explicitly or mark the genotype table as incomplete.

### Review

Required before a CRP genotype is allowed to alter warfarin, statin, or tacrolimus text.
