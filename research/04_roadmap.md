# Deliverable 5 — prioritized enrichment roadmap

Nothing here is approved for implementation. Priority is clinical harm, then evidence strength, then whether the current text can already mislead a report.

## 1. Stop the folate report from outrunning the ACMG guideline

Gene: MTHFR. Also the group 7 introduction.

Why first among non-drug genes: the current patient text recommends a folate-form discussion and the table marks TT as Pathogenic / Risk factor. The ACMG 2013 guideline that was read says not to order this test for thrombophilia or recurrent pregnancy loss, and says genotype does not change standard folic-acid advice. That is a direct conflict with text GenomIQ can show.

Evidence: one primary practice guideline, read in this pass. No newer reversal was retrieved.

Complexity: wording and the ACMG column. No matcher change required for the policy sentence.

Review: a clinical geneticist should accept the replacement wording before it is published.

## 2. Repair CYP2D6 before adding more drugs

Why: codeine, tramadol, tamoxifen, and metoprolol are already in the prescribing text, and the allele model cannot represent activity score, copy number, or hybrids. Tamoxifen currently has three positions: local recurrence wording, FDA "efficacy impact not well established," and CPIC alternative hormonal therapy for poor metabolizers. Metoprolol is cited to FDA, but the FDA table puts it in section 3.

Evidence: CPIC recommendation extract and the FDA table, both retrieved 23 November 2026. PharmVar definitions are still missing, so allele rows should not be invented while the wording is fixed.

Complexity: high. This is the largest interpretation change in the database. It needs the data model, not another prose table.

Review: required before any tamoxifen, codeine, or metoprolol sentence changes.

## 3. Make CYP2C19 and SLCO1B1 drug-specific

Why: one PPI sentence currently covers drugs that FDA places in different sections. Pantoprazole section 1 and omeprazole section 3 do not support the same adult dose cut. Simvastatin section 2 and atorvastatin section 3 do not support the same myopathy sentence. CPIC has drug-by-drug recommendations for both genes.

Evidence: CPIC pair and recommendation extracts, FDA table sections 1 through 3.

Complexity: medium if each drug becomes its own sourced recommendation. High if the report keeps one phenotype sentence for a whole class.

Review: required.

## 4. Split HLA-B alleles and the HLA-DRB1 risk cell

Why: a `*15:02` result can match. A `*57:01` or `*58:01` result cannot, and those are the abacavir and allopurinol alleles in CPIC and FDA. The HLA-DRB1 positive cell already matches a blended sentence that is stronger than the FDA lapatinib row.

Evidence: CPIC recommendation sentences for abacavir and allopurinol, and the FDA table. The allopurinol word "contraindicated" is CPIC. The FDA section 2 row does not use that word. Both stay.

Complexity: medium. New genotype rows and separate source statements. No new allele sequences.

Review: required because the harms are hypersensitivity and severe skin reactions.

## 5. Qualify TPMT when NUDT15 is unknown, and store DPYD's two fluorouracil positions

Why: the local thiopurine percentages assume NUDT15. The gene is not in the database. DPYD's main CPIC drugs are present. FDA flucytosine avoidance is missing, and the FDA fluorouracil partial-deficiency sentence is not the same as a CPIC activity-score reduction.

Evidence: CPIC thiopurine and fluoropyrimidine extracts, FDA section 1.

Complexity: medium. NUDT15 should not be added as a stub gene with invented alleles. The report can say "not tested" without a new gene.

Review: required.

## 6. Add NAT2 hydralazine only as a CPIC statement

Why: the Moderate dose text was retrieved and is absent. FDA does not state those doses. FDA does have amifampridine for NAT2 poor metabolizers in section 1, which is a different drug.

Evidence: CPIC guideline version 19 and the FDA table.

Complexity: low once recommendations are source-specific.

Review: required before a heart-failure dose is displayed.

## 7. Remove or quarantine the PCSK9 dose suggestion, and hold APOE ARIA for review

Why: the PCSK9 dose sentence is already authored and has no CPIC or FDA support in this pass. The APOE ARIA statements are FDA section 1 and are missing. They must not be mixed with the statin LDL association.

Evidence: absence from CPIC actionable pairs and from the FDA table for the dose; presence of two FDA section 1 rows for ARIA.

Complexity: low for quarantining the dose sentence. The ARIA text needs a specialist because it concerns treatment initiation.

Review: required for both.

## 8. Label groups 1, 2, 3, 6, and the non-NAT2 part of group 8 as non-prescribing

Why: annotation volume is currently easy to mistake for a guideline. CPIC has no actionable pair for these genes. Adding more study rows would make the database larger without making a report safer.

Evidence: CPIC gene and pair catalogs.

Complexity: low if it is an evidence-class field. No new clinical facts.

Review: needed only where a bullet is already written as an instruction. NQO1 and warfarin is the example.

## 9. Allele definitions after a PharmVar key exists

Why: CYP2D6, CYP2C19, CYP2C9, DPYD, NAT2, SLCO1B1, and TPMT need defining variants, suballeles, and function assignments. Doing this from the archived CYP2D6 page would import known numbering errors.

Evidence: the legacy page was opened and rejected as a current catalog. The live API was not called.

Complexity: high, and blocked on access.

Review: a pharmacogenetic curator should accept the import rules before any allele overwrites a local star name.

## 10. DPWG and EMA as a second pass, not as a silent overwrite

Why: several conflicts above may have a third position. That position was not retrieved. The roadmap does not assume DPWG agrees with CPIC.

Complexity: high, and it should use the same source-specific model.

Review: required wherever DPWG and CPIC differ.

## Sequence

1. MTHFR wording review.
2. Evidence-class field, so later imports cannot look like doses.
3. CYP2D6, CYP2C19, and SLCO1B1 wording conflicts.
4. HLA-B alleles and the HLA-DRB1 cell.
5. TPMT "NUDT15 not tested" and DPYD FDA/CPIC pair of statements.
6. NAT2 hydralazine as CPIC-only text.
7. PCSK9 quarantine and APOE ARIA review.
8. PharmVar, then DPWG and EMA.

Each step waits for explicit approval. This research does not authorize the edits.
