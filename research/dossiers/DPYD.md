# DPYD

Source note: group9.md. Accessed 2026-11-23. Research only. Not an approved change to GenomIQ.

### Current GenomIQ coverage

`data/group9_DPYD.txt`. Activity-score phenotypes for normal, intermediate, and poor function, with HGVS examples including `c.1905+1G>A` (`*2A`), `c.1679T>G` (`*13`), `c.85T>C` (`*9A`), HapB3, and homozygous poor-function combinations. Drugs in the pharmacogenomic table: capecitabine, fluorouracil, tegafur. Five recommendation bullets. The interpreter can expand `*2A/*2A` to `c.[1905+1G>A];[1905+1G>A]`.

### External findings

CPIC pairs: capecitabine and fluorouracil are level A and used for recommendations. A third pair is level C and is not a recommendation; the drug list identifies the actionable drugs as capecitabine and fluorouracil, which matches the local statement that tegafur is not an actionable CPIC pair.

Guideline `DPYD and Fluoropyrimidines`, id 100419, version 73, ClinPGx `PA166251462`, URL `https://www.clinpgx.org/guideline/PA166251462`. Ten unique recommendation rows were downloaded, classifications Strong and Moderate, drugs capecitabine and fluorouracil only.

FDA section 1: capecitabine, partial or complete DPD deficiency, avoid use in complete deficiency, no dose has proven safe in complete deficiency, individualize partial deficiency. Fluorouracil, partial or complete deficiency, no dose has proven safe in complete deficiency, and the retrieved sentence says insufficient data to recommend a dose in partial deficiency. Flucytosine, complete DPD deficiency, do not use. Flucytosine is not in the GenomIQ DPYD drug table.

PharmVar allele definitions were not retrieved.

### Gap class

The main CPIC fluoropyrimidine structure is present. Flucytosine is missing. Full allele tables, including alleles whose activity value changed between guideline versions, are not stored as versioned allele records. The local file already notes a July 2026 activity-value issue for one allele; that note was not re-derived from CPIC in this pass and should stay marked as a local note until the allele table is re-downloaded.

### Conflicts

FDA fluorouracil text in the retrieved table says insufficient data to recommend a partial-deficiency dose. CPIC does publish activity-score dose reductions and uses Strong or Moderate classifications. That is a real difference in recommendation content. Tegafur is local and level C, not an actionable CPIC pair. Do not present tegafur as if it had the capecitabine recommendation.

### Limitations

DPWG fluoropyrimidine recommendations were not retrieved. EMA product information was not retrieved. Allele frequencies were not retrieved. Rare alleles not in the three local examples can be misread as normal if the test does not cover them; that limitation belongs in the report and was not given a population percentage here.

### Proposed addition, not approved

Add the FDA flucytosine contraindication as an FDA statement. Store CPIC and FDA fluorouracil partial-deficiency positions side by side. Do not add tegafur dose text.

### Review

Required. Fluoropyrimidine toxicity is life-threatening, and the FDA/CPIC dose difference must be resolved by a clinician, not by this research file.
