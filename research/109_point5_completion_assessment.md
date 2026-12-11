# 109. Point 5 completion assessment

Accessed 23 November 2026. Point 5 is the knowledge-representation audit. It does not implement a model.

## Current representation

Twelve source files, parsed by header heuristic into genotype rows, pharmacogenomics rows, and free text, then loaded into PostgreSQL as strings and JSON. The interpreter matches genotype strings. It does not represent alleles, phase, copy number, partners, or provenance. Recount this pass: 12 files, 163 numbered sections, 47 gene headers of which 44 are genes. Phenotype-class records remain 203. Literature rows remain 567. The figure 176 was not used.

## Entities

Nine molecular, three functional, four clinical, laboratory states adopted from documents 62 and 65, and provenance adopted from document 79, plus Rule. They are kinds of objects, not tables. A single metabolizer type for every gene was rejected.

## Relationships

Definitional links from variant to allele to diplotype. Functional links from allele to activity value and from diplotype to a phenotype inside one named system. Associative links that a calculator must not execute. Normative rule links, including the ban on filling a missing partner with normal. Document 81 remains the list of which biological pairs exist. This audit does not add pairs.

## Identity gaps

NAT2 legacy names, AHCY Y328C, GC strand, F5 alleles, TP53 protein labels, CYP2D6 `xN` and hybrids, HLA two-field versus sequence, and the false APOE C-allele sentence. No identifier was invented for them.

## Free text

Activity numbers, partner conditions, warnings, label citations, and pathway explanations sit in prose or in undifferentiated cells. Multi-diplotype cells hide more than one genotype. Document 104 says what may become structured and what must stay text so the claim does not get stronger.

## Model, rules, extensibility

The structured model is layers 1 through 6 in document 108: authored text, parse index, curated entities, relationships, versioned rules, published bundle. Rules return a phenotype, a recommendation, an evidence status, and a missing-data state as separate outputs. They do not return a universal score. The core is shared with a future sequence review. Pharmacogenomic classes and disease-review classes are extensions. WES and WGS are assays with declared intervals, as document 89 already requires.

## Integrity and migration

Publication of a rule is blocked by missing identity, contradiction, an unopened label treated as mandatory, or a defaulted partner. Original text is still ingested. Migration is additive and reversible because the markdown is not rewritten. Old reports keep reading old text.

## Decisions that need an explicit approval before any build

- Whether layer 3 is a new store or an extension of PostgreSQL. This audit does not choose.
- Whether the 41 permitted phenotype tokens are the first structured set.
- Whether DPWG or CPIC is the DPYD and warfarin rule when they differ. The audit leaves both stored.
- Whether disease review is in scope at all. Document 89 specifies it only if that product decision is made later.
- Who may change a rule from draft to reviewed. No such person is named here.

No production code, parser, source file, or database was modified.
