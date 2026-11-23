# Provenance in the current GenomIQ knowledge base

Inspected 23 November 2026. No schema was changed.

## Authoritative clinical text

The text a report can quote starts in `data/group*.txt`. Those files are hand-authored. They mix four evidence classes in the same sections:

- formal guideline statements, sometimes named as CPIC
- regulatory statements, sometimes named as FDA, EMA, or HCSC
- ClinPGx or PharmGKB annotation rows, often with an annotation id, a PMID, a p-value, and a level
- local synthesis, including recommendation bullets and ACMG words that do not point to a classification record

The parser does not score these classes. It keeps tables, bullets, and text.

## Parse path

`src/md_parser.py` recognizes a group title, a `## ГЕН` header, `###` sections, and supplement genotype tables. A table with a drug or association header becomes `pharmacogenomics`. A table with a genotype, phenotype, or ACMG header becomes a genotype table. Other tables are dropped. That is why some parameter tables survive only when the same facts are repeated as bullets.

`src/cleanup.py` strips Markdown bold and horizontal rules and writes `data/parsed_knowledge_base_clean.json`. It does not add a source.

The clean JSON object for a group has `group`, `file`, `intro`, `genes`, and `interactions`. A gene has `num`, `header`, `intro`, and `sections`. A section has `code`, `title`, `tables`, `pharmacogenomics`, `bullets`, and `text`. A table row is a dictionary of cell text. There is no `source_url`, `retrieved_on`, `guideline_version`, `evidence_class`, or `review_status`.

## Later stores

`src/migrate_to_pg.py` loads the clean JSON into the live clinical tables. Versioned publication, as described in `docs/DATA_PIPELINE_KNOWN_LIMITATIONS.md`, writes snapshot and audit rows. It does not rewrite those live clinical tables. A report that does not ask for a version still reads the live tables.

`src/cpic_ingest/` can retrieve CPIC guidelines and recommendations into its own records. That ingest is not what the Markdown knowledge base uses. The group 5 and group 9 files are independent authored summaries. They can drift from the ingest.

`src/interpreter.py` matches a patient genotype to a row. `KNOWN_VARIANTS` is a matching aid. It is not a sourced allele catalog.

## What this means for enrichment

A new clinical sentence needs a place to store its source, or it will look identical to an unsourced bullet. The model in `05_data_model.md` is a proposal for that place. It was not built.

The research extracts in `research/sources/` are frozen copies for this review. They are not connected to report generation.
