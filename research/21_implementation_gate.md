# 21. Implementation gate

Date: 23 November 2026.

This gate reads `research/20_clinical_decision_closure.md`. It does not authorize an edit during this task. No knowledge-base file, parser, matcher, report, generated JSON, or test was changed to produce it.

A sentence is listed under “Approved for implementation” only when the closure document supplies exact wording from a retrieved source and a specialist is not required to choose among conflicting actions.

## Approved for implementation

These items are ready as text changes after this research task. They were not applied.

1. Question 3. Replace the HLA-DRB1*07:01 clinical-risk cell with the FDA section 2 lapatinib monitoring sentence. Leave azathioprine pancreatitis and hepatitis B vaccine response out of that cell.
2. Question 6. When the input has TPMT and no NUDT15 result, show the CPIC `NUDT15=No Result` sentences: “Based on TPMT” 30–80% for TPMT intermediate, including the clause that a dose already below the standard start may not need reduction; alternative non-thiopurine therapy for TPMT poor. Show 20–50% only when both genes are intermediate. Do not describe a missing NUDT15 result as NUDT15 normal. Do not merge FDA “10% or less.”
3. Question 12. Keep the C/C, C/T, and T/T rows. Replace the ancestry bullet with the CPIC 2017 wording: non-African algorithm (Strong); African ancestry, dose clinically if CYP2C9*5, *6, *8, and *11 were not tested; if they are known, algorithm first, then 15–30% for one of those alleles and 20–40% for two; rs12777823 in African Americans, 10–25%, with a further 10–25% for two A alleles. Do not label that bullet Moderate.

Question 2’s removal of the MTHFR TT “Pathogenic” ACMG attribution is a neutralization, listed below, not a new clinical sentence.

## Blocked pending specialist decision

- Question 1. MTHFR introduction, L-methylfolate, and homocysteine cut-points. `NO CLINICAL SENTENCE APPROVED.`
- Question 2. Any new pathogenicity word, and any global edit of the ACMG column.
- Question 4. HLA-B*57:01 and *58:01 lead sentences, including allopurinol “contraindicated” versus FDA “higher risk.”
- Question 5. HLA-B*15:02 “even when no alternative exists,” Strong, versus CPIC rows that still mention alternatives and FDA “unless benefits outweigh risks.”
- Question 7. Whether any non-dose PCSK9 sentence remains visible. The dose sentence is neutralized below and is not replaced.
- Question 8. CYP2C19 PPI dose, escitalopram milligrams, and mavacamten milligrams. No `*9/*9` sentence is in scope.
- Question 9. Tamoxifen recurrence and metoprolol dose, including the FDA attributions.
- Question 10. SLCO1B1 simvastatin, atorvastatin, and rosuvastatin actions, including the interpreter alert.
- Question 11. CYP1A2 AC phenotype. The contradiction stays.
- Question 13. DPYD 50% starting dose for partial deficiency beside the FDA partial-deficiency position.
- Question 15. Whether the approved FDA ε4/ε4 ARIA sentence is shown in this lipid report. The wording is identified. Display scope is not.
- Question 16. Whether the shipped F2 contraceptive alert stays. It is not verified.

Question 14 is blocked on the missing document first. A specialist review comes after that document is opened.

## Blocked pending source retrieval

- PharmVar API, HTTP 401. No allele definitions.
- EMA, HCSC, and Swissmedic product information. Index pages returned HTTP 200. Genotype dose statements were not extracted. This blocks escitalopram 5 mg / 10 mg, mavacamten 2.5 mg / 5 mg, rosuvastatin maximum 20 mg, and the EMA donanemab sentence.
- KNMP primary PDFs for the DPWG annotations PA166104958, PA166104995, and PA166182844. The ClinPGx annotations were used only as a third position, not as an override.
- The cited “CPIC 2022” NAT2 isoniazid document (Question 14).
- PMID 41618934 and the May 2026 TPMT possible-intermediate note.
- The PCSK9 55.6% paper.
- The ACMG 2013 erratum.
- The July 2026 DPYD HapB3 0.75 note.
- CPIC carbamazepine phenotype keys. The saved extract has empty phenotype objects, so the *15:02 versus *31:01 assignment of the “no alternative” rows could not be re-labeled from that file.
- A contraceptive or thrombosis guideline for the F2 alert.

## Remove / neutralize

These statements must not remain active clinical claims. The files were not edited.

- Question 2. The assertion that MTHFR TT is an ACMG Pathogenic classification. `REMOVE THIS CLAIM.` The sentence that ACMG does not recommend routine testing can remain.
- Question 7. `Рассмотреть снижение дозы.` `REMOVE THIS CLAIM.` The 55.6% figure is not a prescribing fact until its paper is read. `Не требует коррекции` is not promoted to a guideline.
- Question 8. Do not display “Снижение дозы | CPIC, FDA” for omeprazole, lansoprazole, and pantoprazole as a settled action. No replacement dose is approved.
- Question 8. Do not display mavacamten 2.5 mg / 5 mg as an FDA genotype adjustment. The retrieved FDA section 2 row says an additional genotype adjustment is not necessary. The milligram numbers stay blocked, not confirmed.
- Question 9. Do not cite FDA as the source of tamoxifen recurrence risk or of a metoprolol dose reduction.
- Question 10. Do not cite FDA as the source of an atorvastatin dose reduction.
- Question 14. Do not display the isoniazid 50% / 125% bullet as a CPIC 2022 recommendation until that document is opened.

## Engineering-only follow-up

Safe only after the clinical text above is the text being implemented. Not done now.

- Question 3. One cell edit. Matcher already represents `*07:01 Positive`.
- Question 6. Report branch: if the submission has no NUDT15 field, use the CPIC no-result sentences. Do not add a NUDT15 gene. Do not treat the current matcher as a combined TPMT/NUDT15 result.
- Question 12. Replace one ancestry bullet. Leave C/C, C/T, and T/T matching as it is. Do not add a CYP4F2 or rs12777823 genotype row under VKORC1 as part of this bullet.
- Question 4, after a specialist sentence exists. Add separate genotype cells for `*57:01` and `*58:01`. Do not substring-match them to `*15:02`.
- Question 11. No phenotype edit. The matcher reading the table is an implementation fact, not a decision that AC is intermediate.
- Interpreter alerts that repeat Questions 1, 8, 10, and 16 change only when a specialist approves those sentences. They are not an engineering-only edit.
- No `*9/*9` row is added.

## Explicitly out of scope

See `research/20_out_of_scope_findings.md`.

- F5 Leiden contraceptive alert and the figure RR=34.7.
- F2 rs5896 warfarin dose-reduction line in `data/group4_lipids.txt`.
- Group 7 interaction-table anticoagulation sentence.
- CYP4F2 optional dose increase in the 2017 warfarin PDF.
- Flucytosine, present in the FDA snapshot change log and absent from `data/group9_DPYD.txt`.
- Hydralazine milligrams as a replacement for the isoniazid bullet.
- A new `*9/*9` recommendation.
- Reclassification of every other ACMG-column cell.
