# 48. Point 2 completion assessment

Accessed 23 November 2026.

Point 2 in this audit is the phenotype-assignment layer: how a molecular result becomes a gene-level functional class. Point 3 would be a deterministic implementation of those rules. Point 3 is not started. No calculator, schema, or production row was written.

## What is fully verified

The CYP2C9 activity-score map is verified from the 2020 CPIC phenytoin update and the 2022 statin guideline: score 2 normal, 1 or 1.5 intermediate, 0 or 0.5 poor, uncertain alleles indeterminate, no rapid class. *2/*2 moved from poor to intermediate in that 2020 update.

The CYP2D6 threshold numbers are verified from the 2019 CPIC/DPWG consensus and the 2020 opioid supplement: 0 poor; greater than 0 and less than 1.25 intermediate; 1.25 through 2.25 normal; greater than 2.25 ultrarapid. The pre-2019 CPIC and DPWG cuts are documented as replaced.

The SLCO1B1 category rules, the 2025 NAT2 map, the 2025 TPMT map, and the 2017 DPYD score bins were read from the cited tables. Allele-function categories used by CPIC were read from the curation framework.

## What is partially verified

CYP2C19 category examples were read. The full diplotype file, including every decreased-function combination, was not.

CYP2D6 copy number, hybrids, and the *41 value change are documented as far as the opened papers and the October 2026 workbook go. *83 and a universal *5 breakpoint are not.

NAT2’s rule is verified. Applying it to local *6A and *7B is not, because those legacy SNP lists are not the current cores.

TPMT’s rule is verified. The joint thiopurine phenotype is not, because NUDT15 is outside the 44 genes and is not stored.

VKORC1 has no metabolizer phenotype. The warfarin algorithm’s dependence on CYP2C9 and clinical factors is documented from the local CPIC quotation. The algorithm’s coefficients were not re-read from the Gage or IWPC papers.

HLA-B*15:02 carrier status is the class the local CPIC citation uses. The sequence behind a two-field name was retrieved only for B*15:02:01:01, which is one allele inside the group.

APOE isoform assignment from two phased rs ids is documented. A drug-label phenotype was not read from the label.

## What remains conflicting

DPYD activity 0.5 versus the unpublished 0.75 for c.1129-5923C>G.

DPYD compound-genotype scoring: CPIC assigns a score; the opened DPWG table does not, and asks for phenotyping.

CYP2D6*41 as 0.5 in the 2019 examples and 0.25 in the October 2026 workbook. *1/*41 stays normal under both. The local intermediate label matches neither.

## What remains unresolved

No assignment rule was retrieved for NQO1, HLA-DRB1, HFE, FUT2, F2, F5, PCSK9, CYP1A2, MCM6/LCT, COMT, MTHFR, AHCY, CBS, CYP1A1, GSTP1, GSTM1, GSTT1, or TP53.

No phenotype calculus was retrieved, and none was invented, for SOD2, CAT, GPX1, IL6, TNF, NLRP3, CRP, MTHFD1, VDR, GC, LPL, ACTN3, FTO, PPARG, MTR, or MTRR.

GRCh37 coordinates, several rs pages, PharmVar’s live grid, most DPWG guidelines, and FDA label PDFs were not opened in this pass. An unopened source is not evidence that it has no rule.

## Genes with a specified phenotype rule

CYP2C9, CYP2C19, CYP2D6, SLCO1B1, NAT2, DPYD, TPMT, and HLA-B have a specified class system, with the limits above. VKORC1 has a specified genotype input and no metabolizer class. APOE has a specified isoform genotype.

## Genes that cannot support a deterministic phenotype assignment now

Every gene marked `unresolved` or `not_applicable` in document 44.

Among the genes that do have a rule, a deterministic run is still blocked when the record lacks a required input: CYP2D6 xN and hybrids, CYP2C19 collapsed rapid/ultrarapid, SLCO1B1 521-only calls, NAT2 *6A and *7B, DPYD if 0.75 is treated as current, TPMT if the output is silently a joint thiopurine phenotype, HLA two-field names treated as one sequence, and any untested gene treated as normal.

## Before Point 3

Point 3 needs, at minimum:

- A decision on the unsettled DPYD value and on the CPIC versus DPWG compound-genotype split.
- A decision on whether local *2/*2, *1/*41, collapsed CYP2C19 phenotypes, and NAT2 “normal speed” will be left as historical text or later aligned. This audit does not align them.
- Integer copy number and hybrid calls before any CYP2D6 ultrarapid assignment.
- Phased diplotypes where the rule requires them.
- An explicit missing-state set from document 47, so that “not tested” cannot become normal.
- NUDT15 if a joint TPMT action is in scope. Adding that gene is a scope change and was not done.
- No use of local CYP1A2, CYP1A1, GST, or NQO1 activity labels as if they were CPIC phenotypes.

## Status counts

| Status | Count | Genes |
|---|---|---|
| verified | 1 | CYP2C9 |
| partially_verified | 8 | CYP2C19, CYP2D6, SLCO1B1, NAT2, TPMT, VKORC1, HLA-B, APOE |
| conflicting | 1 | DPYD |
| unresolved | 18 | NQO1, HLA-DRB1, HFE, FUT2, F2, F5, PCSK9, CYP1A2, MCM6/LCT, COMT, MTHFR, AHCY, CBS, CYP1A1, GSTP1, GSTM1, GSTT1, TP53 |
| not_applicable | 16 | SOD2, CAT, GPX1, IL6, TNF, NLRP3, CRP, MTHFD1, VDR, GC, LPL, ACTN3, FTO, PPARG, MTR, MTRR |

44 genes. These counts describe the phenotype-rule audit. They do not say the knowledge base is complete or clinically validated.

No production file, parser, database, or recommendation was changed.
