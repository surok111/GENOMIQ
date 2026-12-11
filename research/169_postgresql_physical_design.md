# 169. PostgreSQL physical design

Accessed 23 November 2026. No table is created by this document. The recommendation is a target shape for a later migration that has not been approved.

## Current PostgreSQL architecture

The live knowledge projection is six tables: `kb_groups`, `kb_genes`, `kb_sections`, `kb_genotypes`, `kb_pgx`, `kb_recommendations`. They store text and JSON. Primary keys are serial. Foreign keys cascade on delete. There is no unique business key and no source line number. Document 126.

Beside that projection, the same server can hold `clinvar_staging`, `cpic_guideline`, `cpic_recommendation`, `cpic_drug_sync`, `pending_changes`, `kb_version`, `kb_current`, `kb_audit`, `kb_snapshot_entity`, and `kb_published_record`. The snapshot entity type is limited to `group`, `gene`, `section`, `genotype`, `pgx`, and `recommendation`. It does not snapshot an allele or a rule.

`data/genedb/genes.sqlite` is a separate cache. It is not part of the curated knowledge base.

The loader in `src/migrate_to_pg.py` drops and recreates the six knowledge tables. A curated foreign key into those serial ids would break on the next reload. Document 161 RC-18.

## Options

| Option | What it would give | Why it is or is not the target |
|---|---|---|
| Relational tables only, one column per attribute | Constraints and transactions | Sufficient for the closed entity list. Some source payloads have fields that differ by publisher |
| Relational tables with JSONB for source-specific attributes | A fixed key for every entity, and a place for the original payload | This is the target. JSONB is limited to raw payloads, parser `row_data`, and source fields that are not queried as identity |
| Relational core plus explicit relationship tables | One table, or one typed table, per predicate family, with foreign keys | Included in the target. The vocabulary has 32 predicates. They are not columns on a universal edge |
| A dedicated graph database | Short path queries | Not selected. The paths that matter are short and known: variant to allele to diplotype to rule to bundle. PostgreSQL recursive queries can walk that path inside the same transaction as publication. A second database would split `kb_version` from the entities it publishes. No current query is unmet by PostgreSQL |
| Relational plus graph hybrid | Both of the above | Not selected. Two stores would have to publish atomically, and the graph would repeat foreign keys that relational tables already enforce |

Document 109 left the store choice open. Document 161 RC-03 closes it: additive PostgreSQL tables in the existing database. A graph product is not deployed.

## Target tables, by role

Names are design labels. They are not a migration script.

| Table | Holds | Primary key | Uniqueness |
|---|---|---|---|
| `gk_entity` | Common header for E-01–E-27: type, id, version, status | `(entity_id, version)` | Entity id stable across versions |
| `gk_identifier` | E-08 | Surrogate | Unique `(namespace, value, entity_id, version)` where status is `preferred`. Ambiguous values are not unique |
| `gk_relationship` | One row per predicate instance | Surrogate | Unique `(predicate, subject_version, object_version, qualifier)` |
| `gk_source_version` | Checksum, retrieval time, inspection, parser version | Source version id | Unique checksum per source when a checksum exists |
| `gk_claim_evidence` | R-18 and R-19 | Surrogate | A contradiction does not collide with a support row |
| `gk_rule_version` | E-17 body | `(rule_id, version)` | One reviewed current version per rule id inside a bundle, not globally, because two bundles may differ |
| `gk_bundle_member` | R-30 | `(bundle_id, member_type, member_id, member_version)` | Membership immutable |
| `gk_execution` | E-20 | Execution id | Stores bundle id and rule version |

Attribute columns that every curated row shares: created time, schema version. Clinical payload columns are typed: numeric activity, integer copy number, assembly name, HGVS text. The integer copy-number column rejects non-integers at the application gate. The token `xN` has no column.

JSONB columns, and only these: `raw_payload` on external snapshots, `row_data` on the existing layer 2 tables, and `source_attributes` for publisher-specific fields that are not identity. Identity, phase, copy number, drug id, and failure code are columns or relationship rows, not JSON keys.

## Keys and constraints

- Internal ids are UUID. They are not `kb_genotypes.id`.
- Preferred external identifiers are unique when status is `preferred` inside one namespace and one entity type. A symbol is not unique in that way, because aliases exist.
- Foreign keys point at entity versions, source versions, and bundle ids. They do not point at `kb_genes.id` or `kb_genotypes.id`.
- A locator table maps a claim to file, gene order, section order, table order, row order, and content hash. The hash is the integrity check. The orders are the human path.
- `ON DELETE CASCADE` from the six layer 2 tables into curated tables is forbidden.
- Published versions have a check that forbids `UPDATE` of membership and of claim text. Corrections are inserts. The database role used by the interpreter is not granted `UPDATE` on those tables. This is a later grant design, not a grant executed now.
- `kb_snapshot_entity.entity_type` is not widened by this specification. A later migration may add types. Until that migration is reviewed, alleles are not forced into the old snapshot check.

## Time

Each entity version is immutable. `kb_current` points at one bundle. History is “which bundle,” not a second valid-time column on every row. Review decisions carry their own timestamps, so a draft’s history is recoverable before it is published. Full bitemporal columns on every row are not part of this design. The open question in document 109 about who publishes is independent of that choice.

## Indexing and search

Index preferred identifiers, `(reference_sequence, hgvs)`, `(assembly, contig, start, end)`, rule id, claim class, and bundle membership. Full-text search on quotations is a secondary index for curators. It is not the identity of a variant.

Recursive impact queries use a recursive common-table expression over `gk_relationship` and `gk_bundle_member`: allele version to diplotype to rule to bundle. Depth is bounded by those predicates. A graph engine is not required for that walk.

## Transactions, concurrency, history

Publication is one transaction: insert the bundle, insert membership, run the gates, then move `kb_current` only if the gates pass. A failed gate rolls the transaction back. Readers of `kb_current` see the previous bundle until the commit.

Two curators inserting new versions do not block each other. Two publishers moving `kb_current` serialize on that single row. Historical bundles are not locked by a new draft.

A rollback publication is a new `kb_version` of kind `rollback`, which already exists as a check value, pointing at an older bundle. It does not delete the bundle that was current.

## Migration strategy

Additive. New tables beside the current ones. The loader of the six tables stays able to rebuild layer 2. Before any curated row exists, the loader change that must be specified, and is not done here, is to stop cascading curated data away. The safe design is the absence of those foreign keys, so the loader can keep dropping layer 2.

Original markdown and existing `kb_version` rows stay. SQLite stays a cache. No graph service is provisioned.
