# 112. Existing-gene completeness matrix

Accessed 23 November 2026. Research only. Completeness is judged per dimension. A gene does not receive one percentage. A filled markdown table is not completeness.

Dimensions:

| Code | Dimension |
|---|---|
| ID | Molecular identity: symbol, alias, HGNC or equivalent |
| TX | Transcript and reference sequence, with version |
| VAR | Variant definitions: rs or HGVS, build, zygosity |
| AL | Allele definitions: star, HLA name, or haplotype, including defining variants |
| FX | Functional consequence separated from the clinical sentence |
| GT | Genotype interpretation for a diplotype that was not pre-printed |
| PH | Phenotype rule, including indeterminate |
| DS | Disease association with inheritance and validity |
| DR | Drug association kept apart from a dosing rule |
| IN | Inheritance and required zygosity |
| PE | Penetrance |
| FR | Population frequency tied to a dataset |
| LB | Laboratory detection requirement and the meaning of a negative |
| PV | Evidence provenance: source and version on the claim |
| CF | Conflicting evidence left visible |
| CL | Clinical limitation stated as a limitation |

Status words: **Structured**, **Text**, **Partial**, **Wrong**, **Conflict**, **Absent**, **n/a**.

Structured means a field the interpreter could use without reading a paragraph. Almost nothing in the 44 is Structured. Text means the fact appears in prose or in a cell. Wrong means document 46 or 57 already showed the local class does not match the rule that was read. Absent means this pass and the prior research did not find it.

Selected new genes are at the end. Their status is the external fact only. They have no GenomIQ record, so every local dimension is Absent.

## Pharmacogenes that already have a CPIC phenotype or algorithm

Sources for the judgments: documents 30, 46, and 57, plus the CPIC catalog extract of 23 November 2026. PharmVar allele grids were not re-opened.

| Gene | ID | TX | VAR | AL | FX | GT | PH | DS | DR | IN | PE | FR | LB | PV | CF | CL |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CYP2C9 | Text | Absent | Partial | Partial | Partial | Partial | Partial | n/a | Text | n/a | Absent | Absent | Absent | Text | Wrong | Partial |
| CYP2C19 | Text | Absent | Partial | Partial | Partial | Partial | Partial | n/a | Text | n/a | Absent | Absent | Absent | Text | Wrong | Partial |
| CYP2D6 | Text | Absent | Partial | Partial | Partial | Partial | Partial | n/a | Text | n/a | Absent | Absent | Absent | Text | Wrong | Partial |
| SLCO1B1 | Text | Absent | Partial | Partial | Partial | Absent | Wrong | n/a | Text | n/a | Absent | Absent | Absent | Text | Conflict | Partial |
| DPYD | Text | Partial | Partial | Partial | Partial | Partial | Partial | Text | Text | Absent | Absent | Absent | Absent | Text | Conflict | Partial |
| TPMT | Text | Absent | Partial | Partial | Partial | Partial | Partial | n/a | Text | n/a | Absent | Absent | Absent | Text | Partial | Partial |
| NAT2 | Text | Absent | Partial | Conflict | Partial | Partial | Partial | n/a | Text | n/a | Absent | Absent | Absent | Text | Conflict | Partial |
| VKORC1 | Text | Partial | Partial | n/a | Text | Partial | n/a | n/a | Text | n/a | Absent | Absent | Absent | Text | Conflict | Partial |
| HLA-B | Text | Absent | Absent | Partial | Text | Partial | n/a | n/a | Text | n/a | Absent | Text | Absent | Text | Partial | Partial |

Notes that a single cell hides:

- CYP2C9. Document 57: *2/*2 is activity score 1, intermediate metabolizer, in the 2020 phenytoin update. Local rows still call *2/*2 poor. *1/*1, *1/*2, *1/*3, *1/*5, *2/*3, and *3/*3 can be scored. *3 is decreased biochemically and no function clinically (document 30). Those two columns are not stored. *5, *6, *8, and *11 are warfarin inputs when known (document 67) and are not a local catalog.
- CYP2C19. *1/*17 is rapid and *17/*17 is ultrarapid. The local row merges them. *1 is not the CPIC reference allele; *38 is, and both are normal function (document 30). *38 is absent.
- CYP2D6. Activity score above 2.25 is ultrarapid only with an integer copy number. Local `xN` cannot be scored. *41 at 0.5 or at the October 2026 value 0.25 still leaves *1/*41 in the normal range; the local row says intermediate (document 46). *5 has a function and no nucleotide definition in the sheet that was read. Hybrids are absent. CYP2D7 and CYP2D8 are the reason a short read is not an allele call.
- SLCO1B1. rs4149056 does not distinguish *5 from *15. *1/*14 can be normal function without that SNP. Local words say intermediate. CPIC says decreased function. Phase is absent.
- DPYD. Activity 0.5 for HapB3 is the published value that was read. A July 2026 note of 0.75 is not the table. CPIC scores some compound genotypes that the opened DPWG table does not. Activity score 2 is not “gene normal” unless the tested sites are listed. NM_000110.4 appears on some ClinVar lines and is not a transcript policy.
- TPMT. Phenotype from TPMT alone is computable for the common stars in document 57. *9 and *12 are uncertain, not no-function (document 30). The thiopurine dose is not computable without NUDT15. Possible-intermediate has no diplotype.
- NAT2. CPIC names are rapid, intermediate, poor, indeterminate. Local text adds “normal speed.” *6A and *7B are not the CPIC cores. *4 is not the reference row.
- VKORC1. rs9923231 on NG_011564.1 is an algorithm input with CYP2C9 and clinical factors. It is not a metabolizer phenotype. CPIC and DPWG methods differ (document 67). Ancestry changes whether CYP4F2 or rs12777823 is used. Neither partner is a record.
- HLA-B. *15:02 positive is a two-field carrier class, not a sequence. Negative is not “both negative” without HLA-A*31:01. *57:01 and *58:01 are named in prior research as separate CPIC guidelines. Their sequence definitions were not retrieved (document 30). Three months of prior tolerance is a clinical gate, not a genotype.

## Genes with a drug or risk table and no retrieved phenotype system

| Gene | Strongest gap | Other dimensions |
|---|---|---|
| CYP1A2 | PH Absent. No CPIC or DPWG map was retrieved for rs762551. Document 20 left the local AA/AC/CC phenotype contradiction open. | ID Text. AL Absent. LB Absent. |
| CYP1A1 | AL Absent. Local *2A and *2B have no retrieved definition or diplotype activity. | DR Text only. |
| COMT | The record is a nutrigenetic variant discussion. The CPIC opioid guideline that names COMT was not opened, so DR for opioids is Absent rather than wrong. | ID Text. DS Absent as a monogenic disease. |
| APOE | Isoform letters are computable only if phase is fixed (document 57). The recommendation that calls ε2 the C allele of rs7412 is wrong. FDA section 1 ε4/ε4 ARIA statements for lecanemab-irmb and donanemab-azbt are not a local rule. | IN Absent. PE Absent. LB Absent. Alzheimer association is Text, not a validity record. |
| MTHFR | C677T is not stored as rs1801133 on the genotype row (document 30). ACMG 2013 forbids the thrombophilia use. Local joint thrombosis claims are unsupported (document 68). | PH for a metabolizer is n/a. DS as a disease test is Wrong if read as thrombophilia. |

## Mendelian prose inside existing records

These genes are incomplete in the disease dimensions even where a genotype row exists. ClinGen rows opened this pass are cited only as the external classification. They are not local data.

| Gene | DS | IN | PE | What is still missing |
|---|---|---|---|---|
| HFE | Text. ClinGen hemochromatosis type 1, AR, Definitive, 27 June 2025, MONDO:0021001. ACMG SF v3.3 reports only p.C282Y homozygotes on NM_000410.3. | Text at best. Compound heterozygote is a narrative. | Absent. Document 57: a local “no risk” heterozygote sentence is not what GeneReviews NBK1440 says. | Phase of C282Y and H63D. The reporting limit. Iron studies as a required clinical input. H63D is not an ACMG secondary-finding allele. |
| PCSK9 | Text, and the direction depends on loss versus gain of function. ClinGen AD hypercholesterolemia 3, Definitive, 14 November 2018. | Absent as a rule. Gain of function is heterozygous disease. Loss of function is not that disease. | Absent. | LDLR and APOB are absent, so a familial-hypercholesterolemia statement cannot be gene-complete. No variant set was defined. |
| TP53 | The local row is not Li-Fraumeni. ACMG SF v3.3: Li-Fraumeni, AD, all P/LP, MIM 151623. | Absent. | Absent. A common polymorphism is not a syndrome allele. | Germline versus somatic, and a rule that VUS is not reported. Protein nicknames are an identity gap (document 109). |
| LPL | Text for familial chylomicronemia, recessive language in prose. | Absent as data. | Absent. | No validity record was opened this pass. The prose is not upgraded. |
| VDR | Text for a vitamin D–resistant rickets label. | Absent. | Absent. | No ClinGen row was matched this pass. |
| AHCY | Text. Y328C was not the variant retrieved at that residue (document 46). | Absent. | Absent. | Identity is wrong or unresolved. Function must not be inferred. |
| CBS | Nickname 844ins68 was not resolved to an rs id (document 30). | Absent. | Absent. | A classic homocystinuria gene may be the same symbol. That disease relationship was not opened. The indel nickname is not that gene’s variant catalog. |
| F2 | Local row is the thrombosis-associated variant. ClinGen also rates prothrombin deficiency AR Definitive. | The two diseases do not share zygosity. | Absent. | Deficiency alleles are not the risk variant. |
| F5 | Local row is Factor V Leiden. ClinGen APC resistance AD Definitive, and factor V deficiency AR Definitive. | Leiden is not biallelic deficiency. | Absent. Document 68: family history is clinical context, not a second genotype. | Other F5 alleles. A failed assay is not “Leiden absent” unless the site was covered. The interpreter already special-cases this because a letter pair is not an identity. |
| GSTM1, GSTT1 | Null is a copy-number state, not a phenotype score. | n/a | Absent. | Breakpoints, assay control, and a rule that a failed assay is not null. The joint imatinib sentence is a statistical association (document 68). |
| GC | Three rows lack strand, coding versus genomic letters, and phase (document 57). | Absent. | Absent. | Isoform names are not definitions. |

## Association and context genes

SOD2, CAT, GPX1, NQO1, IL6, TNF, NLRP3, CRP, MTHFD1, FUT2, ACTN3, FTO, PPARG, MTR, MTRR, GSTP1, and the nutrigenetic reading of COMT share one pattern:

| Dimension | Status |
|---|---|
| ID | Text symbol. HGNC and a chosen transcript are not a policy. |
| VAR | Often one rs in prose. Build and HGVS are not fields. |
| AL | Local star tokens, where used, have no retrieved definition (document 30 for NQO1, GPX1, SOD2). |
| FX | A mechanism sentence. |
| PH, GT | Absent. There is no phenotype system to compute. |
| DS, DR | Literature rows. Document 54 counted them inside the 567. They are associations. |
| IN, PE, FR, LB | Absent. |
| PV | A citation inside a cell, when one exists. Not a versioned source field. |
| CL | The clinical limitation is the evidence class. It is not stored separately, so a level-3 association can be read as a result. |

MTHFD1 and NQO1 tables are duplicated inside the parse (document 100). Duplication is not extra evidence.

HLA-DRB1 has carrier-style rows and no retrieved label table for *07:01 (document 57). The FDA lapatinib row is a different claim and was not the source of the local rows.

FUT2 secretor language is narrative dominance and a Norwalk-virus story. Penetrance is not a number in the record.

## Cross-cutting absences

Every one of the 44 lacks all of the following as data, regardless of how long the essay is:

- a versioned transcript policy;
- genome build on each variant;
- phase;
- a frequency observation with dataset and count;
- an assay identifier and the variant classes that assay can detect;
- a provenance object (document 79 proposed one; it is not in the knowledge base);
- a conflict object when two sources disagree.

Document 57’s 116 unsupported phenotype-class records are the quantitative picture of PH and DS. This matrix does not repeat them gene by gene.

## Selected new genes

Local dimensions are Absent because there is no record. The external source supplies only the cells named.

| Candidate | External fact that exists | Still absent even in the source as read |
|---|---|---|
| NUDT15 | CPIC, FDA, and DPWG all require it for thiopurines. DPWG dose bands were read at summary level. | Allele table, transcript, and the full CPIC grid were not re-copied. |
| HLA-A | *31:01 carrier status for carbamazepine. | Sequence, resolution policy, and the oxcarbazepine table. |
| ABCG2 | rs2231142 function classes for rosuvastatin, from the 2022 guideline as used in document 67. | Haplotype catalog beyond that SNP. |
| CYP4F2 | *3 / rs2108622 as an optional warfarin input. | Population limits beyond the ancestry statement already quoted in document 67. |
| G6PD | ClinGen Definitive deficiency. CPIC guideline record exists. | Allele list, WHO class, and which drugs the unopened CPIC table covers. Heterozygous interpretation. |
| RYR1 | ClinGen Definitive for malignant hyperthermia and for myopathy. FDA contraindication. ACMG SF row. | The variant list. Gain-of-function anesthetic alleles versus loss-of-function myopathy alleles. |
| CACNA1S | FDA and ACMG include it. ClinGen MH validity is Moderate. | A variant list. Equating it with RYR1. |
| MT-RNR1 | FDA m.1555A>G. CPIC guideline record. | Other mitochondrial ear-toxicity variants. Heteroplasmy threshold. |
| CYP3A5 | CPIC tacrolimus record. FDA section 1 trough adjustment. | Allele definitions. |
| CYP2B6 | Two CPIC guideline records. FDA section 2 for efavirenz. | Whether methadone has a dose table. Alleles. |
| UGT1A1 | Separate drug rules. *28 is a repeat. | A single phenotype that would wrongly cover atazanavir, irinotecan, and sacituzumab. |
| BCHE | FDA section 1 for two neuromuscular blockers. | Alleles. CPIC guideline (none in the catalog). |
| CFTR | CPIC ivacaftor record. | The variant list that makes ivacaftor eligible. Disease validity row not matched this pass. |
| LDLR, APOB | ACMG FH rows. LDLR ClinGen Definitive. APOB hypobetalipoproteinemia is a different definitive disease. | Variant catalogs. APOB FH alleles were not listed. |
| HBB, HBA1, HBA2 | ClinGen Definitive thalassemia or sickle-cell rows as cited in document 111. | Structural alleles and deletions. |
| F8, F9 | ClinGen Definitive hemophilia. | Inversions, especially F8 intron 22, which short-read exomes miss. Not retrieved as a protocol, only named as an assay class in document 117. |
| GBA1 | Two ClinGen definitive diseases. | Pseudogene-safe variant definitions. |
| ACMG SF genes not individually listed | Table 1 is the identity of the pair and the zygosity rule. | Transcripts, penetrance numbers, and variant lists. The paper says unbiased penetrance is largely unavailable. |

No new gene is complete. The ones that change a current unsafe or incomplete pharmacogenetic conclusion are NUDT15, HLA-A, ABCG2, and CYP4F2, and they are complete only as pointers. The ones that prevent a dangerous drug exposure if a future panel reports them are G6PD, RYR1, CACNA1S, and MT-RNR1, and only after allele definitions exist.
