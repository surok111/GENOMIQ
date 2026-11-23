# Clinical review queue

Date: 23 November 2026. Engineering must not answer these questions. Each item names the decision, the verified constraint, and the sentences that must not be chosen by a code change. Provenance is the research pass of the same date and the file locations in `08_remediation_plan.md`.

Review status for every item: **unreviewed**.

## Q-01. MTHFR testing policy and folic acid

**Genes:** MTHFR, and the group 7 introduction that also covers MTR, MTRR, AHCY, and CBS.

**Decision:** May GenomIQ tell a patient that these genotypes assess independent risk of thrombosis, cardiovascular disease, pregnancy loss, and neural-tube defects? May a TT result recommend L-methylfolate instead of standard folic acid, a homocysteine target below 7–8 µmol/L, or methylated B vitamins above 10–12 µmol/L?

**Verified constraint:** The ACMG 2013 recommendations that were read say not to order MTHFR polymorphism testing for thrombophilia or recurrent pregnancy loss, and say genotype does not change standard folic-acid supplementation. They do not contain the methylfolate switch or those two cutoffs. No newer ACMG document was retrieved, so absence of a reversal is not proof that none exists.

**Do not decide in code:** Whether 2013 is still the policy the laboratory should follow.

**Acceptable outputs:** keep the current sentences with a cited newer source; replace them with the 2013 limits; or withdraw the patient bullets until a source is attached. Pathogenic on the TT row is Q-02.

## Q-02. Pathogenic and other ACMG-column words

**Genes:** MTHFR TT, MTR, SLCO1B1 CC, NAT2 ultra-slow, and any other row whose ACMG cell says Pathogenic or Risk factor without a quoted classification.

**Decision:** Is any of these cells an ACMG, ClinGen, or ClinVar classification that should be shown, or is the column a local label that should be renamed?

**Verified constraint:** The 2013 MTHFR paper does not apply Pathogenic to c.665C>T. No ACMG classification was retrieved for the other genes. The column header is what makes the parser keep the table.

**Do not decide in code:** A new pathogenicity call.

**Acceptable outputs:** a cited classification, or a column footnote that the value is local. One decision should cover the column, with MTHFR TT called out explicitly.

## Q-03. HLA-DRB1*07:01 action

**Gene:** HLA-DRB1.

**Decision:** For a positive result, what should the report do about lapatinib, azathioprine, and hepatitis B vaccine?

**Verified constraint:** FDA section 2 says lapatinib hepatotoxicity risk and says to monitor liver tests regardless of genotype. CPIC does not use HLA-DRB1 for a recommendation. The azathioprine and vaccine sentences are study annotations already in the file. CPIC abacavir and allopurinol rules are HLA-B, not this allele.

**Do not decide in code:** A single "high risk" action that covers all three drugs.

**Acceptable outputs:** three separate statements, with only the FDA lapatinib sentence allowed to read as a monitoring instruction, unless the reviewer supplies another source.

## Q-04. HLA-B *57:01 and *58:01

**Gene:** HLA-B. Does not change the current `*15:02` carbamazepine row until Q-05.

**Decision:** Should GenomIQ match abacavir to `*57:01` and allopurinol to `*58:01`? If yes, which sentence leads when CPIC and FDA differ?

**Verified constraint:** CPIC abacavir Strong text includes "Abacavir is not recommended." FDA section 1 says do not use abacavir if `*57:01` positive. CPIC allopurinol Strong text includes "Allopurinol is contraindicated." FDA section 2 says higher risk of severe skin reactions and does not use that word. Lamotrigine is an FDA `*15:02` row and was not in the CPIC carbamazepine recommendation extract.

**Do not decide in code:** That "contraindicated," "do not use," and "higher risk" are the same instruction. Do not copy the carbamazepine sentence onto lamotrigine or allopurinol.

**Acceptable outputs:** no new rows; or two new allele rows, each holding both sources, with the reviewer's chosen lead sentence.

## Q-05. HLA-B*15:02 strength

**Gene:** HLA-B.

**Decision:** For a carbamazepine-naive `*15:02` carrier, does the report say the local CPIC summary ("do not prescribe, even when there is no alternative") or the FDA section 1 wording ("avoid unless potential benefits outweigh risks")?

**Verified constraint:** Both exist. Oxcarbazepine is CPIC Strong in the local file and an FDA section 2 row. The local file already separates prior tolerated use beyond three months as Optional.

**Do not decide in code:** Which strength is "the" recommendation.

**Acceptable outputs:** show both, or show one with the other named as a different source. The three-month exception stays unless the reviewer withdraws it.

## Q-06. TPMT percentages when NUDT15 is missing

**Gene:** TPMT. NUDT15 is not to be created from this queue.

**Decision:** When the patient file has a TPMT diplotype and no NUDT15 result, may the report show 30–80% or 20–50%, or must it show a qualitative warning plus "NUDT15 was not tested"?

**Verified constraint:** The local file says the percentages were taken at NUDT15 normal. CPIC's guideline is two-gene. FDA says to use the labeling for specific doses and describes poor metabolizers of mercaptopurine and thioguanine as generally tolerating 10% or less. The matcher cannot see NUDT15.

**Do not decide in code:** A default NUDT15 phenotype. Do not add the gene in order to fill the default.

**Acceptable outputs:** an approved not-tested sentence; or an explicit instruction that the laboratory only reports TPMT when NUDT15 is always tested, which GenomIQ cannot see today.

## Q-07. PCSK9 statin dose

**Gene:** PCSK9.

**Decision:** May a level 3 association, including the unrechecked 55.6 percent LDL-C figure, support "consider a dose reduction"?

**Verified constraint:** No CPIC or FDA PCSK9 dose was in the sources retrieved. The same gene's genotype bullets say the R46L genotype does not require correction. The percentage's paper was not re-read.

**Do not decide in code:** That the percentage is true or false, or that the SLCO1B1 rule should be reused.

**Acceptable outputs:** remove the dose bullet from recommendations; keep it labeled as an unchecked level 3 association with no dose; or retain the dose only with the paper and a reviewer signature.

## Q-08. CYP2C19 dose table

**Gene:** CYP2C19.

**Decisions, separately:**

1. Adult pantoprazole: FDA section 1 says no dose adjustment for adult intermediate or poor metabolizers. The local row groups it with omeprazole and lansoprazole as "reduce the dose," cited to CPIC and FDA.
2. Omeprazole, lansoprazole, and dexlansoprazole are FDA section 3. May they still carry a CPIC dose if the FDA citation is removed?
3. Escitalopram 5 mg and 10 mg are cited to HCSC and Swissmedic, not to the FDA section 1 citalopram 20 mg rule. Are those numbers still current?
4. Mavacamten 2.5 mg and 5 mg versus FDA section 2, which says an additional genotype adjustment is not necessary.
5. May the report name ticagrelor or prasugrel for the listed loss-of-function diplotypes, or only "another P2Y12 inhibitor"?

**Verified constraint:** The FDA sections above. CPIC classifications for these drugs are not uniformly Strong. EMA, HCSC, and Swissmedic pages were not re-opened.

**Do not decide in code:** A single PPI reduction. Do not apply the citalopram 20 mg maximum to escitalopram.

## Q-09. CYP2D6 tamoxifen and metoprolol

**Gene:** CYP2D6.

**Decisions:**

1. Tamoxifen poor metabolizer: CPIC Strong alternative hormonal therapy, FDA statement that efficacy impact is not well established, or the local recurrence sentence?
2. Tamoxifen intermediate: the extract contains both Optional and Moderate rows. Which population does the report use?
3. Metoprolol: the local row cites FDA for a dose reduction. FDA lists metoprolol in section 3. CPIC poor metabolizer is Moderate: lowest starting dose, titrate, monitor bradycardia, or another beta-blocker. Ultrarapid has no CPIC recommendation.

**Verified constraint:** Those three tamoxifen positions and the metoprolol section were retrieved. Allele activity scores were not, so this review does not include a new allele catalog.

**Do not decide in code:** That recurrence risk and "efficacy not established" are interchangeable. Do not cite FDA for the CPIC metoprolol sentence.

## Q-10. SLCO1B1

**Gene:** SLCO1B1.

**Decisions:**

1. May TC and CC share one alert that says the concentration rises several-fold, names rhabdomyolysis, and recommends pravastatin or rosuvastatin?
2. Is the rosuvastatin 20 mg maximum, cited to HCSC and Swissmedic, approved without those labels in hand?
3. Atorvastatin 521 CC is FDA section 3. If a dose reduction is shown, it must be attributed to a checked CPIC row, not to the simvastatin FDA myopathy row.
4. Is `Pathogenic / Risk factor` approved for 521 CC?

**Verified constraint:** Simvastatin is FDA section 2. Atorvastatin 521 CC is FDA section 3. CPIC's statin guideline also depends on ABCG2 and CYP2C9, which are not both available as genotypes here. A simvastatin-only statement can be made. A class-wide statin statement cannot, from the FDA table alone.

**Do not decide in code:** That every statin other than simvastatin is a safe substitute.

## Q-11. CYP1A2 AC

**Gene:** CYP1A2.

**Decision:** After DPWG, EMA, and the cited level 3 sources are fetched, is AC intermediate, slow, or too uncertain to label?

**Verified constraint:** The genotype table says intermediate. Section 4.2 says AC and CC are slow. The matcher follows the table. CPIC has no gene record. No source retrieved on 23 November 2026 resolved the label. The existing review document already forbids an edit until a source is identified.

**Do not decide in code:** Pick the table because it is what the matcher uses, or pick the bullet because it is more cautious.

**Acceptable outputs:** no change; or a change that quotes the fetched page, table, and date.

## Q-12. VKORC1 ancestry paragraph

**Gene:** VKORC1. The algorithm sentence is not in this question.

**Decision:** After `https://www.clinpgx.org/guideline/PA166251465` is re-read, is the local ancestry rule still correct: algorithm for non-African adults; clinical dosing without genotype for African ancestry when CYP2C9 `*5`, `*6`, `*8`, and `*11` are unknown; 15–30% per known CYP2C9 variant allele?

**Verified constraint:** C/C, C/T, and T/T, and the refusal of a VKORC1-only percentage, agree with the empty CPIC dose endpoint and the FDA instruction to use clinical and genetic factors and follow the INR. The ancestry sentences were not re-read from the guideline in this planning pass. CYP4F2 was not given a dose.

**Do not decide in code:** A new percentage. Do not change the algorithm sentence while reviewing ancestry.

## Q-13. DPYD partial deficiency

**Gene:** DPYD.

**Decision:** For activity scores 1, 1.5, and 0.5, does the report lead with the local CPIC reductions or with the FDA fluorouracil statement that there are insufficient data to recommend a partial-deficiency dose? Complete deficiency: both sources support avoiding the drug. Flucytosine avoidance is FDA and is not in the file. Is it in scope?

**Verified constraint:** The local bullet cites the November 2018 annotation table, including a 50% start for intermediate activity. The FDA fluorouracil section 1 sentence is different for partial deficiency. Tegafur is already not actionable and should stay that way. The July 2026 HapB3 activity note was not re-derived.

**Do not decide in code:** Average the two partial-deficiency positions into a new percentage.

## Q-14. NAT2 isoniazid and hydralazine

**Gene:** NAT2.

**Decision:** Is the local "CPIC 2022" isoniazid reduction of 50% and increase to 125% a real CPIC recommendation? If the document cannot be produced, the attribution is withdrawn even if a reviewer later finds another source for a number. Separately, should the CPIC 23 November 2026 hydralazine Moderate milligram statements be added, knowing FDA section 3 does not state them?

**Verified constraint:** The CPIC catalog retrieved that day has hydralazine as the actionable NAT2 drug and does not list an isoniazid NAT2 guideline. That does not by itself prove the 2022 citation never existed.

**Do not decide in code:** Replace the isoniazid bullet with the hydralazine milligram text.

## Q-15. APOE and the two amyloid antibodies

**Gene:** APOE.

**Decision:** Should E4/E4 show the FDA section 1 ARIA statements for donanemab-azbt and lecanemab-irmb, including the instruction to weigh benefit and serious ARIA risk before starting? Should E3/E4 remain outside that homozygous statement?

**Verified constraint:** Those two FDA rows are ε4/ε4. The local E4/E4 cell mentions ARIA and antibodies without naming the drugs. Statin response is a different association and is not a dose rule in the retrieved FDA table.

**Do not decide in code:** An Alzheimer-disease risk percentage, or a statin dose from APOE.

## Q-16. F2 contraceptive alert

**Gene:** F2. This sentence is in `src/interpreter.py`, not only in the knowledge-base table.

**Decision:** May a heterozygous or homozygous G20210A result say that hormonal contraceptives are not recommended?

**Verified constraint:** The enrichment pass did not retrieve a contraceptive or anticoagulation guideline for F2. CPIC has no F2 dosing guideline. The code path emits that sentence today.

**Do not decide in code:** Delete it because a guideline was not in the research extract, and do not keep it because it is already shipped. The reviewer needs a cited guideline or an instruction to remove it.

## Queue order

1. Q-01 and Q-02, because patient-facing MTHFR text conflicts with a guideline that was read.
2. Q-08, Q-09, and Q-10, because current drug sentences cite FDA for actions the retrieved FDA table places in another section.
3. Q-06, because a TPMT percentage can be shown without the second gene.
4. Q-04 and Q-05, because the unmatched HLA-B alleles are high harm and the matched allele has a strength conflict.
5. Q-03, Q-07, Q-13, Q-14, Q-15, Q-16.
6. Q-11 and Q-12 after the named pages are fetched. No queue item is answered by adding NUDT15, PharmVar alleles, or a unified evidence score.
