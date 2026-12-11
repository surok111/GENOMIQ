# Report quality specification

Date: 23 November 2026. Specification only. Report templates were not changed.

## What a clinician must be able to see

For every gene on a report:

- the gene record that was used, including the alias when the header is `MCM6 / LCT`
- the genotype string that was tested, unchanged, plus any normalization used to match
- the phenotype, or an explicit statement that none was assigned
- the drug recommendations that meet every condition of the matched statement
- the source class and organization for each of those sentences
- conditions that were not tested, especially a required co-gene
- whether sources disagree
- whether a specialist has not chosen among them

## Status words

Use the matcher statuses from `16_matching_test_matrix.md`. Map them in plain language:

| Status | Visible meaning |
|---|---|
| Confirmed match | The genotype matches a row whose recommendation is a single reviewed statement |
| Match with limited evidence | The row is a curated association or a research finding, not a guideline or a label |
| Ambiguous | More than one genotype or more than one source remains possible |
| Unsupported genotype | The string is not a genotype this gene defines |
| No match | The genotype is readable and no row applies |
| Missing required gene | A condition such as NUDT15 was not on the report |
| Recommendation not applicable | The row exists for a different drug, population, or prior-exposure state |
| Conflicting sources | At least two statements apply and no decision id chooses one |
| Specialist review required | The queue item for this sentence is unresolved |

## Hard display rules

- An unresolved queue item is not an active recommendation. It can be shown as a warning that the stored sentence is disputed, or withheld from the recommendation list. It cannot be shown as the action to take.
- A missing co-gene is not printed as normal. TPMT without NUDT15 does not say NUDT15 normal.
- A match does not hide a limitation. `*15:02` negative does not mean `*57:01` and `*58:01` were absent.
- FDA section 3 text is not printed under a heading that means a therapeutic dose change.
- Local ACMG-column words are not printed as ACMG classifications while Q-02 is unresolved.
- The fixed interpreter alerts for F2, CYP2C19, SLCO1B1, and MTHFR follow the same rule as the knowledge-base sentence they repeat. If that sentence is unresolved, the alert is a review warning, not a second active recommendation.
- Informational associations from groups 1–3 stay in an association section.
- No report adds a phenotype the matcher did not assign.

## Readability

One gene, one block. Lead with genotype and status. Put the disputed sentence after the status, not in place of it. Do not add scores that the source did not publish.

## Acceptance for a later report change

A fixture exists for each status above. Snapshot text shows the status word and does not show an unresolved dose as the action. This specification does not authorize that template change.
