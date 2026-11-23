# 100. Current knowledge-structure audit

Accessed 23 November 2026. Read-only. This is the representation audit. Evidence classes stay in documents 73–80. Dependency status stays in document 81. WES/WGS workflow stays in documents 89–91. Those findings are used, not repeated.

## Recount

| Object | Established baseline | This recount |
|---|---|---|
| Source files `data/group*.txt` | 12 | 12 |
| Parser groups | 12, one per file | 12. The parser group is the file |
| Numbered `###` sections | 163 | 163. The older 176 figure is not restored |
| `## ГЕН` headers | 44 gene records | 47 headers. Three are supplement blocks (`ГЕН 1.5` twice, `ГЕН 4.5` once), not extra genes |
| Phenotype-class records | 203 | Not re-listed. Document 57 remains the list |
| Literature-association rows | 567 | Not re-extracted |

## What is stored today

Authored text is `data/group1_detox.txt` through `data/group9_VKORC1.txt`. `src/md_parser.py` turns markdown tables into JSON. A table whose header contains drug or association becomes pharmacogenomics. A table whose header contains genotype, phenotype, or function becomes a genotype table. Anything else is other. `src/migrate_to_pg.py` loads that JSON into PostgreSQL.

| Table | What a row actually is |
|---|---|
| `kb_groups` | One source file, plus intro text and an interactions JSON blob |
| `kb_genes` | A header string and intro text. The name is display text, not an HGNC id |
| `kb_sections` | A code, a title, and the leftover body as text |
| `kb_genotypes` | One table row. `genotype`, `phenotype`, `risk`, and `acmg` are text columns. The full cell map is `row_data` JSON |
| `kb_pgx` | One literature or drug row as JSON. No typed allele, outcome, or statistic |
| `kb_recommendations` | A free-text block |

A second SQLite database, `data/genedb/genes.sqlite`, holds external pulls: genes, OMIM, ClinVar, ClinPGx annotations, and labels. Those rows are not the authored knowledge base. CPIC and ClinVar staging tables, a review queue, and `kb_version` exist as separate ledgers. They do not version an allele or a rule.

## Structured, embedded, inferred, lost

Explicitly structured: file, gene header, section, and table row. Column names are whatever the markdown header said.

Embedded in free text: activity values, partner genes, “if NUDT15 is normal,” ancestry conditions, three-month tolerance, assay limits, and most biological explanations. Bullets that assign a phenotype, such as the CYP2C9 poor-metabolizer sentence, are not genotype rows.

Reconstructed by the parser: the split between a genotype table and a pharmacogenomics table. That split is a header heuristic. It is not a statement in the source.

Inferred by application code: `src/interpreter.py` matches a genotype string to stored text. It does not parse stars, phase, or copy number. A match is string equality against authored text.

Lost or flattened during normalization:

- Several diplotypes in one cell stay one string. `*2/*2` cannot be separated from `*2/*3` without splitting the text.
- The function column survives only inside `row_data`. It is not a function entity.
- Recommendation text inside a genotype row is not a `kb_recommendations` row.
- Strand, transcript version, and genome build are not columns.
- Duplicate NQO1 and MTHFD1 tables become duplicate rows with no link that says they are copies.
- `interactions` JSON on the group is not a relationship table.

Duplicated: the same genotype story appears as a bullet, a table row, and sometimes a recommendation. NQO1 and MTHFD1 tables are copied. External ClinPGx text can also appear inside the markdown.

## What this representation can and cannot do

It can display the authored page and find a row whose genotype cell contains a given string.

It cannot, as stored, name a variant apart from an allele, an allele apart from a diplotype, a phenotype apart from a warning in the same cell, or a rule apart from a paragraph. Multi-gene conditions, laboratory scope, and provenance are research documents. They are not rows the interpreter walks.

No production file was edited.
