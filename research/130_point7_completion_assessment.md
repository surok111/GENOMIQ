# 130. Point 7 completion assessment

Accessed 23 November 2026. This is the ingestion-fidelity audit. It does not implement a repair.

The established baseline is unchanged: 12 source files, 163 column-0 numbered sections, 47 `## ГЕН` headers, 44 genes, 3 supplementary `## ГЕН` headers, 203 phenotype-class records, 567 literature-association rows. The parser’s own totals are a different measurement and are explained below. They do not replace the baseline.

## Pipeline

Source markdown goes through `src/md_parser.py`, then `src/cleanup.py`, then `src/migrate_to_pg.py`, then `src/interpreter.py` and `src/html_report.py`. A fresh parse matches the stored raw JSON. The clean JSON has the same row counts. A read-only session against PostgreSQL returned 12 groups, 44 genes, 176 sections, 291 genotype rows, 497 pharmacogenomic rows, and 583 recommendations. Those are the parser’s objects sitting in the database. Zero orphan rows were found. Foreign keys and primary keys are present. There is no unique business key and no source line number.

The figure 176 is 164 parser sections with numeric codes plus 12 supplement attachments. The extra numeric section beyond 163 is the indented SLCO1B1 `### 5.3` header, which the parser keeps.

## Reconciliation

Phenotype records: the 203 remain document 57’s split inventory. The pipeline stores unsplit cells. One hundred sixty-eight document 54 line locators are table rows, and 15 are prose. Kept cells still contain the unresolved and contradictory wording, including multi-diplotype cells, `xN`, NAT2 legacy names, SLCO1B1 521 genotypes, APOE isoforms, and the TP53 protein labels. NQO1’s two supplement tables are both on NQO1. MTHFD1 section 1.2 is on MTHFD1 and still has no GG row.

Literature rows: tables headed `Drug` or `Association` have 497 data rows, and all 497 are stored with their cell text. Tables headed `Вариант / Лекарство / Эффект` (55) and `Препарат / Guidance / Уровень` (15) are the remaining 70. They are discarded. 497 + 70 = 567. The 567 are located. Seventy of them are not in the database. Papers were not re-read, and meanings were not reclassified.

Supplementary headers: the three `## ГЕН n.5` blocks are not genes. Their tables attach by symbol, including two NQO1 copies and the AHCY and CBS tables. A fourth heading in group 3, which is not one of those three, leaves the VDR, GC, HFE, and MTHFD1 supplement tables on FUT2.

## Losses and transformations

Unrecognized tables account for 742 discarded data rows, including HGVS catalogues, parameter cards, and the three-row folate combination table. The string `521T>C` is in a discarded parameter row. Bold emphasis is removed from prose and from extracted columns, and kept inside `row_data`. The report truncates association text at 300 characters, drops association rows by a `Sig` filter, shows at most 50 matches, sorts two-letter genotypes, and can replace a multi-diplotype cell with one star. If no bullet passes the recommendation filter, the report adds the sentence `Специфических рекомендаций нет`, which the source does not contain.

## Database and reports

Reload behavior was read from the loader and not executed. A second load drops the six knowledge tables and inserts them again. Content duplicates are not accumulated. Serial ids are reset. Database-only edits would be lost. Archived files in `reports/` were not compared to the current rows.

The report can display a VDR, GC, HFE, or MTHFD1 supplement phenotype under FUT2, because that is where the rows now sit. That is the critical fidelity failure.

## Reproducibility and checks

Current source, current parser, stored JSON, and live row counts agree. Nothing records a parser version or a source hash. Document 129 lists 24 checks. The publication blockers are: the FUT2 mis-link, a report that treats a FUT2 letter pair as the attached foreign phenotype, loss of the folate combination table if a report presents it as stored, a genotype cell whose text no longer matches the source, and any claim that all 567 association rows are in PostgreSQL.

## Production

No production code, parser, source file, JSON, PostgreSQL row, SQLite file, or report template was modified. The audit wrote only `research/120` through `research/130`.
