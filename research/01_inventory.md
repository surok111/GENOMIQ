# Deliverable 1 — inventory of the existing knowledge base

Counted from `data/parsed_knowledge_base_clean.json` on 23 November 2026. The production files were not modified.

## Scale

| Item | Count |
|---|---|
| Authored source files | 12 |
| Parser groups (one per file title) | 12 |
| Thematic groups | 9 (group 9 is four separate files) |
| Gene records | 44 |
| Additional symbol on a shared record | 1 (`LCT` is the alias on `MCM6 / LCT`) |
| Parsed sections | 176 |
| Genes assessed in this research pass | 44 |
| Genes left unassessed | 0 |

"Assessed" means the local sections, genotype tables, and drug text were read, and the gene was checked against the CPIC gene, pair, and guideline catalogs and against the FDA associations table. It does not mean every embedded ClinPGx paper was re-read. See `LEDGER.md`.

## Where the knowledge lives

The authored sources are `data/group1_detox.txt` through `data/group9_VKORC1.txt`. `src/md_parser.py` turns those files into `data/parsed_knowledge_base.json`. `src/cleanup.py` writes `data/parsed_knowledge_base_clean.json`. Reports and the PostgreSQL load read the clean file. Provenance inside that file is the group file name, the gene header, and the section code. There is no per-statement source, version, or review field. Details are in `02_provenance.md`.

## Group and gene list

| File | Parser group | Genes | Sections |
|---|---|---|---|
| `group1_detox.txt` | Детоксикация и антиоксидантная защита | SOD2, CAT, GPX1, NQO1 | 5, 5, 5, 6 |
| `group2_immune.txt` | Иммунная система и воспаление | IL6, TNF, HLA-DRB1, NLRP3, CRP | 5 each |
| `group3_vitamins.txt` | Метаболизм витаминов и микроэлементов | MTHFD1, VDR, GC, HFE, FUT2 | 4 each |
| `group4_lipids.txt` | Липидный обмен и сердечно-сосудистый риск | APOE, F2, F5, LPL, PCSK9 | 4, 5, 5, 6, 6 |
| `group5_pharmaco.txt` | Фармакогенетика и метаболизм лекарств | CYP2C9, CYP2C19, CYP2D6, CYP1A2, SLCO1B1 | 3 each |
| `group6_nutrigen.txt` | Нутригенетика и спорт | ACTN3, MCM6 / LCT, COMT, FTO, PPARG | 3 each |
| `group7_folate.txt` | Метаболизм фолатов и метиониновый цикл | MTHFR, MTR, MTRR, AHCY, CBS | 3, 3, 2, 3, 3 |
| `group8_onco.txt` | Онкогенетика и метаболизм канцерогенов | CYP1A1, NAT2, GSTP1, GSTM1, GSTT1, TP53 | 4, 3, 4, 4, 4, 5 |
| `group9_DPYD.txt` | DPYD | DPYD | 4 |
| `group9_HLA-B.txt` | HLA-B | HLA-B | 4 |
| `group9_TPMT.txt` | TPMT | TPMT | 4 |
| `group9_VKORC1.txt` | VKORC1 | VKORC1 | 4 |

NQO1 has six sections because the genotype supplement is stored twice. MTRR has no separate recommendation section in the parsed record. CYP1A1, GSTP1, GSTM1, GSTT1, and TP53 have an empty pharmacogenetics section.

## CPIC membership of the same 44 records

Present in the CPIC gene table retrieved 23 November 2026 (22): SOD2, NQO1, TNF, HLA-DRB1, VDR, APOE, F5, COMT, MTHFR, MTRR, GSTP1, GSTM1, TP53, CYP2C9, CYP2C19, CYP2D6, SLCO1B1, NAT2, DPYD, HLA-B, TPMT, VKORC1.

Absent from that gene table (22): CAT, GPX1, IL6, NLRP3, CRP, MTHFD1, GC, HFE, FUT2, F2, LPL, PCSK9, CYP1A2, ACTN3, MCM6, LCT, FTO, PPARG, MTR, AHCY, CBS, CYP1A1, GSTT1.

Genes with at least one CPIC pair marked `usedforrecommendation` (9): CYP2C9, CYP2C19, CYP2D6, SLCO1B1, NAT2, DPYD, HLA-B, TPMT, VKORC1.

The other 13 genes that merely appear in the CPIC gene table do not have an actionable pair in the extract. Being in the gene table is not a guideline.

## Section pattern

Most genes use four kinds of section: general information, variants or genotypes, pharmacogenetics, and recommendations. Group 5 compresses this into fewer sections and puts drug instructions in prose tables. Group 9 uses explicit genotype, phenotype, risk, recommendation, and ACMG columns. The ACMG column is a local label. For the genes checked against an ACMG document, it is not an ACMG variant classification.

## Dossiers

`dossiers/` contains 44 files, from `ACTN3.md` through `VKORC1.md`. `MCM6 / LCT` is `dossiers/MCM6_LCT.md`.
