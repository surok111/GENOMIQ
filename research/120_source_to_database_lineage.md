# 120. Source-to-database lineage

Accessed 23 November 2026. Read-only. This traces the ingestion path that exists today. It does not redesign it. Point 5 (documents 100–109) describes the future model. Point 4 describes evidence classes. Documents 110–119, which would be a knowledge-expansion audit, are not in this repository.

## Baseline, and the counts this pass actually measured

The established baseline is unchanged: 12 source files, 163 numbered sections at column 0, 47 `## ГЕН` headers, 44 gene records, 3 supplementary `## ГЕН` headers, 203 phenotype-class records, 567 literature-association rows.

A fresh in-memory parse of the twelve files, the stored `data/parsed_knowledge_base.json`, the stored `data/parsed_knowledge_base_clean.json`, and the live PostgreSQL knowledge tables agree with each other on the parser’s own objects:

| Object | Source | Parser and both JSON files | PostgreSQL, read on 23 November 2026 |
|---|---|---|---|
| Files / groups | 12 | 12 | `kb_groups` 12 |
| Gene records | 44 | 44 | `kb_genes` 44 |
| Numbered sections | 163 at column 0 | 164 | 164 codes that start with a digit |
| Sections including supplements | — | 176 | `kb_sections` 176 |
| Supplement sections | 3 supplementary headers | 12 attached tables | `code = supp` is 12 |
| Genotype-classified rows | — | 291 | `kb_genotypes` 291 |
| Pharmacogenomic rows | — | 497 | `kb_pgx` 497 |
| Bullets | — | 583 | `kb_recommendations` 583 |

The parser total of 176 is the old section figure. It is 164 numbered headers plus 12 attached supplement tables. It is not a second set of genes, and it does not replace 163. The one numbered header the column-0 count misses is an indented line in `data/group5_pharmaco.txt`: `### 5.3 Таблица генотипов SLCO1B1 (rs4149056)`. The parser strips leading spaces and keeps that section. The baseline of 163 counts headers that begin at column 0.

The 203 and the 567 are research inventories, not parser row types. Documents 122 and 123 reconcile them. A matching parser count is not evidence that every source sentence survived.

## Path

| Stage | Input | Output | What changes | Reversible from the output alone? |
|---|---|---|---|---|
| 1. Source | `data/group*.txt`, UTF-8 markdown | The file | None | The file is the original |
| 2. Parser | Those files. `src/md_parser.py` `parse_file` | In-memory groups, then `data/parsed_knowledge_base.json` | Header heuristic assigns each table to genotype, pharmacogenomics, or discard. Supplement blocks are reattached or left in the previous gene | No. Discarded tables and dropped prose are gone |
| 3. Cleanup | Raw JSON. `src/cleanup.py` | `data/parsed_knowledge_base_clean.json` | Strips `**` and trailing `---` from intro, section text, and bullets. Removes a leading “Введение:” line. Does not strip table cells | Table cells still have `**`. Prose emphasis does not |
| 4. Load | Clean JSON. `src/migrate_to_pg.py` | PostgreSQL | Drops and recreates the six knowledge tables, then inserts. Copies selected cells into `genotype`, `phenotype`, `risk`, `acmg`. Full row stays in `row_data`. Bullets become recommendations | The markdown cannot be rebuilt. A reload assigns new serial ids |
| 5. Report | PostgreSQL when `KNOWLEDGE_DATABASE_URL` is set, otherwise the clean JSON. `src/interpreter.py`, `src/html_report.py` | An interpretation and an HTML page | Matching, polarity stripping, and recommendation selection run in Python. They do not write the knowledge tables | No |

No stage records the source line number. The stable link back to a file is `kb_groups.source_file` plus gene order plus section order plus table order plus row order. Those orders follow the parser, not the original heading numbers, once a supplement table has been moved.

## Fields added or removed

Added by the parser: `kind`, group title, gene number as an integer, section code, and the four buckets `tables`, `pharmacogenomics`, `bullets`, and `text`.

Removed before JSON:

- Every table whose headers match neither the genotype hints nor the pharmacogenomic hints. This pass counted 742 such data rows. They include parameter cards, HGVS catalogues, ClinVar class counts, Russian drug tables, the three-row folate combination table, and the three-row CYP2D6 substrate table.
- Prose in a `## ГЕН n.5` block that is not a pipe row. Only pipe rows are attached.
- The heading line `## Дополнительные таблицы генотипов (VDR, GC, HFE, MTHFD1, FUT2)` in group 3. The tables under it stay in the file, and the parser places them on FUT2.
- A line that is exactly `## Дополнительные…` or `## ГЕН 1.6`. No `## ГЕН 1.6` heading exists. The group 3 heading is the line this rule skips.

Removed or flattened at load:

- Section text keeps prose only. Bullets leave the section body and become `kb_recommendations`.
- `genotype` is the first cell whose header contains `генотип`, `genotype`, or `аллели`. Seventy-two genotype rows have that column empty. Sixty-two are OMIM catalogues headed `OMIM #`, `Мутация`, `Фенотип`. Ten are variant tables headed `Вариант`, `rsID`, plus `Клинический риск` or `ACMG`, which is enough for the parser to call them genotype tables. Their text remains in `row_data`.
- Bold markers are removed from the four extracted columns and kept inside `row_data`. Live count: 87 genotype rows still contain `**` in `row_data`, and 0 contain `**` in `genotype` or `phenotype`.

## Error handling

The parser does not raise on a short table, an extra cell, or an unrecognized header. A table shorter than three lines becomes nothing. Extra cells are cut to the header width. Missing cells become empty strings. An unrecognized table is omitted with no log line once `parse_directory` has printed the file name.

The loader runs one transaction. A failed load rolls back. A successful load commits a full replacement. There is no row-level rejection and no quarantine table.

## What disappears between stages

The largest disappearance is the 742 unrecognized table rows, between the file and the JSON. The largest meaning change that still stores the text is the group 3 supplement landing on FUT2, between the file and the JSON. Cleanup then changes emphasis in prose and not in table cells. The loader changes serial identity and splits a row into typed columns plus JSON. The report can show one diplotype from a cell that contains several, and can attach a recommendation the source stored on a different row.

The fresh parse and the stored raw JSON have the same section, row, and bullet fingerprint. The files on disk are the output of this parser. They are not a stale intermediate.
