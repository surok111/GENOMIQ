# 81. Knowledge dependency inventory

Accessed 23 November 2026. Research only. This is an architectural reading of how GenomIQ's existing genetic facts depend on one another. It is not a knowledge base, not a schema, and not a clinical guideline.

Documents 73–80 classify evidence-bearing claims, sources, conflicts, and permitted use. This file does not repeat that review and does not re-grade a claim. Relationship status is taken from documents 26, 32, 40–47, 50, 57, and 60–73, using the PC, SX, MI, and CG identifiers assigned in document 73. Permitted-use limits stay in document 78.

No file under `data/`, `src/`, `reports/`, or `gateway/` was edited.

## Scope that was reviewed

| Object | Count used here | Source of the count |
|---|---|---|
| Gene records | 44 | Documents 01 and 54. `LCT` is an alias on `MCM6 / LCT`, not a 45th record. |
| Authored source files | 12 | `data/group1_detox.txt` through `data/group9_VKORC1.txt` |
| Parser groups | 12 | One group per file. The parser group is the same object as the source file and is not counted again as a separate entity. |
| Phenotype-class records | 203 | Document 57. Referenced, not re-listed. |
| Literature-association rows | 567 | Document 54. One set. Individual papers were not re-read. |
| Co-gene claims | 16 | CG-01 through CG-16 in documents 70 and 71 |
| Molecular-identity claims | 18 | MI-01 through MI-18 in document 73 |
| Extra local sentences | 14 | SX-01 through SX-14 in document 73 |

Two section totals exist in the prior record. Document 01 counted 176 parsed sections. Documents 59 and 73 count 163 numbered sections. This audit does not choose a new total and does not treat the difference as a biological finding.

The live interpreter matches a genotype string to stored text and can emit a small set of authored alerts. It does not walk the relationships below. A sentence that names two genes is not, by that fact, one of these relationships.

## How a relationship was admitted

A relationship is recorded only when a prior document in this project identified the two entities, the direction, and the evidence that was actually opened. Shared pathway membership, a shared parser group, or two genes in one paragraph do not create a relationship.

Status values:

| Status | Meaning |
|---|---|
| established | The link was read from a named source, and the inputs are identified. |
| conditional | The link holds only when a stated condition is true. |
| associative | A biological or statistical co-occurrence was recorded. It is not a rule. |
| unresolved | The opened sources are not sufficient to evaluate the link. |

A missing input stays a missing-data state from document 65. It is never rewritten as a reference genotype, a normal function, or a negative carrier call.

## Entity census

These are the named things the dependency graph uses. Relationship records in the next section are edges between them, counted separately.

| Class | n | What is included |
|---|---|---|
| GEN | 44 | Internal gene records |
| SRC | 12 | Authored source files. Each file is one parser group. |
| EXT | 5 | External inputs named by a retrieved rule: NUDT15, ABCG2, HLA-A\*31:01, CYP4F2, rs12777823 |
| BIO | 4 | Iron-gene caveats that are not required tests: HJV, HAMP, TFR2, SLC40A1 |
| RUL | 18 | 10 retrieved phenotype or algorithm-input systems, plus 8 guideline-supported joint conditions |
| FAL | 15 | Emission states in document 65 |
| CTX | 7 | Patient-context gates that a retrieved rule actually uses |
| LAB | 8 | Laboratory precondition types required before a negative or a phenotype is accepted |
| **Total** | **113** | |

The 10 phenotype or algorithm-input systems are CYP2C9, CYP2C19, CYP2D6, SLCO1B1, NAT2, DPYD, TPMT, HLA-B carrier status, the APOE isoform, and the VKORC1 genotype as an algorithm input. VKORC1 has no metabolizer system.

The 8 joint conditions are CG-02, CG-03, CG-04, CG-05, CG-06, CG-07a, CG-07b, and CG-07c.

The 7 context gates are warfarin covariates, warfarin ancestry for the optional variants, carbamazepine treatment history, phenytoin treatment history, the amitriptyline higher-dose setting, HFE iron studies, and the statin clinical limits named in the 2022 guideline (kidney, liver, interacting drugs, and the rosuvastatin ancestry note).

The 8 laboratory preconditions are tested-gene scope, interrogated intervals, build and transcript, phase, a copy-number method, a structural-variant method, HLA resolution and allele scope, and an allele-dropout or pseudogene limitation.

External genes are references on a rule. This inventory does not add them to the 44 records.

## Relationship census

| Layer | Records | Question the layer answers |
|---|---|---|
| GV Gene to variant | 13 | Which sequence object the gene record is allowed to stand for |
| AD Variant to allele definition | 15 | Which named allele is fixed by which variants |
| FN Allele to molecular function | 9 | Which function value a defined allele carries |
| PH Diplotype to phenotype | 12 | Which functional class a genotype is allowed to produce |
| CI Phenotype to clinical interpretation | 12 | Which interpretation a phenotype is allowed to support |
| MG Multiple genes to a joint interpretation | 16 | Where more than one gene is required, and where it is not |
| LAB Assay to validity of a result | 14 | Which laboratory fact must be true before the result is usable |
| CTX Patient context to applicability | 10 | Which non-genetic fact a rule requires |
| KC Knowledge claim to a dependent interpretation | 11 | Which existing claim ranges may feed an interpretation |
| SV Source version to dependent elements | 14 | Which version a dependent element is bound to |
| **Total** | **126** | |

### GV. Gene and variant

Documents 32 and 39–43 revised several early gaps. A later HGVS or dbSNP confirmation is an identity finding. It does not create a phenotype rule. Definitions that were located still live in the external source, not as allele rows in the knowledge base.

| ID | Source | Target | Status | Required to evaluate | If the required information is missing |
|---|---|---|---|---|---|
| GV-01 | CYP2C9 | Defining variants of \*1, \*2, \*3, \*5 on NG_008385.2 | established | Workbook core and a phased diplotype | An untested site stays `not_covered`. It is not filled with \*1. |
| GV-02 | CYP2C19 | Defining variants of \*2, \*3, \*17. Workbook reference row is \*38 | established, with a reference condition | The core variants and the statement that untested sites were not called \*1 | Untested sequence stays `not_covered`. |
| GV-03 | CYP2D6 | SNV cores \*1, \*2, \*3, \*4, \*41. rs3892097 numbering 1846 versus 1847 is one variant on two references | established for those cores | NG_008376.4 and the defining sites | A missing core site stays `not_covered`. Structural alleles are AD-01, not this row. |
| GV-04 | SLCO1B1 | rs4149056 and rs2306283 for \*5, \*15, and related stars | established | Both sites and phase before a star is named | 521 alone is an observation. The star stays `ambiguous_diplotype`. |
| GV-05 | NAT2 | CPIC cores \*1, \*4, \*5, \*6, \*7, including c.803 after the 11 March 2024 reference switch | established for those cores | NG_012246.1 and phased cores | A legacy \*6A or \*7B string stays unresolved. It is not renamed in this audit. |
| GV-06 | DPYD | HGVS keys, including \*2A, \*13, c.2846A>T, HapB3 c.1129-5923C>G, and \*7 and \*8 as single variants on NM_000110.4 | established for those keys | Transcript version and the tested-site list | A site that was not tested stays `not_covered`. Activity score 2 is unavailable. |
| GV-07 | TPMT | Star variants on NG_012137.3. \*3A is one haplotype | established | Phased stars | Unphased \*3B plus \*3C stays `phase_unknown`. |
| GV-08 | VKORC1 | rs9923231, locally equated with -1639G>A | established as a variant | The genotype on a stated strand | A missing genotype stays `no_call`. It is not C/C. |
| GV-09 | APOE | rs429358 and rs7412 on NM_000041.4 | established as an isoform definition | Both sites, and phase when both are heterozygous | One missing site is `not_covered`. An unphased double heterozygote is `phase_unknown`. |
| GV-10 | HLA-B | Two-field \*15:02. IPD-IMGT/HLA 3.66.0 lists B\*15:02:01:01. Bases were not read | conditional | Assay resolution and allele scope | Missing resolution is `ambiguous_variant`. Gene not typed is `not_tested`, which is not a negative. |
| GV-11 | MTHFR, F2, F5, HFE, MTR, MTRR, CRP, CYP1A2, CYP1A1, CBS, GC, GSTM1, GSTT1, VDR, HLA-DRB1 | A transcript, rs, deletion class, or two-field name located in documents 35–41 | conditional identity | The residual named in AD and in document 40 | The genotype string may be reported only at the resolution that was verified. No phenotype is calculated from this row. |
| GV-12 | SOD2, CAT, GPX1, NQO1, IL6, TNF, FUT2, LPL, PCSK9, ACTN3, MCM6/LCT, COMT, FTO, PPARG, GSTP1, TP53 | An rs id or a local nickname | associative identity | HGVS, build, and transcript were not opened as a rule input for this set | A phenotype request returns `rule_not_available` or `ambiguous_variant` where the nickname itself conflicts. |
| GV-13 | NLRP3, MTHFD1, AHCY | Local names Q705K, rs2236225, and Y328C | unresolved | No authoritative definition was retrieved for these tokens as used | `ambiguous_variant` for AHCY. `rule_not_available` for a phenotype on the other two. |

GV-11 residuals that block a stronger identity claim: HFE S65C has no rs of its own on the local line; F5 has more than one alternate at rs6025; CYP1A1 \*2B phase is open; CBS was mapped on NM_000071.2 and was not remapped to NM_000071.3; GC strand and codon numbering were not collapsed; GSTT1's primary junction was not opened; HLA-DRB1\*07:01:01:01 was listed and the rest of the prose allele list was not extracted; VDR was limited to FokI. MTHFR c.665C>T and c.1286A>C were verified externally, and the local C677T genotype row still does not store rs1801133.

### AD. Variant and allele definition

| ID | Source | Target | Status | Required to evaluate | If missing |
|---|---|---|---|---|---|
| AD-01 | CYP2D6 SNV call | \*5, hybrids \*13, \*36, \*61, \*63, \*68, and \*83 | conditional for \*5 and the named hybrids; unresolved for \*83 | Deletion evidence, hybrid structure, and the \*83 switch | `structural_variant_unresolved`. An SNV panel does not establish absence of \*5. |
| AD-02 | GSTM1 copy state | Whole-gene deletion | conditional | A validated copy-number method. The breakpoint is not one base | A failed amplicon stays `no_call`. |
| AD-03 | GSTT1 copy state | Deletion described from a secondary source | unresolved at the primary junction | The primary junction and a control | Same as AD-02. |
| AD-04 | SLCO1B1 rs4149056 | \*5 versus \*15 | conditional | rs2306283 and phase. \*15 also differs in clinical versus biochemical function | `ambiguous_diplotype` |
| AD-05 | TPMT \*3B and \*3C | \*3A only when the two variants are in cis | conditional | Phase | `phase_unknown` |
| AD-06 | NAT2 legacy \*6A and \*7B | CPIC \*6 and \*7 | unresolved as a local crosswalk | c.803 and a written nucleotide crosswalk. Document 36 found a PharmVar placement and did not rename the local strings | `ambiguous_diplotype` |
| AD-07 | DPYD legacy star and HapB3 proxy c.1236G>A | The causal HGVS site | established for the keys that were read | c.1129-5923C>G is the causal HapB3 base. The proxy is a different base | The proxy is not substituted for the causal site. |
| AD-08 | CYP2C19 untested sites | Reference allele | established constraint | \*38 is the workbook reference. \*1 is also normal function and is not the default for untested sequence | `not_covered` |
| AD-09 | GC rs7041 and rs4588 | Isoform names | conditional | Strand and phase. Codon 416/420 versus 432/436 was not collapsed | `phase_unknown` or `ambiguous_variant` |
| AD-10 | AHCY token Y328C | A cysteine change at residue 328 | unresolved | No cysteine allele was retrieved. p.Tyr328Asp is a different change | `ambiguous_variant` |
| AD-11 | F5 local T | Leiden allele at rs6025 | unresolved as an HGVS name | More than one alternate exists at the rs | `ambiguous_variant` until the alternate is named |
| AD-12 | HLA two-field name | One genomic sequence | unresolved at sequence level | Four-field alleles were listed for \*15:02 and DRB1\*07:01. Bases were not read | The two-field carrier rule can still be applied when the assay states that resolution. The sequence is not implied. |
| AD-13 | CYP2D6 token xN | An integer copy of a named allele | unresolved | CPIC writes forms such as \*1x2 and \*1x≥3 | `copy_number_unknown` |
| AD-14 | CBS 844ins68 | NM_000071.2:c.832_833ins68, often discussed in cis with T833C | conditional | Transcript version and phase | `phase_unknown` when both are present and unphased. NM_000071.3 was not applied. |
| AD-15 | CYP1A1 \*2B | Both legacy variants on one copy | conditional | Phase. The legacy activity cell for \*2A is blank | `phase_unknown`. No diplotype phenotype is available. |

### FN. Allele and molecular function

| ID | Source | Target | Status | Required to evaluate | If missing |
|---|---|---|---|---|---|
| FN-01 | CYP2C9 allele | Clinical activity value. \*2 is 0.5 | established | The clinical-function column of the table that was read | No value produces `indeterminate`. Substrate-specific tables were not copied, so no per-drug value is created here. |
| FN-02 | CYP2C19 allele | Increased, normal, decreased, no function, uncertain, or unknown | conditional | The full decreased-function map was not downloaded | An uncertain allele such as the \*1/\*12 example is `indeterminate`. |
| FN-03 | CYP2D6 allele | Activity value, including copy-number multiples | conditional | The October 2026 workbook assigns \*41 the value 0.25. The 2019 worked example used 0.5. Both put \*1/\*41 in the normal bin | Unknown copy number blocks the multiple. The two \*41 values stay visible. |
| FN-04 | SLCO1B1 allele | Clinical function | established for defined diplotypes | Clinical and biochemical function differ for \*15 and \*23 | 521 alone has no function value. |
| FN-05 | NAT2 allele | Increased, decreased, uncertain, or unknown | established for CPIC names | There is no normal-function category in the 2025 table | An uncertain allele yields `indeterminate`. |
| FN-06 | DPYD allele | Activity 1, 0.5, or 0 | established for the published 0.5 | The 26 October 2026 workbook value is 0.5. The July 2026 note of 0.75 is not the database assignment | 0.75 is not used. A missing site is not activity 1. |
| FN-07 | TPMT allele | Normal, decreased, no function, uncertain, or unknown | established for the 2025 table that was read | \*9 and \*12 are uncertain | Uncertain stays uncertain. It is not rewritten as normal or as no function. |
| FN-08 | VKORC1 rs9923231 | A function class | not applicable | The function workbook was not a phenotype file | `not_applicable`. The genotype remains an algorithm input. |
| FN-09 | Local activity words on genes without a retrieved function table | A calculated function | unresolved | Document 61 dispositions | `rule_not_available`. The sentence may remain an association or a mechanism only where that disposition says so. |

### PH. Diplotype or genotype and phenotype

| ID | Source | Target | Status | Required to evaluate | If missing |
|---|---|---|---|---|---|
| PH-01 | CYP2C9 diplotype | Activity-score phenotype. 2 normal; 1 or 1.5 intermediate; 0 or 0.5 poor | established | Sum of the two clinical activity values | \*2/\*2 is score 1, intermediate, in the 2020 map. The local poor label for that token is a conflict, not a second map. |
| PH-02 | CYP2C19 diplotype | Metabolizer class | conditional | Rapid (\*1/\*17) and ultrarapid (\*17/\*17) are separate | A collapsed local label does not select one class. |
| PH-03 | CYP2D6 activity score | Poor, intermediate, normal, or ultrarapid under the 2019 consensus cuts | conditional | Integer copy number on a named allele | xN does not select ultrarapid. Score above 2.25 is the ultrarapid cut that was read. |
| PH-04 | SLCO1B1 diplotype | Increased, normal, decreased, possible decreased, poor, or indeterminate | conditional | The 2022 table. No activity score | There is no intermediate-function class in that table. |
| PH-05 | NAT2 diplotype | Rapid, intermediate, poor, or indeterminate | conditional | Two increased = rapid; one of each = intermediate; two decreased = poor | "Normal speed" and "ultra-slow" are not classes in the table that was read. |
| PH-06 | DPYD activity score | Normal, intermediate, or poor under published CPIC bins | conflicting where DPWG declines a score | Tested-site list and a chosen rule set | Two decreased alleles, and one no-function plus one decreased, stay `evidence_conflict` while both rule sets are in scope. |
| PH-07 | TPMT diplotype | TPMT metabolizer, including possible intermediate and indeterminate | established for the rows that were read | The 2025 table. NUDT15 is not an input | The TPMT name can exist without NUDT15. The dose cannot. |
| PH-08 | HLA-B\*15:02 | Carrier versus non-carrier at a stated resolution | conditional | Assay scope for a negative | A positive carrier call can stand at two-field resolution. A negative is limited to alleles the assay includes. |
| PH-09 | APOE two-site genotype | ε2, ε3, or ε4 isoform | conditional | Phase when both sites are heterozygous | The five stored unambiguous pairings match the rule. E2/E4 is absent. The isoform is not a drug-label phenotype. That label was not read. |
| PH-10 | VKORC1 genotype | A metabolizer phenotype | not applicable | No such map was retrieved | `not_applicable` |
| PH-11 | 18 genes with no retrieved phenotype map: NQO1, HLA-DRB1, HFE, FUT2, F2, F5, PCSK9, CYP1A2, MCM6/LCT, COMT, MTHFR, AHCY, CBS, CYP1A1, GSTP1, GSTM1, GSTT1, TP53 | A functional class | unresolved | A primary table that was not opened, or an identity that is still ambiguous | `rule_not_available`, or `not_applicable` where document 63 already uses that state for a metabolizer request. The genotype observation can still be reported. |
| PH-12 | 16 genes with no phenotype calculus retrieved: SOD2, CAT, GPX1, IL6, TNF, NLRP3, CRP, MTHFD1, VDR, GC, LPL, ACTN3, FTO, PPARG, MTR, MTRR | A metabolizer or enzyme-activity class | not applicable on the sources opened | Document 44 | `rule_not_available` for a class. Association text stays an association where document 61 says so. |

HFE and F2 and F5 can still carry a genotype observation. PH-11 says that observation was not turned into a verified functional class. GC can carry a haplotype name under AD-09. PH-12 says that name is not a functional phenotype.

### CI. Phenotype and clinical interpretation

These rows limit what a phenotype is allowed to support. They do not add dosing text. Joint tables are specified under MG.

| ID | Source | Target | Status | Required to evaluate | If missing |
|---|---|---|---|---|---|
| CI-01 | A determinate single-gene phenotype | A statement of that phenotype | established as a limit | The PH row's own inputs | The phenotype is withheld. Independent genotype text may remain. |
| CI-02 | That phenotype | A joint dose or joint avoidance row | established as a separation | The joint condition's other inputs | The joint output is withheld. |
| CI-03 | PC-001–PC-041 | The matching retrieved phenotype | established | Document 57's computable set | A neighboring token in the same cell is not carried along. Document 60 separates \*2/\*2 from \*2/\*3 and \*3/\*3. |
| CI-04 | PC-042–PC-056 | A phenotype that is true only with an extra input | conditional | Copy number, phase, partner result, core allele, or clinical history, as that record states | The condition fails closed. |
| CI-05 | PC-057–PC-067, the 11 incorrect local classifications | A recommendation | unresolved as inputs | Document 60 | Those labels are not used as phenotype inputs. This audit does not write replacement recommendations. |
| CI-06 | PC-082–PC-197, the 116 unsupported records | A phenotype calculation | unresolved | Document 61 disposition | Association and mechanism dispositions stay in those classes. |
| CI-07 | The 567-row association set | A prescribing interpretation | associative | The papers were not re-read | `rule_not_available` |
| CI-08 | Q-01 through Q-16 | An accepted display sentence | unresolved | A specialist decision. None is recorded | No decision edge exists. |
| CI-09 | HLA-B\*15:02 positive, naive patient | Carbamazepine avoidance branch quoted from the local CPIC table | established for that branch | The positive call and the naive context. HLA-A is not required for this branch | Missing history blocks the three-month reconsideration row. It does not flip the positive call to negative. |
| CI-10 | HLA-B\*15:02 positive | Oxcarbazepine avoidance in the local row | established for that row | The positive call. HLA-A was not part of the row that was read | HLA-A is not added to this row. |
| CI-11 | A DPYD activity score for a pattern document 57 called computable | A CPIC phenotype bin | conditional | Published values. Compounds that DPWG does not score are outside this row | The local partial-deficiency dose remains an unresolved interpretation under Q-13 and C-18. |
| CI-12 | A NAT2 metabolizer name | The local isoniazid percentages | unresolved | The 23 November 2026 CPIC catalog names hydralazine as the actionable drug. The 2022 isoniazid document was not opened | `rule_not_available` for those percentages. |

### MG. Multiple genes and joint interpretation

Full input lists, partial-reporting limits, and invalid combinations are in document 82. This layer records the dependency only.

| ID | Source | Target | Type | Status | If a required input is missing |
|---|---|---|---|---|---|
| MG-01 | TPMT phenotype and NUDT15 phenotype | Thiopurine starting-dose cell | joint table | established for three locally quoted cells. The rest of the grid was not extracted | `partner_gene_missing` for the dose. TPMT phenotype may remain. |
| MG-02 | CYP2C9 genotype, VKORC1 rs9923231, clinical covariates | Warfarin dose estimate for INR 2–3 | algorithm | established as a dependency. Coefficients were not copied, so it is not executable from this file | No dose. Missing CYP4F2 is left unadjusted. Missing rs12777823 is not called GG. |
| MG-03 | HLA-B\*15:02 and HLA-A\*31:01 | Carbamazepine table | joint table | established on the local quotation of PMID 29392710 | Positive \*15:02 avoidance stands. Both-negative and \*31:01-positive do not. |
| MG-04 | HLA-B\*15:02, then CYP2C9 | Phenytoin and fosphenytoin | ordered pair | established from Karnes 2020 Table 3 | Untested HLA-B blocks the HLA-negative branch. |
| MG-05 | CYP2D6 phenotype and CYP2C19 phenotype | Amitriptyline Table 4 cell | joint table | established for the Strong and Moderate cells listed in document 68. Optional cells rest on sparse data, as that paper states | Neither phenotype is assumed normal. The joint cell is not selected. |
| MG-06 | SLCO1B1 phenotype | Simvastatin, atorvastatin, lovastatin, pravastatin, pitavastatin | drug-specific | established that these drugs use SLCO1B1. Dose cells were not recopied | A 521-only genotype does not satisfy the phenotype. |
| MG-07 | SLCO1B1 phenotype and ABCG2 rs2231142 phenotype | Rosuvastatin recommendations, kept separate | drug-specific pair | established as two inputs. One ABCG2 poor-function limit was read | Missing ABCG2 blocks only the ABCG2 half. |
| MG-08 | SLCO1B1 phenotype and CYP2C9 phenotype | Fluvastatin | drug-specific pair | established as two inputs | Missing CYP2C9 blocks only the CYP2C9 half. |
| MG-09 | F2 rs1799963 and F5 Leiden | Two carrier observations | independent risks | associative | Either carrier result can be reported. No summed score exists. |
| MG-10 | Folate-cycle genes, and MTHFR with F2 or F5 | Local interaction sentences | biological, and a local sum | associative for the pathway. Unresolved for the sum | The sum is `rule_not_available`. ACMG 2013 advises against MTHFR thrombophilia testing. |
| MG-11 | HFE genotype and HJV, HAMP, TFR2, or SLC40A1 | A second explanation of discordant iron disease | biological caveat | associative | HFE genotype can be reported. The other genes are not called normal. Iron studies remain required for a clinical class. |
| MG-12 | GSTM1 null and GSTT1 null | A local imatinib association | statistical | associative | No joint phenotype. Copy-number validity is separate. |
| MG-13 | HLA-DRB1 literature rows and HLA-B | Drug-induced cutaneous risk | statistical | associative | The rows do not override MG-04. |
| MG-14 | CPIC warfarin algorithm and DPWG percent method | One warfarin output | method conflict | unresolved | The methods are not averaged and are not stored as one phenotype. |
| MG-15 | CYP2C9, CYP2C19, and CYP2D6 phenotypes | One combined metabolizer class | parallel single-gene systems | established that no triple rule was retrieved | Each gene is calculated, withheld, or left indeterminate on its own inputs. |
| MG-16 | HLA-B\*57:01, HLA-B\*58:01, MCM6/LCT, CYP3A4, CYP3A5, HMGCR, and HLA-A on oxcarbazepine | A co-gene rule | explicit non-edge | not applicable on the evidence read | No joint output is created. \*57:01 and \*58:01 remain separate unpaired guidelines that the local file does not match. |

### LAB. Laboratory assay and validity of a result

Document 62 is the field specification. These rows are the dependency from an assay fact to a genetic conclusion. WES and WGS are methods. They do not satisfy the rows.

| ID | Source | Target | Status | Required to evaluate | If missing |
|---|---|---|---|---|---|
| LAB-01 | `test_scope` and `genes_tested` | Any gene-level result | established as a specification | The validated menu | Absent gene is `not_tested`. |
| LAB-02 | `regions_interrogated` and known gaps | A negative or reference call | established as a specification | The interval and a passing quality flag | `not_covered`. Reference is not inferred. |
| LAB-03 | Build and transcript version | HGVS identity | established as a specification | GRCh37 or GRCh38 stated; accession and version | `ambiguous_variant`. NM_000110.3 and NM_000110.4 are not interchangeable. |
| LAB-04 | Phase | Haplotype names in AD-04, AD-05, AD-09, AD-14, AD-15, GV-09 | conditional | A phase observation | `phase_unknown` |
| LAB-05 | Integer copy number and which allele is copied | CYP2D6 duplication phenotype; GSTM1 and GSTT1 null | conditional | The method | `copy_number_unknown`. xN is this state. |
| LAB-06 | Structural assay | CYP2D6 \*5 and hybrids | conditional | Deletion or hybrid evidence | `structural_variant_unresolved` or class `not_tested` |
| LAB-07 | HLA resolution and included alleles | Carrier and negative calls | conditional | Two-field is the resolution the local carbamazepine table uses | `ambiguous_variant`, or a negative that is limited to the tested alleles |
| LAB-08 | Allele-dropout and pseudogene statement | A CYP2D6 \*1 call and an HLA call | conditional | Homology with CYP2D7, CYP2D8, and HLA | A \*1 call without that statement is not a complete absence call |
| LAB-09 | DPYD tested-site list | Activity score 2 | conditional | Every site the chosen rule uses | Untested sites forbid score 2. Four reference sites are a result for those four sites. |
| LAB-10 | Sample germline versus somatic | TP53 and any somatic claim | conditional | `sample_type` | An unlabeled tumor is `not_applicable` for a germline rule |
| LAB-11 | Passing filter and the assay's own depth rule | Acceptance of a call | established as a specification | The assay's threshold, not a universal depth | `low_quality` |
| LAB-12 | Positive control | GSTM1 or GSTT1 null | conditional | The control | Failed amplification is `no_call` |
| LAB-13 | The words WES or WGS | Satisfaction of LAB-01 through LAB-12 | established constraint | The laboratory validation statement | The method name does not fill the fields. |
| LAB-14 | rsID alone | Variant identity when several alternates exist | established constraint | Genomic alleles or HGVS. rs6025 and rs1042522 are examples | `ambiguous_variant` |

### CTX. Patient context and applicability

| ID | Source | Target | Status | Required to evaluate | If missing |
|---|---|---|---|---|---|
| CTX-01 | Age, body size, interacting drugs, and indication, as the chosen warfarin equation lists them | MG-02 dose | conditional | The equation's covariate list. Coefficients were not recopied | `clinical_input_missing`. A blank is not the reference patient. |
| CTX-02 | Ancestry, where the 2017 guideline attaches CYP4F2 or rs12777823 | Whether that optional variant is used | conditional | The ancestry condition stated by the guideline | The optional adjustment is not applied. Ancestry is not a genotype. |
| CTX-03 | Carbamazepine-naive status, or more than three months of continuous use without a skin reaction | Which MG-03 row applies | conditional | The history | The tolerance row is not used. |
| CTX-04 | Phenytoin-naive status, or more than three months without a cutaneous reaction | MG-04 order | conditional | The history | A missing history does not create an HLA-negative clearance. |
| CTX-05 | Higher starting-dose setting used for amitriptyline in depression | MG-05 | conditional | That setting. Neuropathic-pain doses were not copied | The Table 4 cell is not selected outside the setting that was read. |
| CTX-06 | Iron studies | An HFE clinical class | conditional | The studies named by the clinical source | Genotype may be reported. The clinical class stays `clinical_input_missing`. |
| CTX-07 | Renal function, hepatic function, interacting drugs, and the rosuvastatin ancestry dosing note | Statin recommendation limits | conditional | The 2022 table's clinical limits | Those limits stay unmet. They are not genes and they are not filled with normal organ function. |
| CTX-08 | Smoking, mentioned beside CYP1A2 | A CYP1A2 phenotype | unresolved | No phenotype map was retrieved. The allele-definition file returned HTTP 404 | `rule_not_available` |
| CTX-09 | Pregnancy and folate advice in the local MTHFR text | A testing or treatment rule | unresolved | ACMG 2013 was read. A later ACMG document was not | Q-01 stays unresolved. |
| CTX-10 | Adult versus child, including the pantoprazole labeling note in document 22 | A dose gate | unresolved | The label was not re-derived in this audit | No age gate is created here. |

### KC. Knowledge claim and dependent interpretation

| ID | Source | Target | Status | Required to evaluate | If the claim is the wrong class |
|---|---|---|---|---|---|
| KC-01 | PC-001–PC-041 | PH rows whose local label matches the retrieved class | established | Document 57 | The match is phenotype-only. CI-02 still blocks a joint dose. |
| KC-02 | PC-042–PC-056 | The same, plus one extra condition | conditional | The condition | Withhold the phenotype. |
| KC-03 | PC-057–PC-067 | Any downstream recommendation | unresolved | Document 60 | Do not propagate the local label. |
| KC-04 | PC-068–PC-069 | A single DPYD phenotype | unresolved | CPIC and DPWG both in view | `evidence_conflict` |
| KC-05 | PC-070–PC-081 | A class asserted without the molecular input | unresolved | The missing input | `indeterminate` or `copy_number_unknown`, as the record says |
| KC-06 | PC-082–PC-197 | A calculated phenotype | unresolved | Document 61 | Follow the disposition. Do not promote an association. |
| KC-07 | PC-198–PC-203 | A phenotype calculation | not applicable | Document 73 | Leave the record outside calculation. |
| KC-08 | SX-01–SX-14 | A repair of a phenotype | unresolved | Document 60 | The sentence is not a substitute phenotype. |
| KC-09 | MI-01–MI-18 | Preconditions of GV and AD | established as preconditions | The molecular claim | A failed identity blocks FN and PH. |
| KC-10 | LA-set, 567 rows | A guideline interpretation | associative | Papers not re-read | No prescribing edge. |
| KC-11 | CG-01–CG-16 | Research specifications of dependencies | established as specifications | Documents 70 and 71 | They are not new recommendations and they are not implemented. |

### SV. Source version and dependent knowledge

| ID | Source version | Dependent elements | Status | If a newer text appears and was not retrieved |
|---|---|---|---|---|
| SV-01 | Caudle 2019 consensus CYP2D6 cuts | PH-03. Pre-2019 CPIC and older DPWG cuts are historical | established | A report that used the older cut is not silently relabeled. |
| SV-02 | CPIC phenytoin 2020 CYP2C9 map | PH-01. \*2/\*2 is intermediate. The earlier poor translation is historical | established | Same. The local cell still contains the older word for that token. |
| SV-03 | CYP2D6\*41 value 0.25 in the 26 October 2026 workbook, and 0.5 in the 2019 example | FN-03. \*1/\*41 stays normal under both | unresolved for the value | Both values remain visible. |
| SV-04 | DPYD workbook 26 October 2026 at 0.5 | FN-06 and PH-06 | established for 0.5. The 9 July 2026 note is not this version | 0.75 is not propagated. |
| SV-05 | NAT2 CPIC 2025 terms | PH-05 | established | Local "normal" and "ultra-slow" are not updated by assumption. |
| SV-06 | CPIC statin guideline 2022, which replaced the 2012 and 2014 simvastatin guidelines | PH-04, MG-06, MG-07, MG-08 | established for scope and class names | Older simvastatin-only logic is not the current dependency. |
| SV-07 | TPMT CPIC 2025 table | PH-07 | established for the table that was read | The May 2026 sentence in the local file was not re-retrieved and is not a version change. |
| SV-08 | Johnson 2017 warfarin guideline, PMC5546947 | MG-02 | established | The empty CPIC recommendation endpoint is an empty extract, not a withdrawn guideline. |
| SV-09 | DPWG warfarin percent table as reprinted in Medical Genetics Summaries | MG-14 | unresolved against SV-08 | The two versions are not merged. |
| SV-10 | PharmVar NAT2 reference switch, 11 March 2024 | AD-06 and GV-05 | established as a definition dependency | Local legacy names stay unrenamed. |
| SV-11 | CPIC allele-function workbooks, Last-Modified 26 October 2026 | FN rows for the genes whose workbooks were read | established for those genes | PharmVar's interactive API was not retrieved. HTTP 401 and HTTP 404 remain "not retrieved." |
| SV-12 | FDA Table of Pharmacogenetic Associations snapshot, 23 November 2026 | CI rows that cite a label section | unresolved wherever document 13 records a conflict | FDA section 3 is not upgraded to a safety recommendation. |
| SV-13 | ACMG 2013 MTHFR statement, PMID 23288205 | MG-10 and CTX-09 | established for the recommendation that was read | A later ACMG document was not retrieved. Its absence is not a reversal. |
| SV-14 | IPD-IMGT/HLA release 3.66.0 | AD-12 | conditional | Sequence bases were not read, so the release does not complete the allele definition. |

## What this inventory refuses to infer

- A shared parser group does not make CYP2C9, CYP2C19, CYP2D6, CYP1A2, and SLCO1B1 one interpretation.
- Folate-cycle membership does not make a thrombosis score.
- A CPIC gene-table membership does not make a phenotype rule. Twenty-two of the 44 records are in that table. Nine have an actionable pair in the extract used by document 01.
- A local ACMG column does not make an ACMG classification.
- A frequency sentence does not assign a phenotype.
- An unread PharmVar grid, an unread DPWG monograph, and an unread label PDF are gaps. They are not negative clinical findings.
- The interpreter's current string match is not evidence that a dependency is satisfied.

## Counting check

113 entities and 126 relationship records. The 44 gene-level identity judgments are carried by GV-01 through GV-13. Grouped records name every gene they cover. No production file was changed.
