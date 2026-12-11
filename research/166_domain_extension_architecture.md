# 166. Domain extension architecture

Accessed 23 November 2026. The shared core is what pharmacogenomics and a later sequence review can both use. Extensions hold the rules and vocabularies that must not be forced onto the other domain. Specifying an extension does not implement it and does not put diagnostic genetics in scope.

## Shared core

Entities E-01 through E-20. Relationships R-01 through R-11, R-18 through R-24, and R-26 through R-32. The fifteen missing-data codes. Assembly-qualified coordinates, versioned accessions, and the split between a definition and an observation.

The core can name a mitochondrial variant, a structural variant, or a copy number. It cannot interpret them until an extension supplies a reviewed rule. An empty rule result is a valid result.

HFE genotype identity can sit in the core and be cited by more than one extension. The clinical iron class cannot.

## Pharmacogenomic extension

Entities E-21 through E-25. Relationships R-12 through R-15 and R-17 when the outcome is a drug response, plus R-14 and R-25 for phenotype and recommendation outputs.

Contents when a source has actually been retrieved and a rule is later drafted:

- Star allele and HLA definitions, at the resolution that was retrieved.
- Allele function categories and activity values, each tied to a source version.
- Diplotype-to-phenotype maps as separate rule versions. CYP2C9, CYP2C19, CYP2D6, SLCO1B1, NAT2, and TPMT do not share a class list. VKORC1 has no metabolizer map.
- Drug–gene descriptions (R-15) that a rule must not execute by themselves.
- Multi-gene rules whose required inputs are the pairs already specified: TPMT phenotype name separate from the thiopurine dose that requires NUDT15; warfarin requiring CYP2C9, VKORC1, and covariates, with CYP4F2 and rs12777823 optional and not defaulted; carbamazepine using HLA-B*15:02 and, for the both-negative row, HLA-A; phenytoin using HLA-B before CYP2C9; amitriptyline using CYP2D6 and CYP2C19; statin contexts kept as simvastatin/atorvastatin/lovastatin versus rosuvastatin versus fluvastatin.
- Guideline tables as evidence items. Regulatory associations as class F claims with force unknown until a label is opened.

The extension may publish only the slices document 78 permits, and only after the gates in document 171 pass. Today those slices are not published rules. Document 141 finds no use case supported for guideline-based interpretation.

Polygenic scores are not part of this extension. No polygenic method was retrieved.

## Diagnostic genetics extension

Specified, unpublished, and out of scope until a product decision accepts it. Document 109 records that decision as open. Document 141 marks UC-DX-01 through UC-DX-10 `not_in_scope`.

Entities reserved: E-26 Disease, E-27 PhenotypeTerm. Relationship reserved: R-16, one row per gene–disease pair, with inheritance and zygosity, so that one gene can have two diseases without a blended label. Variant–condition evidence is R-17 with a diagnostic outcome, still associative until a rule exists.

Not added to the pharmacogenomic rule: HPO terms, inheritance conclusions, zygosity as a diagnosis, phase as a diagnosis, candidate inspection order, or diagnostic result classes. Those are inputs and outputs of a future diagnostic rule family. Document 95’s inspection order is not a probability and not a diagnosis. An empty candidate list is inconclusive.

A recessive diagnosis is not a metabolizer class. A DPYD activity score is not a hereditary-cancer interpretation. A warfarin covariate equation is not a Mendelian cardiovascular review.

## WES/WGS assay extension

This is an assay profile, not a disease model. It uses E-15, E-16, E-19, R-27, R-28, and R-29.

A future whole-exome or whole-genome assay version must declare assembly, interrogated intervals, known gaps, variant classes it can detect, and classes it cannot reliably detect. Document 91 names difficult targets, including CYP2D6, HLA, GBA, PMS2, and STRC, and states that short reads do not resolve repeats, methylation, or low mosaicism. Those limits are R-29 until a specific assay version validates them.

VCF observations are E-19 rows that follow the contract in document 90. A VCF is not a statement of which sites were interrogated, of copy number, of phase, of HLA type, or of clinical validity. Absence of an alternate allele is not a negative. WES and WGS are not interchangeable.

No synthetic VCF is defined here. No HPO, ClinVar, ClinGen, or gnomAD pin is loaded. Document 99.

## Future specialist areas

| Area | Placement | Why it is not built now |
|---|---|---|
| Hereditary cancer predisposition | Diagnostic extension, separate gene–disease rows | Local group 8 text is not that domain. TP53 is a symbol collision with a hotspot discussion. Scope is open |
| Somatic oncology | A later extension of its own | Sample type and allele fraction are different inputs. A germline rule must emit `not_applicable` on an unlabeled tumor. Document 62 |
| HLA typing | Pharmacogenomic allele definitions at a stated resolution. A specialist typing extension only if a method beyond two-field names is validated | Sequences were not retrieved. A two-field name is already representable |
| Mitochondrial genetics | Core variant on a mitochondrial reference. Interpretation waits for a rule | No gene in the 44 is mitochondrial. MT-RNR1 m.1555A>G is a candidate in document 119, not a loaded rule |
| Repeat expansions | A variant class the core can name. Capability is optional on the assay | No current rule. Document 62 |
| Polygenic scores | Deferred. No entity | No method was retrieved. An empty score type would invite a universal score |

Cancer predisposition, somatic interpretation, mitochondrial diagnosis, repeat interpretation, and polygenic scoring stay deferred. HLA names that the pharmacogenomic text already uses stay in the pharmacogenomic extension at the resolution that was read.

## What the core accepts later without a redesign

A new SNV on a versioned sequence. A copy-number integer with a method. A structural allele once its definition exists. An HLA name with a resolution attribute. A mitochondrial description on a non-chromosomal sequence id. A new assay version with its own intervals. None of these inherit another assay’s claims or another gene’s phenotype system.
