# 26. Foundational knowledge dependencies

Audit date: 23 November 2026.

This is the order in which knowledge has to exist before GenomIQ can derive a conclusion instead of printing a sentence. It is not a schema and not an implementation plan.

## Categories

| Category | Role | Present today |
|---|---|---|
| F1. Identity | Gene, transcript, variant, allele, haplotype, diplotype, drug, metabolite | Gene symbols and string genotypes. Little else. |
| F2. Evidence and provenance | Source, version, evidence class, retrieval status, conflict | File name and words inside cells. |
| F3. Laboratory metadata | What was tested, how, and what a negative means | A few matcher guards in code. |
| F4. Functional annotation | Consequence, allele function, activity value | Prose and pre-labeled phenotypes. |
| F5. Biological mechanism | Protein, pathway, metabolite, direction of effect | Prose. One folate interaction section. |
| F6. Phenotype rules | Versioned map from diplotype to phenotype, including indeterminate | Stored labels. |
| F7. Clinical rules | Guideline or label statements with conditions | Sentences. Many unresolved in document 20. |
| F8. Patient context | Age, pregnancy, drugs, prior tolerance, ancestry where a rule requires it, organ function | Not in the knowledge base. Gates are also missing. |
| F9. Disease knowledge | Validity, inheritance, zygosity, penetrance, phenotype terms | Scattered prose. |
| F10. Uncertainty | Not tested, no-call, conflict, source unread, specialist not decided | “Not found” strings and research documents. Not a runtime state. |

Patient values (F8) are inputs at interpretation time. They are not rows to author for each person. The knowledge base stores only the gate: which context field a rule requires.

## Dependency map

```text
F1 Identity
  └─ required by F4, F5, F6, F9

F2 Evidence
  └─ required by F4, F5, F6, F7, F9
  └─ a fact without F2 cannot enter a rule

F3 Laboratory metadata
  └─ required before F6 may treat a genotype as complete
  └─ required before a negative result may be called normal or HLA-negative

F4 Functional annotation
  └─ requires F1 and F2
  └─ required by F6

F5 Mechanism
  └─ requires F1, F2, and F4 for any variant-level claim
  └─ never required to be a clinical rule
  └─ F7 must not read F5 as if it were F7

F6 Phenotype rules
  └─ require F1, F2, F3, F4
  └─ required by pharmacogenetic F7

F7 Clinical rules
  └─ require F2 and F6 for pharmacogenomics
  └─ require F8 gates when the source states a condition
  └─ require F10 when two sources disagree or a co-gene is absent
  └─ Mendelian F7 additionally requires F9

F8 Patient context
  └─ supplied per case
  └─ the rule's required fields are F7 conditions

F9 Disease knowledge
  └─ requires F1, F2, F4
  └─ optional for pharmacogenetic dosing
  └─ prerequisite for any diagnostic inference

F10 Uncertainty
  └─ attaches to every category
  └─ default when a prerequisite is missing: do not infer
```

## What is a prerequisite for what

**Nothing clinical is interpretable before identity and evidence.** A star allele without a definition (F1) and without a source version (F2) cannot support a phenotype. This is the PharmVar gap.

**Phenotype rules come before dose rules.** A dosing sentence keyed only by a genotype string skips F6. That is the current matcher. It works only for genotypes someone already wrote down, and it cannot explain a new diplotype.

**Laboratory metadata comes before phenotype rules are trusted.** CYP2D6, HLA, DPYD, and null genotypes are assay-dependent. F6 without F3 over-calls normal results.

**Mechanism is parallel to recommendations, not underneath them.** A pathway can be complete and still forbid a prescribing inference. Folate biology does not authorize a thrombophilia conclusion. F5 must be linkable from an explanation without being executable as F7.

**Patient context gates F7. It does not create F7.** Missing age or medication list means the conditional rule does not fire. It does not mean the unconditional row fires instead.

**Disease knowledge is a separate stack.** Inheritance and HPO are not required to represent a CPIC thiopurine rule. They are required before a recessive diagnosis. Building F9 first would not fix warfarin or TPMT.

**Uncertainty is the default edge.** Missing co-gene, unread source, empty PharmVar response, and an unresolved document 20 question are all F10. They block the dependent inference. They are not empty clinical findings.

## Minimum foundation before multi-step inference

In order:

1. F2 on every statement that a future engine is allowed to read, including evidence class and “not retrieved.”
2. F1 for the alleles those statements mention, from a retrieved nomenclature source.
3. F3 fields on the test input: alleles assayed, copy number assayed, no-call, build, transcript.
4. F6 for each gene whose phenotype is an input to a guideline, versioned with that guideline.
5. F7 only for rules whose sources agree or whose conflict has a specialist decision. Document 20 is the current list of rules that fail this test.
6. F10 so the engine can return “not inferred” with a reason.
7. F5 for explanation of the genes already in a group, labeled mechanism.
8. F9 only after an explicit decision that GenomIQ will interpret Mendelian disease.

Steps 1–6 are the pharmacogenetic reasoning substrate. Step 7 improves explanation and does not add doses. Step 8 is a product-scope expansion.

## What the current database can feed into that stack

Today the clean JSON can supply gene symbols, section text, genotype strings, and prewritten sentences. Those can be quoted. They cannot satisfy F1 through F3. `KNOWN_VARIANTS` is a partial, unversioned F1 fragment in code, with three DPYD HGVS strings and many letter pairs. It is not the foundation.

Group 9 is the closest prose to F6 and F7, because phenotype and recommendation are separate columns and CPIC strength is sometimes written down. The columns are still text. Co-gene conditions are still sentences. Conflicts with FDA are not objects.

## Non-dependencies

- Adding a 45th gene does not satisfy F1.
- A population frequency does not satisfy F6.
- An ACMG column header does not satisfy F9.
- An interpreter alert does not satisfy F7. It is a sentence in code.
- A language model is not a substitute for any category. The product boundary is deterministic rules over this stack.
