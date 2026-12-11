# 192. Evidence and claim model

Accessed 23 November 2026. Design only. Document 79 is the provenance path. This document fixes the evidence classes so they cannot be coerced into one another. It does not grade the 567 literature rows again.

## Classes

A claim has exactly one class. A second meaning is a second claim.

| Class | What it may support | What it must not become |
|---|---|---|
| `mechanism` | A pathway or a role such as “activates the parent drug” | A dose or a diagnosis |
| `functional_experiment` | An activity or function category cited from a workbook or an assay paper | A phenotype, unless a phenotype rule cites that assignment |
| `statistical_association` | A literature row with its statistic | A dosing rule or a gene–disease validity |
| `clinical_study` | A study outcome attached to a population | A guideline. The study can be evidence for a guideline; it is not the guideline |
| `guideline` | A normative if-then from a named organization, table, and version | A statement from a different organization, and not a label |
| `regulatory_label` | The FDA table section, or a label, at a dated snapshot | A CPIC strength word. Section 3 is pharmacokinetic only |
| `internal_operation` | A GenomIQ refusal, a parser limit, or a display rule | A clinical recommendation. The sentence `Специфических рекомендаций нет`, which document 130 says the report can add, is this class if it is kept at all, and it is not source text |

## Passage

Every claim that is not `internal_operation` has at least one evidence passage:

- source id and snapshot id;
- locator: page, table, row, accession, or markdown file plus heading plus row ordinal;
- bounded quotation or a paraphrase flagged as paraphrase;
- the source’s own strength words, stored as text;
- direction: supports or contradicts;
- applicability: population, drug, indication, age, transcript, assembly, zygosity, phase, HLA resolution;
- inspection status from document 79: full text, extract, abstract, inaccessible, secondary only.

Applicability left blank stays unknown. It is not stored as “direct” or “all populations.”

A regulatory passage names the table section or the label section and the snapshot date. The FDA file `research/sources/fda_pgx_associations_2026-11-23.md` is one snapshot. A later page is a new snapshot. Section 1, section 2, and section 3 are different applicability values, not one “FDA” flag.

## Assertion and review

The claim is the knowledge assertion. It is immutable. A correction inserts a new claim and an `supersedes` link.

Review status lives on the review decision: `draft`, `reviewed`, `rejected`. The claim can exist as draft forever. A rule version may cite only passages whose inspection status is full text or extract. A rule version may not move to `reviewed` while a cited conflict is `unresolved`, unless the output of that rule is the conflict state itself.

No party in the current system is recorded as allowed to set `reviewed`. That permission stays empty. Document 109.

## Conflicts

A conflict row lists the passages, a kind from document 79, and status `unresolved`. Examples already in the research record, which this model only stores:

- DPYD compound genotypes, CPIC score versus DPWG phenotyping;
- thiopurine percents, CPIC versus DPWG 2026;
- warfarin, algorithm versus DPWG percents;
- CYP2D6*41 activity 0.5 versus 0.25;
- local CYP2C9*2/*2 wording versus the 2020 map.

Unresolved conflicts remain queryable. Publication of a single winning sentence is a review decision, and none is made here.

## Direction of support

`supports` and `contradicts` are the only directions that affect a rule. `context` and `secondary_pointer` can be displayed and cannot satisfy a rule’s evidence requirement. A ClinPGx annotation of a DPWG PDF is `secondary_pointer` until the PDF is the snapshot. Document 157 places DPWG primary text in tier 4 until that license and file are opened.

## Population and condition

Applicability is structured enough to refuse a wrong population. The warfarin rs12777823 adjustment carries the ancestry condition the 2017 paper states. It does not become a universal covariate. A passage with unknown population is not applied to every patient.

## What the loader must reject

- A mechanism claim whose only outgoing link is a recommendation output.
- A statistical association copied into a rule’s recommendation slot.
- A regulatory passage with no section.
- A guideline passage with no table locator.
- Two classes on one claim.
- Deleting a contradicted claim because a newer paper exists.

## Legacy text

Each `kb_genotypes` or `kb_pgx` cell that is later curated becomes a claim with `assertion_derived_from` pointing at that row. The cell stays. If the cell mixes a mechanism and a dose, the split creates two claims and leaves the original string intact. Document 104’s rule stands: structure must not make the claim stronger than the sentence.
