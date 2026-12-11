# Matching and report test matrix

Date: 23 November 2026. This is the matrix to build after a slice is approved. The tests below are not implemented. A passing smoke run does not cover this matrix.

Current smoke coverage is 11 tests in `tests.test_interpreter_smoke`, including polarity strip and star overlap. It does not cover the conflict register.

## Status values the matcher must grow into

Confirmed match. Match with limited evidence. Ambiguous. Unsupported genotype. No match. Missing required gene. Recommendation not applicable. Conflicting sources. Specialist review required.

Until those statuses exist, the matrix describes the expected status. It does not pretend the software returns it.

## Gene matrix

For every gene record the minimum set is: one genotype that the current table should match, one string that must not match that row, and one unsupported token that must not become a normal phenotype. Aliases: `LCT` is not a separate record; a test may address the `MCM6 / LCT` header under either symbol only if the catalog alias is what the test calls.

| Gene | Positive case already expected | Must not match | Conflict or condition | Matrix status |
|---|---|---|---|---|
| SOD2, CAT, GPX1, NQO1 | Supplement genotype such as `CT` | A drug dose from another gene | Annotation, not a CPIC recommendation | Specified, not coded |
| IL6, TNF, NLRP3, CRP | Table genotype if present | Using the row as a prescribing rule | Same | Specified, not coded |
| HLA-DRB1 | `*07:01 Positive` matches the positive row | `*07:01` matching HLA-B abacavir | C-04, Q-03 | Specified, not coded |
| MTHFD1, VDR, GC, FUT2 | Own genotype only | A folate dose from MTHFR | Non-prescribing | Specified, not coded |
| HFE | No new disease call in this matrix | A drug sentence promoted to a diagnosis | Specialist if shown as pharmacogenetic | Specified, not coded |
| APOE | `E4/E4` matches E4/E4 | `E3/E4` receiving a homozygous antibody warning | Q-15 | Specified, not coded |
| F2 | Genotype row match | Treating the contraceptive alert as a verified guideline | Q-16 | Specified, not coded |
| F5 | Leiden genotype | A warfarin dose | Not a CPIC dosing gene | Specified, not coded |
| LPL | Own genotype | A statin dose | Annotation | Specified, not coded |
| PCSK9 | `GT` matches the row | Dose bullet treated as active | Q-07 | Specified, not coded |
| CYP2C9 | `*1/*3` intermediate row | Ibuprofen row that does not exist being invented by a broad match | C-22 | Specified, not coded |
| CYP2C19 | `*2/*2` matches poor examples | One PPI sentence covering three drugs as if FDA agreed | Q-08 | Specified, not coded |
| CYP2D6 | `*4/*4` matches PM examples | `*4/*10` silently called `*4/*4` | Q-09; activity score absent | Specified, not coded |
| CYP1A2 | `AC` matches intermediate from the table | Section 4.2 slow label overriding the table | Q-11 | Covered in spirit by current matcher; regression not to flip AC |
| SLCO1B1 | `CC` matches poor function | `CC` receiving an atorvastatin FDA section 2 warning | Q-10 | Specified, not coded |
| ACTN3, FTO, PPARG | Own genotype | Any drug recommendation | Not CPIC genes | Specified, not coded |
| MCM6 / LCT | `CT` matches that record only | A second gene record for LCT | Alias | Specified, not coded |
| COMT | `Val/Met` | An opioid dose from the CPIC title | Pair not actionable | Specified, not coded |
| MTHFR | Named C677T `TT` matches TT | Bare `TT` without C677T identity | Q-01, Q-02 | Partial: identity guard exists |
| MTR, MTRR, AHCY, CBS | Own genotype | MTHFR methylfolate text | Q-02 for ACMG words | Specified, not coded |
| CYP1A1, GSTP1 | Own haplotype or genotype | A chemotherapy dose | No CPIC dose table | Specified, not coded |
| NAT2 | `*5/*5` slow row | Isoniazid 50% shown as verified CPIC 2026 | Q-14 | Specified, not coded |
| GSTM1, GSTT1 | `null/null` | One-copy called two-copy | Assay not stated | Specified, not coded |
| TP53 | Pro72Arg genotype | A hotspot matched as that polymorphism | Separate variant class | Specified, not coded |
| DPYD | `*2A/*2A` matches poor function | Tegafur marked actionable | Q-13 | HGVS expansion exists; conflict test does not |
| HLA-B | `*15:02 Positive` matches `*15:02` | `*57:01` matching the carbamazepine row | Q-04, Q-05 | Positive case exists; negative allele case not coded |
| TPMT | `*3A/*3A` matches poor | Percentage shown as if NUDT15 were normal | Q-06 | Match exists; co-gene test does not |
| VKORC1 | `T/T` matches T/T | A percent dose added to the row | Leave algorithm unchanged | Positive case exists |

## Recommendation tests, after a signed decision only

Each approved sentence needs a positive fixture that contains it and a negative fixture that must not contain it. Examples that are specified now and must not be written as product tests until the decision exists:

- MTHFR TT does not say Pathogenic unless Q-02 keeps that word.
- TPMT-only report contains the not-tested warning and no NUDT15 phenotype.
- HLA-B `*57:01` does not return the `*15:02` carbamazepine sentence.
- SLCO1B1 `CC` alert does not cite FDA section 2 for atorvastatin.
- PCSK9 report does not contain an active dose reduction unless Q-07 allows it.

## Source integrity tests

Already specified, not coded: 12 files, 12 groups, 44 records, 176 sections, and the SHA-256 list in `11_baseline_report.md`. A build that changes a checksum fails unless the slice names that file.

## What a green suite will not mean

It will not mean clinical validity, regulatory clearance, or that Q-01 through Q-16 were answered.
