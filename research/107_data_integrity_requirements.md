# 107. Data integrity requirements

Accessed 23 November 2026. These checks are for a future curated layer. They are not implemented. They do not fail the current markdown load. The current load is a display copy of authored text, and this audit does not change it.

## Checks

| Check | Detects | On the current files |
|---|---|---|
| Referential | A diplotype names an allele that has no definition. A rule names a phenotype system that has no class list | Would fail closed star calls and every local metabolizer word without a system |
| Identity | Two variant rows with the same HGVS and version. One rs with two alts stored as one variant | rs6025 and rs1042522 cannot pass as a single alt |
| Duplicate | The same genotype table loaded twice, as with NQO1 and MTHFD1 | Flag as duplicate display, not as two biological facts |
| Required fields | Phenotype rule without source version. Activity value without an allele. Negative result without an interval | Blocks publication of a rule. Does not block storing the original sentence |
| Invalid relationship | 521 genotype linked as a diplotype. `xN` stored as a copy-number integer. Missing partner stored as normal | All three exist as text today |
| Contradiction | Two phenotype values for one diplotype under one rule version. TP53 protein labels. MTHFD1 directions | Unresolved, not auto-merged |
| Version | Rule effective date missing. Transcript version missing on an HGVS coding allele. Workbook date not stored with an activity value | Current text has none of these stamps |
| Nomenclature | Legacy NAT2 name stored as a current core. Y328C stored as Tyr328Asp | Must fail a rename check |
| Orphan | A recommendation row with no drug and no rule. A phenotype with no genotype token | Free-text recommendation blocks are orphans relative to a future rule layer |
| Trace | Interpretation with no claim, or claim with no source | Required before a row is called guideline-backed |
| Input trace | Rule whose required input is not an entity | A rule that reads only a markdown cell fails this |

## What each failure does

| Failure | Ingest the original text | Publish as a rule | Store as information | Human review |
|---|---|---|---|---|
| Duplicate display table | Yes | No | Yes, marked duplicate | No |
| Unparsed genotype string | Yes | No | Yes | Only if someone asks to structure it |
| Contradictory phenotype under one rule | Yes, both wordings | No | Yes, as a conflict | Yes |
| Missing transcript version on a new structured allele | No, for the structured allele | No | The original string may remain | Yes |
| Partner defaulted to normal | No | No | No | Yes. The write is rejected |
| Unsupported phenotype word with no source | Yes | No | Informational only | No, unless a curator requests promotion |
| Unopened FDA citation structured as mandatory | No | No | The citation string may remain | Yes, before any regulatory flag |
| Activity 0.75 written as the current DPYD value | No | No | The July 2026 note may remain labeled unpublished | Yes |

Blocking ingestion means blocking the structured entity, not deleting the markdown. The authored file remains the historical source.

Deterministic validation is a list of these checks with pass or fail. It is not a quality score.
