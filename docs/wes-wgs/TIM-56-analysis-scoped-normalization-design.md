# TIM-56 — Analysis-scoped normalization under Decision B

Status: design approved for implementation. It is not implemented. TIM-56 is not accepted and is not closed. The verdict in section 16 is READY FOR IMPLEMENTATION. Section 17 is the implementation plan. No migration, application code, or test has been written for that plan.

Decision B is the architecture: parser interpretations are immutable, execution-scoped, and versioned. The shared source row is not a second classification authority. Allele identity is immutable from the insert that creates the allele. Section 8 names the TIM-54 rule that changes.

TIM-53 (`genomiq-wes-wgs-vcf-input`) is version `1.9`. Version `1.8` remains in that contract's revision history. Migration `0001_wes_wgs_foundation.sql` is not edited. Section 11 names every change migration `0002` applies. Those changes are the approved schema evolution. They are not already the behavior of `0001`, and `0002` has not been created.

PostgreSQL does not parse VCF bytes. `analysis.file_outcome` is the only file status.

## 1. Architecture decision and ownership

One value has one store.

| Value | Authoritative store | Not authoritative |
| --- | --- | --- |
| Artifact checksum, byte size, VCF version, declared build, ingestion profile version | `source_artifact` | A parser execution copies them and must match. It does not define them |
| Record identity, line number, retained line, raw `CHROM` through sample text | `source_record` of one `source_extraction` | An execution does not rewrite them. A later extraction inserts new record ids for the same artifact |
| Storage shape `retention` (`parsed` or `unparsed`) and the nullness of raw fields | `source_record`, including the `0001` check that an `unparsed` row has null field columns | An execution records the same shape. A disagreeing value is rejected. Two executions cannot store two shapes for one line |
| Allele identity: parent record, `alt_index`, `alt_token` | `source_allele` | Execution results reference the allele id. They do not copy a second token |
| `record_state`, `gt_key_disposition`, `genotype_state`, selected `genotype_text` | `parser_record_interpretation` for one execution | Removed from `source_record` as authority. The raw sample text stays on `source_record.sample_text` |
| `allele_state`, eligibility, unsupported or invalid disposition, allele findings | `parser_allele_interpretation` for one execution | Removed from `source_allele`. No success link reads `source_allele.allele_state` |
| Whether normalization succeeded for an analysis | `normalization_link`, citing one execution and one allele interpretation | A later execution inserts its own link. It does not update the older link's execution |
| File outcome | `analysis.file_outcome`, equal to the current `analysis_acceptance_evaluation.decision` | The evaluation is the provenance of that status, not a second status |

ALT splitting is defined by TIM-53 and is not a classification. Section 8 audits that split. A stored token that disagrees with it is an extraction defect. The correction is a new `source_extraction` of the same artifact, not a second interpretation of the old allele id and not a new checksum. Parser versions differ on classification of a token, including which `GT` occurrence is selected.

`retention` stays on `source_record` because `0001` defines the storage shape there, and `source_allele_requires_parsed_record` reads it. It is the mechanical field-count result, not a versioned opinion. The execution's structural disposition must equal it.

## 2. Entity and relationship model

```text
extraction_profile
    1 ── * source_extraction
source_artifact
    1 ── * source_extraction
                running | sealed | failed
                1 ── * source_record
                            retention + raw fields + retained_line
                            1 ── * source_allele
                                        source_record_id, alt_index, alt_token

analysis_source (analysis_id) ── 1 source_artifact

parser_execution
    * ── 1 analysis_source
    * ── 1 source_artifact
    1 ── * parser_record_interpretation * ── 1 source_record
    1 ── * parser_allele_interpretation * ── 1 source_allele

reference_sequence 1 ── * reference_contig 1 ── * reference_contig_alias
reference_validation * ── 1 parser_execution
    1 ── * reference_validation_record
    1 ── * reference_validation_allele

normalization_link
    * ── 1 analysis_source
    * ── 1 source_allele
    * ── 1 parser_execution
    * ── 1 parser_allele_interpretation
    * ── 0..1 reference_validation
    * ── 0..1 normalized_variant

analysis_acceptance_evaluation
    * ── 1 analysis_source
    * ── 1 completed parser_execution
    * ── 0..1 reference_validation
    1 ── * analysis_acceptance_finding

observation * ── 1 analysis, 1 normalization_link, 1 source_allele

analysis.selected_source_extraction_id ── 1 source_extraction
analysis.latest_parser_execution_id ── 0..1 parser_execution
analysis.current_evaluation_id ── 0..1 analysis_acceptance_evaluation
```

An artifact has many extractions. An extraction belongs to one artifact, and that foreign key is not updated. Many analyses may select the same sealed extraction. One analysis selects one extraction. A new extraction does not create an analysis. An analysis with no parser execution may select it. An analysis that already has a parser execution cannot change its selection. A replacement extraction is used by a new analysis, or by an analysis that has no execution yet. The artifact checksum is not copied into a second artifact.

Source rows are inserted while the extraction is `running`. They are not citable until `sealed`. A `failed` attempt stays and is not in the sealed unique index. It does not reserve that identity. Its rows are deleted only when no interpretation, link, or observation cites them. A cited attempt is not deleted.

No table stores VCF bytes or FASTA bases.

### Relationship cardinality

| From | To | Rule |
| --- | --- | --- |
| `extraction_profile` | `source_extraction` | One profile, many attempts. The profile does not include the artifact or the attempt id |
| `source_artifact` | `source_extraction` | One artifact, many attempts. Same `content_sha256` |
| `source_extraction` | `source_record` | One extraction, many records. A record has one extraction |
| `source_record` | `source_allele` | One record, many alleles. An allele has one record |
| `analysis` | `source_artifact` | `analysis_source` still links one analysis to one artifact |
| `analysis` | `source_extraction` | `selected_source_extraction_id`. The extraction's artifact equals the analysis artifact. Immutable once any execution, evaluation, or observation of the analysis exists |
| `analysis` | `parser_execution` | Many executions. `latest_parser_execution_id` names one terminal execution and is not the clinical pointer |
| `parser_execution` | `source_extraction` | Required. An interpretation's allele must belong to this extraction |
| `parser_execution` | interpretation | One execution, many interpretations. The composite foreign key includes the extraction id |
| `parser_execution` | `normalization_link` | The link's `analysis_id` and `parser_execution_id` reference `UNIQUE (parser_execution_id, analysis_id)`. One execution has one analysis, so one link has one analysis and one execution. `0001` did not have this foreign key |
| `normalization_link` | `observation` | `UNIQUE (normalization_link_id)`. The observation's analysis and execution must equal the link's. A second analysis uses its own link |
| `analysis` | `analysis_acceptance_evaluation` | Many evaluations. `current_evaluation_id` names the current one. The evaluation cites one execution of the selected extraction. Migration 0005 also allows a rejection-only evaluation for an early file-level rejection, with no parser execution |

### Shared source rows

`source_record` keeps `source_record_id`, `source_artifact_id`, `source_extraction_id`, `line_number`, `retention`, `retained_line`, `chrom`, `pos_text`, `id_text`, `ref_text`, `alt_text`, `qual_text`, `filter_text`, `info_text`, `format_text`, and `sample_text`. Line number is unique inside the extraction.

`0002` drops `record_state`, `gt_key_disposition`, `genotype_state`, and `genotype_text` from `source_record`, and drops `allele_state` from `source_allele`. The checks that bound those columns are recreated on the interpretation tables. Leaving the columns in place would keep a second authority.

`source_allele` keeps `source_allele_id`, `source_record_id`, `alt_index`, and `alt_token`. Unique `(source_record_id, alt_index)`. The token check still rejects empty text and `.`.

`source_artifact` gains no mutable column. `content_sha256`, `byte_size`, `vcf_version`, `declared_build`, `ingestion_profile_version`, `imported_at`, and `source_artifact_id` reject every change, including a no-op write. Seal is `source_extraction.extraction_status` moving from `running` to `sealed`.

### Parser execution

`parser_execution` primary key `parser_execution_id`. Unique `(parser_execution_id, analysis_id)` so a link can reference that pair, and unique `(parser_execution_id, analysis_id, source_artifact_id)` for the wider citation. `(analysis_id, source_artifact_id)` references `analysis_source`. `0002` adds that unique constraint. `analysis_id` is already unique, so cardinality is unchanged. `source_extraction_id` is required, and the extraction's artifact equals the execution's artifact.

| Column | Rule |
| --- | --- |
| `parser_implementation` | Not empty. This ingest path uses `wes_wgs_ingest` |
| `parser_version` | Not empty. A different version is a new row |
| `contract_id`, `contract_version` | Equal to the analysis. A new analysis records `genomiq-wes-wgs-vcf-input` and `1.9`. `0002` does not rewrite a stored contract version |
| `ingestion_profile_version` | Equal to the artifact |
| `content_sha256`, `byte_size` | Equal to the artifact |
| `header_shape` | `single_sample`, `sites_only`, or `not_mvp` |
| `build_result` | `confirmed`, `missing`, `not_confirmed`, `ambiguous`, or `not_applicable` |
| `execution_status` | `running`, `completed`, or `failed` |
| `stream_finished` | True only on `completed` |
| `started_at`, `completed_at` | Both `timestamptz`, microsecond precision, stored in UTC. `started_at` is set at insert and is never updated. `completed_at` is set only when leaving `running` |
| `execution_sequence` | A positive integer assigned in the same transaction as the execution insert. The transaction locks the analysis, reads `next_execution_sequence`, stores that value, and then adds one to the counter. The column is never updated. `UNIQUE (analysis_id, execution_sequence)` rejects a duplicate if the lock is skipped |
| `failure_reason` | Not empty only when `failed` |

`build_result = confirmed` only when `declared_build` is `GRCh37` or `GRCh38`. The three unconfirmed results require `declared_build` null. `not_applicable` only when `header_shape` is `not_mvp`.

### Record interpretation

`parser_record_interpretation` primary key `(parser_execution_id, source_record_id)`.

Foreign keys: `(parser_execution_id, analysis_id, source_artifact_id)` to the execution, and `(source_record_id, source_artifact_id)` to `source_record`. `0002` adds `UNIQUE (source_record_id, source_artifact_id)`. The record id is already unique. The extra key stops an interpretation from naming a different artifact than the record's parent.

Columns: `structural_disposition` (`parsed` or `unparsed`), `record_state`, `gt_key_disposition`, `genotype_state`, `genotype_text`, and finding codes drawn only from the TIM-53 catalog. `structural_disposition` must equal `source_record.retention`. The `0001` checks that relate disposition, genotype state, and `genotype_text` are enforced here, including: `duplicated` stores `INVALID` and null text; `sites_only` stores `NOT_ASSESSED` and null text; `absent` stores `MISSING` and null text; `PRESENT` requires text; `NOT_ASSESSED` requires `sites_only`; `MISSING` is not the text `0/0` or `0|0`.

`genotype_text` is the occurrence this execution selected. The original sample field remains `source_record.sample_text`. A second execution may select a different occurrence, or none, without changing `sample_text`.

### Allele interpretation

`parser_allele_interpretation` primary key `(parser_execution_id, source_allele_id)`.

Foreign keys: the execution triple, and `(source_allele_id, source_record_id)` to `source_allele`. The record interpretation for that `source_record_id` must exist on the same execution, and that record's artifact must be the execution's artifact.

Columns: `allele_state` (`USABLE`, `UNSUPPORTED`, `INVALID`, `NOT_ASSESSED`), `primary_class` (`snv`, `small_indel`, `long_indel`, `complex`, `symbolic`, `breakend`, `spanning_deletion`, `invalid`), `allele_reasons` as a subset of the TIM-53 reason names (`spanning_deletion`, `symbolic`, `complex`, `long_indel`, `structural_variant`, `cnv`, `repeat_expansion`), and finding codes from the TIM-53 catalog only. No second `alt_token` or `alt_index` is stored.

Eligibility is not a column an application sets. A success link may cite the row only when `allele_state` is `USABLE`, `primary_class` is `snv` or `small_indel`, `allele_reasons` is empty, the same execution's record interpretation has no blocking `SVTYPE` attribute and is not mitochondrial in the cited reference validation, and the validation's allele result is `passed`. `REC_REF_MISMATCH` removes `passed`. It does not by itself change `allele_state`.

## 3. Parser execution lifecycle

`running` is the only status that accepts interpretation inserts and deletes. An interpretation update is rejected in every status, including a no-op.

`running` moves only to `completed` or `failed`. Both terminals are immutable, including their interpretation rows. A `completed` execution has `stream_finished` true. A `failed` execution does not.

Completion locks the execution `FOR UPDATE`, then the extraction, then every record and allele of that extraction, then every interpretation of that execution. The deferred check requires one record interpretation for every `source_record` of that extraction, one allele interpretation for every `source_allele` of those records, and no row outside that set. The extraction must already be `sealed`. A short set, a duplicate pair, or an unsealed extraction fails the commit.

A concurrent insert locks the execution first and waits. If completion commits first, the insert sees a terminal status and is rejected. If the insert commits first, the completion count includes it. A delete of a `running` interpretation waits on the same locks. After `completed` or `failed`, the delete is rejected.

An abandoned `running` row is locked and set to `failed` with `failure_reason` `interrupted`. Its interpretations and the source rows it cited are kept. That failed row is not a completed execution and cannot be cited by an acceptance evaluation or by a `SUCCEEDED` link.

Retry inserts a new `parser_execution_id`. It does not update the failed row's version, contract, or interpretations. The running-execution rule is section 10.

Source rows of a cited extraction stay. A retry of the parser reuses those allele ids. A retry of a bad split inserts a new extraction, as section 8 describes. `UNIQUE (source_extraction_id, line_number)` and `UNIQUE (source_record_id, alt_index)` reject a second physical row inside one extraction. Missing line numbers may be inserted only while that extraction is `running`.

## 4. Record and allele interpretation schemas

Record findings and allele findings use TIM-53 codes only. No code is added for an internal disposition. Telomeric `POS` `0` and `N+1` use `internal_disposition = no_reference_base` on the reference-validation row. That value is not written to an acceptance finding.

`header_shape = sites_only` if and only if every record interpretation on that execution has `gt_key_disposition = sites_only`. `header_shape = single_sample` if and only if none do. A file with no data records is `not_mvp` (`VCF_NO_DATA_RECORDS`), not a sites-only acceptance.

Reference validation is per execution, because mitochondrial registration and the `REF` comparison are applied to one interpretation pass. `reference_validation` cites `(parser_execution_id, analysis_id, source_artifact_id)`, a `reference_sequence`, `execution_status` (`running`, `completed`, `failed`), comparison profile `genomiq-ref-compare/1.8`, and a non-empty software version. Record results cover every source record, including records with no allele. Allele results cover every source allele. Whole-field `ALT=.` stores `REC_NO_ALTERNATE` on the record result and has no allele row. A registered mitochondrial contig also stores `REC_CONTIG_MITO` there. `passed` is only the eligibility case in section 2. `failed` is a comparison or coordinate failure. `unverified` claims no successful base match.

The reference manifest remains `genomiq-reference-manifest/1`. Identifiers are ASCII `0x21` through `0x7E` except `=`. Header lines have no TAB and exactly one `=`. A contig line has six TAB fields: `contig`, name, length, `0` or `1`, 64 lowercase hex digits, alias count. An alias line has two fields. Alias count `0` means no alias line. Names and aliases are unique inside one reference, and an alias cannot equal a contig name. `content_sha256` is SHA-256 of the exact UTF-8 manifest, checked with `pgcrypto`. The uppercase `ACGTN` base string named by each contig checksum stays outside PostgreSQL.

## 5. Normalization and acceptance provenance

Every `normalization_link` carries `analysis_id`, `parser_execution_id`, and `parser_allele_interpretation` identity `(parser_execution_id, source_allele_id)`. The interpretation's `source_allele_id` equals the link's `source_allele_id`. The execution's `analysis_id` and `source_artifact_id` equal the link's analysis and the allele's artifact. `analysis_source` must contain that pair.

A `SUCCEEDED` or `SUPERSEDED` link also requires the execution to be `completed`, the cited interpretation to be eligible as defined in section 2, `allele_state` on that interpretation to be `USABLE`, `declared_build` not null, and `reference_build` equal to `declared_build`. It cites a `completed` reference validation of that same execution whose allele result is `passed`. `NOT_ASSESSED`, `FAILED`, and `BLOCKED` cite no variant and no build. They still cite the execution and the interpretation they used, so an ineligible classification is the recorded reason rather than a shared column.

`normalization_requires_usable_allele` in `0001` reads `source_allele.allele_state`. Under Decision B that read is removed. The replacement reads the cited interpretation. A normalization operation has no path back to a shared allele state, because that column is dropped.

A later parser version inserts a new execution, new interpretation rows, and, when an analysis adopts the new result, a new link. The old execution and the old link stay. Adopting the new result for an analysis that already has `SUCCEEDED` is a supersede of that link to `SUPERSEDED` and an insert of the new `SUCCEEDED` in one transaction. The supersede cannot change `parser_execution_id`, the interpretation citation, `analysis_id`, `source_allele_id`, `normalized_variant_id`, `reference_build`, `reference_validation_id`, `method_name`, or `method_version`. Two analyses that share the artifact do not supersede each other. Each has its own link.

`wes_wgs_normalization_one_current_success_idx` is `UNIQUE (source_allele_id) WHERE normalization_status = 'SUCCEEDED'`. It does not mention `analysis_id`. Adding that column does not change the index, so the second analysis's `SUCCEEDED` insert fails while the first analysis's row is still `SUCCEEDED`. `0002` drops that index and creates `UNIQUE (analysis_id, source_allele_id) WHERE normalization_status = 'SUCCEEDED'`. `SUPERSEDED`, `FAILED`, `BLOCKED`, and `NOT_ASSESSED` are not in the predicate, so they do not occupy it. One analysis still cannot have two `SUCCEEDED` rows for one allele. Another analysis can.

`UNIQUE (source_allele_id, method_name, method_version)` is a second `0001` constraint, and it applies to every status. Scoping it by `analysis_id` still leaves one row per method version for that analysis and allele. A `FAILED` row then occupies the key, so a later attempt with the same method version cannot be inserted. Deleting that row, updating it, or inventing a new method version is not the retry. `0002` drops this constraint and does not recreate it.

`parser_execution_id` stays on the link and in its foreign key. It is not added to a method unique key. Two executions of one analysis may each store a link for the same allele, method name, and method version. The success partial index still allows only one of those links to be `SUCCEEDED`.

The attempt identity is `normalization_request_id`, unique on `(analysis_id, normalization_request_id)`. The row is `normalization_request`. It stores `payload_sha256` and `normalization_link_id`. Both are immutable after insert. The same id and the same hash return that link and do not insert another. The same id and a different hash raise `normalization payload does not match` and write nothing. A new id inserts a new link and leaves the earlier `FAILED`, `BLOCKED`, `NOT_ASSESSED`, or `SUPERSEDED` row in place. A different method name or version is also a new link. It is not required in order to retry.

The hash is SHA-256 of canonical UTF-8, one field per line, LF between lines. It contains:

- `analysis_id`
- `parser_execution_id`
- `source_extraction_id`
- `source_allele_id`
- `method_name`
- `method_version`
- the requested status, one of `SUCCEEDED`, `FAILED`, `BLOCKED`, or `NOT_ASSESSED`
- the caller-supplied `normalization_link_id`
- for `SUCCEEDED` only: `reference_validation_id`, `reference_build`, the caller-supplied `normalized_variant_id`, contig, position, `ref_allele`, `alt_allele`

No timestamp is included. The link's interpretation is the pair `(parser_execution_id, source_allele_id)` already listed. The extraction on the execution must equal `source_extraction_id`, or the insert is rejected before the request row is kept.

The first statement in the transaction inserts `normalization_request`. Two transactions with the same id block on that unique index. One commits the request and its link together. The other receives a unique violation, its transaction is aborted, and it has not committed a link. Its retry reads the committed row. A matching hash returns the link and stops. A different hash raises and writes nothing. A transaction that aborts before commit leaves neither the request nor the link, so the same id can be inserted again. A committed `FAILED` link is not updated or deleted when a later request id uses the same method and version.

An observation is inserted only while its link is `SUCCEEDED`, and the row stores `parser_execution_id` equal to that link. The row is then immutable. A later supersede does not update it. A new adoption inserts a new observation for the new link. Section 6 is that rule. `UNIQUE (analysis_id, source_allele_id)` does not stay, because it would block the new row.

### Acceptance evaluation

`analysis_acceptance_evaluation` cites one parser execution through `(parser_execution_id, analysis_id, source_artifact_id)`, and, when the decision needs a comparison, one `completed` reference validation of that same execution. The cited execution must be `completed`. A `running` or `failed` execution is rejected. `contract_id` and `contract_version` equal the analysis and the execution.

Migration `0005` adds immutable `file_level_rejection`. Its unique identity is `(source_artifact_id, extraction_profile_id, derivation, suffix_class)`. `rejection_code` is not part of that key, and the artifact checksum is not copied onto the row. `derivation` is the writer's stored classification, not a fact the database can prove: `content` uses `suffix_class` `''`, and `suffix` uses `VCF_NOT_VCF` with a normalized suffix class (`bam`, `cram`, `fastq`, `fq`, `fasta`, `fa`, or `sam`). A suffix-derived row does not block sealing. A content `VCF_NOT_VCF` or `VCF_HEADER_COLUMNS` row does. `VCF_NO_DATA_RECORDS` requires a sealed extraction for that artifact and profile and zero `source_record` rows.

A rejection-only evaluation leaves `parser_execution_id` null. It is `REJECTED`, has no reference validation, and cites `VCF_NOT_VCF` or `VCF_HEADER_COLUMNS` with exactly one finding of that code. `VCF_NO_DATA_RECORDS` cites both the completed `not_mvp` execution (`build_result` `not_applicable`) and the durable content rejection. A `not_mvp` execution without that rejection fails closed. `header_shape` is not itself a rejection code. The writer joins the caller's transaction, locks `source_artifact` before it reads or inserts the rejection, and does not commit or roll back that transaction. It does not lock `source_extraction`. The same identity and the same code return the stored id. A different code for that same identity raises `file-level rejection code conflicts with the stored rejection`. A different `derivation` or `suffix_class` is a different identity, so a content row and a suffix row for one artifact and profile are both stored. An unexpected unique violation rolls back only the insert savepoint, then re-reads the locked row once.

Sealing does not lock `source_artifact`. PostgreSQL already holds the `source_extraction` row before a `BEFORE ROW` update trigger, and `publish_extraction` locks the artifact before the extraction. The seal trigger only reads rejection rows. A deferred constraint trigger repeats that read at commit, so a content `VCF_NOT_VCF` or `VCF_HEADER_COLUMNS` row that commits during the seal still rejects it. The matching deferred check on rejection insert rejects an early content row if the seal commits first. A suffix row does not block sealing. No seal path locks the artifact after the extraction row.

The evaluation does not reference `file_outcome`. It can be inserted while `file_outcome` is still null. A later statement in the same transaction sets `file_outcome`. The deferred check requires equality. There is no foreign-key cycle.

The result set under evaluation is exactly that execution's record and allele interpretations, which completion has already required to match the sealed source set. Gate counts are computed from those rows and from the validation rows of that execution. An application-supplied count that disagrees is rejected.

Section 3.5 of TIM-53 v1.9 is the decision order:

1. A file-level rejection is `REJECTED`. It is not relabeled with a germline code.
2. Otherwise any closed blocking gate is `BLOCKED`. Every closed gate is recorded. `REC_REF_MISMATCH` blocks the file only when the otherwise-eligible set is non-empty and every member is on a mismatched record. An empty set is not that gate.
3. Otherwise `ACCEPTED` requires at least one current `SUCCEEDED` link that cites this same execution, no warning, no invalid record or field, and the MVP diploid `GT` on every normalized record. Sites-only fails because `VCF_SITES_ONLY` is a warning.
4. Every other non-rejected, non-blocked file is `ACCEPTED_WITH_WARNINGS`. An empty otherwise-eligible set stays here. It is not `ACCEPTED` because no eligible allele failed.

`ACCEPTED_WITH_WARNINGS` is rejected while a rejection or blocking gate is closed. `BLOCKED` is rejected when the shape is not an MVP VCF. `germline=false` on an MVP VCF is `REJECTED`. A current `SUCCEEDED` link left on `BLOCKED`, `REJECTED`, or null fails at commit. `SUPERSEDED` does not count as "is normalized."

TIM-53 v1.9 is the scoring text. A malformed germline assertion is `BLOCKED` with `VCF_GERMLINE_MALFORMED`. A retained `REC_COLUMNS` line beside a parsed record is `ACCEPTED_WITH_WARNINGS` when no rejection or blocking gate applies. Section 14 records that approval. The contract document is the authority.

## 6. Acceptance supersession

`ACCEPTED` on an analysis is the decision of that analysis's current evaluation, and that evaluation cites one completed execution. The cited execution's evidence is immutable. A later execution does not become the execution of that decision.

Take analysis A, execution E1, link L1, evaluation V1, and observation O1.

| Step | Transaction | Rows written | Rows not written |
| --- | --- | --- | --- |
| E1 completes, the allele interpretation is eligible, L1 is `SUCCEEDED`, V1 is current with decision `ACCEPTED`, `file_outcome` becomes `ACCEPTED`, the extraction is already sealed, O1 cites L1 | T1, one commit | E1 terminal, its interpretations, L1, V1, `file_outcome`, O1 | Any later execution. T1 does not reseal and does not write a second extraction |
| E2 completes and its interpretation of that allele is not eligible | T2, a later commit | E2, its interpretations, and at most a `FAILED` or `BLOCKED` link that cites E2 | E1, L1, V1, `file_outcome`, O1 |
| A separate analysis is opened on the same artifact so E2 can receive its own file outcome | T3, optional, a later commit | Analysis B, `analysis_source`, an evaluation that cites E2, B's `file_outcome` | Every row of A, E1, L1, V1, and O1 |

After T1 the current result of A is V1. V1 cites E1. L1 stays `SUCCEEDED`. It does not become `SUPERSEDED`, because a supersede is legal only when the same transaction inserts a replacement `SUCCEEDED` link, and E2 has no eligible interpretation to support one. O1 still cites L1, and L1 still cites E1, so the report provenance stays on E1.

E2 cannot become A's current evaluation in T2. The check is deferred to commit: the current evaluation and every `SUCCEEDED` link that supports it cite the same execution, and decision `ACCEPTED` is rejected when that execution has no eligible `SUCCEEDED` link. T2 does not change V1 or L1, so the commit of T2 leaves A accepted on E1. A's `file_outcome` is not presented as the outcome of E2. The eligible replacement described below is a different transaction, and at its commit the new evaluation and the replacement `SUCCEEDED` link cite the same new execution.

Three concepts have three owners. None is `started_at`, row order, or the greatest id.

| Concept | Owner | Written by |
| --- | --- | --- |
| Latest technical execution | `analysis.latest_parser_execution_id` | The completion transaction, which locks the analysis and writes the pointer only when this execution's `started_at` is greater. It does not write `current_evaluation_id` |
| Current clinical interpretation | `analysis.current_evaluation_id` | An adoption transaction only. The cited evaluation's execution is the adopted interpretation. `file_outcome` must equal that evaluation's decision at commit |
| Historical acceptance evaluation | The `analysis_acceptance_evaluation` row | Insert once. Its decision and execution id are not updated when the pointer moves |

`is_current` is not a second pointer. The foreign key on the analysis is the current clinical relationship. Evaluations that it does not name are historical. `current_evaluation_id` and `latest_parser_execution_id` are nullable. The target row is inserted before the pointer is set. While the clinical pointer is null, `file_outcome` is null.

E2 is not eligible. T2 sets `latest_parser_execution_id` to E2 and stops. `current_evaluation_id` stays V1. L1 stays `SUCCEEDED`. O1 stays on L1. A's `file_outcome` stays `ACCEPTED` and is V1's decision, not E2's. An eligible execution that has not been adopted moves the same latest-execution pointer and inserts no evaluation and no `SUCCEEDED` link. Eligibility is not adoption.

`0001` does not put `analysis_id` on `normalization_link`. A link there can be read by any analysis that can see the allele. That is not this model. The foreign key is `(parser_execution_id, analysis_id)` to `UNIQUE (parser_execution_id, analysis_id)` on `parser_execution`. `parser_execution_id` is already the primary key, and `analysis_id` is immutable, so that unique constraint is one analysis per execution. The link columns are not null and are frozen on supersede. A link therefore has exactly one analysis and exactly one execution for its life. Two analyses that share an artifact insert two links. They do not share one.

Observations stay on the existing table. `UNIQUE (normalization_link_id)` is valid because the link is not shared. The provenance trigger still rejects an observation whose `analysis_id`, `parser_execution_id`, `source_allele_id`, or `normalized_variant_id` differs from that link. A second analysis cannot occupy the one observation row: its analysis id would fail that check, and a second row would fail the unique key. The same analysis still gets a new observation by inserting a new link. No new observation entity is required.

`observation_matches_provenance` still rejects an insert whose link is not `SUCCEEDED`, whose allele or variant differs from the link, or whose analysis is not linked to the artifact. `analysis_source_keeps_observations` still rejects deleting or retargeting that artifact link while an observation uses it. `assert_variant_provenance` still requires a `SUCCEEDED` or `SUPERSEDED` link for a stored variant. Those predicates are not relaxed.

`observation_requires_current_success`, and the same status test in `observation_provenance_still_holds`, today reject a commit that leaves an observation on a link that is no longer `SUCCEEDED`. That is the predicate that forces a retarget. It is replaced. An insert still requires `SUCCEEDED`. An update of any observation column is rejected, including `normalization_link_id` and `parser_execution_id`. At commit the cited link may be `SUCCEEDED` or `SUPERSEDED`. It may not be `NOT_ASSESSED`, `FAILED`, `BLOCKED`, or missing. The allele and variant must still match. Superseding a link therefore does not rewrite the observation.

`adoption_request` is unique on `(analysis_id, adoption_request_id)`. The caller supplies the id. The row stores `payload_sha256` and `evaluation_id`. The evaluation id is a column of the request, not a second meaning of the request id. One request names one evaluation.

The hash covers every input that changes the evaluation, a link, an observation, or `file_outcome`. It is SHA-256 of canonical UTF-8. Fields are separated by one LF. Groups are sorted by `source_allele_id`. No timestamp, no `started_at`, and no `latest_parser_execution_id` is included. The lines are:

- `analysis_id`
- `selected_source_extraction_id`
- `parser_execution_id`
- the decision
- one group per link this transaction will insert: `source_allele_id`, outcome (`SUCCEEDED`, `FAILED`, `BLOCKED`, or `NOT_ASSESSED`), caller-supplied `normalization_request_id`, caller-supplied `normalization_link_id`, `method_name`, `method_version`
- for `SUCCEEDED` only, in the same group: `reference_build`, caller-supplied `normalized_variant_id`, contig, position, `ref_allele`, `alt_allele`, caller-supplied `observation_id`

An allele with no group is not given a link. A different link id, variant id, build, variant text, method version, outcome, extraction, or observation id is a different hash. `SUPERSEDED` is not an input. It is the status update of a link that already exists.

The same id and the same hash read the stored `evaluation_id` and stop. They do not insert an evaluation, supersede a link, insert an observation, or move `current_evaluation_id`. That remains the result even when a later request has become current. The same id and a different hash raise `adoption payload does not match` and write nothing. A missing row runs the adoption below. O1 still cites L1 and E1. The new observation cites the new link and the new execution. The old evaluation row stays.

Adoption that results in `BLOCKED` or `ACCEPTED_WITH_WARNINGS` uses the same transaction and sets `file_outcome` to that decision. The previous `ACCEPTED` evaluation remains stored and is not `current_evaluation_id`, so it is not the current clinical view. `BLOCKED` inserts no `SUCCEEDED` link, supersedes nothing, and inserts no observation. `ACCEPTED_WITH_WARNINGS` inserts observations only for the new `SUCCEEDED` links. Where it supersedes, the old observation stays on the old link.

Current observations are this query. It is not `started_at` and not every observation of the analysis:

```sql
SELECT observation.*
FROM analysis
JOIN analysis_acceptance_evaluation AS evaluation
  ON evaluation.analysis_acceptance_evaluation_id = analysis.current_evaluation_id
JOIN observation
  ON observation.analysis_id = analysis.analysis_id
 AND observation.parser_execution_id = evaluation.parser_execution_id
JOIN normalization_link AS link
  ON link.normalization_link_id = observation.normalization_link_id
WHERE link.normalization_status = 'SUCCEEDED'
  AND link.parser_execution_id = evaluation.parser_execution_id
```

A historical report for one evaluation uses that evaluation id and does not read `current_evaluation_id` or `file_outcome`. It returns observations whose frozen `parser_execution_id` equals the evaluation's execution, including observations whose links are later `SUPERSEDED`.

The three pointers are nullable foreign keys. The target row is inserted before the pointer is set.

| Pointer | References | Deferred check at commit |
| --- | --- | --- |
| `selected_source_extraction_id` | One `source_extraction` | The attempt is `sealed`. `source_extraction.source_artifact_id` equals `analysis_source.source_artifact_id`. The attempt is not owned by the analysis. Many analyses may name it |
| `latest_parser_execution_id` | One `parser_execution` | `parser_execution.analysis_id` is this analysis. Its artifact is the analysis artifact. Its `source_extraction_id` equals the selected extraction. Status is `completed` or `failed`. The order is `(started_at, execution_sequence)`. Writing it does not write the other two pointers or `file_outcome` |
| `current_evaluation_id` | One `analysis_acceptance_evaluation` | The evaluation's `analysis_id` is this analysis. Its execution's `analysis_id` is this analysis, its extraction equals the selected extraction, and that execution is `completed`. `file_outcome` equals the evaluation decision. A null pointer requires a null `file_outcome` |

The current evaluation's execution must use the selected extraction. A trigger rejects the pointer when it does not. `latest_parser_execution_id` may name a later execution than the one the current evaluation cites. Completion of an execution writes only that latest pointer. Adoption writes the evaluation, the request, the new links, the new observations, `current_evaluation_id`, and `file_outcome`. It does not write `latest_parser_execution_id`.

`latest_parser_execution_id` is the terminal execution of this analysis that sorts first by `started_at` and then by `execution_sequence`. It is not the greatest id, the greatest `completed_at`, or whichever completion commits last. UUID order is not a time order and is not used.

`started_at` is an immutable `timestamptz` with microsecond precision, stored in UTC. `execution_sequence` is the tie-breaker. The insert and the counter update are one transaction. Two inserts block on the analysis row. The waiter reads the counter only after the holder commits, so it receives the next integer. A rollback undoes both the insert and the counter update, so that integer is not consumed and the allocation itself does not leave a gap. A committed execution is not deleted, and its sequence is not reused. `UNIQUE (analysis_id, execution_sequence)` is the backstop. The completion transaction locks the analysis again and replaces the pointer only when `(started_at, execution_sequence)` is strictly greater than the pair on the execution already named. An older pair that commits later does not move the pointer. The statement does not assign `current_evaluation_id` or `file_outcome`.

`selected_source_extraction_id` may change only while this analysis has no `parser_execution`, no evaluation, and no observation. After any of those rows exist, the update is rejected. The operation that uses a different extraction is a new analysis and a new `analysis_source` to the same artifact. The old analysis keeps its selected extraction, its current evaluation, its `file_outcome`, and its observations. Nothing in the new analysis updates them.

A newer execution that is not adopted sets `latest_parser_execution_id` only. The current-observation query still returns the observations of the evaluation named by `current_evaluation_id`.

### Adoption transaction

One transaction, after the request lookup above has found no row. Lock order inside it: `analysis` `FOR UPDATE`, then existing `SUCCEEDED` links for this analysis in ascending `normalization_link_id`, then new link inserts, then observation inserts.

| Step | When it is checked | What commits |
| --- | --- | --- |
| The execution is `completed`, belongs to this analysis, and its extraction is the selected extraction | Immediate | No row yet |
| Insert the evaluation citing that execution. It does not reference `file_outcome` | Immediate foreign key | The historical evaluation |
| For each allele in the payload, the execution's interpretation exists and is eligible | Immediate | No observation yet |
| Update each replaced `SUCCEEDED` link of this analysis and allele to `SUPERSEDED`, then insert the new `SUCCEEDED` link | Immediate. The one-success index is checked at the end of each statement, so the update precedes the insert | Old link status only. Its execution id and the old observation stay |
| Insert one observation per new link | Immediate. The link is still `SUCCEEDED`, and the analysis and execution match | New rows. Old observation rows are not in the statement |
| Insert `adoption_request` with the hash and the evaluation id | Immediate unique `(analysis_id, adoption_request_id)` | The durable request |
| Set `current_evaluation_id` and `file_outcome` to that evaluation and its decision | The assignment is immediate. Equality, the extraction match, and "a `BLOCKED` decision has no new `SUCCEEDED` link" are deferred to commit | The current pointer |

Deferred checks do not see another transaction's uncommitted rows. They re-read this transaction's rows. A commit cannot leave `file_outcome` naming a different decision from `current_evaluation_id`, cannot leave that evaluation on a different extraction, and cannot have updated an old observation. `ACCEPTED` still requires at least one `SUCCEEDED` link of the cited execution. `BLOCKED` requires none.

A replacement extraction is not selected by an analysis that already has an execution. A new analysis selects it through `analysis_source` to the same artifact and `selected_source_extraction_id`. Its execution, links, observations, and evaluation are new rows. A's pointers, L1, V1, and O1 stay. The new execution cannot cite A's alleles, because the interpretation foreign key requires both sides to carry the same extraction id. An ineligible E2 is not given a file outcome on A. A new analysis may evaluate E2, and that decision is not `ACCEPTED` when E2 normalizes no allele. E1's rows stay in every case above. The ineligible case does not use the adoption transaction.

## 7. Immutability and transitions

| Object | Permitted transition | Rejected |
| --- | --- | --- |
| `parser_execution` | `running` to `completed`, or `running` to `failed` | Any other status change. Any change of identity, version, contract, checksum, or artifact. Update or delete of interpretations after the terminal status |
| Record or allele interpretation | Insert or delete while the execution is `running` | Update at any time. Insert or delete after `completed` or `failed` |
| `normalization_link` | Insert. `SUCCEEDED` to `SUPERSEDED` with every other column unchanged | Insert of `SUPERSEDED`. Delete of `SUCCEEDED` or `SUPERSEDED`. No-op update of `SUCCEEDED`. Any edit of a `SUPERSEDED` row. Any update of an observation that cites the link |
| `observation` | Insert, citing a `SUCCEEDED` link | Every update. Delete is not how a later adoption replaces it. A second insert for the same link |
| Acceptance evaluation | Insert. `analysis.current_evaluation_id` moves to the new row in the adoption transaction | Any update of a stored evaluation. A historical row is not deleted. `file_outcome` is not left equal to a decision the pointer no longer names |
| `file_outcome` | Set in the same transaction as `current_evaluation_id` | A value that differs from the decision of that evaluation. A change that leaves the previous evaluation as the current pointer |

| From | To | Commit requires |
| --- | --- | --- |
| null | `BLOCKED` or `REJECTED` | Current decision equals that value. Cited execution `completed`. Seal in this transaction |
| null | `ACCEPTED_WITH_WARNINGS` | That decision, open rejection and blocking gates, completed validation of the cited execution. Seal |
| null | `ACCEPTED` | That decision, section 3.5 step 3, and a current `SUCCEEDED` link citing that same execution. Seal |
| `BLOCKED` | `ACCEPTED_WITH_WARNINGS` or `ACCEPTED` | A new current evaluation. `ACCEPTED` also needs a current success citing its execution |
| `ACCEPTED_WITH_WARNINGS` | `ACCEPTED` | A new current evaluation and a current success citing its execution |
| `ACCEPTED` | `BLOCKED` or `ACCEPTED_WITH_WARNINGS` | A new current evaluation with that decision. The old evaluation row stays `ACCEPTED` and is no longer the current pointer |
| `REJECTED` | a different value | Rejected. The historical evaluation decision is not edited |
| `BLOCKED` | `REJECTED` or null | Rejected |
| `ACCEPTED_WITH_WARNINGS` | `BLOCKED`, `REJECTED`, or null | Rejected |

`source_record_id`, `alt_index`, and `alt_token` do not change after the allele insert. Section 8 is that rule. An interpretation reference is not a license to update or delete the cited identity. Delete of the allele is rejected while any interpretation or any normalization link cites it. The foreign keys do not cascade.

Raw record fields stay frozen by the content rule once any allele exists: `source_record_id`, `source_artifact_id`, `line_number`, `retained_line`, `chrom`, `pos_text`, `id_text`, `ref_text`, `alt_text`, `qual_text`, `filter_text`, `info_text`, `format_text`, and `sample_text`. `retention` cannot become `unparsed` while an allele exists. `genotype_text` is not in that list after the column is dropped.

## 8. Allele identity

Three ways to keep a cited allele meaning one token:

| | A. Freeze after the first interpretation | B. Immutable from insert | C. Snapshot on every interpretation, shared row may change |
| --- | --- | --- | --- |
| Historical truth | True after the first citation. A change committed before that citation is the token the interpretation then freezes | The inserted token is the token for the life of the row | The snapshot is true. The shared row can later name a different token, so the allele id has two meanings |
| Referential integrity | The foreign key still points at the same id, and the token cannot move afterward | Same, with no mutation window | The foreign key stays valid while the token it points at changes. Downstream readers must choose the snapshot or the live row |
| TIM-54 | Removes identity edits once an interpretation exists. Edits before that citation remain, which is the accepted pre-success window | Removes every identity edit. The accepted pre-success window is closed | Keeps the pre-success window. Adds a second copy of identity |
| Migration | One trigger, plus the empty-table abort | One trigger that rejects identity updates unconditionally. Same abort | New snapshot columns and a rule for which copy a link reads |
| Concurrency | An identity update and an interpretation insert can deadlock or order the freeze differently | Identity updates fail immediately and do not take the interpretation lock | The update and the insert do not need to agree, which is the race Decision B removes |
| Retry | A failed execution cites the allele, so a bad token cannot be corrected on that row | Same once any interpretation exists. Before any interpretation commits, the uncited allele can be deleted and a new allele id inserted at that index | A retry can update the shared token and write a new snapshot. The old snapshot still names the old token |
| Storage | No extra token columns | No extra token columns | Every interpretation stores another copy of the parent, the index, and the token |

Recommendation: B. Source identity is a fact of the extracted token, not a classification. Decision B already keeps classification on the execution. Leaving a mutation window on the shared token gives one allele id two successive facts. C restores a second authority for the token. A keeps a race before the first citation.

The TIM-54 rule that changes is the permission, stated in the data model and enforced only in part by `source_allele_with_success_stays_usable`, that an allele with no `SUCCEEDED` or `SUPERSEDED` link may change `source_record_id`, `alt_index`, and `alt_token`. Under B those three columns are rejected on every update, whether or not a link or an interpretation exists. The success-link rule remains true because a stronger rule covers it. `allele_state` is not part of that identity rule. It leaves the shared row, and a new execution is how a classification is revised.

A wrong token discovered before any interpretation or link cites the allele is corrected inside that extraction: delete the uncited allele and insert a new allele id, or delete the whole uncited extraction and insert another. `UNIQUE (source_record_id, alt_index)` allows the new row only after the old one is gone. After a citation, the foreign key blocks the delete. `content_sha256` stays unique, so the same bytes are not a second artifact. The cited token remains the stored fact of that allele id. The correction is a new extraction, specified below.

### What the token is

TIM-53 section 3.1 decides the row before any class is chosen.

| Input | Mechanical result | Not identity |
| --- | --- | --- |
| Whole-field `ALT` exactly `.` | No allele row. `REC_NO_ALTERNATE` is a record finding | A class, a missing field, or the token `.` stored as an allele |
| Any other `ALT` text | Split on `,`. Keep every token, in order. `alt_index` is the 1-based position in that split. `alt_token` is that substring, with its original spelling | Symbolic, breakend, unsupported, invalid, or eligible. Those are interpretation columns |
| Empty token, or a `.` token inside a list | An allele at that index. `REC_ALLELE_INVALID`. Siblings keep their own indexes | `REC_NO_ALTERNATE`. Not a reason to renumber the next token |
| Duplicate tokens, such as `G,G` | Two rows. The unique key is `(source_record_id, alt_index)`, not the token text | One allele, or a conflict |
| `REC_COLUMNS` line | Retained line, `retention = unparsed`, no allele rows | A parsed `ALT` |

`0001` rejects an empty `alt_token` and the token `.`. That check is a TIM-54 limit, not a TIM-53 split. A correct extraction stores no row for those two tokens and does not renumber the siblings. The record interpretation records `REC_ALLELE_INVALID` at the missing index. Allowing the empty token or `.` as `alt_token` would change the accepted check. This design does not change it. A gap in `alt_index` is the stored form of that token.

### Recovery after a cited extraction

The failing case is: alleles were inserted, the execution failed, an interpretation cites at least one allele, and the split itself was wrong.

The cited extraction cannot be repaired. Updating `alt_token` or `alt_index` is rejected. Deleting the allele is rejected by the interpretation foreign key, which does not cascade. Deleting the record is rejected while the allele exists. Inserting a second `source_artifact` with the same `content_sha256` is rejected by the unique checksum. Updating the old interpretation would overwrite historical evidence.

The safe model is a new `source_extraction` of the same artifact.

| Column or rule | Meaning |
| --- | --- |
| `source_extraction_id` | One publication of source rows |
| `source_artifact_id` | The existing checksum row. Not a new checksum |
| `extractor_implementation`, `extractor_version`, `contract_version` | The code that split the lines. Not a fabricated history for an older row |
| `extraction_status` | `running`, `sealed`, or `failed` |
| `source_record.source_extraction_id` | Required. Unique `(source_extraction_id, line_number)` |
| Artifact on the record | Must equal the extraction's artifact. The record is not moved to another checksum |

`UNIQUE (source_artifact_id, line_number)` is the TIM-54 rule that changes. Line number stays unique inside one extraction. Two extractions of one artifact may each store line 1. The old record id remains the parent of the old alleles. New parser executions cite the new extraction's allele ids. Old interpretations still cite the old ids. No cited row is updated or deleted.

A `running` or `failed` extraction with no interpretation and no normalization link can be deleted and replaced. That is the partial-ingestion retry. A cited extraction cannot. The current ingest wipe of an unpublished artifact is not this rule: once an interpretation exists, the wipe is rejected even when `file_outcome` is still null.

Seal is a property of the extraction, not of the artifact. The first extraction can stay sealed while a second extraction is written. Parser executions do not insert source rows. They name `source_extraction_id` and may cite only alleles of that extraction.

### Extraction identity

`source_extraction_id` is the row id. It is not the equivalence key, and it is not a timestamp.

| Fact | Where it is stored | Role |
| --- | --- | --- |
| Artifact checksum | `source_artifact.content_sha256` | The bytes. An attempt copies it and must match. A new attempt does not create an artifact |
| Profile | `extraction_profile`: implementation, version, contract id, contract version, `configuration_sha256` | Unique together. Immutable. A corrected implementation, version, contract, or configuration is a new profile id |
| Attempt | `source_extraction_id` | One run of one profile against one artifact. Citations use this id. Timestamps are not this id |

A failed attempt does not occupy the sealed identity. The sealed unique index is `(source_artifact_id, extraction_profile_id)` where `extraction_status = sealed`. Failed rows are not in that index. A retry inserts a new attempt id with the same profile and the same artifact. It does not delete the failed row and it does not require a new profile. If a sealed attempt for that artifact and profile already exists, the new attempt is rejected and the sealed attempt is reused.

One `running` attempt per artifact remains, so two attempts do not insert source rows together. A corrected extractor changes `extractor_implementation` or `extractor_version` and therefore inserts a new profile. That profile can seal beside the old one. The old attempt id stays the parent of the old source rows.

An interpretation cites `(parser_execution_id, source_extraction_id)` and `(source_allele_id, source_extraction_id)`. Both extraction ids are the same column value. A replacement extraction has a different id, so the old execution cannot name its alleles and the new execution cannot name the old alleles.

## 9. TIM-54 compatibility matrix

`0001` is not edited. An invariant is preserved only when the replacement still enforces the same predicate, or enforces it against the store Decision B makes authoritative. Where the predicate cannot stay on the old column, the row says so.

| Object | `0001` behavior | Under Decision B | Action | Invariant the new body enforces |
| --- | --- | --- | --- | --- |
| `source_allele_requires_parsed_record`; triggers `source_allele_parsed_record` and deferred `source_allele_parent_at_commit` | On insert and on a parent change, locks the new record `FOR UPDATE` and rejects `retention` other than `parsed`. A token or index update that keeps the parent reads the record and does not lock it | Identity updates are rejected by the section 8 trigger, so the parent-change path does not commit | Replace the body to reject the insert when the extraction is not `running`. Keep both triggers | An insert still cannot attach an allele to an `unparsed` record. A sealed extraction rejects the insert |
| `source_record_unparsed_has_no_alleles`; immediate and deferred triggers | While any allele cites the old id, rejects `unparsed` and rejects changes to the content list, which includes `genotype_text`. Does not freeze `record_state`, `gt_key_disposition`, or `genotype_state` | Those three columns and `genotype_text` leave `source_record` | Replace the body so the freeze list omits the dropped column | Every remaining content column in the `0001` list stays frozen while an allele exists. `retention` still cannot become `unparsed`. The deferred recheck stays |
| `source_allele_with_success_stays_usable`; immediate and deferred | When a `SUCCEEDED` or `SUPERSEDED` link exists, rejects a change of `source_record_id`, `alt_index`, or `alt_token`, and rejects `allele_state` other than `USABLE` | Identity updates are rejected for every allele. `allele_state` is not on the allele | Replace. Delete the read of the shared `allele_state` column | A success link still cannot be left pointing at an edited token, because no token edit commits. The cited interpretation stays `USABLE` because a `completed` interpretation cannot be updated |
| `normalization_requires_usable_allele`; immediate and deferred | Locks the allele `FOR UPDATE`. `SUCCEEDED` and `SUPERSEDED` require `allele_state = USABLE`, a non-null declared build, and `reference_build` equal to that build | Eligibility is the cited interpretation | Replace the body. Do not keep a read of `source_allele.allele_state` | The cited execution is `completed` and belongs to the link's analysis and artifact. The cited interpretation is that allele and is eligible. The build checks are unchanged |
| `normalization_superseded_from_success` | Immediate. `SUPERSEDED` is only an update of `SUCCEEDED`. The update changes status and no other listed column. Delete of either terminal status fails | The frozen list gains `analysis_id`, `parser_execution_id`, `reference_validation_id` | Replace the body. Same trigger timing | Every `0001` rejection remains. The new citations cannot move during supersede |
| `observation_matches_provenance` and `observation_provenance_still_holds` | Immediate and deferred. The link is `SUCCEEDED`, the allele and variant match, and `analysis_source` links that analysis to the artifact | Insert still requires `SUCCEEDED`. The observation is immutable. At commit the link may be `SUCCEEDED` or `SUPERSEDED` | Replace the status test at commit. Keep the allele, variant, and artifact tests. Reject observation updates | An observation cannot cite a different allele, variant, or artifact. It cannot be rewritten onto a new link |
| `observation_requires_current_success`; triggers `observation_current_on_observation` and `observation_current_on_link` | Deferred. A remaining observation fails unless the link is still `SUCCEEDED` for that allele and variant | The observation stays on the link after supersede | Replace the status test. Keep the allele and variant match | A `SUPERSEDED` link may still be cited. A `FAILED`, `BLOCKED`, or `NOT_ASSESSED` link may not |
| `analysis_source_keeps_observations` | Immediate and deferred. The artifact link cannot be removed while an observation uses it | The selected extraction must be that artifact, and it cannot change once an execution exists | Retain the artifact rule. Add the extraction check | An observation still pins the artifact. It also cannot be left on an analysis whose selected extraction changed |
| `assert_variant_provenance`, both deferred triggers, and `reject_normalized_variant_update` | A stored variant needs a `SUCCEEDED` or `SUPERSEDED` link. Every variant update fails, including a no-op | Unchanged | Retain | Same predicates. They do not read `allele_state` |
| `wes_wgs_normalization_one_current_success_idx` | `UNIQUE (source_allele_id) WHERE normalization_status = 'SUCCEEDED'` | The column `analysis_id` does not alter this index | Drop the index. Create `UNIQUE (analysis_id, source_allele_id) WHERE normalization_status = 'SUCCEEDED'` | Two analyses may each have one `SUCCEEDED` row for one allele. One analysis may not have two. Other statuses do not match the predicate. `0002` aborts first if any link exists |
| Unique `(source_allele_id, method_name, method_version)` | One method row per allele for every status and every analysis | No all-status method unique. A `FAILED` row must not block the same method version | Drop. Do not recreate it with `analysis_id` added | Attempt identity is `(analysis_id, normalization_request_id)`. The same method version may occur on more than one link. The success partial index is unchanged by this drop |
| `reject_source_artifact_update` | Every update fails | No new artifact transition. Seal moves on `source_extraction` | Keep the rejection of every artifact update | The checksum and the other artifact columns still reject every change, including a no-op |
| Checks on `source_record` that mention `genotype_text`, `gt_key_disposition`, `genotype_state`, or `record_state` | Enforced on the shared row | Enforced on `parser_record_interpretation` | Drop with the columns. Recreate on the interpretation table | The same Boolean relationships hold per execution. They are not checked against a shared `genotype_text` |
| `source_allele.allele_state` check and comment | The shared column is the state normalization reads | Column dropped | Drop after the functions that read it are replaced | "Only a usable interpretation can succeed" is enforced on the interpretation row. The shared column is not retained as a shadow copy |

Changed TIM-54 rules, justified in section 8 and section 10. An allele with no success link may today change `source_record_id`, `alt_index`, and `alt_token`. `0002` rejects those updates on every allele. Classification columns may today change in place after alleles exist. They leave the shared row, and a new execution is the revision. Line number is today unique per artifact. `0002` makes it unique per extraction so a corrected split can be stored without a second checksum and without deleting the cited rows. Those are the behavior changes. They are not described as already present in `0001`.

Storage cost of that correction: each new extraction copies the retained lines and the storable tokens. Interpretations are not copied. Concurrent parser executions add interpretation rows and do not add source rows.

The function table is the predicate audit. Section 11 is the inventory of every table, index, trigger, and constraint, including objects this matrix does not replace. Lock order in `0001` is record, then allele, then link, and `analysis_source`, then observation. Section 12 inserts the extraction before the record and does not reverse those two pairs.

## 10. Execution uniqueness

Source publication and parser execution are different writers.

| Phase | Who writes source rows | Who writes interpretations |
| --- | --- | --- |
| Extraction `running` | That extraction only | Nobody. An interpretation insert is rejected until the extraction is `sealed` |
| Extraction `sealed` | Nobody. Identity updates and deletes of cited rows are rejected | Any parser execution that names that extraction |
| Extraction `failed` | Nobody. The row stays and does not hold the sealed unique index | Nobody. A retry is a new attempt id of the same profile |

| Rule | Source-row races | Independent work |
| --- | --- | --- |
| A. One `running` parser execution per artifact | Prevents them by stopping every second writer, including a parser that does not touch source rows | Serializes a second analysis and a second parser version after the rows are already sealed |
| B. One `running` extraction per artifact, and many parser executions after seal | The partial unique index is on `source_extraction.source_artifact_id` where `extraction_status = running`. After seal, parsers do not insert records or alleles | A second analysis and a second parser version run together. Their interpretation primary keys are `(parser_execution_id, source_allele_id)` |
| C. One `running` execution per analysis and parser profile, with no extraction lock | Two analyses can both insert source rows before either seals. The line-number unique key rejects one insert only after the other has written a partial set | This is the parser-phase duplicate guard, not an ingestion lock |

The chosen model is B, plus the duplicate guard from C. One `running` extraction per artifact. After that extraction is `sealed`, the parser unique index is one `running` execution per `(analysis_id, source_extraction_id, parser_profile)`. A duplicate retry of that triple fails the index until the first execution is `failed` or `completed`, then uses a new execution id. A different profile, and a different analysis, do not wait. Two parser versions do not delete each other's interpretations.

Locks. The extraction transaction locks the artifact, then the extraction row, then records in ascending id, then alleles in ascending id, then sets `sealed`. A parser locks its own execution first and takes `FOR SHARE` on the sealed extraction so a delete of that extraction waits. It does not take `FOR UPDATE` on source alleles in order to insert an interpretation. Completion of one execution locks that execution and its interpretation rows, not the other execution. A failed parser is set to `failed` with `failure_reason` `interrupted`. The sealed extraction stays. The retry is a new execution id. A failed extraction attempt stays. The next publication is a new attempt id and the same profile, unless that artifact and profile already have a sealed attempt.

## 11. Migration 0002 outline

Proposed file, not created: `src/wes_wgs_schema/sql/0002_reference_validation_and_analysis_scope.sql`.

The runner applies one file in one transaction under `pg_advisory_xact_lock(874523)` and stores the file's SHA-256 in that transaction. Failure stores no checksum. `0001` is not edited.

Statement order:

1. Abort if any row exists in `source_record`, `source_allele`, `normalization_link`, `observation`, or `normalized_variant`, or if any `analysis.file_outcome` is non-null. Do not delete those rows. Do not insert a parser execution, an interpretation, a validation, or an evaluation to explain them. Existing classifications were not recorded as an execution, so a backfill would be fabricated history.
2. `CREATE EXTENSION IF NOT EXISTS pgcrypto`.
3. Create `source_extraction`. Do not mark any existing artifact sealed, and do not invent an extraction for rows that step 1 already rejected.
4. Create the reference, validation, execution, interpretation, and evaluation tables. Add `parser_execution.source_extraction_id`. Add the composite unique keys in section 2. Insert no rows.
5. Replace `normalization_requires_usable_allele` and `source_allele_with_success_stays_usable` so they no longer read `allele_state` from `source_allele`. Replace `source_record_unparsed_has_no_alleles` so it no longer names `genotype_text`.
6. Drop `source_record.record_state`, `gt_key_disposition`, `genotype_state`, and `genotype_text`, and drop `source_allele.allele_state`, together with the checks that exist only for those columns. Recreate those checks on the interpretation tables.
7. Drop the global one-success index and the method unique constraint. Add `normalization_link.analysis_id`, `parser_execution_id`, and `reference_validation_id`. Add the per-analysis unique indexes. Not-null citations are safe only because step 1 saw an empty link table.
8. Keep `reject_source_artifact_update`. Replace `source_allele_requires_parsed_record` and `normalization_superseded_from_success` as section 9 describes. Add the interpretation immutability triggers, the coverage triggers, the citation triggers, and the unconditional identity-update rejection from section 8. Add one `running` extraction per artifact, and one `running` parser execution per `(analysis_id, source_extraction_id, parser_profile)`. Replace unique `(source_artifact_id, line_number)` with unique `(source_extraction_id, line_number)`.

Analyses with a null `file_outcome` and no source rows remain. They receive no evaluation. A later seal is rejected until a real completed execution and evaluation exist.

Empty source tables are mandatory for this file. Existing source rows cannot be preserved in place. Their text was not stored with an extractor version, and the file bytes are not a column, so a later extraction cannot be rebuilt from the database alone. Existing classifications cannot be migrated truthfully: attaching them to an execution or an extraction whose version was never recorded would fabricate provenance. A development database that already has those rows is rebuilt empty, `0001` is applied, and `0002` is applied to that empty schema. It is not upgraded in place.

Retry is safe when the file has not been recorded. `upgrade` runs each file in one transaction and inserts `schema_migration.checksum` in that same transaction. A failure rolls the SQL and the checksum back. The next `upgrade` runs the whole file again. A recorded checksum that differs from the file on disk is refused. `0002` was not created. It is not claimed safe to apply to a database that fails step 1.

Digest, seal, catalog-code, and composite-citation checks are immediate. Manifest rebuild, interpretation coverage, validation coverage, and equality of `file_outcome` with `current_evaluation_id` are deferred. There is no `is_current` index. Deferred checks do not close the races in section 12. Those races are closed by row locks, or they abort with `40P01`.

### Inventory

`subject`, `wes_wgs_analysis_subject_idx`, `source_artifact`, `wes_wgs_analysis_source_artifact_idx`, `wes_wgs_source_record_artifact_idx`, `normalized_variant`, `wes_wgs_observation_variant_idx`, `wes_wgs_observation_analysis_idx`, `reject_source_artifact_update`, `source_artifact_immutable`, `reject_normalized_variant_update`, `normalized_variant_immutable`, `assert_variant_provenance`, `variant_provenance_from_variant`, `variant_provenance_from_link`, `normalized_variant_has_provenance`, and `normalization_link_keeps_provenance` are retained. They do not gain a second checksum and they do not cascade.

| Object | Action |
| --- | --- |
| `analysis` | Extend. Add `selected_source_extraction_id`, `latest_parser_execution_id`, `current_evaluation_id`, and `next_execution_sequence`. Extend the `germline_assertion` check to allow `malformed` in addition to `true`, `false`, and `absent`. That value stores the approved v1.9 finding. It does not rewrite the TIM-54 document |
| `analysis_source` | Retain the table. Extend the observation trigger as section 9 says |
| `source_record` | Extend with `source_extraction_id`. Drop `record_state`, `gt_key_disposition`, `genotype_state`, and `genotype_text`. Replace unique `(source_artifact_id, line_number)` with unique `(source_extraction_id, line_number)` |
| `source_allele` | Drop `allele_state`. Retain unique `(source_record_id, alt_index)` and the check that rejects empty text and `.` |
| `normalization_link` | Extend with `analysis_id`, `parser_execution_id`, and `reference_validation_id`. Foreign key `(parser_execution_id, analysis_id)` to the execution. Drop `wes_wgs_normalization_one_current_success_idx` and unique `(source_allele_id, method_name, method_version)`. Create only the per-analysis success partial index |
| `normalization_request` | Create. Unique `(analysis_id, normalization_request_id)`, immutable `payload_sha256`, and the link id. Insert no rows |
| `observation` | Extend with frozen `parser_execution_id`. Drop unique `(analysis_id, source_allele_id)`. Create unique `(normalization_link_id)`. Reject every update. The analysis and execution must equal the link |
| `source_allele_requires_parsed_record`, `source_record_unparsed_has_no_alleles`, `source_allele_with_success_stays_usable`, `normalization_requires_usable_allele`, `normalization_superseded_from_success` | Replace, as section 9 |
| `observation_matches_provenance`, `observation_provenance_still_holds`, `observation_requires_current_success` | Replace the status test as section 9 says. Do not drop the allele, variant, or artifact tests |
| `analysis_source_keeps_observations` | Extend |
| `extraction_profile`, `source_extraction`, `parser_execution`, both interpretation tables, `reference_sequence`, `reference_contig`, `reference_contig_alias`, `reference_validation` and its result tables, `analysis_acceptance_evaluation`, `analysis_acceptance_finding`, `adoption_request`, `normalization_request` | Create. Insert no rows. `parser_execution` includes `UNIQUE (analysis_id, execution_sequence)` |
| Identity-update trigger, interpretation immutability triggers, extraction-citation triggers, one `running` attempt per artifact, one `sealed` attempt per `(source_artifact_id, extraction_profile_id)`, one `running` parser execution per `(analysis_id, source_extraction_id, parser_profile)` | Create |

Each immediate and deferred trigger follows its function: `source_allele_parsed_record`, `source_allele_parent_at_commit`, `source_record_unparsed_without_alleles`, `source_record_children_at_commit`, `source_allele_success_stays_usable`, `source_allele_success_at_commit`, `normalization_usable_allele`, `normalization_parent_at_commit`, and `normalization_link_supersede_transition` are replaced. `observation_provenance`, `observation_provenance_at_commit`, `analysis_source_observation_provenance`, `analysis_source_observation_at_commit`, `observation_current_on_observation`, and `observation_current_on_link` are extended. The artifact and variant immutability triggers are retained.

Invariant changes, each named because `0001` does not already do it:

1. `source_record_id`, `alt_index`, and `alt_token` no longer change before a success link. They do not change after insert.
2. `record_state`, `gt_key_disposition`, `genotype_state`, `genotype_text`, and `allele_state` leave the shared row. A new execution is the revision.
3. Line number is unique per extraction, not per artifact.
4. One `SUCCEEDED` link is unique on `(analysis_id, source_allele_id)` where the status is `SUCCEEDED`. The `0001` index on `source_allele_id` alone is dropped. Adding the column is not that drop. The all-status unique `(source_allele_id, method_name, method_version)` is dropped and is not recreated. A retry does not invent a method version.
5. An observation is unique per link, not per analysis and allele, and it is not updated when its link becomes `SUPERSEDED`.
6. An analysis names one selected extraction, one latest execution, and one current evaluation. `0001` has none of those columns.

`germline_assertion` is not one of those six invariant changes. `0002` extends the check so the stored value may be `malformed`. That is the storage of `VCF_GERMLINE_MALFORMED`. It is not `absent`, `true`, or `false`. `0001` still allows only `true`, `false`, and `absent` until `0002` is applied. The TIM-54 document is not edited to pretend `0001` already allows it.

New entities, not changes to an existing TIM-54 predicate: `extraction_profile`, `source_extraction`, `parser_execution`, both interpretation tables, the reference and validation tables, and `analysis_acceptance_evaluation` with its findings. The three analysis foreign keys are new relationships. They are not restatements of a `0001` invariant.

Empty source tables are mandatory. Existing rows have no extractor version, and the file bytes are not a column, so they cannot become a truthful extraction. Existing classifications were not produced by a recorded execution, so they cannot become a historical execution without fabricating that version. A development database that contains those rows is dropped and rebuilt empty. `0001` is applied, then `0002` is applied to that empty schema. It is not an in-place migration.

Retry applies only to a file whose checksum was not recorded. The runner uses one transaction and `pg_advisory_xact_lock(874523)`. The checksum insert is in that transaction. Failure rolls both back, and the next `upgrade` runs the whole file. A recorded checksum that differs from the file is refused. `0002` was not created.

### Uniqueness and ownership

| Invariant | Key and predicate | Failed history and retry |
| --- | --- | --- |
| One running extraction attempt | `UNIQUE (source_artifact_id) WHERE extraction_status = 'running'` | A `failed` row does not match. A new attempt id may be inserted for the same profile. The same attempt id is reused only when its insert aborted |
| One sealed attempt per profile | `UNIQUE (source_artifact_id, extraction_profile_id) WHERE extraction_status = 'sealed'` | A `failed` row does not match. Retry may seal once. A second seal of that pair is rejected and the sealed attempt is reused |
| One running parser execution | `UNIQUE (analysis_id, source_extraction_id, parser_profile) WHERE execution_status = 'running'` | A `failed` or `completed` row does not match. Retry inserts a new execution id. It does not update the old row |
| One current success | `UNIQUE (analysis_id, source_allele_id) WHERE normalization_status = 'SUCCEEDED'` | `FAILED`, `BLOCKED`, `NOT_ASSESSED`, and `SUPERSEDED` do not match. Another analysis is a different key. A second `SUCCEEDED` for the same analysis and allele is rejected until the first is superseded |
| One normalization attempt | `UNIQUE (analysis_id, normalization_request_id)` on `normalization_request`, which stores `payload_sha256` and the link id | The row stays for every link status. The same id and the same hash return the link. A different hash writes nothing. A new id with the same method version inserts another link and does not delete a `FAILED` row. That `FAILED` row does not match the success partial index. `parser_execution_id` is not part of this key |
| One observation per link | `UNIQUE (normalization_link_id)`, and the observation's analysis, execution, allele, and variant equal the link | A `FAILED` link has no observation. A new success link may have a new observation. The old observation stays on its own link |
| One adoption request | `UNIQUE (analysis_id, adoption_request_id)` with the stored `payload_sha256` | The row is kept. The same hash returns the evaluation and does not replay. A different hash fails |

A `FAILED` link does not match `UNIQUE (analysis_id, source_allele_id) WHERE normalization_status = 'SUCCEEDED'`, so another analysis's current success is a different key and a later attempt for this analysis may become `SUCCEEDED` only when no current success remains. Replacing that success is an update of the old row to `SUPERSEDED`, which the supersede trigger allows once, and then every column of that row is immutable. The new attempt does not update or delete the `FAILED` row. An observation is inserted only for a `SUCCEEDED` link, is not updated, and its analysis, execution, allele, and variant must equal that link. The link's foreign key `(parser_execution_id, analysis_id)` is what makes the link belong to one analysis and one execution.

## 12. Concurrency and lock order

Normal `FOR UPDATE` order:

1. `reference_sequence`, then contigs and aliases in primary-key order.
2. `source_artifact`, in ascending id when two are locked.
3. `analysis`, then `analysis_source`.
4. `source_extraction`, then `parser_execution`.
5. `source_record` in ascending id, then `source_allele` in ascending id.
6. Record interpretations, then allele interpretations.
7. `reference_validation`, then its result rows.
8. `analysis_acceptance_evaluation`, then its findings.
9. `normalized_variant`, then `normalization_link`, then `observation`.

| Pair | What the locks do | Failure |
| --- | --- | --- |
| Execution insert against a source-row change | The execution locks the artifact. A content update already holds the record, then needs the artifact. Seal holds the artifact, then the records | `40P01` when the orders differ. Retry the aborted transaction whole. A committed seal rejects later mutation |
| Two extractions, one artifact | One `running` extraction. The second insert fails until the first is `sealed` or `failed` | Source rows have one writer. After seal, parser executions of other analyses proceed |
| Two parser executions, one sealed extraction | Unique only for the same analysis, extraction, and parser profile. Different profiles do not share that index | They do not insert source rows. A duplicate retry waits. A second analysis does not |
| Completion against interpretation insert | Both lock the execution first, then the interpretation rows. Primary keys reject a duplicate pair. The deferred count must match the sealed set | The loser either sees a terminal status or is included in the count. A terminal execution rejects the insert |
| Normalization against completion | The link locks the allele and the interpretation. It requires `completed`. Completion holds those rows until commit | A link cannot cite `running` or `failed`. It waits or is rejected. It does not read a shared `allele_state` |
| Supersede against a new observation | The supersede locks the old link. The new observation locks the new link, then the analysis. Neither statement updates the old observation | `40P01` if the competing transaction already holds the analysis and then locks the old link. Retry the whole adoption with the same `adoption_request_id`. The old observation is not updated |
| Evaluation publication against a new success link | The outcome update holds the analysis, then counts links. The link insert holds the link, then the analysis may be required by the deferred outcome check | `40P01` is possible. Retry the whole transaction. `ACCEPTED` with no current success citing that execution fails at commit even if both statements ran |
| Seal against record or allele mutation | Seal locks artifact, then records, then alleles. `UPDATE` and `DELETE` hold the child first, then the trigger locks the artifact | `40P01`. An identity update no longer moves an allele, so the old move-versus-destination cycle does not commit a move. A delete of a cited allele still deadlocks with seal and then is rejected. The aborted transaction writes nothing |

A caller retries an aborted transaction from the start. If an adoption request row is already committed, the retry compares `payload_sha256` and returns that evaluation or raises. It does not treat a committed request as a new adoption. If the attempt transaction aborted, no row from it remains, and the same attempt id is inserted again. No design here claims a global lock order removes the link-versus-analysis cycle. PostgreSQL locks the `UPDATE` or `DELETE` target before `BEFORE ROW` triggers run.

### Transaction cases

Both extraction attempts lock `source_artifact` `FOR UPDATE` before inserting. Both adoptions lock `analysis` `FOR UPDATE` before links. A retry after `40P01` repeats the whole transaction. An extraction retry reuses the attempt id when that attempt's transaction aborted, and uses a new attempt id only after a committed `failed` row. An adoption retry reuses `(analysis_id, adoption_request_id)`.

| Case | Transactions, rows, and indexes | What happens | What can commit |
| --- | --- | --- | --- |
| Two attempts, one artifact | Both insert `source_extraction` with `running`. Partial unique index on `source_artifact_id` where `running` | Ordinary blocking on the artifact row, then on the index if both reach the insert. Not a deadlock: the artifact lock is first and there is one artifact | One `running` row. The waiter, after the holder commits, either inserts because the holder is no longer `running`, or gets a unique violation and does not insert |
| Retry of a committed failure, same profile | The failed row is not in the running index or the sealed index `(source_artifact_id, extraction_profile_id)` where `sealed`. The retry inserts a new attempt id | No conflict with the failed row. A second concurrent retry is the case above. An attempt that finds a sealed row for that pair is rejected by an immediate trigger before insert | The failed row remains. At most one new `running` row. A sealed pair is not created twice |
| Two parser executions, one sealed attempt | Each inserts its own `parser_execution` and interpretations. Share lock on the sealed extraction. Partial unique index on `(analysis_id, source_extraction_id, parser_profile)` where `running`. Completion locks the analysis before setting `latest_parser_execution_id` | Different analysis or profile: the share locks do not block. Their completions then block on the analysis row. The pointer moves only when `(started_at, execution_sequence)` is strictly greater. An equal timestamp does not keep the older sequence. Same triple: the second insert waits on the index, then unique-violates if the first is still `running` | Both executions, when the keys differ. The pointer names the later start, including when the earlier start commits second. One execution, when the key matches. Neither completion writes `current_evaluation_id`. This is not a deadlock |
| Two adoptions, one analysis | Both lock that `analysis`, then `SUCCEEDED` links in ascending id. Unique `(analysis_id, adoption_request_id)`. Unique one `SUCCEEDED` per `(analysis_id, source_allele_id)` | Ordinary blocking on the analysis row. The waiter runs only after the holder commits. The same request id then reads the stored hash. A different request id is a later adoption | One request row per id. The same hash returns the stored evaluation and does not supersede again. A different hash raises and writes nothing. Two different ids can both commit, in the order they took the analysis lock. The final `current_evaluation_id` is the later one. Old observations stay |
| Adoption and a change of selected extraction | Adoption locks the analysis. The other transaction updates `selected_source_extraction_id` and also locks the analysis | Ordinary blocking on the analysis row. Not a deadlock and not a unique violation | If any execution, evaluation, or observation already exists, the update is rejected when it gets the lock. Adoption then sees the original extraction. If none exist, the update can commit, and adoption has no execution to cite yet. The old evaluation and its observations are not on this path |
| Adoption and another normalization | Adoption locks the analysis, then old links in id order. The other transaction locks one of those links first, then needs the analysis for a deferred check | If the orders differ, PostgreSQL aborts one with `40P01`. If the other waits on the link and does not hold the analysis, it is ordinary blocking, and its later insert of a second `SUCCEEDED` for the same analysis and allele fails the unique index | The aborted transaction writes nothing. The retry of the adoption uses the same request id and, if the other adoption committed, returns that result or rejects a different hash. It does not supersede twice. An old observation is never updated |

## 13. Scenarios A–H

Shared setup: one `source_artifact` checksum, one sealed extraction unless a scenario says otherwise, one `retained_line` per line number inside that extraction, one `source_allele` per `(source_record_id, alt_index, alt_token)`.

A. The same parser version runs twice. Two `parser_execution` rows share `parser_version` and the artifact checksum. Each has its own interpretation rows. The source token is written once. The second run's interpretations do not update the first run's rows. If the classifications agree, the values match and the execution ids do not.

B. Two versions disagree about eligibility. Execution 1 stores `allele_state = USABLE` and a class of `snv`. Execution 2 stores `UNSUPPORTED` for the same `source_allele_id`. `source_allele` has no state column to overwrite. A success link for an analysis cites one of the two interpretation rows. The other execution remains as stored.

C. Two versions disagree about a duplicated `GT`. `sample_text` on the record contains both occurrences. Execution 1 stores `gt_key_disposition = duplicated`, `genotype_state = INVALID`, and null `genotype_text`. Execution 2, if it incorrectly selects one occurrence, stores that text on its own interpretation row. Neither write changes `sample_text` or the other execution.

D. A bug is found after E1 was accepted, and the later execution no longer treats the allele as eligible. Section 6 is the transaction boundary. E1, its evaluation, its `SUCCEEDED` link, and the observation stay. The later execution is stored and is not A's current result. No row presents A's `ACCEPTED` outcome as that later execution's decision.

E. Two analyses share one sealed extraction. Analysis 1's link cites execution 1. Analysis 2's link cites execution 2. Each observation cites its own link. Superseding analysis 1 does not change analysis 2's link or observation. Both executions may be `running` together because they are different analyses. Neither writes source rows.

F. An execution fails after interpretations are committed. Status becomes `failed`. The interpretations stay and cannot be edited. No evaluation and no `SUCCEEDED` link may cite that id. The sealed extraction stays. A retry uses a new execution id and the same allele ids. If the failure is in the extraction and an interpretation already cites it, the rows stay and a new extraction id is the correction. If nothing cites it, that extraction may be deleted.

G. A new execution completes while an older execution has a success link and an observation. The new interpretations are new rows. The old link's `parser_execution_id` is unchanged. The observation still points at the old link. Completion does not write source rows and does not rewrite the older result set. The extraction is already `sealed`.

H. A corrected interpretation is still eligible, and the analysis adopts it. One transaction marks the old link `SUPERSEDED`, inserts a `SUCCEEDED` link citing the new execution, inserts a new observation for that link, and points `current_evaluation_id` at a new evaluation. The old observation still cites the old link and the old execution. If the correction is not eligible, this transaction is rejected and section 6 applies instead. The old evidence is not overwritten in either case.

## 14. Approved TIM-53 v1.9

`docs/wes-wgs/TIM-53-vcf-input-contract.md` is version 1.9. The revision history keeps version 1.8. This section records the approval. It is not a second contract.

A supplied assertion other than the exact strings `germline=true` and `germline=false` is `BLOCKED` with `VCF_GERMLINE_MALFORMED`. It is not absent and it is not `germline=false`. The file is not labeled germline and is not labeled not-germline. `0002` stores that assertion as `malformed`.

A `REC_COLUMNS` line is not a parsed source record. When the file also has at least one parsed record, and no file-level rejection or blocking gate applies, the file is `ACCEPTED_WITH_WARNINGS`. The finding remains `REC_COLUMNS` at error severity. Fixture 19 stays `REJECTED`. No unrelated 1.8 rule changes.

No fixture file was edited for this approval. Existing tests that pass `true`, `false`, and `absent`, and the fixture 19 assertion, stay valid. A later test phase adds the malformed and mixed-line cases. This document does not add them.

## 15. Assumptions

- ALT splitting is the TIM-53 comma split in section 8. A wrong stored token is a new extraction attempt when any interpretation cites the old allele. A failed attempt does not reserve the sealed profile. Empty tokens and a `.` token inside a list are index gaps, not `source_allele` rows, because the TIM-54 check rejects them.
- `retention` is the mechanical storage shape. An execution may not record the opposite shape.
- The base string for each reference contig checksum is retained outside PostgreSQL. The database identity of the dataset is the canonical manifest.
- The current clinical interpretation is `analysis.current_evaluation_id`. Section 6 is how a later execution is stored without moving that pointer.

## 16. Closure

### Confirmed architecture decisions

Decision B stands. Parser executions own classifications. Source rows keep raw text and stable identity inside one extraction. A normalization link cites one execution-scoped allele interpretation. Historical evaluation rows are not updated. `latest_parser_execution_id` is not `current_evaluation_id`.

One artifact has many extraction attempts and one checksum. A profile is the implementation, version, contract, and configuration digest. A failed attempt does not reserve the sealed pair of artifact and profile. A corrected implementation is a new profile. One analysis selects one sealed attempt. Observations are append-only, one per link, and a supersede does not update them. An interpretation's extraction id must equal the allele's extraction id.

Identity columns do not change after insert. One running extraction writes source rows. After seal, parser executions of different analyses and parser profiles run together. A duplicate retry of the same analysis, extraction, and profile does not.

### Approved contract and schema decisions

TIM-53 v1.9 is approved. A malformed germline value is `BLOCKED` with `VCF_GERMLINE_MALFORMED` and is stored as `malformed`. A file with a parsed record and a retained `REC_COLUMNS` line is `ACCEPTED_WITH_WARNINGS` when no rejection or blocking gate applies. Fixture 19 stays `REJECTED`.

The migration `0002` inventory in section 11 is approved as the schema evolution. It is not a rewrite of the accepted TIM-54 document, and it is not the behavior of `0001`. The six named invariant changes stand. The `germline_assertion` check extension is the storage of the new code. The new tables, the request unique keys, `execution_sequence`, and the three analysis pointers are part of that same migration.

No TIM-56 cardinality remains open. The normalization hash is the field list in section 5. The adoption hash is the field list in section 6. The execution sequence is allocated in the insert transaction from `next_execution_sequence`.

### Enforcement

| Invariant | Constraint or transaction rule |
| --- | --- |
| Every foreign key has one owner | Execution unique `(parser_execution_id, analysis_id)` and `(parser_execution_id, analysis_id, source_artifact_id)`. Link foreign key `(parser_execution_id, analysis_id)`. Interpretation primary keys are `(parser_execution_id, source_record_id)` and `(parser_execution_id, source_allele_id)`. Extraction belongs to one artifact. An analysis selects one extraction of its artifact |
| Immutable identity | Identity-update trigger rejects every change of `source_record_id`, `alt_index`, and `alt_token`. Interpretation update is rejected. A completed or failed execution is not updated. `started_at` and `execution_sequence` are not updated. Request and adoption hashes are not updated. Variant update is rejected |
| Failed attempts stay and can be retried | Failed extraction rows are outside both the running and the sealed partial indexes. A new attempt id reuses the profile. Failed, blocked, and not-assessed links are outside the success partial index. A new `normalization_request_id` inserts another link with the same method and version. The old row is not deleted |
| Request idempotency | `UNIQUE (analysis_id, normalization_request_id)` and `UNIQUE (analysis_id, adoption_request_id)`. The request row is inserted before the link or the evaluation. The same hash returns the stored row. A different hash raises and writes nothing. Concurrent inserts of the same id block on the unique index. One commits. The other aborts |
| Sequence allocation | The insert locks the analysis, stores `next_execution_sequence`, and increments it in that transaction. `UNIQUE (analysis_id, execution_sequence)` rejects a duplicate. A rollback returns the integer. Two inserts block on the analysis row |
| Latest execution is not the clinical decision | Completion updates `latest_parser_execution_id` only when `(started_at, execution_sequence)` is strictly greater. That statement does not write `current_evaluation_id` or `file_outcome`. Adoption writes the clinical pointer and does not write the latest-execution pointer |
| Observations are append-only | Every observation update is rejected. `UNIQUE (normalization_link_id)`. Insert requires the link to be `SUCCEEDED` and the analysis, execution, allele, and variant to equal the link. At commit the cited link may be `SUCCEEDED` or `SUPERSEDED` |
| Historical reports stay reproducible | An evaluation row is not updated. A superseded link is not deleted. The observation that cited it is not retargeted. A report for an evaluation reads observations whose frozen execution id is that evaluation's execution |
| Deadlock retry | Section 12. Ordinary blocking, unique violations, immediate rejections, and `40P01` stay distinct. A deadlock aborts the transaction. The retry is the whole transaction, using the same request id when one was supplied |

`0001` does not yet contain these keys. Applying `0002` is what creates them. That is implementation work, not an open design gap. `0002` still aborts unless `source_record`, `source_allele`, `normalization_link`, `observation`, and `normalized_variant` are empty and every `file_outcome` is null. Existing source rows are rebuilt empty rather than backfilled.

### Remaining contradictions

None. The uniqueness table, the foreign keys, and the transaction order name the same owners.

### Remaining user decisions

None. The contract decision and the migration inventory are approved. Implementation has not started.

### Final verdict

READY FOR IMPLEMENTATION.

The relational constraints and the transaction boundaries above enforce the stated invariants once `0002` is applied as section 11 and section 17 specify. TIM-56 is not accepted and is not closed. No migration file, application change, or test has been written.

## 17. Implementation plan

This plan is not implementation. The order is the dependency order. A later phase does not start until the earlier phase's acceptance criteria hold. `0001` is not edited. TIM-54 is not edited. Fixture files are not edited in order to change a published v1.8 outcome.

### 1. Migration 0002

Depends on nothing in the application. Create `src/wes_wgs_schema/sql/0002_reference_validation_and_analysis_scope.sql` and do not apply it to a database that fails the empty-table abort.

The file follows the statement order in section 11: abort when source, link, observation, variant, or non-null `file_outcome` rows exist; enable `pgcrypto`; create the extraction, execution, interpretation, reference, validation, evaluation, adoption, and normalization-request tables with no inserted history; replace functions that read columns before those columns are dropped; drop the shared classification columns and recreate their checks on the interpretation tables; drop the allele-only success index and the all-status method unique; add the per-analysis success partial index, the request unique keys, the link foreign key, and `UNIQUE (analysis_id, execution_sequence)`; extend `germline_assertion` to include `malformed`; add the identity, immutability, coverage, and citation triggers; replace line-number uniqueness with the extraction-scoped unique.

Rollback is the migration transaction. A failure stores no checksum, so the next `upgrade` runs the whole file again. A recorded checksum that no longer matches the file is refused. There is no down migration that invents executions for rows the abort refused. A database that already has source rows is dropped and rebuilt empty, then `0001`, then `0002`.

Acceptance. On an empty schema the file commits and the uniqueness table's indexes exist. On a schema with a source row the file aborts and leaves no checksum. A second run after a forced failure reapplies the whole file. `malformed` is accepted by the check and `absent` is still a different value. The old success index and the method unique are gone.

### 2. Application data model and repository

Depends on phase 1. Repository reads and writes use the new tables. Shared source rows are not given `record_state`, `genotype_text`, or `allele_state`. A link insert includes `analysis_id` and `parser_execution_id`. Pointer updates go through the three analysis columns and no other currentness flag.

Acceptance. A repository test against the migrated schema inserts an execution, a link, and an observation only through the new columns. An update of an identity column, an interpretation, or an observation fails in the database.

### 3. Extraction profile and attempt lifecycle

Depends on phase 2. A profile is the implementation, version, contract, and configuration digest. An attempt is a new row. One running attempt per artifact is the partial unique index, taken under `FOR UPDATE` on the artifact. A sealed pair is reused. A failed attempt stays and does not occupy that pair. A cited failed attempt is not deleted.

Acceptance. Two concurrent attempts for one artifact produce one running row. A failed attempt followed by the same profile inserts a new attempt id. A second seal of the same artifact and profile is rejected and the sealed attempt is reused.

### 4. Parser execution and interpretation lifecycle

Depends on phase 3. An execution is inserted only for a sealed extraction. The insert locks the analysis, assigns `execution_sequence`, and sets immutable `started_at`. One running execution per analysis, extraction, and parser profile. Completion requires full interpretation coverage and then sets `latest_parser_execution_id` only when `(started_at, execution_sequence)` is strictly greater. Completion does not write the clinical pointer. An abandoned run is marked `failed` with `interrupted` and is not edited afterward. A retry is a new execution id.

Acceptance. Two inserts with the same `started_at` receive different sequences and the later sequence wins the pointer even if it commits first only when its pair is greater. An older pair that commits later does not move the pointer. A completed interpretation cannot be updated. A failed execution cannot be cited by a `SUCCEEDED` link.

### 5. Analysis-scoped normalization

Depends on phase 4. The caller supplies `normalization_request_id`. The transaction inserts `normalization_request` first, with the section 5 hash. The same id and hash return the link. A different hash writes nothing. A new id after `FAILED` inserts another link with the same method and version and leaves the failed row. One `SUCCEEDED` per `(analysis_id, source_allele_id)`. A second analysis may also have a `SUCCEEDED` link for that allele.

Acceptance. The three request cases hold, including a retry of an aborted transaction and a retry of a committed request. Two analyses can both be current successes for one allele. A second success in one analysis is rejected until the first is superseded in the same transaction.

### 6. Clinical evaluation adoption and immutable observations

Depends on phase 5. Adoption inserts `adoption_request` with the section 6 hash, inserts the evaluation, supersedes only the links the payload replaces, inserts new observations for new `SUCCEEDED` links, and then sets `current_evaluation_id` and `file_outcome`. It does not set `latest_parser_execution_id`. A `BLOCKED` adoption inserts no success and does not supersede. Observations are not updated. A historical report reads the evaluation's execution, including links that later became `SUPERSEDED`.

Acceptance. The same adoption id and hash return the stored evaluation and do not move the pointer. A different hash writes nothing. After a later adoption, the first evaluation and its observation still reproduce the first report. `file_outcome` equals the current evaluation only.

### 7. Recovery, idempotency, locking, and deadlock retries

Depends on phases 3 through 6, and it does not add a second protocol. Extraction attempts lock the artifact first. Executions and adoptions lock the analysis first. Adoption then locks existing success links in ascending link id. A normalization that locks a link and then needs the analysis can deadlock with an adoption. That abort is `40P01`. The client retries the whole transaction. A committed request is resolved by its hash and is not replayed. An aborted transaction leaves no request row, so the same id is inserted again.

Acceptance. The six transaction cases in section 12 are reproduced on PostgreSQL. Each case ends as that table says: ordinary blocking, a unique violation, an immediate rejection, or one deadlock retry. No case deletes a failed historical row.

### 8. Test plan

Depends on the phase it covers. Migration tests run in phase 1. Concurrency tests run in phase 7. Contract tests for v1.9 run with phase 4 and phase 6.

- Migration: empty apply, non-empty abort, checksum rollback, checksum mismatch refusal, `malformed` distinct from `absent`.
- Concurrency: two extraction attempts, two executions, two adoptions, adoption against a selected-extraction change, adoption against another normalization.
- Contract: `germline=yes` is `BLOCKED` with `VCF_GERMLINE_MALFORMED` and stored `malformed`. Absent stays `VCF_GERMLINE_NOT_DECLARED`. `germline=false` stays `REJECTED`. Fixture 19 stays `REJECTED`. A parsed record beside `REC_COLUMNS` is `ACCEPTED_WITH_WARNINGS` when no blocking gate applies.
- Provenance: a superseded link keeps its observation. A second observation cites the new link. Two analyses do not supersede each other.

Acceptance. These tests pass on the private application database. They do not use the database named `postgres`. Existing fixture 19 and germline `true` / `false` / `absent` tests still pass.

### 9. Documentation and CLI/API compatibility

Depends on phases 4 and 6. After the behavior exists, the ingestion notes and any CLI or API that reports a file outcome name contract `1.9`, the code `VCF_GERMLINE_MALFORMED`, and the mixed-line `ACCEPTED_WITH_WARNINGS` result. They do not say that `0001` already has the new keys. TIM-54 stays the accepted description of `0001`. This plan does not edit those documents now.

Acceptance. A reader of the ingestion notes can distinguish v1.8 history, v1.9 scoring, and the `0002` schema. A client that sends `germline=true`, `germline=false`, or no assertion receives the same outcome family it received under v1.8. A client that sends another assertion receives `BLOCKED` and `VCF_GERMLINE_MALFORMED`.
