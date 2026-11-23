# 171. Data integrity and governance

Accessed 23 November 2026. These gates apply to a future curated layer and to publication. They do not fail today’s markdown load. The load remains a display copy of authored text. Document 107 and the block-severity checks in document 129 are adopted. This file states who must act and what each failure does to which layer.

## Rules

| Condition | What is stored | What is refused |
|---|---|---|
| Duplicate identity | Both external identifiers, one marked `alias` or `ambiguous` if they do not meet document 164 | A second gene for the same HGNC id. A second variant for the same HGVS on the same sequence version |
| Conflicting source records | Both evidence items and a conflict | A merged value. An average of two activity numbers |
| Incomplete allele definition | The name with status `definition_unretrieved` or `legacy_unresolved` | A star call, a function, or a phenotype from that name |
| Ambiguous diplotype | The variant observations | R-14. Emit `ambiguous_diplotype` |
| Missing partner gene | The index observation | The output that lists the partner as required. Emit `partner_gene_missing`. The partner is not normal |
| Missing assay capability | The request | A negative, a reference diplotype, or a phenotype that depends on untested sites. Emit `not_tested` or `not_covered` |
| Invalid transcript reference | The original string | A structured HGVS allele. NM_000110.3 and NM_000110.4 are not substituted for each other |
| Inconsistent assemblies | Both coordinates, unlinked | A single coordinate that hides the assembly. A lift that was not stored as a claim |
| Unverified clinical claim | Layer 2 text, and a draft claim if a curator started one | Publication as guideline-backed |
| Unsupported phenotype mapping | The local word as a historical claim | A phenotype rule. Includes warrior/worrier, ultra-slow, and percent activity used as a class |
| Superseded rule | The old version inside its historical bundles | Use of the old version by a new execution that asked for the current bundle |
| Incomplete evidence | The claim as draft | A bundle that describes the claim as guideline-backed |
| Failed publication validation | The draft | The move of `kb_current` |
| FUT2 mis-link | The layer 2 rows as they are | A curated gene link that copies FUT2 for the VDR, GC, HFE, or MTHFD1 supplement tables. Document 129 T15 |
| Unopened label | The citation string | Force `mandatory` |
| Activity 0.75 | The July 2026 note labeled unpublished | The current DPYD activity |
| `xN`, or copy number assumed to be 2 | The raw token on the observation | An integer copy-number column |
| Partner defaulted to normal | Nothing for that default | The write is rejected |
| `auto_accepted` staging row | The snapshot update | A claim with intended use function, phenotype, or recommendation |

A missing mandatory input does not default to normal, to HLA-negative, to `*1`, or to activity score 2.

A source assertion does not become an approved internal clinical claim without a review decision whose outcome is `accepted`.

## Publication gates

A bundle transaction fails if any member is:

- an allele definition whose status is unresolved, while a rule in the same bundle consumes it as resolved
- a phenotype rule with two current outputs for one diplotype under that same rule version
- a recommendation citing a label whose force is unknown, presented as regulatory instruction
- a rule that fills a missing partner, a missing covariate, or a missing copy number
- a claim whose locator hash does not match the artifact
- a structured row whose gene was taken from the FUT2 mis-link
- a rule with status other than `reviewed`
- a negative result whose assay version has no interrogated interval for that class
- a diagnostic conclusion, while diagnostic scope is unaccepted

Failure rolls back the publication transaction. Layer 1 and the previous current bundle stay.

Deterministic validation is pass or fail on this list. It is not a quality score.

## Reviewer responsibilities

Roles, not named people. Document 109 left the person unnamed. This specification still does not name one.

| Role | May do | May not do |
|---|---|---|
| Identity reviewer | Accept or reject an identifier mapping | Publish a clinical rule |
| Evidence reviewer | Accept a claim’s class, quotation, and applicability, or reject it | Turn an unopened paper into class E |
| Rule reviewer | Move a rule from `draft` to `reviewed` or `rejected` | Review a rule whose only support is a claim they have not accepted, including a claim they themselves just drafted in the same action, unless a second evidence review exists |
| Publisher | Run the bundle transaction after the gates pass | Override a failed gate. Accept `auto_accepted` as if it were E-14 |
| Laboratory method owner | Publish an assay version’s intervals and class limits | Declare that WES or WGS detects a class the validation does not name |

Research documents written by this project are class G. Reading them is an outcome of `not_reopened` unless a separate decision accepts a claim. Q-01 through Q-16 remain without an acceptance decision. DF-01 through DF-32 remain unresolved. CF-01 through CF-14 remain recorded. CF-13 is a version change whose local label is stale. It is not a silent edit.

## Human review on a result

Document 65 already says which failure codes ask for review. The execution stores the flag. The flag does not supply the missing phenotype. Sign-off of a laboratory report stays outside the knowledge base.
