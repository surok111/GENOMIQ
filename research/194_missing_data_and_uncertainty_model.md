# 194. Missing data and uncertainty model

Accessed 23 November 2026. Design only. Document 65 is the canonical failure vocabulary. Point 12 names a few states that document 65 folded into broader codes. This file maps them and states how they propagate. It does not add a second interpreter.

## Canonical states

Document 65 states, unchanged in meaning:

`not_tested`, `not_covered`, `no_call`, `low_quality`, `ambiguous_variant`, `ambiguous_diplotype`, `phase_unknown`, `copy_number_unknown`, `structural_variant_unresolved`, `partner_gene_missing`, `clinical_input_missing`, `evidence_conflict`, `rule_not_available`, `not_applicable`, `indeterminate`.

Additional codes, only where document 65 has no single name:

| Code | Meaning | Not the same as |
|---|---|---|
| `not_available` | The knowledge version has no snapshot for a source the rule would need | `not_tested`, which is about the laboratory menu |
| `not_assessed` | No review decision exists | A phenotype. Review is not a class |
| `insufficient_evidence` | A passage exists and its own strength is below the rule’s stated threshold | `evidence_conflict` and `rule_not_available` |
| `incomplete_genotype` | Some alleles resolved, and the diplotype is not one class | `indeterminate` is the phenotype-system result of this observation |
| `unsupported_interpretation` | A caller asked for a conclusion class the cited passages do not license | `not_applicable`, which means the question is the wrong kind |
| `out_of_scope` | The product decision excludes the domain | Alias of `not_applicable` for diagnostic workflows document 141 marked out of scope. Stored as `not_applicable` with reason `out_of_scope` so the code list does not fork |

`not_detected` remains what document 65 says: allowed only for a site the assay covered, and never as a gene-level phenotype.

## Propagation

A state on an input replaces the downstream recommendation. It does not replace a different output that the dependency says is still valid.

| Input state | Phenotype rule | Recommendation rule that requires that phenotype | A different rule that does not require it |
|---|---|---|---|
| `not_tested` | Does not run | `partner_gene_missing` if the slot is a partner; otherwise `not_tested` | Unaffected |
| `not_covered` | Stops | Stops | Unaffected |
| `no_call`, `low_quality` | Stops | Stops | Unaffected |
| `ambiguous_variant` | Stops | Stops | Unaffected |
| `ambiguous_diplotype`, `phase_unknown` | Stops | Stops | Unaffected |
| `copy_number_unknown` | Stops if the system multiplies copies | Stops | A display of the SNV diplotype is allowed only as a partial observation, without a class |
| `structural_variant_unresolved` | Stops | Stops | Unaffected |
| `partner_gene_missing` | The index phenotype rule may still return a class | The joint rule stops | The index rule’s class remains labeled as not the joint output |
| `clinical_input_missing` | Genotype rules ignore it | The recommendation stops | Genotype display remains |
| `evidence_conflict` | Each system may still return its own class | A single-winner request stops | Both classes can be shown |
| `rule_not_available` | Stops | Stops | Unaffected |
| `not_applicable` | Stops that question | Stops that question | Unaffected |
| `indeterminate` | This is the phenotype result | Joint rules that need a determinate class stop | Unaffected |
| `not_available` | Stops | Stops | Unaffected |
| `insufficient_evidence` | Stops the normative output | Stops | The passage can still be shown as an association |
| `incomplete_genotype` | Becomes `indeterminate` or a more specific state above | Stops | Partial alleles may be listed |
| `unsupported_interpretation` | The requested output is omitted | Omitted | A weaker class that is supported may still be emitted if a rule says so |

`not_assessed` never enters the phenotype function. A report may show it beside a draft rule in a test harness. A publication cannot include a draft rule, so a patient report does not carry `not_assessed` as a clinical result.

## Forbidden coercions

These are check constraints on any future loader, restated from document 65:

- Missing genotype does not become the reference allele.
- Missing gene does not become normal function or a negative carrier call.
- Missing copy number does not become 2.
- Unknown phase does not become trans or cis.
- A missing passage does not become benign, likely benign, or normal metabolizer.
- An unassessed finding does not become a negative secondary finding.
- `evidence_conflict` does not become the mean of two activity values.
- `not_available` does not become “no evidence of a variant.”

## Partial observations

Document 65 allows a partial molecular observation when the state table says so. The observation is stored on the interpretation result as `partial_observation`, with the failure state in `missing_state`. The partial observation has no phenotype class field. UI text that drops the state and keeps the partial call is a report defect, not a legal reading of this model.

## Priority when several states apply

The evaluator returns the first state in this order: `not_applicable`, `not_tested`, `not_covered`, `no_call`, `low_quality`, `ambiguous_variant`, `structural_variant_unresolved`, `copy_number_unknown`, `phase_unknown`, `ambiguous_diplotype`, `partner_gene_missing`, `clinical_input_missing`, `not_available`, `evidence_conflict`, `insufficient_evidence`, `indeterminate`, `rule_not_available`.

The order is operational. It does not rank clinical importance. It prevents a later, vaguer state from hiding an earlier, more specific one. `evidence_conflict` is after identity failures because a conflict between two classes is meaningless while the diplotype is still ambiguous.
