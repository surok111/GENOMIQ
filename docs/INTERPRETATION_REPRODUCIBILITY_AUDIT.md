# Interpretation reproducibility — Phase 0 audit

Read-only audit of the report path as it exists in this tree. No application code, schema, or clinical source file was changed for this document. Nothing here was checked against the primary database.

This is an engineering description of what the program does. It is not a clinical validation.

## 1. Execution flow

`python run.py report <file> [--kb-version UUID]` enters `cmd_report` in `run.py`.

1. **Read the input.** `_read_file_text` reads `.txt`, `.md`, `.vcf`, `.hl7`, and `.oru` as UTF-8. `.docx` uses `python-docx` (`Document.paragraphs` only; tables are ignored). `.pdf` uses `pdfplumber` page text. Any other suffix becomes an empty string.

2. **Choose the knowledge base.** `resolve_report_base` in `src/kb_version/report.py`.
   - With `--kb-version`, it opens `knowledge_database_url()` and calls `load_versioned_base` (`src/kb_version/snapshot.py`). That loads `kb_version`, then `kb_snapshot_entity` rows for `snapshot_version_id`, and rebuilds the matcher document with `interpreter._base_from_pg`.
   - Without a version, it calls `interpreter.load_base`. That tries PostgreSQL live tables through `load_base_from_pg` and, on any failure, reads `data/parsed_knowledge_base_clean.json`. It then tries `current_version_id`. If that read fails, the version id is the string `unversioned` and the snapshot id is `None`.
   - `generated_at` is `datetime.now(timezone.utc)` at the start of this call, truncated to seconds. It is the time of this run, not the time of an earlier report.

3. **Index genes.** `build_gene_index` maps each header symbol to `(group name, gene dict)`. A repeated symbol keeps the last entry.

4. **Parse the patient file.** `cmd_report` branches on current heuristics:
   - `hl7_parser.looks_like_hl7` then `parse_hl7_report`
   - else `raw_parser.looks_like_raw_lab` then `parse_raw_lab_report`
   - else `interpreter.parse_patient_report`
   The same choice exists in `interpreter.parse_patient_input`, which `process_sample` uses. Both return `{gene, result, comment}`.

5. **Interpret each gene.** `interpret_gene`:
   - `find_pgx_annotations` (pharmacogenomics tables on the gene)
   - `_try_deletion_genes` for GSTM1 and GSTT1
   - `_try_apoe_isoform` for APOE
   - otherwise `_collect_recommendations`, `split_result_into_parts`, `extract_genotype_candidates`, `find_genotype_rows_for_candidates`
   - variant gates `_section_accepts_variant`, `_leiden_identity`, `_c677t_identity`
   - `_filter_recommendations` via `_bullet_applies`
   - `_with_why` → `build_why_evidence`, which sets `why` and `clinical_risk`
   - phenotype text is the matched row field `Фенотип` or `Phenotype` (`_row_phenotype`). It is not a separate rules engine.

6. **Live gene cache, live reports only.** If `snapshot_id` is `None`, `genedb.enrich.attach_live_db` adds `live_db` from SQLite. A historical version skips this.

7. **Serialize.** `cmd_report` builds one dict: file name, version id, snapshot id, `generated_at`, counts, and `results`. A historical run also stores `knowledge_base` (the snapshot document). `json.dump(..., ensure_ascii=False, indent=2)` writes `reports/<stem>_report.json`, overwriting any file with that stem.

8. **HTML.** `html_report.generate_html_report` renders cards from `results`, calls `collect_critical_alerts` and `build_doctors_note` again, and writes `reports/<stem>_report.html`. The page includes the current CSS and the manual-entry script. The embedded knowledge base is `rep["knowledge_base"]` when that key is a list, otherwise the current `data/parsed_knowledge_base_clean.json` (`_load_knowledge_base_embed`).

Alerts and the doctor's note are not stored as fields on the JSON report. They are computed again at HTML render time from `results` by the code that is running then.

## 2. Inputs that change interpretation

| Input | Where it lives | Frozen by a snapshot? |
|---|---|---|
| Patient bytes and how they are decoded | `run.py` `_read_file_text`; `interpreter.read_any` | No |
| Parser choice and rsID maps | `src/hl7_parser.py`, `src/raw_parser.py` (`RSID_TO_GENE`, `RSID_REF_ALT`), `parse_patient_report` | No |
| Knowledge-base groups, genes, sections, genotype rows, pgx rows, recommendation bullets | Snapshot entities, or live `kb_*` tables, or `data/parsed_knowledge_base_clean.json` | Only when `--kb-version` loads `kb_snapshot_entity` |
| `KNOWN_VARIANTS` | `src/interpreter.py` | No |
| `_STAR_EVIDENCE`, `_GENE_RSID_EVIDENCE`, `_CPIC_BY_DRUG`, `_CPIC_BY_GENE` | `src/interpreter.py`, marked there as application-version tables | No |
| Match and filter rules | `_normalize`, `extract_genotype_candidates`, `find_genotype_rows_for_candidates`, `_is_star_overlap`, `_bullet_applies`, `_recommendation_is_scoped`, identity regexes, `NORMAL_PHRASES`, `_ACTION_REC`, `_SKIP_REC` | No |
| Alert and summary sentences | `collect_critical_alerts`, `build_doctors_note` | No |
| Manual-entry matcher in the HTML page | JavaScript inside `src/html_report.py` (`matchGenotype`, `collectRecommendations`, `bulletApplies`) | No. A historical HTML file keeps whatever script was written into that file |
| Live OMIM/ClinVar/ClinPGx cache | `genedb.enrich.attach_live_db` → `GeneStore` → `gene_database_path()` (`GENE_DATABASE_PATH`, default `data/genedb/genes.sqlite`) | No. Omitted only when a snapshot id is present |
| Which database is the knowledge base | `dbconfig.knowledge_database_url`: `KNOWLEDGE_DATABASE_URL`, and in development/test `DATABASE_URL` when the dedicated setting is absent. `GENOMIQ_ENV` selects that rule | The URL is not recorded on the report |
| PDF and Word libraries | `pdfplumber`, `python-docx` (`requirements.txt` pins some versions and leaves others as ranges) | No |
| Python `re`, dict order, and `float` | CPython | No runtime pin is stored |

`build_gene_index` also calls `genedb.catalog.extract_gene_symbols` when that module imports. Header parsing is therefore part of matching.

`snapshot_hash` in `src/kb_version/snapshot.py` already hashes snapshot entity rows, and publication stores that digest on `kb_version.content_sha256`. The report command does not copy that digest onto the report.

## 3. What the two IDs freeze

`knowledge_base_version_id` is the `kb_version.id` that was requested, or the current `kb_current` id, or `unversioned`.

`knowledge_base_snapshot_id` is `kb_version.snapshot_version_id` when a version was requested. It is `None` for a live report.

A snapshot id selects `kb_snapshot_entity` rows of types `group`, `gene`, `section`, `genotype`, `pgx`, and `recommendation`. Assembly uses those payloads only. It does not read the six live clinical tables, the review queue, or ClinVar staging. A later publication that reuses the same `snapshot_version_id` does not change that document. Rollback creates a new version row and reuses the target snapshot; it does not rewrite the entity rows.

That is the entire freeze. The same `--kb-version` run after a code change uses the same tables and the new Python. `generated_at` is new every run. The input file is whatever path is passed now. The original bytes are not stored by `cmd_report`.

Paths that still read current state during a historical run:

- `src/interpreter.py` in full, including `KNOWN_VARIANTS` and the evidence maps
- `src/hl7_parser.py` and `src/raw_parser.py`
- `src/html_report.py`, including alert text rendered at HTML time and the manual-entry script
- `dbconfig` and the process environment, because they choose the database that holds the snapshot
- `pdfplumber` or `python-docx` if the input is PDF or Word

Paths that read current state only on a live report (`snapshot_id is None`):

- `load_base_from_pg`, then `data/parsed_knowledge_base_clean.json` if PostgreSQL fails
- `current_version_id` from the live database
- `attach_live_db` and the SQLite gene file
- `_load_knowledge_base_embed`, which always reads the current JSON file when `rep["knowledge_base"]` is absent

So a saved historical HTML or JSON file is a view of one past run. Generating again, even with the same `--kb-version`, is a new interpretation. It can differ after any change to matcher rules, evidence maps, parsers, alert sentences, or the HTML template. A live report can also differ if PostgreSQL is down and the JSON fallback is not the same document, or if `genes.sqlite` changed.

## 4. Interpretation manifest

Identifiers, which must be stable and comparable:

- `report_id`: new UUID for this generation. Not derived from the file name.
- `input_sha256`: SHA-256 of the bytes passed to the parser, after the same read the command used. For text files, state whether the hash is of the file bytes or of the decoded string, and keep that choice fixed.
- `knowledge_base_version_id`
- `knowledge_base_snapshot_id`
- `knowledge_base_content_sha256`: existing `snapshot_hash` of that snapshot. For a JSON fallback, hash the file bytes that were parsed.
- `interpreter_revision`: Git commit if the tree is clean, otherwise a content hash of the interpreter sources. A dirty tree must not be labeled with a commit alone.
- `ruleset_sha256`: canonical JSON of `KNOWN_VARIANTS`, `NORMAL_PHRASES`, the action and skip patterns, and the identity patterns.
- `evidence_map_sha256`: canonical JSON of `_STAR_EVIDENCE`, `_GENE_RSID_EVIDENCE`, `_CPIC_BY_DRUG`, `_CPIC_BY_GENE`.
- `parser_sha256`: content hash of `hl7_parser.py`, `raw_parser.py`, and the parse functions in `interpreter.py`, plus the parser name actually selected (`hl7`, `raw`, or `classic`).
- `config_sha256`: canonical JSON of the non-secret settings that changed the run: `GENOMIQ_ENV`, which variable supplied the knowledge URL (`knowledge_database_source`), whether the base came from PostgreSQL or JSON, whether `attach_live_db` ran, and a hash of the SQLite file if it was read. Do not put the URL or password in the manifest.
- `runtime`: Python implementation, version, and platform. Separate from the hashes above.

Descriptive metadata, which may change without meaning the inputs changed:

- `generated_at`
- display file name
- `genes_total` and `stats`
- human-readable version number on `kb_version`, if copied

A hash does not reproduce a report unless the bytes it names can be loaded again.

Retain at least:

- the input bytes, addressed by `input_sha256`
- the snapshot entity payloads, addressed by `knowledge_base_snapshot_id` and `knowledge_base_content_sha256` (already in `kb_snapshot_entity` for published versions; not retained for a pure JSON run)
- the exact interpreter, parser, and HTML sources, addressed by revision or by stored blobs
- the SQLite gene file bytes, if `live_db` was attached
- the dependency set that extracted PDF or Word text, if those formats are in scope
- the JSON report itself, if the goal includes showing the original output rather than computing it again

`reports/<stem>_report.json` is not an archive. The next run with the same stem replaces it.

## 5. Three operations, not implemented

These are different commands. They should not share one flag.

**View.** Open the stored JSON or HTML from that generation. Do not parse, match, or render again. This is the original report. It is only possible when that file was kept.

**Reproduce.** Load the stored input bytes, the snapshot payload, and the interpreter sources named by the manifest. Run that code. Compare the interpretation to the stored `results`, ignoring `generated_at` and other fields listed as descriptive. This is not possible for past reports until those artifacts exist. A Git tag can stand in for the code only when the manifest records a commit that contained exactly those files.

**Reinterpret.** Take the stored input bytes, or a new file, and run today's `cmd_report` with an explicit knowledge-base version or with the current base. Label the output as a new generation. Do not present it as the original report.

`--kb-version` today is only the knowledge-base half of reproduce. It still uses today's code and a new timestamp.

## 6. Reproducibility boundaries

**Semantic interpretation** can be repeated for a future report if the manifest's input, snapshot, rules, evidence maps, parser, and code are retained and loaded. It cannot be repeated for reports already issued, because those runs did not record input hashes or code identity. Live `live_db` text is a separate block. It does not choose the genotype row, but it changes the stored result and the HTML "more" section.

**JSON bytes** are not stable even when the interpretation is. `generated_at` changes every call. `json.dump` follows dict insertion order, which follows today's `interpret_gene` field order. Adding a field changes the file. `find_pgx_annotations` sorts with a float p-value (`_parse_pvalue`); equal values keep the encounter order, which follows the snapshot row order. Set order is not written out except where the code sorts first (`no_match_info`).

**HTML bytes** are a weaker target. `generate_html_report` prints a local `Date` with `datetime.now()` at minute resolution, in the machine's timezone. The template, CSS, redaction (`_redact_phi`), and embedded script are the current `html_report.py`. Historical runs embed the snapshot; live runs embed today's JSON file, which can differ from the PostgreSQL document used to interpret. Manual entry in the browser runs the embedded script, not `interpret_gene`.

PDF text depends on `pdfplumber`. Word text depends on `python-docx` and ignores tables. Those paths are not byte-stable across library upgrades. UTF-8 text files are.

PostgreSQL versus JSON fallback on the live path is environmental. A timeout changes the base and can change every match.

## 7. Proposed phases and tests

**Phase 1 — record, do not replay.** On each report, add a manifest object. Fill the identifiers in section 4 from data the process already has: input digest, version ids, `snapshot_hash` when a snapshot was loaded, hashes of the in-memory maps, parser name, Python version, and whether the base was PostgreSQL, JSON, or a snapshot. Do not change match results. Do not store database URLs.

Tests: a synthetic text input and the JSON knowledge base produce the same manifest hashes on a second call; `generated_at` may differ; `results` excluding the manifest timestamp are equal. A historical `--kb-version` fixture, already mocked in `tests/test_historical_report.py`, still records version and snapshot ids and now also records a content hash. The manifest contains no password or URL.

**Phase 2 — keep the input.** Store the input bytes by hash, outside `reports/<stem>_report.*`, so a later view does not depend on the original path. Keep writing the JSON report under a name that includes `report_id`, and stop overwriting an older generation.

**Phase 3 — pin code identity.** Record a clean Git revision or refuse to claim reproducibility when the tree is dirty. Add a test that a one-line change in `KNOWN_VARIANTS` changes `ruleset_sha256` and leaves `knowledge_base_content_sha256` unchanged.

**Phase 4 — reproduce command.** Load manifest, input blob, and snapshot. Run the recorded sources, or refuse with a missing-artifact error. Compare semantic `results`. Do not require HTML byte equality. The view command only opens the stored HTML.

Do not rewrite old reports. A report with no manifest can be viewed only if its JSON or HTML file is still on disk. It cannot be reproduced.

## Risks and compatibility

- Putting new manifest fields on the JSON object is backward compatible for readers that ignore unknown keys. HTML layout should not change in Phase 1.
- Hashing `KNOWN_VARIANTS` and the evidence maps makes those tables an explicit artifact. Editing them will show up as a new ruleset. That is the point.
- `content_sha256` on `kb_version` is the snapshot digest. Copying it is enough for Phase 1. Computing a second hash of the assembled document is optional and must be specified, because assembly goes through `_base_from_pg`.
- Live reports that fall back from PostgreSQL to JSON must say which source was used. Otherwise the version id can be `unversioned` while the file silently changed.
- `attach_live_db` returns immediately when `data/genedb/genes.sqlite` is missing, even if `GENE_DATABASE_PATH` points at another file (`enrich.py` checks `paths.DB_PATH`, then `GeneStore` uses `gene_database_path()`). A reproducibility record has to state whether enrichment ran and which file it read.
- Client-side manual entry will still use whatever script and embedded base are in that HTML file. Phase 1 does not make that path reproducible. It is a separate interpreter.
- Byte-for-byte HTML should not be a release gate. Semantic `results`, with timestamps excluded, should be the gate.

## Smallest Phase 1

Add the manifest to the report dict inside `cmd_report`, using hashes of inputs already in memory and `snapshot_hash` when a snapshot connection is open. Do not change `interpret_gene`, the snapshot schema, or clinical text. Test that two runs of one synthetic file match on every manifest field except `generated_at` and `report_id`, and that the historical report tests still see the same version and snapshot ids.
