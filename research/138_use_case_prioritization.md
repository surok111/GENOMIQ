# 138. Use-case prioritization

Accessed 23 November 2026. Research only. Tiers describe the order in which a later, explicitly approved build could add checked outputs. They are not a statement that a laboratory will buy a feature, and they are not a claim that the feature works today. No demand statistic was available in this repository. Clinical relevance is taken from guidelines that were actually read, not from a market survey.

## Criteria

| Criterion | How it was applied |
|---|---|
| Clinical relevance | A CPIC table that was read names the drug and the phenotype. A local sentence without that table does not raise the tier |
| Laboratory demand | Not measured. CPIC’s choice to publish a recommendation is used only as evidence that the question is a recognized laboratory question. It is not a sales forecast |
| Authoritative guideline | Present when S01–S16 in document 74 was the source. Absent when the PDF or the label was not opened |
| Existing coverage | Document 135. A permitted token ranks above a missing partner |
| Assay feasibility | A star or SNP panel is a smaller addition than HLA resolution, copy number, or a diagnostic VCF stack |
| Deterministic implementability | The output is a table lookup with a refusal state. Optional cells, unread grids, and unchosen methods are not in an early tier |
| Validation burden | Tokens already compared with a table in document 57 are a smaller burden than a new allele or a new domain |
| Manual-work reduction | Only where the current file forces a person to notice a collapsed label, a missing partner, or a stale bin. Not quantified |
| Differentiation | Not scored. No competing product was reviewed |

## Tier 1. First checked outputs, after SH-01 and SH-02

These are feasible relative to the other tiers because the phenotype map was read and at least one token matches it. They are not live. Each one still needs the assay envelope and a rule that withholds the neighboring sentence.

| Order | Use case | Output that would be in scope | Held back |
|---|---|---|---|
| 1 | UC-PGX-03 | TPMT name for computable diplotypes | The dose |
| 2 | UC-PGX-13 | CYP2D6 class for computable integer diplotypes | xN, *1/*41’s local label, and every drug sentence |
| 3 | UC-PGX-01 | CYP2C19 normal, intermediate, and poor for computable tokens | Rapid versus ultrarapid until the row is split. The bleeding sentence. Any PPI dose |
| 4 | UC-PGX-07, phenotype half only | CYP2C9 class where the 2020 map and the local token agree | *2/*2 until the stale label is not used. The phenytoin action until HLA-B is a real result |
| 5 | UC-PGX-12 | DPYD class for computable patterns under published activity values | Score 2, 0.75, DPWG compounds, and the partial-deficiency dose |
| 6 | UC-PGX-18 | Five APOE isoforms | Line 59, disease text, and UC-PGX-19 |
| 7 | UC-PGX-05, positive branch only | *15:02-positive avoidance from the local quotation, with resolution stated | The rest of the table, and a settled answer to Q-05 |
| 8 | UC-PGX-21, F2 only | Descriptive carrier genotype | F5, the multiples, and the contraceptive alert |

Phenytoin’s ordered guideline action is Tier 2 even though the phenotype half is listed here. The action’s mandatory HLA-B proof is not stored.

## Tier 2. Valuable only after an additional input or text

| Use case | Why it waits | Additional requirement |
|---|---|---|
| UC-PGX-07, full table | The order was read and is useful | A real HLA-B result, and G-08 closed for *2/*2 |
| UC-PGX-08 | Strong and Moderate cells were read | Determinate phenotypes, integer copy number, and the depression dose context |
| UC-PGX-04 | The dose is the usual thiopurine question | NUDT15, and the cells that were not extracted if those cells are to be used |
| UC-PGX-02 | The algorithm is the guideline | Covariates, a recopied coefficient list or a refusal to calculate, and one chosen method |
| UC-PGX-05, remaining rows | The table is a recognized question | HLA-A and a re-opened PDF |
| UC-PGX-06 | A one-gene local row exists | The oxcarbazepine PDF |
| UC-PGX-09 | Statin guidelines are a recognized question | Phased SLCO1B1 diplotype |
| UC-PGX-11 | Fluvastatin uses two genes | G-11 closed. CYP2C9 tokens that already match can then fill only their half |
| UC-PGX-01, rapid and ultrarapid | The classes are in the guideline | A split local representation |
| UC-PGX-20 | Same phenotype as clopidogrel | Drug-by-drug evidence. It does not ride Tier 1 |

## Tier 3. Specialist or still conflicted

| Use case | Why it is not early |
|---|---|
| UC-PGX-10 | Needs ABCG2 as a new input and the unread rosuvastatin cells left unread until opened |
| UC-PGX-12, compound genotypes and the dose | Two organizations and an open FDA conflict |
| UC-PGX-14 | Q-09. The phenotype tier must not be described as this drug tier |
| UC-PGX-15 | Allele identity is the blocker. A phenotype engine cannot start |
| UC-PGX-16 and UC-PGX-17 | New allele rows and Q-04. Important drugs, and absent from the stored genotypes |
| UC-PGX-19 | Label unread and Q-15 |
| UC-PGX-21, F5 | HGVS identity |
| UC-DX-01 | Only if SH-06 is accepted. Even then SH-07 and a synthetic-file check come before any indication-specific list |

UC-DX-02 through UC-DX-10 stay behind UC-DX-01. They add HPO, family data, structural callers, or mtDNA on top of a domain that is not in scope.

## Tier 4. Research-only or outside current scope

| Item | Why |
|---|---|
| UC-PGX-22 | ACMG recommends against the use |
| Folate combination sentences | No rule was retrieved |
| GSTM1 and GSTT1 as a toxicity class | Statistical association and no validated copy-number phenotype |
| The 567 literature rows as findings | Papers not re-opened |
| UC-DX-02 through UC-DX-10 as diagnostic conclusions | Scope unmade, and the extra inputs are absent |
| Any rank, score, or language-model narrative | Documents 95 and 89 forbid that shape |
| Polygenic scores | Document 106. No method was retrieved |

## What this ordering refuses

A tier is not raised because a gene is already in the 44. HLA-B is in the 44, and UC-PGX-16 is still Tier 3. CYP2C9 is in the 44, and the warfarin dose is still Tier 2. WGS is not placed above a targeted panel. The panel that claims the required class is the feasible assay.

No production file was changed.
