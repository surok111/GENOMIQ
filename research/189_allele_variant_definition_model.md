# 189. Allele and variant definition model

Accessed 23 November 2026. Design only. PharmVar was not opened. No allele row is filled by this document.

## Four layers that must not collapse

| Layer | Question it answers | Example that must stay in its layer |
|---|---|---|
| Molecular identity | What sequence difference is this? | rs9923231 on a named accession |
| Definition evidence | Which source says these variants constitute this name? | A CPIC workbook row, dated |
| Functional interpretation | What activity does that source assign? | CYP2C9*3 clinical no function, activity 0, biochemical decreased |
| Phenotype assignment | What class does a diplotype receive under a rule? | A separate step, document 190 |

A star printed in `kb_genotypes.genotype` is none of these four until it is parsed and linked.

## Variant identity

A variant row requires a versioned sequence. Coding HGVS requires a transcript version. Genomic HGVS requires an assembly. Protein HGVS requires a protein version. An rs id is a representation that may point at the variant after a snapshot says so. Document 31’s esummary calls did not return coordinates, so existing rs tokens are not back-filled with positions.

Conflicting notations are two representations and, when both are cited, a conflict. CYP2D6*4 at 1846 versus 1847 stays unresolved until the numbering note is opened. The model can hold both strings. It must not pick one.

## Allele definition

```text
allele
  gene
  kind: star | hla_group | hla_sequence | haplotype | structural | single_variant | repeat
  name: "*4" | "B*15:02" | "ε4"
  authority: CPIC_workbook | PharmVar | IMGT_HLA | local_unreviewed

allele_definition
  version
  status: complete | partial | structural_unresolved | label_only
  variants[]:
    representation
    role: defining | supporting
    required: true | false
  missing_defining_variants[]   -- explicit, never defaulted to reference
  suballele_of -> allele_definition or null
  copy_semantics: single | duplicated_haplotype | gene_deletion | hybrid | repeat_count
```

`label_only` is the state of every current star that has no opened definition. Phenotype rules reject it.

`partial` means the source named the allele and at least one defining variant, and also named a gap. CYP2D6*5, whose function sheet had no nucleotide difference and whose breakpoints were not in the file, is `structural_unresolved`, not `complete`.

`suballele_of` holds PharmVar-style finer names when a source provides them. None were imported.

Supporting variants do not by themselves identify the allele. Defining variants do. A genotype that matches only a supporting variant is not the star.

## Phase inside a definition

TPMT*3A, SLCO1B1*15, NAT2 cores, APOE, and HFE C282Y with H63D need a phase attribute on the defining set.

| Phase value | Meaning | Rule behavior |
|---|---|---|
| in_cis | The source defines the variants on one haplotype | The allele can be asserted only if the observation is phased or the assay returns the haplotype |
| unknown | Two heterozygotes and no phase | `phase_unknown`. The star is not assigned |
| not_applicable | One variant defines the allele | Phase is not required |

Unknown phase is not stored as trans.

## Copy number and structure

A duplication allele is not the text `xN`. The definition says which haplotype is duplicated. The observation supplies an integer. Activity multiplication happens in the phenotype system, and only if that system defines the product. A missing integer does not become 2.

GSTM1 and GSTT1 null are gene-content alleles. Without a breakpoint or a validated copy-number method they stay `structural_unresolved`. A failed assay is a no-call, not a null.

Hybrids are structural alleles. They are not a second copy of a normal star.

HLA two-field names are `hla_group`, not `hla_sequence`. Document 43 did not retrieve sequences. A two-field call matches a group. It does not match one IMGT allele. A negative is the assay’s allele menu, stored on the assay version, intersected with the group. It is not “HLA-B reference.”

Repeats, when a source defines them, use `repeat` and a repeat count. UGT1A1*28 is a TA count in the DPWG text already read. A SNV observation does not satisfy that definition.

## Observations versus definitions

```mermaid
flowchart LR
  raw[Genotype observation raw text or VCF]
  parse[Parse against definition versions]
  dip[Diplotype or failure state]
  raw --> parse --> dip
```

The observation keeps the raw bytes. The diplotype, if any, points at definition versions. Re-parsing against a later workbook creates a new diplotype link. It does not edit the observation.

An incomplete assay is represented by the assay version’s allele menu. If the menu does not include a defining variant, the parser must not emit the complementary star as reference. The state is `not_covered` for that variant and `incomplete` for any allele that needed it.

## Conflicts between definitions

Two authorities can define the same display name. Each definition version cites its snapshot. NAT2 legacy `*6A` and the CPIC core `*6` are different definition rows. A local string `*6A` links only to a crosswalk claim, and document 36 says that crosswalk was not established. The model stores the failed crosswalk as `label_only` plus a conflict. It does not alias them.

## What a rule is allowed to see

| Definition status | Phenotype rule | Molecular display |
|---|---|---|
| complete | Allowed if the assay covered every required defining variant | Allowed |
| partial | Allowed only for conclusions the source attaches to the variants that were present | Allowed, with the gap listed |
| structural_unresolved | Refused | The name may be shown as unresolved |
| label_only | Refused | The raw token may be shown as unparsed |

## Migration note

Existing stars move to `label_only` until a workbook row is attached. Document 57’s computable diplotypes are the first candidates for promotion, and only where documents 30 and 46 already recorded the defining variants. This document does not promote them.
