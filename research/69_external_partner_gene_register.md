# 69. External partner-gene register

Accessed 23 November 2026. External means not a separate gene record among the 44. HLA-A is named inside the HLA-B file and still has no gene record of its own. No panel expansion is recommended. Each row is one use case.

| Partner | Use case | Required input | System | Mandatory? | Authority | In the current panel? | If missing |
|---|---|---|---|---|---|---|---|
| NUDT15 | Thiopurine starting dose for azathioprine, mercaptopurine, thioguanine | NUDT15 diplotype and its own CPIC phenotype. The full allele table was not re-copied in this pass | Separate phenotype, then a joint dose table with TPMT | Mandatory for the dose. Not for the TPMT phenotype name | CPIC thiopurine update cited locally as PMID 41618934. The both-intermediate cell is quoted in `data/group9_TPMT.txt` | No | `partner_gene_missing`. Do not insert normal |
| ABCG2 | Rosuvastatin starting dose | rs2231142 c.421C>A. C/C normal, heterozygous decreased, A/A poor. No star name | Transporter function, not a metabolizer score | Mandatory for the ABCG2 rosuvastatin recommendation. Not for an SLCO1B1 recommendation about another statin | CPIC 2022, PMC9035072, ABCG2 section and Table 3 | No | Report SLCO1B1 only if that phenotype is itself valid. Do not call ABCG2 normal |
| HLA-A | Carbamazepine table cells that name *31:01 | HLA-A*31:01 present or absent at a stated resolution. Two-field is what the local CPIC table uses | Carrier status | Mandatory for the both-negative row and the *31:01-positive row. Not mandatory for *15:02-positive avoidance | CPIC carbamazepine update cited as PMID 29392710 | Named in the HLA-B file only | `partner_gene_missing`, not negative |
| HLA-A | Phenytoin | Not required by the 2020 rule that was read | None for this drug | Not mandatory. The paper reports no association of *31:01 with phenytoin SJS/TEN | Karnes 2020, PMID 32779747 | No | Do not add it. Do not treat its absence as a phenytoin clearance |
| CYP4F2 | Warfarin dose adjustment when the result exists | *3, rs2108622, c.1297G>A, p.Val433Met | Genotype added to an algorithm that already has CYP2C9, VKORC1, and clinical factors | Conditional. The 2017 paper says include it when known. The original Gage and IWPC equations do not contain it | Johnson 2017, PMC5546947 | No | Leave the base algorithm unadjusted for CYP4F2. Do not assume *1/*1 as a silent normal if the implementation claims to include CYP4F2 |
| rs12777823 | Warfarin in patients of African ancestry | Genotype G/A at this CYP2C-cluster site. It is not a CYP2C9 star | SNP dose adjustment, about 7 mg/week heterozygous and 9 mg/week homozygous A in the study CPIC cites | Conditional on that ancestry context in the 2017 guideline | Johnson 2017, PMC5546947, citing the African American GWAS | No | Do not apply the milligram adjustment. Do not treat absence as GG |
| HJV, HAMP, TFR2, SLC40A1 | Atypical hemochromatosis when HFE genotype does not match the iron phenotype | Not specified as a required panel in any algorithm read here | Disease genes | Not mandatory for reporting an HFE genotype | GeneReviews NBK1440 describes the possibility. No joint score was read | No | Report HFE genotype only. Clinical class still needs iron studies. Do not call these genes normal |

Genes reviewed and not entered as required partners:

- CYP3A4, CYP3A5, and HMGCR for statins. CPIC 2022 gives no recommendation.
- HLA-A for oxcarbazepine. Not supported by the rows read. The dedicated PDF was not re-opened, so this is not a proof of absence from every version of that guideline.
- A second folate gene for an MTHFR thrombophilia call. ACMG 2013 is against that use of MTHFR. No partner repairs it.

The 44-gene panel can supply TPMT, CYP2C9, VKORC1, HLA-B, SLCO1B1 as a 521 genotype only, and both CYP2D6 and CYP2C19. It cannot supply NUDT15, ABCG2, a standalone HLA-A result, CYP4F2, or rs12777823.
