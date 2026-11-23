# Clinical decision register

Date: 23 November 2026. Every question from `09_clinical_review_queue.md` is **unresolved**. No specialist approval was available. No product statement was changed.

Status values used here:

- **Unresolved.** The evidence is conflicting, incomplete, or both. The current sentence stays, and it must not be displayed as if the conflict had been settled.
- **Specialist mandatory.** A clinician has to choose the display sentence. This pass does not make that choice.

There are no resolved clinical decisions in this register.

## Q-01. MTHFR policy and folic acid — unresolved, specialist mandatory

**Local statement.** Group 7 introduction says the genes assess hyperhomocysteinemia as an independent risk factor for thrombosis, cardiovascular disease, pregnancy loss, and neural-tube defects. Section 1.3 tells TT or compound heterozygous patients that they have a reduced ability to use ordinary folic acid and should discuss L-methylfolate, with a homocysteine target usually below 7–8 µmol/L.

**Primary evidence read.** ACMG 2013, PMID 23288205: do not order MTHFR polymorphism testing for thrombophilia or recurrent pregnancy loss; genotype does not change standard folic-acid advice. The methylfolate switch and the numeric targets were not in that recommendation box.

**Not compared.** A later ACMG document was not retrieved. Its absence is not a reversal and not proof that none exists.

**Implication.** A report that repeats the introduction can overstate what the retrieved guideline supports.

**Proposed resolution, not approved.** Keep the current sentences in the source file. Do not present them as an active recommendation until a specialist either cites a newer document or replaces them with the 2013 limits.

## Q-02. ACMG-column words — unresolved, specialist mandatory

**Local statement.** MTHFR TT is `Pathogenic / Risk factor` in the same row that says ACMG does not recommend routine testing. Other tables use the same column for common polymorphisms.

**Evidence.** The 2013 paper does not assign Pathogenic to c.665C>T. No ClinVar or ACMG classification was re-queried for the other genes in this pass.

**Proposed resolution, not approved.** Do not rename the column and do not delete Pathogenic until Q-02 is answered. A report that shows the cell should be able to say the word is a local label, not an ACMG classification. That display rule is a proposal, not an implemented change.

## Q-03. HLA-DRB1*07:01 — unresolved, specialist mandatory

**Local statement.** The positive genotype cell combines lapatinib hepatotoxicity, azathioprine pancreatitis, and lower hepatitis B vaccine response.

**Evidence.** FDA section 2, retrieved 23 November 2026: lapatinib, `*07:01`, monitor liver tests regardless of genotype. CPIC does not use HLA-DRB1 for a recommendation. The other two claims are study annotations in the same file.

**Disagreement.** One cell treats three evidence classes as one risk.

**Proposed resolution, not approved.** Leave the cell unchanged. Do not match it to an abacavir or allopurinol action. A future split needs the specialist's lead sentence for lapatinib.

## Q-04. HLA-B*57:01 and *58:01 — unresolved, specialist mandatory

**Local statement.** The record's stated aim is `*15:02`. Section 1.3 names abacavir and allopurinol as other level A pairs and says they concern other alleles.

**Evidence.** CPIC abacavir: Strong, "Abacavir is not recommended," plus a standard-dosing row. FDA section 1: do not use if `*57:01` positive. CPIC allopurinol: Strong, "Allopurinol is contraindicated." FDA section 2: higher risk of severe skin reactions, without that word.

**Implication.** A `*57:01` or `*58:01` result does not match a recommendation. Adding the rows would choose how to reconcile CPIC and FDA. That choice is not made here.

**Proposed resolution, not approved.** Do not add the alleles until Q-04 is signed. Do not imply they were tested when the report only shows `*15:02`.

## Q-05. HLA-B*15:02 strength — unresolved, specialist mandatory

**Local statement.** A naive `*15:02` carrier is not prescribed carbamazepine, including when no alternative exists. Strength Strong.

**Evidence.** FDA section 1: avoid carbamazepine unless potential benefits outweigh risks. CPIC oxcarbazepine avoidance is Strong in the local file. FDA oxcarbazepine is section 2. The local three-month exception is Optional.

**Proposed resolution, not approved.** Keep both positions visible in the research record. Do not replace the local CPIC summary with the FDA sentence, or the reverse, without a signed choice.

## Q-06. TPMT when NUDT15 is absent — unresolved, specialist mandatory

**Local statement.** Azathioprine percentages were taken at NUDT15 normal. Intermediate: 30–80% if the standard start is at least 2 mg/kg/day. Both genes intermediate: 20–50%.

**Evidence.** CPIC guideline id 100428, version 72, is a two-gene guideline. FDA section 1 says "TPMT and/or NUDT15" and refers specific doses to the label.

**Implication.** The matcher cannot see NUDT15. Showing 30–80% from a TPMT-only file states a condition the laboratory did not report. Assuming NUDT15 normal would invent a result.

**Proposed resolution, not approved.** Do not add NUDT15. Do not delete the percentages from the conditional CPIC text. Until Q-06 is signed, those percentages are unresolved recommendations and must not be treated as an unconditional active dose. The qualitative poor-metabolizer warning can remain identified as a TPMT phenotype statement that still does not prove NUDT15 status.

## Q-07. PCSK9 dose — unresolved, specialist mandatory

**Local statements.** A level 3 row says 55.6% greater LDL-C reduction. A physician bullet says consider a dose reduction. Another bullet says R46L does not require correction.

**Evidence.** PCSK9 is not an actionable CPIC gene and is not in the FDA associations table retrieved 23 November 2026. The percentage's paper was not re-read.

**Proposed resolution, not approved.** The dose bullet stays in the file and is classified as an unsupported prescribing suggestion. It is not an active recommendation. No SLCO1B1 rule is copied onto PCSK9.

## Q-08. CYP2C19 — unresolved, specialist mandatory

**Local statements.** One row reduces the dose of omeprazole, lansoprazole, and pantoprazole and cites CPIC and FDA. Escitalopram PM is 5 mg start and 10 mg maximum, cited to HCSC and Swissmedic. Mavacamten PM is 2.5 mg start and 5 mg maximum, cited to FDA and EMA. The interpreter names ticagrelor or prasugrel for selected loss-of-function diplotypes.

**Evidence.** FDA, 23 November 2026: pantoprazole section 1, no adult dose adjustment; omeprazole, lansoprazole, dexlansoprazole, and escitalopram section 3; mavacamten section 2, titration already accounts for genotype. Citalopram section 1 remains a 20 mg maximum for poor metabolizers. HCSC, Swissmedic, and EMA pages were not opened.

**Proposed resolution, not approved.** Do not edit the table. The grouped PPI citation of FDA is a known source-scope error and stays flagged. CPIC may still have drug-specific recommendations; those classifications were not copied into a new universal dose.

## Q-09. CYP2D6 tamoxifen and metoprolol — unresolved, specialist mandatory

**Local statements.** Tamoxifen IM/PM: reduced efficacy and breast-cancer recurrence, cited CPIC and FDA. Metoprolol PM: reduce the dose, cited FDA.

**Evidence.** CPIC tamoxifen poor metabolizer is Strong for alternative hormonal therapy. FDA says the efficacy impact is not well established. CPIC metoprolol poor metabolizer is Moderate: lowest starting dose, titrate, monitor bradycardia, or another beta-blocker. FDA metoprolol is section 3. Intermediate tamoxifen has both Optional and Moderate rows in the extract.

**Proposed resolution, not approved.** Do not pick one sentence. Do not cite FDA as the author of the recurrence claim or of a metoprolol dose cut.

## Q-10. SLCO1B1 — unresolved, specialist mandatory

**Local statements.** TC and CC share a several-fold concentration increase, rhabdomyolysis, and a switch toward pravastatin or rosuvastatin. CC adds a 20 mg rosuvastatin maximum and `Pathogenic / Risk factor`. Atorvastatin 521 CC says reduce the dose, cited CPIC and FDA.

**Evidence.** FDA simvastatin is section 2, with higher myopathy risk and higher risk at 80 mg. FDA atorvastatin 521 CC is section 3. The 20 mg figure's HCSC and Swissmedic labels were not opened. CPIC's statin guideline also uses ABCG2 and CYP2C9.

**Proposed resolution, not approved.** A simvastatin-specific warning is the only FDA statement that matches section 2. The broader switch and the atorvastatin FDA citation stay unresolved. They are not to be shown as one class-wide active recommendation.

## Q-11. CYP1A2 AC — unresolved, specialist mandatory

**Local statements.** Section 4.2 calls AC and CC slow. Section 4.3 calls AC intermediate and CC slow.

**Evidence.** No CPIC gene record. No page retrieved on 23 November 2026 assigns AC. The matcher follows the table. `docs/CYP1A2_RS762551_PHENOTYPE_REVIEW.md` already forbids an edit without a source.

**Proposed resolution, not approved.** No resolution. AC is not reclassified.

## Q-12. VKORC1 ancestry — unresolved for the ancestry paragraph; algorithm statement not in dispute

**Local statements.** C/C, C/T, and T/T use a Gage or IWPC algorithm with CYP2C9 `*2` and `*3`, not a VKORC1-only percentage. A separate paragraph gives ancestry-specific rules and a 15–30% CYP2C9 adjustment.

**Evidence.** CPIC guideline id 100425 returned no recommendation rows. FDA section 1 says to choose the initial warfarin dose from clinical and genetic factors and follow the INR. The ancestry paragraph was not re-read from `https://www.clinpgx.org/guideline/PA166251465` in this pass.

**Proposed resolution, not approved.** Leave every VKORC1 sentence unchanged. The algorithm statement is supported by the sources that were retrieved. The ancestry paragraph is unverified here, so it is not confirmed and not deleted.

## Q-13. DPYD partial deficiency — unresolved, specialist mandatory

**Local statement.** Activity score 1 or 1.5 starts at 50% less. Score 0.5: avoid or use a strongly reduced dose. Score 0: avoid. Tegafur is not actionable.

**Evidence.** FDA fluorouracil section 1: insufficient data to recommend a partial-deficiency dose; no dose has proven safe in complete deficiency. CPIC still publishes activity-score reductions. Flucytosine avoidance is FDA and is absent locally.

**Proposed resolution, not approved.** Do not average the two partial-deficiency positions. Do not add flucytosine until Q-13 includes it. Keep tegafur not actionable.

## Q-14. NAT2 — unresolved, specialist mandatory

**Local statement.** Isoniazid slow acetylators: 50% dose reduction; rapid: 125% or twice daily, cited "CPIC 2022." Hydralazine is monitoring for drug-induced lupus, without the CPIC milligram text.

**Evidence.** The CPIC catalog of 23 November 2026 has hydralazine, not isoniazid, as the actionable NAT2 drug. That does not prove a 2022 document with the local numbers never existed. FDA lists both drugs under nonspecific NAT in section 3. Amifampridine is the NAT2 section 1 drug.

**Proposed resolution, not approved.** Do not replace the isoniazid bullet with the hydralazine doses. Do not add amifampridine until the label is the cited source.

## Q-15. APOE antibodies — unresolved, specialist mandatory

**Local statement.** E4/E4 risk includes Alzheimer disease, coronary disease, and ARIA with amyloid antibodies, without naming donanemab-azbt or lecanemab-irmb.

**Evidence.** FDA section 1 names those two drugs for ε4/ε4. No actionable CPIC APOE pair.

**Proposed resolution, not approved.** Do not add the drug names until a specialist accepts the initiation warning. Do not extend it to E3/E4 from this table. Do not create a statin dose from APOE.

## Q-16. F2 contraceptive alert — unresolved, specialist mandatory

**Local statement.** Interpreter alerts say hormonal contraceptives are not recommended for F2 `GA` or `AA`.

**Evidence.** No contraceptive guideline was retrieved for F2. CPIC has no F2 dosing guideline. The sentence is in code, so it is already user-visible.

**Proposed resolution, not approved.** Do not delete it only because this pass lacked the guideline, and do not treat shipment as approval. It stays a specialist-review warning, not a newly verified contraindication.

## Register summary

| State | Questions |
|---|---|
| Resolved | None |
| Unresolved, specialist mandatory | Q-01 through Q-16 |
| Safe to implement without a specialist | None of the clinical questions |
