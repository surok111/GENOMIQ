# 114. Missing gene–disease relationships

Accessed 23 November 2026. Research only. A relationship is recorded here only when a validity source or a guideline table was opened. An association in the local literature rows is not upgraded. No relationship is a clinical recommendation.

## Evidence types, kept separate

| Type | What may be said | What may not be said |
|---|---|---|
| Molecular mechanism | The gene product participates in a pathway. | That a genotype causes a diagnosis. |
| Functional evidence | An allele changes activity in an assay that was actually read. | That the activity change is a disease. |
| Statistical association | A literature row reports a direction of effect. | That the row is a clinical rule. |
| Clinical association | A disease name appears in a sourced gene–disease curation or in ACMG Table 1. | A screening schedule or a treatment order. |
| Formal guideline rule | CPIC, DPWG, or ACMG states who is reported and under what zygosity. | A local sentence that cites the guideline but changes the zygosity or the drug. |
| Regulatory statement | The FDA table states a subgroup and an effect. | Section 3 pharmacokinetic text restated as a safety action. |

## Existing genes whose disease content is not a relationship

The 567 literature rows and the disease words in genotype cells are unstructured. Document 22. The following are the disease-shaped claims that are easy to misread, with the external relationship that was actually opened.

### HFE and hemochromatosis type 1

- External relationship: ClinGen, MONDO:0021001, autosomal recessive, Definitive, 27 June 2025, General Inborn Errors of Metabolism GCEP.
- Reporting relationship, narrower: ACMG SF v3.3 Table 1, hereditary hemochromatosis MIM 235200, autosomal recessive, variants to report stated as HFE p.C282Y homozygotes only. Footnote j gives the transcript NM_000410.3. The paper’s general note says recessive secondary-finding genes need two pathogenic or likely pathogenic variants even when phase is undetermined. The HFE cell is narrower than that general note: only p.C282Y homozygotes. The separate footnote that a single heterozygous pathogenic or likely pathogenic variant is not reported belongs to the ABCD1 row, not to HFE.
- Local content: genotype labels and a heterozygote sentence document 57 marked as not matching GeneReviews NBK1440.
- Missing: the validity record, the transcript, the homozygote-only reporting limit, penetrance, and the separation between genotype and iron studies. Document 69: clinical class still needs iron studies. HJV, HAMP, TFR2, and SLC40A1 are not a joint score.
- Not the same relationship: p.His63Asp homozygosity or C282Y/H63D as a secondary finding.

### PCSK9 and familial hypercholesterolemia

- External: ClinGen MONDO:0011369, autosomal dominant, Definitive, 14 November 2018. ACMG SF v3.3 lists PCSK9 with LDLR and APOB, all P/LP.
- Local: loss-of-function and gain-of-function words in lipid prose. Direction reverses the phenotype.
- Missing: variant-class rule (gain of function is the hypercholesterolemia relationship ACMG is pointing at; loss of function is a different lipid effect). LDLR and APOB relationships are absent, so “familial hypercholesterolemia genes” are not represented by PCSK9 alone.
- Mechanism is not the reporting rule.

### TP53 and Li-Fraumeni syndrome

- External: ACMG SF v3.3, MIM 151623, autosomal dominant, all P/LP. VUS are not reported, per the table note.
- Local: a group 8 risk label. Not this relationship.
- Missing: the entire gene–disease object, germline-versus-somatic flag, and any VCEP specification. The TP53 VCEP is named on the ClinGen statistics page read 23 November 2026. Its variant rules were not downloaded.
- A common polymorphism is a statistical association at most. It is not Li-Fraumeni.

### F2 and F5

Two relationships each, both ClinGen Definitive, Hemostasis/Thrombosis GCEP:

| Gene | Relationship | MOI | Date |
|---|---|---|---|
| F5 | Thrombophilia due to activated protein C resistance, MONDO:0008560 | AD | 30 September 2019 |
| F5 | Congenital factor V deficiency, MONDO:0009210 | AR | 25 March 2020 |
| F2 | Thrombophilia due to thrombin defect, MONDO:0008559 | AD | 24 June 2020 |
| F2 | Congenital prothrombin deficiency, MONDO:0013361 | AR | 24 June 2020 |

Local rows implement only the common risk alleles of the thrombosis relationships, as text. Deficiency is missing. Penetrance and the interaction with estrogen-containing contraception are clinical context. Document 68 found no combined genotype score. Family history is not a gene.

### APOE

- Isoform assignment is a genotype fact when phase is known. Document 57.
- Alzheimer disease and LDL-C differences are associations in local text. No ClinGen Alzheimer row for APOE was matched in this pass. None is asserted.
- The FDA section 1 statements about ε4/ε4 and ARIA are regulatory drug relationships. They are recorded in document 115, not as a disease diagnosis.
- Missing disease dimensions: no validity record, no penetrance, no statement that ε4 is a risk allele rather than a deterministic diagnosis. That limit is required before any disease sentence is structured.

### Folate genes and thrombosis

MTHFR, MTR, MTRR, MTHFD1, AHCY, and CBS share a pathway. That is a mechanism. ACMG 2013, already cited in documents 24 and 68, recommends against MTHFR polymorphism testing as a thrombophilia or pregnancy-loss test. The local interaction table’s thrombosis sum is `insufficient_evidence` in document 68. No gene–disease relationship is added for “MTHFR TT causes thrombosis.”

CBS as classic homocystinuria was not opened. It is not inferred from the 844ins68 nickname.

### Other local disease words

LPL familial chylomicronemia, VDR rickets, AHCY deficiency, and FUT2-associated infection resistance remain prose. No ClinGen row for them was matched. They are not promoted and not denied. The gap is an unopened validity source.

## Relationships present in sources and absent from GenomIQ

### ACMG SF v3.3 Table 1

Eighty-four gene–disease rows, of which HFE, PCSK9, and TP53 collide with existing symbols and are still missing as relationships. The other rows are missing genes and missing relationships. The table’s own limits are part of the relationship:

- dominant: one P or LP variant;
- recessive: two P and/or LP variants;
- TTN: truncating variants only, for the dilated-cardiomyopathy secondary finding;
- HFE: p.C282Y homozygotes only;
- LDLR: semidominant, which is not the same phrase as autosomal dominant;
- GLA and OTC: include heterozygous P/LP;
- ABCD1: do not report a single heterozygous P/LP;
- LMNA: cardiac phenotype filter in the footnote;
- RYR1 on the SF list: malignant hyperthermia, not a blanket myopathy return. The v3.3 introduction states that the ClinGen SF page is intended to show this split. The page’s live allele guidance was not separately downloaded.

Penetrance is part of the relationship and is explicitly incomplete. The paper says penetrance without family history is likely lower, and unbiased estimates are lacking for most conditions. A relationship record that invents a percent would be false precision.

### ClinGen rows that narrow or split an ACMG line

These were read in the 19 November 2026 download. They are additional relationships or explicit non-relationships.

| Gene | Extra or narrower relationship | Classification |
|---|---|---|
| BRCA2 | Fanconi anemia complementation group D1, AR | Definitive, 2019. Biallelic. Not the cancer-predisposition heterozygote. |
| MLH1, MSH2, MSH6, PMS2 | Constitutional mismatch-repair deficiency, AR, where matched | Definitive for the Lynch genes whose AR rows were opened (MLH1, MSH2, MSH6, PMS2). |
| MLH1, MSH2 | Hereditary breast carcinoma | Refuted. |
| MSH6, PMS2 | Hereditary breast carcinoma | Disputed. |
| MUTYH | FAP2, AR | Definitive. |
| MUTYH | Monoallelic colorectal cancer; breast; ovarian | Disputed or Refuted, 2023. Monoallelic MUTYH is not a second SF relationship. |
| APC | Gastric adenocarcinoma and proximal polyposis | Definitive, separate from classic FAP. |
| APOB | Familial hypobetalipoproteinemia, semidominant | Definitive. Opposite direction from FH. |
| KCNQ1 | Jervell and Lange-Nielsen, AR | Definitive. Includes hearing loss. |
| SCN5A | Dilated cardiomyopathy | Definitive, 4 March 2026. |
| SCN5A | ARVC | Limited. Not a reportable relationship on this evidence. |
| SCN5A | Congenital heart disease | Disputed. |
| MYBPC3 | HCM | Definitive. ARVC and congenital heart disease Limited. |
| TTN | Dilated cardiomyopathy | Definitive. HCM Limited. ARVC Disputed. |
| RYR1 | Myopathy, AD and AR | Definitive, separate from malignant hyperthermia. |
| CACNA1S | Malignant hyperthermia susceptibility 5 | Moderate. FDA and ACMG still name the gene for the anesthetic risk. Validity grade and regulatory contraindication are different types. |
| GBA1 | Gaucher disease, AR, and Parkinson disease, AD | Both Definitive. A carrier is not a Gaucher patient. Parkinson risk is not a Mendelian diagnosis of Gaucher. |
| HBB | Beta-thalassemia AR, sickle cell disease AR, and three dominant hemoglobin diseases | All Definitive in the rows opened. |
| HBA1, HBA2 | Alpha-thalassemia spectrum, AR | Definitive. Methemoglobinemia rows are Limited and are not the candidate relationship. |
| F8, F9 | Hemophilia A and B, X-linked | Definitive. F9 thrombophilia is Limited and is excluded. |
| G6PD | Deficiency and nonspherocytic hemolytic anemia, X-linked | Definitive. Drug hemolysis is the pharmacogenetic relationship in document 115. |
| PAH | Phenylketonuria, AR | Definitive. |
| MT-RNR1 | “Mitochondrial disease,” mitochondrial inheritance | Definitive, broad label. The pharmacogenetic relationship is m.1555A>G, which this disease label does not specify. |

### Long-QT genes that are non-relationships

ClinGen Long QT GCEP rows opened this pass classify AKAP9, ANK2, KCNE2, KCNJ5, SCN4B, and SNTA1 as Disputed for long QT, and KCNE1, KCNJ2, and CAV3 as Limited. CACNA1C is Moderate. These are missing on purpose. They are not gaps to fill.

### Cancer genes often tested and not added

ATM, CHEK2, CDH1, RAD51C, RAD51D, and BRIP1 had no row opened this pass and are not on ACMG SF v3.3 Table 1. No relationship is created for them. PALB2 is on the ACMG table. That is the relationship. A ClinGen assertion line for PALB2 was not in the match set.

## Phenotype specificity that the relationship must carry

| Situation | Required specificity |
|---|---|
| One gene, two inheritances | BRCA2 cancer versus Fanconi; KCNQ1 long QT versus Jervell and Lange-Nielsen; RYR1 anesthesia versus myopathy; F5 Leiden versus factor V deficiency; GBA1 Gaucher versus Parkinson. |
| One gene, opposite directions | PCSK9 gain versus loss; APOB hypercholesterolemia versus hypobetalipoproteinemia. |
| Age and treatability | ACMG added ABCD1 and CYP27A1 because treatment is time-dependent. The relationship includes that the finding is actionable in the paper’s sense. It does not include a protocol. |
| Variable expressivity | ADA2 was deferred by ACMG for this reason. Not added. |
| Incomplete penetrance | Stated as unknown for most SF genes. A relationship without a penetrance field is honest. A relationship with a made-up penetrance is not. |
| Sex and karyotype | ABCD1, GLA, OTC, G6PD, F8, F9. Heterozygous reporting is gene-specific. Copying the GLA rule onto ABCD1 contradicts the paper. |

## Laboratory consequence of a missing relationship

Without the relationship, a later exome pipeline can only do one of two unsafe things: ignore a P/LP in a gene the laboratory community already returns, or attach the local prose (TP53 polymorphism, PCSK9 lipid sentence, HFE “no risk”) to a variant class the prose was not about. Both are reasons to store the relationship before storing more disease names.

The relationship still does not interpret a variant. Variant classification stays outside, in a VCEP or in ClinVar, and was not imported.
