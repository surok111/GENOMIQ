# 62. Laboratory input schema specification

Accessed 23 November 2026. This is a technology-independent specification for a future deterministic interpreter. It is not a database migration and not a claim that any current assay emits these fields.

Two labels are used on every field.

- `rule_input` — a retrieved phenotype or allele rule cannot be applied without it. The rule is named.
- `local_specification` — a refusal or identity rule defined in this project so that a missing value cannot become a normal result. It is not a CPIC or DPWG field name.

WES and WGS are sequencing methods. They are not evidence that a variant class was validated. A whole-genome assay that does not claim CYP2D6 copy number, HLA typing, or a GSTM1 control does not satisfy those rules. A targeted panel that does claim them can satisfy them. Scope is the assay’s validated content, not the theoretical content of the method.

No patient name, date of birth, or medical-record number belongs in a research document. The sample identifier below is an opaque laboratory token.

## A. Sample and test identity

| Field | Meaning | Values | Requirement | Level | Source | If missing |
|---|---|---|---|---|---|---|
| sample_id | Opaque token for the tested material | string | local_specification, mandatory before any result is stored | sample | laboratory | Refuse the whole result. Do not calculate |
| test_id | This performance of the assay | string | local_specification, mandatory | sample | laboratory | Same |
| assay_id | Method identifier | string | local_specification, mandatory | assay | laboratory | `not_tested` for every gene. The method is unknown |
| assay_version | Version of that method | string | local_specification, mandatory | assay | laboratory | `not_tested`. A name without a version is not a scope |
| genome_build | Assembly of any coordinate | GRCh37 or GRCh38, stated | rule_input when a coordinate is used. Mandatory for VCF-like input | assay | laboratory | `ambiguous_variant` for every coordinate. Do not guess the build |
| reference_sequence | Accession and version for each gene that uses HGVS | for example NM_000110.4, NG_008376.4 | rule_input for HGVS alleles | gene | laboratory or RefSeq, and the source must be named | `ambiguous_variant`. NM_000110.3 and NM_000110.4 are not interchangeable |
| test_date | Date the laboratory reported | date | local_specification, optional | sample | laboratory | Allowed to be empty. Do not invent it |
| test_scope | List of genes and variant classes the assay validates | structured list | rule_input | assay | assay specification | Every gene not on the list is `not_tested` |
| sample_type | Blood, saliva, tissue, tumor | controlled list | local_specification, conditional for TP53 and any somatic claim | sample | laboratory | Germline rules are not applied to an unlabeled tumor. Emit `not_applicable` rather than a germline phenotype |
| germline_or_somatic | Which interpretation is intended | germline, somatic, unknown | local_specification, conditional | sample | laboratory | `unknown` is not germline |

## B. Assay coverage and limitations

These fields are assay-level. They describe the validation, not one sample’s reads.

| Field | Meaning | Requirement | If missing |
|---|---|---|---|
| genes_tested | Gene symbols on the validated menu | rule_input | Gene absent from the list is `not_tested` |
| regions_interrogated | Genomic intervals actually validated | rule_input for any negative call | A negative result without an interval is `not_covered`, not reference |
| exons_and_introns | Exons and the intronic windows included | rule_input for DPYD HapB3, CYP2C19 *17, and any intronic site | That site is `not_covered` |
| regulatory_regions | Promoters and enhancers on the menu | rule_input for VKORC1 rs9923231, MCM6 rs4988235, and promoter SNPs | Those sites are `not_covered` if not listed |
| known_gaps | Intervals the assay does not claim | local_specification | If the gap list is absent, no negative call is allowed in a region that was not positively listed |
| minimum_coverage | Validated depth for a negative call | local_specification | Below the assay’s own threshold, or no threshold stated: `low_quality` or `not_covered`. Do not copy a universal depth from another assay |
| minimum_variant_allele_fraction | Lowest fraction the assay claims | local_specification, conditional for somatic and mosaic claims | A heterozygous germline call does not need a somatic fraction. A mosaic claim without a fraction is `low_quality` |
| detection_limit | Smallest event the assay claims | local_specification | Structural, copy-number, and repeat claims are `not_applicable` for that class |
| allele_dropout_risk | Stated for homologous genes | rule_input for CYP2D6 and HLA | A *1 call without a dropout statement is not evidence that a variant was absent |
| pseudogene_limitation | CYP2D7, CYP2D8, and HLA homology | rule_input for CYP2D6 and HLA | Hybrids and HLA alleles are `structural_variant_unresolved` or `ambiguous_variant` |
| structural_variants_detectable | yes, no, or limited, with the classes named | rule_input for CYP2D6 *5 and hybrids, GSTM1, GSTT1 | If no, those alleles are `not_tested`, not absent |
| copy_number_detectable | yes or no, and the genes | rule_input for CYP2D6, GSTM1, GSTT1 | If no, copy number is `copy_number_unknown` |
| repeat_expansions_detectable | yes or no | local_specification | No current phenotype rule in the 44 uses a repeat expansion. The field stays optional |
| mitochondrial_detectable | yes or no | local_specification | No gene in the 44 is mitochondrial. Optional |
| mosaicism_detectable | yes or no | local_specification | Optional. Do not infer mosaicism from a heterozygous fraction |

A whole-exome or whole-genome order does not fill this table. The laboratory’s validation statement does.

## C. Variant-level information

Essential for identity: genome build, chromosome, position, reference allele, alternate allele, and a transcript version when the allele is named in coding HGVS. rsID is supporting. It is not sufficient when one rs has several alternate alleles, as with rs6025 and rs1042522.

| Field | Essential or supporting | If missing |
|---|---|---|
| chromosome, position, ref, alt | Essential when the result is a variant rather than a resolved star | `ambiguous_variant` |
| genome_build | Essential with coordinates | `ambiguous_variant` |
| HGVS genomic, coding, protein | Essential for DPYD and for any claim that uses a protein name | `ambiguous_variant` |
| transcript_accession | Essential with coding HGVS | `ambiguous_variant` |
| rsID | Supporting | Allowed to be empty. Do not invent one |
| zygosity or allele_fraction | Essential for a genotype | `no_call` |
| read_depth, alt_count | Supporting quality | Absence does not by itself invalidate a laboratory-reported genotype. Absence plus a failed filter is `low_quality` |
| quality_score, filter_status | Essential to accept the call | Filter not PASS, or the laboratory’s fail value: `low_quality` |
| phase | Essential when two heterozygous sites define a haplotype | `phase_unknown` |
| variant_caller and version | Supporting | Record it when present. Do not block a laboratory star call solely because the caller name was omitted |
| annotation_tool and version | Supporting | Same |

## D. Gene-level and haplotype-level information

| Field | Values, kept distinct | Requirement | If missing |
|---|---|---|---|
| diplotype | star or HGVS pair, or empty | rule_input for CPIC metabolizer genes | Do not build a diplotype from a single rs |
| haplotype_composition | variants on each allele | rule_input for NAT2, SLCO1B1 *15, TPMT *3A, APOE, CYP1A1 *2B | `phase_unknown` or `ambiguous_diplotype` |
| phase_certainty | phased, unphased, not_applicable | rule_input when two sites are heterozygous | `phase_unknown` |
| copy_number | integer per allele, or a total only if the assay says which allele | rule_input for CYP2D6 duplications and for GSTM1/GSTT1 | `copy_number_unknown`. The string xN is this state |
| hybrid_identity | named hybrid or empty | rule_input before a CYP2D6 hybrid is scored | `structural_variant_unresolved` |
| deletion_evidence | method and result | rule_input for CYP2D6 *5 and for a null call | A missing amplicon is not this field |
| allele_function_source | CPIC table name and date, or empty | rule_input | No activity value, so the phenotype is `indeterminate` |
| resolution | full, partial, ambiguous | local_specification | `partial` cannot fill the untested sites with *1 or with normal function |

States that must not be collapsed:

| State | Meaning |
|---|---|
| unknown | The question was not answered |
| untested | The assay did not include the target |
| not_detected | The target was in a validated region and was not found |
| no_call | The assay tried and did not produce a genotype |
| not_applicable | This field does not apply to this gene |
| indeterminate | The rule exists and the inputs do not select one phenotype |

`not_detected` is allowed only with regions_interrogated covering the site and a passing quality flag. Otherwise the state is `not_covered` or `no_call`.

## E. Negative results

| Situation | State | Forbidden reading |
|---|---|---|
| Site tested, reference allele, passing quality | not_detected at that site | Not a normal metabolizer for the gene |
| Interval absent from the validation | not_covered | Not reference |
| Gene absent from the menu | not_tested | Not *1/*1 and not normal function |
| Assay cannot see deletions, hybrids, or copy number | structural class not_tested | Not “no *5” and not “no duplication” |
| Caller returned no genotype | no_call | Not reference |
| Depth or filter below the assay’s own rule | low_quality | Not a phenotype |
| Two heterozygous sites, no phase | phase_unknown | Not a named haplotype |
| Duplication reported as xN | copy_number_unknown | Not ultrarapid |
| Partner gene absent | partner_gene_missing | Not normal function of the partner |

Activity score 2 for DPYD is allowed only when every site that the chosen rule uses was tested and was reference. A panel that tested four sites and found reference is a normal result for those four sites. It is not a statement about untested DPYD variants.

## What this schema does not do

It does not set a universal read depth, a universal allele fraction, or a list of exons that every laboratory must cover. Those numbers belong to the assay validation. It does not treat a research exome as a pharmacogenetic assay. It does not add a clinical recommendation.
