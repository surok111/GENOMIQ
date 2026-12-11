# 128. Ingestion reproducibility

Accessed 23 November 2026. No second load was executed.

## What is deterministic today

Parsing the twelve files in memory produced the same section counts, row counts, and per-section fingerprint as `data/parsed_knowledge_base.json`. The clean file has the same row counts. PostgreSQL has the same row counts. For this tree, source file plus current parser plus current cleanup plus the current load agree.

File order is `sorted(os.listdir)`. On this Windows tree the twelve `group*.txt` names sort into the same order the JSON uses. Gene order, section order, and row order follow the file. Table classification does not depend on the clock or on an external service.

UTF-8 is explicit. There is no locale-dependent case fold in the parser. Header hints are compared after `lower()` on the header string, which is stable for these ASCII header words.

## What is not stable

| Item | Behavior |
|---|---|
| Serial ids | Recreated on every load. Stable only while the JSON order is unchanged and the load is a full replace |
| Content hash | The loader does not store a hash of the source file or of the JSON |
| Parser version | No version field is written into the JSON or the database |
| Cleanup version | Same. A future change to bold-stripping would change prose without a version stamp |
| Lineage | No source line number, so a moved paragraph cannot be detected by id |
| External annotation cache | SQLite sync is a different pipeline and can change without the markdown changing |
| Report text | Depends on matcher code as well as on stored rows. Two report builds from the same rows can differ if the matcher changes. Association text is truncated at render time |

A repeated load of an unchanged JSON does not create duplicate knowledge rows, because the loader drops the six tables first. It does change identity for any consumer that saved a serial id. It overwrites the previous contents with the JSON, including wiping a row that someone had edited only in the database.

An unchanged source file with a changed parser is not detected. The JSON on disk would differ from a fresh parse, and nothing in the database records which parser produced it. This pass happened to find that they still match.

## Proposed check before a future release

Do not implement it in this task. The check is:

1. Hash each of the twelve source files.
2. Parse in memory. Do not write the JSON as part of the check.
3. Compare group count, gene count, numbered section count, supplement count, genotype row count, pharmacogenomic row count, and bullet count with the expected totals in document 129.
4. Compare a canonical fingerprint of `(file, gene header, section code, section title, genotype-row cell maps, pharmacogenomic cell maps)` with the stored raw JSON.
5. Read PostgreSQL in a read-only transaction and compare the same counts. Compare `source_file` and FUT2’s section titles.
6. Fail if a fresh parse and the stored JSON differ, or if the database counts differ from the JSON.
7. Record the source hashes and the parser file hash beside the release. Do not treat a successful loader exit code as the check.

The expected genotype and pharmacogenomic totals are properties of this parser, not of the 203 or the 567. A release check that only asserts 203 or 567 would miss the FUT2 attachment and would fail, or worse, would be “fixed” by changing the baseline. The check should assert the explained totals: 44 genes, 164 parser sections with numeric codes, 12 supplement sections, 291 genotype rows, 497 stored association rows, and a known list of discarded header shapes.
