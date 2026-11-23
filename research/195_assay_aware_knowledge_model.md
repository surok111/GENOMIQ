# 195. Assay-aware knowledge model

Accessed 23 November 2026. Design only. Documents 62, 63, 91, and 117 already state the laboratory limits. This document is the entity binding those limits to rules. It does not validate a kit.

## Entities

| Object | Required attributes |
|---|---|
| Assay | Stable id, name, method family: targeted_genotype, targeted_panel, wes, wgs, hla_typing, cnv, mitochondrial, repeat, other |
| Assay version | Assay id, version, validation status: declared, internally_checked, not_stated |
| Reference binding | Assembly id. A version that reports genomic coordinates without an assembly is invalid |
| Interrogated set | Either an allele menu, a set of intervals, or both. Empty means the version can support no genomic claim |
| Capability | One row per variant class: snv, small_indel, cnv, structural, hla_two_field, hla_sequence, star_with_cnv, repeat, mitochondrial_snv, phase. Value: validated, not_validated, not_detected |
| Difficult locus | Gene id plus a note id. Informative. The capability row is what blocks a rule |
| Coverage limit | A statement of what the laboratory itself uses as a threshold. The phenotype step does not lower it |

WES, WGS, a genotyping array, and a targeted pharmacogenetic panel are different assay versions. They do not inherit one another’s menus. Document 106.

## When a rule may run

Relationship A2 and N6 from document 188: the rule version lists the capabilities it requires. Evaluation returns `not_covered` when the assay version’s value is `not_validated` or `not_detected`. `declared` validation status without a capability row is `not_covered`, not a pass.

Examples already established, bound here as requirements rather than as new biology:

| Rule need | Assay family that can satisfy it | Family that must not |
|---|---|---|
| CYP2C9 star on the menu | Targeted genotype menu that names those stars, or sequencing whose intervals cover the defining sites | A menu that does not list them |
| CYP2D6 phenotype | `star_with_cnv` validated, including hybrids when the definition is structural | Ordinary exome SNV capability |
| HLA-B*15:02 negative | `hla_two_field` validated and the allele on the menu | Exome consensus sequence |
| DPYD activity 2 | Every site the rule lists is inside the interrogated set, including intronic HapB3 if that allele is in the score | Coding-only capture that omits the site |
| VKORC1 rs9923231 | The upstream site is in the menu or the intervals | Coding-only exome that does not target it |
| UGT1A1*28 | `repeat` validated | SNV-only |
| MT-RNR1 m.1555A>G | `mitochondrial_snv` validated | A nuclear panel |
| Alpha-globin genotype, if ever in scope | `cnv` validated for HBA1 and HBA2 | SNV-only calls |
| TTN secondary finding, if ever in scope | SNV capability plus the truncating-only filter of the assertion | A missense call |

## Negatives

A negative is an observation with `not_detected` at a site, plus the assay version. It is not a diplotype of two reference alleles unless the definition says the reference allele is assigned only when every defining site of every other allele on the menu was covered and was reference. That sentence is the content of a phenotype precondition. It is not implied by an empty VCF.

Document 91: a variants-only VCF cannot show that a region was covered. The assay version must carry intervals or a gVCF policy. If it does not, gene-level negative statements are `not_covered`.

## Phasing and copy number

Phasing capability false yields `phase_unknown` for any diplotype whose definition requires cis. Copy-number capability false yields `copy_number_unknown` for CYP2D6 duplications and for GSTM1 or GSTT1 content. The SNV calls, if validated, remain partial observations.

## Versioning

An assay version is immutable. A new BED, a new allele menu, or a new build is a new version. Interpretation results store the version id. Reanalysis under a new version is a new result. It does not edit the old one.

## What stays outside

Kit marketing names are not capabilities. “Clinical exome” is not a capability. Confirmation policy is a field, default `not_stated`. `not_stated` does not mean confirmed and does not mean failed. Document 91.

Somatic assays are a different method family. They are not modeled until a somatic product exists. A tumor allele fraction must not enter a germline diplotype slot.
