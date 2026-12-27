# TIM-58 — Post-audit verification and P0 readiness

## Verdict

**Not ready for HGNC Reference integration.** The isolated test run passed 118 tests in the five non-ingestion groups, and 67 of 68 in the ingestion group. One ingestion test errored. Independent synthetic probes reproduced unsafe SQL identity acceptance, `N` success, and failed-request replay across different validations. No approved pinned human reference resource was verified. Passing synthetic tests establish limited behavior, and do not establish clinical readiness.

This document records decisions for approval. No normalization code, schema, migrations, or existing application behavior was changed. No branch was switched and no changes were merged or pushed.

## A. Baseline and verification

`git rev-parse HEAD` returned `5626aea2fc6014b01bd66868bdae303fd0a398d7`. `git status --short --branch` returned `## main...origin/main`. Both `git diff --stat 5626aea2fc6014b01bd66868bdae303fd0a398d7 --` and `git diff --cached --stat` were empty. Thus tracked audited files and migrations match the specified commit. No separate TIM-58 audit report was present in the supplied text; finding IDs below are local labels for its seven bullets.

### Environment and safety

- Windows PowerShell, Python 3.13.8 in a fresh temporary venv, psycopg 3.3.11 and python-dotenv 1.2.4. Project specifies Python 3.12. This run does not replace the 3.12 CI run. `pip check` passed.
- Docker PostgreSQL `16-bookworm` 16.16, temporary container `genomiq-tim58-audit-5349a5dc7f464a408b2d415ccc067b21`, data on tmpfs, host binding `127.0.0.1:55432:55432`. The pre-existing `postgres:16` image failed with `exec format error`; the official bookworm image was pulled and verified. Only synthetic fixtures were used.
- `TEST_DATABASE_URL=postgresql://snapshot@127.0.0.1:55432/genomiq_test`. No `DATABASE_URL` fallback was used. The tests themselves create and drop named `genomiq_wes_wgs_*` databases on this disposable server. No working database or port 5432 was used.
- Preflight checked psycopg connection host, port and database, then `SELECT inet_server_addr()::text, inet_server_port(), current_database()`. Client was `127.0.0.1 55432 genomiq_test`; server returned `172.17.0.2/32, 55432, genomiq_test`, the container address behind the loopback binding. A second preflight checked port and database before the grouped run. Probes checked the same host and port and the disposable normalization database, then rolled back all probe writes.
- The first host connection was denied by the sandbox. The preflight and tests were rerun with approved network access. No test ran on that failed connection.

### Commands and results

The commands below use the temporary interpreter as `$python`. Each group was executed with `& $python -m unittest @modules -v`, with `TEST_DATABASE_URL` and `PYTHONDONTWRITEBYTECODE=1` set as above. The first command used the explicit module name. Logs were captured in `%TEMP%/genomiq-tim58-{group}.log`.

```powershell
& $python -m unittest tests.test_wes_wgs_normalize -v
$modules = @('tests.test_wes_wgs_schema','tests.test_wes_wgs_repository','tests.test_wes_wgs_migration_0002','tests.test_wes_wgs_migration_0003','tests.test_wes_wgs_migration_0004','tests.test_wes_wgs_migration_0005')
& $python -m unittest @modules -v
$modules = @('tests.test_wes_wgs_validate')
& $python -m unittest @modules -v
$modules = @('tests.test_wes_wgs_observe')
& $python -m unittest @modules -v
$modules = @('tests.test_wes_wgs_evaluate')
& $python -m unittest @modules -v
$modules = @('tests.test_wes_wgs_ingest','tests.test_wes_wgs_extract','tests.test_wes_wgs_execute','tests.test_wes_wgs_rejection')
& $python -m unittest @modules -v
```

| Group | Executed | Result | Time |
| --- | ---: | --- | ---: |
| Normalization | 16 | OK | 3.708 s |
| Schema, repository, migrations | 75 | OK | 10.594 s |
| Reference validation | 6 | OK | 1.180 s |
| Observation | 9 | OK | 1.885 s |
| Evaluation | 12 | OK | 2.704 s |
| Ingestion, extraction, execution, rejection | 68 | 1 error | 13.120 s |

Total 186 executed, 185 passed, 1 error, no reported skips. The error was `PersistTests.test_round_trip_on_disposable_database` in `tests.test_wes_wgs_ingest`. `persist._insert_records` inserts `source_record.record_state`, removed by migration 0002, resulting in `UndefinedColumn` wrapped by `IngestError`. The old path also writes `source_allele.allele_state`. The newer extraction/parser route passed its tests. The legacy entry point cannot currently be treated as a working end-to-end route.

### Independent probes

On synthetic `ACGT`, `classify_token('C','N',1)` returned `snv/supported`, and a full `validate_execution` → `normalize_allele` run returned `SUCCEEDED (2,C,N)`. `left_align(2,'T','G','ACGT')` returned `(2,T,G)` despite the source REF mismatch. The normalizer itself calls `_ref_agrees` before that helper.

Two distinct completed validation IDs for the same mismatching record were passed with the same request and link IDs. Both returned `FAILED`, and the second returned `reused=True` with the first validation ID. `_payload_sha256` also produced equal hashes for two synthetic failed outcomes with different validation IDs.

In a rollback-only transaction, a valid synthetic source and passed validation were created via extraction/parser/validation helpers. Direct SQL inserted a normalized variant `(GRCh38, not-a-contig, 999, A, A)` and a `SUCCEEDED` link citing that validation. `SET CONSTRAINTS ALL IMMEDIATE` succeeded. The transaction was rolled back. This demonstrates that SQL provenance checks do not establish canonical allele validity. It does not demonstrate that every malformed link is accepted.

The tests cover synthetic sequences and selected cases. Real FASTA integrity, comprehensive repeat equivalence, cross-resource identity, and production-scale behavior remain unverified. A source test existing is not proof of coverage of every case below.

## B. P0 decisions for approval

| Question | Options and consequences | Recommendation |
| --- | --- | --- |
| Unsupported classes | Decompose MNV/delins or simplify SV would change source meaning and violate TIM-51/TIM-53. Preserve each ALT and its classification instead. | Retain current policy. MNV/complex, long indels over 50 bp, symbolic SV, breakends and `*` remain unsupported. No caller or clinical interpretation. A blocking `SVTYPE` prevents normalization even for sequence ALT. Mixed ALT siblings are assessed independently. Ask for a separate contract decision before expanding classes. |
| Ambiguous `N` | Current `ACGTN` matching treats N literally; C>N can succeed. Literal equality of N does not establish a known base, and N in an ALT or shifted anchor can create ambiguous downstream keys. Alternatively allow N with explicit uncertainty and separate identity semantics. | Propose blocking canonical success when source or derived REF/ALT or required reference context contains N. Preserve source, record explicit reason, never treat N as wildcard. Decide whether the result is `BLOCKED` or `NOT_ASSESSED` and how to represent reasons before changing behavior. Test both sides, N anchors and N at a repeat boundary. |
| UUID ownership | A caller-supplied UUID works if every caller reuses the same ID. A new UUID for an existing key raises an error even though the key is identical. B resolves or creates the ID under the canonical unique key and returns it. | Prefer B. Use a transaction and unique key as the final arbiter, serialize or use conflict-safe insert, re-read and compare identity. Keep request/link IDs separate from variant IDs. This improves retries and multi-worker correctness. Specify migration/compatibility and collision behavior before implementation. |
| Reference build and resource identity | GRCh37 and GRCh38 are distinct. Implicit inference or liftover would change coordinates and violate TIM-53. Current key uses build and contig, while validation names a versioned reference manifest. | Keep explicit confirmed build and matching registered sequence, with no liftover. Require a pinned dataset version, manifest digest, canonical contig, length and sequence digest. Decide whether different resources for the same build can share identity only after sequence equivalence is proven. Preserve the validation/reference ID in provenance. |

TIM-53 §3.2, §3.8 and §3.5 define comparison, build gates and eligibility. TIM-54 owns persisted reference/contig/alias and provenance constraints. The existing `validate.register_reference` and `validate_execution` implement manifest registration and comparison over supplied bases. TIM-53's reference-resource boundary must own approved FASTA acquisition, version pinning, checksum verification, contig metadata and explicit aliases. A loader or resource registry is still needed at that boundary. TIM-58 consumes the verified resource and validation ID, validates its input and derives an allele. It must not maintain an independent FASTA registry. TIM-55 reviews external provenance and licensing; its research record is not an approval of a particular resource. Confirm the concrete manager owner and deployment mechanism before implementation.

### UUID ownership comparison

| Criterion | A — caller owns UUID | B — service resolves UUID |
| --- | --- | --- |
| Correctness | Callers must agree on the UUID for a key; mismatches are rejected | One identity can be resolved centrally from the canonical key |
| Idempotency | Caller retains the UUID and link/request IDs | Service reuses the variant across distinct requests; replay still needs a stable payload hash |
| Concurrency | Existing advisory lock protects reservation but a competing new UUID is rejected | Serialize or use unique-key conflict handling and re-read the winning UUID |
| API | More caller state and conflict recovery | Simpler caller contract with an explicit returned variant ID |
| Database integrity | Unique tuple prevents duplicate keys but does not validate biological identity | The same unique tuple is still required; central resolution alone cannot validate a key |

The current key is `(reference_build, contig, position, ref_allele, alt_allele)`. Any change to its meaning or inclusion of a reference digest requires a separate identity and migration decision. Current reference comparison treats `N` as a literal base, so an `N` in both REF and the reference can pass. The proposed policy must also cover bases introduced during left alignment and prevent `N` from being interpreted as a known nucleotide by annotation.

## C. Updated findings

| ID | Status and evidence | Severity / owner | Proposed action and negative regression |
| --- | --- | --- | --- |
| F1 | Valid. `execute.py` explicitly records `normalization=not-run`; `normalize_allele` and `validate_execution` are separate calls. `persist.py` is a stale legacy writer and its round trip failed. | P0, TIM-58 orchestration with TIM-56 ingestion | Design an explicit coordinator over sealed extraction, completed execution, reference validation and per-allele normalization. Keep evaluation/observation separate. Retire or adapt the stale entry point after approval. Test interrupted and partial runs and no success on failed validation. |
| F2 | Valid for a pinned FASTA loader. `validate.register_reference` accepts in-memory bases and hashes them; `_sequences_match_registration` verifies supplied digests. No pinned FASTA loader or human FASTA was found in the WES/WGS code or tracked files. | P0, TIM-53 resource boundary; TIM-55 provenance | Provide an approved pinned resource and verified loading at the existing boundary. Test wrong digest, length, contig and build. Never register arbitrary bytes as a trusted assembly merely because a caller labels them. |
| F3 | Partly valid. `test_wes_wgs_normalize` covers start/end indels, multiallelic, mismatch, missing sequence, reuse and concurrency. The full requested matrix is absent, especially N, mixed ALT, tandem repeat and SQL bypass. | P1 coverage, P0 for unsafe cases, TIM-58 | Add matrix below with synthetic references and independent expected haplotypes. Preserve parser and schema tests at their owning layers. |
| F4 | Valid. `0001` defines nonempty ACGTN, positive position and unique tuple; `0002` checks eligibility and passed validation on links. The direct SQL probe accepted an impossible identity with successful provenance. | P0, TIM-54 constraints with TIM-58 derivation | Specify enforceable shape, REF≠ALT, reference contig/build linkage and eligibility checks. Cross-row sequence equivalence requires trusted derivation/validation and a defined DB trust boundary. Add commit-time bypass tests. No migration in this task. |
| F5 | Valid for the public helper. `normalize.left_align` does not check the original REF against `contig`; probe returned a mismatched REF. `_outcome` calls `_ref_agrees` first, so the normal workflow has a guard. | P0 if exposed, TIM-58 | Define preconditions and require verification at the public boundary or make the unchecked helper private. Test mismatch, out-of-range and valid anchors. Do not rewrite it now. |
| F6 | Valid. `_payload_sha256` adds validation ID only for `SUCCEEDED`. End-to-end replay with another validation returned the old failed link. | P0, TIM-58 | Include validation ID, including an explicit null, in every status payload; version the hash contract and decide treatment of stored requests. Test same request with changed validation, status and null versus present. |
| F7 | Literal finding valid, ownership needs clarification. `REC_NORMALIZED_EQUIVALENT` appears in the `execute.py` and `evaluate.py` catalogs, with no emission in parser code. TIM-53 §3.6 describes equivalence after derivation, and forbids collapsing source lines. | P1, TIM-58 derived comparison / TIM-53 reporting contract | Define when and where equivalence is emitted once normalized keys exist. Do not emit it from structural parsing. Test equivalent indels on distinct source lines and distinguish identical records and conflicts. |

## D. Conformance plan

Expected statuses below refer to per-allele normalization unless labeled otherwise. `N` expectations are proposed pending approval. Use synthetic contigs for exact expected coordinates and separately verify a pinned real resource before integration. Existing coverage indicates related tests, not complete independent proof.

| Case / fixture | Expected behavior | Coverage / gap |
| --- | --- | --- |
| SNV at first/last base, `ACGT`, 1 A>G / 4 T>C | `SUCCEEDED`, same position and REF | Add explicit endpoints |
| C>N; N>A with reference N | Proposed `BLOCKED`, no canonical ID | Probe confirmed current C>N succeeds; policy open |
| Insertion/deletion, `GACGTAAA`, valid anchored alleles | `SUCCEEDED`, equivalent haplotype, parsimonious representation | Related normalization tests pass |
| Homopolymer and tandem repeat, e.g. `CAAAAG` and `CATATATG` | All equivalent representations yield one leftmost key | Homopolymer-related tests pass; add tandem fixtures |
| Insertion inside a homopolymer | Leftmost valid anchor, same haplotype | Add explicit middle-of-run case |
| Position 1 insertion/deletion | Retain necessary right anchor; no position 0. No possible anchor → no success | Related start tests pass |
| Contig end, valid SNV/indel; REF extends past end | Valid end succeeds; overrun not normalized, distinct range finding | Related end test passes; add overrun |
| Equivalent padded indels from different source lines | Same canonical key and UUID under approved ownership, separate links and source records | Existing equivalence test; add event and cross-request UUID tests |
| Multiallelic `C>G,T` | Two successes, preserve ALT indexes | Existing test passes |
| Mixed `C>G,<DEL>` | Supported G may succeed; symbolic sibling `BLOCKED`, preserve both | Add end-to-end mixed case |
| MNV `AC>GT`, delins `AC>G`, complex replacement | `BLOCKED`, no splitting or silent reduction | Parser tests exist; add normalizer negatives |
| Pure indels of 50 and 51 bp | 50 supported; 51 `BLOCKED` | Add boundary normalization test |
| `<DEL>`, breakend, `*`, `<CNV>`, `<STR>` | `BLOCKED`, original token and reasons retained | Parser fixtures exist; add per-class normalization assertions |
| Sequence ALT with `SVTYPE=DEL` | `BLOCKED` despite SNV primary class | Add end-to-end gate test |
| Mitochondrial contig | `BLOCKED`, no normalized variant | Add explicit normalizer test |
| Unknown contig, registered alias, unregistered alias | Unknown `NOT_ASSESSED` or blocked by reference gate, registered alias resolves to canonical contig; no inferred alias | Add explicit status assertions |
| GRCh37/38 same coordinates; wrong build or missing declaration | Distinct keys for matching builds; mismatch `BLOCKED`, missing `NOT_ASSESSED`; no liftover | Build-aware test passes; expand both directions |
| Missing sequence or validation | `NOT_ASSESSED`, no success | Existing tests pass |
| REF mismatch | `FAILED`, no variant; raw source unchanged | Existing test passes |
| Sequence checksum or length mismatch | Refuse invalid resource before success; separate integrity errors | Existing tests pass; add loader-level checks |
| Same request and payload; changed validation with same failed request | Replay returns same link for identical payload; changed payload must be rejected | Replay passes; changed validation currently incorrectly reuses |
| Concurrent same request / same canonical key with different UUIDs | One request result; under proposed service ownership one variant, distinct provenance links | Existing same-request test passes; add cross-analysis and conflicting UUID tests |
| Direct SQL invalid success, REF=ALT, unknown contig, out-of-range, nonminimal allele or wrong reference | Reject invalid identity at the agreed trust boundary and preserve valid transactional provenance | Probe accepted REF=ALT and unknown contig; add separate bypass cases and valid controls |

Suggested fixtures use small explicit `ReferenceContig` strings and SHA-256 manifests, VCF 4.2 files with exact declared builds, and separate parser executions for each record. Assert source row immutability, link/validation provenance, no observations on failure, and no partial writes on rollback. Statuses for unknown contigs and ambiguous bases must be finalized before locking the test expectations.

## E. Readiness

**Not ready.** The existing implementation succeeds on the tested synthetic normalization paths and preserves source rows in the covered cases. It lacks an integrated trusted resource path, has a failing legacy ingestion route, allows invalid canonical identities through SQL, and reuses failed requests across distinct validation IDs. The N policy and UUID ownership remain unapproved. No human reference FASTA or HGNC integration was verified. A conditional readiness verdict would require these P0 issues to be resolved and tested.

## F. Sequenced implementation proposal

1. Obtain approval for N handling, UUID ownership, reference-resource equivalence and the equivalence finding's owner. Record status and error semantics. No code change before approval.
2. At the TIM-53 resource boundary, implement pinned reference loading and integrity checks after TIM-55 provenance review. Accept only verified build, manifest, contig and checksum/length matches; test corruption and wrong-build inputs.
3. Design TIM-54 integrity enforcement and forward migration if required. Test direct SQL negative cases and valid transaction provenance on a disposable database. Do not edit historical migrations.
4. Implement TIM-58 request hashing and canonical identity resolution, then the agreed N policy and helper boundary. Test retry, concurrent requests, rollback and identity reuse. Keep existing unsupported classes intact.
5. Connect the approved execution path to validation and normalization without changing source records. Resolve the legacy writer separately with TIM-56 ownership. Add equivalence reporting only after normalization. Verify mixed ALT and source preservation.
6. Execute the full conformance matrix on Python 3.12 and isolated PostgreSQL, including real pinned reference integrity checks and regression tests. Obtain independent review and record evidence before reconsidering HGNC Reference integration. HGNC nomenclature integration remains out of scope here.
