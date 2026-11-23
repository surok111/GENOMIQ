# 47. Inputs required for phenotype assignment

Accessed 23 November 2026. This is an input list for a future deterministic map. It is not that map, and it is not a prescribing rule.

An untested gene is a missing state. It is not a normal-function result.

## States that must stay separate

| State | Meaning | What it must not become |
|---|---|---|
| Gene not tested | No assay for this gene was run or reported | Normal metabolizer, reference/reference, or negative carrier |
| No-call | The assay ran and did not produce a genotype | A reference allele |
| Insufficient coverage | The regions required by the rule were not read | A normal allele at the unread positions |
| One allele detected, the second unresolved | A hemizygous-looking or incomplete call | A homozygous call |
| Unknown or uncertain function | The allele is named and its function is uncertain or unknown | Decreased or no function |
| Conflicting definitions | Two sources name different functions or scores | A single chosen value |
| Uncertain copy number | Copy number was not measured, or xN has no integer | Ultrarapid, or a default of two copies |
| Missing phase | Two heterozygous sites whose haplotype is required | *5 versus *15, ε2/ε4 versus another pair, *3A, or *2B |
| Novel or unclassified variant | A variant with no function assignment | The reference allele |
| Failed assay | No product and no control, for a deletion test | Homozygous null |

## Required molecular information, by gene

**CYP2C9.** Phased star alleles, or the defining variants, on the CPIC/PharmVar reference. Activity value from the function table: 1, 0.5, or 0. Alleles with no value stop the score. Output is normal, intermediate, poor, or indeterminate. Partner genes are not part of this label.

**CYP2C19.** Phased star alleles with a function from the function table. Output uses ultrarapid, rapid, normal, intermediate, poor, likely intermediate, likely poor, or indeterminate. The full likely-intermediate combinations were not downloaded, so those branches cannot be coded from this note alone.

**CYP2D6.** Phased star alleles, activity value, and an integer copy number for each allele that is duplicated. Hybrid and tandem names have to be the structural alleles, not a SNV called as *1. Score = sum of (value × copies). Then the 2019 thresholds. If the copy number is xN, stop. If the allele is *83, stop, because the switch was not retrieved.

**SLCO1B1.** Phased diplotype, not rs4149056 alone. Function of each allele. Output is increased, normal, decreased, possible decreased, poor, or indeterminate.

**NAT2.** Phased PharmVar alleles after the reference switch at c.803. *6A and *7B are not inputs until a specialist accepts the crosswalk. Output is rapid, intermediate, poor, or indeterminate. There is no normal bin.

**DPYD.** HGVS alleles on a stated transcript version, each with an activity value, and phase when two variants are present. The score uses 0, 0.5, and 1 as published. The announced 0.75 is not an input until the guideline is published. A normal score of 2 requires evidence that the relevant sites were tested and matched the reference. Output is normal, intermediate, or poor metabolizer on the CPIC bins. The DPWG non-score for some compound genotypes has to be stored as a different organization’s result, not folded into the CPIC bin.

**TPMT.** Phased star alleles, including *3A as one haplotype. Function from the 2025 table. *9 and *12 stay uncertain. Output is normal, intermediate, possible intermediate, poor, or indeterminate. The NUDT15 diplotype is a second required input for any joint thiopurine phenotype. It is not required to name the TPMT phenotype itself.

**VKORC1.** rs9923231 genotype on a stated strand and assembly. This does not produce a metabolizer phenotype. Any warfarin calculation also requires CYP2C9 *2 and *3, the clinical variables of the named algorithm, and the ancestry condition in the CPIC text. Those extra inputs are required for the algorithm and are not part of a VKORC1 label.

**HLA-B.** A named allele at a stated field resolution, carrier present or absent, and the assay’s allele set. HLA-A*31:01 is a separate carrier input when the carbamazepine table is used. A two-field name must not be stored as one sequence.

**APOE.** Phased rs429358 and rs7412 on NM_000041.4. Output is an isoform diplotype. Unphased double heterozygotes stop.

## Required assay information

- Which alleles or positions were tested. Untested positions are not reference.
- For CYP2D6, whether copy number and hybrid structure were tested, and the integer result.
- For GSTM1 and GSTT1, whether a control amplicon was present and whether the result is copy number 0, 1, 2, or failure.
- For HLA, the resolution and the ambiguity string.
- For deletion alleles, that the method can see a deletion. A SNV panel cannot assign CYP2D6*5.

## Optional context

Ancestry, drug name, smoking, and concomitant inhibitors change actions in some guidelines. They are not allele-function inputs. They must not alter the activity score. The CYP2C9 paper notes that misclassification is more likely when only *2 and *3 are tested in people who carry other decreased-function alleles. That is an assay-content limit, not an ancestry-based change to *2’s activity value.

## Genes with no input list

SOD2, CAT, GPX1, IL6, TNF, NLRP3, CRP, MTHFD1, VDR, GC, LPL, ACTN3, FTO, PPARG, MTR, and MTRR have no retrieved phenotype formula, so they have no required phenotype inputs. GC still needs phased rs7041 and rs4588 if the isoform name is stored. That name is not a phenotype.

NQO1, HLA-DRB1, HFE, FUT2, F2, F5, PCSK9, CYP1A2, MCM6/LCT, COMT, MTHFR, AHCY, CBS, CYP1A1, GSTP1, GSTM1, GSTT1, and TP53 have no retrieved formula either. Building a phenotype from their local labels would invent a rule.
