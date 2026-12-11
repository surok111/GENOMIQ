# 168. Deterministic reasoning model

Accessed 23 November 2026. This is how a future interpreter uses the knowledge base. It is not an engine, and it is not implemented. No step calls a language model. No step produces a universal score.

The interpreter is a consumer of one publication bundle. It does not read layer 2 cells as rules unless a reviewed rule in that bundle cites them.

## Steps

1. **Input validation.** The submission identifies the bundle, the assay version, and the sample and test tokens. A missing assay version stops the run with `not_tested` for every requested gene. A coordinate without an assembly stops with `ambiguous_variant`. A tumor sample without an explicit somatic rule stops germline rules with `not_applicable`.

2. **Identity resolution.** Submitted strings are matched using document 164. An unresolved token stays unresolved. An rs id does not select an alternate allele. A star label becomes an allele call only when the observed variants satisfy the definition in the bundle, including phase and copy number.

3. **Relationship traversal.** The run may follow definitional edges to see what an allele contains. It may follow a rule’s `consumes` and `requires_precondition` edges. It does not execute R-15, R-17, or class A text.

4. **Rule selection.** The requested output names the rule family: a phenotype system, a drug, or, later, a diagnostic question. The bundle supplies the rule version. If two reviewed rules disagree, the run emits `evidence_conflict` and both citations. It does not average them and it does not pick a winner that the bundle did not already select.

5. **Preconditions.** Drug, dose context, naive versus exposed, and ancestry are tested only when that rule’s source states them. Age, sex, and ancestry are not global features.

6. **Required and optional inputs.** Each required input must be present and determinate. An optional input that is absent is omitted. It is not stored as the reference genotype. CYP4F2 and rs12777823 behave that way for warfarin.

7. **Missing data.** The matching code from document 65 is the output of the blocked part. Calculation of that part stops. A different rule that does not need the missing input may still return its own output. TPMT phenotype and the thiopurine dose are the example: the dose stops when NUDT15 is absent; the TPMT name does not use NUDT15.

8. **Conflict.** `evidence_conflict` returns both source versions. It does not blend 0.5 with 0.75, and it does not blend CPIC with DPWG.

9. **Output typing.** Each emitted value carries its kind. Kinds are listed below. A value of one kind is not also stored as another kind.

10. **Explanation.** The explanation names the bundle, the rule version, the inputs used, the table row, and any failure code. It does not add a sentence the table did not contain.

11. **Provenance.** The execution stores the bundle id. From that id a reader can reach the rule, the claims, the evidence, and the source versions.

12. **Reproducibility.** The same bundle, the same assay version, and the same observations produce the same outputs. A later bundle is a different run. Layer 2 serial ids are not inputs.

## Output kinds, kept separate

| Kind | What the run did | Example that is allowed only when the bundle contains the rule |
|---|---|---|
| Molecular fact | Reported a variant or a matched allele definition | A 521 base call. Not a star allele inferred from that base alone |
| Functional phenotype | Applied a phenotype map | CYP2C19 normal, intermediate, or poor, for a diplotype the map contains, with rapid and ultrarapid uncollapsed |
| Statistical association | Quoted a reviewed association claim | None today. The 567 rows are not reviewed associations |
| Guideline application | Selected a guideline row and reported its strength in the source’s words | A future reviewed copy of a table that was actually read |
| Clinical recommendation | Emitted the action the guideline row states | Only as this kind, and only from that row. This specification creates no new action |

A diagnostic conclusion and a candidate rank are further kinds reserved for the diagnostic extension. A rank is an inspection order. It is not a probability and not a diagnosis. This specification does not emit them.

## States the run is allowed to return

`not_tested`, `not_covered`, `no_call`, `low_quality`, `ambiguous_variant`, `ambiguous_diplotype`, `phase_unknown`, `copy_number_unknown`, `structural_variant_unresolved`, `partner_gene_missing`, `clinical_input_missing`, `evidence_conflict`, `rule_not_available`, `not_applicable`, `indeterminate`.

Also allowed, as report wording rather than as a phenotype: unknown, not assessed, insufficient evidence, conflicting evidence, unsupported, and inconclusive. An empty diagnostic candidate list, if that extension is ever run, is inconclusive.

`not_detected` is not a member of the failure list. It is allowed only for a site inside an interrogated interval of a class the assay claims.

## Behavior that is part of every rule

A missing result is not normal function, not a negative HLA type, not copy number 2, and not activity score 2. Manual review is a flag on the execution. It is not a phenotype. The run does not lower an assay’s quality threshold in order to obtain a class.

## Rules that are specified tightly enough to draft later

Document 105 names them. They are not drafted in this point: CYP2C9 score to class for a fully named diplotype; CYP2C19 diplotype to class with rapid and ultrarapid separate; CYP2D6 score to class, refusing `xN` and unnamed hybrids; TPMT diplotype to TPMT class only; APOE two-site genotype to isoform when phase is known; phenytoin order with HLA-B*15:02 first; amitriptyline Strong and Moderate cells when both phenotypes are determinate.

Rules that must refuse rather than approximate stay as stated in document 105: SLCO1B1 function from 521 alone, a DPYD compound on which CPIC and DPWG disagree, a thiopurine dose without NUDT15, a warfarin dose without covariates, a carbamazepine both-negative row without HLA-A, and HapB3 activity 0.75 as the current value.
