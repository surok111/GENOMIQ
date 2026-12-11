# Prioritized roadmap

Date: 23 November 2026. This replaces nothing in `10_implementation_sequence.md`. It puts that sequence under the rule that no clinical slice starts while its queue item is unresolved.

## Now

No product edit. The baseline hashes in `11_baseline_report.md` are the rollback point for the source files. Rollback of a future slice is restoring those files and the clean JSON produced from them. There is nothing new to roll back today.

## After a named queue answer, and only that answer

| Order | Work | Queue | Why this order |
|---|---|---|---|
| 1 | Record the signed sentence in a research decision note | The one question that was signed | No silent resolution |
| 2 | MTHFR introduction, TT label, and methylfolate bullets | Q-01, Q-02 | Patient-facing text is broader than the guideline that was read |
| 3 | Group 5 citation repairs for PPI, escitalopram, mavacamten, tamoxifen, metoprolol, simvastatin, and atorvastatin | Q-08, Q-09, Q-10 | Current sentences attribute FDA to the wrong section |
| 4 | TPMT warning when NUDT15 is absent | Q-06 | Stops an implied normal co-gene without adding NUDT15 |
| 5 | HLA-DRB1 cell split | Q-03 | Stops one match from mixing three evidence classes |
| 6 | Evidence-class label for annotation genes | None, if the label changes no sentence | Makes groups 1–3 explainable |
| 7 | Optional rows: HLA-B `*57:01` and `*58:01`, DPYD source pair, NAT2 hydralazine, APOE antibody names | Q-04, Q-05, Q-13, Q-14, Q-15 | New statements, each in its own change |
| 8 | PCSK9 dose bullet | Q-07 | Removes an unsupported action only if the reviewer says so |
| 9 | F2 alert and ACMG column footnote | Q-16, Q-02 | Code and column, after the words are approved |
| 10 | PharmVar, DPWG, and EMA retrieval into `research/sources/` | Q-11, Q-12, and any citation those pages affect | Retrieval is not an edit of `data/` |

Each of 2–9 is one gene or one conflict family. Group 5 is already one family in `10_implementation_sequence.md` slice 3 because the sentences share one file and one FDA table. It is still not mixed with HLA or MTHFR.

## Acceptance for every change

The slice names its queue id and the approved sentence. Checksums of untouched group files stay equal to `11_baseline_report.md`. The gene's positive and negative fixtures from `16_matching_test_matrix.md` pass. `python run.py build` still yields 12 groups and 44 records unless the slice was forbidden from adding a gene, which all current slices are. The report fixture uses a status from `17_report_quality_spec.md` and does not show an unresolved dose as the action.

## Still not scheduled

A universal evidence score. An NUDT15 gene. A PharmVar overwrite of star alleles. An LLM in the report path. A claim that the suite proves clinical readiness.
