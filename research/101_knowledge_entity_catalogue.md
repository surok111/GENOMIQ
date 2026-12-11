# 101. Knowledge entity catalogue

Accessed 23 November 2026. An entity here is a kind of thing the knowledge model must be able to point at. It is not a commitment to a table. Provenance entities already specified in document 79 are listed once and not redesigned.

## Molecular

| Entity | Meaning | Stable identity | Versioned? | Can exist without a clinical interpretation? |
|---|---|---|---|---|
| Gene | A locus in the HGNC sense | HGNC id. Symbol is a display attribute | Symbol changes are new display values, not new genes | Yes |
| Transcript | A named RNA accession | RefSeq or Ensembl accession including the version | Yes. NM_000110.3 and .4 are different | Yes |
| Protein | The translation of a transcript version | Protein accession including the version | Yes | Yes |
| Interval | A region on a named assembly | Assembly, contig, start, end, strand | Yes, because coordinates move between assemblies | Yes |
| Variant | One allele at one position, or one described change | HGVS on a versioned sequence, plus assembly when genomic | The description is versioned with its sequence | Yes |
| Allele | A named haplotype or HLA name defined by one or more variants | PharmVar id or HLA name, plus the definition version | Yes. NAT2 cores after March 2024 are a new version | Yes |
| Diplotype | Two alleles of one gene with a phase status | The two allele ids and phase: phased, unphased, or not applicable | The call is an observation. The definition of each allele is versioned separately | Yes |
| Copy-number state | An integer count of a named allele or gene | Gene or allele id, integer, method | The observation is dated. `xN` is not a value of this entity | Yes |
| Structural allele | A deletion, duplication, or hybrid that is not a single substitution | A named structure plus the evidence that defines it | Yes | Yes |

A genotype string in `kb_genotypes.genotype` is not an entity. It is a display value that may later be parsed into a diplotype, a single variant, or left unresolved.

## Functional

| Entity | Meaning | Identity | Versioned? | Without a clinical use? |
|---|---|---|---|---|
| Function category | A label from one system: normal, decreased, no function, increased, uncertain | System name, version, and the label | Yes | Yes |
| Activity value | A number assigned to an allele by a named table | Allele version plus source version | Yes. CYP2D6*41 0.5 and 0.25 are two values | Yes |
| Phenotype definition | The output class of one rule system | System, version, and class name. Metabolizer, transporter function, carrier, and isoform are different systems | Yes | Yes. The class does not require a drug |

One metabolizer enum for all 44 genes is rejected. VKORC1 has no metabolizer class. SLCO1B1 has no activity score. APOE isoforms are not metabolizer classes.

## Clinical

| Entity | Meaning | Identity | Versioned? | Without an interpretation rule? |
|---|---|---|---|---|
| Drug | A substance a rule can name | A stable drug id. The brand string is display | The id should survive a new label | Yes |
| Outcome | A named clinical endpoint | Outcome id plus a definition | Yes | Yes |
| Association | A statistical or clinical link that is not a rule | Claim id from document 79 | Yes | Yes. Most of the 567 rows would be this, after they are read |
| Guideline rule | A normative if-then from a named guideline version | Organization, guideline version, table, row | Yes. Effective date is required | No. A rule is normative by definition. The genes it uses still exist without it |

Disease is not given a separate required entity until a disease record is actually curated. HFE clinical class and TP53 hotspot names are not yet that entity. Forcing a Disease table now would invent diagnoses.

## Laboratory

Assay, tested interval, capability, and the failure states are already specified in documents 62 and 65. This catalogue adopts those states. It does not create a second list. An assay capability can exist with no patient and no recommendation.

## Governance

Claim, Source, Evidence, ClaimEvidence, Conflict, ReviewEvent, and Version are document 79. This audit adds only Rule, as the normative object a future interpreter would execute, specified in document 105. A Rule cites claims. It does not replace them.

## Count

Nine molecular entities, three functional entities, four clinical entities, laboratory entities by reference to documents 62 and 65, and the document 79 set plus Rule. Twenty-one named kinds if the laboratory set is counted as one adopted package and provenance as one adopted package. The point of the split is to stop storing all of them in `kb_genotypes.genotype`.

## Not entities

A parser group. A markdown section. A ClinPGx level number. A universal evidence score. A WES or WGS method name. A patient. None of these identifies a biological or normative object.
