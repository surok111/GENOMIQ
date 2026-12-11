# 165. Evidence and provenance model

Accessed 23 November 2026. This is the unified evidence model for the target knowledge base. It follows document 79, the class vocabulary in document 75, the source roles in document 149, and the edition split in document 161 RC-04. It does not grade the 567 literature rows again.

## Objects and what each one is allowed to be

| Object | What it is | What it is not |
|---|---|---|
| Source (E-09) | A citable work | A retrieved file. A new edition does not overwrite this row |
| Source version (E-10) | One retrieved edition, with checksum or an explicit absence flag, retrieval time, and inspection status | Proof that the content was reviewed for clinical use |
| Evidence item (E-11) | The source’s own statement, quotation or bounded paraphrase, and the source’s own rating | An internal grade. No universal score |
| Claim (E-12) | An internal checkable statement with a document 75 class and an intended use | A recommendation, unless its intended use is `recommendation` and a rule emits it |
| Claim–evidence link (R-18, R-19) | Support or contradiction, with applicability | A deletion of the other link |
| Conflict (E-13) | A recorded disagreement | A choice of winner |
| Review decision (E-14) | A human outcome on a claim, conflict, or rule | The publication date of the source |
| Rule version (E-17) | A closed deterministic mapping that cites claims | A claim |
| Publication bundle (E-18) | The set of versions that a consumer may read as current or historical | A source |

Applicability sits on the claim–evidence link: allele match, transcript version, assembly, phase, copy number, population, age context, drug, indication, assay class. Unknown stays unknown.

## Class vocabulary

Document 75 is the class list.

| Class | Meaning in this model |
|---|---|
| A | Biological mechanism. Explanatory text. Not a rule input |
| B | Functional evidence from an experiment or from a guideline’s functional narrative. Not automatically a phenotype class |
| C or D | Statistical or clinical association. Stored as a claim only after the paper is opened. Until then the local row remains layer 2 text |
| E | Clinical guideline. The strength stays the source’s word: Strong, Moderate, Optional, or whatever that table printed |
| F | Regulatory citation. Force stays `unknown` until the label is opened |
| G | Expert note or local synthesis, including this project’s research documents. Not an approval |

Authority, quality, actionability, and applicability remain separate fields. Document 149 adds a role on the source version: molecular identity reference, frequency reference, clinical assertion source, gene–disease validity source, pharmacogenomic guideline, regulatory source, phenotype ontology, disease nomenclature, technical validation resource, analytical software, or research-only source. A role is granted per data type. A frequency source does not gain a classification role because it was useful for counts.

A research-only source may be seen by a reviewer. It cannot be the sole support of a rule that a bundle publishes as deterministic.

## What is preserved on every source version

- Original bytes, or a pointer to the immutable artifact in layer 1, plus checksum. If the checksum was not retained, the flag `checksum_absent` is required. That version cannot support a published rule.
- Retrieval timestamp.
- Parser or client version that produced a parsed copy, when a parser was used.
- Normalization version, when a later step changed representation.
- Internal schema version of the curated store that first attached the version.
- Inspection status.
- Retraction or correction flag, set by adding a flag and a date. The flag does not rewrite claims into the opposite statement.
- Successor link (R-31).

A paged API read that can shift under the client, as document 150 describes for CPIC PostgREST, is not a sufficient version. A published rule cites a dumped file or a release tag whose bytes were checksummed. The live `current` path on a file server is not a version label.

## Trace required of every claim

Forward: claim, to claim–evidence links, to evidence items, to source version, to locator and checksum. If any link is missing, the claim is not guideline-backed. A phenotype cell in layer 2 becomes traceable only when R-20 points at it and R-18 points at a source version.

Reverse: source version, to evidence items, to claims, to rule versions that cite those claims, to publication bundles that contain those rules, to executions that used those bundles. A workbook dated 26 October 2026 must remain reachable beside an older activity value. Publishing a later value adds a source version. It does not erase the earlier one.

Supporting and contradicting links both remain. Conflict status is visible from the claim.

## Supersession

A source update does not edit an approved claim. The new edition is a new source version. A curator may draft a new claim that cites it and supersedes the old claim. Until a review decision accepts the new claim, the approved claim stays the one in the current bundle. Historical bundles keep their membership.

Local corrections follow the same rule. The CYP2C9 `*2/*2` local word can remain a historical claim. The 2020 intermediate assignment is a different claim. CF-13 is a version change with a stale local label, not a license to delete the local sentence.

## Review

A review decision records role, scope, time, and outcome. Outcomes are `confirmed`, `challenged`, `not_reopened`, `accepted`, `rejected`, and `deferred`. No name is required. No approval is inferred from the fact that a file was read during this research.

`auto_accepted` on an external staging queue may refresh a snapshot. It is not a review decision and cannot create a claim whose intended use is function, phenotype, or recommendation.

## What this model refuses

One evidence score. A silent overwrite of a historical band. A secondary reprint stored as the primary guideline. An inaccessible PharmVar page stored as “no alleles.” A missing partner stored as normal. An FDA string stored with force `mandatory` while the label is unopened. A class A pathway sentence used as R-25. A class C or D row used as a dose.
