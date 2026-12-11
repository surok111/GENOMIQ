# 27. Executive gap assessment

Audit date: 23 November 2026.

GenomIQ’s current knowledge base is a curated library of 44 gene essays and lookup tables. It can attach a stored sentence to a genotype it recognizes. It cannot combine genes, assays, and sources into a conclusion it was not pre-taught. This assessment is the management view of documents 22–26. It does not say the database is clinically complete, and it does not say every relevant genetic relationship has been found.

## What the database can support

- A report that finds a gene among the 44 records and prints the section text, the genotype row, and the pharmacogenomic row when the strings match.
- Narrative function statements for those genes, including short descriptions of enzymes, transporters, and a few Mendelian diseases.
- Prewritten pharmacogenetic sentences for the genes with the most structured tables, especially CYP2C9, CYP2C19, CYP2D6, SLCO1B1, DPYD, HLA-B*15:02, TPMT, and VKORC1.
- A small set of hardcoded alerts in the interpreter for F2, F5, CYP2C19, MTHFR C677T when the variant is named, and SLCO1B1.
- Research documents that record source conflicts and block unsupported prescribing sentences (documents 20 and 21).

Nine of the 44 genes had a CPIC pair marked for recommendation in the catalog retrieved on 23 November 2026. The other records are associations, mechanisms, or local synthesis at mixed levels of sourcing.

## What it cannot support

- Deriving a phenotype from allele functions and copy number.
- Applying a rule that needs a second gene when that gene was not on the input.
- Telling a guideline recommendation from a pharmacokinetic association or from a local sentence.
- Explaining a conclusion by walking a stored graph. The explanation is the sentence itself.
- Interpreting a variant from a nucleotide letter without a named variant.
- Treating “not on the report” as “normal” or “negative” in a controlled way.
- Diagnostic reasoning from clinical features to genes. There are no phenotype terms and no gene-disease validity records.
- Any inference that document 20 left unresolved, including several CYP2C19, CYP2D6, SLCO1B1, HLA, DPYD, MTHFR, and PCSK9 claims.

## The most important missing knowledge

1. Star-allele and HLA-allele definitions, with function values. PharmVar was not accessible.
2. Versioned phenotype rules, including indeterminate results.
3. Co-gene rules and an explicit “not tested” branch: NUDT15, CYP2C9, HLA-A, ABCG2, CYP4F2.
4. Evidence class, source, and version on each claim.
5. Variant identity: transcript, HGVS, build, zygosity, phase.
6. Laboratory scope: what the assay detected and what a missing call means.
7. Drug identity with the direction of metabolism or transport, kept separate from the clinical action.
8. Mechanism maps for pathways the files already discuss, forbidden from emitting unapproved clinical claims.
9. Inheritance and zygosity for the Mendelian sentences already in prose.
10. Frequencies tied to a dataset, and ancestry only as a constraint where a guideline uses it.
11. Conflict objects so two sources can both remain true until a specialist chooses.
12. Disease-phenotype structure, if and only if the product later takes on diagnostic interpretation.

## The most important missing relationships

- Allele → defining variants → function. Without this, diplotypes are opaque strings.
- Diplotype + copy number + assay scope → phenotype. Without this, new genotypes do not interpret.
- Several genes → one recommendation, with a branch for each missing gene. Thiopurines, warfarin, carbamazepine, and some statins have this shape.
- One gene → opposite effects for different variant classes. PCSK9 is the local example.
- Exposure → clinical effect, only when the source establishes it. FDA section 3 must not be stored as a dose change.
- Genotype + inheritance + phase → carrier versus affected. This relationship is prose, not a rule, and must not be implied.
- Test method → variant classes that were actually interrogated.
- Statement → source, and statement → conflicting statement.

These are many-to-many or conditional. A wider table of one genotype and one sentence does not represent them.

## Highest-priority enrichment

Do this research next, still without implementing an engine:

1. Retrieve PharmVar, or a CPIC allele-function table from a source that is actually open, for the nine actionable genes. Record failures. Do not invent alleles.
2. For each of those genes, write the phenotype rule and the “not tested” behavior as research statements, not as new clinical prose in `data/`.
3. Add co-gene evidence statements for NUDT15, HLA-A*31:01, ABCG2, and CYP4F2 from the CPIC guidelines, as references. Do not create gene essays until a dossier is approved.
4. Split existing high-value sentences into evidence classes using document 20 as the conflict list. Leave the production sentences unchanged until a specialist approves a display sentence.
5. Specify the laboratory fields a result must carry before a normal phenotype or an HLA-negative result is allowed.
6. Defer HPO, ClinGen diagnostic content, repeats, and mitochondrial DNA until the product owner decides that diagnostic interpretation is in scope.

## Limits of this audit

The audit read the repository structure, the parsed counts, the matcher’s variant dictionary, and the prior research through document 21. It did not re-read all 497 pharmacogenomic rows line by line and did not survey all of clinical genetics. HGNC, Ensembl, ClinGen, HPO, gnomAD, OMIM, and the primary DPWG files were not loaded. PharmVar returned HTTP 401. Unread sources are gaps in this review, not proof that the biology is absent.

Production source files, generated JSON, parser, matcher, reports, tests, and application code were not modified for this audit.
