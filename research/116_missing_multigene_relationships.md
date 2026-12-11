# 116. Missing multi-gene relationships

Accessed 23 November 2026. Research only. A multi-gene relationship is a rule or a biological fact that needs more than one gene. It is not a sum of risk words. A missing gene is not the reference genotype.

Document 81 already counts 16 co-gene claims and 8 guideline-supported joint conditions inside the current panel’s dependencies. This document does not renumber them. It states which of those relationships are still missing as knowledge, which new ones the sources support, and which familiar combinations were examined and refused.

## Relationships the current text needs and does not store

| Relationship | Genes | Shape | Status in the sources already read | Missing as data |
|---|---|---|---|---|
| Thiopurine dose | TPMT, NUDT15 | Two phenotypes, then a drug table. No combined metabolizer name. | CPIC, FDA section 1, and DPWG 2026. The organizations do not use the same percents. | NUDT15 record, both phenotype systems, the conflict, and the not-tested branch. |
| Warfarin dose | CYP2C9, VKORC1, clinical factors; CYP4F2 when known; rs12777823 in the ancestry context the 2017 paper states | Algorithm, not a phenotype product. | CPIC 2017. DPWG percents are a different method. | Structured inputs, ancestry constraint, and a ban on defaulting missing genotypes. |
| Carbamazepine, naive patient | HLA-B*15:02, HLA-A*31:01 | Decision table. *15:02 positive overrides. Both-negative is its own row. | CPIC table quoted in document 67. FDA puts the two alleles in different sections. | HLA-A as a result. Resolution. Prior-tolerance gate, which is clinical history. |
| Phenytoin | HLA-B*15:02, then CYP2C9 | Ordered pair. | Karnes 2020 Table 3, document 68. HLA-A is not in that sequence. | The order, and the rule that unknown CYP2C9 after a true HLA-B negative is standard dosing in that paper, which is not a license to skip HLA-B. |
| Statins | SLCO1B1 for several statins; ABCG2 for rosuvastatin; CYP2C9 for fluvastatin | Three separate phenotypes. Not one score. | CPIC 2022, document 67. CYP3A4, CYP3A5, and HMGCR: no recommendation in that paper. | ABCG2. A real SLCO1B1 diplotype. The fluvastatin CYP2C9 arm. |
| Amitriptyline at depression starting doses | CYP2D6, CYP2C19 | Joint table. Some mixed cells are Optional because data are sparse. | Hicks et al. as extracted in document 68. | A stored table with indeterminate blocked. Pain doses excluded. |
| Malignant hyperthermia anesthetic contraindication | RYR1, CACNA1S | Either gene’s pathogenic variant is enough for the FDA contraindication. Not a sum and not a metabolizer score. | FDA section 1 wording is “RYR1 and/or CACNA1S”. CPIC guideline record names both. | Variant identity. A rule that CACNA1S Moderate validity is recorded beside, not instead of, the contraindication. |
| Belzutifan | CYP2C19, UGT2B17 | FDA section 1: poor metabolizers of both genes are the subgroup called out for monitoring of anemia and hypoxia. | FDA snapshot only. | Whether “both” is required for any action, and what a single-gene poor metabolizer means. The table names the both-poor case. It does not define a full grid. No grid is invented. |
| Familial hypercholesterolemia | LDLR, APOB, PCSK9 | Alternative causes. Not an additive score. | ACMG SF v3.3 lists all three. | LDLR and APOB. PCSK9 direction. A person with one pathogenic LDLR allele does not need the other two genes to be “normal” for that allele to count, and a negative PCSK9 test does not clear LDLR. |

## Joint pharmacogenetic facts that are not combinations

| Pair | Why it is not a joint rule |
|---|---|
| HLA-B*57:01 and HLA-B*58:01 | Different drugs. Same gene. Single-allele rules. |
| CYP2D6 codeine and CYP2D6 tramadol | Same gene, same direction of effect, two drugs. Not a second gene. |
| SSRI genes | Document 68 did not find a CPIC grid that multiplies CYP2D6 and CYP2C19 for the SSRIs in the local file. The CPIC SSRI guideline record also names CYP2B6, SLC6A4, and HTR2A. That table was not opened. No four-gene SSRI rule is created. |
| Opioids: CYP2D6, OPRM1, COMT | The guideline record names all three. Only CYP2D6 has a retrieved actionable pattern in prior documents, and even that pattern is drug-specific. OPRM1 and COMT tables were not opened. |
| Beta blockers: CYP2D6 plus ADRB1, ADRB2, ADRA2C, GRK4, GRK5 | The guideline record exists. No cell was read. Not a relationship yet. |
| CYP3A inhibitors with CYP2D6 intermediate or poor metabolizers on eliglustat | Drug–drug–gene. The second factor is a drug, not a gene. Still missing as a condition. |

## Disease relationships that look like panels and are not scores

| Set | Real structure | Forbidden structure |
|---|---|---|
| Lynch: MLH1, MSH2, MSH6, PMS2 | Each gene has its own definitive heterozygous relationship. PMS2 also has a biallelic constitutional mismatch-repair relationship. | A four-gene risk sum. A breast-cancer relationship that ClinGen refuted or disputed. |
| MUTYH | Autosomal recessive polyposis needs two P/LP variants. | A heterozygous “Lynch-like” call. Monoallelic colorectal cancer is Disputed in the row that was read. |
| BRCA1 and BRCA2 | Independent dominant cancer relationships. BRCA2 also causes recessive Fanconi anemia when biallelic. | A panel score. |
| Cardiomyopathy genes | Several genes each sufficient for a phenotype the ACMG table names. Some genes are definitive for one phenotype and limited or disputed for another. | Reporting TTN for hypertrophic cardiomyopathy. Reporting SCN5A for ARVC on the Limited row. |
| HFE plus HJV, HAMP, TFR2, SLC40A1 | Biological possibility, GeneReviews as used in document 69. | A required reflex panel, or a normal call on the untested genes. |
| GBA1 | Biallelic Gaucher disease, and a separate Parkinson association for heterozygous pathogenic alleles. | One relationship that diagnoses Gaucher from one variant. |
| Alpha-thalassemia | HBA1 and HBA2 together determine genotype because deletions remove copies from both genes. | Two independent carrier tests that ignore deletions spanning both. |
| F2 and F5 | Independent clinical risk factors. | A combined thrombosis score. Document 68. |
| Folate genes plus F2 or F5 | Pathway story in the local file. | A thrombosis rule. ACMG 2013 and document 68. |
| GSTM1 null plus GSTT1 null | A literature association about imatinib. | A CPIC phenotype. |
| SOD2, CAT, GPX1, or IL6, TNF, CRP, or FTO and PPARG | Examined in document 68 and not found as formal joint rules. | Any new combination built from co-membership in a parser group. |

## Inheritance as a multi-allele relationship

These are inside one gene and still missing, because the matcher has no zygosity model (document 22):

| Pattern | Example | Required alleles |
|---|---|---|
| Autosomal recessive, two variants | MUTYH polyposis, PAH, HBB sickle cell or beta-thalassemia, GAA, ATP7B, BTD, CYP27A1, RPE65 | Two P/LP. Phase may be unresolved and still reportable under the ACMG SF note, with family testing to resolve phase. That is the paper’s statement. It is not a local rule. |
| Compound heterozygote versus two variants in cis | HFE C282Y/H63D, TPMT *3A, any recessive pair | Phase. Without phase the state is not determined, except where a guideline explicitly allows an unphased pair for a named purpose. |
| Semidominant | LDLR | Heterozygous and homozygous disease differ in severity. The relationship has to say so before anyone writes a sentence. The severity schedule was not copied from a lipid guideline this pass. |
| X-linked, heterozygous reporting is gene-specific | Report heterozygous P/LP for GLA and OTC. Do not report a single heterozygous ABCD1 P/LP. G6PD heterozygotes are not automatically the poor-metabolizer drug phenotype. | Karyotype or sex is an input. It is clinical context, not a guess from the gene name. |
| Dominant with a variant-class filter | TTN truncating only; PCSK9 gain of function for FH; RYR1 anesthetic risk versus myopathy | The second allele is not required, and the wrong variant class must not pass. |

## Assay capability as part of the relationship

A joint rule is invalid when one gene’s result cannot mean what the rule assumes.

| Rule | Assay fact that blocks it |
|---|---|
| Any HLA both-negative row | An assay that does not state the alleles it can call. Document 43: sequence definitions were not retrieved. |
| CYP2D6 plus CYP2C19 amitriptyline | CYP2D6 phenotype indeterminate when copy number or a hybrid is unknown. The joint cell is not selected (document 68). |
| TPMT plus NUDT15 | NUDT15 not on the panel is `partner_gene_missing`. |
| SLCO1B1 plus ABCG2 rosuvastatin | A 521-only SLCO1B1 result does not enter the SLCO1B1 arm. Missing ABCG2 does not enter the ABCG2 arm. |
| RYR1 or CACNA1S contraindication | A gene-level negative from a VCF that did not demonstrate coverage. Document 91. |
| HBA1 and HBA2 | Deletion and triplication alleles need a copy-number method. Exome SNV calls do not define alpha-thalassemia genotype. |
| MT-RNR1 and a nuclear pharmacogene | Mitochondrial sequence is not produced by an exome unless the laboratory validated it. The two results do not arrive from the same default assay. |
| PMS2 Lynch relationship, if later stored | PMS2CL homology. A short-read P/LP that is not disambiguated is not the relationship’s variant input. ACMG 2021, already used in document 91, names PMS2 among loci where long reads are more capable. |

## Conflicts between joint rules

| Topic | Conflict | Disposition |
|---|---|---|
| Thiopurine percentages | CPIC band quoted locally versus DPWG 2026 bands, including a different thioguanine schedule and a leukemia exception | Keep both. Do not average. |
| Warfarin | CPIC algorithm versus DPWG percents | Keep both. Ancestry terms are not interchangeable between them. |
| DPYD compounds | CPIC scores some genotypes DPWG leaves to phenotyping | Already in document 46. A second gene does not resolve it. |
| Sacituzumab and UGT1A1 | FDA section 1 monitor; DPWG monitor without pre-emptive reduction for *28/*28 | Compatible at the level read. Not a license to reduce the dose in GenomIQ text. |
| CACNA1S | ClinGen Moderate versus FDA contraindication | Store both evidence types. Do not let the validity grade delete the label, or the label upgrade the validity grade. |

## What a future rule engine would still have to refuse

- Filling a missing partner with normal, reference, or negative.
- Adding phenotype words across genes (“intermediate plus intermediate equals poor”).
- Treating co-location in group 7 or group 1 as interaction evidence.
- Emitting a recommendation from a pathway edge.
- Using a tumor variant and a germline variant of the same symbol as one diplotype.

Those refusals are the relationship. They are not implemented here.
