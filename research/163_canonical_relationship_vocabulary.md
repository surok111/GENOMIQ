# 163. Canonical relationship vocabulary

Accessed 23 November 2026. Thirty-two predicates. Each one has a subject type, an object type, and a meaning. A sentence that mentions two genes is not a relationship. A shared pathway is not a relationship. Membership of two genes in one parser group is not a relationship.

Document 81 remains the census of which concrete pairs were found. This file does not add pairs. An edge is stored only when its predicate is in the table and its evidence requirements are met. Associative predicates are retrievable and are not executed.

Cardinality is stated from the subject. “Temporal” means the edge belongs to a version and is not rewritten in place.

## Definitional, shared core

| Id | Subject | Predicate | Object | Cardinality | Direction | Required attributes | Preconditions | Evidence | Temporal | Scope |
|---|---|---|---|---|---|---|---|---|---|---|
| R-01 | ReferenceSequence | `of_gene` | Gene | many sequences, one gene | sequence to gene | kind | Sequence version present | Identity source, or status `unresolved` | Versioned with the accession | Core |
| R-02 | ReferenceSequence | `translates_to` | ReferenceSequence | one protein version per transcript version | transcript to protein | both versions | Kind is transcript and protein | The translation source | The pair is version-specific | Core |
| R-03 | Gene | `contains_region` | GenomicRegion | many to many | gene to region | role of the region | Assembly stated | A coordinate source | Coordinates belong to one assembly | Core. Overlap is allowed |
| R-04 | GenomicRegion | `on_assembly` | GenomeAssembly | many regions, one assembly | region to assembly | contig and bounds | None beyond the assembly pin | The assembly release | A lift is a different region | Core |
| R-05 | Variant | `described_on` | ReferenceSequence | many variants, one sequence per description | variant to sequence | HGVS or structural description | Accession includes version | The description’s source | A new accession version is a new description | Core. This is the primary molecular identity |
| R-06 | Variant | `located_in` | GenomicRegion | many variants, one region per genomic description | variant to region | assembly | R-05 exists when the variant is also described on a sequence | Coordinate source | Assembly-specific | Core |
| R-07 | Variant | `affects_transcript` | ReferenceSequence | many to many | variant to transcript | consequence term if known | Transcript version | A mapping claim | Mapping version | Core. Consequence is not pathogenicity |
| R-08 | Variant | `changes_protein` | ReferenceSequence | many to many | variant to protein | protein change if stated | Protein belongs to the transcript by R-02 | A mapping claim | Mapping version | Core |
| R-09 | AlleleDefinition | `defined_by` | Variant | many variants, one allele; one variant, many alleles | allele to variant | zygosity inside the definition, phase role | Definition version retrieved, or the allele status is `definition_unretrieved` and this edge is absent | Nomenclature source | Definition version | Core. A star is not asserted without this edge or an explicit unretrieved status |
| R-10 | AlleleDefinition | `specializes` | AlleleDefinition | many suballeles, one parent | child to parent | resolution | Parent is coarser | Nomenclature source | Definition version | Core. HLA four-field to two-field, PharmVar suballele to core |
| R-11 | DiplotypePattern | `includes` | AlleleDefinition | exactly two alleles | pattern to allele | phase requirement, allele order rule | Both alleles identified | The nomenclature that forms the pair | Allele versions | Core |

## Functional, pharmacogenomic extension

| Id | Subject | Predicate | Object | Cardinality | Direction | Required attributes | Preconditions | Evidence | Temporal | Scope |
|---|---|---|---|---|---|---|---|---|---|---|
| R-12 | AlleleDefinition | `has_activity_value` | ActivityValue | many values over time; one current value per source version | allele to number | numeric value | Allele definition retrieved | The table that printed the number | Source version. 0.5 and 0.25 both remain | PGx. Not a phenotype |
| R-13 | AlleleDefinition | `has_function_category` | FunctionCategory | one category per system version | allele to label | system and version | The system’s own label list | The table | System version | PGx |
| R-14 | DiplotypePattern | `maps_to_phenotype` | PhenotypeDefinition | many patterns, one class per rule version | pattern to class | rule version id | Preconditions of that rule hold, including tested sites and phase | The guideline row | Rule version | PGx. This edge is normative. A local word without a rule version is a claim, not this edge |

R-14 is not one shared predicate with a single output type. The CYP2C9 score map, the CYP2C19 table, the CYP2D6 thresholds, the SLCO1B1 diplotype table, the NAT2 table, the TPMT table, and the APOE isoform pairing are separate rule versions. They may all use this predicate. They do not share a class list.

## Clinical and biological

| Id | Subject | Predicate | Object | Cardinality | Direction | Required attributes | Preconditions | Evidence | Temporal | Scope |
|---|---|---|---|---|---|---|---|---|---|---|
| R-15 | Gene | `response_involves_drug` | Drug | many to many | gene to drug | direction if known: substrate, inhibitor target, transporter, HLA risk | None for storage | A source that names the pair | Source version | PGx. Descriptive. A rule may not fire from this edge alone |
| R-16 | Gene | `validity_for_disease` | Disease | many diseases per gene, and the reverse | gene to disease | inheritance, zygosity requirement, validity label in the source’s words | Disease id pinned. Extension in scope | A validity source that was opened | Curation release | Diagnostic extension. Separate rows for different diseases of one gene |
| R-17 | Variant or AlleleDefinition | `associated_with_outcome` | Outcome | many to many | variant to outcome | effect measure only if the paper states it | Paper opened | The study | Study version | PGx or diagnostic. Associative. The 567 rows are not this edge until they are read |
| R-18 | Claim | `supported_by` | EvidenceItem | many to many | claim to evidence | applicability | None | The item | Evidence version | Core |
| R-19 | Claim | `contradicted_by` | EvidenceItem | many to many | claim to evidence | applicability | A contradiction does not delete R-18 | The item | Evidence version | Core |
| R-20 | Claim | `derived_from_locator` | Layer-2 locator or source locator | one or more locators | claim to text | file, orders, content hash, or source version plus locator | The bytes still match the hash, or the mismatch is flagged | The quotation | Hash | Core |
| R-21 | Claim | `supersedes` | Claim | many successors, one predecessor per link | new to old | reason | The old claim remains | Review decision | Supersession date | Core |
| R-22 | Conflict | `involves` | Claim or EvidenceItem | two or more members | conflict to member | kind and status | At least two members | The members themselves | While unresolved | Core |

## Rules, assays, publication

| Id | Subject | Predicate | Object | Cardinality | Direction | Required attributes | Preconditions | Evidence | Temporal | Scope |
|---|---|---|---|---|---|---|---|---|---|---|
| R-23 | RuleVersion | `consumes` | A typed input | one or more | rule to input | required or optional | Optional absence is not a reference value | The table that names the input | Rule version | Core shell |
| R-24 | RuleVersion | `requires_precondition` | A named condition | zero or more | rule to condition | the condition and the failure code if it fails | The condition is explicit | The same table | Rule version | Core. Includes partner present, sites tested, phase known, copy number an integer, covariates present |
| R-25 | RuleVersion | `produces` | A typed output | one or more labeled outputs | rule to output | output kind | Inputs and preconditions hold, or the output is a missing-data state | The table row | Rule version | Core. Kinds stay distinct |
| R-26 | RuleVersion | `cites` | Claim | one or more | rule to claim | role of the claim | The claim is not only a neighboring sentence | Claim evidence | Rule version | Core |
| R-27 | AssayDefinition | `interrogates` | AssayInterval | one or more | assay to interval | role interrogated or gap | Version stated | The validation record | Assay version | Core |
| R-28 | AssayDefinition | `detects_class` | A variant class | zero or more | assay to class | class and gene | The validation says so | The validation record | Assay version | Core |
| R-29 | AssayDefinition | `cannot_reliably_detect` | A variant class | zero or more | assay to class | the limitation | Stated by the validation or by document 91 for a method that has not been validated here | The record that states the limit | Assay version | Core. A negative is refused for that class |
| R-30 | PublicationBundle | `contains_version` | Any published entity version or rule version | many members | bundle to member | member hash | Publication gates in document 171 passed | The review that accepted the bundle | Immutable after publish | Core |
| R-31 | SourceVersion | `succeeds` | SourceVersion | one successor chain | newer to older | what changed, if known | Both versions retained | The publisher’s version note | Edition date | Core |
| R-32 | GenotypeObservation | `reported_under` | AssayDefinition | many observations, one assay version | observation to assay | sample and test tokens | Assay version known | The laboratory submission | Observation time | Audit. Not curated knowledge |

## Normative constraint, stored as R-24 rather than as a gene–gene edge

When a rule’s table uses a second gene, R-24 names that gene as required. If the observation is absent, R-25 emits `partner_gene_missing` for the output that needed the partner. The index gene’s own phenotype, if it has a separate rule, is a different rule version. TPMT phenotype and the thiopurine dose are that split. There is no predicate `absence_means_normal`.

## Predicates that are not in the vocabulary

- `in_pathway_with`. Class A text may be stored on a claim.
- `metabolizes`, as an executable edge. R-15 can record that a source calls a gene a metabolizing enzyme. Execution waits for R-25.
- `same_file_as`, `same_parser_group`, `mentioned_in_same_paragraph`.
- `evidence_weight` or any numeric edge.
- A combined F2 plus F5 score, a folate-gene sum, a GSTM1 plus GSTT1 phenotype, a CYP3A4 or HMGCR statin recommendation, and HLA-A as a phenytoin input. Document 82 records these as examined and not promoted. They are not given predicates.

## Domain scope rule

A pharmacogenomic rule may traverse R-01 through R-15 and R-18 through R-32. It may not traverse R-16. A future diagnostic rule may traverse R-16 and R-17. It may not read a metabolizer class as a diagnosis. HFE may have R-09 genotype edges in the core and, later, an R-16 row in the diagnostic extension. Those edges do not imply each other.
