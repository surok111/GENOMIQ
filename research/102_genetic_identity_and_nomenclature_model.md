# 102. Genetic identity and nomenclature

Accessed 23 November 2026. No new identifier is assigned to an unresolved variant. Display names remain display names.

## How one thing is recognized

| Object | Accept as the same when | Do not treat as the same when |
|---|---|---|
| Gene | HGNC id matches. NCBI Gene and Ensembl gene id are cross-references | Only the symbol matches. MCM6/LCT is one record, not two genes |
| Transcript | Accession and version match | NM_000110.3 versus NM_000110.4 |
| Variant | HGVS on the same versioned sequence matches, or a lifted coordinate is explicitly mapped | The same rs id with different alternate alleles. rs6025 and rs1042522 are this case |
| Star allele | The definition version lists the same variants on the same reference | The name matches but c.803 was never read, as with NAT2 `*6A` |
| HLA name | The resolution is stored with the name | `*15:02` is treated as B*15:02:01:01 |
| Diplotype | Both alleles are identified and phase is known when the definition requires it | Two stars were written in one cell |
| Copy number | An integer and the allele it counts | The token is `xN` |

Assembly is part of a genomic coordinate. GRCh37 and GRCh38 positions are different identifiers until a stated lift. A dbSNP id is a cross-reference, not the primary key, because one rs can carry several alts.

PharmVar and HLA nomenclature are definition sources. An unread PharmVar page is not an empty allele list. Document 74 already records that the interactive grid was inaccessible.

## Observation versus definition

A laboratory observation is a variant or a copy-number measurement with quality and assay scope. An allele definition is a knowledge object. A diplotype is asserted only when the observations satisfy that definition, including phase. A single-variant genotype, such as SLCO1B1 521 TC, stays a variant observation. It is not promoted to `*1/*5` or `*15`.

## Unresolved identities, left unresolved

| Case | Representation until a source resolves it |
|---|---|
| NAT2 `*6A`, `*7B` | Legacy name. Not a PharmVar core |
| AHCY Y328C | Unresolved token. Not p.Tyr328Asp |
| GC rs letters | Ambiguous genotype. No isoform id |
| F5 T | Ambiguous allele at rs6025 |
| TP53 Pro/Arg | Conflicting local labels. No protein id |
| CYP1A2 -163C>A | Older display. Not automatically c.-9-154C>A in the knowledge base until the mapping is stored as a claim |
| CYP2D6 1846 versus 1847 | One rs, two reference counts. Both strings stay as historical labels of that rs |
| CYP2D6 hybrids and `*83` | Not scoreable alleles |
| HLA two-field names whose sequences were not retrieved | Two-field labels only |
| E2/E4 | Not stored. Must not be inferred from the five unambiguous rows |
| APOE line that calls rs7412 C the ε2 allele | A false display. ε2 remains rs7412 T on the summary already read |

Local gene rows that already carry an NCBI Gene id or an Ensembl id in a parameter table may be copied later as cross-references. This document does not harvest them into a new master list, because that harvest was not re-checked nucleotide by nucleotide.

## What the current text key cannot do

`kb_genotypes.genotype` is the key the interpreter matches. It cannot represent two alleles, a phase flag, and a copy number at once. The identity model above is the replacement key. The text cell can remain as the original display linked to that key.
