# 111. New gene candidates

Accessed 23 November 2026. Research only. A candidate is a gene or locus that is not one of the 44 records and that a laboratory source already treats as clinically established. A paper-level association is not a candidate. No gene is added to `data/`.

## Selection rule

A gene is listed only if at least one of these was opened:

- the CPIC guideline catalog in `research/sources/cpic_guidelines.json`, retrieved with the 23 November 2026 API extracts;
- the FDA Table of Pharmacogenetic Associations snapshot `research/sources/fda_pgx_associations_2026-11-23.md`;
- ACMG SF v3.3, Lee et al., Genetics in Medicine 2025;27(8):101454, PMC full text read this pass (final edited form dated 23 June 2025; Board approval 24 February 2025);
- a row in the ClinGen gene–disease validity download opened this pass (file header date 19 November 2026);
- the KNMP pharmacogenetics page fetched this pass (page states it was last updated 23 April 2026), used only for which background-information PDFs are offered, not for recommendation text;
- the DPWG thiopurine paper, Coenen et al., European Journal of Human Genetics 2026;34:152–160, introduction and abstract read;
- the DPWG UGT1A1–sacituzumab govitecan risk-analysis text read this pass.

PharmVar was not opened. It returned HTTP 401 earlier on 23 November 2026. gnomAD, OMIM pages, GeneReviews pages, and NCCN were not opened in this pass. MIM numbers below are the identifiers printed in the ACMG table. They are not OMIM consultations.

Genes are grouped so that one clinical rule is not proposed twice under two names. Document 118 assigns tiers. This list does not.

## A. Pharmacogenomics

### A1. Required for a rule the current panel already starts

These are not new medical ideas. Documents 67–69 already showed that a current recommendation is incomplete without them.

| Gene or locus | Why it is a candidate | Source opened | What the source supports | What it does not support |
|---|---|---|---|---|
| NUDT15 | Thiopurine dose with TPMT. Azathioprine, mercaptopurine, thioguanine. | CPIC guideline record “TPMT, NUDT15 and Thiopurines”. FDA section 1, same three drugs, intermediate or poor metabolizers of either gene, and a stronger reduction when both are intermediate. DPWG paper above: genotyping both genes is classified essential before initiation. The dose percents in that paper are DPWG’s, not CPIC’s. | A second phenotype, then a joint dose table. | A combined metabolizer name. A normal NUDT15 call when the gene was not tested. |
| HLA-A | Carbamazepine table cells that name *31:01. | CPIC record “HLA-A, HLA-B and Carbamazepine and Oxcarbazepine”. FDA section 2, not section 1: *31:01 and severe skin reactions. | Carrier status at the resolution the guideline uses. | A phenytoin rule. Karnes 2020, already used in document 68, did not put *31:01 in the phenytoin sequence. |
| ABCG2 | Rosuvastatin function from rs2231142. | CPIC record “SLCO1B1, ABCG2, CYP2C9, and Statins”. The 2022 article was read in document 67, not re-copied here. | A transporter phenotype for rosuvastatin. | An atorvastatin recommendation. The same article gives none. An SLCO1B1 result does not fill ABCG2. |
| CYP4F2 | Warfarin adjustment when *3 (rs2108622) is known. | CPIC record “CYP2C9, VKORC1, CYP4F2 and Warfarin”. FDA section 1: V433M carriers may affect dose; monitor INR. | An optional algorithm input. | A requirement to genotype everyone, and a default of *1/*1 when the result is missing. |

rs12777823 stays a variant, not a gene. It sits in the CYP2C cluster. Document 67. Adding CYP2C18 because the SNP is nearby would be a duplicate under another name.

### A2. Separate CPIC or FDA rules, not partners of a current row

| Gene | Clinical question | Source opened | Limit of this pass |
|---|---|---|---|
| G6PD | X-linked enzyme deficiency with drug-dependent hemolysis. | CPIC record id 100-series entry name “G6PD”, ClinPGx guideline PA166251450, catalog version 68. ClinGen General Inborn Errors of Metabolism GCEP: G6PD deficiency MONDO:0005775 and nonspherocytic hemolytic anemia MONDO:0010480, both Definitive, X-linked, SOP9, classified 23 June 2023. | The CPIC drug table was not opened. The FDA snapshot’s sections 1–3 do not name G6PD. That is a gap in the snapshot, not a claim that no label mentions G6PD. |
| RYR1 | Malignant hyperthermia susceptibility, and separately congenital myopathy. | CPIC record “RYR1, CACNA1S and Volatile anesthetic agents and Succinylcholine”. FDA section 1 contraindicates desflurane, isoflurane, sevoflurane, and succinylcholine in pathogenic-variant carriers of RYR1 and/or CACNA1S. ClinGen: malignant hyperthermia susceptibility 1, Definitive, AD, 25 November 2020. RYR1-related myopathy Definitive for both AD and AR (2020). ACMG SF v3.3 Table 1 reports P/LP for malignant hyperthermia, not as a substitute for the myopathy interpretation. | The CPIC recommendation table was not re-read. Myopathy and malignant hyperthermia are two relationships. ACMG’s own ClinGen page note, quoted in the v3.3 paper, says RYR1 P/LP are for malignant hyperthermia and not automatically for congenital myopathy in the secondary-finding use. |
| CACNA1S | Same anesthetic contraindication. | Same CPIC record and same FDA rows. ACMG SF v3.3 Table 1 includes it for malignant hyperthermia. ClinGen: malignant hyperthermia susceptibility 5, Moderate, AD, 26 April 2023. | Moderate validity is not a reason to delete the FDA contraindication, and it is not a reason to treat CACNA1S as equal to RYR1. The two evidence types stay separate. |
| MT-RNR1 | Aminoglycoside ototoxicity, m.1555A>G. | CPIC record “MT-RNR1 and Aminoglycosides”. FDA section 1, updated in the snapshot’s 10 September 2026 note, names amikacin, gentamicin, neomycin, plazomicin, streptomycin, and tobramycin: consider alternatives in m.1555A>G carriers. ClinGen mitochondrial GCEP: MT-RNR1 and “mitochondrial disease” MONDO:0044970, Definitive, mitochondrial inheritance, 4 March 2024. | The ClinGen disease label is broad. It does not by itself specify the pharmacogenetic variant. The FDA row that was read specifies m.1555A>G, not every MT-RNR1 variant. |
| CYP3A5 | Tacrolimus concentration. | CPIC record “CYP3A5 and Tacrolimus”. FDA section 1: intermediate or normal metabolizers have lower concentrations and may need trough-guided adjustment. | Expresser versus non-expresser is the usual phenotype language. The allele table was not opened. CYP3A4 is not this gene. |
| CYP2B6 | Efavirenz, and a separate methadone guideline record. | CPIC records “CYP2B6 and efavirenz” and “CYP2B6 and methadone”. FDA section 2, not section 1: efavirenz poor metabolizers, higher concentrations and neurotoxicity / QT. | Section 2 is not a management recommendation in the FDA table’s own ranking. The methadone recommendation text was not opened. |
| UGT1A1 | Drug-specific, not one phenotype for every substrate. | CPIC record “UGT1A1 and Atazanavir” only. FDA section 1 names belinostat, irinotecan, and sacituzumab govitecan-hziy, each with its own affected subgroup. DPWG risk analysis read this pass: for sacituzumab govitecan, action is close monitoring for *28/*28 and PM OTHER, and no adjustment for *1/*28 or IM OTHER. Decision date in that file: 27 January 2025 for the genotype rows inspected. | Atazanavir guidance was not opened. FDA section 3 pharmacokinetic-only rows (dolutegravir, raltegravir) must not be stored as dose changes. *28 is a TA repeat, not a simple SNV. |
| CFTR | Ivacaftor response is variant-specific. | CPIC record “CFTR and Ivacaftor”, genes: CFTR only. | This is not a metabolizer gene. The eligible-variant list was not opened. Cystic-fibrosis gene–disease validity was not in the ClinGen rows matched this pass. Absence from that match is a retrieval gap, not a refutation. |
| IFNL3 | Peginterferon-based regimens. | CPIC record “IFNL3 and Peginterferon-alpha-based Regimens”. | IFNL4 is a neighboring gene with a CPIC gene page in the gene catalog and is not the gene on this guideline record. Current hepatitis C regimens are not this guideline. The recommendation table was not opened. Kept as a historical guideline gene, not as a priority add. |
| BCHE | Succinylcholine and mivacurium, prolonged paralysis. | FDA section 1 for both drugs: avoid in poor metabolizers. BCHE is in the CPIC gene catalog extract and is not in the 30-guideline list. | No CPIC guideline record was retrieved. Allele names were not opened. Butyrylcholinesterase activity can also be a laboratory phenotype. Genotype does not replace that when the assay is incomplete. |

### A3. Guideline records that were not promoted

The CPIC catalog also names these genes inside guideline titles: ADRB1, ADRB2, ADRA2C, GRK4, GRK5, SLC6A4, HTR2A, OPRM1, and COMT beside CYP2D6 for opioids. COMT is already one of the 44, as a nutrigenetic record, not as an opioid rule.

Their recommendation tables were not opened. CPIC has published “no recommendation” outcomes for genes it still lists. This pass does not convert a title into a dosing gene. They stay off the candidate list until those tables are read. Document 118 places that unread set in Tier 4.

KNMP’s background-information list, page fetched this pass, also offers CYP1A2, CYP3A4, and MTHFR PDFs. CYP1A2 and MTHFR are already records. CYP3A4 has no CPIC statin recommendation in the text document 67 read. The KNMP recommendation spreadsheet was not downloaded. CYP3A4 is not added on the strength of a PDF link.

### A4. FDA rows that are real and still not gene additions

| Item | Disposition |
|---|---|
| UGT2B17 with CYP2C19 for belzutifan, FDA section 1 | A copy-number gene. Not a CPIC guideline in the retrieved list. Candidate only as a label-backed interaction, after an allele and assay definition exist. Not a metabolizer to invent. |
| ALDH2 *2 and ethanol, FDA section 2 | Established flush mechanism. Section 2 is not a therapeutic-management row. Not a prescribing gene for this knowledge base. |
| HLA-DQA1 *02:01 and HLA-DRB1 *07:01 with lapatinib, FDA section 2 | HLA-DRB1 is already a record and is not this rule. HLA-DQA1 would be a new locus. The row says monitor liver tests regardless of genotype. That sentence blocks any “genotype replaces monitoring” rule. |
| Nonspecific NAT for isoniazid, procainamide, sulfasalazine, hydralazine | FDA does not name NAT2 versus NAT1 in those rows. NAT2 is already a record. The nonspecific label must not be copied onto NAT2 as if the FDA had named it. Amifampridine in section 1 does name NAT2. |

## B. Rare disease and Mendelian genetics

The defensible minimum for a future exome or genome interpretation aid is ACMG SF v3.3 Table 1: 84 genes, described by the paper as a minimum list for opportunistic secondary findings, not a diagnostic panel and not population screening. Penetrance in people without a family history is expected to be lower than estimates from clinic cohorts. The paper says that explicitly. Variants of uncertain significance are not reported. Recessive genes need two P/LP variants. TTN is truncating variants only. HFE is p.C282Y homozygotes only, transcript NM_000410.3. LMNA has a cardiac-phenotype filter stated in footnote e. ABCD1 heterozygous females are not reported.

Counted from that table:

| Group in Table 1 | Genes | Inheritance pattern the table states |
|---|---|---|
| Cancer predisposition | 28 | Almost all autosomal dominant, all P/LP. MUTYH is autosomal recessive, two variants. |
| Cardiovascular | 41 | Mostly autosomal dominant. CASQ2 and TRDN are recessive (two variants). LDLR is semidominant. TTN truncating only. |
| Inborn errors | 7 | BTD, CYP27A1, GAA recessive (two variants). GLA and OTC report hemizygous, heterozygous, and homozygous P/LP. HFE restricted as above. ABCD1 does not report a single heterozygous P/LP. |
| Other phenotypes | 8 | RYR1, CACNA1S, ACVRL1, ENG, TTR, HNF1A dominant. RPE65 and ATP7B recessive (two variants). |

Overlap with the 44, which must not be re-added:

- HFE, PCSK9, and TP53 already have records. The SF relationship is missing. See document 114. They are not new genes.
- RYR1 and CACNA1S are new and are also pharmacogenes. One future record would have to carry both extensions. Document 106 forbids collapsing them into one phenotype.

The other 79 SF genes are new. Writing 79 essays now would duplicate the ACMG table and would still lack transcripts, variant classes, and assay intervals. The candidate unit is the gene–disease pair in Table 1, with the variant rule in the last column, not a free-text disease list.

Genes the same paper considered and did not add: GCK, RUNX1, SLC4A1. ADA2 was deferred for lack of penetrance data in genomically ascertained people. Those four are explicit non-candidates for a secondary-finding set. GCK can still matter in a diabetes clinic. That use is indication-based testing, which the paper distinguishes from secondary findings.

## C. Cancer, germline and somatic kept apart

### Germline predisposition

The 28 ACMG SF cancer genes are the Tier-relevant germline set. ClinGen Hereditary Cancer GCEP rows opened in the 19 November 2026 download agree on the core relationships that were matched, and they also show relationships that must not be copied:

| Gene | Relationship matched | Classification and date | Do not copy |
|---|---|---|---|
| BRCA1 | BRCA1-related cancer predisposition, AD, MONDO:0700268 | Definitive, 29 August 2024, SOP10 | — |
| BRCA2 | BRCA2-related cancer predisposition, AD | Definitive, 29 August 2024 | Fanconi anemia, AR, is a second definitive relationship (2019), biallelic. |
| MLH1, MSH2, MSH6, PMS2 | Lynch syndrome, AD | Definitive (2022–2023) | Hereditary breast carcinoma: MLH1 refuted, MSH2 refuted, MSH6 disputed, PMS2 disputed, dates in 2023. |
| PMS2 | Constitutional mismatch-repair deficiency (mismatch repair cancer syndrome 1), AR | Definitive, 30 December 2022 | Biallelic. Not the Lynch heterozygous state. |
| APC | Classic or attenuated familial adenomatous polyposis, AD | Definitive, 20 June 2022 | Gastric adenocarcinoma and proximal polyposis is a second definitive APC relationship. |
| MUTYH | Familial adenomatous polyposis 2, AR | Definitive, 20 June 2022 | Monoallelic colorectal cancer is Disputed. Breast and ovarian claims are Disputed or Refuted. |
| PTEN | PTEN hamartoma tumor syndrome, AD | Definitive, 5 April 2024 | — |

EPCAM deletions can silence MSH2. EPCAM is not an ACMG SF row in Table 1. It is not added as a separate cancer gene here. A future Lynch interpretation that ignores EPCAM 3′ deletions will miss one mechanism. That is an assay note in document 117, not a second validity claim this pass did not retrieve.

PALB2 is on the SF list. A separate ClinGen row for PALB2 was not pulled in the match set. The ACMG line stands. ATM, CHEK2, RAD51C, RAD51D, BRIP1, and CDH1 are genes many cancer panels include. They are not on the v3.3 table that was read. They are not candidates in this document. A later pass can read their ClinGen and NCCN rows. This pass did not.

### Somatic variants and tumor biomarkers

No somatic gene is proposed. Tumor interpretation needs allele fraction, specimen type, and a therapy label. Those are not germline objects. TP53, BRCA1, and BRCA2 will appear in both worlds. A somatic hit is not a secondary finding, and a germline P/LP is not a tumor biomarker.

### Pharmacogenomic relevance inside cancer genes

DPYD is already the fluoropyrimidine gene. UGT1A1 is the irinotecan and sacituzumab candidate above. TPMT and NUDT15 are the thiopurine pair. Those are germline pharmacogenes that happen to be used in oncology. They are not hereditary-cancer predisposition genes.

### Surveillance

ACMG states that the list exists because established interventions can reduce morbidity. This document does not copy screening schedules. A gene–disease pair is not a surveillance protocol.

## D. Cardiovascular and hematologic genetics

### Familial hypercholesterolemia

ACMG SF v3.3: LDLR semidominant (MIM 143890), APOB autosomal dominant (MIM 144010), PCSK9 autosomal dominant (MIM 603776), all P/LP. ClinGen rows opened: LDLR familial hypercholesterolemia 1, semidominant, Definitive, 24 February 2021; PCSK9 autosomal dominant hypercholesterolemia 3, Definitive, 14 November 2018. APOB in the matched rows was familial hypobetalipoproteinemia, semidominant, Definitive, 26 February 2020. That is the opposite lipid direction from familial hypercholesterolemia. The FH relationship for APOB is in the ACMG table. The hypobetalipoproteinemia relationship is a second disease and must not be merged with it. LDLR and APOB are new. PCSK9 is not new; its FH reporting rule is missing.

### Cardiomyopathy, arrhythmia, aortopathy

Use the ACMG table as the candidate list, with these ClinGen checks that change how a gene may be described:

| Finding in the download | Consequence |
|---|---|
| KCNQ1 long QT, AD, Definitive, 25 September 2018. KCNH2 long QT, AD, Definitive, same date. CALM1, CALM2, CALM3 long QT, Definitive, 25 September 2018. | These four match the SF list. |
| KCNQ1 Jervell and Lange-Nielsen, AR, Definitive, hearing-loss GCEP, 19 December 2017. | Biallelic. Deafness plus arrhythmia. Not the heterozygous long-QT rule. |
| KCNE1 long QT Limited; KCNE2, AKAP9, ANK2, KCNJ5, SCN4B, SNTA1 Disputed; KCNJ2 and CAV3 Limited; CACNA1C Moderate. | Historical long-QT panel genes. Not SF genes. Not candidates. |
| SCN5A rows matched: ARVC Limited (2019), congenital heart disease Disputed (9 December 2024), dilated cardiomyopathy Definitive (4 March 2026). No long-QT or Brugada row was in the matched extract. | ACMG Table 1 still lists SCN5A for long QT type 3 and Brugada, all P/LP. The missing ClinGen row is not treated as a refutation. It is a hole in what this pass matched. |
| MYBPC3 hypertrophic cardiomyopathy Definitive, 7 October 2021. MYBPC3 ARVC and congenital heart disease both Limited. | Report the definitive relationship only. |
| TTN dilated cardiomyopathy Definitive, 4 March 2026. TTN hypertrophic cardiomyopathy Limited. TTN ARVC Disputed, 28 October 2025. | Matches the ACMG limit to truncating variants for the secondary-finding use. Do not report TTN for HCM or ARVC from these rows. |
| PLN ARVC Moderate, 17 December 2020. ACMG added PLN in v3.3 for dilated cardiomyopathy, with an ARVC footnote. | Moderate ARVC validity does not expand the SF rule beyond the paper’s variant instruction. |
| FBN1 familial thoracic aortic aneurysm, Definitive, 23 January 2017, older SOP. FBN1 Shprintzen-Goldberg Disputed, 2021. | Aortopathy is the relationship. The disputed syndrome is not added. |

### Thrombophilia versus clotting-factor deficiency

F2 and F5 are already records. ClinGen Hemostasis/Thrombosis GCEP, opened this pass: F5 activated protein C resistance, AD, Definitive, 30 September 2019, and factor V deficiency, AR, Definitive, 25 March 2020. F2 thrombin-defect thrombophilia, AD, Definitive, 24 June 2020, and prothrombin deficiency, AR, Definitive, same day. The local rows are the thrombosis-risk variants. They are not the deficiency diseases. F8 hemophilia A, X-linked, Definitive, 24 July 2019, and F9 hemophilia B, X-linked, Definitive, 22 May 2019, are new genes. F9 X-linked thrombophilia is Limited, 6 November 2023, and is not a candidate relationship.

### Hemoglobin

ClinGen rows opened:

- HBB beta-thalassemia, AR, Definitive, 26 April 2023.
- HBB sickle cell disease and related diseases, AR, Definitive, 23 August 2023. The disease label in the file still says “obsolete” in the text string. The classification is Definitive. The label problem is recorded, not repaired.
- HBB dominant beta-thalassemia, hemoglobin M, unstable hemoglobin, and familial erythrocytosis 6, all Definitive.
- HBA1-related alpha-thalassemia spectrum, AR, Definitive, 27 September 2024.
- HBA2-related alpha-thalassemia spectrum, AR, Definitive, 28 June 2023.
- HBA1 and HBA2 methemoglobinemia are Limited. Those are not the thalassemia candidates.

Structural alleles, deletions, and HbS versus HbC versus beta-thalassemia alleles are not defined in this pass. The genes are candidates for a disease extension. They are not pharmacogenes.

### Iron

HFE is existing. Non-HFE iron genes remain the biological caveats in document 69. No joint algorithm was read. They are not promoted.

## E. Metabolic and endocrine genetics

Candidates with a row or a guideline that was opened:

| Gene | Relationship | Why it is in scope for a laboratory |
|---|---|---|
| G6PD | Deficiency, and drug hemolysis | Both a disease and a drug-safety gene. X-linked. Heterozygous calls are not automatic deficiency. |
| CFTR | Ivacaftor guideline gene | Variant-level drug eligibility. Disease interpretation is a second product decision. |
| BTD, CYP27A1, GAA, GLA, OTC, ABCD1, ATP7B, HNF1A, RPE65 | ACMG SF v3.3 | Actionable secondary findings. CYP27A1 and ABCD1 were added in v3.3. Treatment windows are time-sensitive; the paper says so. This document does not prescribe the treatment. |
| PAH | Phenylketonuria, AR, Definitive, Aminoacidopathy GCEP, 24 April 2020, MONDO:0009861 | Standard monogenic metabolic gene. Not on the SF list that was read. The paper says SF usually does not repeat newborn-screening genes unless a gap remains, as with ABCD1. PAH is a diagnostic-panel candidate, not an SF candidate, on the evidence read. |

Endocrine genes beyond HNF1A were not added. GCK was refused by ACMG for the SF list. VDR is already a narrative record.

## F. Neurological and neurodevelopmental genetics

| Candidate | What was opened | Boundary |
|---|---|---|
| RYR1 myopathy | ClinGen Definitive, AD and AR | Separate from malignant hyperthermia. |
| GBA1 (HGNC:4177; legacy symbol GBA) | Gaucher disease, AR, Definitive, 24 June 2020. Parkinson disease, AD, Definitive, Parkinson’s GCEP, 3 May 2022. | Two relationships. A heterozygous Gaucher allele is not a Gaucher diagnosis. Parkinson risk is not Gaucher disease. Pseudogene GBAP1 makes short-read calls unsafe. Not one of the 44. |
| Repeat-expansion loci (HTT, FMR1, DMPK, C9orf72, and the dominant ataxias) | No primary review was opened this pass. | Named only so they are not forgotten. They are not approved candidates. Document 118 Tier 3 holds them until a source is read. An ordinary VCF does not detect them (document 91). |
| Epilepsy and neurodevelopmental syndrome panels | Not extracted gene by gene. | ClinGen has an epilepsy expert panel and an intellectual-disability panel. The statistics page lists them. Individual assertions were not selected. No gene from those panels is proposed. |

APOE remains an existing gene. Its Alzheimer association and the FDA amyloid-antibody rows are missing relationships, not a new gene. See document 115.

## G. Other domains a laboratory actually runs

| Domain | Candidate stance | Why it fits or does not |
|---|---|---|
| HLA as a typing system | HLA-A is the only new HLA gene proposed, and only for *31:01 in the carbamazepine rule. | Full HLA typing is a different assay and a different nomenclature (IPD-IMGT/HLA). Document 43 did not retrieve allele sequences. Expanding to every HLA locus would duplicate HLA-B and HLA-DRB1 under a broader name without definitions. |
| Mitochondrial disease beyond MT-RNR1 | Not proposed as a gene list. | MT-RNR1 is the pharmacogenetic locus that was sourced. A mitochondrial panel needs heteroplasmy thresholds and a mtDNA reference. Those were not retrieved. |
| Newborn screening disorders not already on SF | PAH is the one metabolic example with a ClinGen row opened. | The rest were not enumerated. Enumeration without a source would be a catalog, not a finding. |
| Identity, ancestry, and polygenic risk | Not in scope. | Document 106. No score was retrieved. |
| Somatic oncology | Not in scope for this knowledge base. | Different specimen, different variant fraction, different evidence. |

## Alias and duplication check

| Apparent gap | Resolution |
|---|---|
| LCT missing | Present as MCM6 / LCT. |
| DPD versus DPYD | Same gene. KNMP says DPD. The record is DPYD. |
| GBA versus GBA1 | One gene, HGNC:4177. Use GBA1 and keep GBA as a legacy symbol. Do not create both. |
| HBA versus HBA1 and HBA2 | Two genes. Both have definitive alpha-thalassemia rows. Deletions can remove one or both. They are not aliases. |
| IFNL3 versus IFNL4 | Different genes. Only IFNL3 is on the peginterferon guideline record. |
| CYP3A4 versus CYP3A5 | Different genes. Tacrolimus CPIC record names CYP3A5. |
| HLA-B\*57:01 and HLA-B\*58:01 | Alleles of a gene that already exists. Not new genes. |
| NUDT15 “mentioned in TPMT” | Mentioned, not stored. It is a candidate precisely because the mention is not a record. |
| rs12777823 | Variant, not a gene. |
| PMS2CL | Pseudogene. A PMS2 candidate has to name it as an assay hazard, not as a second disease gene. |
| CYP2D6, CYP2D7, CYP2D8 | Already the reason CYP2D6 structural alleles are undefined. Not new pharmacogenes. |
| EPCAM | Possible Lynch mechanism by promoter deletion. Not added as a disease gene this pass. |

## Count, deliberately small

Promoted as knowledge the current pharmacogenomic product cannot finish without: NUDT15, HLA-A, ABCG2, CYP4F2.

Promoted as separate, sourced pharmacogenetic or anesthetic genes: G6PD, RYR1, CACNA1S, MT-RNR1, CYP3A5, CYP2B6, UGT1A1, BCHE, CFTR.

Held as historical or unread: IFNL3, the beta-blocker genes, SLC6A4, HTR2A, OPRM1, and the opioid use of COMT.

Promoted as a future disease-interpretation set, not as 79 new essays: the ACMG SF v3.3 genes that are not already records, plus HBB, HBA1, HBA2, F8, F9, GBA1, and PAH, each limited to the relationship whose classification was read.

Not promoted: somatic biomarkers, disputed long-QT genes, RUNX1, GCK, SLC4A1, ADA2, ATM, CHEK2, CYP3A4, full HLA, full mtDNA, and repeat expansions until their sources are opened.
