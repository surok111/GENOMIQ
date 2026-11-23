# Remediation and enrichment plan

Date: 23 November 2026. This plan converts the completed research in `research/` into reviewable changes. It does not authorize those changes. No application file, clinical source, or generated JSON was edited.

Three kinds of statement are marked in every item:

- **Verified.** A local sentence and a source retrieved on 23 November 2026, or a sentence read directly from a GenomIQ file.
- **Technical observation.** How the current parser, matcher, or report uses that sentence.
- **Proposed decision.** A choice a specialist or a later approved change would make. Not a fact.

IDs are stable. `09_clinical_review_queue.md` holds the questions that engineering must not answer. `10_implementation_sequence.md` holds the slices and acceptance criteria.

## How a change would move through GenomIQ

Today a genotype match displays the knowledge-base row, and several genes also have fixed alert sentences in `src/interpreter.py` (`build_clinical_alerts` and `build_doctors_note`). A Markdown edit does not change those fixed sentences. An interpreter edit does not change the stored row. Both are out of scope until an item is approved. Normalization and `KNOWN_VARIANTS` are not the cause of the conflicts below, except where a missing allele means the matcher has nothing to hit.

## Classification

| Class | Meaning | May be implemented when |
|---|---|---|
| Technical | The words can be labeled or split without choosing a dose | Explicit approval, and the clinical text stays byte-for-byte unless a review item says otherwise |
| Clinical | Two sources, or a source and a local sentence, disagree about a patient action | A specialist writes the display sentence |
| Further research | The retrieved catalog is not enough to edit | The named source is fetched and cited |
| Optional enrichment | A retrieved source supports a new statement that GenomIQ does not yet show | Specialist approval of the wording |
| Leave unchanged | The local statement agrees with the sources retrieved | No edit |

## Priority items

### R-01. MTHFR group introduction

- **Class:** Clinical.
- **Where:** Group 7, `data/group7_folate.txt`, introduction, line 11.
- **Exact statement:** «Совместный анализ этих генов позволяет оценить риск гипергомоцистеинемии, которая является независимым фактором риска тромбозов, сердечно-сосудистых заболеваний, невынашивания беременности и дефектов нервной трубки (ДНТ) у плода.»
- **Current behavior:** The introduction is stored on the group. It is not a genotype row. It can still be read as the group's clinical premise.
- **Evidence:** ACMG Practice Guideline, Hickey, Curry, Toriello, Genetics in Medicine 2013;15(2):153–156. PMID 23288205. The recommendations that were read say not to order MTHFR polymorphism testing for thrombophilia or recurrent pregnancy loss, and say MTHFR status does not change standard folic-acid advice. **Verified** that the local sentence is broader than that box. **Not verified** that a later ACMG document reverses it.
- **Proposed resolution:** Do not let engineering rewrite the sentence. A specialist either narrows it to the 2013 recommendations or cites a newer document that supports the current wording.
- **Specialist:** Required.
- **Impact:** No matcher change. Reports that quote the group introduction would change only after an approved edit and a rebuild.
- **Tests:** After an approved edit, a report for MTHFR `TT` must not call the genotype an independent cause of thrombosis or pregnancy loss unless the approved sentence does. Existing C677T identity checks must still refuse a bare `TT` that does not name C677T.

### R-02. MTHFR TT labeled Pathogenic

- **Class:** Clinical.
- **Where:** `data/group7_folate.txt`, section 1.2, TT row, ACMG column.
- **Exact statement:** clinical-risk cell «Ассоциация с повышением гомоцистеина. Клиническая значимость для тромбоза/невынашивания обсуждается (ACMG не рекомендует рутинное тестирование).» ACMG cell: `Pathogenic / Risk factor`.
- **Current behavior:** A matched TT row can display `Pathogenic / Risk factor` next to a cell that already says ACMG does not recommend routine testing. The interpreter alert for a named C677T `TT` does not use the word Pathogenic. It repeats the homocysteine and "ACMG does not recommend routine testing" wording (`src/interpreter.py` around the MTHFR branches of the alert and doctor's-note builders).
- **Evidence:** The 2013 ACMG text that was read does not assign Pathogenic to c.665C>T. **Verified** internal contradiction. **Not verified** as a ClinVar classification; ClinVar was not re-queried for this variant in the remediation pass.
- **Proposed resolution:** Remove Pathogenic from the ACMG column only after a specialist chooses the replacement label. Preferred holding label, if they want one before a ClinVar quote: `Not an ACMG variant classification`. Do not change the risk cell's "does not recommend routine testing" clause unless R-01 and R-03 are decided with it.
- **Specialist:** Required.
- **Impact:** Matched-row display only. Alerts stay as they are until a separate code change is approved. Normalization of `TT` is unchanged.
- **Tests:** `TT` still matches the TT row. The ACMG cell is not `Pathogenic` after the approved edit. A bare nucleotide pair that is not identified as C677T still does not take the C677T alert.

### R-03. MTHFR methylfolate and homocysteine targets

- **Class:** Clinical.
- **Where:** `data/group7_folate.txt`, section 1.3, patient and physician bullets, lines 41–47.
- **Exact statements:** «Генетически снижена способность усваивать обычную фолиевую кислоту.» Target «обычно < 7-8 мкмоль/л». «прием активных форм фолатов (L-метилфолат/метафолин) вместо стандартной фолиевой кислоты». Physician bullet: methylated B9, B12, and B6 when homocysteine is above 10–12 µmol/L in TT carriers.
- **Current behavior:** These are recommendation bullets. They are collected with other recommendations and are not selected by the genotype matcher.
- **Evidence:** The 2013 ACMG box says MTHFR status does not change the standard folic-acid recommendation for women of childbearing age. The methylfolate switch and the two numeric targets were not in that box. **Verified** absence from the text that was read. **Not verified** that some other guideline endorses the numbers.
- **Proposed resolution:** Hold the bullets out of a patient-facing recommendation until a specialist keeps, narrows, or replaces them. Do not substitute L-methylfolate by engineering judgment.
- **Specialist:** Required.
- **Impact:** Recommendation list on the MTHFR report. No match key changes.
- **Tests:** If the bullets are removed or qualified, the MTHFR report no longer contains an unconditional switch to L-methylfolate. Genotype match status for `CC`, `CT`, and `TT` stays matched.

### R-04. HLA-DRB1*07:01 blended risk

- **Class:** Clinical.
- **Where:** Group 2, `data/group2_immune.txt`, supplement table «Таблица генотипов HLA-DRB1 (*07:01)», positive row.
- **Exact statement:** «Высокий риск гепатотоксичности на лапатинибе, риск панкреатита на азатиоприне, сниженный ответ на вакцину от гепатита В».
- **Current behavior:** `*07:01 Positive` normalizes to `*07:01` and can match this one cell. The same file also stores the FDA lapatinib row: higher hepatotoxicity risk, and monitor liver tests regardless of genotype.
- **Evidence:** FDA Table of Pharmacogenetic Associations, section 2, retrieved 23 November 2026: lapatinib, HLA-DRB1, `*07:01` positive, monitor liver function tests regardless of genotype. CPIC pair extract: HLA-DRB1 pairs are not `usedforrecommendation`. Azathioprine pancreatitis and vaccine response in this file are study annotations, not that FDA row. **Verified.**
- **Proposed resolution:** Split the cell into three statements with three evidence classes. The lapatinib statement keeps the FDA sentence, including monitoring regardless of genotype. The other two stay study annotations and do not share the lapatinib action.
- **Specialist:** Required for the display sentence. The split itself is technical only after the specialist accepts the FDA wording as the lapatinib action.
- **Impact:** A positive result would no longer return one blended risk line. Matching of `*07:01` continues. Abacavir and allopurinol CPIC rules must not be attached to this allele.
- **Tests:** `*07:01 Positive` matches a lapatinib statement that still contains "regardless of genotype" or the specialist's approved equivalent. It does not match an abacavir or allopurinol recommendation. A negative result does not inherit the positive cell.

### R-05. HLA-B alleles other than *15:02

- **Class:** Optional enrichment, and clinical before any new row is shown.
- **Where:** `data/group9_HLA-B.txt`. The header says the clinical aim of the record is HLA-B*15:02. Section 1.2 rows are `*15:02` and HLA-A*31:01 combinations. Section 1.3 says level A pairs for abacavir, allopurinol, phenytoin, and fosphenytoin concern other alleles.
- **Exact local statement:** «У гена есть и другие пары уровня A (абакавир, аллопуринол, фенитоин, фосфенитоин); они про другие аллели, не *15:02.»
- **Current behavior:** `*15:02 Positive` matches the avoid-carbamazepine row. `*57:01` and `*58:01` have no genotype row, so they do not match a recommendation. That is a gap, not a wrong `*15:02` rule.
- **Evidence:** CPIC actionable pairs retrieved 23 November 2026 include abacavir, allopurinol, carbamazepine, fosphenytoin, oxcarbazepine, and phenytoin. Downloaded abacavir text: one Strong "not recommended" row and one Strong standard-dosing row. Allopurinol: one Strong "contraindicated" row and one Strong standard-dosing row. FDA section 1 names `*57:01` for abacavir ("do not use") and `*15:02` for carbamazepine, phenytoin, fosphenytoin, and lamotrigine. FDA section 2 names `*58:01` for allopurinol without the word contraindicated, and names oxcarbazepine with `*15:02`. **Verified.**
- **Proposed resolution:** Do not change the `*15:02` rows in the first slice. Add `*57:01` and `*58:01` only as separate rows, each with the CPIC sentence and the FDA sentence stored apart. Do not copy "do not use carbamazepine" onto lamotrigine. Lamotrigine is already marked "CPIC level A not found" in section 1.3; keep that distinction.
- **Specialist:** Required before the new rows are displayed. The strength conflict (CPIC "contraindicated" versus FDA section 2 for allopurinol; CPIC avoidance versus FDA "unless benefits outweigh risks" for carbamazepine) is a review question, not an engineering choice.
- **Impact:** New match keys only. Existing `*15:02` matches must stay on the current row until a specialist edits that row.
- **Tests:** `*15:02 Positive` still matches the current carbamazepine row. `*57:01 Positive` does not match that row. After the enrichment slice, `*57:01` matches only the abacavir statements and `*58:01` matches only the allopurinol statements.

### R-06. TPMT doses assume NUDT15

- **Class:** Clinical for the warning text. Technical for the model. Do not add NUDT15 in this plan.
- **Where:** `data/group9_TPMT.txt`, section 1.2 header and the four genotype rows; section 1.4 bullets.
- **Exact statements:** «Рекомендации — из таблицы CPIC для азатиоприна при NUDT15 Normal Metabolizer, если не сказано иначе.» Intermediate row: «начать с 30–80% этой дозы» when the standard start is at least 2 mg/kg/day. Poor row: consider a non-thiopurine. Section 1.4: both-gene intermediate status uses 20–50%, Moderate.
- **Current behavior:** The matcher compares the patient TPMT diplotype with these rows. It does not read an NUDT15 result, because NUDT15 is not a gene record and the patient file is not joined across genes. A `*3A/*3A` result can display the poor-metabolizer alternative-drug sentence. A `*1/*3A` result can display 30–80% even when NUDT15 was never tested. The condition is visible in the row text and is not enforced.
- **Evidence:** CPIC guideline `TPMT, NUDT15 and Thiopurines`, id 100428, version 72, `https://www.clinpgx.org/guideline/PA166251442`. Three actionable pairs: azathioprine, mercaptopurine, thioguanine. FDA section 1 names "TPMT and/or NUDT15" and points to the label for specific doses. The local percentages are more specific than that FDA table. **Verified** as a source-scope difference. PMID 41618934 and the May 2026 possible-intermediate note were not re-read. **Not verified.**
- **Proposed resolution:** Keep the percentages. Add an explicit unmatched condition: if NUDT15 is absent from the patient report, the displayed recommendation must say that the CPIC percentage assumes NUDT15 normal and that the second gene was not tested. Do not create a NUDT15 gene, allele table, or dose from this plan. Details are in the NUDT15 section below.
- **Specialist:** Required for the warning sentence. Not required to invent a NUDT15 phenotype.
- **Impact:** Recommendation text on TPMT matches. Diplotype matching unchanged. No new gene in normalization.
- **Tests:** A report that contains TPMT `*3A/*3A` and no NUDT15 gene includes the not-tested warning and does not state a NUDT15 phenotype. A future fixture that contains both genes is out of scope until NUDT15 exists as a reviewed record. `*1/*1` remains a normal-metabolizer match.

### R-07. PCSK9 dose suggestion

- **Class:** Clinical.
- **Where:** Group 4, `data/group4_lipids.txt`, PCSK9 section 5.3 physician bullet, and the level 3 row above it.
- **Exact statements:** Table: «55.6% большее снижение LDL-C у носителей T-аллеля (афроамериканцы)», level 3. Bullet: «Рассмотреть снижение дозы.»
- **Current behavior:** The dose sentence is a recommendation bullet, not a CPIC algorithm. The genotype table also says GT/TT "does not require correction." Those two local sentences already diverge.
- **Evidence:** PCSK9 is absent from the CPIC gene table and from the FDA associations table retrieved 23 November 2026. The CPIC statin guideline uses SLCO1B1, ABCG2, and CYP2C9. The 55.6 percent figure was not re-opened from its paper. **Verified** that no CPIC or FDA dose was found. **Not verified** that the percentage is wrong.
- **Proposed resolution:** Quarantine the dose bullet from patient-facing recommendations until the paper is attached and a specialist keeps or deletes the dose. Leave the level 3 row labeled as an association. Do not import the SLCO1B1 statin algorithm into PCSK9.
- **Specialist:** Required.
- **Impact:** PCSK9 recommendation list. Genotype labels can stay. Statin matching for SLCO1B1 is a different gene and must not change in this slice.
- **Tests:** A PCSK9 `GT` report does not contain "рассмотреть снижение дозы" after the approved quarantine. An SLCO1B1 simvastatin match is unchanged by the PCSK9 edit.

### R-08. CYP2C19 proton-pump inhibitors, escitalopram, mavacamten

- **Class:** Clinical.
- **Where:** `data/group5_pharmaco.txt`, CYP2C19 drug table, lines 87–91.
- **Exact statements:** Citalopram PM, maximum 20 mg/day, cited FDA, HCSC, Swissmedic. Escitalopram PM, start 5 mg, maximum 10 mg, cited HCSC, Swissmedic. «Омепразол, лансопразол, пантопразол | PM | Снижение дозы | CPIC, FDA». Mavacamten PM, start 2.5 mg, maximum 5 mg, cited FDA, EMA.
- **Current behavior:** These rows are recommendation text. Separately, the interpreter writes its own clopidogrel sentence for `*1/*2`, `*2/*2`, `*2/*3`, and `*3/*3`: switch to ticagrelor or prasugrel. That sentence is not the knowledge-base row.
- **Evidence:** FDA table, 23 November 2026. Citalopram and pantoprazole are section 1. Pantoprazole: consider a reduction in children who are poor metabolizers; no adult dose adjustment for intermediate or poor metabolizers. Omeprazole, lansoprazole, dexlansoprazole, and escitalopram are section 3. Section 3 says a safety or response effect has not been established. Mavacamten is section 2: titration already accounts for CYP2C19, so an additional genotype adjustment is not necessary. CPIC does have PPI, citalopram, escitalopram, and voriconazole recommendations, with classifications that are not all Strong. EMA and HCSC pages were not re-opened. **Verified** for the FDA sections. **Not verified** for the HCSC, Swissmedic, and EMA numbers.
- **Proposed resolution:** Split the one PPI row into one row per drug. Each row carries only the sources that were checked. Do not cite FDA for an adult omeprazole or lansoprazole dose cut. Do not keep the mavacamten maximum until the label is re-read and a specialist reconciles it with the section 2 sentence. Leave the citalopram 20 mg FDA statement as a candidate to keep. The ticagrelor/prasugrel alert is its own review item: FDA says consider another P2Y12 inhibitor and does not, in the retrieved table, name those two drugs.
- **Specialist:** Required.
- **Impact:** CYP2C19 recommendation text and, if approved, the clopidogrel alert. Star-allele matching unchanged.
- **Tests:** After the split, a PM result does not show one "reduce the dose" line covering omeprazole, lansoprazole, and pantoprazole. Pantoprazole text, if shown, includes the adult exception or is omitted. Citalopram 20 mg remains only if the specialist keeps it. Existing `*1/*2` and `*2/*2` matches still resolve.

### R-09. CYP2D6 tamoxifen and metoprolol

- **Class:** Clinical.
- **Where:** `data/group5_pharmaco.txt`, section 3.2 and the drug table, lines 113, 120, 131, and 133.
- **Exact statements:** «У медленных метаболистов повышен риск рецидива рака груди». IM row: «Снижение дозы для тамоксифена, метопролола, антидепрессантов». Tamoxifen IM/PM: «Снижение эффективности (риск рецидива рака груди)», cited CPIC, FDA. Metoprolol PM: «Снижение дозы», cited FDA.
- **Current behavior:** The genotype row's risk cell is what a match can show. Activity score, hybrid alleles, and copy number beyond `xN` are not represented. PharmVar was not available.
- **Evidence:** CPIC tamoxifen extract, 23 November 2026: poor metabolizer, Strong, recommend alternative hormonal therapy; intermediate has both an Optional and a Moderate row; normal and ultrarapid, Strong, standard 20 mg/day. FDA tamoxifen: lower active metabolite, impact on efficacy not well established. CPIC metoprolol: poor metabolizer, Moderate, lowest starting dose, titrate, monitor for bradycardia, or consider another beta-blocker. Ultrarapid metoprolol: no recommendation. FDA metoprolol is section 3. **Verified.** The local word "recurrence" is not the FDA sentence and is not the full CPIC sentence.
- **Proposed resolution:** Replace the single recurrence sentence with two sourced statements, CPIC and FDA, and let a specialist choose the display line. Stop citing FDA as the source of a metoprolol dose reduction. Use the CPIC Moderate sentence only if the specialist accepts it. Do not add allele definitions in this slice.
- **Specialist:** Required.
- **Impact:** Matched risk text for IM and PM examples. Codeine and tramadol rows are a later slice. Normalization of `*4/*4` unchanged.
- **Tests:** A `*4/*4` match does not attribute the recurrence sentence to FDA. The CPIC poor-metabolizer alternative and the FDA efficacy limitation are both present or the specialist's single approved sentence replaces both. `*1/*1` still matches normal metabolizer.

### R-10. SLCO1B1 statin wording

- **Class:** Clinical.
- **Where:** `data/group5_pharmaco.txt`, sections 5.2 and 5.3, lines 204–224.
- **Exact statements:** Section 5.2 groups TC and CC, says the concentration rises several-fold, names rhabdomyolysis, and recommends lowering simvastatin or switching to pravastatin or rosuvastatin. CC row: «Высокий риск миопатии и рабдомиолиза. Максимум 20 мг розувастатина.» ACMG cell `Pathogenic / Risk factor`. Atorvastatin 521 CC: «Снижение дозы», cited CPIC Level 1A, FDA. Pravastatin, pitavastatin, and fluvastatin are described as less dependent on SLCO1B1.
- **Current behavior:** `TC` and `CC` match those rows. The interpreter alert for both genotypes says higher myopathy risk on simvastatin and tells the reader to lower the dose or switch to rosuvastatin or pravastatin. It does not mention the 20 mg rosuvastatin cap.
- **Evidence:** FDA simvastatin, 521 TC or CC, is section 2: higher myopathy risk, higher on 80 mg than on lower doses. FDA atorvastatin, 521 CC only, is section 3. CPIC guideline `SLCO1B1, ABCG2, CYP2C9, and Statins`, id 100426, version 73, has drug-specific recommendations for seven statins. ABCG2 is not a GenomIQ gene. The rosuvastatin 20 mg cap is cited to HCSC and Swissmedic, which were not re-opened. **Verified** FDA section split. **Not verified** the 20 mg figure.
- **Proposed resolution:** Keep a simvastatin-specific myopathy statement. Remove the FDA citation from the atorvastatin dose row unless a specialist, after reading the CPIC atorvastatin recommendation, writes a CPIC-only sentence. Do not describe pravastatin or rosuvastatin as generally safer inside the simvastatin alert until those CPIC rows are stored. The Pathogenic label needs the same specialist decision as other non-classification ACMG cells.
- **Specialist:** Required.
- **Impact:** SLCO1B1 row text and the fixed alert. `521T>C` normalization unchanged. PCSK9 and APOE statin prose must not be edited in the same slice.
- **Tests:** `CC` still matches poor function. The alert names simvastatin and does not say atorvastatin has the same FDA myopathy warning. A `TT` result still matches normal function and does not receive the myopathy alert.

### R-11. CYP1A2 AC phenotype

- **Class:** Further research. Leave the knowledge base unchanged.
- **Where:** `data/group5_pharmaco.txt`, section 4.2 bullet and section 4.3 AC row. Already recorded in `docs/CYP1A2_RS762551_PHENOTYPE_REVIEW.md`.
- **Exact statements:** Section 4.2: «AC / CC (Медленный метаболизатор)». Section 4.3 AC phenotype: «Промежуточный метаболизатор». CC remains «Медленный метаболизатор».
- **Current behavior:** The matcher uses the genotype table. An `AC` result displays intermediate, not the section 4.2 bullet. The pending review says not to edit the bullet until a source is identified.
- **Evidence:** CYP1A2 is absent from the CPIC gene table retrieved 23 November 2026. No new source in the enrichment pass assigned AC to either label. **Verified** that the contradiction remains unresolved.
- **Proposed resolution:** No edit. The next research step is to retrieve the DPWG, EMA, and level 3 sources named in section 4.3 and see which label they use. If none of them assigns AC, the specialist decides whether the table or the bullet is withdrawn.
- **Specialist:** Required before any label change. Not required to leave the file as it is.
- **Impact:** None until a source is attached.
- **Tests:** Existing expectation stands: `AC` matches the table phenotype intermediate. Add a regression only to forbid a silent edit of section 4.2 without a cited source id in the change record.

### R-12. VKORC1

- **Class:** Leave the algorithm statement unchanged. Further research before any ancestry or CYP4F2 edit.
- **Where:** `data/group9_VKORC1.txt`, sections 1.2 and 1.4.
- **Exact statements:** «Отдельной таблицы „генотип VKORC1 — процент снижения дозы“ на странице нет». C/C, C/T, and T/T rows say to use a Gage or IWPC algorithm with CYP2C9 `*2` and `*3`, not a VKORC1-only percentage. Section 1.4 also states an ancestry rule: non-African adults use the algorithm; African ancestry without CYP2C9 `*5`, `*6`, `*8`, and `*11` uses clinical dosing; if those alleles are known, reduce 15–30% per CYP2C9 variant allele.
- **Current behavior:** `T/T` matches the increased-sensitivity row. The matcher does not calculate a warfarin dose. CYP4F2 is not a gene.
- **Evidence:** CPIC guideline id 100425, version 73, URL `https://www.clinpgx.org/guideline/PA166251465`, returned zero recommendation rows on 23 November 2026. FDA section 1: VKORC1 −1639G>A, select the initial dose using clinical and genetic factors, monitor INR. **Verified** agreement with "no fixed percentage." The ancestry paragraph and the 15–30% CYP2C9 adjustment were not re-read from that guideline page in the remediation pass. **Not verified** here.
- **Proposed resolution:** Do not edit C/C, C/T, T/T or the algorithm sentence. Re-read `PA166251465` before changing the ancestry paragraph. Do not add a CYP4F2 dose from memory. A missing-co-gene note may be added only as optional enrichment after that reading.
- **Specialist:** Not required to keep the current algorithm sentence. Required before any dose number or ancestry rule changes.
- **Impact:** None for the leave-unchanged decision.
- **Tests:** `T/T` remains matched to the T/T row. The row text does not gain a percent reduction. `C/T` does not match the T/T row.

## Further items from the same research

### R-13. DPYD partial-deficiency dose and flucytosine

- **Class:** Clinical for the dose conflict. Optional enrichment for flucytosine.
- **Where:** `data/group9_DPYD.txt`, section 1.4, first bullet.
- **Exact statement:** Intermediate activity score 1 or 1.5: start at 50% and titrate. Activity score 0.5: avoid or, if no alternative, a strongly reduced dose. Activity score 0: avoid. Source named as the November 2018 annotation table. Tegafur is already "not actionable."
- **Current behavior:** `*2A/*2A` matches the poor-function row through the HGVS expansion. The report can show the 50% reduction.
- **Evidence:** FDA fluorouracil row, section 1: no dose has proven safe in complete deficiency, and the retrieved sentence says there are insufficient data to recommend a dose in partial deficiency. CPIC still publishes activity-score reductions. FDA flucytosine: do not use in complete DPD deficiency. Flucytosine is absent from the local drug table. **Verified.**
- **Proposed resolution:** Do not replace the CPIC percentages with the FDA sentence or the reverse. Store both, and ask the specialist which one the report leads with. Add flucytosine only as an FDA statement, not as a CPIC activity-score row.
- **Specialist:** Required.
- **Impact:** Recommendation text. `*2A/*2A` matching stays.
- **Tests:** The poor-function match still resolves. The report does not describe tegafur as actionable. If flucytosine is added, it is labeled FDA and is not given a 50% CPIC dose.

### R-14. NAT2 isoniazid percentage and hydralazine

- **Class:** Further research for the isoniazid citation. Optional enrichment for hydralazine.
- **Where:** `data/group8_onco.txt`, section 2.3.
- **Exact statement:** «Изониазид: Slow acetylators — снижение дозы на 50%; Rapid — повышение до 125% или дважды в день (CPIC 2022).» Hydralazine bullet: lupus risk and monitoring, no milligram dose.
- **Current behavior:** Phenotype rows can match `*4/*5` and `*5/*5` style calls. The 50% sentence is a bullet.
- **Evidence:** The CPIC catalog retrieved 23 November 2026 has one actionable NAT2 drug, hydralazine, guideline id 6478852, version 19. The downloaded Moderate statements are milligram ranges, not the isoniazid 50% and 125% sentences. FDA lists isoniazid and hydralazine as "Nonspecific (NAT)" in section 3, and lists amifampridine as NAT2 in section 1. **Verified** that this catalog does not contain an isoniazid NAT2 guideline. **Not verified** that no 2022 document used the local numbers. The local citation may be a mis-attribution. It is not yet a demonstrated false dose.
- **Proposed resolution:** Do not change the 50% or 125% figures until the cited 2022 document is opened or shown to be absent. Do not paste the CPIC hydralazine milligram text into the isoniazid bullet. Hydralazine CPIC text is a separate optional slice after specialist approval.
- **Specialist:** Required before either dose is displayed as current.
- **Impact:** None until research returns.
- **Tests:** No NAT2 dose assertion changes in the first implementation sequence. A later hydralazine test must show Moderate CPIC text and must not cite it as FDA.

### R-15. APOE ARIA

- **Class:** Optional enrichment. Clinical before display.
- **Where:** `data/group4_lipids.txt`, E4/E4 risk cell: «Высокий риск болезни Альцгеймера, ИБС, ARIA при антителах к амилоиду».
- **Current behavior:** The isoform table can match E4/E4. The cell names ARIA and does not name donanemab-azbt or lecanemab-irmb, and it does not limit the FDA statement to ε4/ε4 homozygotes as a drug-initiation decision. Statin response is a separate level 2B association.
- **Evidence:** FDA section 1 names those two antibodies for APOE ε4/ε4 and ARIA. No CPIC APOE prescribing pair was actionable. **Verified.**
- **Proposed resolution:** Add the two FDA statements as their own rows after specialist approval. Do not turn the statin association into a dose. Do not expand ARIA to heterozygotes beyond the retrieved table.
- **Specialist:** Required.
- **Impact:** E4/E4 recommendation content. Isoform matching can stay.
- **Tests:** E3/E4 does not receive the ε4/ε4 antibody warning. E4/E4, if the warning is approved, names the two drugs and does not change a statin dose.

### R-16. Evidence class is missing on annotation-heavy genes

- **Class:** Technical. It must not change recommendation wording.
- **Where:** Groups 1–3 and the empty pharmacogenetics sections in group 8. SOD2, CAT, GPX1, NQO1, IL6, TNF, NLRP3, CRP, VDR, and the GST genes.
- **Current behavior:** ClinPGx-style rows and local bullets render in the same recommendation channel. CPIC has no actionable pair for these genes. CAT's local negative CPIC check is correct.
- **Evidence:** CPIC gene and pair catalogs, 23 November 2026. **Verified.**
- **Proposed resolution:** Add a non-clinical label, in a later approved slice, that these rows are curated associations. Do not delete them and do not write new doses. NQO1 must not be able to alter the warfarin or fluorouracil text owned by VKORC1, CYP2C9, and DPYD.
- **Specialist:** Not required for a label that does not change clinical words. Required if any bullet is rewritten as an instruction.
- **Impact:** Display grouping only.
- **Tests:** Drug lists and row counts for these genes stay the same. A warfarin report's dose sentence still comes from VKORC1 or CYP2C9, not from NQO1.

### R-17. ACMG column used without an ACMG classification

- **Class:** Clinical where the column says Pathogenic or Risk factor for a common polymorphism. Technical to stop calling the column ACMG.
- **Where:** MTHFR (R-02), MTR section 2.2, SLCO1B1 CC (R-10), NAT2 ultra-slow, and other genotype tables that use the same header.
- **Current behavior:** The header is parsed as a genotype column because it contains "ACMG". The matcher can show it as part of the row.
- **Evidence:** No ACMG classification document was retrieved for MTR, SLCO1B1, or NAT2. **Verified** absence. **Not verified** that each cell is clinically false.
- **Proposed resolution:** Rename or footnote the column as "local label, not an ACMG classification" only after R-02 is decided, so one gene is not relabeled in isolation.
- **Specialist:** Required for any cell that currently says Pathogenic.
- **Impact:** Display of the column. Match keys unchanged.
- **Tests:** Snapshot the column values before and after. Only cells named in the approved list may change.

### R-18. Fixed alerts that are stronger than the knowledge base

- **Class:** Clinical.
- **Where:** `src/interpreter.py`, alert and doctor's-note builders. F2 heterozygous or homozygous: hormonal contraceptives are not recommended. CYP2C19 listed diplotypes: switch to ticagrelor or prasugrel. SLCO1B1 CT/CC: the simvastatin alert in R-10. MTHFR TT: the alert in R-02, which is closer to the knowledge-base risk cell than to Pathogenic.
- **Current behavior:** These sentences are added even when the knowledge-base row is more cautious or more specific.
- **Evidence:** The enrichment pass did not retrieve a contraceptive guideline for F2. FDA clopidogrel says consider another P2Y12 inhibitor. **Verified** for the code path and the FDA clopidogrel sentence. **Not verified** for a contraindication to contraceptives.
- **Proposed resolution:** Put F2 and the named CYP2C19 alternatives on the review queue. Do not delete them as part of a technical slice.
- **Specialist:** Required.
- **Impact:** Alert and narrative text only.
- **Tests:** After an approved wording change, the fixture for F2 `GA` and CYP2C19 `*2/*2` matches the approved sentence exactly. Until then, current tests that lock the old sentence must not be "fixed" by weakening them silently.

## TPMT and NUDT15

NUDT15 is not added.

**Verified model.** CPIC's thiopurine recommendations are a two-gene table. The local TPMT file already says its azathioprine percentages were taken at NUDT15 normal. FDA treats the pair as "TPMT and/or NUDT15." GenomIQ can store TPMT. It cannot currently store an NUDT15 diplotype, and the matcher will not infer one.

**Interpretation consequence.** A TPMT poor metabolizer is still a high-myelosuppression result on the local row, and that qualitative warning does not require NUDT15. A numeric start of 30–80% or 20–50% does require the second gene. Showing the number without the condition overstates how completely the CPIC table was applied. Showing a fabricated NUDT15 normal result would be worse.

**Data-model consequence.** A recommendation needs a co-gene condition: gene, expected phenotype, and the status `tested` or `not tested`. When the status is `not tested`, the renderer uses the specialist-approved fallback sentence and does not copy the conditional percentage into the unconditional dose field. NUDT15 stays a reference on the TPMT recommendation until a separate dossier, allele definitions, and review exist. Adding the symbol to `KNOWN_VARIANTS` or to a group file is not a substitute for that record.

**What stays true without NUDT15.** `*1/*1`, intermediate diplotypes, and poor diplotypes can still match. The poor-metabolizer alternative-drug sentence is the local CPIC summary for that phenotype and remains subject to R-06's warning, not to deletion.

## Source retrieval still required

### PharmVar

Needed before any star-allele definition is added or corrected for CYP2D6, CYP2C19, CYP2C9, DPYD, NAT2, SLCO1B1, or TPMT. The live API requires a key. The legacy CYP2D6 page was opened and is not an acceptable import. Retrieve, per gene: core allele name, defining variants, reference sequence, function, activity value, and version. Do not import suballeles in the first load. Acceptance of an import is a curator decision, not an automatic overwrite of local `*4` or `*10` examples.

### DPWG

Needed before any conflict row is described as "CPIC and DPWG agree," and before the CYP1A2 AC label is chosen. Priority genes: CYP2D6, CYP2C19, CYP2C9, SLCO1B1, DPYD, TPMT, VKORC1, HLA-B, NAT2, CYP1A2. For each, store the DPWG drug, phenotype, recommendation, and date beside the CPIC statement. Do not merge them.

### EMA

Needed before the local group 5 numbers that cite EMA or HCSC are kept or deleted. Priority rows: mavacamten 2.5/5 mg, siponimod, eliglustat, aripiprazole, brexpiprazole, and the CYP1A2 olanzapine row that already says "EMA, Criteria Not Met." Retrieve the product-information section, the date, and the genotype condition. A citation in the Markdown file is not a substitute for that page.

## Separation

**Technically correctable after approval, without a new dose:** R-16 evidence-class label; the mechanical split of the HLA-DRB1 cell once the specialist accepts the FDA sentence; a "NUDT15 not tested" flag that only adds the approved warning.

**Clinical decisions:** R-01, R-02, R-03, R-04, R-05 display strength, R-06 warning text, R-07, R-08, R-09, R-10, R-13, R-15, R-17 Pathogenic cells, R-18.

**Further research:** R-11 CYP1A2 source; R-12 ancestry re-read; R-14 isoniazid citation; PharmVar, DPWG, and EMA retrieval; MTHFR frequencies and activity percentages; the 55.6 percent PCSK9 paper; PMID 41618934.

**Optional enrichment:** HLA-B `*57:01` and `*58:01` rows; DPYD flucytosine as an FDA statement; NAT2 hydralazine CPIC text; APOE antibody-specific ARIA rows; CYP2C9 NSAID rows that are in CPIC but not stored drug by drug (flurbiprofen, ibuprofen, lornoxicam, meloxicam, piroxicam, tenoxicam, fosphenytoin, fluvastatin). Ibuprofen must keep the FDA section 3 distinction.

**Leave unchanged:** VKORC1 algorithm and the C/C, C/T, T/T genotypes; DPYD tegafur "not actionable"; CYP1A2 table phenotype until a source is found; CAT's statement that it is not a CPIC guideline gene; COMT Val158Met with no opioid dose, because the CPIC pair flag is not actionable; the refusal to add NUDT15 now.

## Approval

No item in this plan is implemented by its publication. The next action is review of `09_clinical_review_queue.md`. Implementation order, if that review approves any slice, is `10_implementation_sequence.md`.
