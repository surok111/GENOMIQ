# 72. Point 3 completion assessment

Accessed 23 November 2026. Point 3 in this task is the co-gene catalogue. It is not a calculator and not the implementation step that earlier documents said was not authorized.

## Scope

All 44 genes were in the search. Most have no co-gene rule. The pairs that do are listed in documents 67–71. All four groups named in the task were investigated from primary CPIC articles or, for carbamazepine, from the local quotation of PMID 29392710. The carbamazepine guideline PDF and the full thiopurine dose grid were not re-opened cell by cell. Those limits are stated on the relevant rows.

Twelve source files and twelve parser groups were the local corpus. Section count remains 163 numbered sections, not 176, as in document 59.

## Counts

| Status | Items |
|---|---|
| Guideline-supported combination | CG-02, CG-03, CG-04, CG-05, CG-06, CG-07a, CG-07b, CG-07c |
| Single-gene rule kept separate from those combinations | TPMT phenotype, SLCO1B1 phenotype, HLA-B*15:02-positive avoidance |
| Independent clinical risk factors | F2 and F5 |
| Biological relationship only | Folate-cycle genes, HFE with other iron genes, vitamin K cycle as biology rather than as the algorithm |
| Statistical association only | GSTM1 with GSTT1, HLA-DRB1 literature rows |
| Conflicting evidence | CPIC warfarin algorithm versus DPWG percents. DPYD activity values are not a co-gene conflict and stay in document 50 |
| Insufficient evidence | Local MTHFR-plus-thrombophilia sums |
| Not applicable as a co-gene | HLA-B*57:01, HLA-B*58:01, MCM6/LCT, CYP3A and HMGCR for statins, oxcarbazepine paired with HLA-A on the text that was read |
| Validated beyond the guideline | None |
| Supported functional interaction as its own class | None |

Additional dependencies found beyond the original four: phenytoin HLA-B plus CYP2C9, amitriptyline CYP2D6 plus CYP2C19, and the statin split into drug-specific pairs rather than one triple. The folate, iron, GST, and HLA-DRB1 candidates were found and not promoted.

## External genes

NUDT15 for a thiopurine dose. ABCG2 for the rosuvastatin ABCG2 recommendation. HLA-A*31:01 for carbamazepine cells that name it. CYP4F2 and rs12777823 only when the 2017 warfarin guideline’s conditions apply and the result exists. Other iron genes are a biological caveat, not a required test for an HFE genotype.

## What must be true before a joint conclusion

CG-02 needs both phenotypes. CG-03 needs both genotypes and the algorithm’s covariates. CG-04 needs HLA-A except for the *15:02-positive avoidance row. CG-05 needs HLA-B before any “HLA negative” sentence, then CYP2C9. CG-06 needs both metabolizer calls, with CYP2C19 rapid separated from ultrarapid and CYP2D6 copy number as an integer. CG-07 needs an SLCO1B1 diplotype, plus ABCG2 or CYP2C9 only for the drug that uses them.

If the partner is missing, the justified remainder is the single-gene statement and nothing more. The partner is not normal.

## Suitable for a later implementation, and only then

None of these conditions is implemented now. The ones that are specified tightly enough to implement later, after the phenotype-layer blockers in documents 59 and 66 are fixed, are:

- CG-05, because both genes are in the panel and Table 3 was read, including the explicit fallback when CYP2C9 is unknown after a true HLA-B negative.
- CG-04’s *15:02-positive branch only.
- CG-06’s Strong and Moderate cells only, and only after CYP2C19 and CYP2D6 phenotypes are determinate.
- CG-01, the TPMT name, not the dose.

## Informational only until inputs or text exist

CG-02 dose, CG-03 dose, CG-04 cells that need HLA-A, CG-07 in full, F2 with F5, and every biological or statistical row. Optional amitriptyline cells stay informational because the guideline says the data are sparse. Unread thiopurine grid cells stay informational. DPWG warfarin percents stay a second method, not a merged rule.

## Point 3 status

The catalogue is complete for the evidence that was retrieved. It is not a warrant to calculate. The phenotype errors in document 60, the missing diplotypes and copy numbers, and the absent partner genes still block a deterministic multi-gene program. No production file, parser, or database was modified.
