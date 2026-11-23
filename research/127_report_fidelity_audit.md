# 127. Report fidelity audit

Accessed 23 November 2026. Reports are built by `src/interpreter.py` and rendered by `src/html_report.py`. The knowledge source is PostgreSQL when the knowledge URL is set, and the clean JSON otherwise. In this environment the URL is set, and the database counts match the JSON, so either source currently carries the same parsed rows. Archived files under `reports/` were not regenerated and were not compared row by row. Historical fidelity of those files is unverified.

## What the report reads

| Stored field | Use |
|---|---|
| Gene header and symbols | Index. `MCM6` and `LCT` both resolve to the one MCM6 record |
| `tables[].rows` or `kb_genotypes.row_data` | Genotype match |
| `pharmacogenomics` or `kb_pgx.row_data` | Association match |
| Bullets or `kb_recommendations.body` | Text that passes an actionable-recommendation filter |
| Section text | Not the main card body. A statement that exists only as prose is easy to omit |
| Discarded source tables | Absent. The report cannot show them |

## Reconstructed rather than copied

The matcher in `find_genotype_rows_for_candidates`:

- Removes parenthetical text before comparing, so `CC (FF)` and `CC (Se/Se)` both compare as `CC` after the gene has already been chosen.
- Removes Positive/Negative markers for the comparison, then uses polarity to avoid pairing a positive call with a negative row when both sides have a polarity.
- Sorts a two-letter ACGT genotype. Stored order is kept in the database. The comparison treats `CT` and `TC` as the same pair.
- Treats a star set inside one comma-separated chunk as a match for the patient’s star diplotype. The card then displays the patient’s star, not the whole cell. The other diplotypes in that cell disappear from the displayed genotype.
- On the phrase “норма,” and on the related phrases in `NORMAL_PHRASES`, selects a wild-type row when the gene has a genotype table.

`_clean_assoc` cuts an association at “More Details:”, “Note:”, or “Alleles complemented,” then keeps at most 300 characters and adds an ellipsis. The stored cell is longer. The report sentence is not.

`find_pgx_annotations` skips a row whose `Sig` value is outside `yes`, `not stated`, an em dash, and empty. It keeps at most 50 matches per gene. A gene with a long association table can be silent past that cap. Reverse letter order is accepted as an exact association match.

`_collect_recommendations` keeps bullets that pass an actionable filter and drops the rest. If none pass, the report inserts the sentence `Специфических рекомендаций нет`. That sentence is not in the source. It is a hardcoded absence.

The manual-entry path in the HTML repeats a second matcher in JavaScript and labels the card `Источник: knowledge base (ручной ввод)`. That label does not name the file or the line.

Risk color is inferred from keywords such as pathogenic, contraindicated, and intermediate. A color is not a source statement. Document 65’s missing-data states are not what this renderer prints when a genotype fails to match. An unmatched gene is a status string, not one of those states.

## Meaning that can change on the page

Because FUT2 section 5.4 now holds VDR, GC, HFE, and MTHFD1 genotype rows, a FUT2 letter-pair result can match a VDR or MTHFD1 row and display that row’s phenotype under FUT2. The source tables named the other genes in their headings. The report has no heading left to show. This is a fidelity failure even when the HTML renders.

A multi-diplotype cell that mixes a correct and an incorrect class still matches as one row. The card can show the patient’s own star together with the phenotype of the whole cell. Storage did not create that shortening. The report does.

Duplicate NQO1 tables can both match. The matcher drops a second row with the same normalized genotype and the same polarity. The reader may see one of the two function wordings. Which copy wins follows section order.

## What the report does preserve when the row is the one it selected

The selected `row_data` phenotype, risk, and ACMG strings are shown without a new clinical label being written into the database. Uncertainty that is inside the selected cell remains in that cell. Uncertainty that was only in a discarded table, or only in a bullet the actionable filter rejected, is not on the card.

No report template was edited in this audit.
