# 123. Literature-row reconciliation

Accessed 23 November 2026. The established count of 567 literature-association rows is not changed. Clinical meaning was not reclassified. Previous passes located the set and did not extract each paper. This pass asks whether those rows can be found, unchanged, in the pipeline.

## Independent count

A table whose header contains `Drug`, `Drugs`, or `Association` has 497 data rows in the twelve source files. The parser stores 497 pharmacogenomic rows. The clean JSON has 497. PostgreSQL `kb_pgx` has 497. Inside this class, raw data lines and parsed rows match table by table. Separators are not stored as rows. No association row is duplicated by the parser. No association row is dropped.

Those 497 rows keep the original header list and the original cell map in `row_data`. Gene assignment follows the gene block that contained the table. Group 2 holds 299 of them, group 1 holds 88, group 3 holds 78, and the four group 9 files hold 13, 4, 7, and 8. Groups 4, 5, 6, 7, and 8 have zero tables with those English headers.

## The 70-row difference

Two other header shapes are drug-association tables and are classified as unrecognized:

| Header | Data rows | Pipeline |
|---|---|---|
| `Вариант`, `Лекарство`, `Эффект`, `Уровень` | 55 | Discarded before JSON |
| `Препарат`, `Guidance`, `Уровень` | 15 | Discarded before JSON |

497 + 55 + 15 = 567.

This is a header reconciliation, not a row-by-row proof that an earlier author counted these 70 lines. It is the only partition of the source tables that adds to 567 without counting separators, parameter cards, or HGVS catalogues. The 567 can therefore be located. They cannot all be reconciled to stored rows. Seventy of them are absent from JSON and from PostgreSQL. The 497 that use the English headers are stored with their association wording, p-value text, phenotype-endpoint text, and citation text still in the cell map.

Duplicate handling for the 497 is “keep every row.” Identical association text in two sections would be two rows. No such parser-created duplicate was required to explain the count: the source count and the stored count are the same.

## What this does not do

Effect size, confidence interval, sample size, and population were not read out of the 497 cells. Papers were not opened. A stored association sentence is not a verified claim. Document 73 already set that boundary.

Gene mapping for the 497 follows the surrounding `## ГЕН` block. The group 3 mis-attachment described in document 121 affects genotype supplements. It is not what removes these 70 drug rows. Those 70 are removed because their headers are Russian or use the word Guidance.

Variant and genotype text inside an association cell is preserved as text when the row is one of the 497. It is not parsed into an allele id. Allele order inside the cell is unchanged.

## Rows that are related and were not added into the 567

The genotype-classified recommendation tables (`Препарат`, `Генотип`, `Рекомендация`) are stored, under `kb_genotypes`, because the header contains `Генотип`. They are not part of the 497 and they are not part of the 70. Counting them again would invent a third total. They remain drug-recommendation rows with a genotype cell, which is how document 54 treated them.
