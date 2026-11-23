# 83. Missing-data and uncertainty propagation

Accessed 23 November 2026. Research only. This catalogue lists input states that block a downstream conclusion. It uses the fifteen emission states in document 65 and does not add a sixteenth state that means normal, negative, or reference.

A missing result stays missing. `not_detected` is allowed only for a site that document 62 places inside a validated interval with a passing quality flag. That call is about the site. It is not a normal metabolizer and it is not a negative gene.

Twenty input states are catalogued. Several of them emit the same document 65 state. The input state is kept distinct so that allele dropout, an unsupported allele name, and an outdated annotation are not collapsed into one anonymous failure.

## Emission states, restated

| Emission | When it is the result |
|---|---|
| `not_tested` | The validated menu did not include the gene or the variant class. |
| `not_covered` | The site was outside the validated intervals or inside a known gap. |
| `no_call` | The assay included the target and returned no genotype. |
| `low_quality` | The call failed the assay's own depth, fraction, or filter rule. |
| `ambiguous_variant` | The name does not pick one molecular allele. |
| `ambiguous_diplotype` | More than one diplotype fits the variants. |
| `phase_unknown` | Two or more heterozygous sites and no phase. |
| `copy_number_unknown` | A duplication or a null is asserted without an integer and a method. |
| `structural_variant_unresolved` | A deletion or hybrid is possible or named and is not identified. |
| `partner_gene_missing` | A second gene is required for this interpretation and has no result. |
| `clinical_input_missing` | A measurement or history the rule requires is absent. |
| `evidence_conflict` | Two authoritative rules disagree, or the local file states both directions. |
| `rule_not_available` | No assignment rule was retrieved. |
| `not_applicable` | A phenotype calculation does not apply to this request. |
| `indeterminate` | The rule exists and the inputs do not select one class. |

Manual review is a flag on some of these states. It is not a phenotype. Reprocessing applies when the laboratory already has the reads or the counts. A new assay applies when it does not.

## Catalogue

### MD-01. Gene not tested

**Emission.** `not_tested`.

**Unavailable.** Every phenotype, carrier call, activity score, and joint interpretation for that gene. A warfarin dose if the missing gene is CYP2C9 or VKORC1. A thiopurine dose if the missing gene is NUDT15 or TPMT. A carbamazepine both-negative row if the missing gene is HLA-A or HLA-B. An amitriptyline joint cell if either CYP gene is absent.

**Still reportable.** Results for genes that are on the menu and that pass their own checks. The order name, including the words WES or WGS, is not a result.

**Indeterminate.** No. The state is `not_tested`, which is sharper than `indeterminate`.

**Further input.** A new assay whose validated menu includes the gene. Reprocessing does not create a gene that was never tested.

### MD-02. Variant not covered

**Emission.** `not_covered`.

**Unavailable.** Any allele that requires the uncovered site. Activity score 2 for DPYD. A \*1 default on an untested CYP site. A negative HLA allele that the assay does not include. An APOE isoform if one of the two sites is absent. An SLCO1B1 star if rs2306283 was not covered.

**Still reportable.** Sites that were inside the validated intervals and passed quality. Those sites are observations, not a gene-level normal.

**Indeterminate.** No. Coverage failure is `not_covered`.

**Further input.** A method that validates the interval, or an assay version that lists it.

### MD-03. No-call

**Emission.** `no_call`.

**Unavailable.** The genotype at that target and every conclusion that requires it. A GSTM1 or GSTT1 null call when the amplicon failed. A VKORC1 dose input when rs9923231 has no genotype.

**Still reportable.** The fact of the failure. Other passing calls in the same sample.

**Indeterminate.** No.

**Further input.** Reprocessing if stored reads can support a call. Otherwise a new test.

### MD-04. Low coverage or low quality

**Emission.** `low_quality`.

**Unavailable.** A phenotype from that call. A negative or reference reading at that site.

**Still reportable.** The raw observation, marked failed. Other calls that passed the same assay's rule.

**Indeterminate.** No.

**Further input.** Reprocessing or a new test. The phenotype step does not lower the assay's threshold. This catalogue does not set a universal depth.

### MD-05. Allele dropout

**Emission.** `ambiguous_variant` for the affected call. A \*1 or HLA-negative conclusion is withheld. Document 65 does not have a separate dropout state. Dropout is a cause, not a normal genotype.

**Unavailable.** A complete CYP2D6 \*1/\*1. An HLA negative that would require the dropped allele. Any activity score that treats the dropped allele as absent.

**Still reportable.** Variants that were positively observed, without a claim that the homologous sequence was fully interrogated.

**Indeterminate.** The phenotype is withheld. The state name remains `ambiguous_variant` unless the laboratory later shows the dropout was excluded.

**Further input.** An assay statement that addresses CYP2D7, CYP2D8, or HLA homology, or a method that does not depend on the dropped amplicon.

### MD-06. Unknown copy number

**Emission.** `copy_number_unknown`.

**Unavailable.** CYP2D6 ultrarapid or normal calls that depend on a duplication. Any activity multiple. A GSTM1 or GSTT1 null phenotype. The local tokens \*1/\*1xN and \*1/\*2xN.

**Still reportable.** The SNV diplotype, without an activity multiplier, when those SNVs themselves are defined.

**Indeterminate.** The duplication phenotype is not calculated. Integer 2 is not inserted.

**Further input.** A copy-number assay that reports an integer and which allele is copied. Reprocessing only if those counts were already measured and not transferred.

### MD-07. Unknown phase

**Emission.** `phase_unknown`.

**Unavailable.** TPMT \*3A from unphased \*3B plus \*3C. SLCO1B1 \*15. APOE isoform when both rs429358 and rs7412 are heterozygous. CYP1A1 \*2B. GC isoform from an unphased dual heterozygote. A CBS cis claim for 844ins68 and T833C. A recessive compound-heterozygote disease call.

**Still reportable.** The unphased site genotypes.

**Indeterminate.** The haplotype name is withheld. The separate site genotypes are not a substitute haplotype.

**Further input.** Phase from reads or from parental data. That is not a new gene and not a new clinical rule.

### MD-08. Incomplete HLA resolution

**Emission.** `ambiguous_variant`.

**Unavailable.** A four-field identity. A negative call wider than the assayed alleles. The carbamazepine both-negative row if either locus is incompletely typed. Equating \*15:02 with B\*15:02:01:01. The bases of that four-field allele were not read.

**Still reportable.** A two-field positive \*15:02 carrier call when the assay states two-field resolution. That call supports the positive avoidance branches in document 82 and does not support a sequence-level claim.

**Indeterminate.** The unresolved fields stay unresolved.

**Further input.** Typing at the resolution the rule uses, with the included allele list stated.

### MD-09. Incomplete structural-variant detection

**Emission.** `structural_variant_unresolved`, or `not_tested` for that variant class when the assay declares it cannot see the class.

**Unavailable.** CYP2D6 \*5, hybrids, and \*83. A claim of "no duplication" or "no \*5" from an SNV-only panel. GSTM1 and GSTT1 null calls. FUT2 se5 as a structure, which was not given a phenotype rule in any case.

**Still reportable.** SNVs that were actually called.

**Indeterminate.** The structural allele is not scored and is not declared absent.

**Further input.** A structural assay. An SNV reread does not identify a hybrid.

### MD-10. Missing partner gene

**Emission.** `partner_gene_missing` for the joint output only.

**Unavailable.** The thiopurine dose without NUDT15. The carbamazepine both-negative and \*31:01-positive rows without HLA-A. The ABCG2 rosuvastatin half without ABCG2. The warfarin dose without CYP2C9 or without VKORC1. The amitriptyline joint cell without either determinate phenotype. The fluvastatin CYP2C9 half without CYP2C9.

**Still reportable.** The index gene's own phenotype when that phenotype has a single-gene rule: TPMT name, a real SLCO1B1 phenotype, HLA-B\*15:02 positive avoidance, a CYP2C9 phenotype as a CYP2C9 phenotype, a CYP2D6 or CYP2C19 phenotype name.

**Indeterminate.** The joint output is refused. The partner is not set to normal, negative, or \*1/\*1.

**Further input.** The partner result from a validated assay. This catalogue does not expand the 44-gene panel.

### MD-11. Unsupported allele

**Emission.** `indeterminate` when the gene's rule exists and the allele has no value. `ambiguous_variant` when the token is not a defined allele. `rule_not_available` when the gene has no rule.

**Unavailable.** A phenotype that would require a function value for NAT2 \*6A or \*7B, CYP2D6 xN, AHCY Y328C, an uncertain TPMT allele treated as normal, or a local \*2 on GPX1 or NQO1.

**Still reportable.** The raw token, unmarked as a phenotype. Defined alleles in the same diplotype are not summed into a pretended complete score.

**Indeterminate.** Yes, when the rule exists and the allele is uncertain or unknown. Document 65 uses `indeterminate` for that case.

**Further input.** A function table that contains the allele, or a crosswalk that was actually accepted. Local strings are not renamed in this audit.

### MD-12. Conflicting genotype

**Emission.** `evidence_conflict` when two stored statements disagree about direction or class. `ambiguous_variant` when the same call is given two molecular identities.

**Unavailable.** A phenotype or recommendation that would require choosing a side. Examples already recorded: TP53 Pro/Arg cells swapped across columns; MTHFD1 toxicity versus protection; CYP1A2 AC called both slow and intermediate; APOE line 59 calling rs7412 C the ε2 allele.

**Still reportable.** Both citations, as a conflict. The five APOE isoform rows that match the two-site rule, which are a different claim from line 59.

**Indeterminate.** A choice is not made. Review is a flag where document 60 asks for it.

**Further input.** A transcript-pinned identity, or a specialist decision. This audit supplies neither.

### MD-13. Uncertain molecular identity

**Emission.** `ambiguous_variant`.

**Unavailable.** Any function, phenotype, or disease class hung on that name. AHCY Y328C, F5 "T" without an alternate, GC letters without strand, a protein nickname without HGVS, HLA sequence inferred from a two-field name.

**Still reportable.** The raw string.

**Indeterminate.** The identity is unresolved, so the phenotype is not entered.

**Further input.** HGVS on a named transcript and build, from results the laboratory already has, or a new test if the base was never read.

### MD-14. Outdated assay or annotation

**Emission.** No document 65 state means "use the newer label quietly." An unknown assay version is `not_tested` for scope. A known assay whose annotation or coverage is older than the rule version is a revalidation hold on the dependent interpretation. Historical output stays attached to the version that produced it.

**Unavailable.** A refreshed phenotype, dose, or negative call that depends on the changed definition, function value, transcript, or interval list. Examples: a CYP2D6 phenotype pinned to pre-2019 cuts; a DPYD score that assumes 0.75; a NAT2 call that ignores c.803; an HGVS string on NM_000110.3 read as NM_000110.4; a negative call after the validated intervals change.

**Still reportable.** The original versioned result, labeled with the assay version and the knowledge version that were used. Independent genes whose rules did not change.

**Indeterminate.** The stale conclusion is not replaced inside the old report. A new interpretation waits for revalidation.

**Further input.** The current rule version and, where the change is analytical, a new assay or a reprocessing that the laboratory's validation covers. Document 85 separates revalidation from an informational note.

### MD-15. Insufficient clinical context

**Emission.** `clinical_input_missing`.

**Unavailable.** The warfarin dose. The carbamazepine tolerance row. The phenytoin history-dependent branch. An HFE clinical class. A statin recommendation that the 2022 tables limit by kidney, liver, or interacting drugs, to the extent that limit applies. The amitriptyline Table 4 cell outside the dose setting that was read.

**Still reportable.** The genotype or the single-gene phenotype.

**Indeterminate.** The gated recommendation is withheld. The unconditional row is not fired in its place.

**Further input.** The measurement or the history. Another genotype does not supply it.

### MD-16. Ambiguous diplotype

**Emission.** `ambiguous_diplotype`.

**Unavailable.** The star name and its phenotype. SLCO1B1 function from 521 alone. NAT2 from an unphased or legacy core. A collapsed CYP2C19 \*1/\*17 and \*17/\*17 label if the source does not say which genotype was seen.

**Still reportable.** The variant list.

**Indeterminate.** The diplotype is not chosen.

**Further input.** The second variant and phase, by reprocessing if they were already read, or by a new test if they were not.

### MD-17. Evidence conflict between rules

**Emission.** `evidence_conflict`.

**Unavailable.** A single phenotype or dose where the rules disagree. DPYD two-decreased and no-function-plus-decreased under CPIC versus DPWG. A warfarin output that would require CPIC and DPWG to be the same method. An activity value of both 0.5 and 0.75 for HapB3. Local MTHFD1 directions.

**Still reportable.** The genotype and both citations.

**Indeterminate.** Neither rule is averaged. Neither is selected by preference.

**Further input.** A decision outside this task, or a newly published guideline that replaces one side. The July 2026 DPYD note is not that publication.

### MD-18. Rule not available

**Emission.** `rule_not_available`.

**Unavailable.** A metabolizer class for the 116 unsupported records and for genes document 63 marks as having no model. A phenotype for CYP1A2. A secretor class for FUT2. A lactase-persistence rule for every population at MCM6 rs4988235. An APOE drug-label phenotype. The folate interaction sums. The F2 contraceptive alert.

**Still reportable.** The genotype and, where document 61 says so, the association sentence as an association.

**Indeterminate.** No. There is no rule to be indeterminate under, except where MD-11 applies because a rule exists and the allele value does not.

**Further input.** The primary table, or an acceptance that no phenotype will be calculated.

### MD-19. Request that does not apply

**Emission.** `not_applicable`.

**Unavailable.** A VKORC1 metabolizer class. An MTHFR thrombophilia phenotype. A TP53 hotspot treated as a metabolizer score. A germline phenotype on an unlabeled tumor. A co-gene rule for the pairs in pattern 15 of document 82.

**Still reportable.** The input that does apply, such as the VKORC1 genotype or a resolved TP53 germline variant identity once the protein contradiction is removed.

**Indeterminate.** No class is invented.

**Further input.** None. The request is the wrong kind of conclusion.

### MD-20. Indeterminate under an existing rule

**Emission.** `indeterminate`.

**Unavailable.** One phenotype class. Downstream joint cells that require a determinate class. Examples already read: CYP2C19 \*1/\*12; a TPMT possible-intermediate row when the diplotype does not select a class; a DPYD score requested without the tested-site list, which is also MD-02 or MD-09's sibling in LAB-09.

**Still reportable.** Alleles that do have function values, listed without a false total.

**Indeterminate.** Yes. This is the state the rule itself provides.

**Further input.** The missing function value or the missing allele. The default is not normal function.

## Propagation into the joint patterns

| Pattern | Input failure | What can remain | What is withheld |
|---|---|---|---|
| Thiopurine dose | NUDT15 absent, or either phenotype indeterminate | Determinate TPMT phenotype | Every dose cell |
| Warfarin algorithm | Either genotype, any required covariate | The tested genotype | The dose. Optional CYP4F2 and rs12777823 stay unused |
| Carbamazepine | HLA-A absent | \*15:02-positive avoidance | Both-negative and \*31:01-positive rows |
| Carbamazepine | HLA-B not tested | Nothing about HLA-B | Every row, including avoidance |
| Amitriptyline | Either phenotype not determinate | The other gene's phenotype name | The Table 4 cell |
| SLCO1B1 statins | 521 only | The 521 genotype | Every function-based statin action |
| Rosuvastatin | ABCG2 absent | A valid SLCO1B1 phenotype | The ABCG2 half |
| Fluvastatin | CYP2C9 phenotype unreliable | A valid SLCO1B1 phenotype | The CYP2C9 half |
| Phenytoin | HLA-B not tested | CYP2C9 phenotype as itself | Any sentence that calls the case HLA-negative |
| Phenytoin | HLA-B negative, CYP2C9 unknown | The negative, limited to the assay, and the paper's standard-dosing fallback | A CYP2C9-adjusted dose |
| Three CYP genes | One gene failed | The other genes' own phenotypes | Any combined CYP conclusion, which was never a rule |
| F2 or F5 | The other gene absent | A resolved carrier result | A summed score, which was never a rule |
| HFE | Iron studies absent | The genotype | The clinical class |

## States that must stay distinct

| Pair | Why they are not synonyms |
|---|---|
| `not_tested` and `not_detected` | One means the assay did not include the target. The other means a validated target was not found. |
| `no_call` and reference | The assay tried and did not return a genotype. |
| `copy_number_unknown` and two copies | xN has no integer. |
| `partner_gene_missing` and partner normal | The partner has no result. |
| `clinical_input_missing` and the unconditional recommendation | The gate fails. A different row does not fire. |
| `indeterminate` and normal | The rule ran and did not select a class. |
| `evidence_conflict` and a blended value | 0.5 and 0.75 are not averaged. CPIC and DPWG are not averaged. |
| `rule_not_available` and a local metabolizer word | The local word is not a rule. |
| `low_quality` and a lowered threshold | Quality is the assay's rule. The phenotype step does not edit it. |

No production file was changed.
