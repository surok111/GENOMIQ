# 170. Current-to-target mapping

Accessed 23 November 2026. Nothing in this map is executed. The map is additive. Original authored files and any historical published bundles stay. No drop of a clinical table is proposed.

Layer names refer to document 167.

| Current component | What it is today | Target disposition | Notes |
|---|---|---|---|
| `data/group1_detox.txt` through `data/group9_VKORC1.txt` | Layer 1 authored text. 12 files | Keep | Not rewritten by a parser. Checksums become layer 1 identity when a later job records them. The hashes already noted in document 11 remain the anchors until they are recomputed |
| `src/md_parser.py` | Header heuristic into genotype, pharmacogenomics, and other | Keep as the layer 2 producer | A later parser change is a new parser version. It is not part of this specification. Discarded tables stay discarded until such a change is reviewed |
| `data/parsed_knowledge_base.json` and `data/parsed_knowledge_base_clean.json` | Layer 2 snapshots | Keep as compatibility artifacts | They are not the curated model. Bold stripping in cleanup is a recorded transformation, not a claim edit |
| `kb_groups` | One file, intro, interactions JSON | Retain as a layer 2 projection | The interactions JSON is not promoted to relationships |
| `kb_genes` | Header text. 44 rows. Symbol is display | Retain as a projection. Extend only by a later locator link from a curated gene | Do not treat `gene_name` as an HGNC id. Do not add the supplement headers as genes |
| `kb_sections` | 176 parser sections | Retain | 163 column-0 headers remain a separate count. The FUT2 attachment of group 3 supplements stays in this table and is flagged, not silently repaired |
| `kb_genotypes` | 291 text rows | Retain as quotations | A structured diplotype is a new entity linked by locator and hash. The cell is not split in place. Serial `id` is not a foreign key |
| `kb_pgx` | 497 stored association or drug rows | Retain as quotations | Not the 567. The 70 unloaded rows stay in the files. No row becomes an association claim by this map |
| `kb_recommendations` | 583 free-text bullets | Retain as quotations | A bullet is not a rule. The report sentence that is absent from the source is not added to this table |
| `clinvar_staging` | Pathogenic and likely pathogenic summary rows, one variation id, GRCh38 preferred | Keep as layer 3 | Extend later with an explicit snapshot id and checksum if a reviewed ingest stores them. Do not copy rows into claims. Do not drop the GRCh37 coordinate from the curated model just because staging did |
| `cpic_guideline`, `cpic_recommendation`, `cpic_drug_sync` | API snapshots | Keep as layer 3 | A rule may cite them only after a source version with a checksum or a dumped file exists. A live paged read is not that version |
| `pending_changes` | Review queue for ClinVar and CPIC | Extend in a later design so a decision can point at a claim id | Keep the current queue. `auto_accepted` stays a staging status. It does not become E-14 |
| `kb_version`, `kb_current` | Publication pointer. Kinds `baseline`, `publication`, `rollback` | Extend as the pointer to layer 9 | Keep existing rows. A curated bundle is a new publication. It does not rewrite a baseline row |
| `kb_snapshot_entity` | JSON payload for six entity types | Retain for the layer 2 projection | Alleles are not forced into the current check constraint. A later migration may add types. This specification does not run it |
| `kb_published_record` | External record present or absent in a version | Keep for layer 3 history | Curated membership is `gk_bundle_member` in the target design. The two histories stay linked by bundle id, not merged into one payload |
| `kb_audit` | Actions on a version | Extend to record layer 9 and layer 10 events | Existing audit rows stay |
| `src/interpreter.py` `KNOWN_VARIANTS` | A static dictionary used to match stars | Deprecate as an authority. Retain as a compatibility aid until a bundle contains the same definitions | The dictionary is not an allele-definition source. It is not deleted by this map |
| `src/interpreter.py` string match | Layer 10 consumer of layer 2 text | Retain as the compatibility interpreter | A structured result, when one exists, must name its rule version and must be able to show the older cell beside it |
| `data/genedb/genes.sqlite` | External annotation cache: genes, OMIM, ClinVar summaries, ClinPGx annotations and labels | Retain as layer 3 cache | Not the knowledge base. OMIM text is not an approved redistribution. The 80-annotation cap is a client limit, not completeness |
| Research documents 01–152 | Audits and this specification | Keep as class G sources | They can be cited as review events. They are not phenotype rules |
| Reports under `reports/` | Rendered output | Keep | Not migrated into the knowledge base |

## Compatibility projection

The six `kb_*` tables remain the projection that today’s interpreter and HTML report can read. A future report that wants a structured phenotype reads the publication bundle and still has a path back to the cell through the locator. Old reports keep reading old text. That is the compatibility requirement from document 108.

## What is not migrated automatically

The 567 association rows as claims. FDA citation cells as regulatory statements with a force. Nickname phenotypes. The folate combination table as a rule. HapB3 at 0.75 as the current activity. Any `xN` ultrarapid label. Any default that a missing gene is normal. Y328C, NAT2 `*6A`, GC isoforms, and F5 `T` as resolved alleles.

Those strings move forward only as linked original text.

## Reversibility

Layer 1 is untouched, so removing a draft curated row does not restore or damage the markdown. Unpublishing a bundle moves `kb_current` to the parent bundle. It does not delete the unpublished bundle’s rows, so the act can be reversed by a later publication. Dropping the six layer 2 tables and reloading them from JSON remains possible only while curated tables do not cascade from them.

## Destructive steps that are refused

Replacing PostgreSQL. Rewriting `kb_genotypes` into allele rows. Deleting the local CYP2C9 poor-metabolizer sentence in order to store the 2020 label. Merging CPIC and DPWG into one rule. Loading ACMG secondary-finding genes as if scope had been accepted. Pointing curated foreign keys at serial ids.
