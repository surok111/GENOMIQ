# TIM-56 — VCF ingestion

> **Current schema (0002 and later):** The implementation below describes the historical 0001 writer. The public `ingest_vcf` entry point now delegates to the current `publish_extraction` and `run_parser` workflows. The returned `file_outcome` is a structural inspection preview, not `analysis.file_outcome`; current evaluation and clinical adoption remain separate. The result carries `source_extraction_id`, `parser_execution_id` and, where supported, `file_level_rejection_id` (the CLI explicitly reports `file_outcome_adopted=false`). Raw source rows are immutable, and each new analysis has its own parser interpretation. Batch callbacks report progress; the import is transactional. With `cleanup_on_interrupt=False`, an interrupted extraction is retained as a failed, unselected attempt, and retry creates a new extraction. An unsupported early rejection fails explicitly rather than inventing a durable rejection code. The current parser execution retains records for interpretation, so the historical bounded-memory persistence guarantee is not asserted for the coordinator. No migration or reference/normalization/adoption policy is changed.

Status: remediated implementation for review. This issue is not accepted and not closed.

TIM-56 streams a text VCF, checks it against the binding contract in `docs/wes-wgs/TIM-53-vcf-input-contract.md` (version 1.8), and writes the source chain into the schema in `src/wes_wgs_schema/sql/0001_wes_wgs_foundation.sql`. The contract is not redesigned here. TIM-54 is not given new tables or a new migration.

A structurally parsed file is not stored as accepted and is not analysis-ready. TIM-56 does not normalize and does not compare REF against a FASTA.

## Five statuses

These are different facts. The current schema can store only one of them in `analysis.file_outcome`.

| Status | Where it lives in TIM-56 | Meaning |
| --- | --- | --- |
| Structural parsing completion | `structural_outcome` on the API result | The TIM-53 §3.5 result before the reference-registration gate. It can be `REJECTED`, `BLOCKED`, `ACCEPTED`, or `ACCEPTED_WITH_WARNINGS`. It is not a column. |
| File-level validation outcome | `analysis.file_outcome`, and `file_outcome` on the API | The outcome this issue is allowed to store. See the mapping below. Null means the import did not finish. |
| Reference validation status | `reference_status` on the API | `not_configured` when the build is confirmed, because no sequence is registered. `not_applicable` when the build is not confirmed. `reference_checked` stays false. No FASTA is read. |
| Normalization status | `normalization_status` on the API | Always `not_run`. No `normalized_variant` or `normalization_link` row is written. |
| Analysis readiness | `analysis_ready` on the API | Always false. A stored row is not ready for clinical interpretation. |

## TIM-53 outcome mapped to what TIM-56 stores

`decide_outcome` still follows TIM-53 §3.5 without the reference gate. `bind_file_outcome` then applies the gate in §3.8: a confirmed build with no registered sequence closes `VCF_REFERENCE_NOT_CONFIGURED`.

| Structural result | Build | Stored `file_outcome` | Reference status | Also recorded |
| --- | --- | --- | --- | --- |
| `REJECTED` | confirmed | `REJECTED` | `not_configured` | `VCF_REFERENCE_NOT_CONFIGURED` is retained. It does not replace the rejection. |
| `REJECTED` | not confirmed | `REJECTED` | `not_applicable` | The reference code is not emitted. The gate is checked only after the build is confirmed. |
| `BLOCKED` | not confirmed | `BLOCKED` | `not_applicable` | Build and germline findings stay. No reference code. |
| `ACCEPTED` | confirmed | `BLOCKED` | `not_configured` | `VCF_REFERENCE_NOT_CONFIGURED`. |
| `ACCEPTED_WITH_WARNINGS` | confirmed | `BLOCKED` | `not_configured` | The structural warnings stay, including `VCF_SITES_ONLY`, plus the reference code. |

TIM-56 never stores `ACCEPTED` or `ACCEPTED_WITH_WARNINGS`. Those words remain the structural result. TIM-53 reserves `ACCEPTED` for a file that has at least one normalized allele, no warnings, and the MVP diploid genotype. This issue normalizes nothing, so it does not claim that result.

`compare_ref` is not called. `REC_REF_MISMATCH` is not emitted. The stored block is “no sequence is registered,” not a base-by-base mismatch.

## Entry point

```text
wes_wgs_ingest.ingest_vcf(path, *, germline, database_url=None, subject_id=None,
    batch_size=200, cleanup_on_interrupt=True)
wes_wgs_ingest.inspect_vcf(path, *, germline="true", retain_records=True)
```

`ingest_vcf` writes the WES/WGS database. `inspect_vcf` returns the same structural result and writes nothing. `germline` is the external assertion `true`, `false`, or `absent`. It is not read from the VCF.

Command line, using `WES_WGS_DATABASE_URL` when `--database-url` is omitted:

```text
python -m wes_wgs_ingest PATH --germline true|false|absent
```

Exit 0 means a terminal file outcome was stored. In this issue that outcome is `REJECTED` or `BLOCKED`. Exit 1 means no terminal outcome was stored. The command prints finding codes and single field values. It does not print whole VCF records. The JSON also includes `structural_outcome`, `reference_status`, `normalization_status`, and `analysis_ready`.

## Supported input

- Text VCF 4.2, 4.3, 4.4, or 4.5, including `.vcf.gz` after a streaming gzip decode.
- One sample column, or a header that ends at `INFO`.
- An explicit `GRCh37` or `GRCh38` on `##reference=` or on a contig `assembly` attribute.
- SNVs and small indels, including more than one ALT allele on one record.
- UTF-8, no BOM, LF or CRLF. The original field text is kept, including `.` and empty fields.

The stored ALT index is the VCF index. The first ALT allele is `alt_index` 1, the second is 2. The schema rejects 0.

## Rejected or blocked input

File-level rejection, stored outcome `REJECTED`: BCF (including a `.bcf` name and a gzip member that starts with `BCF`), pedigree (`.ped` or a pedigree header), FASTQ, FASTA, BAM, CRAM, a missing or non-4.2–4.5 `##fileformat` line, a BOM, invalid UTF-8, a bad column header, more than one sample, gVCF (`<NON_REF>` or `<*>`), no complete data record, every complete data line failing `REC_COLUMNS`, and `germline=false` on an otherwise valid single-sample or sites-only file. An unsupported file is not re-read as a VCF. A confirmed build on a rejected file also records `VCF_REFERENCE_NOT_CONFIGURED`. The outcome stays `REJECTED`.

Stored `BLOCKED`: `germline=absent`, a missing, unrecognized, or ambiguous build, and every structurally open file whose build is confirmed while no reference sequence is registered. A locator and a `##assembly=` line do not confirm a build. `hg19`, `hg38`, and `GRCh38.p14` do not confirm one. No liftover is performed.

One `REC_COLUMNS` line beside a parsed record does not reject the file. The structural result is `ACCEPTED_WITH_WARNINGS`. With a confirmed build the stored outcome is `BLOCKED`.

## Streaming and source identity

The file is read twice. The first pass updates a SHA-256 over 64 KiB chunks because `source_artifact.content_sha256` is required and the row cannot be updated later. The second pass reads one line at a time and updates a second SHA-256 of every raw byte it reads, including gzip-compressed bytes rather than the decompressed text. Before the reader is closed, any unread tail is drained in the same bounded reads and added to that digest.

The two digests and the two sizes are compared. If they differ, the code is `INGEST_SOURCE_CHANGED`, `file_outcome` is not stored, and unpublished rows are removed. A checksum that already belongs to a completed analysis is left unchanged. A suffix-only rejection has no second reader, so the file is hashed again at the end and the same comparison is used.

This does not cover a change made after the process has returned. The bytes that were parsed are the bytes of the second read, and they are stored only when that read matches the first checksum and size.

Header lines are validated before data lines. Each ALT token is classified on its own. The line buffer drops each line after it is returned. A line longer than 16 MiB is refused rather than buffered. `read` without a positive size, `readlines`, and `list(file)` are not used. No VCF library is added.

Duplicate and conflict detection keeps one compact key per parsed record (locus, ALT text, genotype-call key, and a hash of the line). It does not keep the file as one string. The database path also keeps a publication list of line number, record state, and storable allele states. It does not keep the VCF line text. That list is what the publishing transaction writes. It grows with the number of records. It is not a copy of the VCF.

## Database target

`WES_WGS_DATABASE_URL` only. There is no fallback to the knowledge database, `DATABASE_URL`, or the gateway SQLite file. A URL whose database name is `postgres` is refused. The connection applies the existing `wes_wgs` migration. It does not create a second schema and it does not alter PGx tables.

Rows written:

| Table | What TIM-56 writes |
| --- | --- |
| `wes_wgs.subject` | A new subject, or the supplied subject id. |
| `wes_wgs.analysis` | Contract `genomiq-wes-wgs-vcf-input`, version `1.8`, the germline assertion, and the file outcome. The outcome is null until the publishing transaction. |
| `wes_wgs.source_artifact` | SHA-256, byte size, VCF version when the header is 4.2–4.5, declared build when confirmed, profile `tim-56/1.8`. The row is not updated. |
| `wes_wgs.analysis_source` | One link and the file name, not the full path. |
| `wes_wgs.source_record` | One row per data line, including an unparsed line. Parsed columns keep the original text. |
| `wes_wgs.source_allele` | One row per storable ALT token. |

Not written: `normalized_variant`, `normalization_link`, `observation`. The original file bytes are not a column. The checksum is the identity the current schema requires. It is not the TIM-57 provenance product.

## Transaction and recovery

Batch commits are not one atomic load of the file. Each batch is committed on its own. Until the publishing transaction, every inserted `record_state` and `allele_state` is `NOT_ASSESSED`, and `analysis.file_outcome` is null. Genotype columns are written with the parsed values immediately. A `NOT_ASSESSED` allele cannot take a `SUCCEEDED` normalization link. An unpublished import therefore cannot be mistaken for a completed one and cannot be used for downstream analysis.

The publishing transaction updates those states to the structural values and sets `file_outcome` together. If it fails, the committed rows stay `NOT_ASSESSED` and the outcome stays null.

| Situation | Result |
| --- | --- |
| Malformed header, unsupported format, BCF, pedigree | Finished `REJECTED`. No data rows when the header itself is rejected. |
| Malformed record (`REC_COLUMNS`) | The line is kept unparsed. The file is `REJECTED` only when every complete data line fails. |
| Invalid ALT or invalid genotype | Finished ingestion. The published allele or genotype state records the failure. Other records continue. |
| gVCF | Finished `REJECTED`. Published alleles are `NOT_ASSESSED`. |
| Confirmed build, not rejected | Finished `BLOCKED` with `VCF_REFERENCE_NOT_CONFIGURED`. Structural allele states are still published. |
| Handled failure after a committed batch, `cleanup_on_interrupt` true (the default) | The open transaction is rolled back. Unpublished alleles, records, the null-outcome analysis, and the artifact (when nothing else references it) are deleted in that foreign-key order and that cleanup is committed. The error is `INGEST_INTERRUPTED`. |
| Crash before that cleanup, or `cleanup_on_interrupt` false | Committed rows remain `NOT_ASSESSED`. `file_outcome` stays null. |
| Same checksum retried while every linked analysis has a null outcome | Those unpublished rows are deleted, the artifact row is kept, and the file is loaded again. Rows are not appended. |
| Same checksum retried after a non-null outcome | A new analysis is linked. Records and allele states are not rewritten. The new analysis gets its own outcome. |
| Checksum already used by a normalization link or an observation | `INGEST_RECOVERY_BLOCKED`. Nothing is deleted. |
| Bytes change between the checksum read and the parse read | `INGEST_SOURCE_CHANGED`. No outcome is stored. A completed artifact is not modified. |

A session advisory lock on the checksum keeps two retries from interleaving. The lock is not a schema object. The artifact trigger still rejects every `UPDATE`. Delete of the artifact is used only after its children are gone and no completed analysis references it.

A second analysis of a completed artifact can be `REJECTED` (for example `germline=false`) while the shared alleles stay at the structural state published by the first import. The schema shares alleles across analyses. TIM-56 does not rewrite them.

## Error reporting

Each finding has a stable code, severity, scope, line number when it has one, field name, a short value, and the contract section. Values are truncated and line breaks are escaped. Whole records, sample-column text, and patient names are not put in finding messages or in `IngestError`. The sample column name from the header is not stored. Database exceptions are reported by exception class name, not by the driver message, so a SQL error cannot echo a row.

Codes are returned on the ingestion result. They are not inserted, because TIM-54 has no finding table.

## Relationship to TIM-53 and TIM-54

TIM-53 version 1.8 is the rule source. TIM-54 is the only store. The chain is `analysis → analysis_source → source_artifact → source_record → source_allele`. An observation is not created, because an observation requires a successful normalization link and this issue does not normalize.

Allele state `USABLE` after publication means the token is a structural SNV or small indel with no blocking `SVTYPE` attribute. It is not pathogenic, benign, reference, absent, negative, or analysis-ready. `UNSUPPORTED` is the state for a symbolic allele, breakend, spanning deletion, complex allele, long indel, and an SNV or small indel on a record with one usable `SVTYPE` key. Invalid tokens stay `INVALID`. A duplicated `GT` is `INVALID` with no selected text. A missing `GT` stays the original text, including `.`, and is never stored as `0/0`. Sites-only input is genotype `NOT_ASSESSED`.

## What this issue does not do

No normalization, left-alignment, trimming, REF/FASTA comparison, VEP, ClinVar, gnomAD, HPO, inheritance, ACMG, prioritization, reporting, or BAM/CRAM parsing. No generic parser for other VCF dialects.

Contig names are not used to infer a build or a mitochondrial contig. `chrM` stays the original text and is not given `REC_CONTIG_MITO`. TIM-53 §3.9 expects that code for fixture 13, and §3.1 forbids inferring it from the name until a reference is registered. This issue follows §3.1. Fixture 13 is preserved as a structural SNV.

`REC_ALLELE_DECOMPOSED` is not emitted. The contract emits it only when a derived allele is produced. This issue does not produce one. The original ALT string and one source-allele row per token are both kept.

## Schema amendment proposed, not applied

The existing schema can keep an unfinished import distinct from a finished one: null `file_outcome` plus `NOT_ASSESSED` alleles versus a terminal outcome. It cannot store reference status, normalization status, and analysis readiness as their own columns. It also does not stop a later session from inserting a `SUCCEEDED` normalization link for a published `USABLE` allele while every analysis of that artifact is `BLOCKED` or `REJECTED`. The normalization trigger reads allele state and declared build. It does not read `file_outcome`, and a normalization link is not tied to an analysis.

Smallest amendment for a later review, not implemented in this change:

- On `wes_wgs.analysis`, add `reference_status` (`not_applicable`, `not_configured`, `checked`), `normalization_status` (`not_run`, `partial`, `complete`), and `analysis_ready` boolean default false.
- Teach the normalization trigger to reject `SUCCEEDED` and `SUPERSEDED` unless an analysis linked to that artifact is explicitly analysis-ready. A `USABLE` allele on a `BLOCKED` import would then stay structurally classified without being normalizable.

No migration is added here.

## Other limits that remain

- Validation codes, primary class, allele reasons, and record attributes have no table. The raw `INFO`, `FORMAT`, and sample text are stored. The derived codes exist on the API result only.
- An empty ALT token and a `.` token inside a list cannot be `source_allele` rows. The original ALT string is kept on the record. The API still reports the index and `REC_ALLELE_INVALID`.
- The header sample name has no column.
- The publication list and the cross-record key table are in process memory. They are small tuples, not the VCF text, and they are not bounded by a fixed record count.
- Independent batch commits can leave `NOT_ASSESSED` rows if the process is killed before cleanup. The next retry removes them. Until that retry they are not eligible, and they are not a completed import.
