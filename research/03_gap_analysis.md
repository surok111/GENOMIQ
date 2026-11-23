# Deliverable 4 — consolidated gap analysis

Compared 23 November 2026. Classes describe the current GenomIQ text against sources that were actually retrieved. A gene can appear in more than one class.

## Confirmed existing information

These local statements agree with a source retrieved in this pass.

- CAT is not a CPIC guideline gene. The local negative check matches the live CPIC gene table.
- HLA-DRB1 is not the CPIC gene for abacavir, allopurinol, or carbamazepine. The local CPIC-negative note matches the guideline catalog. The FDA lapatinib / `*07:01` row is also present in the file, including liver-test monitoring regardless of genotype.
- CYP2C19 clopidogrel, citalopram, escitalopram, and voriconazole are real CPIC and, for several of them, FDA associations. The gene's main phenotypes, including `*17`, are the right phenotype family.
- CYP2D6 ultrarapid codeine risk, poor-metabolizer loss of codeine efficacy, and atomoxetine exposure are present in both the local file and the FDA table. The details of age and contraindication still need a line check.
- SLCO1B1 521C and simvastatin myopathy risk agree with the FDA row for 521 TC and 521 CC. The FDA row uses transporter-function language.
- DPYD capecitabine and fluorouracil are the actionable CPIC drugs. Tegafur is not an actionable pair. The local file already draws that distinction.
- TPMT `*2`, `*3A`, `*3B`, and `*3C` diplotypes, and the need to consider NUDT15, match the CPIC guideline identity retrieved today.
- VKORC1 rs9923231 and the refusal to use a fixed VKORC1-only percentage agree with an empty CPIC dose table and with the FDA instruction to choose the initial warfarin dose from clinical and genetic factors and then follow the INR.
- CYP1A2 is not a CPIC gene. The local file and `docs/CYP1A2_RS762551_PHENOTYPE_REVIEW.md` already say so.
- COMT has no actionable CPIC pair. The opioid guideline names COMT, and the pair flag says it is not used for the recommendation.

## Missing information

Supported by a retrieved source, and absent or not stored as its own statement.

- APOE ε4/ε4 and ARIA for donanemab-azbt and lecanemab-irmb. FDA section 1.
- CYP2C9 actionable CPIC drugs not stored as phenotype-specific recommendations: flurbiprofen, fluvastatin, fosphenytoin, ibuprofen, lornoxicam, meloxicam, piroxicam, tenoxicam. Siponimod `*3/*3` avoidance is an FDA statement and was not a CPIC actionable pair.
- CYP2D6 CPIC recommendations for ondansetron, tropisetron, and hydrocodone, plus activity scores and structural alleles.
- SLCO1B1 CPIC recommendations for atorvastatin, fluvastatin, lovastatin, pitavastatin, pravastatin, and rosuvastatin as separate records. ABCG2 and CYP4F2 are outside the current gene list and are required for the full statin and warfarin guidelines.
- NAT2 hydralazine starting and maintenance statements from CPIC guideline version 19, classification Moderate. FDA amifampridine and amifampridine phosphate for NAT2 poor metabolizers.
- HLA-B `*57:01` and `*58:01` as matchable genotype records. FDA pazopanib / `*57:01` is a separate monitoring statement.
- DPYD and flucytosine complete deficiency. FDA section 1 says not to use flucytosine.
- NUDT15 as a gene. Without it, TPMT recommendations that assume a normal NUDT15 result are incomplete.
- MTHFR testing policy from the ACMG 2013 guideline: do not order the polymorphism test for thrombophilia or recurrent pregnancy loss, and do not change standard folic-acid advice because of genotype.

Sixty-four CPIC drug-gene pairs on these nine genes have `usedforrecommendation` true in the pair extract: CYP2C19 14, CYP2C9 11, CYP2D6 19, SLCO1B1 7, HLA-B 6, TPMT 3, DPYD 2, NAT2 1, VKORC1 1. Most of those pairs are not stored as a versioned recommendation object. The exact subset already mentioned in prose is listed in the dossiers. This pass does not claim that all 64 are absent from every bullet.

## Incomplete information

Present, but not specific enough to interpret safely.

- CYP2D6 diplotype examples without activity score, gene deletion method, duplication count, or hybrids.
- SLCO1B1 genotypes `TT/TC/CC` without an explicit statement on every row that 521T is the reference allele and that the phenotype is transporter function.
- HLA-B `*15:02` without `*57:01` and `*58:01` on the same match path.
- TPMT doses written as if NUDT15 status were known.
- DPYD examples for `*2A`, `*13`, and `*9A` without a versioned allele-function table.
- NAT2 `*1` and `*4` both used as normal-looking genotypes, without a nomenclature note.
- MCM6 / LCT `CC/CT/TT` without a cited rsID and allele direction.
- MTHFD1 without the reference homozygote and without an rsID.
- GSTM1 and GSTT1 three-row copy tables without the assay's ability to distinguish one copy from two.
- Group 7 ACMG column on genes for which no ACMG classification was retrieved.
- TP53 Pro72Arg and the hotspot list in one gene path.
- HFE disease variants and drug annotations in one undifferentiated record.
- Group 1–3 annotation volume without an evidence-class field on the recommendation bullets.

## Potentially outdated information

- MTHFR group introduction and the L-methylfolate bullet, relative to the 2013 ACMG guideline that was read. A post-2013 replacement was not retrieved, so "outdated" means "older than, and inconsistent with, the guideline in hand," not "superseded by a named 2024 document."
- CYP2D6 legacy allele details. The archived PharmVar/nomenclature page was opened and was not accepted as current. Local star examples may still be directionally right and still lack current suballele definitions.
- Any local CPIC percentage that is not tied to guideline version 72 or 73. TPMT cites a 2025/2026 paper and a May 2026 clarification. The API guideline version retrieved today is 72. The paper was not re-opened, so the citation is unverified rather than contradicted.
- The DPYD local note about a July 2026 activity-value change. It was not re-derived from the allele table in this pass.

## Conflicting information

Each side should be kept until a specialist chooses the display rule.

| Topic | What GenomIQ says or implies | Other retrieved position |
|---|---|---|
| MTHFR TT | Pathogenic / Risk factor, and a methylfolate discussion | ACMG 2013: do not order for thrombophilia or pregnancy loss; standard folic acid still applies; no Pathogenic label in the text that was read |
| MTHFR group introduction | The pathway genotype assesses independent risk of thrombosis, cardiovascular disease, pregnancy loss, and neural-tube defects | ACMG 2013 abstract and recommendations are narrower and, for VTE and routine testing, negative |
| CYP2C19 proton-pump inhibitors | Poor metabolizers: reduce the dose, cited as CPIC and FDA | FDA pantoprazole is section 1: no adult dose adjustment. Omeprazole, lansoprazole, and dexlansoprazole are section 3. Section 3 says a safety or response effect has not been established |
| CYP2C19 mavacamten | A local starting and maximum dose | FDA section 2: titration already accounts for genotype, so an additional genotype adjustment is not necessary |
| CYP2C9 ibuprofen | Not stored as a full CPIC recommendation; celecoxib dose is stored | CPIC has an ibuprofen recommendation. FDA places ibuprofen in a pharmacokinetic section and celecoxib in section 1 |
| CYP2D6 tamoxifen | Intermediate or poor metabolizers have less efficacy and a higher recurrence risk | FDA: impact on efficacy is not well established. CPIC: poor metabolizer, Strong, recommend alternative hormonal therapy; intermediate has both Optional and Moderate rows in the extract |
| CYP2D6 metoprolol | Dose reduction in poor metabolizers, cited to FDA | CPIC poor metabolizer, Moderate: lowest starting dose, titrate, monitor for bradycardia, or choose another beta-blocker. FDA lists metoprolol in section 3, where a safety or response effect is not considered established |
| CYP2C19 escitalopram | Grouped with citalopram in the local drug text | Citalopram is FDA section 1, with a 20 mg maximum in poor metabolizers. Escitalopram is FDA section 3 |
| SLCO1B1 atorvastatin | Named with simvastatin in statin prose | Simvastatin is FDA section 2, with a myopathy statement. Atorvastatin 521 CC is FDA section 3, pharmacokinetic only |
| HLA-DRB1*07:01 positive | One cell: high lapatinib hepatotoxicity, azathioprine pancreatitis, and lower hepatitis B vaccine response | FDA lapatinib row: hepatotoxicity risk, and monitor liver tests regardless of genotype. Azathioprine and vaccine claims are study annotations |
| HLA-B allopurinol | Named as another level A pair, not a genotype row | CPIC Strong: contraindicated. FDA section 2: higher risk of severe skin reactions, without that word |
| HLA-B carbamazepine | Avoid in a naive `*15:02` carrier, from the local CPIC summary | FDA section 1: avoid use unless potential benefits outweigh risks |
| DPYD partial deficiency | CPIC-style activity-score reductions are described | FDA fluorouracil row: insufficient data to recommend a partial-deficiency dose; no dose has proven safe in complete deficiency |
| NAT2 hydralazine | Named as a substrate, without the CPIC milligram text | CPIC Moderate dose statements. FDA hydralazine row is "Nonspecific (NAT)" and does not state those doses |
| TPMT percentages | 30–80 percent and 20–50 percent, conditioned on NUDT15 | FDA section 1 points to labeling and also says poor metabolizers of mercaptopurine or thioguanine generally tolerate 10 percent or less |
| PCSK9 | Consider a statin dose reduction for rs11591147 | No CPIC statin pair and no FDA associations row for PCSK9 |

## Uncertain information

- Whether a CPIC document newer than the 2013 ACMG MTHFR guideline, or a later ACMG document, changes the folate advice. Not retrieved.
- DPWG position on every conflicting row above. Not retrieved. Historical CPIC/DPWG differences are a reason to look, not a finding.
- EMA wording for mavacamten, eliglustat, siponimod, and the drugs the local CYP2D6 table attributes to EMA or HCSC. Those labels were not re-opened. The local citations stay unverified.
- TPMT PMID 41618934 and the May 2026 possible-intermediate clarification. Cited locally, not re-read.
- Warfarin equation choice by ancestry. The local VKORC1 file states it. Guideline page `PA166251465` was not re-read in this pass, and the API returned no recommendation rows.
- PharmVar defining variants for every star allele in CYP2C9, CYP2C19, CYP2D6, DPYD, NAT2, SLCO1B1, and TPMT.
- The 55.6 percent PCSK9 LDL-C figure.
- HFE testing and phlebotomy indications.
- F2 and F5 testing indications.
- ClinVar class of the TP53 hotspot rows.
- Which rsID and which allele direction the MCM6/LCT table uses.
- Whether NQO1, TNF, IL6, CRP, and VDR bullets are still faithful to the papers they summarize.

## Not applicable

Star-allele nomenclature and metabolizer phenotypes are not applicable, on the sources retrieved, to ACTN3, FTO, PPARG, MCM6/LCT, CRP, IL6, NLRP3, GC, FUT2, MTHFD1, and the disease-variant reading of HFE, F2, F5, and TP53 hotspots.

A CPIC dose is not applicable to SOD2, CAT, GPX1, NQO1, TNF, HLA-DRB1, VDR, APOE's statin association, F5, COMT Val158Met, MTHFR, MTRR, GSTP1, GSTM1, or CYP1A1. Some of these genes still have FDA or disease-guideline content of a different class. That content is listed above where it was found.

Population frequency must not be used as a patient phenotype. This pass did not add frequencies.

## Count used in the summary

- Conflicting or ambiguous items in the table above: 16 conflict rows, plus the uncertain list.
- Genes with at least one missing or conflicting prescribing statement that a specialist could act on: APOE, PCSK9, CYP2C9, CYP2C19, CYP2D6, SLCO1B1, NAT2, HLA-DRB1, MTHFR, DPYD, HLA-B, TPMT. That is 12.
- CYP1A2 is a confirmed unresolved internal conflict and is not a new external finding.
- VKORC1's algorithm statement is confirmed. CYP4F2 remains a missing co-gene, not a new dose.
