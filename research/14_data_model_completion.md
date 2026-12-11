# Data model completion proposal

Date: 23 November 2026. This extends `05_data_model.md`. It is not implemented and it does not migrate a database.

## What the current model cannot say

The clean JSON stores one string per cell. That string cannot simultaneously be a CPIC Strong recommendation, an FDA section 3 pharmacokinetic statement, and a level 3 association. The conflicts in `13_source_conflict_register.md` are exactly the sentences that lose their class when they share a cell.

The model also cannot say:

- a dose applies only when another gene has a named phenotype
- that other gene was not on the report
- a column headed ACMG is a local label
- a guideline version is 72 and an older annotation is 2018
- a specialist has not chosen which sentence to lead with

## Proposed records

Keep group, file, gene header, and section as the authored snapshot. Add a statement layer beside it. Do not copy the snapshot into a second clinical table that reports can confuse with the snapshot.

**Source.** Organization, title, URL, version, publication date, accessed date, retrieval result (`retrieved`, `not retrieved`, `key required`).

**Statement.** Gene record, optional drug, optional genotype or phenotype, text, evidence class, source id. Evidence class is one of: guideline, regulatory labeling, curated association, research finding, observational, local synthesis, unverified.

**Applicability.** Drug, genotype pattern, phenotype, population, age, co-gene, co-gene status (`tested` with a value, or `not tested`). A TPMT percentage gets co-gene NUDT15, expected phenotype normal, and does not fire when status is `not tested`.

**Conflict.** Identifiers of two or more statements, the kind of difference, and review status. Default status is `unreviewed`. No rule picks a winner.

**Decision.** Reviewer, date, queue id, and the exact display sentence. Empty for Q-01 through Q-16.

**Provenance link.** Statement id to the source file, section code, and the SHA-256 of that file at the time the statement was quoted. The hashes in `11_baseline_report.md` are the current anchors.

## Consequences before any implementation

- Reports must learn the new status values. Until they do, adding the layer and still printing the old cell does not fix a conflict.
- The parser should keep dropping only tables it already classifies as `other`. A new statement is not a reason to delete a bullet.
- NUDT15, ABCG2, CYP4F2, and HLA-A become co-gene references first. They become gene records only after their own dossiers and a decision.
- Historical versions stay. A new CPIC version adds statements. It does not overwrite the 2018 DPYD bullet.
- Checksums of `data/group*.txt` change only when an approved decision edits those files. The statement layer can be built without that edit.

## What this proposal refuses

One universal recommendation. A silent normal phenotype for an untested co-gene. An ACMG label without a classification source. A PharmVar allele without a retrieved definition. An AI-assigned phenotype.
