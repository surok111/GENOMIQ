# Data Pipeline operations

## Architecture

GenomIQ keeps three stores separate:

| Store | Setting | Default in development |
|---|---|---|
| Knowledge base, review, ingestion, reports | `KNOWLEDGE_DATABASE_URL` | `DATABASE_URL` only when `GENOMIQ_ENV` is not `production` and the dedicated setting is absent |
| Gateway tasks | `GATEWAY_DATABASE_URL` | `sqlite+aiosqlite:///./genomiq.db` |
| Local gene cache | `GENE_DATABASE_PATH` | `data/genedb/genes.sqlite` |

`GENOMIQ_ENV` is `development`, `test`, or `production`. The default is `development`.

In production both PostgreSQL URLs are required, the knowledge URL must be PostgreSQL, and the two URLs must not identify the same host, port, and database. `localhost`, `127.0.0.1`, and `::1` are the same host. Errors do not print passwords. `src/dbconfig.py` is the reader. It does not open a connection by itself.

Windows removes an environment variable that is set to an empty string. An empty `DATABASE_URL` therefore does not block the `.env` file. Release validation sets both knowledge settings to the non-connecting sentinel `postgresql://blocked@127.0.0.1:9/blocked`.

## Schema migrations

Migrations live in `src/kb_schema/sql/` and are applied by `src/kb_schema/migrate.py`. There is no older migration history, so `0001_baseline` is the current schema and `0002_kb_version_snapshot_index` is the first incremental change. Applied files are stored with a SHA-256 checksum in `kb_schema_migration`. A changed file that was already applied stops the upgrade. Running the command again applies nothing.

There is no `kb_snapshot` table. A snapshot is `kb_version.snapshot_version_id` plus rows in `kb_snapshot_entity`.

Migrations do not load `data/parsed_knowledge_base_clean.json` and do not drop tables. `python src/migrate_to_pg.py` is a data load. It still drops the six clinical tables. Do not use it to upgrade a database.

Fresh local database, from the repository root:

```powershell
python run.py kb-migrate --status
python run.py kb-migrate
```

Server deploy, after `GENOMIQ_ENV=production` and `KNOWLEDGE_DATABASE_URL` are set:

```powershell
python run.py kb-migrate --status
python run.py kb-migrate
```

`--status` exits 1 when a packaged migration is pending. `--url` overrides the configured knowledge URL. The gateway task database is not migrated by this command.

## Tests

Isolated release validation:

```powershell
powershell -NoProfile -File C:\CParsing-Gen\release-validation.ps1
```

The script refuses any port other than 55432, uses a new data directory under the temp folder, and deletes that directory after `pg_ctl` stops. It does not stop the primary PostgreSQL service.

## Prefect

Definitions in `src/orchestration/flows.py`:

| Deployment | Flow | Cron | Timezone | Retries |
|---|---|---|---|---|
| `clinvar-tuesday` | `clinvar-ingest` | `0 2 * * 2` | UTC | 2, 60 seconds apart |
| `cpic-daily` | `cpic-ingest` | `0 3 * * *` | UTC | 2, 60 seconds apart |

Ingestion does not approve or publish clinical changes. Failures log the flow name and exception class. Set `ORCHESTRATION_FAILURE_WEBHOOK_URL` to an `http` or `https` URL to also POST `{"flow","error_class"}`. A missing or non-HTTP URL stays log-only. The exception text and database URL are not sent.

Start the in-process scheduler and worker:

```powershell
python run.py orchestrate
```

Stop it with Ctrl+C. Start it again the same way. This process must stay running for a schedule to fire.

Check the definitions without starting the scheduler:

```powershell
python run.py orchestrate --check
```

`--check` does not prove that runs are being served. A schedule-triggered run requires this process to be alive at 02:00 or 03:00 UTC. This Windows workstation is not a continuous host. Missed times are not caught up by the code in this repository. No schedule-triggered run was observed in the 20 November 2026 validation.

## What a publication does

Explicit approval publishes in one transaction: advisory lock, current-version row lock, version insert, snapshot or reused snapshot, published record, audit, and current pointer. A stale expected version returns HTTP 409. A database error during publication rolls the transaction back and leaves the review item pending. Rejected items are not published. The same reviewer repeating the same decision does not create a second version.

Source-record publication and rollback do not rewrite the six live `kb_*` tables. Historical reports read the snapshot for the requested version. A report without `--kb-version` reads the live tables, or the JSON file when PostgreSQL is not usable.
