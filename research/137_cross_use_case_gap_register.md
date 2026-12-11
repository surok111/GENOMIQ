# 137. Cross-use-case gap register

Accessed 23 November 2026. Research only. A gap is shared when closing it would change more than one use case. A gap is independent when it blocks one drug, one allele, or one diagnostic mode. Shared gaps are listed first. Closing a shared gap does not close an independent one.

For every gap, the blocked outputs are those marked `blocked` in document 135 for the affected use cases. A raw observation that document 135 marks `permitted` survives the gap.

## Shared foundational gaps

| ID | Gap | Affected use cases | Missing piece | Blocks | Leaves standing | What would close it |
|---|---|---|---|---|---|---|
| SH-01 | Assay envelope is not an input | All 32 | Scope, intervals, build, transcript, sample type. Documents 62 and 90 | Every negative, every *1 default, every complete *1/*1, every diagnostic draft | A positive string the laboratory already reported, quoted as that string | Store the document 62 fields on the result and refuse when they are empty |
| SH-02 | No deterministic rule runner | All 32 | The rule shell in documents 105 and 109 | Every derived phenotype and every recommendation, because the matcher cannot withhold a companion sentence | Nothing as a checked output | Implement the shell. Publication of a rule stays blocked by the gates in document 109 |
| SH-03 | Report is not bound to source versions | All 32 | Ingestion date, workbook date, guideline version. Documents 77 and 85 | Reproducibility of a past result. Current use is not repaired by inventing the date | The research dates already written down | Store the versions on the result. Do not back-fill them |
| SH-04 | Regulatory labels were not opened | Every row that has a regulatory column | Label PDF, section, and revision date. Document 78 | Regulatory information and any recommendation that depends on it | A guideline sentence that was read from a CPIC table, still subject to its own gaps | Open the named label and record the section |
| SH-05 | Open clinical questions Q-01 through Q-16 | The use cases named in document 84’s question map, plus the rows below | A signed choice | The recommendation those questions name | The genotype or phenotype token document 78 already separated | A decision record. This audit does not sign one |
| SH-06 | Disease-review scope is unmade | UC-DX-01 through UC-DX-10 | The product decision in documents 26 and 109 | The whole diagnostic domain | Pharmacogenomic use cases. They do not become diagnostic by sharing a gene | An explicit scope decision, after which SH-07 still applies |
| SH-07 | Annotation releases are not pinned | UC-DX-01 through UC-DX-10, if SH-06 were accepted | HPO, ClinVar, ClinGen, frequency build, transcript set. Document 99 | Phenotype match, frequency screen, external assertion, consequence | A rejected-input message, once a reader exists | Pin one release of each and record the access date |
| SH-08 | 567 literature rows were not re-read | Any use case that would treat a ClinPGx-style row as evidence | The papers | Association reports as verified findings | The rows as stored citations | Open the paper for the row that is about to be used. Not all 567 as a block |

## Independent and drug-specific gaps

| ID | Gap | Affected use cases | Kind | Blocks | Leaves standing |
|---|---|---|---|---|---|
| G-01 | NUDT15 absent | UC-PGX-04 | Missing co-gene | The dose | UC-PGX-03 |
| G-02 | Warfarin covariates and recopied coefficients absent | UC-PGX-02 | Missing context and missing evidence | The dose | The two genotypes |
| G-03 | CPIC algorithm versus DPWG percents | UC-PGX-02 | Missing choice of evidence | One merged number | Either method, after it is chosen and its inputs exist |
| G-04 | HLA-A absent | UC-PGX-05 | Missing co-gene | Both-negative and *31:01-positive | Positive *15:02 avoidance from the local quotation |
| G-05 | Carbamazepine PDF not re-opened, and Q-05 | UC-PGX-05 | Missing evidence | Strength as a settled recommendation | The quotation, labeled as a quotation |
| G-06 | Oxcarbazepine PDF not re-opened | UC-PGX-06 | Missing evidence | A guideline interpretation | The local sentence as a local claim |
| G-07 | HLA-B negativity is not distinguishable from “not tested” | UC-PGX-05, UC-PGX-06, UC-PGX-07 | Missing assay input | Any “HLA negative” branch | A positive call at a stated resolution |
| G-08 | Local CYP2C9 *2/*2 poor label | UC-PGX-02, UC-PGX-07, UC-PGX-11 | Stale phenotype rule | Any action keyed to poor for that diplotype | *2/*3 and *3/*3 under the 2020 poor bin, as document 78 limits them |
| G-09 | CYP2C19 rapid and ultrarapid collapsed, and SX-01 | UC-PGX-01, UC-PGX-08, UC-PGX-20 | Local contradiction | Those two classes and the bleeding warning | Computable normal, intermediate, and poor tokens |
| G-10 | CYP2D6 xN, *1/*41 local label, hybrid and dropout fields | UC-PGX-08, UC-PGX-13, UC-PGX-14 | Missing assay capability and a stale label | Ultrarapid from xN, local intermediate for *1/*41, complete *1/*1 | Computable integer diplotypes |
| G-11 | SLCO1B1 diplotype and phase absent | UC-PGX-09, UC-PGX-10, UC-PGX-11 | Missing input | Every function-based statin action | 521 bases |
| G-12 | ABCG2 absent | UC-PGX-10 | Missing co-gene | The ABCG2 half | Nothing from SLCO1B1 until G-11 is closed |
| G-13 | DPYD tested-site list absent | UC-PGX-12 | Missing assay input | Activity score 2 | Computable non-reference patterns |
| G-14 | DPYD CPIC versus DPWG compounds, and 0.75 unpublished | UC-PGX-12 | Missing evidence choice | One phenotype for those compounds. Use of 0.75 | Published 0.5 and the agreed score-0 homozygotes |
| G-15 | Q-13 partial-deficiency dose | UC-PGX-12 | Missing evidence choice | The dose | The phenotype slice |
| G-16 | NAT2 core crosswalk absent | UC-PGX-15 | Missing knowledge | The 2025 class | The legacy string, unlabeled |
| G-17 | *57:01 and *58:01 rows absent | UC-PGX-16, UC-PGX-17 | Missing knowledge | Both drug use cases | *15:02, which is a different use case |
| G-18 | APOE line 59 and absent E2/E4 | UC-PGX-18, UC-PGX-19 | Identity error and a missing genotype | Any conclusion from line 59. E2/E4 | Five unambiguous isoforms |
| G-19 | Amyloid-antibody label unread | UC-PGX-19 | Missing evidence | The label statement | UC-PGX-18 |
| G-20 | PPI drugs grouped against differing FDA sections | UC-PGX-20 | Missing evidence | The grouped dose | The phenotype slice of UC-PGX-01 |
| G-21 | Tamoxifen and metoprolol attribution | UC-PGX-14 | Missing evidence | Those drug actions | UC-PGX-13 |
| G-22 | F5 alternate unnamed | UC-PGX-21 | Missing knowledge | A Leiden call from local T | F2 descriptive genotype |
| G-23 | F2 contraceptive alert has no retrieved guideline | UC-PGX-21 | Missing evidence | The alert as a rule | The carrier description |
| G-24 | MTHFR thrombophilia use | UC-PGX-22 | Out of scope, with ACMG text read | The test interpretation | A statement that activity is lower, inside that text |
| G-25 | Unpinned diagnostic sources and no reader | UC-DX-01 through UC-DX-10 | Missing evidence, missing software, and SH-06 | Every diagnostic output | Nothing clinical |
| G-26 | Parental genotypes absent | UC-DX-08, and phase-dependent recessive claims inside UC-DX-01 and UC-DX-06 | Missing family input | De novo, parent of origin, and trans | Zygosity of one sample |
| G-27 | No validated structural or mitochondrial claim | UC-DX-09, UC-DX-10 | Missing assay capability | Those two use cases | SNV review, still subject to SH-06 |

## Gaps that move together

Closing SH-01 and SH-02 would let the permitted phenotype tokens in document 135 be emitted without their blocked neighbors. It would not create NUDT15, ABCG2, HLA-A, a warfarin covariate, an SLCO1B1 diplotype, or a diagnostic scope.

Closing G-11 would move UC-PGX-09, and it would move only the SLCO1B1 half of UC-PGX-10 and UC-PGX-11. G-12 would still block the ABCG2 half.

Closing G-09 would move the rapid and ultrarapid classes in UC-PGX-01 and would also be required before UC-PGX-08 can select a cell that uses those classes. UC-PGX-20 would still be blocked by G-20.

Closing G-08 matters to every CYP2C9 drug context. It does not change CYP2C19 or CYP2D6.

G-17 does not change UC-PGX-05. The alleles are not substitutes.

## Research or validation still required

| Gap | Work that is still research or validation, not a local edit |
|---|---|
| SH-04, G-05, G-06, G-19, G-20, G-21 | Read the named label or guideline PDF |
| G-01 | A NUDT15 result and the unread dose cells, before any cell is used |
| G-02, G-03 | The covariate list and a chosen method |
| G-16 | A nucleotide crosswalk |
| SH-05 | Specialist decisions already queued |
| SH-07, G-25 | Pin releases and run the specification checks in document 95 on a synthetic file. Document 99 says that run has not happened |
| G-10, G-13, SH-01 | Laboratory validation records, which this repository does not contain |

No gap in this register is closed by counting genes, by calling an assay WES or WGS, or by copying a pathway sentence into a rule.

No production file was changed.
