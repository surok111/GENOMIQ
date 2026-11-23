# 86. WES and WGS dependency readiness

Accessed 23 November 2026. Research only. Whole-exome sequencing and whole-genome sequencing are laboratory methods. They are not evidence that a variant class was validated, and they are not evidence that a detected variant is clinically interpretable.

The dependency model in documents 81–85 applies to a sequencing result only after the same preconditions are met as for a targeted assay. A VCF is one possible carrier of genotypes. It does not contain the assay's validation, the guideline version, the partner-gene results, or the clinical covariates.

Twelve dependency gaps are specific to using these methods for the current 44-gene knowledge base. What can be shared across methods is listed after the gaps.

## Gaps

### W1. The method name does not fill test scope

WES and WGS do not answer `genes_tested`, `regions_interrogated`, or `known_gaps`. A gene absent from the validation statement is `not_tested` even if the capture or the genome theoretically includes the locus. A site outside the validated intervals is `not_covered`. Document 62 already states this. It is a dependency gap because a future pipeline that treated the words "whole genome" as universal coverage would break LAB-01 and LAB-02.

### W2. A small-variant call is not an allele or a diplotype

SNVs and small indels can supply chromosome, position, reference, alternate, and zygosity when the build is stated. They do not supply a star allele, an HLA name, an APOE isoform, or a NAT2 core. Those names are AD relationships. rsID is supporting. rs6025 and rs1042522 have more than one alternate, so the identifier alone is `ambiguous_variant`. A VCF row that lacks the build is `ambiguous_variant` for every coordinate.

Shared requirement for both methods: build, exact alleles, and a transcript version before coding HGVS is used. Assay-specific requirement: the intervals the laboratory actually validated, which differ between a typical exome capture and a genome assay, and which differ again among laboratories using the same method.

### W3. Copy number is not a field in a genotype VCF

CYP2D6 duplications and GSTM1 and GSTT1 nulls need an integer and a method. A standard genotype VCF does not provide them. `copy_number_unknown` remains the state. Some WES and WGS laboratories validate read-depth copy number. That validation is an assay fact. It is not implied by the method. Allele-specific copy number, which CYP2D6 needs in order to know which star is duplicated, is a further requirement inside that fact.

### W4. CYP2D6 structural alleles and pseudogene homology

\*5 is a whole-gene deletion with no universal breakpoint. Hybrids \*13, \*36, \*61, \*63, and \*68 are structures. \*83 was not retrieved. CYP2D7 and CYP2D8 create allele-dropout and misalignment risk. Short-read WES and WGS both need a stated strategy for this locus. A targeted gene assay can also satisfy the strategy. An exome or a genome that has no stated strategy cannot emit \*1/\*1 or "no hybrid."

### W5. HLA resolution is not a generic variant call

HLA-B\*15:02 and HLA-A\*31:01, and HLA-DRB1 alleles, are typing results at a stated resolution. A two-field name is a group of sequences. IPD-IMGT/HLA 3.66.0 lists longer alleles. Their bases were not read into this project. Generic SNV calling does not produce a two-field type and does not prove a negative. WGS does not remove the homology problem. The dependency is LAB-07, for every method.

### W6. GSTM1 and GSTT1 need a deletion method

Both are whole-gene deletions. GSTM1's breakpoint is not one base. GSTT1's primary junction was not opened. Exome capture of the gene region, or genome reads across it, can support a validated copy-number call. Unvalidated absence of reads is `no_call` or `not_covered`, not null/null. There is still no metabolizer phenotype to attach after a valid copy number.

### W7. Sites that a typical exome capture does not guarantee

These sites are dependencies of current rules, and they sit outside coding exons or deep in introns:

| Site | Why it matters | If the capture or the genome assay does not validate it |
|---|---|---|
| DPYD c.1129-5923C>G | Causal HapB3 base, activity 0.5 | That allele is `not_covered`. The proxy c.1236G>A is not a substitute. Activity score 2 is unavailable. |
| VKORC1 rs9923231 | Warfarin algorithm input | `not_covered`. The dose is withheld. The site is not called C/C. |
| MCM6 rs4988235 | Regulatory variant for the LCT record | `not_covered`. No persistence phenotype was retrieved in any case. |
| CYP2C19 \*17 | Promoter or upstream variant used in the metabolizer map | `not_covered`. Rapid and ultrarapid cannot be excluded, and \*1 is not the default. |

A genome assay is more likely to sequence these positions than an exome capture. Likelihood is not validation. Each assay version lists the intervals it claims.

### W8. An unphased VCF does not name a haplotype

Phase is required for APOE when both sites are heterozygous, for TPMT \*3A, for SLCO1B1 \*15, for NAT2 cores, for CYP1A1 \*2B, for GC isoforms, and for a CBS cis claim. Statistical phasing, read-backed phasing, and parental phasing are different observations. None of them is present merely because the file is a VCF. `phase_unknown` blocks the haplotype name and leaves the site genotypes reportable.

Trio analysis can supply phase. It is optional. It does not create a phenotype rule, and it is not required for a single-site result such as VKORC1 rs9923231 or a homozygous call.

### W9. Mitochondrial variants are outside this knowledge base

No gene among the 44 is a mitochondrial gene. SOD2 is a nuclear gene whose product is mitochondrial. WGS can include the mitochondrial genome. WES often does not, or includes it without the same validation as the nuclear exome. There is no phenotype rule here for an mtDNA variant, no inheritance model for heteroplasmy, and no dependency edge from SOD2 rs4880 to the mitochondrial genome. A mitochondrial call would be `rule_not_available` for this knowledge base even after analytical validation.

### W10. Repeat expansions are outside this knowledge base

No locus in the 44 is a repeat expansion. Short-read VCF genotypes do not represent expansions reliably. Document 62 leaves `repeat_expansions_detectable` optional because no current phenotype rule uses one. A future expansion locus would need its own assay validation and its own rule. It would not inherit a CYP diplotype model.

### W11. Mosaicism is not inferred from allele fraction

A heterozygous fraction is not mosaicism. A mosaic claim needs the assay's stated limit of detection and a sample type. Document 62 does not allow that inference. WES and WGS allele fractions vary with capture, mapping, and contamination. None of the retrieved pharmacogenetic rules uses mosaicism as an input. A mosaic flag without a validated fraction is `low_quality` for that claim. Germline phenotype rules are `not_applicable` to an unlabeled tumor, which is the TP53 case already specified.

### W12. Clinical and inheritance inputs are not variant records

HPO terms are absent from the knowledge base. They are not required for a CPIC thiopurine or warfarin rule. They would become required only if a later, explicit decision added diagnostic interpretation. That decision is not implied by offering WES or WGS.

Inheritance models are not implemented. Zygosity strings do not produce a recessive diagnosis. Segregation and an optional trio can support phase or a de novo observation. They do not turn HFE, AHCY, or TP53 into a diagnosis.

Partner genes and covariates are also absent from a VCF: NUDT15, ABCG2, HLA-A, CYP4F2, rs12777823, warfarin covariates, drug history, and iron studies. Detecting a variant in TPMT or VKORC1 does not fill them.

A called variant with adequate analytical support is still not a clinical interpretation. The interpretation needs the rule version, the evidence class, the phenotype map, and the missing-data behavior in document 83.

## What can be shared across WES and WGS

These parts of the dependency model are method-independent once the inputs exist:

- Gene identity for the 44 records, and the five external inputs as references rather than as implied results.
- The GV, AD, FN, and PH relationships, including the refusal to calculate a phenotype where PH-11 or PH-12 applies.
- Failure states and the rule that a missing result stays missing.
- Joint patterns in document 82, which care about phenotypes and carrier status, not about how the laboratory produced them.
- Version binding in document 85. The knowledge version is independent of the assay version, and both have to be named.
- Conflict handling. DF entries are properties of the knowledge, not of the sequencer.

## What requires assay-specific validation

| Dependency | Why the method does not settle it |
|---|---|
| Interval list and gaps | Capture and filtering differ by kit, by laboratory, and by version. |
| CYP2D6 copy number, hybrids, and dropout | Needs a locus-specific strategy on both exome and genome data. |
| HLA typing | Needs a typing method and a stated resolution. |
| GSTM1 and GSTT1 copy number | Needs a deletion method and a control. |
| Deep intronic and regulatory sites | Must be on that assay's validated list. |
| Phase method | Read-backed, statistical, and trio phase are different claims. |
| Mitochondrial genome, repeats, and mosaicism | Not current rules. A later rule would validate the class on that assay. |
| Limit of detection and contamination | The assay's own thresholds. They are not copied from another pipeline. |

## Readiness statement

The dependency model can accept a WES or WGS result that arrives as structured genotypes plus the laboratory fields in document 62. It cannot accept a VCF path as a complete input. For the genes whose phenotype rules were retrieved, readiness is the same list as document 63: defined alleles, phase where a haplotype requires it, copy number where activity requires it, HLA resolution where a carrier rule requires it, and explicit missing-data states everywhere else.

No current gap is closed by renaming a panel to WES or WGS. No production file was changed.
