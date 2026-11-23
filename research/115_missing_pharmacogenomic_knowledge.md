# 115. Missing pharmacogenomic knowledge

Accessed 23 November 2026. Research only. Pharmacogenomic knowledge is split into mechanism, pharmacokinetic association, and a guideline or label action. This document does not write dosing text for GenomIQ and does not choose CPIC over DPWG where they differ.

## What the current records already cover

From the CPIC guideline catalog retrieved 23 November 2026, these guideline genes already have a GenomIQ record: CYP2C9, CYP2C19, CYP2D6, SLCO1B1, DPYD, HLA-B, TPMT, VKORC1, NAT2, COMT.

Coverage is the gene’s presence, not a complete rule:

- Phenotype systems that document 57 could compute for some printed diplotypes: CYP2C9, CYP2C19, CYP2D6, TPMT, and parts of DPYD and NAT2.
- Incorrect local classes that must not be treated as knowledge to preserve: CYP2C9 *2/*2 as poor metabolizer; CYP2C19 rapid and ultrarapid merged; CYP2D6 *1/*41 as intermediate; CYP2D6 `xN` as ultrarapid; SLCO1B1 521 genotypes as if they were diplotypes; NAT2 “normal speed.”
- HLA-B*15:02, and the names *57:01 and *58:01, exist as allele-status topics. Sequence definitions do not.
- VKORC1 is an algorithm input. The algorithm is not stored as data.
- COMT is not stored as the opioid guideline. The opioid guideline text was not opened. No opioid recommendation is created here.
- NAT2 has a CPIC hydralazine guideline record in the catalog. The hydralazine table was not opened. FDA section 1 does name NAT2 for amifampridine and amifampridine phosphate. FDA section 3 names “nonspecific (NAT)” for hydralazine. Those are not the same statement. The nonspecific row must not be attached to NAT2.

## Missing partners of rules the panel already attempts

| Missing knowledge | Drugs | Evidence type | Source read | If the partner is absent |
|---|---|---|---|---|
| NUDT15 phenotype, then the joint dose | Azathioprine, mercaptopurine, thioguanine | Formal guideline, two organizations, plus FDA section 1 | CPIC catalog record. FDA snapshot section 1. DPWG: Coenen et al. 2026, Eur J Hum Genet 34:152–160. Genotyping classified essential. IM start at 50% for azathioprine or mercaptopurine; PM alternative or about 10%; thioguanine bands differ; leukemia IM may start at full dose and reduce if toxicity occurs. | Do not insert NUDT15 normal. TPMT phenotype may still be named. The dose may not. |
| HLA-A*31:01 carrier status | Carbamazepine, naive patient | CPIC table is a formal rule. FDA lists *31:01 in section 2, which is a weaker FDA bucket than section 1 | CPIC catalog record. FDA snapshot. Local table already quoted in document 67 from PMID 29392710. | *15:02 positive avoidance does not need HLA-A. The both-negative row does. |
| ABCG2 rs2231142 function | Rosuvastatin | Formal CPIC recommendation, mainly pharmacokinetic | CPIC 2022 as read in document 67. Poor function: the paper’s rosuvastatin starting-dose limit was not re-copied here. | SLCO1B1 statements about other statins still stand if that phenotype is valid. Rosuvastatin must not assume ABCG2 normal. |
| CYP4F2 *3 | Warfarin | Conditional guideline input, and FDA section 1 “may affect dosage” | Johnson 2017 as used in document 67. FDA snapshot. | Leave the base algorithm unadjusted. Do not assume *1/*1. |
| rs12777823 | Warfarin in the African-ancestry context the 2017 paper specifies | Conditional SNP adjustment, not a star | Same warfarin paper. About 7 mg/week heterozygous and 9 mg/week homozygous A, as that paper states. | Do not apply the adjustment. Do not treat absence as GG. |
| CYP2C9 and VKORC1 together | Warfarin | The actual CPIC method is Gage or IWPC, not a VKORC1 phenotype | Document 67. | Missing either genotype stops the dose. |
| HLA-B then CYP2C9 | Phenytoin and fosphenytoin | Ordered pair, not a sum | Karnes 2020 as read in document 68. | Untested HLA-B is not negative. |

DPWG versus CPIC for thiopurines is a conflict to store, not a merge. The DPWG percents above are not the CPIC both-intermediate band quoted in the local TPMT file (20–50%, Moderate). Both can be true as organizational statements. Document 46 already separates CPIC and DPWG for DPYD compound genotypes and for the historical CYP2D6 cut points.

DPWG versus CPIC for warfarin is the same shape. DPWG uses percents. CPIC uses an algorithm. Document 67. Neither is a metabolizer phenotype.

## Missing genes with their own drug rules

Recommendation tables were not re-opened unless a cell was read. The claim is limited to what was read.

| Gene | Drug relationship that was read | Evidence type | Not established this pass |
|---|---|---|---|
| G6PD | A CPIC guideline record exists. ClinGen deficiency is Definitive and X-linked. | Guideline pointer plus disease validity. The drug table is unread. | Which drugs, which alleles, and how heterozygotes are called. The FDA snapshot does not name G6PD. |
| RYR1 and/or CACNA1S | Desflurane, isoflurane, sevoflurane, and succinylcholine contraindicated in pathogenic-variant carriers. FDA section 1. CPIC guideline record names both genes and both drug classes. | Regulatory contraindication and a guideline pointer. | The variant list. CACNA1S ClinGen validity is Moderate. That grade does not cancel the contraindication and does not prove every CACNA1S variant is equivalent. |
| MT-RNR1 | Amikacin, gentamicin, neomycin, plazomicin, streptomycin, tobramycin: higher ototoxicity risk in m.1555A>G carriers; consider alternatives. FDA section 1, September 2026 update note. CPIC guideline record exists. | Regulatory statement for one variant, plus a guideline pointer. | Other MT-RNR1 variants. Heteroplasmy. The CPIC table’s full drug list. |
| CYP3A5 | Tacrolimus: intermediate or normal metabolizers have lower concentrations; measure troughs and adjust. FDA section 1. CPIC record exists. | Regulatory statement that the action is concentration monitoring, not a fixed dose. | Allele-to-phenotype map. |
| CYP2B6 | Efavirenz poor metabolizers: higher concentrations, neurotoxicity and QT, FDA section 2. Separate CPIC records for efavirenz and for methadone. | Section 2 is not section 1. Guideline text unread. | A dose. A statement that methadone and efavirenz share a rule. |
| UGT1A1 | See the drug split below. | Drug-specific. | One phenotype applied to every UGT1A1 substrate. |
| BCHE | Mivacurium and succinylcholine: prolonged blockade; avoid in poor metabolizers. FDA section 1. | Regulatory. No CPIC guideline record. | Alleles. Whether a biochemical cholinesterase assay is required when genotype is incomplete. The FDA text does not resolve that. |
| CFTR | CPIC record “CFTR and Ivacaftor” only. | Variant-specific drug eligibility, unread at variant level. | Any cystic-fibrosis dosing generalization. |
| IFNL3 | CPIC record for peginterferon-based regimens. | Historical guideline pointer. | Current hepatitis C practice. IFNL4. |

### UGT1A1 is several relationships

| Drug | What was read | Action the source actually states |
|---|---|---|
| Atazanavir | CPIC guideline record only | Table not opened. No dose is inferred. |
| Belinostat | FDA section 1, *28/*28 called poor metabolizers | Reduce starting dose to 750 mg/m². This is a label statement in the snapshot, not a CPIC transcription. |
| Irinotecan | FDA section 1, *1/*6 and *1/*28 as intermediate, *6/*6, *6/*28, and *28/*28 as poor | Higher active metabolite, neutropenia and diarrhea. Monitor. Consider reducing the starting dose by at least one level in poor metabolizers. |
| Sacituzumab govitecan | FDA section 1: *28/*28, monitor for neutropenia. DPWG risk analysis, decision rows dated 27 January 2025: interaction yes for *28/*28 and PM OTHER; action is close monitoring; no dose reduction. No adjustment for *1/*28 or IM OTHER. | FDA and DPWG agree on monitoring more than they specify a mandatory reduction. The DPWG text explains why a pre-emptive reduction was rejected. |
| Nilotinib, pazopanib | FDA section 2, *28/*28, hyperbilirubinemia | Not a dose algorithm. |
| Dolutegravir, raltegravir | FDA section 3 | Pharmacokinetic only. The table’s own header says safety or response impact is not established. |

*6 is part of the irinotecan FDA subgroup and part of the DPWG “OTHER” wording. It is not a European-only *28 story.

### APOE drug relationship on an existing gene

FDA section 1, snapshot 23 November 2026:

- lecanemab-irmb, APOE ε4/ε4, higher ARIA risk, weigh benefit and risk;
- donanemab-azbt, same subgroup and same kind of statement.

This is a regulatory safety statement about a genotype the knowledge base can represent only when phase is known. It is not a metabolizer phenotype. It is not a diagnosis of Alzheimer disease. Document 68 had already called the amyloid-antibody issue a single-locus observation and not a co-gene rule. The missing piece is the versioned FDA statement, not a second gene.

### Drugs already on existing genes where the local rule is the wrong shape

These are missing relationships inside genes that are present. They come from documents 46, 57, and 67 and from the FDA snapshot.

| Gap | Why it is pharmacogenetic knowledge and not a wording fix |
|---|---|
| CYP2C19 clopidogrel | FDA section 1: intermediate or poor metabolizers, lower active metabolite, consider another P2Y12 inhibitor. Loss-of-function reduces activation. A “reduce the dose” sentence copied from an inactivated drug is the wrong direction. |
| CYP2D6 codeine and tramadol | FDA section 1: ultrarapid metabolizers, higher morphine or active metabolite, respiratory depression. Poor metabolizers are section 2 (reduced analgesia), not the contraindication. The two directions must not share one sentence. |
| CYP2D6 eliglustat | FDA section 1: dose depends on metabolizer status, and strong CYP3A inhibitors are contraindicated in intermediate and poor metabolizers. The second fact is drug–drug–gene. It is not in the knowledge model. |
| CYP2C9 siponimod | FDA section 1: genotype-based dose; *3/*3 do not use. Narrower than “poor metabolizer” if other alleles also score as poor. The label names *3/*3. |
| CYP2C9 celecoxib and related NSAIDs | FDA section 1 names poor metabolizers or *3 carriers for several drugs, with drug-specific actions. CPIC has a separate NSAID guideline record. The local *2/*2-as-poor error would put an intermediate metabolizer into a poor-metabolizer NSAID action. |
| SLCO1B1 simvastatin | FDA section 2 names 521 TC or CC and myopathy, higher at 80 mg. CPIC uses function phenotypes, not the single SNP. Both statements exist. The SNP statement is not the diplotype statement. |
| Tamoxifen | FDA section 3: lower endoxifen in intermediate or poor CYP2D6 metabolizers, and the efficacy impact is not well established. A section 3 row must not be stored as a dose change. CPIC has a tamoxifen guideline record. Its table was not re-opened. The two sources may differ. That possibility is a conflict to check later, not a result. |
| PPI pantoprazole | FDA section 1: consider dose reduction in children who are poor CYP2C19 metabolizers; no adjustment for adults who are intermediate or poor. Age is part of the relationship. |
| DPYD capecitabine and fluorouracil | FDA section 1, with the 10 September 2026 update note: avoid in complete DPD deficiency; no dose has proven safe in complete deficiency; partial deficiency is individualized. CPIC uses activity scores. The label’s “complete versus partial” words are not automatically the CPIC score bins. |
| HLA-B abacavir and allopurinol | FDA section 1: do not use abacavir if *57:01 positive. FDA section 2: allopurinol *58:01 and severe skin reactions. Section strength differs. Prior research treats both as single-allele CPIC rules. The local file names them. The missing knowledge is definition and evidence class, not a new gene. |
| CYP2D6 and CYP2C19 amitriptyline | Joint table already extracted in document 68 from the 2016 CPIC update. It is not stored as a rule. Neuropathic-pain doses were not copied. Other tricyclics are Optional in that paper. |

## Multi-drug errors already visible in group 5

Document 24 G-08: one “slow metabolizer, reduce dose” phrase cannot describe codeine (activated), clopidogrel (activated), tamoxifen (active metabolite), and a PPI (inactivated). The missing knowledge is the role of the gene product toward a named analyte:

- metabolizes parent to inactive metabolite;
- metabolizes parent to active metabolite;
- transports parent into the liver;
- is the pharmacodynamic target (VKORC1, RYR1).

Until that role is explicit, additional drug rows increase the chance of a reversed recommendation.

## Associations that stay associations

- CYP1A2 and caffeine or drug sentences without a CPIC map.
- GST copy number and imatinib failure.
- HLA-DRB1 literature rows about antiepileptic severe skin reactions. They do not override HLA-B phenytoin rules (document 68).
- COMT Val158Met as a pain or catecholamine association. Not the opioid guideline.
- MTHFR and any drug or thrombosis action.
- FDA section 3 rows for drugs whose genes are already in the panel (many CYP2D6 antidepressants and antipsychotics, several PPIs, metoprolol, flecainide, tamoxifen as above). They document a concentration difference. The table says not to treat that as established safety or efficacy.

## Sources not used as if they had been read

- PharmVar allele function for the new genes.
- The full DPWG recommendation spreadsheet linked from the KNMP page. Only the page’s gene-background list, the thiopurine paper, and the sacituzumab risk analysis were opened.
- EMA, product labels beyond the FDA table, and CPIC supplemental allele tables for G6PD, RYR1, CFTR, and UGT1A1–atazanavir.
- A line-by-line reread of all 567 literature rows.

Unread tables are gaps in this review. They are not empty clinical domains, and they are not permission to fill the domain from memory.
