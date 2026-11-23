# 54. Complete local phenotype-record inventory

Accessed 23 November 2026. Read-only. Source of the strings is `data/group*.txt`. Parser behavior is `src/md_parser.py`: a table whose header contains drug or association is stored as pharmacogenomics; a table whose header contains genotype, phenotype, or function is stored as a genotype table. This document does not re-run that parser and does not change either file.

Scope that was opened: 12 source files, 12 parser groups (one per file), 44 gene records. Extra `## ГЕН` headers are supplement blocks (`ГЕН 1.5` in groups 1 and 2, `ГЕН 4.5` in group 7), not additional genes. Numbered `###` sections in the twelve files: 163. Unnumbered `### Таблица генотипов` blocks are included below. The historical figure 176 was not re-derived as a different set of objects.

## What is a phenotype record here

A phenotype record is a row that states a genotype, haplotype, diplotype, functional class, or phenotype. Those rows are listed with the original genotype and phenotype strings.

A second class was located and not promoted into phenotype rows: ClinPGx-style literature tables (`Drug`, `Association`, `P-value`, `Phenotype` as a study endpoint). There are 567 such data rows. They cite an association. They do not assign a GenomIQ metabolizer class. Each table is located by file and header line in the count that produced this inventory. They are `not_applicable` as phenotype calculations. Original association sentences are left in the source files.

Drug-recommendation tables that name a genotype are interpretation records. They are listed after the phenotype rows for the genes where the genotype token is also a phenotype input. They were not treated as a second phenotype assignment.

## Group 1 — `data/group1_detox.txt` — detox

| Locator | Gene | Original genotype | Original phenotype | Original function | Kind |
|---|---|---|---|---|---|
| group1:691 | SOD2 | CC | Ala/Ala | Нормальная активность SOD2 | phenotype row |
| group1:692 | SOD2 | CT | Ala/Val (гетерозигота) | Активность SOD2 повышена на 33% (Bastaki et al.) | phenotype row |
| group1:693 | SOD2 | TT | Val/Val (гомозигота) | Высокая активность SOD2 (митохондриальная защита) | phenotype row |
| group1:699 | CAT | CC | Высокая активность | Нормальная защита от H2O2 | phenotype row |
| group1:700 | CAT | CT | Гетерозигота | Умеренное снижение активности | phenotype row |
| group1:701 | CAT | TT | Сниженная активность | Дисбаланс антиоксидантной защиты | phenotype row |
| group1:707 | GPX1 | CC (Pro/Pro) | Норма | Высокая активность глутатионпероксидазы | phenotype row |
| group1:708 | GPX1 | CT (Pro/Leu) | Гетерозигота | Умеренное снижение активности | phenotype row |
| group1:709 | GPX1 | TT (Leu/Leu) | Гомозигота | Сниженная активность | phenotype row |
| group1:715 | NQO1 | CC (Pro/Pro) | Норма | Высокая активность хинон-оксидоредуктазы | phenotype row |
| group1:716 | NQO1 | CT (Pro/Ser) | Гетерозигота | Промежуточная активность | phenotype row |
| group1:717 | NQO1 | TT (Ser/Ser) | Гомозигота | Полное отсутствие активности NQO1 (клетки T/T) | phenotype row |
| group1:722 | NQO1 | CC (Pro/Pro) | Норма | Высокая активность | duplicate table |
| group1:723 | NQO1 | CT (Pro/Ser) | Гетерозигота | Промежуточная активность | duplicate table |
| group1:724 | NQO1 | TT (Ser/Ser) | Гомозигота | Отсутствие активности | duplicate table |

## Group 2 — `data/group2_immune.txt` — immune

| Locator | Gene | Original genotype | Original phenotype | Original function |
|---|---|---|---|---|
| group2:1380 | IL6 | GG | Высокая продукция IL-6 | Нормальная экспрессия |
| group2:1381 | IL6 | GC | Промежуточная продукция | Умеренная экспрессия |
| group2:1382 | IL6 | CC | Низкая продукция IL-6 | Сниженная экспрессия (-174C) |
| group2:1388 | TNF | GG | Норма | Базовая продукция TNF-α |
| group2:1389 | TNF | GA | Гетерозигота | Повышенная продукция TNF-α |
| group2:1390 | TNF | AA | Гомозигота | Высокая продукция TNF-α |
| group2:1396 | CRP | CC | Норма | Базовый уровень СРБ |
| group2:1397 | CRP | CT | Гетерозигота | Умеренно повышенный уровень СРБ |
| group2:1398 | CRP | TT | Гомозигота | Повышенный уровень СРБ |
| group2:1404 | HLA-DRB1 | *07:01 Negative | Норма | Аллель отсутствует |
| group2:1405 | HLA-DRB1 | *07:01 Positive | Носительство | Аллель присутствует |
| group2:1411 | NLRP3 | GG | Норма | Нормальная активность инфламмасомы |
| group2:1412 | NLRP3 | GA | Гетерозигота | Повышенная активность инфламмасомы |
| group2:1413 | NLRP3 | AA | Гомозигота | Высокая активность инфламмасомы |

## Group 3 — `data/group3_vitamins.txt` — vitamins

| Locator | Gene | Original genotype | Original phenotype or effect |
|---|---|---|---|
| group3:20 | MTHFD1 | AG (R/Q) | Промежуточная активность. The reference genotype is absent from this table |
| group3:21 | MTHFD1 | AA (Q/Q) | Сниженная активность фермента (~20% европейцев) |
| group3:855 | VDR | CC (FF) | Норма. Полноценный рецептор витамина D |
| group3:856 | VDR | CT (Ff) | Гетерозигота |
| group3:857 | VDR | TT (ff) | Гомозигота |
| group3:863 | VDR | CC | Норма. BsmI |
| group3:864 | VDR | CT | Гетерозигота |
| group3:865 | VDR | TT | Гомозигота |
| group3:871 | GC | rs4588 CC + rs7041 TT | Норма. Высокое сродство к витамину D |
| group3:872 | GC | rs4588 CT / rs7041 TG | Гетерозигота. Промежуточное сродство |
| group3:873 | GC | rs4588 TT + rs7041 GG | Гомозигота. Низкое сродство (Gc2 форма) |
| group3:879 | HFE | C282Y (-/-) и H63D (-/-) | Норма |
| group3:880 | HFE | H63D (+/-) | Гетерозигота |
| group3:881 | HFE | H63D (+/+) | Гомозигота |
| group3:882 | HFE | C282Y (+/-) | Гетерозигота. Risk cell: Нет риска (при отсутствии второй мутации) |
| group3:883 | HFE | C282Y (+/-) + H63D (+/-) | Компаунд-гетерозигота |
| group3:884 | HFE | C282Y (+/+) | Гомозигота. Потеря функции HFE |
| group3:890 | FUT2 | CC (Se/Se) | Секретор |
| group3:891 | FUT2 | CT (Se/se) | Секретор |
| group3:892 | FUT2 | TT (se/se) | Несекретор |
| group3:898 | MTHFD1 | GG (R/R) | Норма |
| group3:899 | MTHFD1 | AG (R/Q) | Гетерозигота |
| group3:900 | MTHFD1 | AA (Q/Q) | Гомозигота |
| group3:905 | MTHFD1 | GG (R/R) | Норма. Duplicate of the previous table |
| group3:906 | MTHFD1 | AG (R/Q) | Гетерозигота |
| group3:907 | MTHFD1 | AA (Q/Q) | Гомозигота |

MTHFD1 pharmacogenomics row group3:27 says rs2236225 AA+AG are protection from methotrexate liver toxicity. The genotype rows say increased toxicity. Both strings are local. No external rule was found that chooses either one.

## Group 4 — `data/group4_lipids.txt` — lipids

Header of the APOE table: `Изоформа | Генотип rs429358 / rs7412`.

| Locator | Gene | Original class | Original genotype |
|---|---|---|---|
| group4:32 | APOE | E2/E2 | T/T + T/T |
| group4:33 | APOE | E2/E3 | T/T + T/C |
| group4:34 | APOE | E3/E3 | T/T + C/C |
| group4:35 | APOE | E3/E4 | T/C + C/C |
| group4:36 | APOE | E4/E4 | C/C + C/C |
| group4:87 | F2 | GG (дикий) | G/G |
| group4:88 | F2 | GA (гетерозигота) | G/A |
| group4:89 | F2 | AA (гомозигота) | A/A |
| group4:146 | F5 | CC (дикий) | C/C |
| group4:147 | F5 | CT (гетерозигота) | C/T |
| group4:148 | F5 | TT (гомозигота) | T/T |
| group4:206 | LPL | CC (S/S) | C/C |
| group4:207 | LPL | CG (S/X) | C/G |
| group4:208 | LPL | GG (X/X) | G/G |
| group4:214 | LPL | D36N | rs1801177 |
| group4:215 | LPL | rs268 | rs268 |
| group4:216 | LPL | Rare LOF | много |
| group4:273 | PCSK9 | GG (R/R) | G/G |
| group4:274 | PCSK9 | GT (R/L) | G/T |
| group4:275 | PCSK9 | TT (L/L) | T/T |
| group4:281 | PCSK9 | E670G | rs505151 |
| group4:282 | PCSK9 | S127R, D374Y | редкие |
| group4:283 | PCSK9 | Rare GOF | много |

Recommendation sentence group4:59: `носители E2 (C-аллель rs7412)`. That sentence is a separate record. ε2 is not the C allele of rs7412.

No E2/E4 row exists.

## Group 5 — `data/group5_pharmaco.txt` — pharmacogenetics

Prose assignments, kept separate from the tables:

| Locator | Gene | Original text |
|---|---|---|
| group5:24 | CYP2C9 | *1/*1 (Extensive Metabolizer): Нормальная скорость расщепления |
| group5:25 | CYP2C9 | *1/*2, *1/*3 (Intermediate Metabolizer). *1/*5 is not in this bullet |
| group5:26 | CYP2C9 | *2/*2, *2/*3, *3/*3 (Poor Metabolizer) |
| group5:68 | CYP2C19 | Медленные метаболисты (*2, *3) |
| group5:69 | CYP2C19 | Ультрабыстрые метаболисты (*17): Риск кровотечений |
| group5:166 | CYP1A2 | AA (Быстрый метаболизатор) |
| group5:167 | CYP1A2 | AC / CC (Медленный метаболизатор). The table later calls AC intermediate |
| group5:204 | SLCO1B1 | TT (Норма) |
| group5:205 | SLCO1B1 | TC / CC (Сниженный захват) |

Table rows:

| Locator | Gene | Original genotype | Original phenotype | Original function |
|---|---|---|---|---|
| group5:32 | CYP2C9 | *1/*1 | Normal Metabolizer (NM) | Обе аллели нормальные |
| group5:33 | CYP2C9 | *1/*2, *1/*3, *1/*5 | Intermediate Metabolizer (IM) | Одна нормальная + одна сниженная |
| group5:34 | CYP2C9 | *2/*2, *2/*3, *3/*3 | Poor Metabolizer (PM) | Две сниженные / отсутствие функции |
| group5:77 | CYP2C19 | *1/*1 | Normal Metabolizer (NM) | Обе аллели нормальные |
| group5:78 | CYP2C19 | *1/*2, *1/*3, *2/*17 | Intermediate Metabolizer (IM) | Одна нормальная + одна сниженная |
| group5:79 | CYP2C19 | *2/*2, *2/*3, *3/*3 | Poor Metabolizer (PM) | Две аллели без функции |
| group5:80 | CYP2C19 | *1/*17, *17/*17 | Rapid / Ultra-rapid Metabolizer (RM/UM) | Повышенная функция. Risk cell includes риск кровотечений на клопидогреле |
| group5:119 | CYP2D6 | *1/*1, *1/*2, *2/*2 | Normal Metabolizer (NM) | Две нормальные аллели |
| group5:120 | CYP2D6 | *1/*4, *1/*5, *2/*4, *1/*41 | Intermediate Metabolizer (IM) | Одна нормальная + одна сниженная |
| group5:121 | CYP2D6 | *4/*4, *4/*5, *5/*5, *3/*4 | Poor Metabolizer (PM) | Две аллели без функции |
| group5:122 | CYP2D6 | *1/*1xN, *1/*2xN | Ultra-rapid Metabolizer (UM) | Дупликация гена |
| group5:173 | CYP1A2 | AA | Быстрый метаболизатор | Высокая активность CYP1A2 |
| group5:174 | CYP1A2 | AC | Промежуточный метаболизатор | Средняя активность |
| group5:175 | CYP1A2 | CC | Медленный метаболизатор | Сниженная активность |
| group5:212 | SLCO1B1 | TT (521 TT) | Normal function | Нормальный захват статинов печенью |
| group5:213 | SLCO1B1 | TC (521 TC) | Intermediate function | Сниженный захват |
| group5:214 | SLCO1B1 | CC (521 CC) | Poor function | Резко сниженный захват |

Recommendation rows group5:220 and group5:221 equate `*5/*5, *15/*15, *5/*15` with `521 CC`, and `*1/*5, *1/*15` with `521 TC`.

## Group 6 — `data/group6_nutrigen.txt`

| Locator | Gene | Original genotype | Original class |
|---|---|---|---|
| group6:33 | ACTN3 | RR | Нормальный синтез ACTN3 |
| group6:34 | ACTN3 | RX | Сниженный синтез ACTN3 |
| group6:35 | ACTN3 | XX | Полное отсутствие белка ACTN3 |
| group6:68 | MCM6 | CC | Первичная гиполактазия |
| group6:69 | MCM6 | CT | Персистенция лактазы |
| group6:70 | MCM6 | TT | Персистенция лактазы |
| group6:98 | COMT | Val/Val | "Воин" (Warrior) |
| group6:99 | COMT | Val/Met | Смешанный |
| group6:100 | COMT | Met/Met | "Мыслитель" (Worrier) |
| group6:125 | FTO | TT | Нормальная регуляция аппетита |
| group6:126 | FTO | TA | Умеренное нарушение чувства насыщения |
| group6:127 | FTO | AA | Сниженный контроль аппетита |
| group6:154 | PPARG | CC | Базовая, высокая активность рецептора |
| group6:155 | PPARG | CG | Сниженная аффинность рецептора |
| group6:156 | PPARG | GG | Значительное улучшение чувствительности к инсулину |

## Group 7 — `data/group7_folate.txt`

| Locator | Gene | Original genotype | Original effect |
|---|---|---|---|
| group7:31 | MTHFR | CC | Нормальная активность фермента (100%) |
| group7:32 | MTHFR | CT | Снижение активности фермента примерно до 60-65% от нормы |
| group7:33 | MTHFR | TT | Выраженное снижение активности (термолабильный вариант, ~30% активности) |
| group7:35 | MTHFR | prose | Сочетанная гетерозиготность (C677T CT + A1298C AC) снижает активность до 40-50% |
| group7:67 | MTR | AA | Нормальная активность метионин-синтазы |
| group7:68 | MTR | AG | Незначительное снижение ферментативной активности |
| group7:69 | MTR | GG | Снижение активности фермента |
| group7:93 | MTRR | AA | Нормальное сродство к MTR |
| group7:94 | MTRR | AG | Сниженная способность реактивировать MTR |
| group7:95 | MTRR | GG | Значительное снижение эффективности восстановления MTR |
| group7:107 | AHCY | prose | p.Tyr328Cys (и другие редкие миссенс-мутации) |
| group7:150 | AHCY | AA (Tyr/Tyr) | Норма |
| group7:151 | AHCY | AG (Tyr/Cys) | Гетерозигота. Частичное снижение активности |
| group7:152 | AHCY | GG (Cys/Cys) | Гомозигота. Дефицит фермента |
| group7:129 | CBS | prose | I278T без инсерции described as classical homocystinuria |
| group7:130 | CBS | prose | 844ins68 described as protective or neutral |
| group7:158 | CBS | Wild-type / Wild-type | Норма |
| group7:159 | CBS | 844ins68 (+/-) | Гетерозигота. Протективный / нейтральный |
| group7:160 | CBS | 844ins68 (+/+) | Гомозигота. Протективный / нейтральный |

## Group 8 — `data/group8_onco.txt`

| Locator | Gene | Original genotype | Original phenotype or effect |
|---|---|---|---|
| group8:33 | CYP1A1 | *1/*1 (дикий) | Нормальная активность |
| group8:34 | CYP1A1 | *2A/*2A (MspI) | Повышенная активность фермента |
| group8:35 | CYP1A1 | *2C/*2C (Ile462Val) | Изменённая активность |
| group8:36 | CYP1A1 | *2B/*2B (MspI + Ile462Val) | Повышенная активность |
| group8:91 | NAT2 | *1/*1, *4/*4 | Rapid acetylator. Function cell: Нормальная скорость ацетилирования |
| group8:92 | NAT2 | *4/*5, *4/*6 | Intermediate acetylator |
| group8:93 | NAT2 | *5/*5, *6/*6, *5/*6 | Slow acetylator |
| group8:94 | NAT2 | *6A/*6A, *6A/*7B, *7B/*7B | Ultra-slow acetylator |
| group8:132 | GSTP1 | AA (Ile/Ile) | Нормальная активность фермента |
| group8:133 | GSTP1 | AG (Ile/Val) | Умеренное снижение активности |
| group8:134 | GSTP1 | GG (Val/Val) | Выраженное снижение активности |
| group8:185 | GSTM1 | non-null / non-null | Нормальная детоксикация |
| group8:186 | GSTM1 | non-null / null | Гетерозиготная делеция |
| group8:187 | GSTM1 | null / null | Полная делеция гена |
| group8:236 | GSTT1 | non-null / non-null | Нормальная детоксикация |
| group8:237 | GSTT1 | non-null / null | Гетерозиготная делеция |
| group8:238 | GSTT1 | null / null | Полная делеция гена |
| group8:289 | TP53 | CC (Pro/Pro) | Phenotype cell: Arg/Arg (по белку) |
| group8:290 | TP53 | CG (Pro/Arg) | Гетерозигота |
| group8:291 | TP53 | GG (Arg/Arg) | Phenotype cell: Pro/Pro (по белку) |
| group8:297 | TP53 | R175H | Li-Fraumeni |
| group8:298 | TP53 | R248Q | Li-Fraumeni |
| group8:299 | TP53 | R273H | Li-Fraumeni |
| group8:300 | TP53 | R282W | Li-Fraumeni |

NAT2 key-SNP cell group8:85 lists c.191G>A, c.341T>C, c.590G>A, c.857G>A. c.803 is not in that list.

## Group 9

| Locator | Gene | Original genotype | Original phenotype |
|---|---|---|---|
| group9_DPYD:32 | DPYD | Две аллели с нормальной функцией. Examples c.[=];[=], *9A het, *5 het. Activity score 2 | DPYD Normal Metabolizer |
| group9_DPYD:33 | DPYD | One normal plus one no-function or decreased, or two decreased. Examples *2A het, *13 het, c.2846A>T het, HapB3 het, and homozygotes of the decreased variants. Activity score 1 or 1.5 | DPYD Intermediate Metabolizer |
| group9_DPYD:34 | DPYD | Two no-function, or one no-function plus one decreased. Examples *2A hom, *13 hom, *2A with c.2846A>T, *2A with HapB3. Activity score 0 or 0.5 | DPYD Poor Metabolizer |
| group9_DPYD:86 | DPYD | note, not a genotype | July 2026: c.1129-5923C>G allele value 0.75 is not yet in the database. The genotype table still uses the published bins |
| group9_HLA-B:30 | HLA-B | HLA-B*15:02 negative и HLA-A*31:01 negative | Носительство *15:02 не обнаружено |
| group9_HLA-B:31 | HLA-B | *15:02 | Носитель хотя бы одной копии *15:02 |
| group9_HLA-B:32 | HLA-B | HLA-B*15:02 negative и HLA-A*31:01 positive | *15:02 нет, есть *31:01 |
| group9_HLA-B:33 | HLA-B | HLA-B*15:02 positive after more than 3 months without a skin reaction | Носитель *15:02 с предшествующей переносимостью |
| group9_TPMT:30 | TPMT | *1/*1 | Normal Metabolizer |
| group9_TPMT:31 | TPMT | *1/*2, *1/*3A, *1/*3B, *1/*3C | Intermediate Metabolizer |
| group9_TPMT:32 | TPMT | *2/*2, *2/*3A, *3A/*3A, *3A/*3C, *3C/*3C | Poor Metabolizer |
| group9_TPMT:33 | TPMT | Possible Intermediate Metabolizer. Отдельные диплотипы на этой странице не перечислены | Possible Intermediate Metabolizer |
| group9_TPMT:27 | TPMT | prose | Says a May 2026 CPIC clarification moved no-function plus decreased from Possible IM to IM. That clarification was not re-retrieved in tasks 49–54 |
| group9_VKORC1:30 | VKORC1 | C/C | rs9923231 reference/reference. Algorithm Gage/IWPC |
| group9_VKORC1:31 | VKORC1 | C/T | rs9923231 reference/variant |
| group9_VKORC1:32 | VKORC1 | T/T | rs9923231 variant/variant. Increased sensitivity is named as the guideline wording for -1639 A/A |

TPMT line 27 also says the dosing text is the azathioprine table for NUDT15 normal metabolizer. The condition is written. NUDT15 is not a local gene record.

## Count of phenotype-class rows

153 genotype-class rows are listed above, including duplicate NQO1 and MTHFD1 tables, variant-effect rows for LPL, PCSK9, and TP53, and the four HLA-B rows. Multi-diplotype cells are one row here and are split in documents 56 and 57. Prose bullets that repeat or contradict a table are additional records and are in the same lists.
