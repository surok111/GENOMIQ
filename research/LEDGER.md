# Research ledger

Pass date: 23 November 2026. Status: inventory complete. External assessment complete for the sources named below. Not a completed literature review of every annotation row.

## Done

- Counted 12 parser groups, 44 gene records, and 176 sections from the clean knowledge-base JSON.
- Read the parser, cleanup, catalog, and the published pipeline limitation that version snapshots do not rewrite live clinical tables.
- Downloaded CPIC genes, guidelines, drugs, panel pairs, and recommendation views into `sources/`.
- Saved the FDA Table of Pharmacogenetic Associations as `sources/fda_pgx_associations_2026-11-23.md`.
- Read the ACMG 2013 MTHFR practice guideline sufficiently to quote its recommendation box.
- Opened the legacy CYP2D6 nomenclature page and rejected it as a current PharmVar catalog.
- Wrote 44 dossiers and the group, gap, roadmap, model, and summary documents.
- Did not modify `src/`, `data/group*.txt`, generated JSON, reports, or git history.

## CPIC access notes

- Warfarin guideline id 100425, version 73, URL `https://www.clinpgx.org/guideline/PA166251465`, returned zero recommendation rows. Recorded as an empty endpoint, not as a withdrawn guideline.
- Tricyclic-antidepressant recommendations stopped at the 500-row page. That guideline is incomplete in `sources/cpic_recommendations_unique.json`.
- Pair counts and the 64 actionable pairs are from `sources/cpic_pairs_panel.json`.

## Not done, and therefore not a negative finding

- PharmVar allele API. A key is required. No allele counts were taken from secondary descriptions of that API.
- DPWG texts.
- EMA product information, except where a local file cites it. Those citations were not re-opened.
- ClinVar for TP53 hotspots.
- A current hemochromatosis guideline for HFE.
- A current thrombophilia testing guideline for F2 and F5.
- gnomAD or another frequency source.
- Re-reading each PMID in groups 1–3.
- Re-reading PMID 41618934 and the DPYD activity-value note.
- Re-reading warfarin equation pages for ancestry rules.

## Gene status

All 44 records are assessed. None remain unassessed against the local structure, CPIC membership, and the FDA table.

Genes whose prescribing text still needs a human decision before a change: the 17 named in `06_summary.md`.

## Next pass, only if requested

1. Specialist review of the MTHFR conflict.
2. DPWG retrieval for the 16 conflict rows.
3. PharmVar import after a key is available, starting with CYP2D6.
4. No implementation until that review is explicit.
