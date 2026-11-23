# 121. Parser fidelity audit

Accessed 23 November 2026. Read-only inspection of `src/md_parser.py` against the twelve source files. The parser was imported and run in memory. It was not asked to write JSON.

## Header and section behavior

`## ГЕН n:` with an integer `n` opens a gene. A number that contains a dot, which is how all three supplementary headers are written (`ГЕН 1.5`, `ГЕН 1.5`, `ГЕН 4.5`), opens supplement mode and does not create a gene. That part is faithful: the live gene count is 44, and none of those three headers is a `kb_genes` row.

`### n.n title` opens a section after whitespace is stripped. One real section is indented, the SLCO1B1 genotype table, and the parser keeps it. Unnumbered `### Таблица генотипов SYMBOL` lines are recognized only inside supplement mode.

`## Введение` and `## Взаимодействия` close the current gene and capture the following prose. No interaction block in these twelve files contains a table. The interaction object therefore has empty table lists.

## Table classification

A table is pharmacogenomics if any header is `drug`, `drugs`, or `association`, or if two pharmacogenomic hints match and no genotype hint matches. A table is a genotype table if any header is exactly one of: генотип, genotype, аллели, alleles, функциональный эффект, клинический риск, acmg, частота, frequency, фенотип, phenotype, спортивный профиль. Everything else is discarded.

Consequences observed in these files:

| Source shape | Rows | Parser result |
|---|---|---|
| Header contains `Drug` or `Association` | 497 | Stored as pharmacogenomics. Raw data-line count equals parser row count. No row-count drift inside these tables |
| Header is `Генотип` plus phenotype, function, risk, or ACMG | Included in the 291 | Stored as genotype rows |
| Header contains `Фенотип` and is an OMIM variant catalogue (`OMIM #`, `Мутация`, `Фенотип`) | 62 of the 291 | Stored as genotype rows. The genotype column is empty |
| Header is `Вариант`, `rsID`, with `Клинический риск` or `ACMG` | 10 of the 291 | Stored as genotype rows because risk or ACMG is a genotype hint. The genotype column is empty |
| Header is `Препарат`, `Генотип`, `Рекомендация` | Inside the 291 | Stored as genotype rows because `Генотип` is a genotype hint. The drug is only in `row_data` |
| `Параметр` / `Описание` | 336 | Discarded |
| HGVS catalogues (`#`, `HGVS / Локация`, `Тип`, and the shorter HGVS headers) | 260 | Discarded |
| `Классификация` / `Количество` | 70 | Discarded |
| `Вариант` / `Лекарство` / `Эффект` | 55 | Discarded |
| `Препарат` / `Guidance` / `Уровень` | 15 | Discarded |
| `Субстраты` / `Влияние генотипа` | 3 | Discarded |
| `Сочетание` / `Синергетический эффект` | 3 | Discarded. This is the group 7 folate combination table |

No markdown table block was shorter than three lines. No association table lost a data row relative to a separator-aware line count. Cells beyond the header width are truncated. Short rows are padded with empty strings. A pipe inside a cell would split the cell; no such repair exists. HTML line breaks inside a cell stay as text. There is no merged-cell or multi-row-cell representation. A logical row that the author wrote as one pipe line stays one record, including a cell that lists several diplotypes.

## Lists, notes, and encoding

A line whose first non-space characters are `- ` becomes a bullet. Nested dashes are bullets too. A note written as a paragraph stays in section text. A note written only inside a discarded table is lost. Bold markers in bullets and prose are removed by cleanup. Bold markers in table cells survive until the loader copies a column.

Files are opened as UTF-8. Cyrillic phenotype words, `*`, `×` where present, and HLA colons in `*15:02` survive in the rows that are kept. The string `xN` occurs twice in the sources and twice in parsed rows.

## Supplementary headers

| Header | Where the tables went |
|---|---|
| Group 1 `## ГЕН 1.5` | SOD2, CAT, GPX1, and NQO1. NQO1 receives two supplement sections. The header is not a gene |
| Group 2 `## ГЕН 1.5` | IL6, TNF, HLA-DRB1, NLRP3, and CRP, matched by symbol. The header is not a gene |
| Group 7 `## ГЕН 4.5` | AHCY (Y328C table) and CBS (844ins68 table). The header is not a gene |
| Group 3 `## Дополнительные таблицы генотипов (VDR, GC, HFE, MTHFD1, FUT2)` | Not a `## ГЕН` header, so the three-header baseline does not include it. The parser skips that line and leaves the following tables in the gene that is still open, which is FUT2 |

The group 3 block is the structure the parser cannot represent faithfully. The tables are not dropped, and they are not turned into a fifth gene. They are stored on the wrong gene. Live `kb_sections` for FUT2 are only 5.1 through 5.4, and section 5.4 holds the VDR FokI rows, the VDR BsmI rows, the GC rows, the HFE rows, the FUT2 secretor rows, and both MTHFD1 copies.

## Structures the parser cannot represent

- A reference table that does not use the genotype or drug/association header words.
- Two genes’ genotype tables introduced by a heading other than `## ГЕН n.5` and `### Таблица генотипов SYMBOL`.
- One cell that means several diplotypes. The cell is preserved, and it stays one record.
- A footnote tied to a row. Footnotes in prose survive as text. Footnotes that are only the discarded table do not.
- Source line numbers, strand, assembly, and transcript version as fields. They survive only when the author wrote them inside a kept cell.
