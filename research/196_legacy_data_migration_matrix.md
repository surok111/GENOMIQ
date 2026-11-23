# 196. Legacy data migration matrix

Accessed 23 November 2026. No migration is run. Layer 1 and layer 2 stay. Document 108 is the compatibility policy. Point 7’s unrepaired defects are blockers, not footnotes.

## Preconditions that are not met

Point 11 does not exist. Point 7 found, and did not fix:

- VDR, GC, HFE, and MTHFD1 supplement tables attached to FUT2.
- Seventy of 567 literature rows discarded by header heuristics, plus 742 other discarded data rows.
- No parser version and no source hash on the load.
- Reload drops `kb_*` and reinserts. Database-only edits would not survive.
- The report can invent `Специфических рекомендаций нет` and can collapse a multi-diplotype cell.
- Serial ids are not stable business keys.

Until those are either repaired under a separate approval or explicitly waived, curated entities must be linked to markdown locators, not only to `kb_*` ids. An id that a reload resets is not a provenance anchor.

## Status words

| Status | Meaning |
|---|---|
| `keep` | Stays as the display index |
| `link` | A future curated row may point here. The text is not validated by the link |
| `refuse` | Must not be copied into a rule or a function assignment |
| `blocked` | Point 7 defect. Do not curate from the PostgreSQL row until the attachment is checked against the file |

## Matrix

| Legacy structure | Field | Target | Transformation | Provenance retained | Validation required | Status |
|---|---|---|---|---|---|---|
| `data/group*.txt` | whole file | Source snapshot | Store bytes and checksum. Do not parse in this step | File path and hash | Hash matches the file that was read | `keep` |
| `kb_groups` | source_file, intro, interactions | Legacy locator | Group is not a gene. Interactions JSON is not a relationship | Group id plus file | Do not create pathway edges from the JSON | `keep` |
| `kb_genes` | gene_name, header | Gene, only after HGNC match | Symbol match. `MCM6 / LCT` is one gene plus an alias | Header text | HGNC file was not downloaded (document 157). Match is blocked on that file | `link`, identity `blocked` on missing HGNC snapshot |
| `kb_genes` | gene_num, ord | None | Display order | — | Not an HGNC id | `keep` |
| `kb_sections` | code, title, body_text | Claim locator | One section can contain many claims. Do not make one claim per section | File, code | Split only when a curator marks statement boundaries | `link` |
| `kb_genotypes` | genotype | Genotype observation or `label_only` allele | Split multi-diplotype cells into several links. Original cell unchanged | section, table_ord, row_ord, and the markdown row | Document 57 tokens that are computable are candidates. They are not auto-promoted | `link` |
| `kb_genotypes` | phenotype | Claim, class `internal_operation` or `guideline` only after a passage is attached | Do not write a phenotype class from this column | The cell | Document 57: 11 incorrect, 116 unsupported | `refuse` as a system class |
| `kb_genotypes` | risk | Claim, usually `statistical_association` | Remains text until a passage exists | The cell | Not a penetrance | `link` |
| `kb_genotypes` | acmg | Claim, `internal_operation` | The header is a local label, document 22 | The cell | Must not enter a pathogenicity slot | `refuse` |
| `kb_genotypes` | row_data | Locator | Preserve the full cell map | JSON | Function strings inside it are not function assignments | `keep` |
| `kb_pgx` | row_data | Claim candidates | One row may be several classes. Split only by curation | section and row | 497 stored rows. 70 never loaded | `link`. The 70 are `blocked` until read from markdown |
| `kb_recommendations` | body | Claim locator | Not a rule | section and ord | Filter-added report sentences are not this table and must not be imported from HTML | `link` |
| `kb_groups.interactions` | JSON | None until a curator marks a real pair | Folate table is `insufficient_evidence` as a clinical rule, document 68 | JSON | Do not create N-of-genes scores | `refuse` |
| FUT2-attached supplement rows | all | — | Do not curate VDR, GC, HFE, or MTHFD1 from the FUT2 gene id | PostgreSQL gene_id is untrustworthy for these | Re-read the markdown attachment | `blocked` |
| `src/interpreter.py` `KNOWN_VARIANTS` | map | — | Retire rather than extend, document 157 | The code has no source | Not a variant identity | `refuse` |
| `kb_version`, `kb_audit`, `kb_snapshot_entity` | ids | Publication and audit event | Keep the ledger. It does not yet snapshot alleles | Existing version rows | New publications list layer-3 ids. They do not rewrite old version rows | `keep` |
| CPIC staging tables | payloads | Source snapshot, after document 158’s checksum | Staging is not the clinical base | Ingest hash if present | Document 142: allele workbooks are not downloaded by the client | `link` |
| ClinVar staging | filtered rows | Not a pathogenicity table | The ingest keeps only Pathogenic and Likely pathogenic for local symbols, document 142 | Staging row | VUS and conflicts were dropped. The staging set is not ClinVar | `refuse` as a complete variant classification |
| SQLite `genes.sqlite` | OMIM and ClinPGx text | — | Document 158: do not extend. License flags in document 151 | Left in place | Not a source snapshot | `refuse` |

## Preservation

Original sentences remain in the markdown and in `row_data` or `body`. Existing reports under `reports/` are not regenerated. Unresolved conflicts stay unresolved. Incorrect local classes stay in layer 2 so an old report can still be explained. They are not copied into phenotype-system bins.

Nothing is deleted. Document 108: rollback of a future layer 3 is unpublishing ids, not rewriting markdown.

## Known limitations

- Business keys for legacy rows must include file checksum, heading, and row ordinal. Bigserial ids die on reload.
- Bold stripping and the 300-character report truncation mean a report is not a faithful copy of `kb_pgx`. Migration does not treat a report HTML file as the source.
- Duplicate NQO1 tables are two locators for one gene. They are not two genes and not extra evidence.
- Three `## ГЕН n.5` blocks are not genes. Document 130.

## Promotion order, still not executed

1. Snapshot the twelve source files.
2. Repair or explicitly quarantine the FUT2 mis-link. Blocked on a separate change approval.
3. Attach HGNC ids when a snapshot of HGNC exists.
4. Promote only the allele definitions documents 30 and 46 already quoted, as `partial` or `complete` with their workbook locator.
5. Author draft rules only for the set in document 105.
6. Leave the 567 association rows as locators.

Silent conversion of legacy text into validated rules is out of scope for any implementation of this matrix.
