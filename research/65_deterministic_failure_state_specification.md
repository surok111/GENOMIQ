# 65. Deterministic failure states

Accessed 23 November 2026. These states are for a future interpreter. They are not implemented. They must not be stored as normal, negative, or a single unknown.

Phenotype calculation is prohibited in every state below. A partial molecular observation may still be reported when the table says so. That observation is not a phenotype.

| State | Meaning | Emit when | Partial observation | Review | How it can be resolved |
|---|---|---|---|---|---|
| not_tested | The assay menu did not include the gene or the variant class | Gene or class absent from test_scope | No genotype for that target | No, unless the order was supposed to include it | A new assay that includes it. Not reprocessing |
| not_covered | This region was not in the validated intervals | Site outside regions_interrogated, or inside a known gap | No call at that site | No | A method that validates the interval, or an assay version that lists it |
| no_call | The assay included the target and did not return a genotype | Caller or laboratory emitted no genotype | The failure itself | Yes, if the laboratory can repeat the call from stored reads | Reprocessing if reads exist. Otherwise a new test |
| low_quality | The call failed the assay’s own depth, fraction, or filter rule | Filter not acceptable, or depth below that assay’s threshold | The raw observation, marked failed | Yes | Reprocessing or a new test. Do not lower the threshold inside the phenotype step |
| ambiguous_variant | The name does not pick one molecular allele | Y328C, TP53 Pro/Arg swap, F5 T without HGVS, GC letters without strand, one rs with several alts | The raw string, unmarked as a phenotype | Yes, for identity | A transcript-pinned HGVS from existing results, or a new test if the base was never read |
| ambiguous_diplotype | More than one diplotype fits the variants | 521 TC or CC; unphased NAT2; *6A without a crosswalk; collapsed *1/*17 and *17/*17 if the source does not say which was seen | The variant list | Yes, if phase or a second SNP might already be in the VCF | Reprocessing if the other variant and phase were read. Otherwise a new test |
| phase_unknown | Two or more heterozygous sites and no phase | APOE double heterozygote, TPMT *3A from raw variants, SLCO1B1 *15, CYP1A1 *2B | The unphased genotypes | Yes | Rephasing from reads or from parental data. Not a new gene |
| copy_number_unknown | A duplication or a null is asserted without an integer and a method | xN; GSTM1 or GSTT1 null without a control | The SNV diplotype, if any, without an activity multiplier | Yes | A copy-number assay. Reprocessing only if the counts were already measured and not copied |
| structural_variant_unresolved | A deletion or hybrid is possible or named but not identified | CYP2D6 hybrid, *5 without breakpoints or a validated deletion call, *83 | SNVs that were actually called | Yes | A structural assay. Not an SNV reread |
| partner_gene_missing | A second gene is required for this interpretation and has no result | NUDT15, ABCG2, HLA-A when the combined row is used, CYP2C9 when a warfarin algorithm is used | The index gene’s own phenotype, if that phenotype exists | No, for the refusal. Yes, if a result exists and was not linked | Add the partner result. Do not expand a panel in this document |
| clinical_input_missing | A measurement or history is required and absent | Iron studies for an HFE clinical class; three-month tolerance for the HLA reconsideration row; warfarin covariates | The genotype | Yes, for the clinical question. Not for the genotype | The measurement. Not another genotype |
| evidence_conflict | Two authoritative rules disagree, or the local file states both directions | DPYD two-decreased and no-function-plus-decreased under CPIC versus DPWG; MTHFD1 toxicity versus protection; unpublished 0.75 beside published 0.5 | The genotype and both citations | Yes, before either rule is chosen | A decision outside this task, or a newly published guideline. Not a preference |
| rule_not_available | No assignment rule was retrieved | The 116 records whose disposition is not a formal phenotype, and any gene marked no model | The genotype and, where document 61 says so, the association sentence | No, unless the disposition is requires_specialist_review or requires_primary_source | Retrieve the primary table, or accept that no phenotype will be calculated |
| not_applicable | A phenotype calculation does not apply | VKORC1 metabolizer request; MTHFR thrombophilia phenotype; TP53 hotspot as a metabolizer score; a somatic sample under a germline rule | The input that does apply, such as the VKORC1 genotype | No | None. Do not invent a class |
| indeterminate | The rule exists and the inputs do not select one class | Uncertain-function allele, such as CYP2C19 *1/*12; TPMT possible-intermediate row with no diplotype; DPYD score requested without the tested-site list | Alleles that do have function values, without summing them into a pretended complete score | Yes, if a function value might exist in a table that was not retrieved | The function table or the missing allele. Not a default to normal |

## Rules that apply to every state

A missing result is not a normal genotype and not normal function. `not_detected` is not one of these failure states. It is allowed only when document 62’s coverage conditions are met, and even then it applies to the tested site, not to the gene’s phenotype.

`evidence_conflict` does not authorize averaging two activity values. `copy_number_unknown` does not authorize the value 2. `partner_gene_missing` does not authorize a normal partner. `rule_not_available` does not authorize a local metabolizer word.

Manual review is a flag. It is not a phenotype. Reprocessing means the bytes already exist and were not interpreted. A new assay means they do not.
