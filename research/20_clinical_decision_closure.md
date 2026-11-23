# 20. Clinical decision closure

Closure date: 23 November 2026.

This document assigns one evidence status to each of the 16 questions in `research/09_clinical_review_queue.md`. It does not change the knowledge base, the parser, the matcher, generated JSON, reports, or tests.

The writer of this document is not the clinical decision-maker. A status of `CONFLICTING EVIDENCE — SPECIALIST DECISION REQUIRED`, `INSUFFICIENT EVIDENCE — DO NOT CLAIM`, or `SOURCE ACCESS BLOCKED — DO NOT CLAIM` means the existing sentence must not be treated as settled.

## Source-access log for this pass

Retrieved and used:

- CPIC recommendation rows already saved in `research/sources/cpic_recommendations_unique.json` and `research/sources/cpic_recommendations_panel.json`, from the CPIC API `https://api.cpicpgx.org/v1/`. Guideline pages used below are the ClinPGx URLs stored on those rows.
- CPIC warfarin guideline publication, 2017: `https://files.cpicpgx.org/data/guideline/publication/warfarin/2017/warfarin.pdf` (ClinPGx guideline `https://www.clinpgx.org/guideline/PA166251465`, PMID 28198005).
- FDA Table of Pharmacogenetic Associations, local snapshot `research/sources/fda_pgx_associations_2026-11-23.md`, retrieved 23 November 2026. Section 3 of that table states that impact on safety or response has not been established.
- ACMG policy statement: Hickey SE, Curry CJ, Toriello HV. ACMG Practice Guideline: lack of evidence for MTHFR polymorphism testing. Genet Med. 2013;15(2):153–156. PMID 23288205. doi:10.1038/gim.2012.165. Full text was read in the preceding research pass. The published erratum was not opened in this closure pass.

Retrieved only as secondary annotations, not as the primary publisher file:

- ClinPGx annotations of DPWG recommendations. The KNMP source PDF was not opened. A failed ClinPGx API filter `source=dpwg` (HTTP 400, “No such property: source”) is not evidence that DPWG has no recommendation.
  - Pantoprazole, annotation PA166104958. Recorded text: for CYP2C19 poor and intermediate metabolizers, no action is required for pantoprazole; for ultrarapid metabolizers, a higher dose or another PPI is described. February 2026 wording update of a recommendation dated 20241201; November 2018 table.
  - Metoprolol, annotation PA166104995. Recorded text: poor metabolizers, no more than 25% of the standard dose when a gradual heart-rate reduction is desired or when symptomatic bradycardia occurs, otherwise no action; intermediate metabolizers, 50%; ultrarapid metabolizers, up to 2.5 times. February 2022 wording update of a November 2018 table.
  - Simvastatin, annotation PA166182844, paper PMID 39676086 (2024). Recorded text: SLCO1B1 521 TC, avoid more than 40 mg if no alternative; 521 CC, choose an alternative; atorvastatin is affected less and is not recommended when extra myopathy risk factors are present.

Access attempted and not usable as product-information evidence:

- PharmVar `https://www.pharmvar.org/api-service/genes` returned HTTP 401, “API Key is invalid or missing”. No allele definition was taken from PharmVar. The legacy page `https://www.pharmvar.org/htdocs/cyp2d6.htm` is archived nomenclature and was not used.
- EMA Camzyos index `https://www.ema.europa.eu/en/medicines/human/EPAR/camzyos` returned HTTP 200 HTML. The genotype statements inside the product information were not extracted.
- Health Canada Drug Product Database index `https://health-products.canada.ca/dpd-bdpp/` returned HTTP 200 HTML. Product monographs for the cited milligram statements were not extracted.
- Swissmedic human medicines index `https://www.swissmedic.ch/swissmedic/en/home/humanarzneimittel.html` returned HTTP 200 HTML. Product information for the cited milligram statements was not extracted.

Numeric claims that rest only on HCSC, Swissmedic, or EMA therefore stay `SOURCE ACCESS BLOCKED` inside the question that contains them. A portal index returning HTTP 200 does not confirm a dose.

---

## Question 1

### A. Original disputed statement

`Совместный анализ этих генов позволяет оценить риск гипергомоцистеинемии, которая является независимым фактором риска тромбозов, сердечно-сосудистых заболеваний, невынашивания беременности и дефектов нервной трубки (ДНТ) у плода.`

The same question includes these recommendation sentences:

`TT или CT+AC: Генетически снижена способность усваивать обычную фолиевую кислоту. Рекомендуется контроль уровня гомоцистеина в крови (целевой уровень обычно < 7-8 мкмоль/л).`

`При планировании беременности необходимо обсудить с врачом прием активных форм фолатов (L-метилфолат/метафолин) вместо стандартной фолиевой кислоты для профилактики дефектов нервной трубки у плода.`

`При высоких значениях гомоцистеина (>10-12 мкмоль/л) у носителей ТТ целесообразно назначение комплекса метилированных витаминов B9, B12 и B6.`

### B. Location

- Source file: `data/group7_folate.txt`
- Group: 7, folate and methionine cycle
- Section: group introduction, line 11; gene MTHFR, section 1.3, lines 41–47
- Field: prose recommendations, not a genotype-table cell

### C. Clinical issue

The introduction presents joint testing of these genes as a way to assess hyperhomocysteinemia as an independent risk factor for thrombosis, cardiovascular disease, pregnancy loss, and fetal neural-tube defects. Section 1.3 then tells a TT carrier to replace ordinary folic acid with L-methylfolate and gives homocysteine targets of <7–8 µmol/L and >10–12 µmol/L.

### D. Evidence reviewed

- ACMG, Hickey, Curry, Toriello, Genet Med 2013;15(2):153–156, PMID 23288205, doi:10.1038/gim.2012.165. The statement says MTHFR polymorphism testing should not be ordered for at-risk family members or as part of routine evaluation for thrombophilia or recurrent pregnancy loss. It says a genotype does not change the recommendation to offer standard folic acid supplementation. It does not assign a diagnosis, a methylfolate product, or the numeric targets in section 1.3.
- CPIC gene table, retrieved 23 November 2026: MTHFR is not an actionable CPIC gene in that table.
- FDA Table of Pharmacogenetic Associations, 23 November 2026 snapshot: no MTHFR folic-acid or methylfolate row was used for this question.
- The 2013 erratum was not opened.

### E. Evidence comparison

- Introduction as a testing indication for thrombophilia and recurrent pregnancy loss: contradicted by the ACMG statement that was read.
- Biochemical association between reduced MTHFR activity and higher homocysteine: supported as a biochemical association. It is not a diagnosis and it is not an indication to test.
- L-methylfolate in place of standard folic acid, and the two homocysteine cut-points: unsupported in the sources retrieved.
- Conditional: standard folic-acid supplementation for neural-tube-defect prevention remains the ACMG statement. Genotype-specific substitution was not found there.

### F. Clinical determination

`CONFLICTING EVIDENCE — SPECIALIST DECISION REQUIRED`

### G. Exact approved sentence

`NO CLINICAL SENTENCE APPROVED.`

### H. Rationale

The ACMG statement and the local testing-and-methylfolate advice point in different directions. Choosing the 2013 statement as laboratory policy, or retaining the local advice, is a specialist decision. The numeric targets and the L-methylfolate substitution do not have a retrieved authoritative source, so they cannot be rewritten into a new recommendation from this pass.

### I. Implementation impact

No implementation now. A later change, only after a specialist decision, would touch source text in `data/group7_folate.txt`, the report text that copies section 1.3, and the MTHFR sentences in `src/interpreter.py`. The matcher does not need a new genotype. No parser change is required to keep the current text.

### J. Confidence / limitation

The 2013 erratum was not read. Whether a later professional-society statement has replaced this ACMG document for the laboratory was not established. Homocysteine measurement as ordinary clinical chemistry is outside this question.

### Dependency

`DEPENDENCY FOUND`

- `data/group7_folate.txt` lines 140–141 repeat a high thrombosis risk for `MTHFR TT + MTRR GG` and recommend prophylactic anticoagulation for `MTHFR TT + F2 / F5`. Those sentences depend on this question and are not approved here.
- `src/interpreter.py` MTHFR alert and doctor’s note state a homocysteine association and that ACMG does not recommend routine testing. They do not state the methylfolate or numeric-target claims. They stay as code until a specialist approves report wording.

---

## Question 2

### A. Original disputed statement

`Ассоциация с повышением гомоцистеина. Клиническая значимость для тромбоза/невынашивания обсуждается (ACMG не рекомендует рутинное тестирование). | Pathogenic / Risk factor`

The disputed label is the ACMG-column cell `Pathogenic / Risk factor` on the MTHFR TT row. The same column header is used on other genes.

### B. Location

- Source file: `data/group7_folate.txt`
- Group: 7
- Section: 1.2, MTHFR genotype table, TT row
- Field: column headed `ACMG`

### C. Clinical issue

The cell presents `Pathogenic / Risk factor` under an ACMG header for MTHFR C677T TT. The question is whether that word is an ACMG classification.

### D. Evidence reviewed

- ACMG 2013, PMID 23288205, as in Question 1. The statement discusses test ordering. It does not classify c.665C>T (C677T) as Pathogenic.
- ClinVar was not re-queried for this allele in this closure pass.
- The same header appears on other tables, including MTR, SLCO1B1, NAT2, F2, and F5. Those genes were not reclassified against a variant database in this pass.

### E. Evidence comparison

- `Pathogenic` as an ACMG classification of MTHFR TT: unsupported.
- The neighboring sentence that ACMG does not recommend routine testing: supported by the 2013 statement.
- A replacement pathogenicity word: insufficient evidence. None is approved.

### F. Clinical determination

`INSUFFICIENT EVIDENCE — DO NOT CLAIM`

### G. Exact approved sentence

`REMOVE THIS CLAIM.`

This removal applies to the assertion that the MTHFR TT cell is an ACMG classification of Pathogenic. No replacement classification is approved. The sentence that ACMG does not recommend routine testing can remain, because that part is the ACMG statement.

### H. Rationale

An ACMG test-ordering statement is not a variant classification. Putting `Pathogenic` in a column headed ACMG states a classification the 2013 document does not make. No retrieved source in this pass supplies a different approved class for that cell.

### I. Implementation impact

No implementation now. A later edit would change the MTHFR TT cell in `data/group7_folate.txt` and any report that prints the ACMG column. A global rename of the column on other genes is not authorized by this question. The matcher does not read the ACMG column.

### J. Confidence / limitation

ClinVar, and any laboratory classification policy newer than the 2013 statement, were not retrieved for this cell. Other genes that use the same header remain unclassified by this decision.

### Dependency

`DEPENDENCY FOUND`

The ACMG header is shared. This decision does not authorize edits to F2, F5, SLCO1B1 CC, NAT2, or other Pathogenic cells.

---

## Question 3

### A. Original disputed statement

`Высокий риск гепатотоксичности на лапатинибе, риск панкреатита на азатиоприне, сниженный ответ на вакцину от гепатита В`

### B. Location

- Source file: `data/group2_immune.txt`
- Group: 2, immune
- Section: genotype table HLA-DRB1 (*07:01), positive row
- Field: `Клинический риск`

### C. Clinical issue

One cell states three clinical actions for HLA-DRB1*07:01: lapatinib hepatotoxicity, azathioprine pancreatitis, and reduced hepatitis B vaccine response.

### D. Evidence reviewed

- FDA Table of Pharmacogenetic Associations, 23 November 2026 snapshot, section 2, lapatinib, HLA-DRB1 *07:01 positive: higher adverse-reaction risk (hepatotoxicity); monitor liver function tests regardless of genotype. The same section has a separate HLA-DQA1*02:01 lapatinib row with the same monitoring sentence.
- CPIC pair list retrieved 23 November 2026: HLA-DRB1 pairs are not `usedforrecommendation`. Abacavir and allopurinol actionable pairs are HLA-B.
- Azathioprine pancreatitis and hepatitis B vaccine response: not retrieved as an FDA or CPIC action in this pass. They remain study-level associations unless a specialist later reviews those papers.

### E. Evidence comparison

- Lapatinib hepatotoxicity with monitoring regardless of genotype: supported by FDA section 2.
- The three outcomes as one action of equal standing: unsupported.
- Azathioprine pancreatitis and vaccine response as regulatory or CPIC actions: insufficient evidence in this pass.

### F. Clinical determination

`RESOLVED — NARROW`

### G. Exact approved sentence

`Носительство HLA-DRB1*07:01: по таблице фармакогенетических ассоциаций FDA, раздел 2, лапатиниб — более высокий риск нежелательной реакции (гепатотоксичность); функциональные пробы печени мониторуют независимо от генотипа.`

The pancreatitis and vaccine clauses do not remain in that clinical-risk cell.

### H. Rationale

FDA section 2 supports one monitoring statement for lapatinib. It does not support folding two additional outcomes into the same action. The approved sentence is a close rendering of that FDA row, including the point that monitoring is independent of genotype.

### I. Implementation impact

No implementation now. A later edit would change one cell in `data/group2_immune.txt`. The parser and matcher can already represent `*07:01 Positive`. Report text that copies the cell would change with the source. No new recommendation logic.

### J. Confidence / limitation

HLA-DQA1*02:01 is a separate FDA row and is not added here. Study annotations for pancreatitis and vaccine response were not re-read, so they are not declared false. They are not approved as actions.

### Dependency

`NO DIRECT DEPENDENCY FOUND` in the matcher. The same file’s other HLA-DRB1 narrative was not found to repeat the three-part cell.

---

## Question 4

### A. Original disputed statement

The record states that its clinical aim is HLA-B*15:02, and that abacavir, allopurinol, phenytoin, and fosphenytoin are other alleles, not *15:02. There is no genotype row whose cell is `*57:01` or `*58:01`.

Section 1.3: `У гена есть и другие пары уровня A (абакавир, аллопуринол, фенитоин, фосфенитоин); они про другие аллели, не *15:02.`

### B. Location

- Source file: `data/group9_HLA-B.txt`
- Group: 9, HLA-B
- Section: header and section 1.3
- Field: absence of genotype rows for `*57:01` and `*58:01`

### C. Clinical issue

Whether `*57:01` and `*58:01` should be added as matchable alleles, and which source sentence would be the recommendation if they were added.

### D. Evidence reviewed

- CPIC abacavir, guideline `https://www.clinpgx.org/guideline/PA166251444`. Strong rows include “Abacavir is not recommended” and “Use abacavir per standard dosing guidelines.” Phenotype keys in the saved extract must be read with the allele; the action “not recommended” is the HLA-B*57:01 action in that guideline.
- CPIC allopurinol, guideline `https://www.clinpgx.org/guideline/PA166251446`. Strong rows include “Allopurinol is contraindicated” and standard dosing.
- FDA table, 23 November 2026 snapshot. Section 1, abacavir, HLA-B *57:01 positive: do not use abacavir. Section 2, allopurinol, HLA-B *58:01 positive: higher risk of severe skin reactions. The FDA allopurinol row does not use the word contraindicated. Section 2, pazopanib, HLA-B *57:01: monitor liver function tests regardless of genotype.
- The current matcher matches a genotype cell. `*57:01` and `*58:01` are not cells in this file, so a patient result of those alleles does not match this record.

### E. Evidence comparison

- Clinical importance of both alleles: supported.
- A single shared contraindication sentence: contradicted. CPIC allopurinol says contraindicated. FDA section 2 says higher risk and does not use that word. Abacavir “do not use” is separately supported by both CPIC and FDA section 1.
- Inventing a match against the current `*15:02` row: unsupported.

### F. Clinical determination

`CONFLICTING EVIDENCE — SPECIALIST DECISION REQUIRED`

### G. Exact approved sentence

`NO CLINICAL SENTENCE APPROVED.`

### H. Rationale

The alleles are clinically important, and the file correctly says they are not *15:02. Adding them requires a specialist to choose the lead sentence where CPIC and FDA wording differ, especially for allopurinol. Absence of a row is an implementation gap. It is not a reason to match those alleles to `*15:02`.

### I. Implementation impact

No implementation now. After a specialist approves exact sentences, source text would gain separate genotype rows, and the matcher would need those strings. No match should be inferred from the current parser.

### J. Confidence / limitation

Phenytoin and fosphenytoin dose text was not copied into this decision. Pazopanib *57:01 monitoring is a separate FDA section 2 statement and is not approved as an added row here.

### Dependency

`DEPENDENCY FOUND`

`data/group9_HLA-B.txt` section 1.3 already points at the other alleles without giving them rows. Any future row must stay separate from the `*15:02` carbamazepine row.

---

## Question 5

### A. Original disputed statement

`Наивному пациенту не назначать карбамазепин. Это сохраняется и когда альтернативы нет. Сила: Strong`

### B. Location

- Source file: `data/group9_HLA-B.txt`
- Group: 9, HLA-B
- Section: 1.2 genotype table, row whose genotype cell is `*15:02`
- Field: recommendations cell

### C. Clinical issue

The row says a carbamazepine-naive carrier of HLA-B*15:02 is not prescribed carbamazepine, and that this remains true when no alternative exists, at CPIC strength Strong.

### D. Evidence reviewed

- CPIC carbamazepine recommendations, guideline `https://www.clinpgx.org/guideline/PA166251448`, downloaded rows. The saved extract contains Strong rows “If patient is carbamazepine-naïve and alternative agents are available, do not use carbamazepine” and “If patient is carbamazepine-naïve, do not use carbamazepine”, plus Optional rows “If patient is carbamazepine-naïve and alternative agents are not available, consider the use of carbamazepine with increased frequency of clinical monitoring.” Phenotype objects on those carbamazepine rows in `cpic_recommendations_panel.json` are empty `{}`, so this extract does not show which row belongs to HLA-B*15:02 and which belongs to HLA-A*31:01.
- The local file itself assigns the “no alternative, consider with monitoring” Optional row to HLA-A*31:01 positive and HLA-B*15:02 negative.
- FDA table, section 1, carbamazepine, HLA-B *15:02 positive: avoid use unless potential benefits outweigh risks and consider risks of alternative therapies. Genotyping is not a substitute for clinical vigilance.
- FDA section 2, oxcarbazepine, HLA-B *15:02: higher risk of severe skin reactions. It does not say “avoid even when no alternative.”

### E. Evidence comparison

- Avoidance for a naive *15:02 carrier: supported in direction by both CPIC and FDA.
- “This remains true even when no alternative exists,” labeled Strong: ambiguous in the CPIC extract, because an Optional “no alternative, consider with monitoring” row exists and the phenotype keys were empty.
- FDA “avoid unless benefits outweigh risks”: conditional, and it is not the same sentence as unconditional avoidance.

### F. Clinical determination

`CONFLICTING EVIDENCE — SPECIALIST DECISION REQUIRED`

### G. Exact approved sentence

`NO CLINICAL SENTENCE APPROVED.`

### H. Rationale

The local Strong sentence, the CPIC rows that still mention alternatives, and the FDA “unless benefits outweigh risks” sentence cannot be collapsed. Empty phenotype fields in the saved CPIC extract block a safe assignment of the “even if no alternative” clause to *15:02 from this pass.

### I. Implementation impact

No implementation now. The existing `*15:02` match behavior is an engineering fact and is not a clinical approval of this sentence. A later wording change would be source text and the report. The matcher already recognizes `*15:02`.

### J. Confidence / limitation

A CPIC table with phenotype keys filled in could resolve which Strong row is *15:02. That labeled table was not reconstructed here. Lamotrigine remains “no separate CPIC level A recommendation” in the local file; that negative finding was not re-opened as a new claim.

### Dependency

`DEPENDENCY FOUND`

Section 1.4 repeats “не назначать карбамазепин” for a naive *15:02 carrier. Oxcarbazepine has its own Strong “do not prescribe” bullet. Those lines follow this question and were not given a separate approved sentence.

---

## Question 6

### A. Original disputed statement

`Диплотипы взяты из таблицы CPIC diplotype для TPMT. Рекомендации — из таблицы CPIC для азатиоприна при NUDT15 Normal Metabolizer, если не сказано иначе.`

Intermediate row: `Если стандартная стартовая доза не ниже 2 мг/кг/сут, начать с 30–80% этой дозы.`

Section 1.4: `Intermediate Metabolizer или Possible Intermediate Metabolizer при нормальном NUDT15: 30–80% стандартной стартовой дозы, если она не ниже 2 мг/кг/сут. Сила: Strong.`

`Intermediate Metabolizer и по TPMT, и по NUDT15: 20–50% стандартной стартовой дозы, если она не ниже 2 мг/кг/сут. Сила: Moderate.`

### B. Location

- Source file: `data/group9_TPMT.txt`
- Group: 9, TPMT
- Section: 1.2 header and genotype table; section 1.4
- Field: recommendation cells and bullets

### C. Clinical issue

The 30–80% range is written as the CPIC azathioprine recommendation when NUDT15 is a normal metabolizer. A TPMT-only result does not establish that NUDT15 is normal. The 20–50% range is a both-gene intermediate recommendation.

### D. Evidence reviewed

- CPIC, TPMT, NUDT15 and thiopurines, `https://www.clinpgx.org/guideline/PA166251442`, guideline id 100428, version 72, rows in the saved recommendation file.
  - `NUDT15=No Result | TPMT=Intermediate Metabolizer`, Strong: “Based on TPMT, initiate therapy with reduced starting doses (30-80% of standard starting dose) if standard starting dose is ≥2 mg/kg/day. If starting dose is already below standard starting dose, dose reduction might not be necessary. During therapy, adjust the doses of azathioprine based on the degree of myelosuppression and disease-specific guidelines. It usually takes at least 2-4 weeks of stable dosing to reach steady state after each dose adjustment.”
  - `NUDT15=No Result | TPMT=Poor Metabolizer`, Strong: “Consider alternative nonthiopurine immunosuppressant therapy.”
  - `NUDT15=No Result | TPMT=Normal Metabolizer`, Strong: standard starting dose based on TPMT.
  - The 20–50% range is the both-intermediate row, not the no-result row.
- FDA table, section 1, mercaptopurine and thioguanine, “TPMT and/or NUDT15”: poor metabolizers generally tolerate 10% or less of the recommended dosage; intermediate metabolizers may require reductions based on tolerability; intermediate metabolizers for both genes may require more substantial reductions; refer to FDA labeling.
- PMID 41618934, cited by the local file as the 2025/2026 guideline, was not re-opened in this pass. The May 2026 possible-intermediate note in the local file was not re-derived.

### E. Evidence comparison

- 30–80% when the sentence says the patient is a normal NUDT15 metabolizer: supported only for that CPIC row.
- Showing 30–80% for a TPMT intermediate result with no NUDT15 input, if and only if the sentence says “Based on TPMT” and keeps the “already below standard” clause: supported by the CPIC no-result row.
- Treating a TPMT-only result as NUDT15 normal: unsupported.
- Showing 20–50% from TPMT alone: contradicted. That range is the both-gene intermediate row.
- Merging FDA “10% or less” with CPIC 30–80% into one number: unsupported.

### F. Clinical determination

`RESOLVED — NARROW`

### G. Exact approved sentence

`Если в результате нет NUDT15, а TPMT — промежуточный метаболизатор, показывать только формулировку CPIC для NUDT15=No Result: «Based on TPMT, initiate therapy with reduced starting doses (30-80% of standard starting dose) if standard starting dose is ≥2 mg/kg/day. If starting dose is already below standard starting dose, dose reduction might not be necessary.» Дальше корректировать по миелосупрессии и профильным правилам; стабильное дозирование обычно не раньше 2–4 недель. Сила: Strong. Если в результате нет NUDT15, а TPMT — медленный метаболизатор: «Consider alternative nonthiopurine immunosuppressant therapy.» Сила: Strong. Диапазон 20–50% показывать только когда оба гена — промежуточные метаболизаторы.`

### H. Rationale

CPIC already publishes the no-result row. The safer wording is that row, including “Based on TPMT,” rather than a header that assumes NUDT15 is normal. The matcher must not be described as having tested NUDT15 unless the input contains NUDT15. FDA’s “10% or less” stays a separate label statement and is not approved as a substitute for the CPIC intermediate range.

### I. Implementation impact

No implementation now. A later edit would change `data/group9_TPMT.txt` header, intermediate row, and section 1.4. The matcher has no NUDT15 join. Report logic must branch on whether the input contains NUDT15 before choosing 30–80%, 20–50%, or the no-result sentence. Do not add NUDT15 as a gene in this decision.

### J. Confidence / limitation

PMID 41618934 was not re-read. Mercaptopurine and thioguanine follow the same CPIC interaction statement in the local file; the FDA “10% or less” sentence remains beside them and was not chosen as the lead percentage. A specialist may still want the FDA sentence displayed next to CPIC. This decision does not merge them.

### Dependency

`DEPENDENCY FOUND`

Section 1.3 dosage annotations say “снижение дозы” without a percentage. They must not be filled with 20–50% or with FDA 10% unless the gene result matches the row that carries that figure.

---

## Question 7

### A. Original disputed statement

`Статины (аторвастатин и др.): носители rs11591147 T-аллеля — повышенный ответ, 55.6% большее снижение LDL-C. Рассмотреть снижение дозы.`

The same gene also says: `GT / TT (R46L) — протективный: Сниженный риск ИБС, более низкий LDL-C. Не требует коррекции, благоприятный профиль.`

And the level-3 row: `55.6% большее снижение LDL-C у носителей T-аллеля (афроамериканцы)`.

### B. Location

- Source file: `data/group4_lipids.txt`
- Group: 4, lipids
- Section: 5.4 pharmacogenetic table and 5.6 recommendations, PCSK9 R46L
- Field: physician bullet and level column `3`

### C. Clinical issue

One bullet says R46L does not require correction. Another says to consider a statin dose reduction because of a 55.6% greater LDL-C reduction.

### D. Evidence reviewed

- CPIC gene table, 23 November 2026: PCSK9 is absent.
- FDA Table of Pharmacogenetic Associations, 23 November 2026 snapshot: no PCSK9 row.
- The paper behind 55.6% was not opened in this pass.
- SLCO1B1 statin rules were not copied onto PCSK9.

### E. Evidence comparison

- A prescribing instruction to reduce the statin dose for this genotype: insufficient evidence.
- “Does not require correction” as a guideline recommendation: insufficient evidence in this pass. It is not approved as the replacement.
- The two local sentences: contradicted by each other. Neither is promoted.

### F. Clinical determination

`INSUFFICIENT EVIDENCE — DO NOT CLAIM`

### G. Exact approved sentence

`REMOVE THIS CLAIM.`

This removal is the dose-reduction sentence `Рассмотреть снижение дозы.` The 55.6% figure is not approved as a prescribing fact because its paper was not opened. `Не требует коррекции` is not approved as a guideline sentence either.

### H. Rationale

No CPIC or FDA recommendation supports a PCSK9 R46L dose reduction. Keeping both the dose bullet and the “no correction” bullet would preserve a contradiction. This pass does not choose a new dose and does not certify the protective sentence as a prescribing rule.

### I. Implementation impact

No implementation now. A later neutralization would delete or quarantine the dose bullet in `data/group4_lipids.txt` and any report line copied from it. No matcher change. No statin rule should be inherited from SLCO1B1.

### J. Confidence / limitation

The primary paper may describe an association. Until it is read, the percentage stays unclaimed. Population restriction to African American participants is inside the local level-3 cell and was not independently checked.

### Dependency

`DEPENDENCY FOUND`

Section 5.4 and section 5.6 state the same 55.6% figure. Both are covered by this removal. The “no correction” bullet remains in the file and must not be read as the approved resolution.

---

## Question 8

### A. Original disputed statement

`Омепразол, лансопразол, пантопразол | PM | Снижение дозы | CPIC, FDA`

Related sentences in the same table and genotype section:

`Эсциталопрам | PM | Начальная доза 5 мг, максимум 10 мг | HCSC, Swissmedic`

`Циталопрам | PM | Максимум 20 мг/сут (риск QT) | FDA, HCSC, Swissmedic`

`Мавакамтен | PM | Начальная доза 2.5 мг, максимум 5 мг | FDA, EMA`

`*1/*2, *1/*3, *2/*17 | Intermediate Metabolizer (IM) | ... Снижение доз ИПП, циталопрама`

`*2/*2, *2/*3, *3/*3 | Poor Metabolizer (PM) | ... Снижение доз вориконазола, ИПП`

There is no `*9/*9` sentence in `data/group5_pharmaco.txt`.

### B. Location

- Source file: `data/group5_pharmaco.txt`
- Group: 5, pharmacogenetics
- Section: 2.3 CYP2C19 genotype table and drug table, lines 78–91
- Field: recommendation and source columns

### C. Clinical issue

The PPI row attributes an unconditional poor-metabolizer dose reduction to CPIC and FDA together. Escitalopram states 5 mg and 10 mg from HCSC and Swissmedic. Mavacamten states 2.5 mg and 5 mg from FDA and EMA. The question also asks whether `*9/*9` has any active gene-level recommendation.

### D. Evidence reviewed

- CPIC PPIs, `https://www.clinpgx.org/guideline/PA166251441`. For omeprazole, lansoprazole, pantoprazole, and dexlansoprazole, intermediate and poor metabolizers: initiate the standard starting daily dose; for chronic therapy longer than 12 weeks, if efficacy is achieved, consider a 50% reduction and monitor. Classification is Optional for intermediate metabolizers and for dexlansoprazole poor metabolizers; Moderate for omeprazole, lansoprazole, and pantoprazole poor metabolizers.
- FDA table, 23 November 2026 snapshot.
  - Section 1, pantoprazole: consider dosage reduction in children who are poor metabolizers. No dosage adjustment for adult intermediate or poor metabolizers.
  - Section 1, citalopram, poor metabolizers: maximum recommended dose 20 mg.
  - Section 3, omeprazole, lansoprazole, dexlansoprazole, escitalopram: systemic-concentration statements. Section 3 says impact on safety or response has not been established. Escitalopram has no 5 mg or 10 mg figure in that row.
  - Section 2, mavacamten: the titration and monitoring schedule accounts for CYP2C19, so adjustments based on CYP2C19 genotype are not necessary.
- ClinPGx annotation of DPWG, pantoprazole PA166104958: poor and intermediate metabolizers, no action required. KNMP PDF not opened.
- HCSC, Swissmedic, and EMA product information for the milligram figures: portal indexes returned HTTP 200; the genotype sentences were not extracted.
- PharmVar allele definitions: HTTP 401. No `*9` definition was created.
- Search of `data/group5_pharmaco.txt`: no `*9` string.

### E. Evidence comparison

- Unconditional “reduce the dose” for all three PPIs, cited to FDA: contradicted for adult pantoprazole, and unsupported for omeprazole and lansoprazole as an FDA safety action (section 3).
- The same unconditional row cited to CPIC: contradicted. CPIC starts at the standard dose and makes a later 50% reduction conditional.
- DPWG annotation “no action” for pantoprazole poor and intermediate metabolizers: conflicts with both the local row and the CPIC conditional reduction.
- Citalopram maximum 20 mg as an FDA section 1 statement: supported for the FDA part. HCSC and Swissmedic citations for that row: source access blocked.
- Escitalopram 5 mg and 10 mg: source access blocked. CPIC poor-metabolizer text is a different action: consider a non-CYP2C19 antidepressant; if used, a lower start, slower titration, and 50% of standard maintenance. That is not “start 5 mg, maximum 10 mg.”
- Mavacamten 2.5 mg and 5 mg attributed to FDA: contradicted by the FDA section 2 sentence that an additional genotype adjustment is not necessary. EMA numbers: source access blocked.
- `*9/*9`: no local claim. No allele definition and no recommendation are approved.

### F. Clinical determination

`CONFLICTING EVIDENCE — SPECIALIST DECISION REQUIRED`

### G. Exact approved sentence

`NO CLINICAL SENTENCE APPROVED.`

### H. Rationale

CPIC, the FDA table, and the DPWG annotation do not say the same thing about poor-metabolizer PPIs. A new universal dose would be an invented merger. Escitalopram milligrams and mavacamten milligrams are not confirmed from the regulators cited, and the FDA mavacamten row that was retrieved points the other way. No `*9/*9` recommendation is created.

### I. Implementation impact

No implementation now. The interpreter alerts for `*1/*2`, `*2/*2`, `*2/*3`, and `*3/*3` recommend switching clopidogrel to ticagrelor or prasugrel. That is a separate clopidogrel action, duplicated in code, and it is not approved or rewritten by this question. Parser and matcher need no new star allele.

### J. Confidence / limitation

DPWG is cited from a ClinPGx annotation, not the KNMP file. Opening the HCSC, Swissmedic, and EMA monographs could confirm or refute the milligram cells. Until then those cells stay unclaimed. Voriconazole, clobazam, and the other drug rows in the same table were not re-decided one by one.

### Dependency

`DEPENDENCY FOUND`

- Genotype-table clinical-risk cells say “снижение доз ИПП” for intermediate and poor metabolizers.
- Section 2.2 prose says poor metabolizers clear PPIs slowly and have a higher ulcer-treatment effect, and rapid metabolizers may fail a standard dose. Those sentences are pharmacokinetic color, not the CPIC conditional dose rule.
- `src/interpreter.py` CYP2C19 alert is the clopidogrel switch, not the PPI row.

---

## Question 9

### A. Original disputed statement

`Тамоксифен | У медленных метаболистов повышен риск рецидива рака груди из-за слабой активации препарата.`

`Тамоксифен | IM / PM | Снижение эффективности (риск рецидива рака груди) | CPIC, FDA`

`Метопролол | PM | Снижение дозы | FDA`

`*1/*4, *1/*5, *2/*4, *1/*41 | Intermediate Metabolizer (IM) | Снижение дозы для тамоксифена, метопролола, антидепрессантов`

### B. Location

- Source file: `data/group5_pharmaco.txt`
- Group: 5
- Section: 3.2 substrate table, line 113; 3.3 genotype table, line 120; drug table, lines 131 and 133
- Field: substrate effect, clinical risk, recommendation, source

### C. Clinical issue

Tamoxifen recurrence is attributed to CPIC and FDA. Metoprolol dose reduction is attributed to FDA. The intermediate-metabolizer cell applies a dose reduction to tamoxifen, metoprolol, and antidepressants together.

### D. Evidence reviewed

- CPIC tamoxifen, `https://www.clinpgx.org/guideline/PA166251458`. Poor metabolizer, Strong: recommend alternative hormonal therapy (aromatase inhibitor, with ovarian function suppression in premenopausal women), because those approaches are superior to tamoxifen regardless of CYP2D6. Intermediate metabolizer has both an Optional and a Moderate “consider” row for that therapy. Normal and ultrarapid, Strong: tamoxifen 20 mg/day and avoid moderate or strong CYP2D6 inhibitors.
- FDA table, section 3, tamoxifen: lower active metabolite; impact on efficacy is not well established.
- CPIC metoprolol, beta-blocker guideline `https://www.clinpgx.org/guideline/PA166343383`. Poor metabolizer, Moderate: lowest recommended starting dose, titrate, monitor bradycardia, or select another beta-blocker. Intermediate, Moderate: standard dosing. Ultrarapid: no recommendation.
- FDA table, section 3, metoprolol, poor metabolizers: higher systemic concentrations. No dose-reduction instruction in that row.
- ClinPGx annotation of DPWG, metoprolol PA166104995: poor metabolizers, no more than 25% of the standard dose in specified heart-rate situations, otherwise no action; intermediate, 50%; ultrarapid, up to 2.5 times. KNMP PDF not opened.

### E. Evidence comparison

- “Higher risk of breast-cancer recurrence” cited to FDA: contradicted by the FDA section 3 sentence that efficacy impact is not well established.
- The same recurrence sentence cited to CPIC: partially supported only as a reason CPIC gives for preferring another hormonal therapy in poor metabolizers. CPIC does not say “reduce the dose,” and the intermediate row is “consider,” with two strength labels in the extract.
- Intermediate-metabolizer dose reduction for tamoxifen and metoprolol: contradicted by the CPIC metoprolol intermediate row, which says standard dosing.
- Metoprolol “reduce the dose” cited to FDA: unsupported as an FDA action. CPIC and the DPWG annotation give different actions from each other.

### F. Clinical determination

`CONFLICTING EVIDENCE — SPECIALIST DECISION REQUIRED`

### G. Exact approved sentence

`NO CLINICAL SENTENCE APPROVED.`

### H. Rationale

Three sources describe metoprolol differently, and FDA does not establish the tamoxifen efficacy claim the file attributes to FDA. No lead sentence is selected.

### I. Implementation impact

No implementation now. A later change would be source text in section 3.2 and the drug table, plus report text. The matcher does not encode these doses. Section 2 versus section 3 of the FDA table must stay visible in any future source column.

### J. Confidence / limitation

The DPWG percentages come from a ClinPGx annotation. Codeine, tramadol, and thioridazine rows in the same table were not re-decided.

### Dependency

`DEPENDENCY FOUND`

The intermediate-metabolizer clinical-risk cell repeats the dose-reduction claim for tamoxifen and metoprolol. The poor-metabolizer cell states high toxicity for metoprolol without the FDA section 3 limit.

---

## Question 10

### A. Original disputed statement

`TC / CC (Сниженный захват): Концентрация статина в плазме крови повышается в несколько раз. ... Рекомендация: Снижение дозы симвастатина или переход на правастатин/розувастатин, которые меньше зависят от этого транспортера.`

`CC (521 CC) | ... Высокий риск миопатии и рабдомиолиза. Максимум 20 мг розувастатина. Альтернатива — правастатин/розувастатин | Pathogenic / Risk factor`

`Аторвастатин | 521 CC | Снижение дозы | CPIC Level 1A, FDA`

### B. Location

- Source file: `data/group5_pharmaco.txt`
- Group: 5
- Section: 5.2 prose, 5.3 genotype table, drug table
- Field: recommendation prose, clinical-risk cell, source column

### C. Clinical issue

TC and CC are given one simvastatin action: lower the dose or switch to pravastatin or rosuvastatin. The CC cell adds a 20 mg rosuvastatin maximum. Atorvastatin dose reduction is cited to CPIC and FDA.

### D. Evidence reviewed

- CPIC statins, `https://www.clinpgx.org/guideline/PA166264281`.
  - Simvastatin decreased function, Strong: prescribe an alternative statin; if simvastatin is warranted, limit the dose to <20 mg/day.
  - Simvastatin poor function, Strong: prescribe an alternative statin. The printed row does not add the <20 mg clause.
  - Atorvastatin decreased function, Moderate: start at ≤40 mg.
  - Atorvastatin poor function, Moderate: start at ≤20 mg; if more than 20 mg is needed, consider rosuvastatin or combination therapy.
- FDA table, 23 November 2026 snapshot.
  - Section 2, simvastatin, 521 TC or 521 CC: higher concentrations and higher myopathy risk; risk is higher on 80 mg than on lower doses.
  - Section 3, atorvastatin, 521 CC: may result in higher systemic concentrations. No dose cut.
  - Section 3, rosuvastatin, 521 CC: higher systemic concentrations. No 20 mg cap in that row.
- ClinPGx annotation of DPWG, simvastatin PA166182844: 521 TC, avoid more than 40 mg if no alternative; 521 CC, choose an alternative. KNMP PDF not opened.
- HCSC and Swissmedic for “maximum 20 mg rosuvastatin”: product information not extracted.
- ACMG column `Pathogenic / Risk factor` on the CC row: no ACMG classification retrieved.

### E. Evidence comparison

- Higher simvastatin exposure and myopathy concern for 521 TC and CC: supported by FDA section 2.
- One action for TC and CC of “lower simvastatin or switch to pravastatin/rosuvastatin”: partially supported as a loose paraphrase of “consider an alternative.” CPIC names an alternative statin and, for decreased function, a <20 mg/day simvastatin limit. It does not, in the rows retrieved, name pravastatin as the required switch.
- Atorvastatin “reduce the dose” cited to FDA: unsupported. FDA section 3 is pharmacokinetic only. CPIC does support phenotype-specific atorvastatin starting-dose limits, which the local row does not state.
- Rosuvastatin maximum 20 mg cited to HCSC and Swissmedic: source access blocked.
- `Pathogenic` under an ACMG header: unsupported in this pass.

### F. Clinical determination

`CONFLICTING EVIDENCE — SPECIALIST DECISION REQUIRED`

### G. Exact approved sentence

`NO CLINICAL SENTENCE APPROVED.`

### H. Rationale

FDA section 2, CPIC phenotype-specific statin limits, and the DPWG annotation do not yield one sentence. The FDA attribution on the atorvastatin dose row is not supported. The rosuvastatin cap was not confirmed from the cited regulators.

### I. Implementation impact

No implementation now. `src/interpreter.py` repeats “lower the dose or switch to rosuvastatin/pravastatin” for SLCO1B1 CT and CC. That alert is the same disputed action and must not be edited until a specialist approves wording. The ACMG cell is the shared-column problem from Question 2.

### J. Confidence / limitation

CPIC Figure 1 of PMID 35152405 was not re-read, so the named alternative statins inside that figure are not copied here. ABCG2 is not added.

### Dependency

`DEPENDENCY FOUND`

Section 5.2, the CC genotype cell, the drug table, and the interpreter alert all carry the switch wording. Pravastatin, pitavastatin, and fluvastatin “less dependent” rows were not separately approved.

---

## Question 11

### A. Original disputed statement

Section 4.2: `AC / CC (Медленный метаболизатор)`

Section 4.3 table: `AC | Промежуточный метаболизатор`

### B. Location

- Source file: `data/group5_pharmaco.txt`
- Group: 5
- Section: 4.2 bullets and 4.3 genotype table, CYP1A2 rs762551
- Field: phenotype label

### C. Clinical issue

The bullet calls AC a slow metabolizer. The table calls AC an intermediate metabolizer. The matcher uses the table.

### D. Evidence reviewed

- CPIC gene table, 23 November 2026: CYP1A2 is absent.
- No retrieved guideline, regulator table, or PharmVar record assigns a phenotype to rs762551 AC.
- PharmVar API: HTTP 401.
- `docs/CYP1A2_RS762551_PHENOTYPE_REVIEW.md` already records that the phenotype must not be edited until a source is identified.

### E. Evidence comparison

- Either label as an authoritative phenotype: insufficient evidence.
- The internal contradiction: present, and unresolved.

### F. Clinical determination

`INSUFFICIENT EVIDENCE — DO NOT CLAIM`

### G. Exact approved sentence

`NO CLINICAL SENTENCE APPROVED.`

### H. Rationale

Choosing intermediate or slow would invent a phenotype. The contradiction stays unresolved.

### I. Implementation impact

No implementation now. The matcher will keep displaying the table phenotype. That behavior is not a clinical endorsement of “intermediate.” No parser change.

### J. Confidence / limitation

A future PharmVar or society source could assign the genotype. It was not available in this pass.

### Dependency

`DEPENDENCY FOUND`

The table and the bullet disagree, and the matcher follows the table. No second gene file repeats the AC label.

---

## Question 12

### A. Original disputed statement

Genotype rows:

`C/C | ... Для пациентов неафриканского происхождения считать дозу опубликованным фармакогенетическим алгоритмом, включая VKORC1-1639G>A и CYP2C9*2 и *3. Сила этой рекомендации CPIC: Strong`

`C/T | ... алгоритм, а не фиксированный процент только по VKORC1.`

`T/T | ... Считать дозу алгоритмом. Если A/A сочетается с CYP2C9 poor metabolism, можно рассмотреть другой пероральный антикоагулянт. Сила: Strong`

Ancestry bullet, section 1.4:

`Для африканского происхождения без CYP2C9*5, *6, *8 и *11 CPIC рекомендует клинический подбор дозы без генотипа. Если эти аллели известны, после алгоритма дозу снижают на 15–30% на вариантную аллель CYP2C9. Это рекомендация по CYP2C9, не отдельный процент по VKORC1. Сила: Moderate.`

### B. Location

- Source file: `data/group9_VKORC1.txt`
- Group: 9, VKORC1
- Section: 1.2 genotype table and 1.4 recommendations
- Field: recommendation cells and the ancestry bullet

### C. Clinical issue

Whether C/C, C/T, and T/T should stay descriptive algorithm rows, and whether the ancestry bullet fully states the CPIC 2017 recommendation it cites.

### D. Evidence reviewed

- CPIC warfarin guideline, 2017 PDF `https://files.cpicpgx.org/data/guideline/publication/warfarin/2017/warfarin.pdf`, also ClinPGx `https://www.clinpgx.org/guideline/PA166251465`.
  - Non-African ancestry: calculate the dose with a published pharmacogenetic algorithm that includes VKORC1 c.-1639G>A and CYP2C9*2 and *3. Strength: Strong.
  - If CYP2C9*5, *6, *8, or *11 is detected in a person who does not identify as African: decrease 15–30% per variant allele, or consider an alternative; larger reductions if homozygous, 20–40%. Strength on that non-African clause in the PDF: Optional.
  - African ancestry: if *5, *6, *8, and *11 were not tested, dose clinically without pharmacogenetic dosing. If those genotypes are known, calculate with the algorithm, then decrease 15–30% if the person carries one of those alleles, and 20–40% if the person carries two.
  - rs12777823 in African Americans: decrease 10–25% for an A carrier, with a further 10–25% for two A alleles. The local ancestry bullet does not state this.
  - “Dose clinically” means without genetic information. The data are described as deriving primarily from African Americans, mainly of West African origin.
- FDA table, section 1, warfarin VKORC1 -1639G>A: alters dosage requirements; select the initial dosage using clinical and genetic factors; monitor INR. No fixed VKORC1 percentage.
- The CPIC recommendation API returned no dose rows for this guideline. The PDF is the text that was used. That empty API result is not a withdrawal.

### E. Evidence comparison

- C/C, C/T, and T/T as algorithm inputs rather than fixed percentages: supported.
- Non-African algorithm recommendation at Strong: supported.
- Ancestry bullet, clinical dosing when *5/*6/*8/*11 are unavailable: supported.
- “15–30% per variant allele” as the whole adjustment: partially supported. The PDF also states 20–40% for two alleles.
- The local word `Moderate` on that whole bullet: not confirmed on the pages used. It is not carried into the replacement.
- rs12777823: supported by the same guideline and absent from the local bullet.
- Changing C/C, C/T, or T/T for consistency: not supported. Those rows stay.

### F. Clinical determination

`RESOLVED — SOURCE UPDATE REQUIRED`

### G. Exact approved sentence

`Строки C/C, C/T и T/T не меняются: отдельного процента только по VKORC1 нет, доза считается алгоритмом. Замена абзаца о происхождении, по CPIC 2017: у взрослых неафриканского происхождения дозу считают опубликованным фармакогенетическим алгоритмом, включающим VKORC1 c.-1639G>A и CYP2C9*2 и *3 (Strong). У людей африканского происхождения, если CYP2C9*5, *6, *8 и *11 не тестировались, дозу подбирают клинически, без фармакогенетического расчёта. Если эти генотипы известны, дозу сначала считают тем же алгоритмом, затем при носительстве одной из аллелей CYP2C9*5, *6, *8 или *11 рассчитанную дозу снижают на 15–30%, а при двух таких аллелях — на 20–40%. У афроамериканцев носительство rs12777823 A связано со снижением дозы на 10–25%; две аллели A — дополнительное снижение на 10–25%. Эти проценты не являются процентом по одному VKORC1.`

### H. Rationale

The genotype rows already match the guideline’s refusal to publish a VKORC1-only percentage. The ancestry bullet is the same guideline with the two-allele clause and rs12777823 left out. The replacement copies those CPIC statements. It does not add a new dose.

### I. Implementation impact

No implementation now. A later edit would replace the section 1.4 ancestry bullet in `data/group9_VKORC1.txt`. The C/C, C/T, and T/T cells stay. The matcher already expects those three genotypes. rs12777823 is not a new VKORC1 genotype row in this decision; it is part of the warfarin sentence. CYP4F2 is not added.

### J. Confidence / limitation

Self-identified ancestry is clinically sensitive, and the guideline limits the evidence mainly to African Americans of largely West African origin. The word Moderate was not confirmed and is omitted. The Optional 15–30% clause for non-African carriers of *5/*6/*8/*11 is in the PDF and is not copied into the local non-African bullet; it is recorded here so a later editor does not drop it by assuming the African paragraph is the only place those alleles appear.

### Dependency

`NO DIRECT DEPENDENCY FOUND` in the interpreter for a VKORC1 percentage. The algorithm sentence is local to this file.

---

## Question 13

### A. Original disputed statement

`Фторурацил и капецитабин: CPIC даёт рекомендации с действием. Нормальный метаболизатор (activity score 2) — доза с этикетки. Промежуточный (1 или 1.5) — стартовая доза минус 50% с последующим титрованием. Медленный (0.5) — избегать препарата либо, если альтернативы нет, сильно сниженная доза и ранний мониторинг. Медленный (0) — избегать препарата. Источник: страница аннотации CPIC для fluorouracil и DPYD, таблица от ноября 2018.`

### B. Location

- Source file: `data/group9_DPYD.txt`
- Group: 9, DPYD
- Section: 1.4, and the matching intermediate and poor rows in section 1.2
- Field: recommendation bullets

### C. Clinical issue

The intermediate-metabolizer action is a 50% starting-dose reduction followed by titration, attributed to the November 2018 CPIC annotation. The question is whether that percentage can be shown beside current FDA labeling.

### D. Evidence reviewed

- The local file attributes the 50% reduction, the activity-score bands, and “avoid” for score 0 to the CPIC fluorouracil annotation updated November 2018, guideline `https://www.clinpgx.org/guideline/PA166251462`. Tegafur is recorded as not actionable, which matches the CPIC pair list retrieved 23 November 2026.
- FDA table, 23 November 2026 snapshot, section 1, fluorouracil and capecitabine. The snapshot change log says those rows were updated. The retrieved section 1 description used in the prior verification of this queue: insufficient data to recommend a partial-deficiency dose for fluorouracil; no dose proven safe in complete deficiency; capecitabine, avoid complete deficiency and individualize partial deficiency. Those FDA sentences were not re-copied from a fresh label PDF in this closure pass; they remain the FDA position already recorded against this question and they were not withdrawn by the snapshot.
- The July 2026 HapB3 activity-score 0.75 note in the local file was not re-derived.
- Flucytosine appears in the FDA snapshot change log and is absent from the local file. It is not added.

### E. Evidence comparison

- Activity score 2, label dose, as a CPIC statement: supported by the annotation the file cites.
- Activity score 0, avoid the drug, as a CPIC statement: supported by the same annotation, and it agrees in direction with FDA complete-deficiency avoidance.
- A 50% starting dose for partial deficiency as a merged CPIC-plus-FDA instruction: conflicting. FDA’s recorded position is that data are insufficient to recommend a partial-deficiency dose.
- Averaging CPIC 50% with any FDA figure: unsupported.

### F. Clinical determination

`CONFLICTING EVIDENCE — SPECIALIST DECISION REQUIRED`

### G. Exact approved sentence

`NO CLINICAL SENTENCE APPROVED.`

### H. Rationale

The file can keep describing what the 2018 CPIC annotation says only if a specialist accepts that sentence as a CPIC quotation next to the FDA statement that a partial-deficiency dose is not established. This pass does not approve the 50% figure as the action to display.

### I. Implementation impact

No implementation now. Matcher behavior for `*2A/*2A` is an identifier expansion, not an approval of the 50% dose. A later text change would be section 1.2 and 1.4. Do not add flucytosine or tegafur dosing.

### J. Confidence / limitation

The current FDA label PDF was not opened line by line in this closure pass. The July 2026 HapB3 note remains unverified here. Activity-score definitions were not taken from PharmVar.

### Dependency

`DEPENDENCY FOUND`

The intermediate genotype row in section 1.2 carries the same 50% sentence as section 1.4.

---

## Question 14

### A. Original disputed statement

`Изониазид: Slow acetylators — снижение дозы на 50%; Rapid — повышение до 125% или дважды в день (CPIC 2022).`

### B. Location

- Source file: `data/group8_onco.txt`
- Group: 8
- Section: 2.3 NAT2 recommendations
- Field: isoniazid bullet. The source line cites `CPIC 2022`.

### C. Clinical issue

A 50% reduction and a rise to 125%, or twice-daily dosing, are attributed to a CPIC 2022 NAT2 isoniazid recommendation.

### D. Evidence reviewed

- CPIC pair catalog retrieved 23 November 2026: the actionable NAT2 drug is hydralazine, guideline version 19, `https://www.clinpgx.org/guideline/PA166416361`. Isoniazid is not the actionable pair in that catalog. The catalog does not prove that a 2022 isoniazid document never existed, because that document was not opened.
- Hydralazine CPIC text in the catalog: rapid and intermediate acetylators start at least at 75 mg and titrate toward 300 mg, typically 50–100% higher maintenance than poor acetylators; poor acetylators start at 40–75 mg, with caution at 200 mg/day or more; indeterminate, no recommendation. This is not copied into the isoniazid bullet.
- FDA table, section 2, isoniazid, gene “Nonspecific (NAT),” poor metabolizers: may result in higher systemic concentrations and adverse-reaction risk. No 50% or 125% figure. Section 3, hydralazine, nonspecific NAT: higher systemic concentrations.
- The cited “CPIC 2022” isoniazid document: not opened.

### E. Evidence comparison

- Attribution of 50% and 125% to CPIC 2022: source access blocked.
- Those percentages as the current CPIC actionable NAT2 pair: unsupported by the catalog that was retrieved, which points at hydralazine and different milligrams.
- Replacing the isoniazid bullet with hydralazine milligrams: not approved. That would answer a different drug.

### F. Clinical determination

`SOURCE ACCESS BLOCKED — DO NOT CLAIM`

### G. Exact approved sentence

`NO CLINICAL SENTENCE APPROVED.`

### H. Rationale

The document named as the source was not opened. The CPIC catalog that was opened does not supply this isoniazid sentence. FDA section 2 does not supply 50% or 125%. No replacement dose is written.

### I. Implementation impact

No implementation now. A later edit, after the cited document is opened, would be the one bullet in `data/group8_onco.txt`. The matcher has no NAT2 dose logic to change.

### J. Confidence / limitation

An offline or renamed 2022 CPIC isoniazid note could still exist. It was not in the retrieved actionable-pair list. Hydralazine remains a separate CPIC recommendation and conflicts with FDA section 3 if someone later wants it as a display sentence; that display is not approved here.

### Dependency

`NO DIRECT DEPENDENCY FOUND` outside section 2.3 and its source line `CPIC 2022`.

---

## Question 15

### A. Original disputed statement

`Высокий риск болезни Альцгеймера, ИБС, ARIA при антителах к амилоиду`

Physician bullet: `Антитела к амилоиду (aducanumab, donanemab, lecanemab): тестирование ApoE ε4 обязательно до начала лечения — риск ARIA (амилоид-связанные аномалии визуализации). EMA: donanemab не показан ε4/ε4.`

### B. Location

- Source file: `data/group4_lipids.txt`
- Group: 4
- Section: 1.2 APOE genotype table, E4/E4 clinical-risk cell; section 1.4 physician bullet
- Field: clinical-risk cell and recommendation bullet

### C. Clinical issue

E4/E4 is given a high risk of Alzheimer disease, coronary disease, and ARIA with amyloid antibodies, without naming the drugs in the cell. The physician bullet names three antibodies, says testing is mandatory, and cites an EMA restriction that was not extracted.

### D. Evidence reviewed

- FDA table, section 1, 23 November 2026 snapshot.
  - Donanemab-azbt, APOE ε4/ε4: higher ARIA risk. Consider the benefit of treatment and the potential risk of serious adverse events associated with ARIA when deciding to initiate treatment.
  - Lecanemab-irmb, APOE ε4/ε4: the same form of sentence.
- Aducanumab was not a row in the snapshot lines reviewed.
- EMA product information for donanemab: not extracted. The EMA index page was not this product.
- CPIC: no actionable APOE pair in the retrieved pair list.
- The local E3/E4 row also states Alzheimer and atherosclerosis risk. This decision does not extend the antibody sentence to E3/E4.

### E. Evidence comparison

- ARIA concern for ε4/ε4 with the two named FDA drugs: supported as FDA section 1 statements.
- “Testing is mandatory”: unsupported by the FDA sentences retrieved. Those sentences say consider benefit and risk when deciding to initiate.
- EMA “donanemab is not indicated for ε4/ε4”: source access blocked.
- Aducanumab in the same bullet: not confirmed in the snapshot rows used.
- A statin dose derived from APOE: not present as an approved claim and not created.

### F. Clinical determination

`RESOLVED — SOURCE UPDATE REQUIRED`

### G. Exact approved sentence

`FDA, таблица фармакогенетических ассоциаций, раздел 1, только для APOE ε4/ε4: donanemab-azbt и lecanemab-irmb — более высокий риск ARIA. При решении о начале лечения учитывают пользу препарата и риск серьёзных нежелательных явлений, связанных с ARIA. Это формулировка FDA, не рекомендация CPIC. Aducanumab, обязательность тестирования и ограничение EMA в эту фразу не входят.`

### H. Rationale

The FDA table supports a narrow initiation statement for two named drugs in ε4 homozygotes. The local cell is directionally related and omits the drugs and the decision language. Claims that were not in the retrieved FDA rows stay out of the sentence.

### I. Implementation impact

No implementation now. Showing this sentence in a lipid report is a scope decision for a specialist before it is added to patient-facing text. Source text in the E4/E4 cell and the physician bullet would be the later edit. No matcher change. Do not create a statin dose from APOE.

### J. Confidence / limitation

Alzheimer-disease and coronary-disease risk figures in the same cell were not re-reviewed against a neurology or cardiology guideline. They are not part of the approved sentence. EMA may have a donanemab restriction; it was not read.

### Dependency

`DEPENDENCY FOUND`

Section 1.4 groups E3/E4 with E4/E4 for Alzheimer and atherosclerosis lifestyle advice. The approved FDA sentence is ε4/ε4 only and must not be copied onto E3/E4.

---

## Question 16

### A. Original disputed statement

`Гормональные контрацептивы не рекомендуются (требуется индивидуальная оценка). Решение о применении должно приниматься врачом с учетом семейного тромботического анамнеза.`

The doctor’s note form:

`Выявлен вариант F2 G20210A — гормональные контрацептивы не рекомендуются (требуется индивидуальная оценка); решение о применении должно приниматься врачом с учетом семейного тромботического анамнеза.`

### B. Location

- Source file: `src/interpreter.py`, alert and doctor’s note for F2 genotypes AG and AA
- Group: interpreter, not a knowledge-base row
- Section: `build` alert list and `build_doctors_note`
- Field: hardcoded alert text

The F2 knowledge-base table in `data/group4_lipids.txt` describes thrombosis risk. The contraceptive sentence under decision here is the interpreter alert.

### C. Clinical issue

The report can tell a clinician that hormonal contraceptives are not recommended for F2 G20210A heterozygotes and homozygotes. No contraceptive or anticoagulation guideline was retrieved to support or refute that sentence.

### D. Evidence reviewed

- CPIC pair list, 23 November 2026: no F2 dosing guideline.
- No contraceptive guideline, thrombosis guideline, or product label was opened for this alert.
- The alert is already shipped in code. Shipment is not evidence.

### E. Evidence comparison

- The contraindication as a verified recommendation: insufficient evidence in this pass.
- Deleting it because the guideline was not opened: not justified. Absence of a retrieved document does not prove the warning is false.

### F. Clinical determination

`INSUFFICIENT EVIDENCE — DO NOT CLAIM`

### G. Exact approved sentence

`NO CLINICAL SENTENCE APPROVED.`

### H. Rationale

The sentence must not be described as verified. A specialist has to decide whether the shipped warning stays, because this pass did not show that it is false and did not show a guideline that authorizes it.

### I. Implementation impact

No implementation now. Any later change is interpreter alert text and the doctor’s note, plus tests that expect those strings. The knowledge-base F2 rows are a separate surface.

### J. Confidence / limitation

A society guideline on estrogen-containing contraception and prothrombin G20210A may exist and was not retrieved. Until it is read, the alert stays unverified.

### Dependency

`DEPENDENCY FOUND`

`src/interpreter.py` has a parallel F5 Leiden contraceptive alert that includes `RR=34.7`. That F5 sentence is outside Question 16 and is listed in `research/20_out_of_scope_findings.md`. It is not approved by this decision.

---

## Hidden-dependency scan

Statements checked because they repeat one of the 16 decisions:

| Location | Depends on | Result |
|---|---|---|
| `data/group7_folate.txt` interaction rows, MTHFR TT with MTRR or F2/F5 | Q-01 | `DEPENDENCY FOUND` |
| `src/interpreter.py` MTHFR C677T note | Q-01, Q-02 | `DEPENDENCY FOUND` |
| ACMG column on genes other than MTHFR TT | Q-02 | `DEPENDENCY FOUND` |
| `data/group9_HLA-B.txt` section 1.4 carbamazepine and oxcarbazepine bullets | Q-05 | `DEPENDENCY FOUND` |
| `data/group9_TPMT.txt` section 1.3 “снижение дозы” | Q-06 | `DEPENDENCY FOUND` |
| `data/group4_lipids.txt` PCSK9 55.6% in both 5.4 and 5.6 | Q-07 | `DEPENDENCY FOUND` |
| CYP2C19 genotype-risk cells and section 2.2 PPI prose | Q-08 | `DEPENDENCY FOUND` |
| `src/interpreter.py` CYP2C19 clopidogrel alert | Q-08 gene section | `DEPENDENCY FOUND` |
| CYP2D6 intermediate clinical-risk cell | Q-09 | `DEPENDENCY FOUND` |
| SLCO1B1 section 5.2, CC cell, drug table, interpreter alert | Q-10 | `DEPENDENCY FOUND` |
| CYP1A2 bullet versus table | Q-11 | `DEPENDENCY FOUND` |
| DPYD section 1.2 intermediate row and section 1.4 | Q-13 | `DEPENDENCY FOUND` |
| APOE section 1.4 E3/E4 grouped with E4/E4 | Q-15 | `DEPENDENCY FOUND` |
| F5 contraceptive alert in `src/interpreter.py` | adjacent to Q-16, not the same claim | recorded as out of scope |

`*9/*9`: no row and no approved sentence. `NO DIRECT DEPENDENCY FOUND`.

None of these dependencies was edited.

---

## Clinical decision table

| # | Question | Current claim | Evidence status | Decision | Exact sentence approved | Specialist needed | Implementation impact |
|---|---|---|---|---|---|---|---|
| 1 | MTHFR testing and methylfolate | Joint testing assesses independent risk of thrombosis, cardiovascular disease, pregnancy loss, and neural-tube defects; L-methylfolate replaces folic acid; homocysteine targets <7–8 and >10–12 µmol/L | Contradicted for the testing indication; unsupported for methylfolate and the cut-points | CONFLICTING EVIDENCE — SPECIALIST DECISION REQUIRED | NO CLINICAL SENTENCE APPROVED. | Yes | Source text, report, interpreter note, after a specialist decision |
| 2 | MTHFR TT ACMG Pathogenic | ACMG column cell `Pathogenic / Risk factor` | Unsupported as an ACMG classification | INSUFFICIENT EVIDENCE — DO NOT CLAIM | REMOVE THIS CLAIM. | Yes before any new classification; the false ACMG attribution is not replaced | MTHFR TT cell only; do not rename the whole column |
| 3 | HLA-DRB1*07:01 | One cell: lapatinib hepatotoxicity, azathioprine pancreatitis, hepatitis B vaccine | FDA section 2 supports lapatinib monitoring only | RESOLVED — NARROW | Носительство HLA-DRB1*07:01: по таблице фармакогенетических ассоциаций FDA, раздел 2, лапатиниб — более высокий риск нежелательной реакции (гепатотоксичность); функциональные пробы печени мониторуют независимо от генотипа. | No for this narrowed FDA sentence | One cell in `data/group2_immune.txt` |
| 4 | HLA-B *57:01 and *58:01 | No genotype rows; other level A pairs are declared not *15:02 | Alleles are important; CPIC and FDA wording differ for allopurinol | CONFLICTING EVIDENCE — SPECIALIST DECISION REQUIRED | NO CLINICAL SENTENCE APPROVED. | Yes | New rows only after approved sentences; do not match them to *15:02 |
| 5 | HLA-B*15:02 even without an alternative | Naive patient: do not prescribe carbamazepine even when no alternative exists, Strong | CPIC extract has alternative and no-alternative rows with empty phenotypes; FDA says avoid unless benefits outweigh risks | CONFLICTING EVIDENCE — SPECIALIST DECISION REQUIRED | NO CLINICAL SENTENCE APPROVED. | Yes | Source wording later; matcher already recognizes *15:02 |
| 6 | TPMT percentages without NUDT15 | 30–80% when NUDT15 is normal; 20–50% when both genes are intermediate | CPIC no-result row supports 30–80% only with “Based on TPMT”; 20–50% requires both genes | RESOLVED — NARROW | CPIC NUDT15=No Result sentences: 30–80% “Based on TPMT” for TPMT intermediate, with the below-standard clause; alternative drug for TPMT poor; 20–50% only if both genes are intermediate | No to quote those CPIC rows; FDA 10% stays unmerged | Source text and a report branch on whether NUDT15 was submitted |
| 7 | PCSK9 dose reduction | 55.6% greater LDL-C fall; consider dose reduction; also “no correction” | No CPIC or FDA row; paper not opened | INSUFFICIENT EVIDENCE — DO NOT CLAIM | REMOVE THIS CLAIM. | Yes before promoting either remaining sentence | Neutralize the dose bullet; do not copy SLCO1B1 rules |
| 8 | CYP2C19 PPI, escitalopram, mavacamten, *9/*9 | PM dose reduction for three PPIs cited to CPIC and FDA; escitalopram 5/10 mg; mavacamten 2.5/5 mg | CPIC, FDA, and DPWG annotation disagree; milligram citations not extracted; no *9/*9 row | CONFLICTING EVIDENCE — SPECIALIST DECISION REQUIRED | NO CLINICAL SENTENCE APPROVED. | Yes | Drug-table text later; no *9 allele is created |
| 9 | CYP2D6 tamoxifen and metoprolol | Recurrence cited to CPIC and FDA; metoprolol dose cut cited to FDA | FDA section 3 does not establish efficacy or a metoprolol dose cut; CPIC and DPWG annotation differ | CONFLICTING EVIDENCE — SPECIALIST DECISION REQUIRED | NO CLINICAL SENTENCE APPROVED. | Yes | Section 3.2 and the drug table later |
| 10 | SLCO1B1 statins | Lower simvastatin or switch to pravastatin/rosuvastatin; atorvastatin dose cut cited to FDA; rosuvastatin max 20 mg | FDA section 2 supports simvastatin myopathy concern; FDA does not support the atorvastatin dose citation; CPIC doses differ by phenotype; 20 mg cap not extracted | CONFLICTING EVIDENCE — SPECIALIST DECISION REQUIRED | NO CLINICAL SENTENCE APPROVED. | Yes | Source text and interpreter alert, after a specialist sentence |
| 11 | CYP1A2 AC | Bullet says slow; table says intermediate | No source assigns the phenotype | INSUFFICIENT EVIDENCE — DO NOT CLAIM | NO CLINICAL SENTENCE APPROVED. | Yes if a phenotype is later chosen | No edit; matcher continues to read the table |
| 12 | VKORC1 rows and ancestry | C/C, C/T, T/T use an algorithm; ancestry bullet says 15–30% per CYP2C9 allele, Moderate | Rows supported; ancestry bullet omits 20–40% and rs12777823 | RESOLVED — SOURCE UPDATE REQUIRED | Keep C/C, C/T, T/T. Replace the ancestry bullet with the CPIC 2017 algorithm, clinical dosing if *5/*6/*8/*11 are unknown, 15–30% / 20–40%, and rs12777823 10–25% | No for this quotation | Section 1.4 bullet only; genotype rows unchanged |
| 13 | DPYD partial-deficiency 50% | Intermediate activity score: start at minus 50%, then titrate | CPIC annotation says 50%; FDA partial-deficiency dose is not established in the recorded label position | CONFLICTING EVIDENCE — SPECIALIST DECISION REQUIRED | NO CLINICAL SENTENCE APPROVED. | Yes | Section 1.2 and 1.4 later; do not add flucytosine |
| 14 | NAT2 isoniazid 50% and 125% | Attributed to CPIC 2022 | Cited document not opened; retrieved CPIC actionable pair is hydralazine | SOURCE ACCESS BLOCKED — DO NOT CLAIM | NO CLINICAL SENTENCE APPROVED. | Yes after the document is opened | One bullet, only after the source is read |
| 15 | APOE ε4/ε4 and ARIA | High Alzheimer, coronary, and ARIA risk; testing mandatory; EMA donanemab restriction | FDA section 1 supports two named drugs and a consider-benefit sentence | RESOLVED — SOURCE UPDATE REQUIRED | FDA section 1 sentence for donanemab-azbt and lecanemab-irmb in ε4/ε4 only | Yes before the sentence is shown in a lipid report | E4/E4 cell and physician bullet, after scope approval |
| 16 | F2 contraceptive alert | Hormonal contraceptives are not recommended | No guideline retrieved | INSUFFICIENT EVIDENCE — DO NOT CLAIM | NO CLINICAL SENTENCE APPROVED. | Yes before deleting or keeping the shipped alert | Interpreter alert and tests, after a specialist decision |
