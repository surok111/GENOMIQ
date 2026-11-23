# 172. Query and product capability examples

Accessed 23 November 2026. These are conceptual queries against the target model. They are not executed, and the tables they name are not created. Each expected result distinguishes what the model can say once the cited research is loaded as claims from what a current report can already show. No query treats a layer 2 cell as an allele, an association as a recommendation, or a rank as a diagnosis.

The consumer always names a publication bundle. If no bundle contains curated entities, the honest result is `rule_not_available` or an empty membership, not a phenotype invented from `kb_genotypes`.

## Q1. Which variants define this allele?

**Query.** For allele name NAT2 `*6A`, follow R-09 in the current bundle.

**Expected result.** No variant set. Status `legacy_unresolved`, because c.803 was not read and PharmVar was not retrieved. The local name may be returned as display text through R-20. The query must not return a core allele invented to fill the gap.

**Contrast that is allowed.** For a future CYP2C19 allele whose defining variants are in a retrieved table and whose claim is in the bundle, R-09 returns those variants on the stated reference sequence. Until that bundle exists, the query returns the same unretrieved status rather than the star token alone.

## Q2. Which alleles contribute to this diplotype?

**Query.** Given a genotype cell that contains more than one diplotype, follow R-11.

**Expected result.** `ambiguous_diplotype`, plus the original cell as a locator. The cell is not one diplotype pattern. A single pair is returned only after a split has been reviewed and both allele definitions are resolved.

## Q3. Which evidence supports this phenotype assignment?

**Query.** For a CYP2C19 diplotype that document 57 marks computable, follow R-14 to the phenotype, then R-26 to claims, then R-18 to evidence items.

**Expected result today.** No reviewed rule, so `rule_not_available`. The local token can be shown as a quotation. The neighboring sentences in the same cell are not returned as support. Document 78 permits the phenotype token only together with a check that withholds the companion sentence. That check is not in the current interpreter.

**Expected result after a reviewed rule.** The phenotype class, the guideline source version, the table row, and the applicability limits. The dose in the same cell is a different output kind and is included only when that output’s own preconditions hold.

## Q4. Which source versions were used?

**Query.** From an execution, read the bundle, then the rule’s source version, checksum, retrieval time, and inspection status.

**Expected result today.** Executions do not store a bundle of curated rules. The markdown file name is the only lineage, and document 120 records that no checksum or parser version is attached. The query returns that gap rather than a guessed CPIC version.

## Q5. Which rules depend on this gene?

**Query.** From a gene, walk allele definitions and phenotype rules whose `consumes` inputs include that gene, restricted to one bundle.

**Expected result today.** An empty rule list. Document 105 names drafts that are not written: CYP2C9, CYP2C19, CYP2D6, TPMT, APOE, phenytoin, and amitriptyline. Those names are a backlog, not rows. CYP2C9, CYP2C19, and CYP2D6 do not appear as one triple rule. Amitriptyline is the joint rule, and it does not take CYP2C9.

## Q6. Which published interpretations are affected by a changed allele definition?

**Query.** Given a new allele-definition version, find prior bundles whose membership includes the old version, then executions of those bundles, then rules that cite the old version.

**Expected result today.** No curated allele version is published, so no execution is affected. The query shape is the one document 85 requires for a later change, such as a CYP2D6*41 activity change or a CYP2C9 `*2/*2` bin change. Historical bundles remain queryable after a new version is published. They are not rewritten.

## Q7. Which assays can detect this variant class?

**Query.** For CYP2D6 copy number, follow R-28 and R-29 from assay versions in the bundle.

**Expected result today.** No assay version is stored. The result is `not_assessed`. Document 91 says a short-read exome or genome does not, by method name alone, detect CYP2D6 copy number or HLA type. A targeted panel detects a class only when its own version lists it. The query must not answer “WGS” as a capability.

## Q8. Why was this result withheld?

**Query.** For a thiopurine dose request with a TPMT phenotype and no NUDT15 observation, read the execution’s failure output.

**Expected result.** `partner_gene_missing` on the dose. The explanation cites the rule version that requires both phenotypes and the document 70/78 decision not to apply the unread no-result cell. The TPMT phenotype, if produced by its own rule, is a separate output and is not described as a dose. The withheld dose is not replaced with a normal NUDT15 phenotype.

## Q9. Which required inputs are missing?

**Query.** For a warfarin dose request, compare the rule’s required inputs with the observations and the clinical context.

**Expected result.** `clinical_input_missing` for covariates that are absent, and `rule_not_available` for the equation itself until coefficients from the retrieved table are stored. Optional CYP4F2 and rs12777823 are listed as omitted, not as reference genotypes. A CYP2C9 phenotype from a different rule is not a warfarin dose.

## Q10. What changed between two knowledge-base versions?

**Query.** Compare membership of two bundles: entity versions and rule versions added, removed, or superseded.

**Expected result today.** `kb_version` can show publication and rollback events for the existing ledger. `kb_snapshot_entity` can show layer 2 group, gene, section, genotype, pharmacogenomic, and recommendation payloads. It cannot show an allele, a claim, or a rule, because those types are outside its check constraint. A diff of curated knowledge is empty until the first curated bundle. A reload that only resets serial ids is not a knowledge change. The content hash is the comparison key.

## Product reading of the same queries

A laboratory viewer can show a quotation from layer 2 now. It can show a structured phenotype, a withheld dose, or an affected-interpretation list only after a bundle contains the relevant reviewed rule. Document 141’s ten partial use cases are the first candidates for that bundle. They are not already in it. Diagnostic queries return `not_in_scope` until that extension is accepted, and an empty candidate list would be inconclusive rather than a negative genome.
