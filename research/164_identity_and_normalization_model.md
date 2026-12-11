# 164. Identity and normalization model

Accessed 23 November 2026. This file says when two records are the same object. It does not assign HGVS, HGNC ids, or PharmVar ids that the project has not retrieved. Document 102 remains the list of unresolved local tokens. Those tokens stay unresolved.

## Three layers of a name

| Layer | Role | Example |
|---|---|---|
| Internal id | Stable primary key of an entity version. Opaque. Never an rs id | A UUID on E-05 |
| External identifier | A value in a namespace, with status on E-08 | HGNC, NCBI Gene, Ensembl, RefSeq, MANE release, HGVS, dbSNP, ClinVar variation id, ClinVar allele id, PharmVar, HLA name |
| Display name | What a report may show | Gene symbol, star name, local genotype cell |

An alias is an external identifier with status `alias` or a display value. A version-specific identifier includes the accession version, the assembly, the allele-definition version, or the HLA resolution. An ambiguous identifier is stored and is not resolved by guessing. An unresolved identifier is stored with status `unresolved` or `definition_unretrieved`.

## Resolution rules

| Object | Same entity when | Different entity when |
|---|---|---|
| Gene | HGNC id matches. If no HGNC id has been copied yet, an authored local gene is one row keyed by its source header, and the symbol is not treated as HGNC | Only the symbol matches a different locus. LCT does not create a second gene beside MCM6 |
| Transcript or protein | Namespace, accession, and version match | NM_000110.3 versus NM_000110.4. A protein accession is not the transcript |
| MANE | The MANE release says this transcript version is the MANE Select, or clinical, for this gene | Another transcript of the same gene. The flag does not delete it |
| Genomic coordinate | Assembly, contig, start, end, and strand match | GRCh37 versus GRCh38, until a stored lift claim maps one region to the other. The lift claim does not merge the rows |
| Variant | The HGVS description matches on the same versioned sequence, or a stored lift maps two genomic descriptions | The same rs id with different alternate alleles. rs6025 and the TP53 rs that carries more than one alternate are this case |
| Star allele | The definition version lists the same variants on the same reference | The star name matches and the defining variants were not read. NAT2 `*6A` and `*7B` stay legacy names |
| HLA | The name and the resolution match | `*15:02` treated as a full sequence allele. `*15:11` is a different name |
| Diplotype | Both allele ids match and the phase requirement matches | Two star tokens in one cell. Unphased heterozygous sites where the definition requires phase |
| Copy number | An integer and the allele it counts | The token `xN` |
| Mitochondrial variant | A description on a pinned mitochondrial reference sequence | A nuclear gene mentioned in a mitochondrial pathway. SOD2 is nuclear |
| Structural allele | The named structure and the evidence that defines the breakpoints or the hybrid | A star number whose structure was not retrieved. CYP2D6 hybrids and `*83` stay unresolved |

## Namespaces

| Namespace | What may be stored | What it must not be used as |
|---|---|---|
| HGNC | Preferred gene id when a release is retrieved | A symbol-only match |
| NCBI Gene | Cross-reference | Primary key |
| Ensembl gene | Cross-reference, version recorded | A silent replacement of HGNC |
| RefSeq | Reference sequence identity, version required | An unversioned NM_ or NP_ prefix |
| Ensembl transcript or protein | Same, version required | Interchangeable with RefSeq without a mapping claim |
| MANE | A release-scoped assertion linking a gene to one transcript version | A reason to drop other transcripts |
| HGVS | Primary description of a variant on one sequence version | A description with no sequence version |
| dbSNP rs | Cross-reference | Primary key. One rs, many alleles |
| ClinVar variation id | Cross-reference to a ClinVar concept | A single genomic allele. Document 142 notes one variation id covering two assemblies in the current ingest |
| ClinVar allele id | Cross-reference when present in a payload that was kept | A substitute for HGVS |
| PharmVar | Allele definition id and version, when a page is retrieved | An empty list. Inaccessible is a source state |
| HLA nomenclature | The name plus resolution | A sequence that was not retrieved |
| Local genotype cell | Display text linked by R-20 | An allele id |

Local parameter tables that already print an NCBI Gene id or an Ensembl id may be copied later as cross-references. Document 102 did not harvest them nucleotide by nucleotide. This specification does not harvest them either. Until that copy is reviewed, those numbers are not preferred identifiers.

## Normalization that is allowed

- Store the original genotype string unchanged, linked to any structured objects that were actually identified.
- Split a multi-diplotype cell into several patterns only as new objects. The original cell remains.
- Record GRCh37 and GRCh38 as separate regions when both coordinates exist.
- Represent a two-field HLA allele as an allele definition whose sequence is absent.

## Normalization that is refused

- Choosing one alternate allele because an rs id was seen.
- Writing AHCY Y328C as p.Tyr328Asp.
- Writing GC letter genotypes as isoform ids.
- Writing F5 `T` as one HGVS allele.
- Choosing one TP53 Pro or Arg protein label while the local labels conflict.
- Rewriting CYP1A2 `-163C>A` as c.-9-154C>A until a mapping claim is stored.
- Collapsing CYP2D6 1846 and 1847 into one display and deleting the other historical label.
- Inferring APOE E2/E4 from the five unambiguous isoform rows.
- Treating the local sentence that calls rs7412 C the ε2 allele as the identity. The summary already read identifies ε2 with rs7412 T. The local sentence is a false display claim.
- Filling a missing partner, a missing copy number, or an untested site with a reference genotype.

## Observation versus definition

A laboratory may submit bases, a star call, or a copy number. The knowledge base accepts the submission as E-19. It asserts E-06 only when the submitted variants satisfy a retrieved definition. A caller’s star label that does not match the definition is stored as an observation with status `unmatched_label`. It is not written back into the definition.

## Unresolved set, carried forward

The following stay unresolved until a source is opened and a review decision accepts the mapping. No identifier is minted for them here.

NAT2 legacy `*6A` and `*7B`. AHCY Y328C. GC rs letter genotypes. F5 `T`. Conflicting TP53 Pro/Arg labels. CYP2D6 hybrids, `*83`, and `xN`. HLA names whose sequences were not retrieved. CYP2C19 `*38` as an unretrieved definition. SLCO1B1 `*5` versus `*15` versus `*14` inferred from 521 alone. DPYD HapB3 as the causal base versus the proxy base: c.1129-5923C>G and c.1236G>A are different variants and both strings stay.

## What the current text key cannot do

`kb_genotypes.genotype` can find a cell. It cannot be the primary key of a variant, an allele, a phase flag, and a copy number at the same time. After the curated layer exists, that column remains the display value pointed at by R-20.
