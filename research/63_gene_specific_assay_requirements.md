# 63. Gene-specific assay requirements

Accessed 23 November 2026. “Phenotype model” means a retrieved assignment rule. “No model” means this project did not retrieve one. It does not mean no paper exists.

If a required field is missing, the failure state is the one named. The states are defined in document 65.

## Genes with a retrieved assignment rule

| Gene | What the assay must show | Missing-field state | Phenotype still possible? |
|---|---|---|---|
| CYP2C9 | Phased star alleles whose activity values are in the CPIC table used. *2, *3, and *5 are defined. A *2/*3-only panel must not call other alleles *1 | Untested allele `not_covered`. No activity value `indeterminate` | Yes, for a fully named diplotype. `*2/*2` is intermediate, score 1 |
| CYP2C19 | Phased stars. *17 is increased. *2 and *3 are no function. *1 is not the default for untested sites | `not_covered` or `indeterminate` for uncertain alleles such as *12 | Yes. `*1/*17` is rapid. `*17/*17` is ultrarapid. They are not one class |
| CYP2D6 | Variants that define the stars; a deletion assay for *5; an integer copy number on a named allele; hybrid identity if a hybrid is called; phase when more than one variant is present. xN is not an integer | `copy_number_unknown`, `structural_variant_unresolved`, or `phase_unknown` | Yes, for the diplotypes calculated in document 56. No, for xN, unnamed hybrids, and *83 |
| SLCO1B1 | rs4149056 and rs2306283, phased, before *5, *15, or *14 is named. A 521 genotype may be stored without a function word | Single SNP: report the genotype and emit `ambiguous_diplotype` for function | No, from 521 alone |
| NAT2 | Defining variants including c.803G>A, phased, on NG_012246.1. Legacy *6A and *7B are not mapped unless the nucleotides match a written crosswalk | Missing c.803: `ambiguous_diplotype`. Do not rename | Only after the core is shown. Ultra-slow is not a class |
| DPYD | A list of tested HGVS sites on a named transcript, each with a published activity value. Reference at a site counts only if that site was tested. HapB3 causal site is c.1129-5923C>G at activity 0.5. The proxy c.1236G>A is not the same base | Untested site: `not_covered`, and activity score 2 is forbidden. Two decreased alleles, or one no-function plus one decreased: `evidence_conflict` if both CPIC and DPWG are in scope | Yes, for the patterns document 56 called computable under the published 0.5 |
| TPMT | Phased stars. *3A is one haplotype of the *3B and *3C variants | Unphased *3B plus *3C: `phase_unknown` | The TPMT phenotype, yes. The thiopurine dose, no, without NUDT15 |
| HLA-B | A stated resolution. Two-field *15:02 is the carrier class in the local CPIC citation. It is not one genomic sequence. A negative is limited to alleles in the assay | Resolution omitted: `ambiguous_variant`. Gene not typed: `not_tested`, not negative | Carrier class, yes, at the stated resolution. Not a metabolizer phenotype |
| VKORC1 | rs9923231 genotype on a stated strand. This is an algorithm input | Missing genotype: `no_call`. Missing CYP2C9 or clinical covariates: `partner_gene_missing` or `clinical_input_missing` | No metabolizer phenotype exists to calculate |
| APOE | rs429358 and rs7412 on NM_000041.4, phased when both are heterozygous | One site missing: `not_covered`. Both heterozygous and unphased: `phase_unknown` | Isoform, yes, for the five unambiguous local pairings. No general functional phenotype |
| HFE | p.Cys282Tyr and p.His63Asp genotypes, phased if both are heterozygous | Clinical class without iron studies: `clinical_input_missing` | The genotype, yes. The disease phenotype, no |

## CYP2D6 detail

Integer copy number is mandatory before any duplication is scored. A result of two copies of a named allele is not the same as xN. *5 requires deletion evidence, not a failed SNV. Hybrids *13, *36, *61, *63, and *68 are structures. *83 is not scored. An SNV panel that cannot see *5, a duplication, or a hybrid must not emit *1/*1. Allele dropout against CYP2D7 is a stated limitation or the *1 call is not accepted as complete.

## NAT2 detail

c.803G>A is required to separate PharmVar alleles after the 11 March 2024 reference switch. The local four-SNP list, c.191, c.341, c.590, and c.857, does not include it. *6A and *7B remain legacy strings until a nucleotide crosswalk is accepted. No current-core label is justified from those legacy names alone.

## DPYD detail

The tested-site list is mandatory. Activity 0.5 remains the published value for c.1129-5923C>G and for c.2846A>T. 0.75 is not used. Combinations DPWG does not score are emitted as `evidence_conflict`, not as a forced CPIC phenotype and not as a forced DPWG phenotype, until one rule set is chosen outside this task.

## SLCO1B1 detail

rs4149056 may be reported as TT, TC, or CC. Those strings are not normal, intermediate, decreased, or poor function. rs2306283 and phase are conditionally mandatory: mandatory before a star allele, not mandatory if the report stops at the single variant.

## TPMT and NUDT15

TPMT phenotype and NUDT15 phenotype are separate fields. The combined thiopurine interpretation is a third field. It is mandatory only when a dose is attempted. Absence of NUDT15 is `partner_gene_missing`. It is not NUDT15 normal.

## HLA-B and HLA-A

For the carbamazepine rows that name both genes, HLA-A*31:01 at a stated resolution is mandatory. Two-field is the resolution the local CPIC text uses. A sequence-resolved allele is a tighter molecular result. It is not required to apply the two-field carrier rule, and it is not implied by the two-field name. Incomplete typing of either gene makes the combined row `partner_gene_missing` or `ambiguous_variant`. It does not make the missing gene negative.

## GSTM1 and GSTT1

A validated copy-number method and a positive control are mandatory before any null call. Zero copies and one or more copies are different results. Failure of an amplicon, with no control, is `no_call`, not null/null. There is still no metabolizer score to attach to a valid copy-number result.

## HFE

Genotype and iron studies are separate. Ferritin and transferrin saturation, or the laboratory iron panel the clinical source requires, are mandatory before clinical, biochemical, or non-penetrant labels. They are not mandatory for reporting the genotype.

## VKORC1

Mandatory for an algorithm dose: rs9923231, CYP2C9 *2 and *3 status, and the covariates of the chosen algorithm. CPIC 2017 names Gage or IWPC and clinical variables, with an ancestry condition. DPWG names a percent for −1639 AA and a different percent when CYP2C9 is also variant. Those are two methods. This specification does not choose one. It forbids calling either method a metabolizer phenotype. Demographic fields are algorithm inputs. They are not phenotype classes, and they are not copied into research documents as patient identifiers.

## The other 33 genes

| Gene | Requirement in the current scope | If someone asks for a metabolizer phenotype |
|---|---|---|
| SOD2, CAT, GPX1 | Variant genotype only. Activity sentences are associations or mechanisms | `rule_not_available` |
| NQO1 | rs1800566 genotype. Activity scale not retrieved | `rule_not_available` |
| IL6, TNF, CRP, NLRP3 | Promoter or missense genotype. Associations may be stored | `rule_not_available` |
| HLA-DRB1 | Two-field carrier status only after a retrieved label. Not retrieved | `rule_not_available` |
| MTHFD1 | rs2236225 genotype. Local toxicity direction conflicts | `evidence_conflict` for the drug sentence. `rule_not_available` for a phenotype |
| VDR, GC | Genotype. GC also needs strand and phase before an isoform name. No function scale | `rule_not_available`. GC haplotype `phase_unknown` or `ambiguous_variant` |
| FUT2 | rs601338 genotype. Secretor table not retrieved | `rule_not_available` |
| F2, F5 | Carrier genotype with HGVS. Not a metabolizer model | `not_applicable` for a phenotype. F5 without an allele name: `ambiguous_variant` |
| LPL, PCSK9 | Variant identity. Disease alleles are not metabolizer classes | `rule_not_available` |
| CYP1A2 | rs762551 genotype. No CPIC phenotype | `rule_not_available` |
| ACTN3, FTO, PPARG, COMT | Genotype. Sport, weight, and nickname labels are not phenotypes | `rule_not_available` |
| MCM6 | rs4988235 genotype. Persistence rule not retrieved | `rule_not_available` |
| MTHFR | Two genotypes. ACMG recommends against thrombophilia use. No metabolizer bins | `not_applicable` for a thrombophilia phenotype |
| MTR, MTRR | Genotype. No retrieved scale | `rule_not_available` |
| AHCY | Do not assay “Y328C” as if it were a defined allele | `ambiguous_variant` |
| CBS | Insertion and T833C as separate observations, with phase | `phase_unknown` if both are present and unphased. No phenotype |
| CYP1A1 | *2A and *2C as variants. *2B only if phased. No activity phenotype | `rule_not_available` |
| GSTP1 | rs1695 genotype. No activity phenotype | `rule_not_available` |
| TP53 | Separate germline and somatic. Protein name only with transcript HGVS | `ambiguous_variant` until Pro/Arg is tied to a base. Disease interpretation `not_applicable` to a metabolizer score |

None of these 33 genes becomes calculable because the assay was called WES or WGS.
