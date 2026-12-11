# 122. Phenotype-record reconciliation

Accessed 23 November 2026. The 203 phenotype-class records stay the document 57 inventory. This pass did not renumber them and did not reclassify them.

## What 203 is, and what the pipeline stores

Document 57 splits multi-diplotype cells so that one wrong token is visible on its own, and it counts 203 records: 41 computable, 15 conditionally computable, 12 insufficient data, 2 conflicting evidence, 11 incorrect local classification, 116 unsupported local classification, and 6 not applicable.

The pipeline does not perform that split. It stores 291 rows in tables the parser called genotype tables. Seventy-two of those rows have an empty `genotype` column: 62 OMIM catalogues whose header contains `Фенотип`, and 10 `Вариант` / `rsID` tables kept because the header also contains `Клинический риск` or `ACMG`. Their identifying text is in `row_data`. The remaining rows are genotype, diplotype, and drug-recommendation rows that use a genotype header.

A match between 291 and 203 is not expected. They count different objects. The fidelity question is whether each source string named in the phenotype inventory is still the string in the parsed row.

## Source locators

Document 54 names phenotype records by file and line. A mechanical read of those locators found 183 unique `group…:line` mentions.

| Locator kind | Count | Pipeline fate |
|---|---|---|
| Line is a markdown table row | 168 | Kept when the table is classified genotype. The cell text is the parser’s row |
| Line is a bullet, a note, or a blank line inside a list | 15 | Kept as a bullet or as section text when the line is a dash item or a paragraph. Not a genotype row |

The 15 non-table locators include the CYP2C9 and CYP2C19 phenotype bullets, the CYP1A2 bullets, the SLCO1B1 TT/TC bullets, the MTHFR combined-heterozygote note, the CBS prose, the DPYD July 2026 note, and the TPMT May 2026 sentence. Those lines are not missing from the files. They were never table rows. The July 2026 `0.75` sentence is a bullet. It is absent from genotype rows and present as recommendation text after cleanup removes bold markers.

Document 54’s own closing count is 153 genotype-class rows in that narrative list. The 183 figure is every line citation in the file, including citations repeated in notes. Neither number is a reason to change 203.

## Strings that must stay intact

Checked against the in-memory parse:

| Source wording | In a parsed row? |
|---|---|
| CYP2C9 cell `*1/*2, *1/*3, *1/*5` and cell `*2/*2, *2/*3, *3/*3` | Yes. Each cell is still one row. The pipeline does not separate `*2/*2` from `*2/*3` |
| CYP2C19 cell that joins rapid and ultrarapid, including `*1/*17` | Yes, as one cell |
| CYP2D6 `xN` | Yes. Both source occurrences are in parsed rows |
| NAT2 `*6A` and `*7B` | Yes. Three source occurrences of each, three in parsed rows |
| SLCO1B1 `TT (521 TT)`, `TC (521 TC)`, `CC (521 CC)`, and the local words Intermediate function and Poor function | Yes, in the indented section 5.3, which the parser keeps |
| APOE isoform rows | Yes, on APOE |
| HLA-B `*15:02` rows | Yes. Sixteen of twenty-eight file occurrences are inside parsed rows. The others are prose |
| NQO1 `CC (Pro/Pro)`, `CT (Pro/Ser)`, `TT (Ser/Ser)` | Yes, twice, both attached to NQO1 |
| MTHFD1 `AG (R/Q)` and `AA (Q/Q)` in section 1.2 | Yes, on MTHFD1. The reference `GG` row is absent there in the source, and it is still absent |
| MTHFD1 `GG (R/R)`, `AG (R/Q)`, `AA (Q/Q)` | Yes, and both copies are stored on FUT2, not on MTHFD1 |
| VDR, GC, HFE, and FUT2 supplement genotype rows | Yes, as rows, and the VDR, GC, and HFE copies are stored on FUT2 |
| AHCY `AA (Tyr/Tyr)`, `AG (Tyr/Cys)`, `GG (Cys/Cys)` | Yes, on AHCY. The token Y328C is in the section title, not in the genotype cell |
| TP53 `CC (Pro/Pro)` with phenotype cell Arg/Arg, and the reverse on the GG row | Yes. The contradiction is preserved |

Recommendation text that sits in a column of a kept genotype table remains in `row_data`. Recommendation text that sits in a bullet becomes `kb_recommendations`. References written as prose under a kept section remain in section text. References that existed only inside a discarded HGVS or parameter table do not reach the database.

## Records that do not reconcile to the gene they name

The group 3 supplement is the break in gene association. FUT2 section 5.4, in both JSON files and in PostgreSQL, contains:

- VDR FokI `CC (FF)`, `CT (Ff)`, `TT (ff)`
- VDR BsmI `CC`, `CT`, `TT`
- GC `rs4588 CC + rs7041 TT` and the two companion rows
- HFE `C282Y` and `H63D` rows
- FUT2 `CC (Se/Se)`, `CT (Se/se)`, `TT (se/se)`, which do belong on FUT2
- Two copies of the MTHFD1 `GG / AG / AA` table

A phenotype record for VDR FokI still exists as text. Its gene link in the database is FUT2. The same is true for the supplement copies of GC, HFE, and MTHFD1. The earlier MTHFD1 section 1.2 remains on MTHFD1 and still lacks the GG row.

No phenotype label was rewritten by the parser. The incorrect and conflicting labels listed in documents 60 and 76 are still the stored labels. This audit does not correct them.
