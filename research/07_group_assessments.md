# Deliverable 3 — group-level assessment

Assessed 23 November 2026. Completeness here means coverage of authoritative prescribing sources, not the number of annotation rows.

## Group 1 — detoxification (`group1_detox.txt`)

SOD2, CAT, GPX1, NQO1. Four gene records, 21 sections.

Completeness: high for embedded study annotations, low for guidelines. CPIC has no actionable pair for any of them. CAT is absent from the CPIC gene table, and the local file already says so. FDA associations: none of these symbols.

Most important gap: the recommendation bullets can be read as clinical actions even though the sources retrieved are level C or D associations, or are not in CPIC at all.

Outdated risk: NQO1 annotations that mention warfarin or fluorouracil can be mistaken for the CYP2C9, VKORC1, or DPYD guidelines.

Priority: label the evidence class. Do not add doses.

Specialist review: NQO1, if any row is allowed to change a warfarin or fluorouracil sentence. The other three need review only if their bullets are promoted.

## Group 2 — immune (`group2_immune.txt`)

IL6, TNF, HLA-DRB1, NLRP3, CRP. Five records, 25 sections. This file holds the largest annotation dumps: TNF has 115 pharmacogenomic rows and HLA-DRB1 has 125.

Completeness: broad as a literature extract, poor as a prescribing base. The only FDA therapeutic association retrieved for this group is lapatinib and HLA-DRB1*07:01, and that row says to monitor liver tests regardless of genotype.

Most important gap: the `*07:01 Positive` genotype cell merges lapatinib, azathioprine pancreatitis, and hepatitis B vaccine response into one risk sentence.

Outdated or over-strong: the local note that CPIC guidelines do not mention HLA-DRB1 still matches the guideline catalog retrieved today. The genotype cell is stronger than the FDA sentence stored elsewhere in the same file.

Priority: split that genotype cell. Do not import CPIC abacavir or allopurinol rules into HLA-DRB1.

Specialist review: HLA-DRB1 now. IL6, TNF, NLRP3, and CRP if bullets are shown as prescribing advice.

## Group 3 — vitamins (`group3_vitamins.txt`)

MTHFD1, VDR, GC, HFE, FUT2. Five records, 20 sections.

Completeness: these are not CPIC pharmacogenes, except that VDR has two level D pairs and no guideline. HFE is a hereditary-hemochromatosis gene. The diagnostic guideline was not retrieved, so no diagnostic recommendation is proposed.

Most important gap: HFE disease genotypes and drug annotations share one gene record. MTHFD1's genotype extract has no reference homozygote and no rsID.

Priority: separate HFE diagnosis from drug annotations after a specialist opens a current hemochromatosis guideline. Do not fill that guideline from memory.

Specialist review: HFE. VDR and FUT2 only if a dose or a clinical action is generated.

## Group 4 — lipids and thrombosis (`group4_lipids.txt`)

APOE, F2, F5, LPL, PCSK9. Five records. F5 is in the CPIC gene table at level C and is not actionable. APOE is in the gene table at level D.

Completeness: isoform and thrombophilia genotypes exist. The FDA ARIA statements for APOE ε4/ε4 and donanemab-azbt and lecanemab-irmb are absent. CPIC has no statin dose for APOE, LPL, or PCSK9. The CPIC statin guideline uses SLCO1B1, ABCG2, and CYP2C9.

Most important gap: PCSK9 already suggests considering a statin dose reduction from a level 3 association. That sentence has no CPIC or FDA support in the sources retrieved. The 55.6 percent figure was not re-verified.

Outdated risk: treating E4 only as a lipid allele now misses a regulatory drug-safety statement. That is missing information, not a contradiction of the statin association.

Priority: specialist review of the PCSK9 dose sentence, then a sourced APOE ARIA statement that is not merged with statin response.

Specialist review: PCSK9 now. APOE before any ARIA sentence is displayed. F2 and F5 if a result is turned into an anticoagulant or contraceptive instruction.

## Group 5 — core pharmacogenetics (`group5_pharmaco.txt`)

CYP2C9, CYP2C19, CYP2D6, CYP1A2, SLCO1B1. Five records, 15 sections. This is the densest prescribing text in the older groups.

Completeness: the main phenotypes and several high-harm drugs are present. Structured CPIC recommendations are missing for many actionable pairs. CYP2D6 has no activity scores, hybrid alleles, or copy-number method. CYP1A2 is not a CPIC gene, and its AC phenotype contradicts itself inside the file. That contradiction is already documented and remains unresolved.

Most important gaps: CYP2D6 allele architecture; tamoxifen wording; CYP2C19 proton-pump inhibitor wording; SLCO1B1 statins other than simvastatin; CYP2C9 NSAIDs other than celecoxib.

Outdated or conflicting: local PPI "reduce the dose," cited to FDA, versus pantoprazole in FDA section 1 (no adult adjustment) and omeprazole, lansoprazole, and dexlansoprazole in FDA section 3, where a safety or response effect is not considered established. Escitalopram is section 3; citalopram is section 1. Mavacamten's local dose differs from the FDA statement that titration already accounts for CYP2C19. The tamoxifen recurrence sentence differs from the FDA efficacy statement, while CPIC still recommends alternative hormonal therapy for CYP2D6 poor metabolizers. Metoprolol is a CPIC Moderate poor-metabolizer recommendation and an FDA section 3 row. Ibuprofen is a CPIC recommendation and an FDA section 3 row. Simvastatin is FDA section 2; atorvastatin 521 CC is section 3.

Priority: this group is first in the roadmap, with CYP2D6 first inside it.

Specialist review: all five genes before display text changes. CYP1A2 review is already pending.

## Group 6 — nutrigenetics (`group6_nutrigen.txt`)

ACTN3, MCM6 / LCT, COMT, FTO, PPARG. Five records, 15 sections. No FDA association and no actionable CPIC pair. COMT is named in the CPIC opioid guideline, and every COMT pair retrieved has `usedforrecommendation` false. The downloaded opioid recommendations are keyed by CYP2D6.

Completeness: genotype tables exist. Prescribing evidence was not found. The MCM6/LCT table does not cite its rsID in a way this pass could confirm, so the direction of the persistence allele is unverified.

Most important gap: do not let the COMT opioid guideline title become a Val158Met dose.

Priority: mark the group as non-prescribing. Cite the lactase rsID only with a sequence source.

Specialist review: only if the report emits diet, training, or drug advice from these genotypes.

## Group 7 — folate (`group7_folate.txt`)

MTHFR, MTR, MTRR, AHCY, CBS. Five records. The introduction says hyperhomocysteinemia from this pathway is an independent risk factor for thrombosis, cardiovascular disease, pregnancy loss, and neural-tube defects.

Completeness against the ACMG 2013 MTHFR guideline: the C677T table exists, and the testing policy in that guideline is not what the introduction or the methylfolate bullet says. CPIC has MTHFR pairs and no MTHFR guideline. MTRR is level D. MTR, AHCY, and CBS are not in the CPIC gene table.

Most important gap: the ACMG column marks MTHFR TT as Pathogenic / Risk factor. The ACMG document that was read does not classify the polymorphism that way, and it says not to order the test for thrombophilia or recurrent pregnancy loss. It also says MTHFR status does not change standard folic-acid supplementation.

Outdated: the group introduction is broader than the 2013 guideline. No newer ACMG reversal was retrieved. Absence of a newer document in this pass is not proof that none exists.

Priority: this is the highest-priority non-CPIC correction. A specialist should decide the patient-facing wording.

Specialist review: MTHFR now. MTR for the ACMG column. AHCY and CBS if deficiency and a common polymorphism are reported as one phenotype.

## Group 8 — carcinogens and TP53 (`group8_onco.txt`)

CYP1A1, NAT2, GSTP1, GSTM1, GSTT1, TP53. Six records. Pharmacogenetics sections for CYP1A1, GSTP1, GSTM1, GSTT1, and TP53 are empty, which matches the absence of a CPIC dose guideline. NAT2 is the exception.

Completeness: NAT2 acetylator genotypes are present. The CPIC hydralazine guideline (id 6478852, version 19) and its Moderate dose statements are not stored as recommendations. FDA amifampridine is a NAT2 section 1 row and is absent. GST deletions are represented. TP53 mixes Pro72Arg with cancer hotspots.

Most important gap: NAT2 doses, kept separate from the weaker FDA "nonspecific NAT" hydralazine row. TP53 record splitting.

Priority: NAT2 after the group 5 dose conflicts. TP53 before any hotspot is matched like a pharmacogenetic genotype.

Specialist review: NAT2 before doses are shown. TP53 now if hotspots can reach the pharmacogenetic matcher. GST genes if a cytotoxic dose is attached.

## Group 9 — four parser groups, one clinical set

DPYD, HLA-B, TPMT, and VKORC1 each have their own file and their own parser group. They are the best-sourced records in the database. They are not complete.

DPYD: capecitabine and fluorouracil match the actionable CPIC pairs. Tegafur is not an actionable pair. FDA flucytosine avoidance is missing. FDA and CPIC do not use the same partial-deficiency dose language for fluorouracil.

HLA-B: `*15:02` can match. `*57:01` and `*58:01` cannot match a genotype row. CPIC says allopurinol is contraindicated. The FDA section 2 row says higher risk of severe skin reactions and does not use that word. Lamotrigine is FDA, not in the CPIC carbamazepine recommendation extract.

TPMT: diplotypes and NUDT15-conditioned doses are present. NUDT15 is not a gene, so a TPMT-only result can look more precise than the CPIC two-gene table. FDA points to the product label instead of repeating the local percentages.

VKORC1: `C/C`, `C/T`, and `T/T` match rs9923231, and the file correctly refuses a fixed percentage. The CPIC recommendation endpoint returned zero warfarin rows. CYP4F2 is part of the guideline and is not a GenomIQ gene. Ancestry rules for the published equations still need a fresh read of guideline `PA166251465`.

Priority: add the missing HLA-B alleles as separate sourced rows, then make the TPMT report say when NUDT15 was not tested, then store the DPYD FDA/CPIC difference explicitly.

Specialist review: all four, before wording changes. The current VKORC1 "use an algorithm" statement is consistent with the sources retrieved and does not itself require a change.
