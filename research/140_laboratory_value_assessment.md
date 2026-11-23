# 140. Laboratory value assessment

Accessed 23 November 2026. Research only. This file separates what the current system can be shown to do from hypotheses about laboratory value. No purchaser, no turnaround time, and no error rate was measured. A large knowledge base is not, by itself, a commercial result.

## What is demonstrated

| Capability | Evidence | Limit |
|---|---|---|
| A genotype string can be matched to stored text | Documents 22 and 109 | The match does not test a precondition |
| Some phenotype tokens match a table that was read | Document 57, 41 computable records | Neighboring tokens in the same cell can be wrong. Document 78 |
| Some joint rules are specified tightly enough to implement later | Document 72: TPMT name, phenytoin order, *15:02-positive branch, Strong and Moderate amitriptyline cells after phenotypes are determinate | None of those checks is implemented |
| Missing partners and missing assay facts have names | Documents 65, 83, and 137 | The names are not attached to a live result |
| A future diagnostic draft has a result-class list that keeps diagnosis with the reviewer | Document 97 | The draft is not built, and the domain is not in scope |
| Source versions for the tables that were read are written down | Documents 74 and 77 | A patient report is not bound to them |

Those are documentation and specification results. They are not a reduction in manual review, because no laboratory case was timed or re-read with the matcher.

## Hypotheses, not findings

If SH-01 and SH-02 were built, and only the Tier 1 outputs in document 138 were enabled, a laboratory might see the following. Each line is a hypothesis.

| Hypothesis | Why it is plausible | Why it is not a finding |
|---|---|---|
| Fewer reports would present a dose when the partner gene is missing | The current TPMT file carries percentages that assume NUDT15 | No report sample was counted |
| Fewer reports would call CYP2C9 *2/*2 poor, or CYP2D6 xN ultrarapid | The retrieved tables disagree with those local labels | The labels are still in the file. Disagreement is not a measured error rate in practice |
| Incomplete HLA negatives would be labeled incomplete | Document 63 already states the limit | The assay menu is not an input, so the label cannot be produced yet |
| A reviewer would spend less time separating a phenotype word from a drug sentence | Document 135 already separates them on paper | Time was not measured |
| Two runs of the same diplotype would return the same class | A table lookup can be deterministic | The lookup is not running, and SH-03 means past runs cannot be compared with a pinned version |
| A diagnostic worklist would be faster | Document 95 defines an inspection order | No VCF was run. An inspection order is not a demonstrated time saving |

Commercial value, including willingness to adopt, was not studied. Document 138 does not rank features by revenue.

## Value by use-case group

| Group | Demonstrated value today | Hypothetical value after the tier’s gates | What would have to be true first |
|---|---|---|---|
| Tier 1 phenotype tokens | A person can look up the audit and see which tokens match | A draft could show the class and withhold the neighboring sentence | SH-01, SH-02, and the token limits in document 132 |
| Tier 2 drug tables | The missing input is named, so a laboratory can see why a dose is not produced | A complete dose or avoidance row when the extra input exists | The partner, the covariate, or the PDF named in document 137 |
| Tier 3 conflicts | Both sides remain visible | A single action only after a signed choice | Q-04, Q-09, Q-13, Q-14, Q-15, or a NAT2 crosswalk |
| Tier 4 and all UC-DX | The boundary is written down | None inside the current scope | A product decision this audit does not make |

The largest present value of the research record is negative and concrete: it identifies outputs that must not be treated as complete. That is a safeguard, not a workflow replacement.

## What a pilot would need to measure

A pilot is not authorized here. If one were later approved, the measurements that would show value, rather than activity, are:

1. Among reports that contain a TPMT diplotype and a thiopurine sentence, the fraction in which NUDT15 was absent and the dose sentence was withheld. The comparator is the same reports with the dose sentence left in place.
2. Concordance of emitted CYP2C19, CYP2D6, CYP2C9, TPMT, and DPYD classes with the pinned table, token by token, including the tokens that must be refused.
3. The fraction of HLA-negative statements that carried an allele menu. A negative without a menu is a failure of the pilot, not a success.
4. The fraction of SLCO1B1 results that remained 521 bases instead of a function class. Emitting a function class from 521 would be a failure.
5. Reviewer time to accept or reject a draft, against a baseline of the same cases without the draft. A shorter time is not a success if the refusal rate in items 1–4 falls.
6. For any later diagnostic pilot, the fraction of empty candidate lists that were worded as inconclusive rather than as a negative genome, and the fraction of ranks that were still explainable by a single dimension in document 95.
7. A version stamp on every output, checked by regenerating one case after a workbook date is changed and confirming the old output still names the old date.

Sample size, site, and comparator are not chosen here. No patient file was read for this audit. A pilot that used identifiable results would need a separate authorization.

## What would not demonstrate value

- A count of genes in the knowledge base.
- A count of use cases marked partial.
- A narrative explanation generated for a genotype.
- A candidate list with a single score.
- A statement that WGS was used.
- A dose that appears whenever a gene is present and the partner is blank.

No production file was changed.
