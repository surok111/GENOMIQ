# Quality assessment

Date: 23 November 2026. The knowledge base was not modified. No clinical decision was approved. The database is not complete, not clinically validated, and not ready to describe as finished.

## Verified

- 12 source files, 12 parser groups, 44 gene records, 176 sections. `LCT` is an alias on one record, not a 45th gene. Checksums are in `11_baseline_report.md`. The machine inventory is `11_verified_inventory.json`.
- The dossiers in `research/dossiers/` still cover those 44 records.
- CPIC, on 23 November 2026: 22 of the genes are in the gene table; 9 have actionable pairs; 64 actionable drug-gene pairs were counted. Those figures are in `01_inventory.md` and were not contradicted by a newer catalog in this pass.
- FDA associations table retrieved the same day, including section 3's statement that a safety or response effect has not been established.
- ACMG 2013 MTHFR recommendations, PMID 23288205, were read. They conflict with the group 7 introduction and the methylfolate bullets. That conflict is recorded, not resolved.
- VKORC1's refusal of a fixed percentage agrees with an empty CPIC recommendation endpoint and the FDA warfarin instruction. The ancestry paragraph was not re-read from the guideline page.
- Interpreter smoke tests: 11 passed. PostgreSQL load fell back to JSON because the driver module was missing. That is an environment limit.
- PharmVar's API answered 401: an API key is required. No allele table was inferred from that failure.
- A ClinPGx guideline request filtered by `source=dpwg` failed because that property does not exist on the endpoint that was called. DPWG text was not retrieved.

## Incomplete

- PharmVar defining variants, functions, and activity values for every star allele.
- DPWG recommendations for the conflict drugs.
- EMA, HCSC, and Swissmedic pages cited in group 5, including mavacamten, escitalopram, and the rosuvastatin 20 mg line.
- The CPIC warfarin guideline page text for the ancestry rules.
- PMID 41618934 and the May 2026 TPMT possible-intermediate note.
- The paper behind the PCSK9 55.6 percent figure.
- A newer ACMG MTHFR document, if one exists.
- ClinVar reclassification of TP53 hotspots and of MTHFR c.665C>T.
- HFE and F2/F5 testing guidelines.
- Per-paper review of the ClinPGx rows in groups 1–3.
- The full automated matrix in `16_matching_test_matrix.md`.
- Report statuses in `17_report_quality_spec.md`. They are specified and not built.

## Unsupported as active recommendations

These statements are still in the product and are not supported strongly enough to act on without a specialist:

- MTHFR L-methylfolate switch and the numeric homocysteine targets, relative to the 2013 guideline that was read.
- MTHFR TT as Pathogenic.
- PCSK9 "consider a dose reduction" from a level 3 row.
- CYP2C19 grouped PPI dose cited to FDA.
- CYP2D6 tamoxifen recurrence cited to FDA, and metoprolol dose reduction cited to FDA.
- SLCO1B1 class-wide statin switch and the atorvastatin FDA citation.
- NAT2 isoniazid 50% and 125% cited to CPIC 2022, until that document is opened.
- F2 contraceptive alert, until a guideline is cited.
- Any percentage TPMT dose that assumes NUDT15 normal when NUDT15 was not tested.

Unsupported does not mean the sentence was deleted. It means it must not be presented as settled.

## Awaiting clinical review

Q-01 through Q-16. All specialist mandatory. All unresolved. Register: `12_clinical_decision_register.md`. Conflicts: `13_source_conflict_register.md`.

## Critical issues that keep the database from being called complete

1. Patient-facing MTHFR text conflicts with a genetics guideline that was read.
2. Several drug sentences cite FDA for an action the retrieved table places in section 3 or contradicts.
3. HLA-B matching covers `*15:02` and not `*57:01` or `*58:01`, while CPIC and FDA disagree on strength for the drugs those alleles affect.
4. TPMT percentages require NUDT15, and NUDT15 is neither tested in the model nor allowed to be assumed normal.
5. Provenance is still a filename and a section, not a versioned statement with a review status.
6. PharmVar, DPWG, and EMA retrievals required before allele and citation edits are still outstanding.

## What this pass did

It checked the baseline, recorded checksums, confirmed the access blocks, left every clinical question open, and wrote the plans for a model, parser, matcher, report, and implementation order. It did not implement a slice.

The first implementation slice is not approved. It cannot start until a specialist answers the queue item that slice depends on, in writing, with the exact sentence to show.
