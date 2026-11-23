# 76. Evidence conflict register

Accessed 23 November 2026. A newer source does not automatically win. Each side keeps its citation. “Resolved” means the versions were identified and the current published assignment is clear. It does not mean the local file was edited.

## Unresolved

| ID | Sides | Kind | Supersession | What would resolve it |
|---|---|---|---|---|
| CF-01 | DPYD c.1129-5923C>G activity 0.5 in the 26 October 2026 workbook and the 2017 bins, versus 0.75 in the 9 July 2026 author note | Temporal. The note says the guideline is not published and the database stays 0.5 | The note does not supersede the workbook. A later published guideline would | The guideline PDF, with an effective date, limited to that variant |
| CF-02 | CPIC scores two decreased DPYD alleles as 1, and no-function plus decreased as 0.5. DPWG does not score either pattern and asks for phenotyping | Methodological. Two organizations | Neither was read as withdrawn | An explicit choice of one rule set, or a joint statement. Not a preference |
| CF-03 | CYP2D6 `*41` activity 0.5 in the 2019 consensus example versus 0.25 in the October 2026 workbook | Temporal, inside one tradition | The workbook is later. It was not read as a change to the 1.25–2.25 normal band | A CPIC note that says the phenotype thresholds moved. None was found. `*1/*41` is normal on both values, so the local intermediate label is not saved by this conflict |
| CF-04 | NAT2 legacy `*6A` and `*7B` versus PharmVar cores after the c.803 reference switch | Nomenclature | The cores supersede the names only for haplotypes that match nucleotide for nucleotide. That match was not shown | A written crosswalk plus the local chromatogram or VCF for c.803 and c.282 |
| CF-05 | AHCY Y328C versus p.Tyr328Asp c.982T>G | Factual identity. No cysteine definition was found | Not a version change | A primary report that defines Y328C as a specific HGVS allele, or retirement of the local name |
| CF-06 | GC isoform letters without strand, versus the genomic alleles in document 41 | Nomenclature | Not resolved by preferring one paper’s codon numbers | Strand and transcript pinned to rs7041 and rs4588 |
| CF-07 | F5 local T versus three alternate alleles at rs6025 | Factual identity | Not resolved | HGVS for the allele that was assayed |
| CF-08 | TP53 Pro and Arg assigned to opposite bases in different cells of the same file | Internal factual conflict | No external source was opened that picks a base | A RefSeq protein HGVS for rs1042522 on a named transcript |
| CF-09 | MTHFD1 toxicity versus protection, both local | Internal interpretive conflict | Neither side is a guideline retrieved here | The primary paper for each sentence, read against the same genotype and outcome |
| CF-10 | CYP1A2 AC slow in the bullet and intermediate in the table | Internal | No CPIC table exists to supersede either word. The allele file was HTTP 404 | A retrieved rule, which was not found. Until then both words are unsupported |
| CF-11 | SX-14, a May 2026 TPMT reclassification, versus the 2025 table that called no-function plus decreased possible intermediate | Temporal, unverified | Not applied. The page was not opened | The May 2026 primary note |
| CF-12 | CPIC warfarin algorithm versus DPWG percents | Methodological | Both can be current in their own series | Not a merge. Implementations must name which method |
| CF-13 | Local CYP2C9 `*2/*2` poor versus 2020 intermediate | Temporal. The 2020 paper says the earlier translation was poor | The 2020 translation supersedes the older CPIC translation for this diplotype. The local file still has the old word | Already identified. The file was not changed |
| CF-14 | Local SLCO1B1 “intermediate” versus 2022 “decreased,” and 521 versus a diplotype | Nomenclature plus missing inputs | The 2022 terms supersede “intermediate” only for a real diplotype. They do not convert 521 TC into decreased | Phased diplotype. The word change alone is not enough |

## Resolved as a version change, local file still old

CF-13 is the only phenotype conflict in which a later CPIC table clearly replaces an earlier CPIC table and the direction is not in dispute. CYP2C19 rapid versus ultrarapid is not a conflict between guidelines. S01 and S02 agree. The local combined label is a local error, recorded in document 60, not a second scientific camp.

CYP2D6 pre-2019 thresholds are historical. S07 replaced them. That history is in document 77. It does not make `*1/*41` intermediate.

## Not a conflict

- Unpublished 0.75 was not chosen, and 0.5 was not declared the permanent future value.
- HLA two-field versus a four-field sequence is a resolution limit, not two clinical answers to the same question.
- GeneReviews “most C282Y homozygotes do not have clinical disease” does not conflict with reporting the genotype. It conflicts with calling the genotype the disease.
- A ClinPGx row that says “not associated” beside another row that says “associated,” for HLA-DRB1 and phenytoin, is conflicting literature. It is already classed as statistical only. It is not a guideline conflict. The pairs are visible in `data/group2_immune.txt` and were not adjudicated study by study.

## Conflicts that remain after authority is considered

CF-01, CF-02, CF-04, CF-05, CF-06, CF-07, CF-08, CF-09, CF-10, CF-11, and CF-12. Authority does not pick a winner inside CF-02 or CF-12, because both sides are guideline-producing groups. Authority does not pick a winner inside CF-01, because the higher number is not published.
