# 190. Phenotype derivation model

Accessed 23 November 2026. Design only. No phenotype in the live tables is recalculated.

## Separation

| Stage | Object | Produced by |
|---|---|---|
| Observed | Genotype observation | The laboratory input |
| Inferred allele | Links to allele definitions, or a failure state | The parser and the assay menu |
| Derived diplotype | Two allele definitions plus phase and copy number | The same parser |
| Derived phenotype | One class in one phenotype system | A rule version |
| Clinical interpretation | A recommendation output | A different rule, which may require the phenotype and must not be implied by it |

A report that shows a phenotype must name the phenotype-system version. A report that shows a dose must name the recommendation rule. They are not the same line.

## Gene-specific systems

There is no universal activity score and no universal metabolizer enum.

| System | Inputs | Output vocabulary | Not defined for |
|---|---|---|---|
| CYP2C9 activity to class | Allele activities from one workbook, sum | The bins of that workbook version | A 521 genotype, a VKORC1 genotype |
| CYP2C19 table | Diplotype | Normal, intermediate, poor, rapid, ultrarapid, indeterminate, likely poor when the source says so | A merged rapid/ultrarapid bucket |
| CYP2D6 activity to class | Activities and integer copy number | The consensus bins of the cited version | `xN`, hybrids, a second gene’s score |
| SLCO1B1 function | A phased diplotype in that gene’s table | Increased, normal, decreased, possible decreased, poor, indeterminate | rs4149056 alone |
| NAT2 acetylator | CPIC cores, not legacy names | Rapid, intermediate, poor, indeterminate | The word “normal” |
| TPMT | TPMT diplotype only | Normal, intermediate, possible intermediate, poor, indeterminate | A thiopurine dose |
| DPYD activity | Named alleles and the tested-site list | The bins of the cited CPIC or DPWG table, separately | A score of 2 when the site list is absent |
| HLA carrier | Two-field presence or absence on a stated menu | Carrier status for one named allele | A metabolizer class |
| APOE isoform | Two phased sites | ε2/ε2 through ε4/ε4 | A disease class |
| VKORC1 | rs9923231 genotype | No phenotype. The genotype is an algorithm input | Any metabolizer request |

Each system is one phenotype-system row. Adding a gene means adding a system or explicitly marking `no_phenotype_system`. The marker is `not_applicable` if a caller asks for a metabolizer anyway.

## Algorithm

```text
function derive(system, observation, assay):
  if system is null: return not_applicable
  if assay cannot observe a required variant class: return not_covered
  alleles, state = resolve_alleles(observation, assay, system.definition_snapshot)
  if state is not ok: return state          -- phase_unknown, copy_number_unknown, ambiguous_diplotype, label_only
  if any required defining variant was not tested: return not_covered
  if system.needs_activity and any allele.activity is null: return indeterminate
  if system.kind is activity_sum:
      score = sum(allele.activity * allele.copies)
      return bin(system.bins, score)
  if system.kind is table:
      row = lookup(system.table, diplotype)
      if row is null: return indeterminate
      return row.class
```

The same observation, system version, and assay version return the same state. There is no probabilistic step and no second model that fills a gap.

Copy number enters only as an integer on the allele the system says to multiply. A duplicated no-function allele does not become ultrarapid. That follows from the sum, not from a special case hidden in prose.

## Conditional rules

A phenotype system may declare preconditions: sites that must have been tested before the highest class is allowed, phase known, and copy number known. DPYD activity 2 is the example. If the precondition fails, the output is `indeterminate` or `not_covered`, not the top class.

Phenotype rules do not accept partner genes. NUDT15 does not change the TPMT class. It changes whether a later recommendation rule may run. Document 191.

## Incomplete and conflicting diplotypes

| Situation | Output |
|---|---|
| One allele resolved, the other `label_only` | `indeterminate`. The resolved allele’s function may be shown as a partial observation |
| Two heterozygous sites, phase unknown, and the system needs phase | `phase_unknown` |
| Copy number token `xN` | `copy_number_unknown` |
| Workbook and a second guideline assign different classes | Two results, tagged with their systems, plus `evidence_conflict` if a caller asked for a single class. No average |
| Local markdown class disagrees with the system | The markdown remains in layer 2. The derived class is the system’s. Both are visible. The local word is not the system output |

Document 57 is the inventory of which current strings match a system. This model does not reclassify them. It defines the only procedure a future runner may use.

## What is refused

- One activity scale for CYP2D6, SLCO1B1, and TPMT.
- A phenotype for a gene because a pathway neighbor has one.
- A phenotype when a mandatory allele activity or a mandatory site is missing.
- Treating “no row in the genotype table” as normal metabolizer.
- Using the `acmg` column of `kb_genotypes` as a phenotype system. Document 22 already records that the header is a local label.

## Disease classes

A gene–disease assertion does not emit a metabolizer. If the disease extension is later approved, its output is a separate result kind: reportable secondary finding, carrier, or not reportable, under that assertion’s zygosity rule. It never writes into a phenotype-system table.
