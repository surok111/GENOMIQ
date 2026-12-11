# TPMT

Source note: group9.md. Accessed 2026-11-23. Research only. Not an approved change to GenomIQ.

### Current GenomIQ coverage

`data/group9_TPMT.txt`. Diplotypes `*1/*1`; intermediate examples `*1/*2`, `*1/*3A`, `*1/*3B`, `*1/*3C`; poor examples including `*3A/*3A`. A possible-intermediate row is described. Azathioprine doses are tied to NUDT15 normal metabolizer status: standard dose, 30–80 percent, alternative drug, and 20–50 percent when both genes are intermediate. Drugs: azathioprine, mercaptopurine, thioguanine. The file cites CPIC and PMID 41618934 for the 2025/2026 guideline and a May 2026 clarification that one no-function allele plus one decreased-function allele is intermediate, not possible intermediate, with the same recommendation.

### External findings

Three actionable CPIC pairs, all level A: azathioprine, mercaptopurine, thioguanine. Guideline `TPMT, NUDT15 and Thiopurines`, id 100428, version 72, ClinPGx `PA166251442`, URL `https://www.clinpgx.org/guideline/PA166251442`. One hundred five unique recommendation rows were downloaded, classifications Strong and Moderate. NUDT15 is a co-gene and is not a GenomIQ gene record.

FDA section 1: azathioprine, mercaptopurine, and thioguanine, each with TPMT and/or NUDT15. Poor metabolizers: consider alternative therapy for azathioprine, and the mercaptopurine and thioguanine rows say poor metabolizers generally tolerate 10 percent or less of the recommended dosage. Intermediate metabolizers: dose reduction. Intermediate status for both genes may need a larger reduction. The FDA text says to use the labeling for specific doses.

This pass did not re-open PMID 41618934, so the local citation is recorded as a local citation rather than reconfirmed. The CPIC API guideline version retrieved today is 72.

### Gap class

TPMT diplotypes and the NUDT15 interaction are the strongest thiopurine content in the database. NUDT15 itself cannot be interpreted because it has no gene record. Defining variants for `*2`, `*3A`, `*3B`, and `*3C` are not stored. Possible-intermediate versus intermediate needs the May 2026 note checked against the downloaded recommendation phenotypes before the old term is deleted.

### Conflicts

The local 30–80 percent and 20–50 percent bands are more specific than the FDA table, which points to the label. That is a guideline-versus-label difference, not automatically an error. It should remain source-specific. A report that shows a TPMT dose while NUDT15 is unknown can overstate precision. CPIC recommendations in the download are phenotype combinations of both genes.

### Limitations

DPWG thiopurine text was not retrieved. Allele frequencies, especially alleles other than `*3A` outside European-ancestry panels, were not retrieved. A test that reports only `*3A` will miss `*3B` and `*3C`.

### Proposed addition, not approved

Add NUDT15 as a linked gene only after its own dossier and allele definitions exist. Until then, every TPMT recommendation that assumes normal NUDT15 should say that the second gene was not tested. Store FDA and CPIC dose language separately.

### Review

Required. Myelosuppression is the harm, and the two-gene assumption is easy to miss.
