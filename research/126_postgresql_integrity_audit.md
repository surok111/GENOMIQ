# 126. PostgreSQL integrity audit

Accessed 23 November 2026. The live knowledge database was read with `default_transaction_read_only=on`. No insert, update, delete, or migration was run. The connection string is not recorded here.

SQLite `data/genedb/genes.sqlite` is a separate cache of external annotations. It was not treated as the authored knowledge base and was not modified.

## What was verified in the database

| Check | Result |
|---|---|
| `kb_groups` | 12, every row has `source_file` |
| `kb_genes` | 44. No gene name occurs twice. `MCM6 / LCT` is stored as gene name `MCM6` with the full header kept |
| `kb_sections` | 176. Of these, 164 have a numeric code and 12 have code `supp` |
| `kb_genotypes` | 291. Ids run from 1 through 291 with no gaps |
| `kb_pgx` | 497 |
| `kb_recommendations` | 583 |
| Duplicate `(section_id, table_ord, row_ord)` | 0 in genotype rows, 0 in pharmacogenomic rows |
| Orphan genes, sections, genotype rows, or pharmacogenomic rows | 0 |
| `genotype` empty or null | 72 rows: 62 headed `OMIM # / Мутация / Фенотип`, 10 headed `Вариант / rsID` with a risk or ACMG column |
| `**` inside `row_data` | 87 genotype rows |
| `**` inside the extracted `genotype` or `phenotype` column | 0 |
| FUT2 sections | 5.1, 5.2, 5.3, 5.4 only. The misplaced supplement tables are inside 5.4, not under their own titles |

These counts match the clean JSON. The database is a successful load of that file. That does not restore the 742 discarded source rows, and it does not correct the FUT2 attachment.

## Constraints that exist

Primary keys on each table. Foreign keys from gene to group, section to gene, and genotype, pharmacogenomic, and recommendation rows to section, all `ON DELETE CASCADE`. `NOT NULL` on ids, order columns, gene name, header, headers JSON, `row_data`, and recommendation body. `genotype`, `phenotype`, `risk`, `acmg`, section code, section title, and body text may be null.

There is no unique constraint on gene name, section code, genotype text, or the combination of section and row position. The loader happens to insert unique positions because it enumerates lists once. The schema would accept a second copy.

Indexes exist on gene name, genotype text, and the position columns. They are not uniqueness constraints.

`kb_version`, `kb_current`, `kb_audit`, `kb_snapshot_entity`, and `kb_published_record` are a separate ledger. The data load’s script creates them with `CREATE TABLE IF NOT EXISTS` and does not snapshot alleles. This pass did not read patient or review rows from that ledger. Knowledge-row identity is the serial `id`, not a versioned natural key.

## Repeated ingestion, from the loader code

`migrate()` drops `kb_pgx`, `kb_genotypes`, `kb_recommendations`, `kb_sections`, `kb_genes`, and `kb_groups`, and drops the old flat `genes` table, then recreates them and inserts from the clean JSON. A second successful load therefore does not accumulate duplicate knowledge rows. It replaces them.

The same reload:

- Discards the previous serial ids. A snapshot or report that stored `kb_genotypes.id` no longer points at the same physical row. If the JSON is unchanged, a fresh load numbers rows from 1 again in the same order, which is why the current ids are 1 through 291. Any inserted source row shifts later ids.
- Removes knowledge that was only in the database and not in the JSON.
- Does not update `kb_version` with a content hash of the load.
- Writes JSON with `psycopg`’s JSON adapter. The same Python objects produce the same JSON text for this file. There is no second normalization inside the database.

This behavior was read from `src/migrate_to_pg.py`. It was not demonstrated by running the loader. Running it would drop the live tables, which this audit does not do.

## Traceability

A stored row can be walked to a source file through `kb_groups.source_file`, then to a gene by `ord`, then to a section by `ord`, then to a table and row by `table_ord` and `row_ord`. It cannot be walked to a source line number. Supplement rows point at the gene they were attached to, which for the group 3 block is FUT2 rather than the gene named in the table heading.

JSON in `row_data` is the header-to-cell map from the parser. It is not a fixed schema. Two tables in one section can have different keys. That is consistent, and it is also why a column named `Фенотип` on an OMIM table and a column named `Фенотип` on a genotype table share a table in PostgreSQL while meaning different things.
