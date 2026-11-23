# 160. Master architecture overview

Accessed 23 November 2026. This is an architecture specification. It does not create tables, change parsers, ingest sources, or alter a phenotype.

The Genetic Knowledge Base is the product foundation. Reports, APIs, parsers, and deterministic rules are consumers of published knowledge. A genotype string, a markdown cell, or a model score is not a substitute for that knowledge.

## What this specification is

A single target model for genes, sequences, variants, alleles, functions, drugs, evidence, assays, rules, uncertainty, and historical versions. Pharmacogenomics is the domain that current authored text can feed. Diagnostic genetics and WES/WGS review are specified as extensions so they can be added later without redefining the shared objects. They are not authorized interpretations. Document 141 leaves all ten diagnostic use cases out of scope. Document 109 leaves the product decision open.

The model is typed and versioned. Each relationship has one predicate from document 163. A stored fact keeps its kind: molecular identity, functional assignment, statistical association, guideline statement, regulatory citation, internal rule, or human review. Those kinds are not collapsed into one recommendation.

## What was reconciled

Documents 01–152 are on disk. Documents 153–159 are not. Document 161 records the disagreements that change the model, including the open storage choice in document 109, the source-edition rule in document 79, the evidence classes in document 75, and the stale absence notes in documents 120 and 141. Later findings win, and the losing statement stays visible.

## How the pieces fit

| Concern | Specified in |
|---|---|
| Reconciliation | 161 |
| Entities | 162 |
| Relationships | 163 |
| Identity | 164 |
| Evidence and provenance | 165 |
| Core and extensions | 166 |
| Layers and ownership | 167 |
| Deterministic reasoning | 168 |
| PostgreSQL physical design | 169 |
| Current-to-target map | 170 |
| Integrity and publication gates | 171 |
| Queries the model must answer | 172 |
| Implementation order | 173 |
| Completion counts | 174 |

Documents 101–108 remain the representation audit. This point tightens them into one target. It does not reopen which phenotype tokens document 78 permits, which co-gene pairs document 81 admits, or which use cases document 141 marks partial.

## Design choices that keep the model small

- One `AlleleDefinition` covers a star allele, an HLA name at a stated resolution, a suballele, and a named haplotype. A second haplotype type is not added.
- One `Variant` covers substitutions, small indels, and structural variants. The class is an attribute. Breakpoints and affected intervals are required when the class needs them.
- Copy number is an integer on an allele definition or on an observation. The token `xN` is not a value of that integer.
- An activity score is the output of a named rule. It is not an entity and not a score shared by every gene.
- A pathway mention is prose attached to a gene. It is not a clinical relationship.
- `Disease` and `PhenotypeTerm` exist only in the diagnostic extension. No approved disease row is created by this specification.
- External snapshots (CPIC JSON, ClinVar staging, the SQLite gene cache) stay outside curated claims until a review decision says otherwise.

## Runtime boundary

Reasoning is a versioned rule over named inputs. Document 168. If an input is missing, the result is one of the fifteen states in document 65. A missing partner, a missing copy number, or an unread label does not become normal function, a negative HLA type, copy number 2, or a mandatory regulatory statement.

No component of this architecture is a language model. No universal genetic score is defined.

## Physical recommendation

Keep PostgreSQL. Add curated tables beside the current `kb_*` projection. Do not rewrite `kb_groups`, `kb_genes`, `kb_sections`, `kb_genotypes`, `kb_pgx`, or `kb_recommendations` into the curated model. Do not add a graph database. Document 169 states the comparison. Document 109 had left this choice open. Document 161 records the closure.

## What remains undecided

Who may move a rule from draft to reviewed. Whether CPIC or DPWG is the published rule where they disagree on DPYD compounds and on warfarin. Whether diagnostic review ever enters the product. Those three stay open. The model can store both guidelines and can leave the diagnostic extension empty.
