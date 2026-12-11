# 67. Known co-gene dependencies

Accessed 23 November 2026. Research only. The four groups below were re-read against primary CPIC text where a PDF or full article was opened in this project. A joint table is not a combined score. A missing partner is not normal function.

## TPMT and NUDT15

Drugs named in the local CPIC quotation: azathioprine, mercaptopurine, and thioguanine. `data/group9_TPMT.txt` lines 59–63 say CPIC treats the interaction as the same for all three because azathioprine is converted to mercaptopurine. Guideline pointer in that file: 2025/2026, PMID 41618934. The February 2024 annotation update is cited there for the both-intermediate dose.

What was actually read:

- TPMT phenotype is assigned from TPMT alone. CPIC 2025 Table 1, as used in documents 45 and 56: normal, intermediate, possible intermediate, poor, indeterminate. NUDT15 is not an input to that name.
- The local dose rows are explicitly the azathioprine table for NUDT15 normal metabolizer. Standard dose, and the 30–80% band, are conditioned on that.
- Both genes intermediate: the local file quotes CPIC as 20–50% of a standard starting dose that is at least 2 mg/kg/day, strength Moderate.
- A May 2026 sentence in the same file, about moving one TPMT function class, was not re-retrieved. It is not used here.

What this pass did not re-extract cell by cell: the full TPMT-by-NUDT15 dose grid, including poor plus poor. Those cells are not invented. The local file does not list them.

There is no single combined metabolizer name. Each gene keeps its own phenotype. The recommendation is a joint clinical table.

If NUDT15 is absent, untested, not covered, or a no-call, the TPMT phenotype may still be reported. The thiopurine dose may not. Absence is `partner_gene_missing`, not NUDT15 normal. The same applies in reverse: an NUDT15 result, were it ever present, would not fill a missing TPMT phenotype.

NUDT15 is not one of the 44 genes.

## VKORC1 and CYP2C9

CPIC 2017 update, Johnson et al., Clinical Pharmacology and Therapeutics, PMC5546947. This replaces the 2011 guideline. The recommendation is an estimated stable daily dose for a target INR of 2–3, from the Gage algorithm or the International Warfarin Pharmacogenetics Consortium algorithm. Both use CYP2C9 and VKORC1-1639G>A (rs9923231) plus clinical factors. The paper says the two algorithms give very similar doses. It does not call VKORC1 a metabolizer.

CYP4F2*3 (rs2108622, c.1297G>A, p.Val433Met) is an additional input when the result exists. The 2017 text says the Gage and IWPC equations as originally published do not include it, and that it should be incorporated when available. The association is described for European and Asian ancestry cohorts, not as a universal requirement. rs12777823, a CYP2C-cluster SNP near CYP2C18, is incorporated for patients of African ancestry. The paper says heterozygotes and homozygotes for the A allele need about 7 and 9 mg/week less, respectively, and that adding it improved the IWPC algorithm in that analysis. It also says the variant is common in other populations but an effect outside African ancestry was not the finding they rely on. Neither CYP4F2 nor rs12777823 is a GenomIQ gene or a stored warfarin row.

Clinical covariates sit in the guideline’s Box 1 and the supplement. This pass did not recopy the coefficient list. Age, body size, interacting drugs, and the indication are the kind of inputs those published algorithms use. A missing covariate is `clinical_input_missing`. The algorithm is not run with a blank treated as the reference patient.

CYP2C9 enters as genotype (*2 and *3 in the base algorithms; *5, *6, *8, and *11 are added when known, especially where those alleles occur). VKORC1 enters as the -1639 genotype, not as a metabolizer class. Missing either genotype: do not assume *1/*1 or C/C. Report the gene that was tested and stop the dose calculation.

DPWG, as reprinted in Medical Genetics Summaries and read in task 49, uses percents: VKORC1 -1639 AA is 60% of the standard initial dose, GA has no action, and a CYP2C9 percent is multiplied when both apply. That is a different method. It is not a second metabolizer phenotype. Documents 50 and 64 already separate the two methods. This pass does not choose one.

Ancestry changes which optional variant CPIC adds. It does not change VKORC1 into a phenotype.

## HLA-B*15:02 and HLA-A*31:01

Local source: `data/group9_HLA-B.txt`, citing the CPIC carbamazepine annotation, update 2017/2018, PMID 29392710. The table is a joint recommendation for a naive patient. It is not a numeric score.

| Local row | What the quoted table does |
|---|---|
| *15:02 negative and *31:01 negative | Standard carbamazepine dosing. Strength Strong |
| At least one *15:02 | Do not start carbamazepine. The local text says this remains when no alternative exists. Strength Strong |
| *15:02 negative and *31:01 positive | Avoid if an alternative exists (Strong). If none exists, consider carbamazepine with closer observation and stop at the first skin sign (Optional) |
| *15:02 positive after more than 3 months of continuous use without a skin reaction | Reconsideration is Optional. This is clinical history, not a second genotype |

The alleles are independent risks inside one decision table. *15:02 is tied to SJS/TEN. *31:01 adds DRESS and maculopapular exanthema in the local quotation. A positive *15:02 result does not need HLA-A before the avoidance recommendation. A negative *15:02 result does not authorize the “both negative” row. HLA-A not tested is `partner_gene_missing`, not negative.

Resolution in the CPIC citations used here is the two-field name. That name is a group of sequences, not B*15:02:01:01. An assay that cannot resolve the two-field group is `ambiguous_variant`. A negative is limited to alleles the assay includes.

Oxcarbazepine is not the same table. The local pharmacogenomics row says CPIC Strong: do not start oxcarbazepine if HLA-B*15:02 is positive. It does not mention HLA-A*31:01. The oxcarbazepine guideline PDF was not re-opened in this pass. HLA-A is therefore not added to oxcarbazepine, and it is not declared absent from that guideline beyond what the local row and the phenytoin cross-reference contain.

Phenytoin, Karnes et al. 2020, PMID 32779747, PMC7831382, Table 3: if both results are known, consider HLA-B*15:02 first, then CYP2C9. *15:02 positive and phenytoin-naive: do not use phenytoin or fosphenytoin, and avoid carbamazepine and oxcarbazepine, any CYP2C9 phenotype, strength Strong. *15:02 negative: dose from CYP2C9 if known, or standard dosing if CYP2C9 is unknown. The same paper says no association between HLA-A*31:01 and phenytoin-induced SJS/TEN had been found. HLA-A is not part of the phenytoin rule that was read. A negative HLA-B test does not eliminate SJS/TEN risk. More than 3 months of continuous phenytoin without a cutaneous reaction lowers later hypersensitivity risk regardless of *15:02.

## SLCO1B1, ABCG2, and CYP2C9

Cooper-DeHoff et al., CPIC statin guideline, Clinical Pharmacology and Therapeutics, published 11 March 2022, DOI 10.1002/cpt.2557, PMC9035072. It replaces the 2012 and 2014 simvastatin guidelines.

This is not a three-gene phenotype. The paper assigns three separate phenotypes and then writes drug-specific recommendations.

- SLCO1B1 function applies to simvastatin, atorvastatin, lovastatin, pravastatin, pitavastatin, rosuvastatin, and fluvastatin. Phenotypes are increased, normal, decreased, possible decreased, poor, and indeterminate. No activity score. rs4149056 alone is not a diplotype.
- ABCG2 recommendations are for rosuvastatin. The phenotype is from rs2231142 (c.421C>A, p.Gln141Lys): C/C normal, one A allele decreased, A/A poor. There is no star nomenclature. Poor function: start rosuvastatin at 20 mg or less. The recommendation is based mainly on pharmacokinetics. Asian ancestry is an additional label consideration for rosuvastatin dose, not a genotype. The paper says atorvastatin concentrations also change with ABCG2, and that no atorvastatin recommendation is given on that evidence.
- CYP2C9 recommendations in this guideline are for fluvastatin. The CYP2C9 activity score is the same system as elsewhere: 2 normal, 1 or 1.5 intermediate, 0 or 0.5 poor.
- CYP3A4, CYP3A5, and HMGCR were reviewed. No recommendation is given.

A ClinPGx blog summarizing the release says rosuvastatin uses SLCO1B1 and ABCG2, and fluvastatin uses SLCO1B1 and CYP2C9. That blog is a secondary pointer. The article itself is the source for which gene has evidence. The joint fluvastatin and rosuvastatin cells were not copied in full from the supplement figures. This catalogue does not invent a cell that was not read.

Missing ABCG2 does not block an SLCO1B1 statement about simvastatin, and it does not become ABCG2 normal. A rosuvastatin recommendation that depends on ABCG2 is not calculated. Missing CYP2C9 blocks the fluvastatin CYP2C9 part only. Missing or 521-only SLCO1B1 blocks every statin function call. Renal function, hepatic function, and drug-drug interactions are clinical limits stated in the recommendation tables. They are not genes.
