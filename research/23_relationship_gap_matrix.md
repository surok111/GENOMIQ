# 23. Relationship-gap matrix

Audit date: 23 November 2026.

A relationship is usable for deterministic reasoning when the system can name the two entities, the type, the direction, the conditions, the exceptions, and the evidence, and can refuse to fire when a condition is unknown. A sentence that mentions two genes is not that relationship.

Gap classes:

- `MISSING_ENTITY`
- `MISSING_ATTRIBUTE`
- `MISSING_RELATIONSHIP`
- `MISSING_CONDITION`
- `MISSING_EVIDENCE`
- `MISSING_PROVENANCE`
- `MISSING_CONTEXT`
- `UNSTRUCTURED_ONLY`
- `NOT_SUPPORTED_BY_CURRENT_SCOPE`

One gap can carry more than one class.

## How relationships exist today

| Mechanism | What it can express | What it cannot express |
|---|---|---|
| Genotype row | One genotype string maps to one phenotype label, one risk sentence, and sometimes one recommendation sentence | A rule with inputs, a second gene, a laboratory limit, or two disagreeing sources |
| Pharmacogenomic row | One drug-and-genotype string maps to one effect sentence and a source phrase | Drug identity, evidence class, FDA section, or “not tested” |
| Bullet | Free text under a gene | A traversable edge |
| Group interaction section | Only the folate file has one. Rows are gene-combination sentences | A typed joint influence with evidence class |
| `KNOWN_VARIANTS` | A name maps to bases or, for three DPYD alleles, an HGVS string | Function, transcript, phase, population, or recommendation |
| Interpreter alert | A genotype key maps to a fixed sentence | A derivation. The sentence is authored in code |

## Matrix

### Identity and sequence

| Relationship | Direction | In the KB | Gap | Why inference stops |
|---|---|---|---|---|
| Gene → has official symbol → HGNC symbol | many aliases to one symbol | Partial header text | `MISSING_ATTRIBUTE`, `UNSTRUCTURED_ONLY` | `LCT` is the only alias treated deliberately. Other aliases cannot be joined to an external record. |
| Gene → located at → genomic interval on a named build | gene to coordinates | Rare prose | `MISSING_ATTRIBUTE` | A variant cannot be checked for “inside this gene” or for build mismatch. |
| Gene → has clinically used transcript → RefSeq or Ensembl transcript | one-to-many, with one preferred | Absent as a rule | `MISSING_ENTITY`, `MISSING_ATTRIBUTE` | The same c. change can fall in different exons on different transcripts. |
| Variant → described as → HGVS on that transcript and that build | variant to name | Partial (DPYD, a few ClinVar lines) | `MISSING_ATTRIBUTE` | Letter pairs (`C/T`) are not variant identity. The matcher already refuses bare MTHFR `TT` for this reason. |
| rs id → denotes → variant on a build | many ids can collide historically | Partial strings | `MISSING_ATTRIBUTE`, `MISSING_PROVENANCE` | No rs-merge or build version. |
| Star allele → defined by → set of variants | one-to-many | Absent | `MISSING_ENTITY`, `MISSING_EVIDENCE` | PharmVar returned HTTP 401. A star name cannot be expanded to its defining sites except three DPYD strings in code. |
| Haplotype → phased combination of → variants | ordered alleles on one copy | APOE two-SNP cell only | `MISSING_RELATIONSHIP`, `MISSING_CONTEXT` | Phase is not a result field. APOE E4 cannot be derived from two unphased SNPs. |
| Diplotype → pair of → haplotypes plus copy number | two parental copies | Star strings | `MISSING_ATTRIBUTE` | `*1/*1xN` does not say which copy is multiplied or the integer N. |

### Function

| Relationship | Direction | In the KB | Gap | Why inference stops |
|---|---|---|---|---|
| Variant → molecular consequence → sequence ontology term | variant to consequence | Prose | `UNSTRUCTURED_ONLY` | Missense, splice, and regulatory effects cannot be filtered. |
| Variant or allele → assigned function → no, decreased, normal, increased, uncertain | allele to function value | Words inside phenotype cells | `MISSING_RELATIONSHIP` | Phenotype is pre-written. It is not the sum of allele functions. |
| Allele → activity value → number used by a guideline | allele to score | DPYD scores in prose for bands, not per allele | `MISSING_ATTRIBUTE` | Activity score 1 versus 1.5 versus 0.5 cannot be calculated for a new diplotype. |
| Diplotype → phenotype under a named rule → metabolizer or function label | rule output | Row label | `MISSING_RELATIONSHIP`, `MISSING_CONDITION` | A diplotype missing from the table has no phenotype. Uncertainty (“indeterminate”, “possible intermediate”) is not a state machine. |
| Copy number → changes → activity | CN to function | CYP2D6 xN string; GSTM1/GSTT1 null label | `MISSING_CONDITION` | A duplication of a no-function allele is not the same as a duplication of a normal allele. The data cannot say which. |
| Gain-of-function versus loss-of-function → different clinical class | same gene, opposite direction | PCSK9 and LPL words | `UNSTRUCTURED_ONLY` | The system cannot block a protective LOF rule from firing on a pathogenic GOF variant. |

### Mechanism and pathway

| Relationship | Direction | In the KB | Gap | Why inference stops |
|---|---|---|---|---|
| Gene → encodes → protein | gene to product | Prose | `UNSTRUCTURED_ONLY` | No protein id, isoform, or domain. |
| Protein → catalyzes or transports → molecule or drug | activity | Prose | `UNSTRUCTURED_ONLY` | “Substrate” is a word in a table, not an edge with evidence. |
| Gene → member of → pathway | many-to-many | Folate and antioxidant narratives | `MISSING_RELATIONSHIP` | Joint pathway membership cannot be queried. |
| Several genes → jointly influence → one metabolite | many-to-one | Folate interaction rows | `UNSTRUCTURED_ONLY`, `MISSING_EVIDENCE` | The rows state clinical risk, including anticoagulation language that document 20 did not approve. A pathway edge must not be stored as that clinical sentence. |
| Variant → context (cofactor, smoking, diet) → residual function | conditional | CYP1A2 smoking bullet; folate B-vitamin bullet | `UNSTRUCTURED_ONLY`, `MISSING_CONTEXT` | The condition is not an input, so the phenotype label is unconditional. |

### Pharmacogenomics, including many-to-many cases

| Relationship | Direction | In the KB | Gap | Why inference stops |
|---|---|---|---|---|
| Phenotype → changes → drug exposure | phenotype to PK direction | Prose and rows | `UNSTRUCTURED_ONLY` | Direction, magnitude, and analyte (parent versus active metabolite) are not separate. |
| Exposure → contributes to → efficacy or toxicity | PK to clinical effect | Often the same sentence | `MISSING_RELATIONSHIP` | FDA section 3 is exposure without an established safety effect. The current cells do not store that distinction. See document 20 for PPIs, metoprolol, tamoxifen, and atorvastatin. |
| Recommendation → applies when → phenotype and co-gene state and population | conditional rule | Conditions buried in sentences | `MISSING_CONDITION`, `MISSING_CONTEXT` | TPMT 30–80% is written as NUDT15 normal. CPIC also has a no-result row. The matcher cannot see NUDT15. |
| Two genes → jointly determine → one dose | many-to-one | TPMT/NUDT15 text; VKORC1/CYP2C9 text | `MISSING_RELATIONSHIP` | A TPMT-only result cannot be combined with an absent gene. A VKORC1 genotype cannot legally emit a percent dose. |
| HLA allele → drug → adverse reaction, with a second HLA locus as a modifier | conditional | HLA-B*15:02 row; HLA-A*31:01 in the same file as text | `MISSING_ENTITY` for HLA-A as data; `MISSING_CONDITION` | Document 20 left the “even if no alternative” sentence unresolved because CPIC rows were not phenotype-keyed in the extract. The relationship is clinically real and not yet a rule. |
| HLA-B*57:01 → abacavir; HLA-B*58:01 → allopurinol | allele-specific | Named in prose as “other alleles” | `MISSING_ENTITY` | No genotype cell, so no match. Importance of the allele does not create a match to *15:02. |
| SLCO1B1 function and ABCG2 function → statin choice | two transporters to one drug class | SLCO1B1 only | `MISSING_ENTITY` | CPIC statin recommendations use more than SLCO1B1 for some drugs. ABCG2 is not a record. Deriving a rosuvastatin action from SLCO1B1 alone is incomplete. |
| CYP4F2 → adjusts → warfarin algorithm output | optional modifier | Absent | `MISSING_ENTITY` | The 2017 CPIC PDF contains an optional CYP4F2 adjustment. It is not in the VKORC1 file. Silence is not a decision that the adjustment is zero. |
| Drug → interacts with → another drug given a genotype | drug-drug-gene | Scattered phrases | `MISSING_CONTEXT` | No concomitant-medication input. |
| Recommendation → sourced from → one guideline version or one label section | statement to source | Source words inside the cell | `MISSING_PROVENANCE`, `MISSING_EVIDENCE` | CPIC, FDA, and a DPWG annotation cannot be stored as three edges. Document 20 found conflicts and blocked several lead sentences. |

### Disease, inheritance, and phenotype

| Relationship | Direction | In the KB | Gap | Why inference stops |
|---|---|---|---|---|
| Genotype → associated with → disease | gene or variant to disease | Risk cells, some OMIM numbers | `UNSTRUCTURED_ONLY`, `MISSING_EVIDENCE` | Association, Mendelian causation, and prescribing action share a cell. |
| Genotype → pathogenicity classification → ACMG/AMP class with criteria | variant to class | Local ACMG column | `MISSING_EVIDENCE`, `MISSING_PROVENANCE` | The column is not a ClinVar or ClinGen record. |
| Zygosity + inheritance mode → disease likelihood | conditional | Inheritance words in a few diseases | `MISSING_RELATIONSHIP` | Heterozygous AHCY is described as usually asymptomatic in prose. The matcher has no recessive rule, so it also cannot protect against inventing one. |
| Compound heterozygote → two pathogenic alleles in trans → recessive disease | phase-dependent | One HFE note | `MISSING_CONTEXT` | Phase and parental origin are not results. |
| Phenotype term → supports → disease or gene | many-to-many | Absent | `MISSING_ENTITY`, `NOT_SUPPORTED_BY_CURRENT_SCOPE` | No HPO terms. A feature list cannot suggest genes. This is a future capability, not a claim that the current product already offers diagnosis. |
| Penetrance → limits → positive predictive value | condition | Absent | `MISSING_ATTRIBUTE` | A pathogenic class cannot be turned into “will develop disease.” |

### Population, laboratory, and patient context

| Relationship | Direction | In the KB | Gap | Why inference stops |
|---|---|---|---|---|
| Allele → frequency in → a named dataset and population | observation | Occasional “Europe” or percent text | `MISSING_PROVENANCE` | A frequency must not be used as a phenotype. It also cannot support a “rare therefore pathogenic” shortcut. |
| Ancestry or population → constrains → which dosing rule applies | condition | One VKORC1 paragraph | `MISSING_CONDITION` | The warfarin rule is ancestry-dependent. No other rule has a typed population constraint. Ancestry is not a genotype. |
| Test method → can detect → variant class | lab to analytic range | Absent | `MISSING_CONTEXT` | A negative gene result is indistinguishable from “not tested” or “not detectable by this assay.” |
| No-call or uncovered region → blocks → phenotype assignment | negative condition | Absent | `MISSING_CONDITION` | CYP2D6 and HLA interpretations are especially unsafe when CNV or a specific allele was not assayed. |
| Patient context (age, pregnancy, prior drug tolerance, organ function, other drugs) → gates → recommendation | condition | Inside a few sentences | `MISSING_CONTEXT` | The genetic row fires without the gate. |

## Relationships that are not one-to-one

These are the gaps that a wider gene list would not fix.

1. **Several genes, one decision.** Thiopurine starting dose depends on TPMT and NUDT15 together. Warfarin starting dose depends on VKORC1, CYP2C9, and, in the CPIC 2017 guideline, ancestry and optional CYP4F2 and rs12777823. Statin choice depends on the drug plus SLCO1B1 and, for some drugs, ABCG2. Carbamazepine depends on HLA-B*15:02 and HLA-A*31:01, plus whether the patient is naive.

2. **One gene, opposite variant effects.** PCSK9 loss-of-function and gain-of-function are different biological directions. A single “PCSK9 variant” edge would erase that. The current file already contains both a “no correction” bullet and a dose-reduction bullet. Document 20 did not approve either as a rule.

3. **One nucleotide change, many transcripts.** Without a transcript, a c. notation is not stable. DPYD is the only gene where the file approaches HGVS, and even there the activity rule is prose.

4. **Phenotype from a combination, not a single site.** APOE isoform, CYP diplotype, DPYD activity score, and HLA diplotype are combinations. The database stores the combination only when someone has already written the row.

5. **Effect conditional on clinical context.** The same HLA-B*15:02 allele does not mean the same carbamazepine action before treatment and after three months of tolerance. The file has both sentences. The matcher returns the genotype row. It does not ask whether the patient is naive.

6. **Result conditional on phase, copy number, or zygosity.** Recessive disease, CYP2D6 ultrarapid metabolism, and GSTM1 null all require dosage or phase. The knowledge base stores labels. It does not store the measurements those labels require.

## Suitable for deterministic inference later

A relationship is a candidate for a future rule only when all of the following are stored:

- evidence class is guideline or regulator, not a level-3 association and not a local synthesis;
- the source version is named;
- every gene the rule mentions is either present in the input or explicitly “not tested,” and the source says what to do in that case;
- laboratory method is sufficient for the variant class;
- conflicts recorded in document 20 are resolved by a specialist where that document required one.

Until then, the safe deterministic behavior is to return the matched row as an untyped quotation and to withhold any conclusion that would require a missing edge. That withholding is not implemented as a general rule today. The interpreter still emits authored alerts.

## Evidence note

The multi-gene pharmacogenomic patterns above are taken from CPIC materials already retrieved for TPMT/NUDT15, warfarin (2017 PDF), HLA guidelines, and the statin guideline URL used in document 20. ABCG2 and CYP4F2 were not added to the knowledge base. Their absence is a gap, not a finding that CPIC ignores them. HPO, ClinGen, gnomAD, and PharmVar relationships are identified from the scope of those resources and were not loaded.
