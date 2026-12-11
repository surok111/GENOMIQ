# 82. Multi-factor reasoning patterns

Accessed 23 November 2026. Research only. Each pattern below was already specified from a source opened in documents 67–72, or it is recorded here as a pattern that those documents refused to promote. No new clinical rule is stated. Cells that were not extracted are not filled in.

A pattern has two layers. Independent facts can be true of one gene. A joint rule uses more than one fact and has its own output. The joint output is unavailable when any required input is missing. The missing input is not replaced with a normal, reference, or negative value.

Fifteen patterns are documented. Eight are guideline-supported combinations. One is a parallel set of single-gene phenotype systems with no triple rule. Six are explicit non-rules: independent risks, a biological relationship, a statistical association, or a combination that the opened sources do not support.

## Pattern 1. TPMT and NUDT15, thiopurines

Drugs named in the local CPIC quotation: azathioprine, mercaptopurine, and thioguanine.

**Required inputs.** A TPMT phenotype from TPMT alone (CG-01). A NUDT15 phenotype from NUDT15 alone. The starting-dose context used in the local example. The guideline version cited locally as PMID 41618934.

**Independent facts.** TPMT normal, intermediate, possible intermediate, poor, or indeterminate. NUDT15 has its own phenotype. There is no combined metabolizer name.

**Joint rule.** The dose cell is read after both phenotypes exist. Cells actually quoted: NUDT15 normal plus TPMT normal, standard dose, Strong. NUDT15 normal plus TPMT intermediate or possible intermediate, 30–80%, Strong. Both intermediate, 20–50% of a standard starting dose that is at least 2 mg/kg/day, Moderate. Other cells, including poor plus poor, were not extracted.

**Missing partner.** NUDT15 is not one of the 44 records. Absence, an untested gene, a gap, or a no-call is `partner_gene_missing`.

**Invalid combinations.** Treating a missing NUDT15 result as NUDT15 normal. Using the TPMT name as the dose. Inventing the unread grid cells. Using a NUDT15 result to fill a missing TPMT phenotype.

**Partial reporting.** The TPMT phenotype can be reported when TPMT's own diplotype is determinate. The thiopurine dose cannot.

**Published guidance.** The three quoted cells are supported by the local CPIC quotation. A complete dose grid is not supported by this project, because the rest of the table was not re-extracted.

## Pattern 2. CYP2C9, VKORC1, and clinical covariates, warfarin

**Required inputs.** CYP2C9 genotype for the alleles the chosen equation uses. VKORC1 rs9923231. Every clinical covariate that equation lists. The 2017 CPIC guideline names the Gage algorithm or the IWPC algorithm, for a target INR of 2–3. Optional, and only when the result exists: CYP4F2\*3. Optional, and only under the African-ancestry condition in that guideline: rs12777823.

**Independent facts.** The VKORC1 genotype. The CYP2C9 genotype or, separately, a CYP2C9 activity-score phenotype. VKORC1 is not a metabolizer class. CYP4F2 and rs12777823 are not silent reference alleles.

**Joint rule.** The dose estimate exists only when the algorithm's required inputs exist. This audit did not recopy coefficients, so the rule is a dependency and not an executable equation. DPWG percents are a different method (document 71, CG-16). They are not a second phenotype and they are not combined with the CPIC equation here.

**Missing partner or covariate.** Missing CYP2C9 or missing VKORC1 is `partner_gene_missing` for the dose. Missing covariates are `clinical_input_missing`. Missing CYP4F2 leaves the base algorithm unadjusted. Missing rs12777823 means the milligram adjustment is not applied.

**Invalid combinations.** Assuming CYP2C9 \*1/\*1. Assuming VKORC1 C/C. Applying the rs12777823 adjustment without the ancestry condition. Averaging CPIC and DPWG outputs. Calling VKORC1 T/T a poor metabolizer.

**Partial reporting.** Whichever genotype was tested can be reported. The dose cannot.

**Published guidance.** Johnson 2017, PMC5546947, supports the algorithm as the form of the recommendation. This project does not support a numeric dose, because the coefficient list was not copied and the clinical inputs are not stored.

## Pattern 3. HLA-B\*15:02 and HLA-A\*31:01, carbamazepine

**Required inputs.** HLA-B\*15:02 carrier status at a stated resolution. HLA-A\*31:01 carrier status for every row that names it. Naive-patient context, unless the three-month tolerance exception is documented. The local table follows the quotation of PMID 29392710. The guideline PDF was not re-opened in the co-gene pass.

**Independent facts.** \*15:02 carrier status is one risk, tied in the local quotation to SJS/TEN. \*31:01 is a second risk, tied in that quotation to DRESS and maculopapular exanthema. The alleles are not a score.

**Joint rule.** Both-negative authorizes the standard-dosing row that was quoted, strength Strong. At least one \*15:02 authorizes the avoidance row that was quoted, strength Strong, including the local statement that this remains when no alternative exists. That strength sentence is still under Q-05 because the FDA wording differs. \*15:02 negative and \*31:01 positive is the alternative-agent row that was quoted.

**Missing partner.** HLA-A is named inside the HLA-B file and has no gene record. Missing HLA-A is `partner_gene_missing`, not negative.

**Invalid combinations.** Calling an untested HLA-A negative. Calling an untested HLA-B negative. Using a four-field sequence that was not read as if the two-field name were that sequence. Applying the tolerance row without the history. Extending this table to oxcarbazepine. The oxcarbazepine row that was read is HLA-B\*15:02 only.

**Partial reporting.** A positive \*15:02 avoidance branch can be reported without HLA-A. A negative \*15:02 result does not authorize the both-negative row. Standard dosing from "both negative" requires both results.

**Published guidance.** The local quotation supports the four-row shape. This audit does not re-establish the PDF table cell by cell. Q-05 remains unresolved for the "even if no alternative" wording against the FDA table.

## Pattern 4. CYP2D6 and CYP2C19, amitriptyline

**Required inputs.** A determinate CYP2D6 activity-score phenotype, which requires an integer copy number when a duplication is part of the call. A determinate CYP2C19 phenotype, with rapid and ultrarapid kept apart. The higher starting-dose context used in depression. Hicks 2017, DOI 10.1002/cpt.597, Table 4.

**Independent facts.** Each gene has its own metabolizer phenotype. The paper also keeps single-gene tables. Those single-gene dose tables were not copied here.

**Joint rule.** Cells read from Table 4:

- CYP2C19 normal and CYP2D6 normal: recommended starting dose. Strong.
- CYP2C19 normal and CYP2D6 intermediate: consider a 25% lower starting dose. Moderate.
- CYP2C19 normal and CYP2D6 poor: avoid, or a 50% lower dose if amitriptyline is still used. Strong.
- CYP2C19 normal and CYP2D6 ultrarapid: avoid, or titrate toward a higher target if it is still used. Strong.
- CYP2C19 poor and CYP2D6 normal: avoid, or a 50% lower dose. Moderate.
- Most other mixed non-normal pairs: avoid or use an alternative, classification Optional, because the paper says the data are sparse.

Extension to clomipramine, doxepin, imipramine, and trimipramine is Optional in the paper. It is not part of the default pattern. Nortriptyline and desipramine are described there as alternatives that are not major CYP2C19 substrates. SSRI products were not re-opened as a joint grid.

**Missing partner.** Both genes are internal records. A missing, indeterminate, collapsed \*1/\*17 versus \*17/\*17 label, or CYP2D6 xN result means that gene's phenotype is not determinate.

**Invalid combinations.** Assuming the missing gene is normal. Selecting a joint cell from an indeterminate phenotype. Treating Optional cells as Strong. Building an SSRI product rule from this table.

**Partial reporting.** The phenotype name of the gene that is determinate can be reported. A joint cell cannot. A single-gene dose is not supported by this audit, because those tables were not extracted.

**Published guidance.** The Strong and Moderate cells listed above are supported by the table that was read. A complete interpretation for every mixed phenotype is not supported beyond the Optional classification the paper itself assigns to sparse cells.

## Pattern 5. SLCO1B1 alone, specified statins

**Required inputs.** An SLCO1B1 phenotype from a real diplotype, using the 2022 classes: increased, normal, decreased, possible decreased, poor, or indeterminate. Cooper-DeHoff 2022, DOI 10.1002/cpt.2557.

**Independent facts.** The SLCO1B1 phenotype. rs4149056 genotype as a molecular observation, which is not that phenotype.

**Joint rule.** None for simvastatin, atorvastatin, lovastatin, pravastatin, and pitavastatin. ABCG2 and CYP2C9 are not required for these drugs. Dose cells were not recopied, so this pattern establishes which gene applies. It does not restate a milligram table.

**Missing data.** A 521-only result is `ambiguous_diplotype` for function. Clinical limits in pattern 7's source, where they apply to these drugs, remain CTX-07.

**Invalid combinations.** Mapping TT, TC, and CC to normal, intermediate, and poor function. Equating 521C with \*5 or \*15. Adding ABCG2 or CYP2C9 into a score for these drugs.

**Partial reporting.** The rs4149056 genotype can be reported without a function word. A function class requires the diplotype.

**Published guidance.** The 2022 guideline supports SLCO1B1 function as the input for these statins. This project does not support a reconstructed dose table.

## Pattern 6. SLCO1B1 and ABCG2, rosuvastatin

**Required inputs.** A valid SLCO1B1 phenotype. An ABCG2 phenotype from rs2231142 (c.421C>A): C/C normal, one A allele decreased, A/A poor. There is no star name.

**Independent facts.** The two phenotypes are separate recommendations. The paper says atorvastatin concentrations also change with ABCG2 and that no atorvastatin recommendation is given on that evidence.

**Joint rule.** Rosuvastatin uses both genes as separate inputs, not as one score. The poor-function ABCG2 limit that was read: start rosuvastatin at 20 mg or less. The recommendation is described as based mainly on pharmacokinetics. Asian ancestry is an additional label consideration, not a genotype.

**Missing partner.** ABCG2 is not a gene record. Missing ABCG2 blocks the ABCG2 half only.

**Invalid combinations.** Calling missing ABCG2 normal. Issuing an atorvastatin ABCG2 action. Folding both genes into one function class.

**Partial reporting.** A valid SLCO1B1 statement about rosuvastatin can stand without ABCG2. The ABCG2 half cannot. If SLCO1B1 itself is only a 521 genotype, neither half has an SLCO1B1 phenotype.

**Published guidance.** The separation of the two rosuvastatin inputs is supported. The full joint cells in the supplement figures were not copied.

## Pattern 7. SLCO1B1 and CYP2C9, fluvastatin

**Required inputs.** A valid SLCO1B1 phenotype. A CYP2C9 activity-score phenotype using the same bins as elsewhere: 2 normal, 1 or 1.5 intermediate, 0 or 0.5 poor.

**Independent facts.** Each phenotype is computed on its own gene. CYP2C9 \*2/\*2 is intermediate under the 2020 map even if a local cell still says poor.

**Joint rule.** Fluvastatin uses both phenotypes. They are not a three-gene statin score with ABCG2. The fluvastatin cells were not copied in full.

**Missing partner.** CYP2C9 is an internal gene. If its phenotype is indeterminate or the local \*2/\*2 label is the one that contradicts the 2020 map, that phenotype is not a reliable input. Missing CYP2C9 blocks only the CYP2C9 half.

**Invalid combinations.** Requiring ABCG2 for fluvastatin. Using a 521 genotype as the SLCO1B1 half. Using the local poor label for \*2/\*2 as if it were the current activity-score class.

**Partial reporting.** Whichever of the two phenotypes is actually determinate can be named. A fluvastatin recommendation that needs the missing half is not calculated.

**Published guidance.** The drug-to-gene assignment is supported. A complete fluvastatin dose interpretation is not supported from this project's extracted cells.

## Pattern 8. HLA-B\*15:02, then CYP2C9, phenytoin

**Required inputs.** HLA-B\*15:02 status. CYP2C9 activity score when the order reaches it. Naive versus more than three months of continuous use without a cutaneous reaction. Karnes 2020, PMID 32779747, Table 3. Fosphenytoin follows phenytoin in that table.

**Independent facts.** HLA-B carrier status. CYP2C9 phenotype. HLA-A\*31:01 is not an input. The paper says no association between HLA-A\*31:01 and phenytoin-induced SJS/TEN had been found.

**Joint rule.** The order is fixed. \*15:02 positive and phenytoin-naive: do not use phenytoin or fosphenytoin, and avoid carbamazepine and oxcarbazepine, at any CYP2C9 phenotype, strength Strong. \*15:02 negative: dose from CYP2C9 if known. If HLA-B is negative and CYP2C9 is unknown, the paper allows standard dosing. More than three months of continuous phenytoin without a cutaneous reaction lowers later hypersensitivity risk regardless of \*15:02.

**Missing partner.** Both genes are internal. Untested HLA-B is not the negative branch.

**Invalid combinations.** Using a CYP2C9 dose while describing the patient as HLA-negative if HLA-B was not tested. Adding HLA-A. Treating a negative HLA-B test as the elimination of SJS/TEN risk. The paper's own limit is that a negative test does not eliminate that risk.

**Partial reporting.** A positive \*15:02 avoidance recommendation does not need CYP2C9. A true negative HLA-B result can stand without a CYP2C9 phenotype, and the paper's standard-dosing fallback applies only to that case. An untested HLA-B result yields no phenytoin HLA statement. The CYP2C9 phenotype can still be reported as a CYP2C9 phenotype.

**Published guidance.** Table 3, as read in documents 67 and 68, supports this ordered pattern, including the explicit fallback after a true HLA-B negative. It does not support a fallback after an absent HLA-B test.

## Pattern 9. CYP2C9, CYP2C19, and CYP2D6 as parallel phenotype systems

**Required inputs.** For each gene, its own allele definitions, function values, and diplotype. CYP2D6 also needs integer copy number before a duplication is scored. CYP2C19 needs rapid and ultrarapid separated. CYP2C9 uses the clinical-function column that enters the activity score. Document 44 records that CPIC states substrate dependence. No per-substrate activity table was copied in this audit, and none is created here.

**Independent facts.** Three phenotype calculations. A result, an indeterminate call, or a missing-data state on one gene does not change the other two.

**Joint rule.** None that combines all three phenotypes. The retrieved places where two of them, or one of them plus another gene, meet are patterns 2, 4, 7, and 8. Group 5 stores the three genes in one file. That is a parser fact, not a rule.

**Missing data.** Each gene fails on its own: `not_tested`, `not_covered`, `indeterminate`, `copy_number_unknown`, or `phase_unknown`.

**Invalid combinations.** A panel call of "CYP normal" when one gene is missing. Using CYP2C19 \*17 status inside a warfarin equation. Using a CYP2D6 phenotype as an SLCO1B1 phenotype. Letting a CYP2C9 label stand in for a CYP2C19 label.

**Partial reporting.** Each determinate phenotype can be reported. No three-gene interpretation is available to withhold or to complete.

**Published guidance.** Separate CPIC phenotype systems are supported. A combined CYP2C9–CYP2C19–CYP2D6 clinical rule is not supported, because none was retrieved.

## Pattern 10. F2 and F5, independent carrier risks

**Required inputs.** Each variant's own identity. F2 rs1799963 was verified on the transcript named in document 40. F5 rs6025 has more than one alternate, so a local "T" is `ambiguous_variant` until the alternate is named.

**Independent facts.** Each carrier genotype has a published thrombosis association. Family history appears in local and interpreter text as clinical context.

**Joint rule.** None. No combined genotype score was retrieved. Contraceptive wording in the interpreter is Q-16 and remains unresolved.

**Missing partner.** The other gene is not required in order to report the gene that was tested, and it is not normal by omission.

**Invalid combinations.** A summed risk. An MTHFR-plus-carrier score. A contraceptive recommendation from the interpreter string alone.

**Partial reporting.** A resolved carrier genotype can be reported alone.

**Published guidance.** Separate associations are the status in document 68. A joint clinical rule is not supported.

## Pattern 11. Folate-cycle genes and local combination sentences

**Required inputs.** None that a retrieved formula accepts. The genes are MTHFR, MTR, MTRR, MTHFD1, AHCY, and CBS, plus local sentences that add F2 or F5.

**Independent facts.** MTHFR c.665C>T and c.1286A>C have HGVS identities. They do not have a metabolizer system. ACMG 2013 recommends against MTHFR polymorphism testing for thrombophilia or recurrent pregnancy loss.

**Joint rule.** The pathway is `biological_relationship_only`. The local synergy and "critical risk" sentences are `insufficient_evidence`. They are not specified as conditions in document 70.

**Missing data.** A second folate gene does not repair an MTHFR thrombophilia use.

**Invalid combinations.** Promoting the interaction table to a score. Treating compound heterozygosity for C677T and A1298C as a retrieved phenotype. The compound-heterozygote interpretation was not retrieved.

**Partial reporting.** Genotypes whose identities are resolved can be reported as genotypes. A joint clinical conclusion cannot.

**Published guidance.** The ACMG recommendation that was read supports refusing the thrombophilia use. It does not support the local combination sentences.

## Pattern 12. HFE and other iron genes

**Required inputs for a genotype report.** The resolved HFE genotypes. Phase matters before any compound-heterozygote claim, and that clinical class was not retrieved here.

**Required inputs for a clinical iron class.** Iron studies. GeneReviews NBK1440, as read in task 49, is the source for the clinical caveat.

**Independent facts.** The HFE genotype. Discordant disease may involve HJV, HAMP, TFR2, SLC40A1, or an environmental factor. Those genes were not genotyped.

**Joint rule.** None. Status is `biological_relationship_only`.

**Missing partner.** The other iron genes are not called normal. Their absence does not block reporting a resolved HFE genotype.

**Invalid combinations.** Assigning clinical, biochemical, or non-penetrant disease from genotype alone. The local "no risk" sentence on C282Y heterozygosity is an incorrect clinical claim in document 60.

**Partial reporting.** Genotype yes. Clinical class no, until iron studies exist.

**Published guidance.** The genotype-versus-clinical-class separation is supported by the GeneReviews reading already recorded. A multi-gene iron calculator is not supported.

## Pattern 13. GSTM1 and GSTT1

**Required inputs before a null call.** A validated copy-number method and a positive control for each gene. Zero copies and one or more copies are different results.

**Independent facts.** Each gene's copy state, once measured. Breakpoints are not single bases. GSTT1's primary junction was not opened.

**Joint rule.** None. A local imatinib sentence about double-null status is `statistical_association_only`.

**Missing data.** A failed assay is `no_call`.

**Invalid combinations.** A metabolizer phenotype. A joint toxicity class. Treating failed PCR as null/null.

**Partial reporting.** There is no phenotype to report. A copy-number result can be a molecular observation only after the assay conditions are met. Those conditions are not established in the current knowledge base.

**Published guidance.** No CPIC phenotype scale was retrieved. The statistical sentence is not a rule.

## Pattern 14. HLA-DRB1 literature rows

**Required inputs.** A two-field allele at a stated resolution, and then a source for that allele's claim. Only DRB1\*07:01:01:01 was listed from IPD release 3.66.0. The rest of the local allele list was not extracted. Bases were not read.

**Independent facts.** Individual study rows, some positive and some negative, live in `data/group2_immune.txt`. The FDA lapatinib association is a different evidence class in the same local cell. Q-03 is unresolved.

**Joint rule.** None with HLA-B, and none with phenytoin SJS that overrides pattern 8.

**Missing data.** An unresolved allele is not a negative.

**Invalid combinations.** One cell that treats lapatinib, azathioprine, and vaccine response as one risk. A prescribing rule built from the literature rows.

**Partial reporting.** Not as a phenotype. A future split of the local cell is a specialist decision.

**Published guidance.** Document 68 classifies these rows as statistical associations. That is the status used here.

## Pattern 15. Combinations that were examined and not promoted

These are multi-factor hypotheses that the opened sources do not support as joint rules. They are recorded so that co-occurrence is not later mistaken for a dependency.

| Candidate | What was read | Status |
|---|---|---|
| Oxcarbazepine plus HLA-A\*31:01 | The local row and the phenytoin cross-reference name HLA-B\*15:02 only. The oxcarbazepine PDF was not re-opened | Not a joint rule on the text that was read. Absence from every guideline version was not proved. |
| HLA-B\*57:01 or \*58:01 with \*15:02 | Separate CPIC guidelines for abacavir and allopurinol | Not a co-gene. The local matcher does not have those alleles. |
| MCM6 and LCT | One regulatory variant in one record | Not two genes. |
| CYP3A4, CYP3A5, HMGCR with statins | CPIC 2022 reviewed them and gave no recommendation | Not hidden statin genes. |
| COMT with MTHFR, VDR with GC, IL6 with TNF or CRP, SOD2 with CAT or GPX1, FTO with PPARG, PCSK9 with LPL or APOE, TP53 with a metabolism gene, NLRP3 with TNF | Not found as formal joint clinical rules in the sources opened for document 68 | Not entered. |
| APOE with a second panel gene | Isoform associations that were read are single-locus | Not a co-gene rule. The drug label was not read. |
| Smoking or diet with CYP1A2, NAT2, or GST | Exposures, not partner genes | Not co-gene rules. CYP1A2 has no retrieved phenotype map. |

**Partial reporting.** A single-gene observation can be reported only within its own evidence class. No joint conclusion is available.

**Published guidance.** A complete joint interpretation is not supported for any row in this table.

## Cross-pattern constraints

- A gene may appear in several patterns and still have only one phenotype. CYP2C9's phenotype is an input to warfarin, phenytoin, and fluvastatin. Those are three drug contexts, not three phenotypes.
- Optional guideline text stays optional. Sparse amitriptyline cells are not promoted because the other cells are Strong.
- Document 72's implementation note still stands. The patterns that are specified tightly enough to implement later, after phenotype-layer blockers are fixed, are the phenytoin order, the \*15:02-positive carbamazepine branch, the Strong and Moderate amitriptyline cells after both phenotypes are determinate, and the TPMT name rather than the thiopurine dose. This document does not implement them.
