# 124. Duplicate and identity audit

Accessed 23 November 2026. Records were not merged. Similar text is not treated as one record.

## Exact duplicates

| Case | Kind | Where it is now |
|---|---|---|
| NQO1 supplement table, two copies | Repeated display tables on the correct gene. Function wording is not identical: one TT cell says the activity is fully absent, the other says it is absent. They are not one exact row signature | Two `code = supp` sections on NQO1. PostgreSQL has both |
| MTHFD1 `GG / AG / AA` table, two copies | Exact repeated display. The AG row’s full cell map occurs twice | Both copies are on FUT2 section 5.4, not on MTHFD1 |
| MTHFD1 section 1.2 `AG` and `AA` | Related, not a duplicate of the supplement. It omits GG and uses different risk wording | Stays on MTHFD1 |
| Association rows | Source duplicates, if any, are kept as separate rows. The parser does not add a second copy of a single source line | `kb_pgx` positions are unique per section, table, and row |

No `(section_id, table_ord, row_ord)` pair is repeated in `kb_genotypes` or `kb_pgx`. Parser position is unique. Biological identity is not.

## Same genotype, different records

Letter-pair genotypes are reused across genes by design. `CC`, `CT`, and `TT` are different claims on SOD2, CAT, VDR, CRP, and others. They must not be merged.

After the group 3 supplement is stored on FUT2, those letter pairs from VDR, and the MTHFD1 `GG` / `AG` / `AA` pairs, sit on FUT2 beside FUT2’s own `CC (Se/Se)` rows. They are independent claims that the pipeline has given one gene identity. That is a conflicting gene link, not a reason to delete either row.

APOE `E2/E3` remains an isoform name on APOE. The sentence that calls the C allele of rs7412 an E2 allele remains prose. The pipeline does not unify them, and it should not.

`MCM6 / LCT` is one `kb_genes` row. The stored gene name is `MCM6`. `LCT` is not a second gene and not an orphan. The header text still contains both symbols.

## Identifiers

| Identifier | Behavior |
|---|---|
| PostgreSQL `id` | Surrogate. `kb_genotypes.id` currently runs from 1 to 291 with no gaps. It is not a biological id |
| `gene_name` | First symbol from the header. Not unique in the schema. In this load each symbol occurs once |
| `gene_num` | Integer taken from `## ГЕН n`. Supplementary numbers are not stored |
| Section `code` | The authored `n.n`, or `supp`. NQO1 has two sections with code `supp` |
| Source file | Stored on the group. All 12 groups have a file name. No row stores a line number |
| HGVS, rs, PharmVar, HLA | Not columns. They survive inside kept cells and inside discarded tables they do not survive at all |

## Repeated references

PMID and PMCID strings in kept prose and in the 497 association rows are repeated where the author repeated them. The pipeline does not collapse citations and does not check them. A citation that lived only in a discarded HGVS table is absent from the database.

## Records that cannot be matched confidently

- Any of the 742 discarded table rows, matched back from the database: they have no database row.
- VDR, GC, and HFE supplement genotype rows matched by gene name: the text matches the source line, and the gene foreign key points at FUT2.
- A multi-diplotype cell matched to one star: the source row matches as a whole. A single star inside it is not its own source row.
- The 72 genotype rows with an empty genotype column: 62 match an OMIM row and 10 match a `Вариант` / `rsID` row, through `row_data`, not through the genotype index.

No second NQO1 gene and no second MTHFD1 gene were created. The duplicate tables are repeated sections, not repeated genes.
