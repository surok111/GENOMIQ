# 103. Relationship semantics

Accessed 23 November 2026. Relationship types already admitted in document 81 are not re-adjudicated. This file says how a type behaves if it is stored. Biological, associative, and normative are different predicates. A deterministic interpreter may use only normative relationships whose inputs are present, plus definitional relationships that identify alleles.

## Definitional

| Relationship | Direction | Cardinality | Deterministic use |
|---|---|---|---|
| Transcript of gene | transcript to gene | many transcripts, one gene | Identity only |
| Protein of transcript | protein to transcript version | one current protein per transcript version | Identity only |
| Variant on interval | variant to assembly-specific interval | many variants, one interval per description | Identity only |
| Variant defines allele | variant to allele, with zygosity and phase role | many variants, one allele; one variant can enter many alleles | Required before a star is asserted |
| Alleles form diplotype | two alleles to one diplotype, plus phase | two to one | Required before a phenotype rule runs |
| Copy number of allele | integer to one named allele | one count per allele per observation | Required when the rule multiplies activity by copies |

These are not clinical claims. They can exist with no drug.

## Functional

| Relationship | Direction | Cardinality | Kind | Deterministic use |
|---|---|---|---|---|
| Allele has activity value | allele version to a number from one source version | many values over time, one current per source | Functional, versioned | Yes, inside that source’s rule |
| Allele has function category | allele version to a category in one system | same | Functional | Yes, inside that system |
| Diplotype maps to phenotype | diplotype to one class, under preconditions | many diplotypes, one class per rule version | Normative | Yes, if preconditions hold. Not if the class was only a local word |

Preconditions include “sites tested,” “phase known,” and “partner not required for this output.” The CYP2C9 score, the CYP2C19 table, the CYP2D6 thresholds, the SLCO1B1 diplotype table, the NAT2 table, the TPMT table, and the APOE isoform pairing are this relationship. They are not one shared predicate with the same output type.

## Associative and biological

| Relationship | Kind | Deterministic use |
|---|---|---|
| Gene in pathway with gene | Descriptive | No |
| Enzyme metabolizes drug, or transporter carries drug | Descriptive until a guideline says otherwise | No, by itself |
| Genotype associated with outcome | Associative. The 567 rows are this, unverified | No |
| Second iron gene may explain HFE discordance | Descriptive | No |
| F2 carrier and F5 carrier | Two independent associations | No combined score |

## Normative multi-gene

| Relationship | Direction | Cardinality | Kind | Use |
|---|---|---|---|---|
| Rule requires phenotype | rule to one or more phenotype outputs | many rules can require the same phenotype | Normative | Yes |
| Rule requires observation | rule to a variant, carrier status, or copy number | many | Normative | Yes |
| Rule requires clinical input | rule to a covariate or history | many | Normative | Yes. Missing input blocks the rule |
| Index result does not imply partner | absence of a gene to a forbidden default | one forbidden default per missing partner | Normative constraint | Yes. This is the “do not assume normal” rule |

The concrete pairs and their status are CG-01 through CG-16. This file does not reopen which pairs qualify.

## Assay

Assay covers interval. Assay can detect a variant class, or it cannot. A negative observation implies absence only inside a covered interval of a class the assay claims. That relationship is normative for calling a negative, and it is already stated in document 62. WES or WGS does not satisfy it.

## What must not be stored as a relationship

Two genes in the same markdown file. A shared parser group. A sentence that mentions both genes without a typed predicate. A ClinPGx level used as if it were an edge weight.
