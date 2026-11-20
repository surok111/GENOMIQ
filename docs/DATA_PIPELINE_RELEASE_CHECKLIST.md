# Data Pipeline release checklist

Evidence run: 20 November 2026, `powershell -File C:\CParsing-Gen\release-validation.ps1`.

The runner created a new PostgreSQL 18 cluster on `127.0.0.1:55432`, database `genomiq_test`, user `snapshot`, trust authentication. `DATABASE_URL` and `KNOWLEDGE_DATABASE_URL` were set to `postgresql://blocked@127.0.0.1:9/blocked` so Windows would not drop an empty variable and application code would not read the primary URL from `.env`. `src/migrate_to_pg.py` was not executed.

## Result

| Phase | Tests | Result | Time |
|---|---|---|---|
| A. Empty public schema, publication, isolation | 13 | OK | 3.242s |
| B. Shared schema, ingest, review, backup | 84 | OK | 15.620s |
| C. Migrations and database configuration | 20 | OK | 9.964s |
| D. Reports, orchestration, parsers | 43 | OK | 291.264s |
| E. Gateway pytest | 47 passed, 1 warning | exit 0 | 4.53s |

Total: 207 tests, 0 failed, 0 skipped. Script exit code 0.

Phase D includes two live-report paths that attempted the blocked sentinel and logged `PostgreSQL KB load failed (ConnectionTimeout)` before using the JSON knowledge base. That wait is against `127.0.0.1:9`, not the primary server.

## Warnings that did not fail the run

- `StarletteDeprecationWarning` from `starlette.testclient` / httpx.
- `PytestRemovedIn10Warning` for `CallSpec2`.
- After gateway pytest, the OpenTelemetry console metric exporter raised `ValueError: I/O operation on closed file`. The pytest exit code was still 0.

## Checklist

| Area | State |
|---|---|
| Knowledge, gateway, and gene-cache settings are separate | Verified by `tests.test_dbconfig` |
| Tests require `TEST_DATABASE_URL` and do not use it as a fallback from `DATABASE_URL` | Verified by `tests.test_postgres_isolation` |
| Production mode rejects one PostgreSQL database for both stores | Verified by `tests.test_dbconfig` |
| Forward-only migrations, order, checksum refusal, idempotency, history preserved | Verified by `tests.test_kb_migrate` |
| Ingestion idempotency, staging, review, no automatic clinical publication | Verified in phase B |
| Atomic publication, HTTP 409, failed-transaction rollback, concurrent approval | Verified in phase A |
| Snapshot, historical report, invalid version, rollback keeps history | Verified in phases A, B, and D |
| PostgreSQL custom-format backup and restore | Verified by `tests.test_pg_backup` |
| Prefect flow definitions, UTC schedules, retries, ingestion does not publish | Verified by `tests.test_orchestration` |
| A long-running scheduler and a schedule-triggered flow run | Not verified |
| Gateway task routes and task database | Verified by gateway pytest. The task database is not part of `pg-backup` |
| Primary database on port 5432 modified by this run | Not done. The service was left running and was not a test target |

## Release decision

READY TO CLOSE WITH DOCUMENTED LIMITATIONS. See `DATA_PIPELINE_KNOWN_LIMITATIONS.md`.
