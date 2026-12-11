# Baseline report

Verified 23 November 2026 by reading `data/group*.txt` and `data/parsed_knowledge_base_clean.json`. The research counts in `01_inventory.md` still match. No source file was modified.

Machine-readable inventory: `11_verified_inventory.json`.

## Counts

| Item | Verified count |
|---|---|
| Source files | 12 |
| Parser groups | 12 |
| Gene records | 44 |
| Sections | 176 |
| Alias that is not its own record | `LCT` on the `MCM6 / LCT` header |
| Dossiers | 44, one per gene record |
| Clinical queue questions | 16, all still unreviewed |

`MCM6 / LCT` is one gene record. `LCT` is an alias. It is not gene 45.

## Source checksums (SHA-256)

| File | Bytes | SHA-256 |
|---|---|---|
| `data/group1_detox.txt` | 101120 | `0a2c7634beacd1cfe0545a85839f71d9f87a5178b620b7c5fd0ccafca864573c` |
| `data/group2_immune.txt` | 184375 | `bc48c41a7269cc415dc3df09d327ba9bcc1addda231aefcc62cb2baafe7d66bd` |
| `data/group3_vitamins.txt` | 94063 | `178cf0312427ea9213cccb081e13fafd9b0e7e9172c3a2a2a9b8d968f59a8a26` |
| `data/group4_lipids.txt` | 26464 | `91b7c640244f3ad81b9592d286b954ba28a6cd96007b81a02fe751806a28a145` |
| `data/group5_pharmaco.txt` | 20309 | `e2db52a26e06984c2f971d5383b2e47a101f3f9fe3045e632491e149ffb6e799` |
| `data/group6_nutrigen.txt` | 15568 | `7c1105a7c70751813cbb5172c097500d3335f80c1d4d127a824398a576e5060e` |
| `data/group7_folate.txt` | 14908 | `2f699f93c89aa5fb48ab9fab40611cc2b9b51cc08641ffa4601a1b6f5e4560c2` |
| `data/group8_onco.txt` | 26708 | `b9b622d33865f1eb2ceefe01e8d143964beafdb39ac08f93157659dbe5f9a277` |
| `data/group9_DPYD.txt` | 13496 | `55a3a373d3d95dc4fcb3fb56fc05622cd23556e0e399354aac073f7cd65fdbdc` |
| `data/group9_HLA-B.txt` | 8240 | `1cff662284556a38a9120c33332f15fac9cd480575a379de2544a4818b569097` |
| `data/group9_TPMT.txt` | 7870 | `9c90d0db6eb3638169212f38351e1c9f0dddd3d806d15a262afe6a810495ba0c` |
| `data/group9_VKORC1.txt` | 8116 | `7f69c08c0f09507e1d9a1eeb481108ce30cb53ee8d98eae65dfb94e6787693d1` |

Generated artifacts, not sources:

| Artifact | SHA-256 |
|---|---|
| `data/parsed_knowledge_base.json` | `d613170879c402a9ac2240bde692b3faf6384e7077762845407f47c8b9cb87fd` |
| `data/parsed_knowledge_base_clean.json` | `7b0048305d36cb0e7261afbcd290d7585d94d2fb56e4f1a2f88adcaf5dfeaf4f` |

A later edit is visible if a checksum changes. These hashes are not a clinical signature.

## What the baseline contains

Each of the 12 files is represented as its own parser group. Section counts by file are in `01_inventory.md` and were re-counted: group 1 has 21 sections, group 2 has 25, group 3 has 20, group 4 has 26, group 5 has 15, group 6 has 15, group 7 has 14, group 8 has 24, and the four group 9 files have 4 each. The total is 176.

Genotype rows, pharmacogenomic rows, and bullets are in `11_verified_inventory.json` under each gene. NQO1 still has six sections because the genotype supplement is stored twice. MTRR still has no separate recommendation section. CYP1A1, GSTP1, GSTM1, GSTT1, and TP53 still have an empty pharmacogenetics section.

## Normalization and matching

`src/md_parser.py` still drops tables classified `other`. Genotype and pharmacogenomic tables are kept. `src/interpreter.py` matches normalized genotype strings and has fixed alert sentences for MTHFR C677T `TT`, SLCO1B1 `CT`/`CC`, selected CYP2C19 diplotypes, and F2. Unknown input is not given a normal phenotype by those specific guards. Other genes can still match a broad row when the normalized strings are equal. That behavior is unchanged.

`src/cleanup.py` still removes bold markup and writes the clean JSON. It does not add a source, version, or review status.

## Tests present

Twenty-five test modules are in the repository, including interpreter, knowledge-base version, CPIC ingest, and gateway tests. The full suite was not re-run. It can require PostgreSQL, and this pass did not change product code.

`tests.test_interpreter_smoke` was run: 11 tests, OK. The run also reported that PostgreSQL knowledge-base load failed with `ModuleNotFoundError` and fell back to JSON. That fallback is an environment limit, not a source-file change.

## Dossiers

`research/dossiers/` has 44 files. They correspond to the same 44 headers now in the clean JSON. They were not regenerated. Where a dossier says a sentence is in a group file, that sentence was re-checked for the priority genes while writing `08_remediation_plan.md` and this baseline. The checksums above are the texts those sentences still belong to.

## Not part of this baseline

PharmVar allele tables, DPWG guideline text, and EMA product information were not imported. Access results are in `19_quality_assessment.md`. No clinical statement was resolved.
