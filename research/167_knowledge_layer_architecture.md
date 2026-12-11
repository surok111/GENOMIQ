# 167. Knowledge layer architecture

Accessed 23 November 2026. Ten layers. They refine the six layers in document 108. They do not authorize a rewrite of the authored files. Document 161 RC-23 records that relationship.

A layer owns its rows. A downstream layer may cite an upstream id. It may not change upstream bytes. Publication eligibility means “may be named in a publication bundle as something a consumer can treat as knowledge.” Layer 2 rows can be cited as quotations. They are not knowledge claims by virtue of being loaded.

## Layers

| Layer | Contents | Owner | Mutability | Identity | Versioning | Validation | Depends on | Publication | Retention |
|---|---|---|---|---|---|---|---|---|---|
| 1. Immutable source artifacts | `data/group*.txt` and any retrieved guideline, label, or database file that is kept | The author or the external publisher. GenomIQ stores bytes | Append a new file. Do not edit a stored artifact in place | File path plus checksum | Each change of bytes is a new artifact | File count and checksum. T01 | None | The artifact can be cited. It is not itself a claim | Keep. Historical files stay |
| 2. Parsed source records | Parser JSON and the `kb_groups`, `kb_genes`, `kb_sections`, `kb_genotypes`, `kb_pgx`, `kb_recommendations` projection | The parser and the loader | Replaceable. A reload drops and recreates the six tables | Parser locator: file, gene order, section order, table order, row order. Serial ids are not stable | The parse is identified by parser version plus source checksum. Today neither is stored. That absence is a gap, not a reason to treat the parse as curated | T02–T17 in document 129 | Layer 1 | Eligible only as a quotation target | The current projection may be rebuilt. Reports that quote it must tolerate a rebuild |
| 3. Normalized external entities | `clinvar_staging`, CPIC guideline and recommendation snapshots, `pending_changes` for those sources, `data/genedb/genes.sqlite` | The ingest clients | A new snapshot is a new source version. Staging rows may be replaced inside one snapshot id | The source’s own id plus the snapshot id | Checksum of the bytes that were stored. A paged live read without a release tag is `version_unknown` and `checksum_absent` | Schema of the client. Not the curated gates | Layer 1 artifacts when a file was saved. The network, when only an API was called | Not eligible as a clinical claim | Snapshots that a claim cites are kept. Uncited staging may be retired only after no claim points at them |
| 4. Curated molecular entities | E-01 through E-08 for records a reviewer has accepted as identity | A curator | New version plus supersession. No in-place edit of a published version | Internal id | Entity version | Document 164. Unresolved tokens stay unresolved | Layers 1–3 as evidence, not as automatic copies | Eligible after identity review | All versions |
| 5. Typed relationships | R-01 through R-17 that are definitions or descriptions, not rule outputs | A curator | Versioned with their endpoints | Relationship id | The endpoint versions | Predicate must be in document 163. Pathway text cannot be inserted here | Layer 4 | Eligible with its endpoints | All versions |
| 6. Evidence, claims, conflicts | E-09 through E-14, R-18 through R-22 | A curator | Claims are immutable. Conflicts stay until a review changes their status by adding a decision | Claim id, conflict id | Supersession, not overwrite | A guideline-backed claim needs a source version and a locator | Layers 1–5 | A claim is eligible only with its evidence links and an accepted review | All claims, including superseded and contradicted |
| 7. Domain rules | E-17, R-23 through R-26, and R-12 through R-14 when they are the rule’s functional edges | A rule author, then a reviewer | Drafts may be edited. A reviewed version is immutable. A change is a new version | Rule id plus version | Effective date required | Document 105 and document 171. Status starts at `draft` | Layers 4–6, and layer 8 for laboratory preconditions | Eligible only when status is `reviewed` | All versions, including rejected |
| 8. Assay capability and context gates | E-15, E-16, R-27 through R-29, and the context preconditions on a rule | The laboratory method owner for assays. The rule author for which gates a rule requires | New assay version. Intervals are not copied forward automatically | Assay id plus version | Assay version | A negative result requires an interrogated interval. A missing gate is not filled | Layer 4 for regions and classes | The assay definition is eligible. A patient result is not knowledge | Assay versions that any execution cited |
| 9. Publication bundles | E-18, R-30, and the existing `kb_version` / `kb_current` pointer extended to this membership | A publisher role | Append-only. Rollback is a new bundle that points at an older membership | Bundle id | Parent bundle | Every member passed the gates. One transaction | Layers 4–8 | This layer is the publication | Every bundle |
| 10. Interpretation and audit | E-19, E-20, R-32, and `kb_audit` | The interpreter run | Append-only | Execution id | The bundle id it used | May emit a missing-data code. May not invent a class | Layer 9 plus laboratory input | Not knowledge. A report may quote an execution | The retention period the laboratory sets. The bundle it used is not deleted while the execution is kept |

## Which layers are versioned independently

Layer 1 artifacts, layer 3 snapshots, layer 4 entity versions, layer 6 claims, layer 7 rule versions, layer 8 assay versions, and layer 9 bundles each have their own version identity. Layer 5 relationships are versioned with the entity versions they connect. Layer 2 is versioned only as “parser plus source checksum,” and that pair is not recorded today. Layer 10 is versioned by pointing at a bundle. It does not version the knowledge.

A change to a CYP2D6 activity value is a new layer 6 claim and a new layer 7 rule version. It does not rewrite layer 1, and it does not require a new gene id.

## What must not move downward

A rule output must not be written back into a markdown cell. An execution must not update a claim. A staging row must not update a published bundle. A reload of layer 2 must not delete layer 4–9 rows. That last constraint is why curated tables do not use `ON DELETE CASCADE` from `kb_*`.

## Ownership split between knowledge and consumers

Layers 1–9 are the knowledge base. Layer 10 is a consumer’s audit, stored so a result can be reproduced. APIs and HTML reports read layer 9 and write layer 10. They are not sources of allele definitions.
