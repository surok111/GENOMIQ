# 129. Integrity test catalogue

Accessed 23 November 2026. Proposed checks only. No test was added to the production tree.

Severity `block` means a future publication of a knowledge version should stop. `review` means a person looks before publication. `info` means the original file may still be stored and the structured layer must not treat the row as ready. These severities follow the same publication boundary as document 107. They do not delete source files.

| Id | Purpose | Input | Expected result | Failure | Severity |
|---|---|---|---|---|---|
| T01 | Source files present | `data/group*.txt` | 12 files | Any other count | block |
| T02 | Column-0 numbered sections | Those files | 163 headers matching `^###\s+\d+\.\d+` | A different count, unless the release notes name the new header | block |
| T03 | Indented numbered section | `group5_pharmaco.txt` | The SLCO1B1 `### 5.3` line is present and the parser emits it | Parser section count for that file is 14, or the line is gone | block |
| T04 | Gene headers | `^##\s+ГЕН` | 47 headers, 44 integer genes, 3 dotted supplement headers | A dotted header becomes a gene, or an integer gene disappears | block |
| T05 | Parser row totals | In-memory parse, no write | 291 genotype rows, 497 pharmacogenomic rows, 583 bullets, 12 supplement sections | Any difference from the stored JSON fingerprint | block |
| T06 | Stored JSON matches fresh parse | Raw JSON versus T05 fingerprint | Equal | Drift | block |
| T07 | Database matches JSON | Read-only counts | Groups 12, genes 44, sections 176, genotypes 291, pgx 497, recommendations 583 | Any difference | block |
| T08 | English association rows | Source tables with `Drug` or `Association` | 497 data rows, all present in `kb_pgx` with the same cell map | A missing or altered cell | block |
| T09 | Russian drug tables | Headers `Вариант/Лекарство/Эффект` and `Препарат/Guidance/Уровень` | 55 and 15 source rows. They are absent from JSON until a parser change is explicit | They appear as pharmacogenomic rows without a reviewed parser change, or the source rows disappear | review |
| T10 | Discarded reference tables | Parameter, HGVS, and class-count headers | 336 + 260 + 70 source rows still in the files. Absence from JSON is expected for this parser and must stay visible in the release note | The source tables vanish from the files | review |
| T11 | Folate combination table | Group 7 `Сочетание` table | 3 source rows. Absence from JSON is a known loss | A report states those combinations as stored rules | block |
| T12 | Exact text of kept cells | Source pipe line versus `row_data` | Cell strings match after only the documented bold handling at column extraction | A genotype or phenotype cell differs | block |
| T13 | NQO1 duplicate | Two supplement tables | Both remain, distinguished by section order. They are not auto-merged | One copy deleted by a loader | review |
| T14 | MTHFD1 copies | Section 1.2 and the two supplement copies | Section 1.2 stays on MTHFD1. The two copies are detected as the same cell map | The duplicate is silently collapsed, or section 1.2 gains a GG row the file does not have | block |
| T15 | Group 3 gene link | Supplement headings versus `gene_name` | VDR, GC, HFE, and MTHFD1 supplement rows are reported as mis-linked while they sit on FUT2 | A publication proceeds while those rows’ gene id is FUT2 | block |
| T16 | Orphans | Read-only foreign-key counts | 0 orphans | Any orphan | block |
| T17 | Empty genotype column | `kb_genotypes` | 72 rows: 62 OMIM catalogues and 10 `Вариант` / `rsID` tables. None of them has a `Генотип` header | A row whose source header is `Генотип` loads with a null genotype | block |
| T18 | `xN`, `*6A`, `*7B`, Y328C title, `0.75` bullet | Source versus JSON | `xN`, `*6A`, and `*7B` remain in rows. Y328C remains in the AHCY title. `0.75` remains in the DPYD bullet and not in the activity cell | Any of these strings is normalized away | block |
| T19 | Multi-diplotype cell | CYP2C9, CYP2C19, CYP2D6, NAT2 cells | One source cell, one stored row, commas intact | The loader splits or drops a diplotype | block |
| T20 | Identifier stability | Two fingerprints of a load | Serial ids are not asserted equal across loads. A natural key `(source_file, gene ord, section ord, table ord, row ord)` is stable for unchanged JSON | A consumer requires serial id stability | review |
| T21 | Idempotent content | Read-only. Do not run the destructive loader in the test | Schema script still drops the six tables before insert. Document that a second load replaces content and resets ids | A load is described as incremental while the script drops tables | block |
| T22 | Report omission | Renderer against a fixture row | The card’s phenotype equals the selected cell. Association text longer than 300 characters is flagged as truncated. The hardcoded “no specific recommendation” sentence is flagged when the source has no such sentence | A card shows another gene’s phenotype, or invents a recommendation | block |
| T23 | Report cap | A gene with more than 50 association rows | The report records that matches were capped | The cap is silent | review |
| T24 | FUT2 letter-pair fixture | Patient genotype `CC` on FUT2 | The test expects a conflict while VDR `CC (FF)` remains on FUT2. It must not accept a vitamin-D phenotype as a FUT2 result | The report returns the VDR phenotype without a conflict flag | block |

T15 and T24 are publication blockers for any report that matches genotypes. T08 is a publication blocker for any product that claims all 567 association rows are in the database. The 203 phenotype-class inventory is checked by T12 and T19 against source cells, not by requiring `kb_genotypes` to contain 203 rows.
