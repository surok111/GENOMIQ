# Deliverable 6 — proposed data model

Not implemented. No table was created and no Markdown file in `data/` was redesigned.

The model has to fit the current path: authored text is parsed into sections, and a version snapshot can point at a published record without rewriting the live clinical tables. The proposal adds a source layer beside the current sections. It does not replace `group`, `gene`, and `section`.

## Why the current shape is not enough

A section bullet cannot say that CPIC and FDA disagree, because it is one string. It cannot name a guideline version. It cannot say that a ClinPGx level 3 row is not a dose. The interpreter then matches a genotype to whichever row normalizes, and the report shows that row's text.

## Records

These are proposed types. Names are descriptive, not schema that was migrated.

**Source document.** Organization, title, URL, publication date, version, accessed date, and whether the fetch succeeded. A failed or key-gated source is a document of type "not retrieved," so later work does not confuse it with a negative finding.

**Statement.** One claim. Fields: gene, optional drug, optional genotype or phenotype, claim text copied or closely paraphrased from the source, evidence class, and the source document. Evidence class is one of: guideline recommendation, regulatory labeling, curated association, research finding, local synthesis. The class is the source's class. This research does not assign a new unified score.

**Recommendation.** A statement whose class is guideline or labeling. Extra fields: strength or classification as printed (`Strong`, `Moderate`, `Optional`, FDA section 1, 2, or 3), population or age condition, co-gene condition, and "not tested" behavior. Example: a TPMT dose that requires NUDT15 normal is not shown as unconditional when NUDT15 has no result.

**Allele definition.** Gene, allele name, defining variants, reference sequence, function, activity value, nomenclature source, and version. Empty until PharmVar or an equivalent primary table is actually retrieved. Local star examples stay in the Markdown until then.

**Conflict.** Two or more statement identifiers, the kind of difference (scope, phenotype, dose, strength, or date), and a review status. Default status is unreviewed. No status in this proposal means "use the newer source" or "use CPIC."

**Review.** Reviewer, date, decision (accept, reject, defer), and the statement or conflict reviewed. A report may show a statement only after the decision the product chooses to require. This research does not choose that policy.

## What stays where it is

Genotype matching can continue to use the current section tables for genes whose text a reviewer has left in place. New sourced statements should not be concatenated into those cells. HLA-DRB1 is the example of why: three evidence classes in one cell become one matched sentence.

Group 1–3 annotation rows can remain pharmacogenomic tables. The model adds a class on each row so the renderer can refuse to print them as recommendations. That is a display rule, not a deletion.

Co-genes that GenomIQ does not curate, including NUDT15, ABCG2, CYP4F2, and HLA-A, are references on a recommendation. They are not automatically new gene records. Adding the gene is a separate decision with its own dossier.

## Versioning

A statement points at a source document version. A new CPIC version adds statements. It does not overwrite the previous ones. The existing snapshot machinery can hash this layer later. Until a reviewer accepts a statement, the live Markdown text remains the report text.

## What this model refuses

- One cell for "the" dose.
- An ACMG column that is not an ACMG classification record.
- A population frequency used as a phenotype.
- A PharmVar allele invented because the API key was missing.
- Automatic resolution of the 16 conflict rows in `03_gap_analysis.md`.

## Compatibility

The parser, interpreter, and report code do not need to change for this research to be stored. A later implementation can add the source layer as new records and leave `parsed_knowledge_base_clean.json` as the current clinical snapshot. That work is out of scope until it is approved.
