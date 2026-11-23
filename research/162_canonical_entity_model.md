# 162. Canonical entity model

Accessed 23 November 2026. An entity is a kind of object with its own identity and lifecycle. It is not a commitment that a table has already been created. Attributes below are the target shape. Document 161 RC-22 records how this list relates to document 101.

Twenty shared entities, five pharmacogenomic entities, and two diagnostic entities. The diagnostic pair is specified so a later extension does not invent a parallel gene or variant. No diagnostic row is approved.

## Shared core

### E-01 Gene

Locus in the HGNC sense. Stable identity is an internal id. The preferred external key is the HGNC id once it is copied from a retrieved release. The symbol is a display value. NCBI Gene and Ensembl gene ids are cross-references on E-08. Required: internal id, record status (`authored_local`, `reference_only`, `unresolved`). Optional: current symbol, full name. One MCM6 record carries the LCT alias. A `## ГЕН n.5` supplement header is not a gene. Versioning: a symbol change adds an alias. A locus split is a new gene plus a supersession note. Core.

### E-02 GenomeAssembly

A named coordinate system, including a mitochondrial sequence build when one is pinned. Required: name and version (`GRCh37`, `GRCh38`, or a later pin). Two assemblies are different entities. A lift is a claim, not an identity merge. Core.

### E-03 GenomicRegion

A half-open or otherwise explicitly bounded interval on one assembly and one contig, with strand. Required: assembly id, contig, start, end, strand, bound convention. Optional: cytogenetic label. Coordinates are not reused across assemblies. Core.

### E-04 ReferenceSequence

A versioned accession. `sequence_kind` is `genomic`, `transcript`, `protein`, or `mitochondrial`. Required: namespace (`RefSeq` or `Ensembl`), accession including version, kind. NM_000110.3 and NM_000110.4 are different rows. A protein row records the transcript version it was translated from. MANE status is an assertion about a pair, valid for one MANE release, not a reason to delete the other transcript. Core.

### E-05 Variant

One allele of sequence change, described on one reference sequence. Required: variant class (`snv`, `indel`, `structural`), the reference sequence, and a normalized description (HGVS on that version, or a structural description with breakpoints or a named event). Optional: assembly region when the description is genomic. dbSNP rs id, ClinVar variation id, and ClinVar allele id are E-08 cross-references. One rs id with two alternate alleles is two variants. A structural variant uses this entity. Its breakpoints are required before it can define an allele. Core.

### E-06 AlleleDefinition

A named set of variants on one gene, at one definition version. This is the star allele, the HLA name, the suballele, and the haplotype. Required: gene, definition version, nomenclature source version, and either a variant set or the status `definition_unretrieved`. Optional: parent allele id for a suballele, integer copy count when the definition itself is a multiplication, HLA resolution (`two_field`, `full_sequence`, or `unresolved`). The name `*6A` without a retrieved core is stored with status `legacy_unresolved`. `*15:02` stores resolution `two_field` and does not acquire a four-field sequence by default. Core identity. Function of the allele is E-21 or E-22, in the pharmacogenomic extension.

### E-07 DiplotypePattern

Two allele definitions of one gene, plus a phase requirement (`phased`, `unphased_allowed`, or `not_applicable`). Required: both allele ids and the phase requirement. Order is normalized so `*1/*2` and `*2/*1` are one pattern when the source treats them as unordered, and two patterns when the source distinguishes them. A markdown cell that lists several diplotypes is not one pattern. The pattern can exist with no drug. Core.

### E-08 ExternalIdentifier

A namespaced identifier attached to one entity version. Required: entity type, entity id, namespace, value, and status (`preferred`, `cross_reference`, `alias`, `ambiguous`, `unresolved`, `retired`). An rs id is never the primary key of E-05. An ambiguous value, such as F5 `T` at rs6025, stays `ambiguous` and does not fill HGVS. Core.

### E-09 Source

The citable work: a paper, a guideline family, a regulatory label, a reference database, or a local synthesis. Required: title, organization or authors, source type, and inspection summary. Optional: DOI, PMID, URL. A new edition does not reuse this row as its byte container. That is E-10. Core. See document 165.

### E-10 SourceVersion

One retrieved edition. Required: source id, version label or an explicit `version_unknown`, retrieval timestamp, inspection status (`full_text`, `extract`, `abstract`, `inaccessible`, `secondary_only`), and either a checksum or the flag `checksum_absent`. Optional: successor version id, retraction flag and date. Bytes are immutable. A later retrieval is a new row. Core.

### E-11 EvidenceItem

The source’s own statement. Required: source version, locator inside that version (table, page, row, or accession), quotation or bounded paraphrase, and the source’s own rating in the source’s words when it printed one. No universal score. A CPIC strength and a ClinPGx level stay in this rating field and are not compared by arithmetic. Core.

### E-12 Claim

One checkable internal statement. Required: stable id, claim class from document 75 (A–G), short text, intended use (`identity`, `function`, `phenotype`, `association`, `recommendation`, `warning`, `pathway`, `laboratory_limit`), and status (`draft`, `historical`, `superseded`). Optional: gene, allele, drug, outcome. A paragraph with two statements is two claims. Text is immutable. A correction is a new claim. Core.

### E-13 Conflict

Two or more claims or evidence items that disagree. Required: member ids, kind (`factual`, `nomenclature`, `methodological`, `population`, `temporal`, `interpretive`), status (`unresolved`, `version_identified`, `local_only`). A conflict does not delete a member and does not pick a winner. Core.

### E-14 ReviewDecision

A human decision about a claim, a conflict, or a rule. Required: timestamp, role, scope, outcome (`confirmed`, `challenged`, `not_reopened`, `accepted`, `rejected`, `deferred`). No personal name is required. Absence of a row means there is no approval. The access dates of this research project are review events with outcome `not_reopened` unless a document records a decision. None of Q-01–Q-16 has an acceptance row. Core.

### E-15 AssayDefinition

A laboratory method at one version. Required: assay id, version, and the gene and variant-class menu it validates. Optional: sample types it is validated for. WES and WGS are assays. The words do not grant CYP2D6, HLA, or repeat capability. A new version does not inherit another version’s intervals. Core. Patient results are E-19.

### E-16 AssayInterval

One validated interval or a declared gap for one assay version. Required: assay version, region or sequence interval, and role (`interrogated` or `known_gap`). A capture region and an interrogated interval are this entity. The role says which. A negative call is allowed only inside an `interrogated` interval of a class the assay claims. Core.

### E-17 RuleVersion

One immutable version of a deterministic rule. Required: rule id, version, status (`draft`, `reviewed`, `rejected`), source version, required inputs, optional inputs, preconditions, closed input combinations, and the non-outputs. Outputs are typed and optional as a set: phenotype, recommendation, evidence status, missing-data state, explanation. Status begins as `draft`. Nothing in the current research is `reviewed`. A rule cites claims. It does not replace them. Document 105 is the shape. Core shell. Pharmacogenomic and diagnostic rules are versions whose inputs and outputs belong to one extension.

### E-18 PublicationBundle

A published set of entity versions and rule versions. Required: bundle id, parent bundle or an explicit root, published timestamp, and the membership list. This is the knowledge publication, not a journal article. A journal article is E-09. Historical bundles stay queryable. `kb_current` may point at one bundle. Core.

### E-19 GenotypeObservation

A laboratory result, not a definition. Required: opaque sample token, test id, assay version, and either a variant call, an allele call, a diplotype call, or a failure. Optional: integer copy number, phase flag, quality metrics that the assay itself defines. An observation may cite an allele definition only when the observed variants satisfy that definition, including phase and copy number. A 521 genotype stays a variant observation. It does not become `*1/*5` or `*15`. Core, in the audit layer rather than in curated knowledge. No patient name, date of birth, or medical-record number is a field.

### E-20 RuleExecution

One run of one rule version on one set of observations. Required: rule version, publication bundle, input observation ids, and each output actually emitted, including a missing-data state when calculation stops. The explanation lists the inputs and the table row. It does not add a clinical argument. Executions are append-only. Core audit.

## Pharmacogenomic extension

These entities are required for drug-gene interpretation. They are not required to store a gene or a variant.

A function system is a namespace, not an entity: a name and a version on E-21 and E-23. Examples are the CPIC CYP2C19 metabolizer bins at a named guideline version, and the CPIC SLCO1B1 transporter function labels in the 2022 table. One enum for all genes is refused.

### E-21 FunctionCategory

A label inside one function system version. Required: system name, system version, label. Examples that must stay distinct: normal, decreased, no function, increased, uncertain function, and the SLCO1B1 words that the 2022 table actually uses. Local “intermediate” for SLCO1B1 is not a member of that set. Pharmacogenomic extension.

### E-22 ActivityValue

A number assigned to one allele definition by one source version. Required: allele definition version, source version, numeric value. CYP2D6*41 at 0.5 and at 0.25 are two rows. The unpublished DPYD 0.75 note can be stored only with its unpublished source and must not be marked current. The sum that produces an activity score is rule logic inside E-17, not this entity. Pharmacogenomic extension.

### E-23 PhenotypeDefinition

The output class of one rule system. Required: system name, system version, class name. Metabolizer, transporter function, HLA carrier, and APOE isoform are different systems. The class does not require a drug. VKORC1 has no metabolizer phenotype definition. Pharmacogenomic extension.

### E-24 Drug

A substance a rule can name. Required: internal id. Optional: display name, ingredient key from a retrieved terminology. Brand text is display. A drug class is an optional display grouping. Rules attach to the drug, not to the class. The three statin contexts stay three rule families. Pharmacogenomic extension.

### E-25 Outcome

A named endpoint in an association or a guideline row. Required: internal id and a definition tied to a source version. Optional: drug, population. An outcome is not a diagnosis. Pharmacogenomic extension. Most of the 567 rows do not yet have an outcome row, because the papers were not opened.

## Diagnostic extension, unpublished

### E-26 Disease

A condition with an external disease identifier once a nomenclature release is pinned. Required before any future validity row: identifier namespace and version. No row is approved now. Local words such as a TP53 hotspot name are not this entity.

### E-27 PhenotypeTerm

An HPO term, or a later phenotype-ontology term, pinned to a release. Required: ontology, term id, release. A floating PURL is not a release. Document 150. No term list is loaded by this specification.

Inheritance, zygosity, and phase requirements are attributes of a future gene–disease relationship (R-16) and of observations. They are not extra entities. A diagnostic result class is a controlled output of a future rule, using the vocabulary in document 97, and is not a new entity.

## Reference vocabulary, not an entity

The fifteen missing-data states in document 65 are a closed code list: `not_tested`, `not_covered`, `no_call`, `low_quality`, `ambiguous_variant`, `ambiguous_diplotype`, `phase_unknown`, `copy_number_unknown`, `structural_variant_unresolved`, `partner_gene_missing`, `clinical_input_missing`, `evidence_conflict`, `rule_not_available`, `not_applicable`, `indeterminate`. A code may be emitted by E-17 or E-20. The code list is not a table of patient facts. Document 83’s twenty input situations remain situations that emit those codes. They are not additional clinical states.

## Evaluated and not given an entity

| Candidate | Disposition |
|---|---|
| Haplotype, suballele | E-06 |
| Structural variant | E-05 with class `structural` |
| Copy-number state | Integer on E-06 or E-19. `xN` cannot be stored there |
| Activity score | Output of E-17 |
| Molecular function, biological pathway | Class A claim text. No executable entity |
| Drug class | Display grouping on E-24 |
| Condition | Use E-26 or E-25. No third type |
| Guideline, regulatory label, journal publication | E-09 and E-10, distinguished by source type |
| Panel | Composition of E-16 rows under one E-15 |
| Quality metric | Attributes of E-19, using the assay’s own thresholds |
| Test result | E-19 |
| Parser group, markdown section | Layer 2 locators |
| Patient | Not stored. Context gates are preconditions on E-17 |
| Universal evidence score, polygenic score | Refused. No polygenic method was retrieved |

## Validation constraints that apply to every entity

An entity version that is a member of a publication bundle is immutable. A later correction inserts a new version and a supersession link. External snapshots may be reloaded under their own version. That reload is not a supersession of a claim. A claim without at least one evidence link may be stored as draft. It is not eligible for a bundle that presents it as guideline-backed.
