# 187. Unified knowledge entity model

Accessed 23 November 2026. Design only. No schema was created, no row was migrated, and no clinical class was changed.

## Prerequisites that were actually present

| Requested input | What exists | How this design uses it |
|---|---|---|
| Point 9, source discovery and external integration | No file is titled Point 9. Documents 142–158 match that scope: inventory, authority, licenses, snapshots, mapping, conflicts, update pipeline, priority, and local-first storage. There is no completion assessment after 158. | External bytes stay in the snapshot store from document 158. They are not clinical assertions. |
| Point 10, master architecture and unified data model | Absent. `research/159` through `research/186` are absent. The nearest prior architecture is Point 5, documents 100–109. | This document is the first unified entity model. It adopts 101, 103, 105, and 108. It does not pretend a Point 10 model was already approved. |
| Point 11, integrity restoration and completeness remediation | Absent. Point 7, documents 120–130, audited ingestion and did not repair it. | Point 7 findings are provisional constraints. The live `kb_*` tables are not restored knowledge. |
| Documents 01–158 | Present as the research series through 158, with the numbering gaps of early files (`01`–`19` and later three-digit files). | Cited where a design choice depends on a finding. Unread files were not given new findings. |
| Code | `src/md_parser.py`, `src/migrate_to_pg.py`, `src/interpreter.py`, `src/kb_version/`, `src/cpic_ingest/`, `src/clinvar_ingest/`, `src/html_report.py` | Describe the legacy layer. Not modified. |

Blocked until a later approval: any DDL, any backfill, any rule whose review status would be changed from draft, and any disease-interpretation product decision left open in document 109.

## Principles

The knowledge base is the product foundation. Authored markdown and structured rows coexist. A normalized value never overwrites the source sentence. Every claim that can affect a report has a source, a locator, and an evidence class. Relationships are typed. Missing inputs stay missing. Uncertainty is a stored state. Rules are deterministic and versioned. A mechanism edge cannot fire a recommendation. No model runtime participates in interpretation. A result names the publication id and the rule versions that produced it.

PostgreSQL is the store. A graph database is evaluated in document 197 and is not recommended.

## Layers

Document 108’s six layers remain the compatibility boundary.

```mermaid
flowchart TB
  L1[Layer 1 authored markdown]
  L2[Layer 2 parse index kb_*]
  L3[Layer 3 curated entities]
  L4[Layer 4 typed relationships]
  L5[Layer 5 versioned rules]
  L6[Layer 6 publication bundle]
  L1 --> L2
  L1 --> L3
  L3 --> L4
  L4 --> L5
  L5 --> L6
  L2 -. display only .-> L6
```

Layer 2 stays a projection of the parser. Layer 3 is new and additive. Historical reports keep reading layer 2 and the markdown.

## What counts as an entity

An entity is included only when a current GenomIQ fact or a sourced future use cannot be stored safely as a column on something else. Names the task list suggested are mapped at the end. Several of them are attributes or subtypes, not tables.

Stable identity is the business key. Surrogate keys exist for joins. A new scientific version is a new row, not an update that erases the old one.

## Genetic identity

| Entity | Purpose | Stable identity | Required | Optional | Versioning | Validation |
|---|---|---|---|---|---|---|
| Gene | One HGNC locus | HGNC id | Symbol, status | Previous symbols | Symbol history is a new display row, not a new gene | `MCM6` and `LCT` must not become two genes. The current record is one locus plus an alias |
| Transcript | Versioned RNA sequence | Accession including version | Gene id, biotype | MANE flag | `NM_000110.3` and `.4` are different rows | Versionless `NM_` is rejected |
| Protein | Versioned translation | Accession including version | Transcript id | — | New protein version is a new row | Required when the notation is `p.` |
| Reference assembly | Coordinate system | Name and provider release, e.g. GRCh38 | Accession or FASTA checksum when coordinates are stored | Patch | A new patch is a new assembly | A variant coordinate without an assembly is rejected |
| Genomic interval | A span on one assembly | Assembly, contig, start, end, strand | Those five | Gene id | Coordinates are not edited across assemblies | Half-open or closed must be one convention, recorded on the assembly |
| Variant | One described change | HGVS on one versioned sequence, plus assembly when genomic | Sequence id, HGVS | rs id as a representation, not as the identity | The description is immutable | Two genes that share an rs are two representations until a sequence proves they are one change |
| Variant representation | An alias of a variant | Variant id plus syntax plus text | Syntax: genomic HGVS, coding HGVS, protein HGVS, rs, local token | — | A corrected HGVS is a new representation and a conflict if both stay cited | The local token `C/T` is a representation only when the site is already known. Alone it is not a variant |
| Allele | Named haplotype, star, HLA name, or structural allele | Nomenclature authority, name, and definition version | Gene id, kind | Copy-number behavior | A new defining-variant set is a new definition version | A star string with no definition version may be stored as an unresolved label. It cannot enter a phenotype rule |
| Allele definition | The variant set that defines that version | Allele id plus version | Status: complete, partial, structural-unresolved | Suballele id | Immutable | Defining variants are ordered and marked defining or supporting. An absent defining variant is not reference |
| Diplotype | Two allele versions of one gene plus phase | The two allele-definition ids and a phase code | Gene id, phase: phased, unphased, not_applicable | — | The call is an observation. Definitions are versioned separately | `*1/*17` and `*17/*17` are different diplotypes. A cell that prints both is not one diplotype |
| Genotype observation | What the laboratory sent | Result id, assay version, target | Raw text or VCF allele keys | Parsed diplotype id if the parse succeeds | Observations are immutable | Parse failure stores the raw text and `ambiguous_*`. It does not invent `*1` |
| Copy-number observation | An integer count | Observation id, target allele or gene, method | Integer, method id | Which haplotype is copied | A new measurement is a new row | `xN` is rejected as a value |
| Assay | A named test method | Laboratory assay id | Name | — | — | WES, WGS, and a genotyping panel are different assays |
| Assay version | One validated configuration | Assay id plus version | Build, capability set id | Validation status | A new BED or allele menu is a new version | See document 195 |

Phase is a required attribute of a diplotype, not an entity. A structural allele is an allele whose kind is `structural`. A separate structural-variant table would duplicate allele identity. Breakpoints live on the allele definition and may be null, which forces status `structural-unresolved`.

## Function and phenotype

| Entity | Purpose | Stable identity | Required | Versioning | Constraint |
|---|---|---|---|---|---|
| Function assignment | One source’s function for one allele definition | Allele-definition id plus source snapshot | At least one of: clinical function category, biochemical function category, activity value | A new workbook date is a new assignment. CYP2D6*41 at 0.5 and at 0.25 are two rows | Biochemical and clinical categories may differ, as they do for CYP2C9*3. They are two columns, not two genes |
| Phenotype system | A named, versioned classification | Organization, gene or gene set, version, system kind | Kind: metabolizer, transporter_function, carrier, isoform, activity_bin, other | New guideline bins are a new system | One system does not cover unrelated genes |
| Phenotype class | One legal output of one system | System id plus class code | Display name | Immutable inside the system | VKORC1 has no metabolizer class. SLCO1B1 has no activity score |

Clinical phenotype in the diagnostic sense is not this table. A metabolizer class is not a disease.

## Disease extension

Included because documents 111 and 114 identified gene–disease pairs that must not be stored as pharmacogenetic phenotypes. Not required to publish a CYP rule.

| Entity | Purpose | Identity | Required | Constraint |
|---|---|---|---|---|
| Disease | A named condition | MONDO or an explicit local id when MONDO was not retrieved | Label, id source | Creating a row requires a retrieved source. Local prose is not enough |
| Gene–disease assertion | Validity, inheritance, and zygosity for one pair | Gene, disease, assertion version | Mode of inheritance, zygosity rule, evidence class, source | BRCA2 cancer and BRCA2 Fanconi anemia are two assertions. PCSK9 gain and loss are not one assertion |

Penetrance and expressivity are attributes of an assertion or of a claim: a qualitative statement plus a source. A numeric penetrance table is not an entity. Document 114 records that unbiased penetrance is largely unavailable. A required number would invent precision.

A clinical finding and an HPO term are not entities in the pharmacogenetic core. Document 93 already deferred HPO. They become entities only in the disease extension, and only after the scope decision. Until then a finding is out of scope rather than a dangling table.

## Pharmacogenomics

| Entity | Purpose | Identity | Required | Constraint |
|---|---|---|---|---|
| Drug | The substance a rule names | Stable id. RxNorm if a later snapshot provides it; otherwise a local id tied to the source’s name | Display name | Brand text is not the id |
| Drug class | A source’s grouping | Source snapshot plus class name | — | A rule cites a drug unless the source’s own row is written for the class. Membership does not copy a dose onto every member |
| Outcome | A named endpoint, including an adverse reaction or a response | Outcome id | Kind: response, adverse_reaction, exposure, other | Not a recommendation |
| Pathway | A descriptive membership | Pathway id from a named source, or a local id marked `local_unreviewed` | — | No rule may traverse a pathway edge to a dose |

Drug–gene relationship, dosing recommendation, contraindication, monitoring, and clinical action are not entities. They are relationship types or rule-output kinds. Making each a table would store the same if-then four times.

## Evidence and governance

Adopted from document 79 and document 158. Not redesigned.

| Entity | Role |
|---|---|
| Source | Citable work. A new edition is a new source, linked as successor |
| Source snapshot | The bytes and checksum actually held. Document 158 |
| Claim | One immutable checkable statement. This is the knowledge assertion |
| Evidence passage | The source’s locator and its own strength words. No universal score |
| Claim–evidence link | Supports, contradicts, context, superseded_by, secondary_pointer |
| Conflict | Two or more claims or passages. Unresolved stays unresolved |
| Party | A reviewer identity. No clinical authority is implied by the row |
| Review decision | Draft, reviewed, or rejected, by a party, on a claim or a rule version. Nothing in this design is set to reviewed |

Evidence classification is an attribute of the claim: mechanism, functional_experiment, statistical_association, clinical_study, guideline, regulatory_label, internal_operation. Document 192.

## Rules and results

| Entity | Purpose | Identity | Required |
|---|---|---|---|
| Rule | Stable intent, e.g. “CYP2C9 diplotype to CPIC metabolizer” | Rule id | Gene or drug scope, non-goals |
| Rule version | The executable text | Rule id plus version | Preconditions, inputs, conditions, outputs, missing-data behavior, evidence refs, status |
| Rule input | A required or optional slot | Rule version plus slot name | Type, missing behavior |
| Rule output | A labeled result slot | Rule version plus slot | Kind: phenotype, recommendation, evidence_status, missing_state, explanation |
| Interpretation result | One evaluation | Publication id, rule-version ids, input observation ids, output payload | Must be reproducible from those ids |
| Publication | The bundle a report cites | Publication id | Entity versions, rule versions, snapshot ids, parent publication |
| Audit event | Who changed a publication or a review state | Event id | Actor, action, target, time. Already sketched by `kb_audit` |

A rule dependency is a typed link from one rule version to another rule’s output. It is specified in document 188, not as a free edge.

## Provenance required on every curated row

Source snapshot id or an explicit `local_unreviewed` flag. Locator: file, heading, and row, or external table and row. Evidence class when the row can be read as a conclusion. Created-in publication. Rows with `local_unreviewed` cannot be referenced by a rule version whose status is reviewed.

## Names that are not new entities

| Requested name | Disposition |
|---|---|
| Star allele, haplotype | Allele kinds |
| Allele definition | Its own versioned entity, above |
| Genotype | Genotype observation. A printed diplotype is not an observation until a result says so |
| Structural variant | Allele kind `structural` |
| Phase relationship | Diplotype attribute, plus a definitional link when two variants are in cis inside one allele |
| Molecular function | Claim of class mechanism, or a function assignment |
| Metabolizer phenotype, transporter phenotype | Phenotype classes in different systems |
| Enzyme activity | Column on function assignment |
| Clinical phenotype, clinical finding | Disease extension. Not in the PGx core |
| Inheritance model | Attribute of a gene–disease assertion |
| Penetrance, expressivity | Statement on that assertion. Not a numeric entity |
| Drug-gene relationship | Typed relationship |
| Pharmacological pathway | Pathway entity, non-executable |
| Dosing recommendation, contraindication, monitoring, clinical action | Rule output kinds |
| Guideline, regulatory label, publication | Source types, plus evidence passage |
| Evidence strength | The source’s own words on the passage. Not a GenomIQ score |
| Knowledge assertion | Claim |
| Deterministic rule, condition, output, dependency, required input | Rule version and its child rows |
| Missing input | Output state, document 194. Not a stored genotype |
| Applicability condition | Attributes on the claim–evidence link and on the rule version |
| Knowledge version | Publication |

## Count

Thirty-four entity kinds are specified: 13 genetic and assay, 3 function and phenotype, 2 disease-extension, 4 pharmacogenomic, 7 evidence and review, 5 rule and publication. Legacy `kb_*` tables are a seventh layer of storage, not members of this count. Typed relationships are counted in document 188.

## Illustrative shape

This is not a migration.

```sql
-- identity
CREATE TABLE gene (
  id bigint PRIMARY KEY,
  hgnc_id text UNIQUE,
  symbol text NOT NULL,
  CONSTRAINT gene_symbol_not_identity CHECK (hgnc_id IS NOT NULL OR symbol IS NOT NULL)
);

CREATE TABLE allele_definition (
  id bigint PRIMARY KEY,
  allele_id bigint NOT NULL,
  version text NOT NULL,
  status text NOT NULL CHECK (status IN ('complete','partial','structural_unresolved','label_only')),
  UNIQUE (allele_id, version)
);
-- label_only cannot be referenced by a phenotype rule (enforced with the rule input check)
```

## Open decisions

- Whether layer 3 is a new PostgreSQL schema beside `kb_*` or another database. Document 109 left this open. This design assumes the same PostgreSQL instance and a separate schema, because document 158 already does. A second server is not justified.
- Whether disease tables are created empty before the scope decision. Recommendation: create them only when the first sourced assertion is approved. The model names them so the PGx tables do not grow a disease column in the meantime.
- The drug identifier system. RxNorm was not retrieved. Local ids are allowed and must not be presented as RxNorm.
