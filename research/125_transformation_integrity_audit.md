# 125. Transformation integrity

Accessed 23 November 2026. The question is whether each step preserves the author’s statement, including the statements that are unresolved or wrong. Nothing here chooses a clinical reading.

## Preserved in kept rows

Original row boundaries are preserved: one pipe line, one record. Allele order inside a cell is preserved. `*1/*2` is not rewritten as `*2/*1`. `xN` is not rewritten as an integer and is not detached from the genotype cell. HLA colons in `*15:02` are preserved in the rows that contain them. NAT2 `*6A` and `*7B` are preserved as those strings. Multi-diplotype commas are preserved. CYP1A2 table cells and the contradictory CYP1A2 bullets are both still present, in different buckets. SLCO1B1 single-variant rows `TT (521 TT)`, `TC (521 TC)`, and `CC (521 CC)` are preserved and are not renamed to star alleles. APOE isoform notation in the isoform table is preserved. TP53’s opposite protein labels are preserved. Negative and uncertain wording inside a kept cell, including “не” and “Intermediate function,” is preserved. Parentheses that distinguish `CC (FF)` from `CC (Se/Se)` are preserved in storage.

## Changed without being dropped

| Transformation | Where | Meaning |
|---|---|---|
| `**` removed from prose and bullets | Cleanup, then recommendation bodies | The words remain. Emphasis does not. Table cells keep `**` in `row_data`. The extracted phenotype column does not |
| Trailing `---` removed | Cleanup | A markdown rule, not a clinical statement |
| Leading “Введение:” removed from group intro | Cleanup | The intro body remains |
| Genotype column chosen by substring | Loader | The first header containing `генотип`, `genotype`, or `аллели` wins. A table with no such header stores NULL in `genotype` and keeps the map |
| Risk column chosen by substring | Loader | `риск` matches a header that contains that substring. These files do not have two risk headers on one genotype table |
| Group 3 supplements moved onto FUT2 | Parser | The cell text is intact. The gene is wrong. This is a meaning change |
| Indented SLCO1B1 heading accepted | Parser | The section is gained relative to a column-0 count. The table is the author’s table |

## Not preserved, because the table was discarded

- The parameter cell `rs4149056 (521T>C)`. The token `521T` occurs once in the sources and zero times in parsed rows. The genotype table’s `521 TT` spelling is a different string and is kept.
- HGVS catalogues. Variant descriptions that exist only there are not in JSON or PostgreSQL.
- The folate combination rows, including `MTHFR TT + F2 / F5`. Three source rows, zero stored rows.
- CYP2D6 substrate rows. Three source rows, zero stored rows.
- Russian drug-effect rows and Guidance rows. Seventy source rows, zero stored rows. Document 123.

`Y328C` occurs in the AHCY supplement title, which is kept as the section title, and in prose. It does not occur as a genotype cell. The cells say `Tyr/Cys`. Both forms remain. The pipeline does not rename one to the other.

`0.75` occurs in the DPYD bullet, not in a genotype cell. The bullet is kept. The genotype table is not rewritten to 0.75.

## Report-time transformations

These do not alter the database. They alter what a report shows. Document 127 records them. The ones that change identity rather than formatting are: sorting a two-letter genotype, stripping parentheses before a match, stripping Positive/Negative before a match, replacing a multi-diplotype cell with the single matched star on the displayed card, and selecting a wild-type row when the patient text contains “норма.”

Unresolved molecular identities remain unresolved in storage. The pipeline does not fill phase, copy number, strand, or a missing partner.
