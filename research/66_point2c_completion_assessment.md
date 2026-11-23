# 66. Point 2C completion assessment

Accessed 23 November 2026. Point 2C specifies corrections and the inputs a later calculator would need. It does not apply the corrections. Point 3 is not started.

## Baseline

Documents 54 and 59 still stand: 44 genes, 12 source files, 12 parser groups, 203 phenotype-class records, 567 literature-association rows. Numbered sections in the twelve files are 163, not 176. That difference was already stated in document 59 and is repeated in document 60. The 176 figure was not adopted.

All 203 records remain inside the readiness matrix of document 57. This pass did not move a record from one readiness outcome to another. It assigned a future disposition to the 11 incorrect records and the 116 unsupported records.

## Incorrect records

All 11 were reviewed one by one in document 60, including the neighboring tokens that must not be changed with them.

| Can be specified from text already stored | Must not receive a replacement phenotype |
|---|---|
| CYP2C9 `*2/*2` to intermediate, score 1. Leave `*2/*3` and `*3/*3` poor | CYP2D6 `*1/*1xN` and `*1/*2xN`: `copy_number_unknown` |
| CYP2C19 `*1/*17` rapid and `*17/*17` ultrarapid, as two rows | SLCO1B1 521 genotypes: keep the bases, drop the function words |
| The bleeding sentence is a separate text error, not a phenotype rename | HFE C282Y heterozygote: drop «нет риска», do not write a new risk grade |
| CYP2D6 `*1/*41` to normal under both activity values | |
| APOE line 59: rs7412 C is not ε2. The five isoform rows stay | |

Additional contradictions, not part of the 11, are specified the same way: TP53 Pro/Arg cells are `ambiguous_variant`; MTHFD1 toxicity versus protection is `evidence_conflict`; CYP1A2 slow versus intermediate is removed from phenotype use without a winner.

## Unsupported records

All 116 have one disposition in document 61.

| Disposition | Records |
|---|---|
| retain_as_association | 32 |
| retain_as_biological_mechanism | 4 |
| requires_primary_source | 24 |
| requires_specialist_review | 16 |
| remove_from_phenotype_scope | 12 |
| reclassify_as_other_evidence | 20 |
| unresolved | 8 |

Associations and mechanisms are kept as literature. They are not phenotype rules. The eight unresolved rows are the MTHFD1 genotype statements.

## Consolidated readiness

| Issue | Correction type | Laboratory or external need | Future calculation |
|---|---|---|---|
| C01 `*2/*2` | Phenotype mapping | None | Possible after an approved edit splits the cell |
| C04, C05 `*17` | Phenotype mapping, split | None | Possible after the tokens are separate |
| C06 bleeding sentence | Clinical text | None | Not a calculation. The sentence is not a rule |
| C07 `*1/*41` | Phenotype mapping | None for the bin. The 0.25 versus 0.5 value stays recorded | Possible |
| C08, C09 xN | Do not map to a phenotype | Integer copy number from the laboratory | Refused until N exists |
| C10, C11a SLCO1B1 | Stop a phenotype mapping. Keep the SNP | rs2306283 and phase before any star | Refused from 521 alone |
| C11 HFE heterozygote | Clinical text. No replacement grade | Iron studies before any clinical class | Genotype only |
| C12 APOE C allele | Molecular text | None for the base identity | Isoform rows already match. The sentence does not |
| TP53 protein labels | Molecular identity | Transcript-pinned HGVS | Refused |
| MTHFD1 direction | Source conflict | A primary source that is not the local file | Refused |
| CYP1A2 labels | Remove from phenotype scope | A retrieved rule, which was not found | Refused |
| NAT2 cores | No rename | c.803 and phase | Refused for legacy names |
| DPYD compounds | Source conflict | A choice of rule set, plus the tested-site list | Refused while both rules are in force |
| DPYD 0.75 | Not a correction | Publication of the guideline | Refused |
| TPMT dose | Not a phenotype error | NUDT15 | TPMT name possible. Dose refused |
| HLA combined rows | Not a phenotype error | HLA-A result | Combined row refused if HLA-A is missing |
| Warfarin algorithm | Not a metabolizer phenotype | CYP2C9 plus clinical covariates | Refused as a phenotype |
| GSTM1, GSTT1 | No phenotype to correct | Copy-number method and a control | Null call refused without them |
| 116 unsupported | Dispositions in document 61 | Primary papers where the disposition asks for them | No metabolizer calculation |

The seven kinds of work stay separate. A wording fix (C06, C11, C12) is not a phenotype remapping (C01, C04, C05, C07). A missing SNP or copy number (SLCO1B1, NAT2, xN) is not a new panel gene (NUDT15, ABCG2, HLA-A). Iron studies and warfarin covariates are clinical measurements. DPYD CPIC versus DPWG, MTHFD1, and the unpublished 0.75 value are source conflicts.

## Laboratory specification

Document 62 defines sample, assay, coverage, variant, haplotype, and negative-result fields. Mandatory fields are those the retrieved rules use. Depth and allele-fraction cutoffs are the assay’s own validated numbers. WES and WGS are not treated as the same assay and are not treated as proof that copy number, HLA typing, hybrids, or a GSTM1 control were validated.

Document 63 covers all 44 genes. Document 64 covers NUDT15, ABCG2, HLA-A, CYP2C9 for warfarin, iron studies, and the smaller conditional cases. Document 65 defines fifteen failure states. None of them is a synonym for normal or negative.

## Unresolved evidence

DPYD 0.5 versus unpublished 0.75. DPWG refusal to score two decreased alleles and no-function-plus-decreased. CYP2D6 *41 activity value, which does not change the `*1/*41` bin. The May 2026 TPMT sentence, not re-retrieved. PharmVar interactive pages, most DPWG monographs, and the FDA label PDFs, still not opened as primary files. FUT2, MCM6, NQO1, LPL, PCSK9, MTR, and MTRR primary tables. AHCY Y328C. TP53 strand. MTHFD1 direction. GC strand.

## Point 2C

Point 2C is complete as a specification. Every incorrect record has a disposition that does not invent a replacement where the inputs are insufficient. Every unsupported record has a disposition that keeps an association when the row is an association. The failure states say when a calculator must refuse.

Point 2C is not an implementation, and it does not make Point 3 ready.

Before Point 3, an approved change would still have to split the shared cells, attach failure states to missing inputs, and refuse partner-gene assumptions. The DPYD organizational conflict has to be left as `evidence_conflict` unless a later published guideline or an explicit choice of one rule set resolves it. This task does not make that choice. No calculator is justified for the 116 unsupported labels, the xN strings, the 521-only SLCO1B1 rows, or a thiopurine dose without NUDT15.

No production file, parser, source table, or database was modified.
