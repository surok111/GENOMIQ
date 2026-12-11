# Parser and normalization plan

Date: 23 November 2026. Inspection only. `src/md_parser.py` and `src/interpreter.py` were not edited.

## What the parser does now

A table becomes pharmacogenomic if a header contains drug or association, genotype if a header contains genotype, phenotype, or ACMG, and `other` otherwise. `other` tables are not kept. That is why some parameter tables survive only as bullets. Bold is stripped later by cleanup. Neither step records the source file hash or the evidence class.

## Defects to fix only after the clinical register is signed

| Issue | Where it shows | Planned behavior | Blocked by |
|---|---|---|---|
| One cell, several evidence classes | HLA-DRB1 positive row; CYP2C19 PPI row | Do not split until the display sentence is approved | Q-03, Q-08 |
| ACMG header keeps a local label | MTHFR and other genotype tables | Keep the column. Footnote it only with Q-02 | Q-02 |
| Duplicate supplement | NQO1 has two identical genotype supplements | Deduplicate only if both checksums of the tables match and a reviewer accepts one copy | Technical, but not in the first slice |
| Empty pharmacogenetics sections | CYP1A1, GSTP1, GSTM1, GSTT1, TP53 | Leave the empty section. It correctly marks the absence of a table | None, and no filler text |
| Star diplotype to HGVS | DPYD `*2A/*2A` becomes `c.[1905+1G>A];[1905+1G>A]` | Keep. It is limited to mapped alleles. Unmapped stars must not gain an invented HGVS | PharmVar before new alleles |
| Polarity strip | `*15:02 Positive` becomes `*15:02` | Keep. Do not let that token match `*57:01` or `*58:01` | Q-04 before those rows exist |
| Nucleotide sort | `T/T` and `C/T` | Keep for the genes whose table uses that form. Do not sort star alleles | None |
| Bare `TT` | MTHFR | Keep the existing refusal when C677T is not identified | Q-01 does not weaken this guard |
| Copy number | CYP2D6 `xN`; GSTM1 and GSTT1 null | Do not treat `xN` as a count. Do not treat a null call as one-copy versus two-copy unless the assay says so | PharmVar and a method note |
| Dropped `other` tables | Any file that used a parameter table | Inventory those tables before changing the classifier. Do not recover them by guessing | A file-by-file list, not started as an edit |

## Normalization rule

Every transformation that is kept must store the input string and the output string. An unrecognized allele is an unsupported genotype. It is not rewritten to `*1`, normal, or the nearest row.

Gene-specific rules stay gene-specific. HLA polarity, DPYD HGVS, MTHFR C677T identity, and SLCO1B1 521 letters are not one parser mode.

## Not approved

Changing allele order, adding suballeles, or repairing a citation inside a cell. Those are clinical or PharmVar tasks.
