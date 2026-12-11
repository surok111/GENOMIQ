# 71. Co-gene evidence matrix

Accessed 23 November 2026. Narrowest status is the one in the last column. Confidence is limited by what was opened, not by how familiar the pair is.

| ID | Genes | Internal? | Category | What the evidence establishes | What it does not establish | Source | Status |
|---|---|---|---|---|---|---|---|
| CG-01 | TPMT | Yes | Single-gene phenotype | A TPMT metabolizer name | A thiopurine dose | CPIC 2025 table via documents 45 and 56 | guideline_supported_combination is the wrong label. This row is a single-gene rule already verified |
| CG-02 | TPMT, NUDT15 | NUDT15 external | Joint dose table | Separate phenotypes, then a dose. Three cells quoted locally | The unread cells of the grid. A combined metabolizer name | Local CPIC quotation, PMID 41618934 | guideline_supported_combination |
| CG-03 | CYP2C9, VKORC1, optional CYP4F2 and rs12777823 | CYP4F2 and rs12777823 external | Algorithm | A dose estimate when every required input is present | A VKORC1 metabolizer class. Equivalence with DPWG percents | Johnson 2017, PMC5546947 | guideline_supported_combination |
| CG-04 | HLA-B*15:02, HLA-A*31:01 | HLA-A external | Joint decision table | Independent cutaneous risks with different actions | A numeric combination. An oxcarbazepine HLA-A rule | PMID 29392710 as quoted locally | guideline_supported_combination |
| CG-05 | HLA-B*15:02, CYP2C9 | Both internal | Ordered pair | *15:02 first, then CYP2C9, for phenytoin and fosphenytoin | A role for HLA-A*31:01 in phenytoin SJS/TEN | Karnes 2020, PMID 32779747, Table 3 | guideline_supported_combination |
| CG-06 | CYP2D6, CYP2C19 | Both internal | Joint dose table | Amitriptyline cells in Table 4, with strength labels | A Strong rule for every mixed phenotype. An SSRI product | Hicks 2017, DOI 10.1002/cpt.597 | guideline_supported_combination |
| CG-07a | SLCO1B1 | Internal, diplotype not stored | Single-gene statin rule | Function classes and which statins they cover | A call from 521 alone | CPIC 2022, DOI 10.1002/cpt.2557 | guideline_supported_combination |
| CG-07b | SLCO1B1, ABCG2 | ABCG2 external | Drug-specific pair | Rosuvastatin recommendations from each phenotype | A universal statin rule. An atorvastatin ABCG2 action | Same paper, Table 3 | guideline_supported_combination |
| CG-07c | SLCO1B1, CYP2C9 | Both internal | Drug-specific pair | Fluvastatin uses both phenotypes | A three-gene statin score | Same paper | guideline_supported_combination |
| CG-08 | F2, F5 | Both internal | Separate carrier risks | Each variant has a thrombosis association | A summed genotype score | No joint guideline retrieved | independent_clinical_risk_factors |
| CG-09 | MTHFR with F2, F5, MTR, or MTRR | Internal | Pathway or local sentence | The genes share folate metabolism. ACMG advises against MTHFR thrombophilia testing | The local “critical risk” sum | ACMG Genet Med 2013. Local `group7` table | biological_relationship_only for the pathway. insufficient_evidence for the sum |
| CG-10 | HFE and HJV, HAMP, TFR2, or SLC40A1 | Partners external | Disease biology | A second gene may explain discordant iron disease | A calculator | GeneReviews NBK1440 | biological_relationship_only |
| CG-11 | GSTM1, GSTT1 | Both internal as labels only | Literature | A local imatinib association | A copy-number phenotype or a joint rule | Local `group8` text | statistical_association_only |
| CG-12 | HLA-DRB1 with HLA-B or drug-induced SJS | Internal rows | Literature | Individual study rows, some positive and some negative | A prescribing rule | ClinPGx rows in `group2` | statistical_association_only |
| CG-13 | HLA-B*57:01 or *58:01 | HLA-B internal, alleles not phenotype rows | Single-allele rules | They exist as other CPIC guidelines | A combination with *15:02 | Named in Karnes 2020 | not_applicable as co-gene |
| CG-14 | MCM6, LCT | One record | Regulatory biology | One variant, one expression trait, rule not retrieved as a phenotype | A two-gene score | Document 49 | not_applicable |
| CG-15 | CYP3A4, CYP3A5, HMGCR with statins | External | Reviewed and dropped | CPIC looked and made no recommendation | A hidden statin gene | CPIC 2022 | not_applicable |
| CG-16 | DPWG versus CPIC warfarin methods | Same two genes | Two methods | Both use CYP2C9 and VKORC1 | One shared phenotype or one shared percent | Documents 50 and 64 | conflicting_evidence for the method, not for the direction of the A allele |

No row is labeled `validated_clinical_rule`. The CPIC tables are guideline-supported. This project did not re-run the underlying trials, and several joint cells are Optional or were not copied in full. Calling them validated beyond the guideline would overstate what was read.

`supported_functional_interaction` is not used. The functional effects inside these guidelines are already part of a clinical table or, for the folate and iron genes, only a pathway.
