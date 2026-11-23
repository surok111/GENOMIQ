# GenomIQ pharmacogenomic knowledge enrichment — research record

Accessed 23 November 2026. This directory is research documentation. It is not a knowledge base, not a clinical guideline, and not an approved edit to GenomIQ.

Nothing in this directory was written into `data/`, `src/`, `reports/`, or the generated JSON artifacts. No recommendation in the live knowledge base was changed.

## What was assessed

Every gene record in `data/parsed_knowledge_base_clean.json` was inventoried and compared with:

- the CPIC PostgREST API at `https://api.cpicpgx.org/v1/`, retrieved 23 November 2026
- the FDA Table of Pharmacogenetic Associations, retrieved the same day from `https://www.fda.gov/medical-devices/precision-medicine/table-pharmacogenetic-associations`
- the ACMG 2013 MTHFR practice guideline, for the folate group
- the existing local review note `docs/CYP1A2_RS762551_PHENOTYPE_REVIEW.md`

Raw responses used for the comparison are in `sources/`. Gene dossiers are in `dossiers/`. One dossier exists for each of the 44 gene records.

## What was not retrieved

These gaps are recorded on purpose. They are not negative clinical findings.

- PharmVar's current allele API. It requires an API key. The legacy CYP2D6 page that was opened is an archived nomenclature page and was not used as the current allele catalog.
- DPWG guideline text, gene by gene.
- EMA product-information pages, gene by gene.
- A new ClinPGx download of every annotation. Groups 1–3 already embed large ClinPGx-style tables. Those rows were counted and classified as curated associations. Each paper was not re-read.
- ClinGen, ClinVar reclassification, gnomAD frequencies, and current ACMG documents for HFE, F2, and F5.
- The CPIC warfarin recommendation table. The guideline record exists. The recommendation endpoint returned no rows.

## How to read a claim

A statement in a dossier is a verified finding only when it names the source retrieved on 23 November 2026. A proposed addition is a hypothesis for later human review. It is not authorized for implementation.

## Files

| Path | Deliverable |
|---|---|
| `01_inventory.md` | Complete inventory |
| `dossiers/` | One dossier per gene |
| `07_group_assessments.md` | Group-level assessment |
| `03_gap_analysis.md` | Consolidated gap analysis |
| `04_roadmap.md` | Prioritized roadmap |
| `05_data_model.md` | Proposed model, not implemented |
| `06_summary.md` | Final research summary |
| `02_provenance.md` | How GenomIQ stores sources today |
| `08_remediation_plan.md` | Evidence-linked remediation items |
| `09_clinical_review_queue.md` | Decisions that need a specialist |
| `10_implementation_sequence.md` | Reviewable slices and acceptance criteria |
| `11_baseline_report.md` | Verified counts and source checksums |
| `11_verified_inventory.json` | Machine-readable inventory |
| `12_clinical_decision_register.md` | Q-01 through Q-16, all unresolved |
| `13_source_conflict_register.md` | Conflicts that were not merged |
| `14_data_model_completion.md` | Model proposal, not implemented |
| `15_parser_normalization_plan.md` | Parser limits and future rules |
| `16_matching_test_matrix.md` | Tests specified, not coded |
| `17_report_quality_spec.md` | Report rules, not applied |
| `18_prioritized_roadmap.md` | What may be built only after a signed decision |
| `19_quality_assessment.md` | What is verified, incomplete, or blocked |
| `LEDGER.md` | What this pass did and did not finish |
