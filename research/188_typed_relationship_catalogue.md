# 188. Typed relationship catalogue

Accessed 23 November 2026. Design only. Relationships already admitted in documents 81 and 103 are kept. This catalogue gives them domain, range, and storage. It does not add a biological pair that document 81 did not admit, and it does not turn a pathway into a recommendation.

A relationship is usable by a rule only when its kind is definitional or normative and its required inputs are present. Associative and mechanism relationships are stored so they can be shown. They are not executed.

## Storage rule

High-integrity links have their own tables and foreign keys. A single `edge(type, from, to)` table is rejected: it cannot enforce that a diplotype has two alleles, or that a contraindication cites a drug. The catalogue is still closed. New types require a new table or a new check constraint, not a new string.

Validity period is the source snapshot’s effective interval, not a silent overwrite. Versioning is a new relationship row pointing at new endpoint versions. The old row remains.

## Definitional

| Id | Relationship | Domain → range | Cardinality | Provenance | Kind |
|---|---|---|---|---|---|
| D1 | transcript_of | Transcript → Gene | many to one | Accession release | definitional |
| D2 | protein_of | Protein → Transcript version | many to one | Accession | definitional |
| D3 | interval_on | Interval → Assembly | many to one | FASTA checksum when used | definitional |
| D4 | variant_on | Variant → Interval | many to one per genomic description | Assembly id | definitional |
| D5 | representation_of | Representation → Variant | many to one | Notation source | definitional |
| D6 | variant_defines_allele | Variant → Allele definition | many to many | Definition version. Attribute `role`: defining or supporting. Attribute `phase_role`: in_cis, in_trans, unknown, not_applicable | definitional |
| D7 | alleles_form_diplotype | Two allele definitions → Diplotype | exactly two to one | Phase code required | definitional |
| D8 | copy_number_of | Copy-number observation → Allele or Gene | many observations, one target each | Method id. Integer required | definitional |
| D9 | observation_parses_to | Genotype observation → Diplotype or Variant | one observation, zero or one parse | Parser version. Absence of a parse is a state, not `*1` | operational |

D6 forbids the rule “variant not listed, therefore reference.” A partial definition has an explicit missing-variant list.

## Functional

| Id | Relationship | Domain → range | Cardinality | Kind | Executable |
|---|---|---|---|---|---|
| F1 | allele_has_function | Allele definition → Function assignment | many assignments over time; one current per source snapshot | functional | Only inside the phenotype system that cites that snapshot |
| F2 | diplotype_maps_to_class | Diplotype → Phenotype class | one class per phenotype-system version | normative | Only when preconditions hold |
| F3 | activity_sums_under | Function assignments → one activity total | the alleles of one diplotype, in one system | normative | Only for systems that define a sum. CYP2C9 and CYP2D6 do. SLCO1B1 and VKORC1 do not |

F2 and F3 are not one predicate. A transporter function word is not an activity score.

## Clinical and pharmacogenomic

| Id | Relationship | Domain → range | Cardinality | Kind | Executable |
|---|---|---|---|---|---|
| C1 | gene_disease | Gene–disease assertion → Gene and Disease | one assertion, one pair | clinical validity | Only in the disease extension, and only the zygosity the assertion states |
| C2 | product_acts_on_drug | Gene product → Drug | many to many. Attribute `role`: inactivates, activates, transports, target | mechanism | No |
| C3 | drug_has_outcome | Drug → Outcome | many to many | clinical or regulatory, as the claim class says | No, until a rule cites it |
| C4 | guideline_covers_pair | Source snapshot → Drug and Gene | the guideline’s own pairs | regulatory or guideline | The link is a citation. The rule is separate |
| C5 | pathway_membership | Gene → Pathway | many to many | mechanism | No |
| C6 | independent_risks | Two genotype observations | many pairs | associative | No combined score. F2 and F5 are this |

## Normative rule links

| Id | Relationship | Domain → range | Cardinality | Attributes |
|---|---|---|---|---|
| N1 | rule_requires_input | Rule version → input slot | one version, one or more slots | `required` or `optional` |
| N2 | rule_consumes_output | Rule version → another rule version’s output slot | many | The consumed output’s state must be a class, not a missing state |
| N3 | rule_cites_evidence | Rule version → Evidence passage | one or more | Locator required |
| N4 | rule_emits | Rule version → output slot | one or more | Kind is phenotype, recommendation, evidence_status, missing_state, or explanation |
| N5 | absence_forbids_default | Missing slot → forbidden value | one forbidden value per slot | The forbidden value is `normal`, `reference`, `negative`, or `CN2`, as applicable |
| N6 | assay_permits_rule | Assay capability → Rule version | many | The rule does not run when the capability is false |
| N7 | claim_from_passage | Claim → legacy locator or evidence passage | one claim, one or more passages | Direction: supports or contradicts |

N2 is how TPMT phenotype and NUDT15 phenotype become inputs of one thiopurine rule. The joint rule is not a bag of two single-gene recommendation rows.

N5 is mandatory for every optional and every required slot. It is the stored form of “do not assume normal.”

## Evidence

| Id | Relationship | Domain → range | Kind |
|---|---|---|---|
| E1 | passage_in_source | Evidence passage → Source snapshot | provenance |
| E2 | claim_evidence | Claim → Passage | role and applicability. Many to many |
| E3 | conflicts_with | Conflict → two or more claims or passages | provenance. No winner |
| E4 | assertion_derived_from | Claim → legacy `kb_*` row or markdown locator | operational. The claim does not replace the text |
| E5 | supersedes | New claim or source → older one | provenance. The old row remains |

## Assay

| Id | Relationship | Domain → range | Kind |
|---|---|---|---|
| A1 | version_of_assay | Assay version → Assay | operational |
| A2 | can_detect | Assay version → variant class or named allele | operational. Attribute: detected, not_detected, not_validated |
| A3 | interval_interrogated | Assay version → Interval | operational |
| A4 | difficult_locus | Assay version → Gene | operational. CYP2D6, HLA, PMS2, GBA1 are examples already named in document 91. The row is a warning, not a ban, until the capability says `not_validated` |

A2 with value `not_detected` blocks any rule that requires that class. It does not write a reference allele.

## Direction and time

Every relationship above is stored in one direction. The inverse is a query. Validity is the snapshot interval copied onto the row. A rule version records the snapshot ids it was approved against. A later snapshot does not retarget the old rule.

## What was not added

- An untyped `related_to` predicate.
- A pathway edge that emits a dose.
- A co-membership edge for genes that only share a markdown file.
- A patient-to-gene edge. The patient is not an entity in the knowledge base. Observations arrive as inputs.
- Any pair beyond CG-01–CG-16 and the combinations specified in document 191 from sources those earlier documents already opened.

## Count

Thirty-one relationship types: D1–D9, F1–F3, C1–C6, N1–N7, E1–E5, A1–A4. Nine are definitional, three functional, six clinical or mechanism, seven normative, five evidence, four assay. Only definitional, functional-when-cited, and normative types may change an interpretation result.
