# 84. Dependency conflict register

Accessed 23 November 2026. Research only. A conflict is registered when a downstream conclusion depends on incompatible assumptions, an unresolved allele, a phenotype that cannot be computed, a missing gene, two local statements, or a laboratory capability the knowledge base does not establish.

Nothing in this register is resolved. Document 13 already holds the source-wording conflicts. Document 12 holds sixteen unresolved clinical decisions, Q-01 through Q-16. This file records the dependency consequence. It does not pick a winner, and it does not rewrite a phenotype.

Thirty-two entries. DF-29 is one entry that bundles eleven document-13 wording rows so they are not re-adjudicated here.

Status of every entry: unresolved.

## Incompatible assumptions

| ID | Conflict | What depends on it | Why it stays open | Blocked conclusion |
|---|---|---|---|---|
| DF-01 | CPIC assigns an activity score and a phenotype to two decreased-function DPYD alleles and to one no-function plus one decreased allele. The DPWG table that was opened does not score those genotypes and calls for phenotyping. | PH-06 and any fluoropyrimidine action tied to those diplotypes | Different organizations. Document 50. | A single phenotype for those compounds. Two no-function alleles, score 0, are outside this conflict. |
| DF-02 | Published DPYD activity for c.1129-5923C>G is 0.5 in the 26 October 2026 workbook. A 9 July 2026 author note says 0.75 will be assigned when a guideline is published. | FN-06, activity scores that include HapB3, and any future bin that would have to hold 1.75 | The guideline with 0.75 was not published on 23 November 2026. The current bins do not list 1.75. | Use of 0.75. A heterozygote remains score 1.5 under the published value. |
| DF-03 | CPIC 2017 warfarin dosing is the Gage or IWPC algorithm with clinical covariates. DPWG, as reprinted in Medical Genetics Summaries, uses percents, including 60% for VKORC1 -1639 AA. | MG-02 and MG-14 | The methods were deliberately not merged in documents 50 and 64. | One warfarin number and one VKORC1 phenotype. |
| DF-04 | CYP2D6\*41 is 0.5 in the 2019 worked example and 0.25 in the October 2026 workbook. | FN-03. \*1/\*41 is normal under both. \*41/\*41 is intermediate under both. | The value itself was not reduced to one number. Other diplotypes near a threshold were not fully enumerated. | A single \*41 activity value. The local intermediate label for \*1/\*41 matches neither value. |
| DF-17 | The group 7 introduction and the MTHFR recommendation text treat genotype as a reason to change folic-acid advice and as a thrombophilia risk. ACMG 2013, PMID 23288205, recommends against that testing use and leaves standard folic acid unchanged. | CTX-09 and any report sentence that follows the local introduction | Q-01. A later ACMG document was not retrieved. | The local testing and methylfolate sentences as an active rule. |

## Phenotype depends on an unresolved allele definition

| ID | Conflict | What depends on it | Why it stays open | Blocked conclusion |
|---|---|---|---|---|
| DF-12 | Local NAT2 \*6A and \*7B, and the words "normal speed," are not the 2025 cores and classes. c.803 is absent from the local SNP list. | PH-05 for those tokens | Document 36 found a PharmVar placement and did not authorize a rename. | A current-core phenotype from the legacy name alone. |
| DF-13 | TP53 genotype and phenotype cells swap Pro and Arg. A third sentence pairs them the other way. | Any TP53 protein claim | rs1042522 protein HGVS was not available to break the tie. | Both protein labels. The raw genotype string can remain only if it is not given a residue. |
| DF-16 | Group 4 line 59 treats rs7412 C as ε2. ε2 is rs7412 T with rs429358 T on NM_000041.4. | Statin and other sentences that inherit "ε2" from that line | The isoform rows themselves match the two-site rule. The sentence does not. | Any isoform conclusion drawn from line 59. |
| DF-26 | GC isoform names depend on strand and on a codon numbering that was not collapsed. | AD-09 | Document 41. | An isoform phenotype. The letters are not a function class in any case. |
| DF-27 | AHCY Y328C has no retrieved cysteine definition. p.Tyr328Asp is a different variant. | Any deficiency label on that token | Document 41. | A disease or activity phenotype for Y328C. |
| DF-28 | A May 2026 sentence in the TPMT file is said to move one function boundary. | TPMT possible-intermediate versus intermediate | The sentence was not re-retrieved. It is SX-14. | Use of that boundary. The 2025 table that was read remains the phenotype source. |

## Recommendation depends on a phenotype that is not reliably computable

| ID | Conflict | What depends on it | Why it stays open | Blocked conclusion |
|---|---|---|---|---|
| DF-09 | Local SLCO1B1 TT, TC, and CC are labeled normal, intermediate, and poor function, and are equated with star diplotypes. | Every statin action that consumes those labels | 521C does not separate \*5 from \*15. Intermediate is not a 2022 class. | A function-based statin recommendation from the 521 row. |
| DF-10 | CYP2C19 \*1/\*17 and \*17/\*17 share one rapid/ultrarapid label. | Any drug row that needs one of those classes, including the amitriptyline joint cell | CPIC separates rapid and ultrarapid. | Selection of one class from the combined cell. |
| DF-11 | CYP2D6 \*1/\*1xN and \*1/\*2xN are labeled ultrarapid. | Any ultrarapid recommendation, including amitriptyline | xN is not an integer. A duplicated no-function allele would not be ultrarapid. | An ultrarapid phenotype for those tokens. |
| DF-15 | CYP1A2 AC is called slow in one local section and intermediate in another. | Any CYP1A2 metabolizer action | No CPIC phenotype table was retrieved. The allele file was HTTP 404. | Both metabolizer words. |
| DF-18 | HFE C282Y heterozygote is locally "no risk" in the absence of a second mutation. | A clinical iron class | GeneReviews, as read for document 60, does not support that sentence. Iron studies are required for a clinical class. | The risk sentence. The genotype can remain. |
| DF-23 | The folate interaction table states synergy and a critical thrombosis risk for genotype combinations. | A joint clinical conclusion | No formula was retrieved. ACMG 2013 advises against the MTHFR thrombophilia use. | The combination sentences as interpretations. |
| DF-30 | The interpreter emits a contraceptive warning for F2. | A clinical action from F2 | No guideline for that sentence was retrieved. Q-16. | The alert as a rule. |
| DF-31 | Genotype tables use an ACMG column for common polymorphisms, including MTHFR TT as Pathogenic. | Any pathogenicity-based conclusion | The column is a local label. Q-02. | Reading the cell as an ACMG/AMP classification. |

## Joint rule depends on a missing gene or a missing required input

| ID | Conflict | What depends on it | Why it stays open | Blocked conclusion |
|---|---|---|---|---|
| DF-05 | Local TPMT dose bands are conditioned on NUDT15 normal. NUDT15 is not a gene record. | MG-01 | Q-06. The full grid was not extracted. | The dose. The TPMT phenotype is not part of this block when TPMT itself is determinate. |
| DF-06 | Carbamazepine rows that need HLA-A\*31:01 have no HLA-A result. | MG-03 except the \*15:02-positive branch | HLA-A is text inside the HLA-B file. | Both-negative and \*31:01-positive rows. |
| DF-07 | The rosuvastatin ABCG2 recommendation needs rs2231142. ABCG2 is not a record. | MG-07, ABCG2 half | Document 69. | That half. A valid SLCO1B1 phenotype is separate. |
| DF-08 | The warfarin algorithm needs covariates, and the optional variants CYP4F2 and rs12777823 when a future implementation claims to use them. | MG-02 | Coefficients and covariates are not stored. Q-12 leaves the ancestry paragraph unverified and does not dispute the algorithm statement. | The dose. Absence of an optional variant is not reference. |
| DF-24 | A phenytoin CYP2C9 dose adjustment is reached only after HLA-B\*15:02 is negative or the history exception applies. | MG-04 | An absent HLA-B test is not that negative. | Any clearance described as HLA-negative. The CYP2C9 phenotype as such can remain. |

## Local statement against local statement

| ID | Conflict | What depends on it | Why it stays open | Blocked conclusion |
|---|---|---|---|---|
| DF-14 | MTHFD1 A-carrying genotypes are described as both increased methotrexate toxicity and protection from toxicity. | A direction of effect | Both wordings are in `data/group3_vitamins.txt`. The primary paper was not chosen. | Either direction as a phenotype. |
| DF-25 | One PCSK9 bullet suggests a statin dose reduction. Another says no correction. | A PCSK9 dosing action | Neither CPIC nor the FDA table, as retrieved, supplies the dose. Q-07. | Both bullets as rules. |
| DF-29 | Eleven document-13 rows remain disagreed local drug text: C-10 PPI attribution, C-11 mavacamten, C-12 escitalopram versus citalopram, C-13 tamoxifen, C-14 metoprolol, C-15 and C-16 atorvastatin and simvastatin wording, C-18 DPYD partial-deficiency dose versus FDA, C-19 NAT2 isoniazid versus the hydralazine catalog, C-20 hydralazine milligrams, C-22 ibuprofen completeness. | Any recommendation that treats the local cell as the settled label or guideline | Document 13 left each row unresolved. This audit does not reopen the wording. | Use of those cells as dependency targets. |

DF-29 is one register entry and eleven underlying wording conflicts. Adding it as eleven new clinical findings would duplicate document 13.

## Rule depends on a laboratory capability that is not established

| ID | Conflict | What depends on it | Why it stays open | Blocked conclusion |
|---|---|---|---|---|
| DF-19 | GSTM1 and GSTT1 null/null labels require a copy-number method and a control. The knowledge base stores the label. | A null call and the local double-null association | Breakpoints are not a single validated assay in the file. GSTT1's primary junction was not opened. | The null phenotype and any joint toxicity class. |
| DF-20 | A complete CYP2D6 diplotype requires deletion detection, hybrid identity, integer copy number, phase, and an allele-dropout statement. | PH-03 whenever the result might include \*5, a hybrid, or a duplication | Those capabilities are not fields on the gene record. | \*1/\*1 from an SNV-only match. Ultrarapid from xN. |
| DF-21 | An HLA-B negative is only as wide as the alleles the assay includes. | PH-08 as a negative, and every joint row that needs "negative" | Resolution and allele scope are not stored. | A biological HLA-negative. A two-field positive can still meet CI-09 when the assay states that resolution. |
| DF-22 | DPYD activity score 2 requires every site in the chosen rule to have been tested and to match reference. | A normal DPYD phenotype | The tested-site list is not a knowledge-base field. | Score 2 for an unlisted panel. Reference calls at named sites can remain site-level observations. |
| DF-32 | HLA-B\*57:01 and \*58:01 are the abacavir and allopurinol alleles in the sources retrieved for document 12. The local record matches \*15:02. | Those guidelines | Q-04. Adding the alleles would also choose CPIC versus FDA wording. | A match from \*15:02 to abacavir or allopurinol. A claim that \*57:01 or \*58:01 was tested because HLA-B was reported. |

## Open decisions that sit on these conflicts

Q-01 through Q-16 in document 12 are unresolved and specialist-mandatory. They are not a thirty-third biological conflict. They are the reason several blocked conclusions stay blocked even where one source has been read:

| Questions | Register entries they keep open |
|---|---|
| Q-01, Q-02 | DF-23, DF-31 |
| Q-03 | Pattern 14 of document 82. No separate DF, because the cell is one evidence-class mixture rather than two computable rules. |
| Q-04, Q-05 | DF-32, and the carbamazepine strength wording inside DF-06's source table |
| Q-06 | DF-05 |
| Q-07 | DF-25 |
| Q-08, Q-09 | DF-10 and DF-29 |
| Q-10 | DF-09 and DF-29 |
| Q-11 | DF-15 |
| Q-12 | DF-08, for the ancestry paragraph only |
| Q-13 | DF-01, DF-02, and the DPYD portion of DF-29 |
| Q-14 | DF-12 and the NAT2 portion of DF-29 |
| Q-15 | No isoform conflict beyond DF-16. The antibody label was not read, so no label phenotype is registered as a rule. |
| Q-16 | DF-30 |

## What was not turned into a conflict

- VKORC1 "use an algorithm, not a fixed percentage" agrees with the CPIC material that was retrieved. The conflict is DF-03, between that algorithm and the DPWG percent method, not between the local algorithm sentence and CPIC.
- CYP2C9 \*2/\*3 and \*3/\*3 match the current poor-metabolizer bin. They are not pulled into the \*2/\*2 label error.
- CYP2D6 \*1/\*4, \*1/\*5, and \*2/\*4 match the 2019 intermediate bin. They are not pulled into the \*1/\*41 error.
- A shared pathway, a shared file, or two associations in one paragraph is not entered.

No production file was changed. No conflict was closed.
