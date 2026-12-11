# TIM-54 — WES/WGS analysis data model

Status: schema and migration only. TIM-56 streams VCF source records into these tables. It does not normalize, and it does not change this schema.

The store is a separate PostgreSQL database named by `WES_WGS_DATABASE_URL`. It is not the knowledge base and it is not the gateway task store. Migrations live in `src/wes_wgs_schema/sql/` and are applied by `src/wes_wgs_schema/migrate.py`. They refuse a database whose name is `postgres`. File bytes are not a column. The packaged migration list is still only `0001_wes_wgs_foundation.sql`. A database that already applied an earlier text of that file does not receive these rules until it is rebuilt from the current file.

## Entities

| Entity | Role |
| --- | --- |
| `wes_wgs.subject` | Internal subject id. No name, date of birth, or medical-record number. |
| `wes_wgs.analysis` | One submission context for one subject. Holds the external germline assertion and the optional TIM-53 file outcome. |
| `wes_wgs.source_artifact` | Immutable checksum, size, optional VCF version, and optional declared build. |
| `wes_wgs.analysis_source` | Links one analysis to one source artifact. The same checksum can be linked from another analysis without copying a second identity. The artifact link cannot be removed or retargeted while an observation uses it. The observation insert locks that row first, and the check runs again at commit. |
| `wes_wgs.source_record` | One retained source line. Parsed fields stay nullable. An unparsed line keeps `retained_line` and has no allele rows. Once an allele exists, the retained line and its parsed columns stay fixed. |
| `wes_wgs.source_allele` | One ALT token, with its own state. The token is non-empty and is not `.`. Whole-field `ALT` `.` has no allele row. The database stores a symbolic token such as `<DEL>` with the state it is given. |
| `wes_wgs.normalized_variant` | Build-aware identity: build, contig, position, REF, ALT. No patient facts. The row rejects every update. |
| `wes_wgs.normalization_link` | One source allele, one method name and version, and a normalization status. |
| `wes_wgs.observation` | One analysis observing one source allele that normalized successfully. |

Relationships enforced by keys:

- One analysis links to at most one source artifact. `analysis_source.analysis_id` is the primary key.
- One source artifact can be linked from many analyses. `source_artifact_id` is not unique on that table.
- A source record has one `source_artifact_id`. Line number is unique inside that artifact.
- A source allele has one `source_record_id`. `alt_index` is unique inside that record, so one record can hold many ALT alleles.
- Sibling alleles have separate `allele_state` values. Nothing forces those values to match.
- A normalized variant identity is `(reference_build, contig, position, ref_allele, alt_allele)`.
- An observation is not that identity. It is one analysis plus one source allele.

Provenance path:

`analysis -> analysis_source -> source_artifact -> source_record -> source_allele -> normalization_link -> normalized_variant`

The observation row repeats the analysis, source allele, link, and normalized variant. The database rejects an observation whose link belongs to another allele, names another variant, has a status other than `SUCCEEDED`, or whose analysis is not linked to that allele's artifact. `analysis_source_observation_provenance` rejects a later delete or artifact change on that `analysis_source` row while such an observation exists. `original_filename` can still change. Deleting the observation removes that analysis's view and does not remove the success link. After the observation is gone, the `analysis_source` row can be deleted or pointed at another artifact.

A `normalized_variant` row may be inserted before its link in the same transaction. Commit is accepted only when at least one `SUCCEEDED` or `SUPERSEDED` link still points at that row. `normalized_variant_immutable` rejects every update as soon as the row exists, including a no-op and an update made before the link is inserted. A variant that nothing references can be deleted, including inside the inserting transaction. A variant referenced by a success link cannot be deleted, because that link cannot be deleted and the foreign key has no cascade.

## Separate dimensions

These columns are not one status:

- `analysis.file_outcome`: `REJECTED`, `BLOCKED`, `ACCEPTED`, `ACCEPTED_WITH_WARNINGS`, or null before an outcome is written.
- `analysis.germline_assertion`: `true`, `false`, or `absent`. It is not inferred from the VCF.
- `source_record.record_state`: `MISSING`, `UNKNOWN`, `NOT_ASSESSED`, `UNSUPPORTED`, `INVALID`, or `USABLE`.
- `source_record.genotype_state`: `MISSING`, `INVALID`, `NOT_ASSESSED`, or `PRESENT`.
- `source_record.gt_key_disposition`: `absent`, `single`, `duplicated`, or `sites_only`.
- `source_allele.allele_state`: `USABLE`, `UNSUPPORTED`, `INVALID`, or `NOT_ASSESSED`.
- `normalization_link.normalization_status`: `NOT_ASSESSED`, `SUCCEEDED`, `SUPERSEDED`, `FAILED`, or `BLOCKED`.

`USABLE` means the source fact may be considered by a future normalizer. It is not a negative result and not a clinical class. `PRESENT` genotype text is the one assigned GT subfield. A missing genotype cannot be stored as `0/0` or `0|0`. A duplicated GT key is `INVALID`, stores no selected text, and leaves the raw sample column on the record when a sample column exists. Sites-only input is `NOT_ASSESSED` and has no sample column.

A current or former success may be stored only for an allele whose state is `USABLE`. The link build must be the variant build. `source_artifact.declared_build` must be `GRCh37` or `GRCh38`, and the link build must equal it. `normalization_requires_usable_allele` rejects `SUCCEEDED` and `SUPERSEDED` when the declared build is null or different. The schema does not convert GRCh37 to GRCh38. `FAILED`, `BLOCKED`, and `NOT_ASSESSED` point at no variant and do not require a declared build.

Valid provenance for a normalized variant is at least one link whose status is `SUCCEEDED` or `SUPERSEDED`. `SUPERSEDED` means the link was a success and is retained after a newer current result replaced it. It is not `FAILED`. `NOT_ASSESSED`, `FAILED`, and `BLOCKED` do not qualify. The check is a deferred constraint trigger, so the variant row and its link can be inserted in that order inside one transaction. Commit fails when the variant still exists and no qualifying link remains. A `SUCCEEDED` or `SUPERSEDED` link cannot be deleted, even when another qualifying link points at the same variant. `NOT_ASSESSED`, `FAILED`, and `BLOCKED` rows reference no variant and can be deleted. Several source alleles may hold qualifying links to the same variant.

`declared_build` and `normalized_variant.reference_build` are different columns. Inserting a GRCh38 identity does not write `declared_build`. A null declared build does not become GRCh38 because a normalized row uses that build, and it cannot be the build of a `SUCCEEDED` or `SUPERSEDED` link. `hg19` and `hg38` are not accepted values.

## Normalization-link cardinality

Uniqueness of an attempt is `(source_allele_id, method_name, method_version)`. A partial unique index allows only one row per source allele with status `SUCCEEDED`. Other attempts remain: `NOT_ASSESSED`, `FAILED`, `BLOCKED`, and `SUPERSEDED`.

A newer method version replaces the current success inside one transaction. The earlier `SUCCEEDED` row is updated to `SUPERSEDED`. Its variant id, build, method name, and method version stay in place. It is not relabeled `FAILED`. The new row is then inserted as `SUCCEEDED`. A second `SUCCEEDED` row for that allele is rejected while the first one is still current.

`SUPERSEDED` is a transition, not an initial status. `normalization_link_supersede_transition` is a `BEFORE INSERT OR UPDATE OR DELETE` trigger. It rejects an insert whose status is `SUPERSEDED`, and it rejects an update to `SUPERSEDED` from `NOT_ASSESSED`, `FAILED`, or `BLOCKED`. The one accepted update of a `SUCCEEDED` row sets `normalization_status` to `SUPERSEDED` and leaves every other column unchanged: `normalization_link_id`, `source_allele_id`, `normalized_variant_id`, `reference_build`, `method_name`, and `method_version`. An update that keeps the status at `SUCCEEDED` is rejected, including a no-op. An update that changes one of those columns in the same statement as the status change is rejected. `DELETE` of a `SUCCEEDED` row is rejected. That is not a substitute for the status transition.

After that transition the whole row is immutable. Every later `UPDATE` is rejected, including a no-op that assigns the stored values again. `DELETE` is rejected. The source allele, variant, build, method name, method version, and status therefore remain the values stored by the transition. The row still qualifies as provenance when it is the variant's only link. A replacement `SUCCEEDED` link for the same allele can be inserted in that same transaction, and an observation that cited the old link has to be retargeted before commit.

## Observation uniqueness

An observation is unique on `(analysis_id, source_allele_id)`. Repeating processing for that pair cannot insert a second observation. A second analysis, or a second source allele that normalizes to the same variant, is a different observation. The rule is not deduplication by variant identity.

An observation may cite only a `SUCCEEDED` link for its own source allele and variant. The insert and update trigger checks that immediately. A deferred trigger checks it again at commit, including after a link update. `observation_provenance_at_commit` reads the observation row still stored at commit, so a retarget to a replacement `SUCCEEDED` link, or a delete of the observation, is judged from that final row. Superseding the cited link without pointing the observation at the new `SUCCEEDED` link fails the commit. After the observation is retargeted, it cites the new current link and the old link remains `SUPERSEDED`.

## Identity rules

- GRCh37 and GRCh38 rows with the same contig, position, REF, and ALT are different `normalized_variant` rows.
- Uniqueness is `(reference_build, contig, position, ref_allele, alt_allele)`.
- Two analyses observing that identity are two `observation` rows. Uniqueness is `(analysis_id, source_allele_id)`.
- Two ALT indexes on one source record do not share `allele_state`.
- `source_artifact` rejects every update. A later processing run does not replace the checksum, size, version, or declared build.
- Declared build, when present, is only `GRCh37` or `GRCh38`. Null means the import did not confirm a build. `hg19` and `hg38` are not stored as builds. A null or different declared build cannot carry a successful normalization link.
- `source_allele_parsed_record` rejects an allele insert or update whose record is `unparsed`. On insert, and on an update that changes `source_record_id`, it locks that parent record first. `source_record_unparsed_without_alleles` counts alleles for `OLD.source_record_id`. It rejects an update that sets `retention` to `unparsed`, and it rejects a change of `source_record_id`, while those alleles still exist. A parsed record with no allele rows can become `unparsed` when its parsed columns are null, and its `source_record_id` can change.
- The same record trigger freezes retained content while any allele of the old id exists: `source_record_id`, `source_artifact_id`, `line_number`, `retained_line`, `chrom`, `pos_text`, `id_text`, `ref_text`, `alt_text`, `qual_text`, `filter_text`, `info_text`, `format_text`, `sample_text`, and `genotype_text`. `record_state`, `gt_key_disposition`, and `genotype_state` remain processing classifications. They can change when the check constraints and the frozen columns allow the new values. A record with no alleles can still change its content.
- `source_record_children_at_commit` repeats the old-id check at commit. An allele insert that commits while the record update was waiting is still rejected. The record update locks the record and then those allele rows. The allele insert locks the record before inserting the allele.
- `source_allele_with_success_stays_usable` rejects a change of `source_record_id`, `alt_index`, or `alt_token`, and a change of `allele_state` away from `USABLE`, when that allele has a `SUCCEEDED` or `SUPERSEDED` link. An allele with no such link can change those identity fields and can change among `USABLE`, `UNSUPPORTED`, `INVALID`, and `NOT_ASSESSED`.
- `source_allele_alt_token_present` rejects an empty `alt_token` and the token `.`. It does not classify symbolic tokens. `<DEL>` stored as `USABLE` and `<DEL>` stored as `UNSUPPORTED` are both accepted. Choosing the state is the parser's responsibility. This schema does not reimplement the TIM-53 symbolic-allele rules.
- A `source_allele` row referenced by any normalization link cannot be deleted, because the foreign key does not cascade. A success link cannot be removed, so an allele with successful history cannot be deleted. An allele whose links are only `NOT_ASSESSED`, `FAILED`, or `BLOCKED` can be deleted after those links are deleted.
- A `source_record` referenced by an allele cannot be deleted. A record with no alleles can. A `source_artifact` referenced by a record or an `analysis_source` row cannot be deleted. Its columns already reject every update.
- An `analysis` referenced by `analysis_source` or `observation` cannot be deleted. `file_outcome`, `germline_assertion`, and `subject_id` are not source-provenance columns and are not frozen by these triggers.

## Concurrent transactions

The checks above run at PostgreSQL's default `READ COMMITTED` isolation. A statement snapshot does not include a row that another transaction commits after the statement starts, including when this statement waited on a lock that did not change an existing row. The deferred constraint triggers read again at commit. The tests use two connections. One holds its transaction after the locking statement. The other is released only after `pg_stat_activity` shows that its backend is waiting on a lock.

Lock order, chosen so those pairs do not deadlock:

1. `source_record`, then `source_allele`, then `normalization_link`. A successful link insert locks the allele and does not lock the record. `source_artifact` is already immutable, and record content is frozen once an allele exists.
2. `analysis_source`, then `observation`.

One lock cycle remains. `UPDATE source_allele` locks that allele before `source_allele_requires_parsed_record` can lock the destination `source_record`. A second transaction that already holds `FOR UPDATE` on that destination and then updates the same allele locks the record first. Those two orders deadlock. PostgreSQL aborts one transaction with SQLSTATE `40P01` and rolls it back. The other transaction commits. The test waits until `pg_blocking_pids` shows the allele update waiting on the record holder, and only then runs the holder's allele update. The committed result is one complete state: the allele's parent is the destination and its state is unchanged, or the allele remains on the original record and only its state changed. The allele still has one parent. No mixed parent and state is stored.

A caller may retry the aborted transaction from the start. The retry updates the existing allele primary key, so it does not insert a second allele. It runs against the survivor's committed row. If that row makes the retry illegal, the integrity trigger rejects it. The allele row is already locked before a trigger can lock the destination first, so the trigger cannot flip this order. Removing the destination lock would let an allele move onto a record that becomes `unparsed`. The schema does not take a table lock and does not use `SERIALIZABLE`. A single update of a record does not lock an allele that is not yet its child, so that statement alone does not form this cycle.

The two-connection tests cover both orders where each order can leave an invalid committed state:

- A record update to `unparsed` commits, and the waiting allele insert is rejected. No allele is stored.
- An allele insert commits, and the waiting update to `unparsed` or to `chrom` is rejected. The record stays parsed with its original content.
- An allele state change to `INVALID` commits, and the waiting `SUCCEEDED` insert is rejected. No success link is stored.
- A `SUCCEEDED` insert commits, and the waiting change of `allele_state` or `alt_token` is rejected. The allele stays `USABLE` with its original token.
- An `analysis_source` delete commits, and the waiting observation insert is rejected. No observation is stored.
- An observation insert commits, and the waiting `analysis_source` delete or artifact change is rejected. The observation and the original artifact link both remain.

Further two-connection results, each checked from the rows stored after both transactions finish:

- A transaction holds `FOR UPDATE` on a `source_record` and its `source_allele`. Those locks are visible as `RowShareLock` while the transaction is still open. A second transaction updates that record's `source_artifact`. The update is rejected immediately with `source_artifact is immutable` and does not wait on the descendant locks. The checksum, record, and allele stay in place. The same rejection without a second connection is `test_source_checksum_cannot_be_overwritten`.
- A transaction holds the destination `source_record`. A second transaction moves an allele that already has a `SUCCEEDED` link onto that record. It waits on the destination, then fails with `a source allele with successful normalization history cannot change its identity`. The allele, the link, and both records stay as they were. The same rejection without a second connection is `test_successful_allele_identity_is_frozen`.
- A transaction holds the child `source_allele`. A second transaction changes that record's `source_artifact_id`. It waits on the allele, then fails with `a source record with alleles cannot change its retained content`. The record remains on the original artifact. The same column without a second connection is `test_source_record_content_is_frozen_while_alleles_exist`. The concurrent `chrom` change is already `test_concurrent_record_allele_and_observation_races_keep_a_valid_state`.
- A transaction supersedes a `SUCCEEDED` link, inserts the replacement, and retargets the observation, without committing. A second transaction points that observation back at the old link. It waits, then fails with `observation provenance does not match the normalization link`. The observation cites the replacement, and the old link remains `SUPERSEDED`. The same replacement without a second connection is `test_succeeded_link_cannot_be_deleted` and `test_succeeded_link_changes_only_by_status_transition`.

## Not in this schema

Normalization, left-alignment, reference FASTA registration, contig-alias tables, VEP, MANE, HGNC, ClinVar, population frequencies, HPO, and clinical classification are later work. VCF parsing is TIM-56. It writes source rows and does not add tables. `method_name` and `method_version` are labels a future normalizer must supply. This migration does not define a method. It also does not decide that a symbolic ALT token is `UNSUPPORTED`. TIM-56 publishes that state as `UNSUPPORTED`. A `<DEL>` row stored as `USABLE` can otherwise receive a successful normalization link.
