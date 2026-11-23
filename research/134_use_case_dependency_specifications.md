# 134. Use-case dependency specifications

Accessed 23 November 2026. Research only. Mandatory means the primary output stays incomplete when the input is absent. Optional means the output may proceed without it, and the missing optional fact is recorded rather than filled. The expected output is the output a complete implementation would be allowed to consider. It is not authorized by this document.

## Shared pharmacogenomic requirements

These apply to UC-PGX-01 through UC-PGX-21. UC-PGX-22 does not inherit them as a reason to calculate a thrombophilia phenotype.

| Item | Requirement | If absent |
|---|---|---|
| Intended user | Laboratory reviewer. Sign-off stays human | A software-chosen recommendation is not a result |
| Assay identity, version, and `test_scope` | Mandatory before any gene is treated as tested. Document 62 | The gene is `not_tested` |
| Regions and known gaps | Mandatory before a negative or a reference allele | `not_covered` |
| Build and transcript | Mandatory when the result is a coordinate or coding HGVS | `ambiguous_variant` |
| Patient chart | Not stored. Only the gates named on each use case | The gated output is withheld |
| Family data | Not required for these pharmacogenomic outputs | Phase that needed parents stays `phase_unknown` |
| Software | A versioned rule that returns phenotype, recommendation, evidence status, and missing-data state as separate values. Document 105. Not built | The string matcher may quote a cell. That quotation is not this specification |
| Human review | Required wherever document 12 has an open question, wherever two sources disagree, and before any dose text is treated as the laboratory’s result | The open question stays visible |

Evidence class for a guideline output is the class document 75 already used: a clinical guideline table that was read. A local cell that says FDA is not a regulatory statement until the label is opened. Document 78.

## UC-PGX-01. Clopidogrel and CYP2C19

Objective: assign a CYP2C19 metabolizer class, and keep any clopidogrel sentence inside the table that was read. User: laboratory reviewer. Genes: CYP2C19, mandatory. Alleles: phased stars the assay actually tested. *1 is not the default for untested sites. Phenotype rule: S01 and S02 Table 1. *17/*17 ultrarapid, *1/*17 rapid, *1/*1 normal, loss-of-function heterozygotes and homozygotes as in the computable set. Evidence: S01 for clopidogrel implications. Source version: 2022 clopidogrel update and 2020 PPI table for the bins. Assay: sites that define the called stars, including *17. Context: none for the phenotype. Co-gene: none. Software: must refuse the collapsed local rapid/ultrarapid row and must refuse SX-01. Expected output: one class for a determinate diplotype. Limitations: decreased-function combinations beyond the examples that were read are not restated. Regulatory labels were not opened. Human review: required before a drug action is added. The bleeding sentence is not that action.

## UC-PGX-02. Warfarin

Objective: a dose estimate for INR 2–3, or an explicit refusal. Genes: CYP2C9 and VKORC1, both mandatory. Optional and external: CYP4F2*3 when the result exists; rs12777823 only under the African-ancestry condition in S04. Alleles: the CYP2C9 alleles the chosen equation uses; rs9923231 on a stated strand. Phenotype rule: none for VKORC1. CYP2C9’s metabolizer label is not the dose. Evidence: S04. S23 is a parallel method and is not an input to S04. Source version: CPIC 2017, which replaced 2011. Assay: both genotypes inside validated intervals. Context: every covariate the chosen equation lists. Mandatory. Coefficients were not recopied, so the equation is not executable from this series even when covariates exist. Family: none. Software: must refuse a blank covariate and must not emit both methods as one number. Expected output: no dose from the current record. Limitations: Q-12 leaves the ancestry paragraph unverified. Human review: required before a method is chosen.

## UC-PGX-03. TPMT phenotype

Objective: the TPMT metabolizer name. Gene: TPMT. Alleles: phased stars. *3A only when *3B and *3C are in cis. Phenotype rule: 2025 table used in documents 45 and 56. Evidence: that table. Source version: the 2025 table. The May 2026 sentence was not re-opened and is not the rule. Assay: the sites that define the called stars. Context: none for the name. Co-gene: NUDT15 is optional for this objective and mandatory for UC-PGX-04. Software: must emit the name without a dose. Expected output: normal, intermediate, possible intermediate, poor, or indeterminate for a diplotype the table defines. Limitations: possible-intermediate needs the diplotype the table uses. Human review: required if the May 2026 note is later opened and disagrees.

## UC-PGX-04. Thiopurine dose

Objective: a starting-dose cell for azathioprine, mercaptopurine, or thioguanine. Genes: TPMT and NUDT15, both mandatory. Alleles: each gene’s own diplotype. Phenotype rule: each phenotype first, then the table. No combined name. Evidence: three cells quoted from the local CPIC text, PMID 41618934. Source version: that citation. The full 2025 PDF was not re-fetched. Assay: both genes on the menu. Context: the starting-dose setting the quoted cell uses. The local example is at least 2 mg/kg/day. Co-gene: NUDT15. Software: must treat a missing NUDT15 result as `partner_gene_missing`. Expected output: no dose from the current panel. The three quoted cells are the only cells that may be considered after both phenotypes exist. Limitations: unread cells, including poor plus poor, stay unread. Q-06 is unsigned. Human review: required before any percentage is the laboratory’s result.

## UC-PGX-05. Carbamazepine

Objective: one row of the local four-row table. Genes: HLA-B mandatory. HLA-A mandatory except for the *15:02-positive avoidance branch. Alleles: two-field carrier status. *15:11 is a different allele. Phenotype rule: carrier class, not a metabolizer. Evidence: local quotation of PMID 29392710. The PDF was not re-opened in the co-gene pass. Source version: the 2017/2018 citation. Assay: stated resolution and the allele menu. A negative is limited to that menu. Context: naive patient, unless three months of tolerance are documented. Family: none. Software: must not read a missing HLA-A file as negative. Expected output: the positive-avoidance branch can be considered from the quotation when the positive call is real. The other rows wait for HLA-A. Limitations: Q-05, FDA section 1 uses different strength wording. Human review: required for the strength conflict and for the tolerance row.

## UC-PGX-06. Oxcarbazepine

Objective: the local one-gene avoidance statement. Gene: HLA-B. Allele: *15:02 positive. Phenotype rule: carrier. Evidence: the local row. The dedicated PDF was not re-opened, so absence of HLA-A from every version of that guideline was not proved. Assay: same resolution limits as UC-PGX-05. Context: the row that was read does not add the carbamazepine tolerance table. Co-gene: HLA-A is not an input on that text. Software: must not import the carbamazepine both-negative row. Expected output: the local sentence, labeled as a local quotation. Limitations: guideline permission is narrower than UC-PGX-05 because the PDF was not the source. Human review: required before the sentence is treated as the re-read guideline.

## UC-PGX-07. Phenytoin and fosphenytoin

Objective: the ordered Table 3 action. Genes: HLA-B, then CYP2C9. HLA-A is not an input. Alleles: *15:02 carrier status; CYP2C9 diplotype for the activity score when the HLA branch leaves a dose. Phenotype rule: S03. *2/*2 is intermediate. Evidence: Karnes 2020 Table 3, PMID 32779747. Source version: the 2020 update. Assay: HLA resolution and the CYP2C9 sites. A negative HLA-B result is an assay result, not an empty field. Context: naive versus more than three months without a cutaneous reaction. Software: must refuse the standard-dose fallback when HLA-B was not tested, and must not use the local poor label for *2/*2. Expected output: avoidance when *15:02 is positive and the patient is naive, at any CYP2C9 phenotype. Otherwise the CYP2C9 branch only after a real negative or the history exception. Limitations: the pediatric CYP2C9 dose is described in document 75 as extrapolated. Human review: required for that pediatric applicability and for any stale local label.

## UC-PGX-08. Amitriptyline

Objective: one Table 4 cell for higher starting doses in depression. Genes: CYP2D6 and CYP2C19, both mandatory. CYP2C9 is not an input. Alleles: a determinate CYP2D6 activity-score phenotype with an integer copy number when a duplication is scored; a CYP2C19 class with rapid and ultrarapid apart. Phenotype rule: documents 45 and 50. Evidence: Hicks 2017 Table 4. Source version: PMID 27997040. Assay: CYP2D6 structural and dropout fields before *1/*1 or a duplication. Context: the depression dose setting. Neuropathic-pain doses were not copied. Optional: extension to other tertiary amines, which the paper marks Optional. Software: must not select a cell from xN or from the collapsed CYP2C19 row, and must not treat Optional as Strong. Expected output: no joint cell from the current local labels. Strong and Moderate cells can be considered only after both phenotypes are determinate. Limitations: most mixed non-normal pairs are Optional because the data are sparse. Human review: required for Optional cells and for any single-gene aside.

## UC-PGX-09. SLCO1B1 statins

Objective: an SLCO1B1 function class for simvastatin, atorvastatin, lovastatin, pravastatin, or pitavastatin. Gene: SLCO1B1. Alleles: a phased diplotype using rs4149056 and rs2306283 where the star requires them. Phenotype rule: S05 Table 1. No activity score. Evidence: the 2022 guideline. Source version: 11 March 2022, replacing 2012 and 2014. Assay: both sites and phase. Context: kidney, liver, and interacting drugs are limits in the tables, not genes. Co-gene: none for these drugs. Software: must report 521 TT, TC, or CC as bases. Expected output: no function class from the local 521 rows. Limitations: Q-10. The local switch and the atorvastatin FDA citation stay unresolved. Human review: required before a statin action is attached to 521.

## UC-PGX-10. Rosuvastatin

Objective: separate SLCO1B1 and ABCG2 recommendations. Genes: SLCO1B1 and ABCG2. ABCG2 is mandatory for its half and is not a record. Alleles: SLCO1B1 diplotype; rs2231142 C/C, heterozygous, or A/A. Phenotype rule: transporter function, not a metabolizer score. Evidence: S05. One poor-function limit was read. Supplement figures were not copied in full. Context: the ancestry-related dosing note is not a genotype. Software: a missing ABCG2 result blocks only that half. Expected output: neither half from the current panel. Limitations: no atorvastatin action was given for ABCG2. Human review: required before the unread supplement cells are used.

## UC-PGX-11. Fluvastatin

Objective: separate SLCO1B1 and CYP2C9 recommendations. Genes: both mandatory for a complete reading. Alleles: SLCO1B1 diplotype; CYP2C9 diplotype for the activity score. Phenotype rule: S05 for both, using the CYP2C9 score defined elsewhere. Evidence: S05. Source version: 2022. Context: the same clinical limits as UC-PGX-09. Software: a missing CYP2C9 phenotype blocks only that half, and a 521 genotype does not satisfy the SLCO1B1 half. Expected output: the SLCO1B1 half is blocked. A CYP2C9 phenotype token that UC-PGX-07 would accept can be stated as a CYP2C9 phenotype, not as a fluvastatin recommendation by itself. Limitations: the full fluvastatin figure was not copied. Human review: required before the two halves are written as one score.

## UC-PGX-12. Fluoropyrimidines and DPYD

Objective: a DPYD activity-score phenotype for a pattern that was called computable, with the dose conflict left visible. Gene: DPYD. Alleles: HGVS on a named transcript. NM_000110.3 and NM_000110.4 are not interchangeable. Phenotype rule: published values 0, 0.5, and 1, and bins 2, 1 or 1.5, and 0 or 0.5. Evidence: S09. DPWG’s table is a second rule for the compounds it does not score. The 9 July 2026 note is not the value. Source version: workbook 26 October 2026 at 0.5, and the 2017 bins. Assay: the tested-site list. Mandatory before score 2. Context: none for the score. The partial-deficiency dose is Q-13. Software: must not average CPIC and DPWG and must not apply 0.75. Expected output: phenotype only for the computable patterns under the published values. Limitations: c.1236G>A is not the HapB3 causal base. Human review: required for Q-13 and for CF-02.

## UC-PGX-13. CYP2D6 phenotype

Objective: the metabolizer class for an integer diplotype in document 57’s computable set. Gene: CYP2D6. Alleles: the stars in that set, with *5 only when a deletion assay supports it. Phenotype rule: 2019 consensus thresholds. *41’s activity value is versioned. Both published values leave *1/*41 normal. The local intermediate label matches neither. Evidence: S07 and S08. Source version: consensus online 24 October 2019, workbook 26 October 2026. Assay: integer copy number, hybrid identity, and a dropout statement before a duplication or a complete *1/*1. Context: none for the phenotype. Software: xN does not select ultrarapid. Expected output: the class for the computable integer tokens only. Limitations: this use case includes no drug. Human review: required before any drug sentence is attached.

## UC-PGX-14. Tamoxifen and metoprolol

Objective: a drug action. Gene: CYP2D6. Phenotype rule: UC-PGX-13, which does not supply the action. Evidence: the local sentences attribute recurrence and a dose cut to sources that the retrieved CPIC and FDA texts do not both support. Source version: Q-09. Assay: as UC-PGX-13. Context: none stored that would choose between the sources. Software: must not cite FDA as the author of the local recurrence claim. Expected output: no action. Limitations: intermediate tamoxifen has more than one strength in the extract that was read. Human review: Q-09 is the review.

## UC-PGX-15. NAT2

Objective: a 2025 metabolizer class, and only then a hydralazine statement that was actually read. Gene: NAT2. Alleles: PharmVar cores, including c.803. Local *6A and *7B are not those cores until a nucleotide crosswalk exists. Phenotype rule: rapid, intermediate, poor, indeterminate. Evidence: S12 for the class names. The hydralazine milligram text was not the local sentence. The isoniazid percentages cite a 2022 document that was not opened. Source version: 2025 table and the 11 March 2024 core switch. Assay: phased defining variants including c.803. Context: none that repairs the allele name. Software: must not rename *6A. Expected output: no class from the legacy strings. Limitations: Q-14. Human review: required for any isoniazid or hydralazine sentence.

## UC-PGX-16. Abacavir

Objective: an HLA-B*57:01 carrier statement and only then the drug rule. Gene: HLA-B. Allele: *57:01 at the resolution of its own guideline. The local genotype cell is *15:02. Phenotype rule: none stored. Evidence: the allele is named as another CPIC guideline. The row was not loaded. Source version: not pinned as a local result. Assay: an HLA assay that includes this allele. A *15:02 test does not include it by implication. Context: none. Software: must not match *15:02 to abacavir. Expected output: no result. Limitations: Q-04. CPIC and FDA strength were not reconciled because the row does not exist. Human review: Q-04.

## UC-PGX-17. Allopurinol

Objective: HLA-B*58:01. The specification is the same shape as UC-PGX-16. The drug and the allele differ. Expected output: no result. A *15:02 result is not an allopurinol result.

## UC-PGX-18. APOE isoform

Objective: ε2, ε3, or ε4 for a stored unambiguous pairing. Gene: APOE. Alleles: rs429358 and rs7412 on NM_000041.4. Phase is mandatory when both sites are heterozygous. Phenotype rule: the isoform table. It is not a drug phenotype. Evidence: S17 for the base identities. Document 78 permits the five isoforms as identity. Source version: the Medical Genetics Summary revised 25 November 2024, as previously read. Assay: both sites. Context: none for the isoform. Software: must ignore line 59’s reversed ε2 base. Expected output: the isoform for E2/E2, E2/E3, E3/E3, E3/E4, and E4/E4 when phase is fixed. E2/E4 is not in the file. Limitations: disease sentences in the same record are not the isoform. Human review: required before any disease or drug sentence is added.

## UC-PGX-19. Amyloid-antibody labeling

Objective: a label statement for ε4/ε4. Depends on UC-PGX-18. Evidence: FDA section 1 was identified by name. The label PDF was not read. Q-15. Expected output: no label statement. The isoform may still be the UC-PGX-18 output. Human review: Q-15. The statement is not extended to E3/E4 from the table that was read.

## UC-PGX-20. Proton-pump inhibitors

Objective: a dose for a named PPI. Gene: CYP2C19. Phenotype rule: the bins in UC-PGX-01. Evidence: the local row cites CPIC and FDA for a grouped dose. Retrieved FDA sections differ by drug. Pantoprazole section 1 was not an adult dose adjustment. Source version: Q-08. Context: adult versus child was not re-derived. Software: must not apply one dose to omeprazole, lansoprazole, and pantoprazole because they share a cell. Expected output: no grouped dose. Limitations: CPIC may still have drug-specific recommendations. They were not copied as a new universal dose. Human review: Q-08.

## UC-PGX-21. F2 and F5

Objective: a carrier genotype for the gene that was tested. Genes: each is independent. F2 alleles: rs1799963 as read for MI-15. F5: an HGVS allele, which the local T is not. Phenotype rule: none. `not_applicable` for a metabolizer request. Evidence: descriptive for F2. The 30% and 3x figures are not a formal scale. No joint guideline. Context: family history appears in an interpreter alert and is not a stored gate. Co-gene: MTHFR is not an input. Software: must not add the genes into a score and must not treat the contraceptive alert as a retrieved contraindication. Expected output: an F2 description when the alleles match. No F5 Leiden call from a bare T. Limitations: Q-16. Human review: Q-16.

## UC-PGX-22. MTHFR thrombophilia testing

Objective: none that this catalogue will specify. ACMG 2013 recommends against using these polymorphisms as a thrombophilia or recurrent-pregnancy-loss test. Activity can be described as lower, inside that document’s wording. A second folate gene, F2, or F5 does not create a score. Expected output: no thrombophilia interpretation. Human review: Q-01, if the local advice is reconsidered. This use case does not ask for that reconsideration.

## Shared diagnostic requirements

These apply to UC-DX-01 through UC-DX-10. They are not added to the pharmacogenomic rules.

| Item | Requirement | If absent |
|---|---|---|
| Product scope | An explicit decision that Mendelian review is in scope. Document 26. Not made | `not_in_scope` |
| VCF contract | Document 90. Version, contigs, build, and a genotype when zygosity is used | `rejected_input` or no genotype conclusion |
| Assay class claim | Document 91. The method name is not the claim | `not_in_validated_class` |
| Frequency, consequence, ClinVar, ClinGen, HPO | Pinned releases. Document 99. Not downloaded | That stage does not run. No imputed phenotype and no benign inference from frequency |
| Family data | Mandatory only for de novo, parent of origin, or trans | Those statements are withheld. Zygosity can still be described |
| Software | The stages in document 89. Not built | No candidate list |
| Expected output | A draft whose result class a reviewer chooses. Document 97 | An empty draft is inconclusive |
| Human review | Mandatory before any result class | The software does not sign |

## Diagnostic use cases

The ten diagnostic rows share that table. The only mandatory differences are:

| ID | Additional mandatory input | Additional rule |
|---|---|---|
| UC-DX-01 | A stated indication and gene-disease validity for that indication | Validity does not transfer across diseases |
| UC-DX-02 | HPO terms the clinician supplied for the neurological phenotype | Missing terms turn phenotype ranking off |
| UC-DX-03 | Validity for the cardiovascular disease named on the order | A warfarin row is not that validity |
| UC-DX-04 | Germline sample type, and an opted-in secondary-findings policy if incidental findings are in the order | An unlabeled tumor is `not_applicable` to a germline rule. The ACMG SF list was not copied |
| UC-DX-05 | The metabolic indication. Iron studies if the question is an HFE clinical class | Those studies are not in the VCF |
| UC-DX-06 | The inheritance model the indication uses, and genotypes that can support it | Two unphased heterozygous variants stay phase-unknown |
| UC-DX-07 | HPO terms. This is the mode that cannot start without them | No textbook phenotype is inserted |
| UC-DX-08 | At least one parental genotype, identified as that parent | A trio does not validate a variant class the assay did not claim |
| UC-DX-09 | A named CNV or structural caller and its validation | Read-depth absence is not a deletion call |
| UC-DX-10 | A mitochondrial genome claim and the laboratory’s heteroplasmy rule | WES does not supply this by default. No mtDNA gene is in the 44 |

No production file was changed.
