# 193. Deterministic rule architecture

Accessed 23 November 2026. Design only. This specifies an evaluator. It does not implement one, and it does not set any rule to reviewed.

## Boundary

Rule evaluation chooses an output from a closed table. Clinical authorization is a review decision on the rule version. Human review is a party and a timestamp. The evaluator does not grant either. An AI or LLM call is not a step in the evaluator. Document 105’s shape is the parent of this specification.

## Rule version

| Field | Required |
|---|---|
| Rule id | Yes. Stable across versions |
| Version | Yes. Immutable once published |
| Status | draft, reviewed, or rejected. New rows are draft |
| Preconditions | Drug, indication, history, population, as the source uses them. Empty only if the source has none |
| Inputs | Named slots, types, required or optional |
| Validation | Type checks: integer copy number, phase enum, phenotype class drawn from the named system |
| Conditions | A total map from input combinations that the source lists, to outputs. Combinations the source does not list return `rule_not_available` or `indeterminate`, whichever the source’s own gap matches |
| Outputs | Labeled. Phenotype, recommendation, evidence status, missing state, and explanation are separate |
| Evidence | Passage ids |
| Applicability | Copied from those passages, not widened |
| Exclusions | The non-goals. Example: TPMT phenotype rule excludes the thiopurine dose |
| Missing behavior | A state from document 194 for each required slot |
| Conflict behavior | Emit `evidence_conflict` and both citations. Do not average and do not drop the older passage |
| Tests | Input fixture, expected state, expected citations. A version without tests cannot be reviewed |
| Review | Decision id or null |

## Evaluation

```text
evaluate(publication, rule_version, observations, assay_version):
  require rule_version in publication.rule_versions
  require every evidence snapshot in publication.snapshots
  if assay_version fails N6 for this rule: return not_covered
  for slot in required inputs:
    if absent: return slot.missing_behavior
    if invalid: return ambiguous_variant or the slot's type error
  if any cited conflict is unresolved and the caller asked for a single winner:
    return evidence_conflict
  row = conditions.match(inputs)
  if row is null: return rule_not_available
  return row.outputs
```

The function reads only the publication’s rows. It does not fetch CPIC, ClinVar, or a model endpoint. Document 158 already forbids a live publisher call during a report.

The same publication id, rule version, observations, and assay version produce the same output. Time of day does not enter.

## Dependencies

A rule may list another rule version as an input producer. The evaluator runs dependencies first. It does not run a dependency that is outside the publication. If the dependency returns a missing state, that state propagates. It is not replaced with a class.

Cycles are a validation error at authoring time. The catalogue in document 191 is acyclic: phenotype systems feed recommendation rules, and recommendation rules do not feed phenotype systems.

## Explanation

The explanation output lists slot values, the condition row id, and the passage locators. It does not add a sentence that was not in the condition row. The legacy report’s ability to truncate text and to invent a no-recommendation sentence, document 130, is not part of this evaluator.

## Authorization

| Status | Evaluator |
|---|---|
| draft | May be executed only in a test harness. A patient report cannot cite it |
| reviewed | May be cited by a publication |
| rejected | May not be executed |

Review is a row written by a party. This design does not name that party and does not create a bypass.

## Tests that every recommendation rule must include

At least one fixture for: all inputs present and a source row exists; one required input missing; assay capability false; an unresolved conflict; a value outside the condition map. Phenotype rules add a fixture for `label_only` and for an unphased diplotype when phase is required.

Document 198 is the structural run of ten cases against this contract. It is not a software test suite.

## What the engine is not

A scorer. A ranker of diagnostic genes. A writer of new recommendations. A repair for the FUT2 mis-link. Those stay outside the evaluator until a rule version is actually authored and reviewed.
