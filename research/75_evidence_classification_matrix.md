# 75. Evidence classification matrix

Accessed 23 November 2026. Original source ratings are kept in their own words. No universal numeric score is assigned.

Dimensions, kept apart:

- Authority: who issued the source.
- Quality: the source’s own rating, or the study design if no rating exists.
- Actionability: whether that source gives a recommendation, and at what strength.
- Applicability: whether the source’s genotype, drug, and population are the local claim.

## Guideline-backed phenotype claims

| Claims | Class | Source rating, original | Applicability | Limitation |
|---|---|---|---|---|
| PC-001–PC-041 | E. Clinical guideline | CPIC recommendation tables. Strength is Strong, Moderate, or Optional only where the table that was read says so. Phenotype bins themselves are translations, not strength grades | Direct for the named diplotype and the named phenotype word. Not direct for a dose printed beside it unless that dose was the sentence in the table | Several “computable” rows sit in cells that also contain a wrong neighbor. The matching token is direct. The cell as a whole is not |
| PC-042–PC-056 | E, partial | Same guidelines | Partial. The rule fits only if c.803, tested-site list, HLA-A, integer copy context, or warfarin covariates are actually present | The local row does not contain those inputs |
| CYP2C9 score | E | 2020 phenytoin update: AS 2 normal, 1 or 1.5 intermediate, 0 or 0.5 poor | Direct for `*1`, `*2`, `*3`, `*5` | Substrate is phenytoin for that paper’s dose table. The score translation is the one CPIC uses more widely. A warfarin dose is CG-03, not this score alone |
| CYP2D6 thresholds | E | 2019 consensus Table 3. No rapid class | Direct for integer diplotypes | `*41` value differs by version. Both versions still put `*1/*41` in normal. See document 76 |
| SLCO1B1 classes | E | 2022 Table 1. No “intermediate” | Not applicable to a 521-only genotype | Direct only after a phased diplotype |
| DPYD simple patterns inside the computable set | E | Published activity 0 or 0.5 or 1. CPIC bins | Direct for those HGVS examples under CPIC | DPWG agrees on two no-function alleles. It does not agree on every compound. Those are PC-068 and PC-069 |

## Functional evidence, not a phenotype system

| Claims | Class | System | Applicability |
|---|---|---|---|
| SOD2 “33%” with a Bastaki citation | B, named, paper not re-opened | Not known from our extract | Indirect until that paper is opened |
| NQO1 “complete absence”, NAT2 percent reductions, GSTP1 “reduced activity”, COMT “3–4 times” | B, asserted locally | Experimental system not in the local cell | Unknown. Not used as function assignment |
| ABCG2 c.421 A, 30–40% lower expression, stated in S05 | B, inside a guideline narrative | In vitro or expression data as summarized by CPIC | Direct for the rosuvastatin function labels CPIC defines. Not a local row, because ABCG2 is not stored |
| ACMG statement that the two MTHFR variants decrease enzyme activity | B, inside a guideline that then says not to use them for thrombophilia | The paper cites enzyme studies. It does not publish metabolizer bins | Direct for “activity is lower.” Not applicable to a thrombophilia action |

## Statistical and clinical associations

| Claims | Class | What is recorded | Applicability |
|---|---|---|---|
| LA-set, 567 rows | C or D, unverified | Local tables often have a p value, a case count, and a ClinPGx level. Intervals and replication were not audited | Unknown for each row until the paper is opened. A printed p value is not, by itself, causality or a dose rule |
| SX-04 | C or D | Local level 2B. The study was not opened | Unknown whether “C allele” in that study is the same strand as S17 |
| F2 “30%” and “3x”, F5 “7x” and “40–80x” | D, local figures | No confidence interval in the cell. No guideline table retrieved for those multiples | Indirect as risk color. Direct only as a carrier genotype for F2, where the alleles match S18 |
| HFE risk grades | D, overstated relative to S15 | GeneReviews is a narrative review, not a hazard ratio | The genotype is applicable. “High risk” and “no risk” are not the phenotypes S15 defines |
| GSTM1 plus GSTT1 imatinib | C | Local p values. Papers not re-opened | Unknown. Copy-number method is also missing |

## Regulatory claims

Local cells that say FDA, EMA, HCSC, or Swissmedic are class F only as a citation string. The label PDF was not inspected. Applicability is unknown. They are not treated as label quotations. Document 78 therefore does not permit them as regulatory statements.

## Expert interpretation

| Claims | Class | Approval |
|---|---|---|
| S10, the 0.75 note | G. Named author, Michelle Whirl-Carrillo, CPIC. Explicitly not yet the database | Provisional. Not approved as the current value |
| SX-14 | G, cited locally, page not opened | Unresolved |
| Documents 28–72 | G, this project’s synthesis | Research records. Not a knowledge-base approval |
| Group7 interaction sums, warrior/worrier, ultra-slow | G, no named author in the file | Unresolved local wording. No approval status is invented |

## Biological mechanism

Pathway sentences for CYP enzymes, SLCO1B1 uptake, the folate cycle, and the vitamin K cycle are class A. They explain a direction of effect. They do not select a dose. Applicability is direct as explanation and out of scope as a rule.

## Applicability flags that cut across classes

| Issue | Flag |
|---|---|
| Transcript or build not stated | Unknown. DPYD NM_000110.3 versus .4 is a known version split |
| Two-field HLA versus a genomic sequence | Partial. The guideline uses the two-field name |
| Ancestry-specific warfarin variants | Direct only in the population S04 names |
| Pediatric phenytoin dose | S03 says the HLA recommendation is not age-limited. The CYP2C9 pediatric dose is extrapolated. Partial |
| Amitriptyline table | Direct for higher depression doses. Outside scope for neuropathic-pain dosing, which S06 separates |
| 521 genotype versus `*5` or `*15` | Outside the phenotype scope of S05 |

## Permitted-use pointer

The use decision is in document 78. This matrix does not collapse authority, quality, actionability, and applicability into one grade.
