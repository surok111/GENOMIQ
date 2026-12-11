# Data Pipeline known limitations

Recorded after the 20 November 2026 release validation (`release-validation.ps1`, exit code 0, 207 tests, 0 failures).

## Operational

- Prefect schedules are defined and the unit tests register them in UTC. Validation did not leave `python run.py orchestrate` running, and no flow run was triggered by the clock. A schedule fires only while that process is alive. A missed Tuesday 02:00 UTC or daily 03:00 UTC slot is not replayed by this code.
- `ORCHESTRATION_FAILURE_WEBHOOK_URL` is optional. No responder was configured for this workspace. Missing configuration logs the flow name and exception class only.
- This workstation is not a continuous server. Do not describe the schedules as operational until a scheduler is running and a schedule-triggered run has been recorded.

## Database

- `python src/migrate_to_pg.py` still drops `kb_groups`, `kb_genes`, `kb_sections`, `kb_genotypes`, `kb_pgx`, and `kb_recommendations`, then loads `data/parsed_knowledge_base_clean.json`. It is not the upgrade path.
- `0001_baseline` uses `CREATE TABLE IF NOT EXISTS`. It does not repair a table that already exists with a different shape. The validation database was empty before migrations. The primary database was not compared.
- On Windows, setting `DATABASE_URL` to an empty string removes the variable. Application code can then read `.env`. The release script uses a port-9 sentinel so that cannot select the primary server. Two live-report tests then waited on `ConnectionTimeout` to that sentinel and fell back to JSON.
- Publication of a source record and rollback update `kb_version`, `kb_current`, `kb_published_record`, and `kb_audit`. They do not rewrite the six live clinical tables. An entity edit writes a new snapshot. A report without `--kb-version` still reads the live tables.
- Empty `base_version_id` skips the stale-version check. A repeat approval by the same reviewer returns the existing version.
- `pg-backup` does not dump roles or tablespaces. It does not include the gateway task database, the SQLite gene cache, or the JSON knowledge files. Those last two have a separate file copy, `python run.py backup`.

## Product boundaries

Not part of this pipeline closure:

- Multi-tenancy and organization isolation
- Role-based access control beyond the reviewer API-key map
- Requiring an API key on the interpretation route
- CORS restricted to known origins
- Continuous integration
- Patient-data retention or a GDPR program
- Rewriting live clinical tables during publication or rollback
- Docker or a paid hosted scheduler

## Release decision

READY TO CLOSE WITH DOCUMENTED LIMITATIONS.

The pipeline code, migrations, isolated tests, backup round trip, and gateway tests passed. Scheduled execution on a clock is not verified and stays an operations task.
