# 105. Deterministic rule representation

Accessed 23 November 2026. This is the shape of a rule. It is not an engine and not a score.

A rule has these parts.

| Part | Required | Content |
|---|---|---|
| Id and version | Yes | Stable id, effective date, review status: draft, reviewed, or rejected. Nothing in this project is reviewed for publication |
| Source | Yes | Guideline or database version, table, and row. A rule with no source is not a rule |
| Inputs, required | Yes | Phenotypes, diplotypes, variant observations, or clinical facts the table uses |
| Inputs, optional | Yes, may be empty | CYP4F2 when known. An optional input that is absent is not reference |
| Preconditions | Yes | Drug, dose context, naive versus exposed, ancestry condition if the source states one |
| Laboratory preconditions | Yes | The assay covered the sites, phase is known if required, copy number is an integer if required |
| Logic | Yes | A closed set of input combinations and the output for each. No prose fallback that invents a class |
| Output, phenotype | When the source assigns one | One class in that source’s vocabulary |
| Output, recommendation | When the source assigns one | The recommendation and its original strength |
| Output, evidence status | Always | Which source version was applied |
| Output, missing | Always when something required is absent | One state from document 65. Calculation stops |
| Output, explanation | Always | The inputs used and the table row. Not a new clinical argument |
| Non-output | Always | What this rule does not decide. TPMT phenotype does not decide the thiopurine dose |

One rule may return several of those outputs together. They stay labeled. A phenotype is not silently also a dose.

Missing-data behavior is part of the rule, not an exception handler added later. The shared behavior is document 65: do not fill normal, do not fill negative, do not average two guidelines.

Rules that are specified tightly enough to write later, still not written here:

- CYP2C9 activity score to metabolizer class, for a fully named diplotype.
- CYP2C19 diplotype to class, with rapid and ultrarapid separate.
- CYP2D6 score to class, refusing `xN` and unnamed hybrids.
- TPMT diplotype to TPMT class only.
- APOE two-site genotype to isoform when phase is determined.
- Phenytoin: HLA-B*15:02 first, then CYP2C9, as in the 2020 table.
- Amitriptyline joint table, Strong and Moderate cells only, both phenotypes determinate.

Rules that must refuse rather than approximate: any SLCO1B1 function from 521 alone, any DPYD compound DPWG will not score while both guidelines are in force, any thiopurine dose without NUDT15, any warfarin dose without covariates, any carbamazepine both-negative row without HLA-A, HapB3 at 0.75.

Patient context is included only when a source uses it. Age, sex, and ancestry are not added as general features. Document 89’s disease-review workflow is a different rule family. It consumes the same variant identity and the same failure states. It does not consume CPIC metabolizer classes as diagnoses.

Review status starts as draft for every future rule. This document does not set one to reviewed.
