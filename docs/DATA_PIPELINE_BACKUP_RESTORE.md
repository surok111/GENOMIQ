# Data Pipeline backup and restore

These are separate procedures. None of them is a full copy of every GenomIQ store.

## PostgreSQL knowledge base

`python run.py pg-backup` and `python run.py pg-restore` call `pg_dump` and `pg_restore` in custom format. The URL is an explicit argument. The commands do not read `DATABASE_URL`. The password is passed only to the client tool and is redacted from errors. Restore refuses to run without `--force`. The target database must already exist. Roles and tablespaces are not dumped.

The archive is checked for these tables:

`kb_groups`, `kb_genes`, `kb_sections`, `kb_genotypes`, `kb_pgx`, `kb_recommendations`, `clinvar_staging`, `cpic_guideline`, `cpic_recommendation`, `cpic_drug_sync`, `pending_changes`, `kb_version`, `kb_current`, `kb_audit`, `kb_snapshot_entity`, `kb_published_record`.

On 20 November 2026, `tests.test_pg_backup` passed inside `release-validation.ps1` on `127.0.0.1:55432`. That included a round trip into an empty `genomiq_restore` database and a restore over an existing `version_number` 1. The primary server was not the target.

Backup:

```powershell
python run.py pg-backup --url "postgresql://USER:PASSWORD@HOST:PORT/genomiq_knowledge" --output C:\backups\genomiq_knowledge.dump
```

The command prints the host, port, database, and byte size. It does not print the password. Confirm the archive exists and its length is greater than zero before deleting any older copy.

Restore into a database created for that purpose:

```powershell
python run.py pg-restore --url "postgresql://USER:PASSWORD@HOST:PORT/genomiq_knowledge_restore" --input C:\backups\genomiq_knowledge.dump
```

That exits 2 and does not start `pg_restore`. To replace objects in the named target:

```powershell
python run.py pg-restore --url "postgresql://USER:PASSWORD@HOST:PORT/genomiq_knowledge_restore" --input C:\backups\genomiq_knowledge.dump --force
```

`--force` is destructive for the database named in `--url`. Read the URL before running it. Do not pass the primary development database.

## SQLite gene cache and JSON files

`python run.py backup` copies, when those files exist:

- `data/genedb/genes.sqlite`
- `data/parsed_knowledge_base_clean.json`
- `data/parsed_knowledge_base.json`

into `data/backups/<timestamp>/` with `manifest.json`. This does not include PostgreSQL version history, staging, review rows, or the gateway task database.

```powershell
python run.py backup
python run.py backup --list
python run.py backup --restore <timestamp>
```

## Gateway task database

Not included in `pg-backup` or `python run.py backup`. In development the task store is `gateway/genomiq.db` (SQLite). A PostgreSQL task database set with `GATEWAY_DATABASE_URL` needs its own `pg_dump`. This repository does not add that command.

## Not a complete system backup

A knowledge-base custom dump plus `python run.py backup` still omits the gateway task database, Redis, Prefect's local server database, and PostgreSQL roles.
