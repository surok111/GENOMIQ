# 61. Disposition of the 116 unsupported phenotype records

Accessed 23 November 2026. These are the records document 57 classified as `unsupported_local_classification`. An unsupported phenotype label is not assumed to be a false biological observation.

Dispositions used here:

- `retain_as_association` — the risk, drug, or population sentence can stay as literature. It is not a phenotype rule.
- `retain_as_biological_mechanism` — an enzyme or protein effect is the claim. It is not a class to calculate.
- `requires_primary_source` — a real classification may exist. The defining table was not retrieved.
- `requires_specialist_review` — the molecular identity or the clinical meaning is not safe to relabel.
- `remove_from_phenotype_scope` — the metabolizer or activity class has no adequate basis. Association text in the same row, if any, is not deleted by that phrase.
- `reclassify_as_other_evidence` — carrier, isoform, or disease-allele information belongs outside phenotype assignment.
- `unresolved` — the local file contradicts itself, or the evidence does not support a choice.

No row is deleted from the source file.

## Count by disposition

The row tables below are the count. Totals after that listing:

| Disposition | Records |
|---|---|
| retain_as_association | 32 |
| retain_as_biological_mechanism | 4 |
| requires_primary_source | 24 |
| requires_specialist_review | 16 |
| remove_from_phenotype_scope | 12 |
| reclassify_as_other_evidence | 20 |
| unresolved | 8 |
| Total | 116 |

## Group 1, `data/group1_detox.txt`

| Locator | Original claim | Claim type | Disposition | Why |
|---|---|---|---|---|
| group1:691 SOD2 CC | Normal SOD2 activity, baseline risk | Functional class | remove_from_phenotype_scope | No retrieved activity scale. Nothing to retain as a cited association |
| group1:692 SOD2 CT | Activity up 33% (Bastaki); diabetic nephropathy risk | Association, named | retain_as_association | The citation is not a phenotype system. The paper was not re-opened, so the percent is not adopted as a threshold |
| group1:693 SOD2 TT | High activity; nephropathy and hemochromatosis cardiomyopathy | Association | retain_as_association | Same. Not a metabolizer class |
| group1:699 CAT CC | High activity, normal protection from H2O2 | Mechanism | retain_as_biological_mechanism | Enzyme role only |
| group1:700 CAT CT | Moderate decrease; alcohol-dependence risk | Association | retain_as_association | Not a formal activity bin |
| group1:701 CAT TT | Decreased activity; alcoholism and hypertension | Association | retain_as_association | Same |
| group1:707 GPX1 CC | Normal, high glutathione-peroxidase activity | Mechanism | retain_as_biological_mechanism | No scale retrieved |
| group1:708 GPX1 CT | Moderate decrease; oxidative-stress risk | Association | retain_as_association | |
| group1:709 GPX1 TT | Decreased activity; in-stent restenosis; cataract “by mouse models” | Association | retain_as_association | The mouse clause stays attached. It is not human phenotype evidence |
| group1:715 NQO1 CC | Normal, high quinone-reductase activity | Functional class | requires_primary_source | P187S biochemistry was not opened |
| group1:716 NQO1 CT | Intermediate activity; benzene hematotoxicity | Association plus activity | requires_primary_source | Same paper gap |
| group1:717 NQO1 TT | Complete absence of activity; benzene toxicity; breast-cancer survival | Association plus activity | requires_primary_source | “Complete absence” is not adopted without the primary assay |
| group1:722–724 | Duplicate of the three NQO1 rows, shorter wording | Same | requires_primary_source | Three records. Same disposition as 715–717. Do not drop the duplicate; it is a second local statement |

## Group 2, `data/group2_immune.txt`

| Locator | Original claim | Disposition |
|---|---|---|
| group2:1380 IL6 GG | High IL-6 production; Kaposi risk in HIV | retain_as_association |
| group2:1381 IL6 GC | Intermediate production | retain_as_association |
| group2:1382 IL6 CC | Low production; delayed repair; juvenile arthritis | retain_as_association |
| group2:1388 TNF GG | Baseline TNF; better etanercept response in RA | retain_as_association |
| group2:1389 TNF GA | Increased TNF; autoimmune and sepsis risk | retain_as_association |
| group2:1390 TNF AA | High TNF; inflammation, asthma, SLE, migraine | retain_as_association |
| group2:1396 CRP CC | Baseline CRP; better rosuvastatin response | retain_as_association |
| group2:1397 CRP CT | Moderately higher CRP; warfarin bleeding risk | retain_as_association |
| group2:1398 CRP TT | Higher CRP; cardiovascular risk; rosuvastatin response | retain_as_association |
| group2:1411 NLRP3 GG | Normal inflammasome | remove_from_phenotype_scope |
| group2:1412 NLRP3 GA | Increased inflammasome; better TNF-inhibitor response, and the row cites rs4612666 rather than rs35829419 | retain_as_association. The rs mismatch stays visible. It is not a phenotype |
| group2:1413 NLRP3 AA | High inflammasome; high CAPS risk | requires_specialist_review. CAPS is a disease diagnosis. Q705K is not established here as a sufficient cause |

Promoter genotypes are not metabolizer phenotypes. The association sentences can remain.

## Group 3

| Locator | Original claim | Disposition |
|---|---|---|
| group3:20 MTHFD1 AG | Intermediate activity; more methotrexate toxicity | unresolved |
| group3:21 MTHFD1 AA | Decreased activity; more methotrexate toxicity and neural-tube risk | unresolved |
| group3:898–900 | GG normal, AG intermediate, AA decreased; toxicity again | unresolved. Three records |
| group3:905–907 | Duplicate of 898–900 | unresolved. Three records |
| group3:855 VDR CC (FF) | Normal, full vitamin D receptor | retain_as_biological_mechanism |
| group3:856 VDR CT | Moderate loss of sensitivity; osteoporosis and pregnancy loss | retain_as_association |
| group3:857 VDR TT | Lower receptor sensitivity; check 25(OH)D | retain_as_association |
| group3:863 VDR BsmI CC | Normal bone density | retain_as_association |
| group3:864 VDR CT | Intermediate BMD loss; fracture risk | retain_as_association |
| group3:865 VDR TT | Lower BMD; better alendronate response | retain_as_association |
| group3:890 FUT2 CC | Secretor | requires_primary_source. Secretor status is a blood-group phenotype. The allele table for rs601338 was not retrieved |
| group3:891 FUT2 CT | Secretor, heterozygote | requires_primary_source |
| group3:892 FUT2 TT | Non-secretor; vitamin D, norovirus, B12 | requires_primary_source. The extra vitamin D sentence is an association and was not verified |

MTHFD1 is unresolved because line 27 of the same file says AA+AG are protected from methotrexate toxicity. Neither direction becomes the phenotype.

## Group 4

| Locator | Original claim | Disposition |
|---|---|---|
| group4:87 F2 GG | Normal prothrombin | reclassify_as_other_evidence. Reference genotype at rs1799963, not a phenotype |
| group4:88 F2 GA | Prothrombin up 30%; thrombosis risk 3x | reclassify_as_other_evidence. Carrier observation. The multiples are not a retrieved formal scale |
| group4:89 F2 AA | Markedly higher prothrombin; high thrombosis risk | reclassify_as_other_evidence |
| group4:146 F5 CC | Normal factor V, APC sensitive | reclassify_as_other_evidence |
| group4:147 F5 CT | APC resistance; thrombosis 7x | reclassify_as_other_evidence. The letter T is not HGVS. rs6025 has more than one variant allele |
| group4:148 F5 TT | Strong APC resistance; 40–80x | reclassify_as_other_evidence. Same identity limit |
| group4:206 LPL CC | Normal LPL activity | requires_primary_source |
| group4:207 LPL CG | Increased activity, lower triglycerides | requires_primary_source |
| group4:208 LPL GG | High activity, protective | requires_primary_source |
| group4:214 LPL D36N | Decreased activity; familial chylomicronemia | reclassify_as_other_evidence. Disease-allele claim, not a metabolizer class. Pathogenicity was not re-reviewed |
| group4:215 LPL rs268 | Changed activity; hypertriglyceridemia | reclassify_as_other_evidence |
| group4:216 LPL rare loss of function | Complete loss; recessive chylomicronemia | reclassify_as_other_evidence. “многие” is not a variant list |
| group4:273 PCSK9 GG | Normal PCSK9 | requires_primary_source |
| group4:274 PCSK9 GT | Loss of function; LDL-C down 15%; CHD down 47% | requires_primary_source. Percents stay unadopted |
| group4:275 PCSK9 TT | Complete loss; protective | requires_primary_source |
| group4:281 PCSK9 E670G | Gain of function; familial hypercholesterolemia | reclassify_as_other_evidence |
| group4:282 PCSK9 S127R, D374Y | Severe familial hypercholesterolemia | reclassify_as_other_evidence |
| group4:283 PCSK9 rare gain of function | FH3 | reclassify_as_other_evidence |

F2 and F5 contraceptive sentences in the recommendation sections are clinical text. They are not part of these 116 rows. They are not converted into phenotype rules. The EVRA row that adds MTHFR is a partner-gene claim and is in document 64.

## Group 5 and group 6

| Locator | Original claim | Disposition |
|---|---|---|
| group5:173 CYP1A2 AA | Fast metabolizer | remove_from_phenotype_scope. No CPIC map. The bullet at line 166 uses the same word |
| group5:174 CYP1A2 AC | Intermediate metabolizer | unresolved is not used, because the contradiction is with a bullet that is not one of these 116. This row’s own class is still unsupported. remove_from_phenotype_scope. Document 60 records the contradiction with line 168 |
| group5:175 CYP1A2 CC | Slow metabolizer | remove_from_phenotype_scope |
| group6:33 ACTN3 RR | Normal ACTN3; sprint profile | retain_as_association |
| group6:34 ACTN3 RX | Reduced ACTN3; mixed sport profile | retain_as_association |
| group6:35 ACTN3 XX | No ACTN3 protein; endurance profile | retain_as_biological_mechanism for the null protein. The sport sentence is an association, not a phenotype |
| group6:68 MCM6 CC | Primary hypolactasia | requires_primary_source. European −13910 reading was not opened |
| group6:69 MCM6 CT | Lactase persistence | requires_primary_source |
| group6:70 MCM6 TT | Lactase persistence | requires_primary_source |
| group6:98 COMT Val/Val | “Warrior”; fast dopamine breakdown | remove_from_phenotype_scope for the nickname. The 3–4× activity sentence was not opened as a primary paper, so it is not adopted |
| group6:99 COMT Val/Met | Mixed | remove_from_phenotype_scope |
| group6:100 COMT Met/Met | “Worrier”; slow dopamine breakdown | remove_from_phenotype_scope |
| group6:125 FTO TT | Normal appetite | retain_as_association |
| group6:126 FTO TA | BMI higher by 0.4–1.0 | retain_as_association. Figures not adopted |
| group6:127 FTO AA | Weaker satiety; obesity risk 1.7× | retain_as_association |
| group6:154 PPARG CC | Baseline receptor; population diabetes risk | retain_as_association |
| group6:155 PPARG CG | Lower affinity; greater insulin sensitivity | retain_as_association |
| group6:156 PPARG GG | Markedly greater insulin sensitivity | retain_as_association |

The three CYP1A2 removals plus the three COMT removals are six of the remove_from_phenotype_scope rows. SOD2 CC and NLRP3 GG are two more.

## Group 7

| Locator | Original claim | Disposition |
|---|---|---|
| group7:31 MTHFR CC | 100% activity | reclassify_as_other_evidence. ACMG 2013 says the two polymorphisms decrease activity and should not be used as a thrombophilia test. The percent is not an ACMG bin |
| group7:32 MTHFR CT | 60–65% activity | reclassify_as_other_evidence. Same |
| group7:33 MTHFR TT | About 30% activity; homocysteine; ACMG does not recommend routine testing | reclassify_as_other_evidence. The file already states the ACMG limit. The Pathogenic label on this polymorphism is not an ACMG class |
| group7:35 MTHFR compound | CT plus A1298C equals 40–50% and equals TT | reclassify_as_other_evidence. No retrieved formula for that equivalence |
| group7:67 MTR AA | Normal methionine-synthase activity | requires_primary_source |
| group7:68 MTR AG | Slight decrease | requires_primary_source |
| group7:69 MTR GG | Decreased activity; homocysteine if B12 is low | requires_primary_source |
| group7:93 MTRR AA | Normal affinity for MTR | requires_primary_source |
| group7:94 MTRR AG | Reduced reactivation of MTR | requires_primary_source |
| group7:95 MTRR GG | Marked loss of reactivation | requires_primary_source |
| group7:107 AHCY prose | p.Tyr328Cys causes a rare recessive deficiency | requires_specialist_review. No cysteine allele was defined. Do not rename it to p.Tyr328Asp |
| group7:150 AHCY AA Tyr/Tyr | Normal | requires_specialist_review. The letters A/G do not match c.982T>G |
| group7:151 AHCY AG Tyr/Cys | Partial decrease | requires_specialist_review |
| group7:152 AHCY GG Cys/Cys | Enzyme deficiency, disease | requires_specialist_review. Do not keep a disease phenotype on an undefined allele |
| group7:129 CBS prose | I278T without the insertion causes classical homocystinuria | requires_specialist_review |
| group7:130 CBS prose | 844ins68 is protective or neutral | requires_specialist_review. The insertion can be spliced out. That is not a protective phenotype by itself |
| group7:158 CBS wild type | Normal transsulfuration | requires_specialist_review |
| group7:159 CBS 844ins68 heterozygote | Protective | requires_specialist_review |
| group7:160 CBS 844ins68 homozygote | Protective | requires_specialist_review |

## Group 8

| Locator | Original claim | Disposition |
|---|---|---|
| group8:33 CYP1A1 *1/*1 | Normal activity | remove_from_phenotype_scope |
| group8:34 CYP1A1 *2A/*2A | Increased activity | remove_from_phenotype_scope. The legacy nomenclature page left the *2A activity cell blank (document 39) |
| group8:35 CYP1A1 *2C/*2C | Altered activity | remove_from_phenotype_scope |
| group8:36 CYP1A1 *2B/*2B | Increased activity; greatest cancer risk | remove_from_phenotype_scope. *2B also needs phase. “Смешанный” is not a haplotype |
| group8:94 NAT2 *6A/*6A | Ultra-slow | requires_specialist_review. CPIC 2025 has no ultra-slow class. *6A is not PharmVar *6 |
| group8:94 token *6A/*7B | Ultra-slow | requires_specialist_review. Same row, separate token |
| group8:94 token *7B/*7B | Ultra-slow | requires_specialist_review |
| group8:132 GSTP1 AA | Normal activity | retain_as_association for any later exposure claim; the activity word itself is not a phenotype. Disposition for the row: retain_as_association |
| group8:133 GSTP1 AG | Moderate decrease; smoking-related cancer; platinum toxicity | retain_as_association |
| group8:134 GSTP1 GG | Marked decrease; high cancer risk if smoking | retain_as_association |
| group8:289 TP53 CC | Genotype Pro/Pro, phenotype Arg/Arg, more apoptosis | requires_specialist_review |
| group8:290 TP53 CG | Heterozygote, intermediate apoptosis | requires_specialist_review |
| group8:291 TP53 GG | Genotype Arg/Arg, phenotype Pro/Pro, less apoptosis, cancer risk | requires_specialist_review |

HFE rows in the 116, `data/group3_vitamins.txt`:

| Locator | Original | Disposition |
|---|---|---|
| group3:880 H63D heterozygote | Low hemochromatosis risk | reclassify_as_other_evidence. Genotype only. No replacement risk word |
| group3:881 H63D homozygote | Moderate hemochromatosis risk | reclassify_as_other_evidence |
| group3:883 compound heterozygote | Increased hemochromatosis type 1 risk | reclassify_as_other_evidence. Phase is required even for the genotype description |
| group3:884 C282Y homozygote | Loss of HFE function; high risk; Pathogenic | reclassify_as_other_evidence. This is the principal genotype GeneReviews names. It is not a clinical diagnosis. Most homozygotes do not have clinical disease |

The C282Y heterozygote “нет риска” row is incorrect, not unsupported. It is in document 60, not in this 116.

## Disposition check

The 12 `remove_from_phenotype_scope` rows are SOD2 CC, NLRP3 GG, CYP1A2 AA, AC, and CC, COMT Val/Val, Val/Met, and Met/Met, and CYP1A1 `*1/*1`, `*2A/*2A`, `*2C/*2C`, and `*2B/*2B`.

| Disposition | How the 116 add up |
|---|---|
| retain_as_association | SOD2 2, CAT 2, GPX1 2, IL6 3, TNF 3, CRP 3, NLRP3 GA 1, VDR 5, ACTN3 RR and RX, FTO 3, PPARG 3, GSTP1 3 = 32 |
| retain_as_biological_mechanism | CAT CC, GPX1 CC, VDR FokI CC, ACTN3 XX = 4 |
| requires_primary_source | NQO1 6, FUT2 3, LPL activity 3, PCSK9 R46L 3, MCM6 3, MTR 3, MTRR 3 = 24 |
| requires_specialist_review | NLRP3 AA, AHCY 4, CBS 5, NAT2 ultra-slow 3, TP53 3 = 16 |
| remove_from_phenotype_scope | 12 |
| reclassify_as_other_evidence | F2 3, F5 3, LPL disease 3, PCSK9 disease 3, MTHFR 4, HFE 4 = 20 |
| unresolved | MTHFD1 8 |

32+4+24+16+12+20+8 = 116. Every unsupported record has one disposition.
