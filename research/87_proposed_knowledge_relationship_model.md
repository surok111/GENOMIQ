# 87. Proposed knowledge relationship model

Accessed 23 November 2026. Research only. This is a conceptual model for deterministic, auditable reasoning. It is not a database schema, not a runtime engine, and not an instruction to migrate PostgreSQL or the clean JSON.

Documents 05 and 14 already proposed sources, statements, evidence classes, conflicts, and reviews. Document 26 ordered the knowledge categories F1 through F10. Document 62 specified laboratory inputs. Document 65 named failure states. This document adds the relationship layer those records need: typed edges, preconditions, missing-data states, derived results, versions, and revalidation. It does not replace them.

No component of the model is a language model. A calculation is a versioned rule over named inputs. If an input is missing or a conflict is unresolved, the result is one of the states in document 83.

## Design constraints taken from the current system

The authored unit is a gene section inside one of 12 files. The interpreter matches a genotype string to a cell. That match can quote a sentence. It cannot test a precondition, refuse a missing partner, or keep two disagreeing sources attached to one output.

The model therefore keeps the authored snapshot as an immutable quotation and puts every computable claim beside it. A report may show a quotation. It may show a derived result only when the derivation's preconditions hold and its evidence class permits the use. Association text is not promoted by being next to a guideline edge.

## Entities

An entity has an identifier, a type, and a version. Types already counted in document 81 are sufficient:

| Type | Role |
|---|---|
| Gene | One of the 44 records, or an external reference that is not a 45th record. |
| Variant | A sequence change on a named build. |
| Allele definition | A named allele, its defining variants, its reference accession, and the nomenclature version. |
| Function assignment | A value from a named table, distinct from a phenotype. |
| Phenotype rule | The map from a diplotype or carrier state to a class, including indeterminate. |
| Interpretation rule | A guideline or label statement with its drug, strength, and evidence class. |
| Joint condition | A rule whose inputs are two or more phenotypes, genotypes, or clinical facts. |
| Assay precondition | Scope, intervals, phase, copy number, structure, resolution, dropout. |
| Context gate | A patient fact the rule names. The model stores the gate, not a person's chart. |
| Failure state | One of the fifteen emission states in document 65. Document 83 keeps twenty input situations distinct when several of them share one emission. |
| Source | Organization, title, version, date, retrieval status. "Not retrieved" is a source state. |
| Conflict | Two or more statement identifiers and an unresolved or reviewed status. |
| Claim | A PC, SX, MI, or CG identifier already assigned, or a later identifier of the same kind. |

Evidence class stays on the claim: guideline, regulatory labeling, curated association, research finding, observational, local synthesis, unverified. The class is not a numeric rank that the model may add up.

## Relationships

A relationship is a record, not a sentence.

| Field | Meaning |
|---|---|
| Identifier | Stable, as in GV-01 or MG-01. |
| Source entity | The fact that is consumed. |
| Target entity | The fact that is supported. |
| Type | One of the ten layers in document 81. |
| Status | Established, conditional, associative, or unresolved. |
| Preconditions | The list of inputs that must be present and determinate. |
| Missing behavior | The failure state to emit. Never a default normal, \*1, or negative. |
| Evidence | Source version and claim identifiers. |
| Version | The relationship's own version, advanced when a precondition or a target changes. |

Direction is part of the type. A phenotype depends on a diplotype. A diplotype does not depend on a dose. A mechanism edge, F5 in document 26, may explain a report and may not be executed as a recommendation.

Associative relationships are stored so they can be retrieved as literature. They have no execution path. Unresolved relationships are stored so a later reader can see the gap. They have no execution path either.

## Preconditions and required inputs

A precondition is a predicate with a named input and an expected state. Examples already fixed by the audits:

- CYP2D6 duplication scoring requires an integer copy number and the identity of the copied allele.
- SLCO1B1 function requires a diplotype, not rs4149056 alone.
- TPMT \*3A requires phase.
- A thiopurine dose requires both phenotypes.
- A warfarin dose requires both genotypes and the covariate list of the chosen equation.
- HLA-B\*15:02-positive carbamazepine avoidance requires the positive call and does not require HLA-A.
- The both-negative carbamazepine row requires both carrier results.
- Activity score 2 for DPYD requires the tested-site list.
- A negative call requires a validated interval and a passing quality flag.

The model evaluates predicates. It does not infer a passing predicate from a neighboring gene, a pathway, or an empty field.

## Missing-data states

The fifteen emission states are closed. New laboratory situations map onto them, as document 83 maps twenty input situations onto those fifteen. An implementation of this model would be wrong if it added a state called unknown and then rendered unknown as normal.

Each derived result carries the states of its inputs. If any required input is a failure state, the derived result is the failure state named by the relationship. Optional inputs, such as CYP4F2 when the warfarin rule says "when known," are omitted rather than set to reference. The omission is visible.

## Derived results

A derived result is a separate object from the claim it used.

| Field | Meaning |
|---|---|
| Result type | Genotype observation, allele, function value, phenotype, joint interpretation, or withheld. |
| Inputs | Identifiers and versions of every entity consumed, including failure states. |
| Rule | Relationship and rule version. |
| Output | The class or the withheld state. |
| Evidence class | Copied from the rule. An associative input cannot yield a guideline output. |
| Time | When the derivation was run. |

Worked constraints from the existing audits:

- The TPMT phenotype and the thiopurine dose are two derived results. The first can succeed when the second is `partner_gene_missing`.
- CYP2C9 \*2/\*2 derives intermediate under the 2020 map. The local poor label is a claim under conflict, not the derived result.
- xN derives `copy_number_unknown`.
- 521 TC derives a genotype observation and `ambiguous_diplotype` for function.
- An unresolved conflict derives `evidence_conflict` for the disputed output and does not derive a blended number.

The result stores the arithmetic it was allowed to do, such as a sum of two published activity values. It does not store a free-text rationale produced by a model.

## Dependency versions

Four versions are independent and all four are named on a report:

| Version | What it pins |
|---|---|
| Knowledge version | Allele definitions, function tables, phenotype maps, joint conditions. |
| Source version | The guideline, label, workbook, or nomenclature release. |
| Assay version | Scope, intervals, and the methods for copy number, structure, HLA, and phase. |
| Derivation version | The rule identifiers and predicates that were executed. |

A new source version adds entities. It does not erase the previous ones. SV-01 through SV-14 are the current pins. A diff between knowledge versions is the input to document 85's revalidation decision.

Transcript accessions are versions. NM_000110.3 and NM_000110.4 do not satisfy each other's preconditions.

## Conflicts

A conflict record holds the statement identifiers, the kind of difference, and the status. The default status is unresolved. No predicate treats "newer," "CPIC," or "FDA" as an automatic winner. That matches documents 13, 14, and 50.

While a conflict is unresolved, the execution path for the disputed output is closed. Undisputed outputs on the same gene stay available. DPYD score 0 for two no-function alleles can remain available while DF-01 blocks the unscored compound patterns. A TPMT phenotype can remain available while DF-05 blocks the dose.

Closing a conflict is a review record: who decided, when, which statement is displayable, and which relationship version changed. This research does not contain that review. Q-01 through Q-16 are empty review records.

## Revalidation

The model distinguishes a new derivation from an edit of an old one.

| Event | Model behavior |
|---|---|
| A precondition, function value, phenotype bin, or joint input changes | New relationship version. Prior derived results stay stored under the old version. Affected result types are marked for revalidation. |
| An assay scope changes | New assay version. Results that implied the changed class are revalidated. Other genes are not. |
| A source diff changes no consumed value | Informational link on the source entity. Derived results keep their version. |
| A required input is still missing | The new derivation returns the failure state. It does not copy the old output forward. |
| A historical report is requested | The derivation version and the output that were current at that report are returned. They are not recomputed under today's rules unless a user asks for a new derivation. |

Revalidation is a deterministic comparison of versions and predicates. It is not a second opinion from a language model.

## How a calculation would proceed

The procedure is specified so that an implementation could be tested. It is not implemented.

1. Resolve the assay version. Any gene or class outside scope becomes `not_tested` or `not_covered`.
2. Resolve variant identity on the stated build and transcript. Failures become `ambiguous_variant` or `no_call`.
3. Resolve allele definitions only from definition entities of a retrieved nomenclature version. Do not rename legacy tokens.
4. Apply phase, copy number, and structural preconditions. Emit the matching failure state and stop that branch.
5. Apply function values from the pinned table. An allele without a value yields `indeterminate` for a rule that needs it.
6. Apply the phenotype rule. Emit one class or one failure state.
7. If a joint condition is requested, require each input phenotype or genotype to be a successful derived result. Otherwise emit `partner_gene_missing`, `clinical_input_missing`, or `indeterminate` as the condition states.
8. If the interpretation's evidence class is not guideline or labeling, stop at the phenotype or the association quotation.
9. If a conflict record covers the interpretation and is unresolved, emit `evidence_conflict`.
10. Store the derived result with all four versions.

Step 8 is the guard against the 567 association rows and the local syntheses. Step 10 is the guard for historical reproducibility.

## What the model deliberately omits

- A table layout, a column type, or an index.
- An API, a matcher rewrite, or a change to `src/interpreter.py`.
- A new clinical recommendation or a filled thiopurine cell.
- A score that blends CPIC and DPWG, or 0.5 and 0.75.
- A language-model adjudicator for conflicts, phase, or untested partners.
- Automatic promotion of HPO, inheritance, or trio data into the current pharmacogenetic rules. Those inputs can be entities later, under an explicit scope decision. WES and WGS do not make that decision.

## Fit to the counts already made

The model can represent the 113 entities and 126 relationships in document 81 without adding clinical content. Grouped relationships stay grouped until a gene needs its own precondition. Failure behavior is the catalogue in document 83. Conflicts are the 32 entries in document 84. Version diffs are the seven traces in document 85. Assay-specific predicates are the twelve gaps in document 86.

No production file was changed.
