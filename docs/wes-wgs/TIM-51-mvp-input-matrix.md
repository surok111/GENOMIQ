# TIM-51 — MVP input boundary

Status: recorded as the binding MVP boundary for GenomIQ WES/WGS, from the decisions listed on TIM-51.
This document closes those decisions before parser implementation (TIM-53).
It does not authorize a sequencing pipeline, silent liftover, or analysis of classes marked reject or out of scope.

## Product boundary

The only MVP input is a finished variant-call VCF. FASTQ, BAM/CRAM, and running a sequencing or variant-calling pipeline are out of scope and are rejected. The product does not start alignment or calling.

Supported analysis input is one single-sample germline VCF on an explicitly declared GRCh37 or GRCh38 reference. SNV and small indels are the only classes that proceed through normalization and annotation.

## Decision matrix

| Class | Decision | What is allowed | What is blocked |
| --- | --- | --- | --- |
| FASTQ, FASTA reads, BAM, CRAM, sequencer output | out of scope | None | Upload is rejected. No calling pipeline. |
| Text VCF 4.2, 4.3, 4.4, 4.5, single sample, germline, declared GRCh37 or GRCh38 | normalize | Ingest, preserve, validate, normalize SNV and small indels, annotate | Silent liftover. Treating an undeclared build as GRCh37 or GRCh38. |
| gzip VCF (`.vcf.gz`) of a supported text VCF | normalize | Same path as text VCF after streaming decompress | BCF inside a gzip container. |
| VCF version other than 4.2–4.5, or missing `##fileformat=VCFv4.x` | reject | None | Parse and analysis. |
| BCF | reject | None | Parse. BCF is out of MVP. |
| gVCF (`<NON_REF>`, reference blocks, `END` blocks) | reject | Original bytes may be stored only with status rejected-for-mvp | Normalize, annotate, filter, report as called variants. |
| Multisample VCF (more than one sample column) | reject | None as an analysis case | Silent sample pick. Genotype and inheritance actions. |
| Pedigree (`.ped` or family structure) | out of scope | None | Inheritance, segregation, and compound-het calls from a pedigree. |
| SNV | normalize | Full MVP path when build and reference metadata are present | Genotype filters when GT is missing. |
| Small indel | normalize | Full MVP path, including left-alignment during normalization | Genotype filters when GT is missing. |
| Multiallelic record whose alleles are SNV or small indels | normalize | Preserve the original record and represent each allele without collapsing consequences | Using one ALT as the only allele. |
| Symbolic ALT (`<DEL>`, `<DUP>`, `<INS>`, and other `<*>`) | ingest-and-preserve | Store the original record and mark unsupported | Normalize and annotate as SNV or small indel. |
| Structural variant | ingest-and-preserve | Store and mark unsupported | SV normalization, annotation, and SV filtering. |
| CNV / copy-number record | ingest-and-preserve | Store and mark unsupported | CN calling and CN interpretation. |
| Mitochondrial contig (`chrM`, `MT`) | ingest-and-preserve | Store and mark unsupported for the nuclear MVP path | Nuclear normalize and annotate. |
| Repeat expansion | ingest-and-preserve | Store and mark unsupported | Repeat genotyping and annotation. |
| Complex allele that is not an SNV or small indel (MNV, breakend, overlapping allele) | ingest-and-preserve | Store and mark unsupported unless a later contract explicitly reclassifies a simple case | Silent reduction to a single SNV. |
| Missing sample columns or missing GT | ingest-and-preserve | Preserve the record. Site-level fields that are present stay usable | Zygosity, inheritance, and any filter that requires GT. GT is never inferred. |
| QUAL, FILTER, INFO, ID, or a genotype metric absent | normalize | Continue. Missing stays missing | Inventing 0, PASS, or a reference genotype for an absent field. |
| Genome build or reference metadata absent | ingest-and-preserve | Store the original file with analysis status blocked | Normalize, annotate, liftover, and build-specific frequency lookup. |
| Declared build disagrees with a checked REF allele | reject | Preserve the file with a build-mismatch error | Normalize and silent liftover. |
| GRCh37 ↔ GRCh38 conversion | out of scope | None inside MVP | Any liftover that is not a separate, explicit, audited operation. That operation is not part of MVP. |

## Field requirements

Required before a file can be parsed: `##fileformat` of VCF 4.2, 4.3, 4.4, or 4.5; `CHROM`; `POS`; `REF`; `ALT`.

Required before normalization or annotation: an explicit genome build of GRCh37 or GRCh38, and reference metadata that names the assembly used for the REF check. A contig list alone is not a build declaration.

Optional at ingest, and stored as missing when absent: `ID`, `QUAL`, `FILTER`, `INFO`, `FORMAT`, and sample columns. `GT`, `DP`, `AD`, `GQ`, `VAF`, `PL`, `PS`, and `CN` are optional. Absence blocks only the actions that need that field.

## Actions blocked by missing metadata

| Missing input | Blocked actions |
| --- | --- |
| GT or sample column | Zygosity filters, phased interpretation, inheritance, and any claim that the genotype is reference or alternate. |
| Genome build | Normalization, REF check, annotation, population-frequency lookup, and reporting a build. |
| Reference metadata | REF validation and normalization. The file may be preserved, and analysis stays blocked. |
| Both build and GT | Everything in the two rows above. Preservation of the original file is still allowed. |

## Explicit FASTQ decision

FASTQ is not an MVP input. The MVP does not run a sequencing pipeline. A finished VCF is the only accepted analysis input.
