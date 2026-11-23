# 108. Migration and compatibility

Accessed 23 November 2026. No migration is performed. A full rewrite is not required.

## Layers, kept separate

| Layer | Today | Future role |
|---|---|---|
| 1. Source files | `data/group*.txt` | Remain the authored text. Not rewritten by a parser |
| 2. Parsed intermediate | JSON from `md_parser.py` | Remain a display index. Not the curated model |
| 3. Normalized entities | Not present, except gene headers and raw rows | New layer. Alleles, variants, and phenotypes that pass document 107 |
| 4. Curated relationships | Research documents only | Edges from document 103, each with a source |
| 5. Rules | Not present | Document 105 objects, draft until reviewed |
| 6. Published version | `kb_version` ledger exists and does not snapshot alleles | A published bundle lists entity versions and rule versions. It does not replace layer 1 |

PostgreSQL `kb_*` tables stay a projection of layer 2. They should not be altered in place into layer 3. SQLite `genes.sqlite` stays an external-annotation cache. It is not the knowledge base.

## Incremental order

1. Leave every source file and every report readable exactly as now.
2. Add structured records only for identities that documents 55 and 102 already call unambiguous. Do not add Y328C, `*6A`, GC isoforms, or F5 T as resolved alleles.
3. Split multi-diplotype cells only as new entities linked back to the original row. The original cell stays.
4. Attach activity values and phenotype classes only where document 78 permits the use.
5. Write rules only for the set in document 105. Each rule points at the original locator and the guideline row.
6. Publish a version by listing those ids. Historical local words, including CYP2C9 `*2/*2` as poor, remain queryable as the old claim.

Reports that quote the markdown keep quoting the markdown. A report that wants a structured phenotype must say which rule version it used and must be able to show the older text beside it. That is the compatibility requirement. It does not require the old interpreter to understand alleles.

## What not to migrate automatically

The 567 association rows. FDA citation cells. Nickname phenotypes. The folate interaction table. HapB3 at 0.75. Any `xN` ultrarapid label. Any default that a missing gene is normal.

Those strings move forward only as linked original text.

## Rollback

Because layer 1 is untouched, rollback of layer 3 is dropping or unpublishing the new ids. It is not a restore of the markdown. The markdown was never the thing being migrated.
