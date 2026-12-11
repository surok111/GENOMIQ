# 106. Extensibility and domain boundaries

Accessed 23 November 2026. The core is what pharmacogenomics and a later sequence review can share. Extensions are what they must not force on each other.

## Core, shared

Gene, transcript, protein, interval, variant, and the observation-versus-definition split. Assembly and HGVS. Assay capability and the failure states. Claim, source, and evidence from document 79. A rule shell from document 105 with empty clinical outputs allowed.

That core can name a mitochondrial variant, a copy-number state, or a structural allele without knowing whether the question is a drug dose or a diagnosis. It cannot interpret them until an extension supplies a rule.

## Pharmacogenomics extension

Star alleles, HLA names at a stated resolution, activity values, metabolizer and transporter classes, drug, and guideline rules. Multi-gene preconditions from the CG list. This extension is the only one the current 44-gene text can feed, and only for the tokens document 78 permits.

Polygenic scores are not part of this extension. No polygenic method was retrieved for these genes. Adding a score entity now would be an empty abstraction.

## Disease-review extension

Document 89 already bounds it: constitutional small variants first, and copy number or structural variants only when the assay claims them. HPO terms, inheritance, and a reviewer decision are that extension’s own entities. They are not added to the pharmacogenomic rule. A recessive diagnosis is not a metabolizer class. HFE genotype can be cited by both extensions. The clinical iron class belongs to the disease extension and still needs laboratory iron results.

## What the core must accept later without a redesign

| Class | Core fit | What is not yet justified |
|---|---|---|
| SNV and small indel | Variant on a versioned sequence | None |
| CNV | Copy-number state plus interval | A phenotype for GSTM1 or GSTT1 |
| Structural allele | Structural-allele entity | CYP2D6 hybrid calls without a definition |
| HLA | Allele at a stated resolution | Treating two-field as a sequence |
| Mitochondrial | Variant with a non-chromosomal sequence id | No gene in the 44 is mitochondrial. No rule |
| Repeat expansion | A repeat observation, if ever added as a variant class | No current rule. Document 62 leaves the capability flag optional |
| WES or WGS | An assay id and its validated intervals | The method name is not a capability |
| Future assay | A new assay row | It does not inherit another assay’s intervals |

## What was refused

One phenotype enum. One evidence score. One patient graph. One rule that both doses warfarin and diagnoses hemochromatosis. A universal ontology of every relationship in the markdown.

The simple case stays simple: a named CYP2C9 diplotype in, a metabolizer class out, source version attached. The disease extension is not required for that case.
