# 110. Genetic domain coverage map

Accessed 23 November 2026. Research only. This map says which genetic domains the current GenomIQ records actually cover, and which domains are absent. It does not add genes, rules, or clinical recommendations.

## Baseline used

Recounts already established in this project, and not recalculated as new biology:

| Object | Count | Where fixed |
|---|---|---|
| Gene records | 44 | `data/group1_detox.txt` through `data/group9_VKORC1.txt`. `LCT` is an alias on the `MCM6 / LCT` record, not a 45th gene. |
| Source files | 12 | Same files. Four of them are the group 9 single-gene files. |
| Parser groups | 12 | One group per file. |
| Numbered sections | 163 | Documents 59, 73, and 100. The older figure 176 is not used. |
| Phenotype-class records | 203 | Document 57. Not re-listed here. |
| Literature-association rows | 567 | Document 54. Individual papers were not re-read. |

Document 57 splits those 203 phenotype records into 41 computable, 15 conditionally computable, 12 insufficient data, 2 conflicting, 11 incorrect local classification, 116 unsupported local classification, and 6 not applicable. A gene that has rows is not a complete gene.

## How a domain is marked

| Mark | Meaning |
|---|---|
| Represented | At least one gene record is mainly about this domain, with genotype or pharmacogenomic rows. |
| Narrative | The domain is mentioned in prose or in a risk cell. There is no validity record, inheritance rule, or assay limit. |
| Partial | A real subset is present. The clinically standard rest of the domain is absent. |
| Absent | No record supports interpretation in this domain. |

A shared pathway sentence is narrative. It is not coverage.

## The 44 records by file

| File | Genes | Domain the file actually serves |
|---|---|---|
| `group1_detox.txt` | SOD2, CAT, GPX1, NQO1 | Oxidative-stress and detoxification associations. |
| `group2_immune.txt` | IL6, TNF, HLA-DRB1, NLRP3, CRP | Inflammatory and HLA association text. HLA-DRB1 is not a typed immune-adverse-reaction rule. |
| `group3_vitamins.txt` | MTHFD1, VDR, GC, HFE, FUT2 | Vitamin, iron, and secretor narrative, plus HFE genotype labels. |
| `group4_lipids.txt` | APOE, F2, F5, LPL, PCSK9 | Lipid isoforms, two thrombophilia variants, lipase and PCSK9 prose. |
| `group5_pharmaco.txt` | CYP2C9, CYP2C19, CYP2D6, CYP1A2, SLCO1B1 | The main metabolizer and transporter tables. CYP1A2 has no retrieved CPIC phenotype map. |
| `group6_nutrigen.txt` | ACTN3, MCM6 / LCT, COMT, FTO, PPARG | Nutrition, fitness, and common-variant associations. |
| `group7_folate.txt` | MTHFR, MTR, MTRR, AHCY, CBS | One-carbon narrative and the only parsed interaction block. |
| `group8_onco.txt` | CYP1A1, NAT2, GSTP1, GSTM1, GSTT1, TP53 | Xenobiotic and a TP53 risk label. This is not a hereditary-cancer panel. |
| `group9_DPYD.txt` | DPYD | Fluoropyrimidine activity text. |
| `group9_HLA-B.txt` | HLA-B | Selected HLA-B allele-status text. HLA-A is named inside it and is not its own record. |
| `group9_TPMT.txt` | TPMT | Thiopurine text conditioned on NUDT15, which is not a record. |
| `group9_VKORC1.txt` | VKORC1 | Warfarin algorithm input, not a metabolizer gene. |

## Domain coverage

### Pharmacogenomics

Partial, and only here is the current product close to a clinical use.

CPIC guideline records retrieved 23 November 2026 in `research/sources/cpic_guidelines.json` name 30 guidelines. Genes in those records that also have a GenomIQ record: CYP2C9, CYP2C19, CYP2D6, SLCO1B1, DPYD, HLA-B, TPMT, VKORC1, NAT2, COMT. COMT is stored as a nutrigenetic Val158Met discussion, not as the opioid guideline.

Genes named by those same guideline records and absent as records: NUDT15, ABCG2, CYP4F2, HLA-A, CYP2B6, CYP3A5, G6PD, UGT1A1, RYR1, CACNA1S, CFTR, IFNL3, MT-RNR1, and the beta-blocker and serotonergic genes ADRB1, ADRB2, ADRA2C, GRK4, GRK5, SLC6A4, HTR2A, OPRM1. Presence on a guideline record is not proof that every gene in the record has a dosing table. Recommendation tables for the second group were not re-opened in this pass. Document 115 keeps that limit.

The FDA Table of Pharmacogenetic Associations, snapshot in `research/sources/fda_pgx_associations_2026-11-23.md`, sections 1–3, uses several of the same genes and also names BCHE, UGT2B17, ALDH2, and APOE ε4/ε4 for two amyloid antibodies. APOE is already a record. The antibody statements are not a structured rule in the research baseline.

What the pharmacogenomic domain does not contain, even for genes that are present: star-allele definitions, activity scores as data, copy number, phase, a “not tested” partner state, or a split between mechanism, association, guideline, and label. Documents 22, 24, 30, and 46 already record those holes. This map does not close them.

### Rare disease and Mendelian genetics

Narrative only, on a few genes.

Prose already names Mendelian or Mendelian-like conditions for HFE, VDR, AHCY, LPL, PCSK9 gain of function, and CBS nicknames. None of those is stored as a gene–disease validity record with inheritance, zygosity, and penetrance. Document 22 marks X-linked inheritance, mitochondrial inheritance, and repeat expansion as absent.

ClinGen’s public statistics page, read 23 November 2026, reported 3,739 gene–disease validity curations, of which 2,338 were Definitive and 84 Strong, across 3,085 genes. That catalog is not in GenomIQ. Importing it would not be interpretation. The ACMG secondary-findings list is the minimum actionable slice a laboratory already has to think about during exome or genome review. It is mapped in document 111. It is not a GenomIQ panel.

### Cancer and hereditary cancer predisposition

Absent as germline predisposition, except a name collision on TP53.

`group8_onco.txt` stores xenobiotic genotypes and a TP53 label. ACMG SF v3.3 Table 1, Lee et al., Genetics in Medicine, 23 June 2025, PMID context of PMC12318660, lists TP53 for Li-Fraumeni syndrome, autosomal dominant, all pathogenic and likely pathogenic variants. That is a different object from a common-variant risk row. BRCA1, BRCA2, the Lynch genes, APC, and the rest of the cancer SF group have no records.

Somatic interpretation is absent: no tumor fraction, no clonal hematopoiesis flag, no companion-biomarker gene (EGFR, BRAF, KRAS, and similar were not records and are not proposed here as germline knowledge). Germline and somatic uses of the same symbol, especially TP53, must stay separate.

### Cardiovascular and hematologic genetics

Partial, and the partial slice is easy to over-read.

| Topic | What exists | What does not |
|---|---|---|
| Familial hypercholesterolemia | PCSK9 prose that distinguishes loss and gain of function in words. | LDLR and APOB. No semidominant LDLR rule. ACMG lists all three. |
| Thrombophilia risk variants | F2 rs1799963 and F5 Leiden as genotype rows. | PROC, PROS1, and SERPINC1 as disease genes. No combined F2–F5 score was retrieved (document 68). |
| Cardiomyopathy, arrhythmia, aortopathy | None of the ACMG SF cardiovascular genes. | The whole group. SCN5A, KCNQ1, KCNH2, MYH7, MYBPC3, TTN, LMNA, FBN1, and the others are absent. |
| Hemoglobinopathies | None. | HBB and the alpha-globin loci. |
| Iron | HFE genotype labels. | The ACMG reporting limit (p.C282Y homozygotes only, on NM_000410.3) is not the local rule. HJV, HAMP, TFR2, and SLC40A1 are caveats in document 69, not records. |
| Coagulation factor deficiency | F2 and F5 are stored as thrombosis-risk variants. ClinGen also has definitive deficiency relationships for both genes. Those deficiency relationships are not the local rows. | F8 and F9. |

### Metabolic and endocrine genetics

Narrative for folate and lipids. Absent for treatable inborn errors that laboratories report from exomes.

ACMG SF v3.3 metabolic and related rows with no GenomIQ record: BTD, CYP27A1, GLA, OTC, GAA, ABCD1, HNF1A, ATP7B, RPE65. HFE is the exception and is incomplete. G6PD is absent and is both a CPIC guideline gene and a ClinGen-definitive X-linked enzyme deficiency. CFTR is a CPIC ivacaftor guideline gene and is absent.

The folate file’s interaction table is not an inborn-error panel. ACMG 2013, already used in documents 24 and 68, recommends against MTHFR polymorphism testing for thrombophilia. That limit is a coverage fact: the domain “folate genotype explains thrombosis or pregnancy loss” is not a supported domain.

### Neurological and neurodevelopmental genetics

Absent, except scattered association rows.

APOE isoforms are a lipid and Alzheimer-risk discussion, not a monogenic neurodegeneration workup. COMT is not a neurodevelopmental syndrome gene. No epilepsy gene, no muscular-dystrophy gene, no repeat-expansion locus, and no microdeletion syndrome is a record. RYR1 malignant hyperthermia is pharmacogenetic and neuromuscular. It is absent. RYR1 myopathy is a second relationship and is also absent.

### Other laboratory domains

| Domain | State | Why it matters later |
|---|---|---|
| HLA typing beyond two named alleles | Partial | HLA-B and a literature HLA-DRB1. Not a resolution-aware HLA system. |
| Copy number as a result | Partial labels | CYP2D6 `xN`, GSTM1 null, GSTT1 null. No integer copy number, no breakpoint. |
| Mitochondrial DNA | Absent | SOD2 is nuclear. MT-RNR1 is the CPIC and FDA aminoglycoside locus and is absent. |
| Pharmacodynamic targets with their own rules | Absent or narrative | VKORC1 is the one target gene, and only as an algorithm input. |
| Somatic oncology | Absent | Separate interpretation system. |
| Newborn-screening disorders | Absent | Several are on the ACMG SF list because screening does not reach everyone. That fact is not a GenomIQ panel. |
| Polygenic scores | Absent | Document 106 already refuses an empty score entity. No score was retrieved. |

## Clinical use cases the current records can and cannot serve

They can display a stored sentence for a recognized genotype string in one of the 44 records, and they can show prewritten text for the better-structured pharmacogenes. Document 27 is the management statement of that limit. Document 57 shows that most phenotype-class records are not computable.

They cannot:

- assign a phenotype to a diplotype that was never written out;
- treat a missing partner gene as anything other than missing;
- report a Mendelian diagnosis, a carrier state, or a secondary finding;
- interpret a tumor variant;
- explain a negative result, because the assay is not an input.

## Overlap already inside the 44

Checked before any new proposal:

- `MCM6 / LCT` is one record. LCT is not missing.
- HLA-A\*31:01 is text inside HLA-B, not a second HLA-B allele and not an HLA-A record.
- VKORC1 stars in that file are CYP2C9 stars. The file already distinguishes them. VKORC1 itself is rs9923231, not a star metabolizer.
- APOE isoforms are two SNPs. An unphased call is not an isoform. Document 46.
- NAT2 legacy names are not the CPIC cores. Document 36.
- TP53 in group 8 is not Li-Fraumeni.
- PCSK9 lipid text is not the ACMG familial-hypercholesterolemia reporting rule, and it does not stand in for LDLR or APOB.
- HFE text is not the ACMG “p.C282Y homozygotes only” statement.
- GSTM1 and GSTT1 null labels are not a joint clinical rule. Document 68.
- CYP2C cluster variant rs12777823 is not a CYP2C9 star and is not its own gene. Document 67.

## What this map refuses

The 44 records are not a declared ceiling. They are also not a sample of clinical genetics that can be “completed” by adding every gene with a paper. The next documents name candidates only where a guideline, a regulatory table, or a gene–disease validity source was actually opened, and they keep unread recommendation tables unread.
