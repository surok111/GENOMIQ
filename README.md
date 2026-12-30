# GENOMIQ

Интерпретация генетических анализов пациента по базе знаний (8 групп генов) с выдачей HTML/JSON-отчётов.

## Структура

```
GENOMIQ/
├── run.py                 # CLI: build / report / sync / backup
    ├── app.py                 # веб-интерфейс (streamlit run app.py)
    ├── requirements.txt
    ├── src/                   # модули пайплайна
    │   ├── md_parser.py       #   data/group*.txt → parsed_knowledge_base.json
    │   ├── cleanup.py         #   постобработка → parsed_knowledge_base_clean.json
    │   ├── interpreter.py     #   сопоставление генотипов пациента с базой
    │   ├── html_report.py     #   HTML-отчёт
    │   ├── pdf_parser.py      #   PDF лаборатории → txt
    │   ├── analyzer.py        #   анализ базы знаний → reports/analysis_report.*
    │   ├── export_for_review.py  # выгрузка базы в Excel для ревью
    │   ├── orcid_search.py    #   поиск экспертов по ORCID
    │   ├── genparser/         #   парсер таблиц генов из .docx
    │   └── genedb/            #   живая БД генов (OMIM, ClinVar, ClinPGx) + бэкапы
    ├── data/
    │   ├── group1..8_*.txt    # исходные тексты базы знаний
    │   ├── parsed_knowledge_base*.json
    │   ├── genedb/genes.sqlite  # кэш внешних API
    │   ├── backups/           # снимки SQLite + JSON базы знаний
    │   ├── input/             # .docx для genparser
    │   └── output/            # результаты genparser
├── samples/               # анализы пациентов (txt/docx/pdf)
├── reports/               # сгенерированные отчёты (orcid/ — выгрузки ORCID)
├── scripts/               # отладочные проверки
├── docs/                  # сайт проекта
└── gateway/               # API для ЛИС (FastAPI): очередь, статусы, воркер
    ├── app/               #   пакет приложения (uvicorn app.main:app)
    ├── docker-compose.yml #   Postgres + Redis
    └── requirements.txt
```

## Запуск

Проверенный интерпретатор проекта — Python 3.12 (см. `.python-version`). На macOS его ставит `bash scripts/setup-macos.sh`: создаётся `.venv`, в него ставятся зависимости корня и `gateway/`.

```bash
bash scripts/setup-macos.sh
cp .env.example .env
.venv/bin/python run.py db-status
.venv/bin/python -m streamlit run app.py
```

`cp .env.example .env` копирует шаблон, который есть в репозитории. В шаблоне нет настоящих ключей. Файл `.env` не коммитится.

Windows, из корня репозитория:

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

python run.py build
python run.py report samples/test_report.txt
streamlit run app.py
python run.py sync --genes SOD2
python run.py sync
python run.py db-status
python run.py clinvar-ingest --source path\to\variant_summary.txt.gz
python run.py cpic-ingest
python run.py backup
python run.py backup --list
python run.py backup --restore 20261101T083000Z
```

`python run.py backup` — снимок SQLite и JSON. Он не вызывает `pg_dump`.

## macOS и PyCharm

1. Откройте в PyCharm папку репозитория GENOMIQ. Не открывайте отдельно `src` или `gateway`.
2. Интерпретатор: Settings → Project → Python Interpreter → Add Interpreter → Existing → `.venv/bin/python`. Его создаёт `bash scripts/setup-macos.sh`. Если `.venv` уже есть и это не Python 3.12, скрипт останавливается и не удаляет каталог.
3. Sources Root: каталог `src`. В репозитории это записано в `.idea/GENOMIQ.iml`. Если PyCharm не подхватил модуль, правой кнопкой по `src` → Mark Directory as → Sources Root. Каталог `gateway` источником того же модуля не помечать: там пакет `app`, а в корне лежит файл `app.py`.
4. Основное приложение: рабочая директория — корень репозитория. Конфигурация `GenomIQ Streamlit` (`.run/GenomIQ Streamlit.run.xml`) запускает `streamlit run app.py`. Конфигурация `GenomIQ db-status` читает локальный SQLite-кэш генов и не подключается к PostgreSQL.
5. Тесты корня: рабочая директория — корень, команда `.venv/bin/python -m unittest discover -s tests -v`. Конфигурация `GenomIQ unittest` делает то же самое и не задаёт URL базы.
6. Gateway: рабочая директория `gateway`. Конфигурация `Gateway pytest` запускает `pytest tests`. Конфигурация `Gateway uvicorn` запускает `uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`. Очереди нужен Redis (`redis://localhost:6379/0`). База задач по умолчанию — SQLite `gateway/genomiq.db`. PostgreSQL для этого не обязателен.
7. Тестовая PostgreSQL, только если нужны интеграционные тесты. Сервер слушает `127.0.0.1:55432`, не порт 5432:

```bash
bash scripts/dev-postgres.sh start
export TEST_DATABASE_URL=postgresql://snapshot@127.0.0.1:55432/genomiq_test
.venv/bin/python -m unittest discover -s tests -v
bash scripts/dev-postgres.sh stop
bash scripts/dev-postgres.sh status
```

`start` создаёт или снова запускает кластер, который создал этот скрипт. `stop` останавливает его и оставляет каталог данных и `server.log`. `status` печатает состояние. `clean` удаляет каталог только если в нём есть маркер `.genomiq-dev-postgres` и `pg_ctl` подтвердил, что сервер остановлен. Чужой каталог и процесс, который просто занял порт, скрипт не трогает. `initdb`, `pg_ctl` и `createdb` берутся из одного каталога и должны сообщать одну версию.

В Run Configuration PyCharm ту же `TEST_DATABASE_URL` можно добавить вручную после `start`. Готовой конфигурации, которая сама чистит или меняет базу, в `.run` нет.

8. Запуск и остановка тестового сервера — команды выше. Без Homebrew-сервера: `brew install postgresql@16`. Postgres.app тоже подходит: скрипт ищет инструменты в `/opt/homebrew`, `/usr/local`, Postgres.app и `/Library/PostgreSQL`.
9. Без PostgreSQL можно запускать Streamlit, `run.py db-status`, тесты шлюза и модульные тесты, которые не вызывают `tests.postgres_isolation`. Интеграционные модули при пустом `TEST_DATABASE_URL` завершаются ошибкой `TestDatabaseNotConfigured` и не читают `DATABASE_URL`.

`pg_dump` и `pg_restore` ищутся в PATH и в каталогах Homebrew, Postgres.app, EDB и `/usr/lib/postgresql`. Пара `pg_dump`/`pg_restore` из разных каталогов для backup не используется. Пароль передаётся через `PGPASSWORD` дочернего процесса и вырезается из текста ошибки. `release-validation.ps1` остаётся сценарием для Windows.

## Troubleshooting

- `Python 3.12 is required` или `.venv` указывает на другую версию. Поставьте `brew install python@3.12` и снова запустите `bash scripts/setup-macos.sh`. Существующий `.venv` скрипт не удаляет.
- PyCharm не видит `interpreter` или `pg_dump`. Он запущен из Dock и не читает `~/.zprofile`. Выберите `.venv/bin/python` явно. Клиент PostgreSQL скрипт backup ищет и вне PATH.
- `ModuleNotFoundError` для модулей из `src`. Корень проекта — папка GENOMIQ, Sources Root — `src`, рабочая директория запуска — корень.
- `ModuleNotFoundError: app` при старте gateway, либо импортируется корневой `app.py`. Рабочая директория gateway-запусков — `gateway`. Не помечайте `gateway` как Sources Root модуля, в котором уже есть `app.py`.
- `Port 55432 is already in use`. Скрипт не останавливает чужой процесс. Посмотрите слушателя: `lsof -nP -iTCP:55432 -sTCP:LISTEN`.
- `No font for regular` при сборке ролика в `video_overlay`. На macOS нужен Arial (`/System/Library/Fonts/Supplemental/Arial.ttf`), на Linux — DejaVu или Liberation. Windows-шрифт не обязателен. Входное видео передаётся явно: `python video_overlay/convert.py --input recording.mp4`.
- `from docx import Document` падает после установки. Нужен пакет `python-docx`. Отдельный пакет PyPI `docx` занимает то же имя импорта и в `requirements.txt` не входит.
- Интеграционный тест пишет, что не задан `TEST_DATABASE_URL`. Это не пропуск проверки: без одноразового сервера на `127.0.0.1:55432` такой тест не запускался. Не подставляйте рабочий `DATABASE_URL`.

## Review queue

ClinVar and CPIC ingestion still write only their staging tables. When a staged record is inserted, updated, or removed, the same database transaction adds a row to `pending_changes`. Unchanged records are not queued. Approving a row records the reviewer and the time. It does not write `kb_groups`, `kb_genes`, `kb_sections`, `kb_genotypes`, `kb_pgx`, or `kb_recommendations`.

The queue is created by `CREATE TABLE IF NOT EXISTS` inside the existing migration (`src/migrate_to_pg.py`) and again by ingestion. A knowledge-base reload drops and refills the `kb_*` tables and does not drop `pending_changes`. Apply it with:

```
python src/migrate_to_pg.py
```

Do not run that command just to create the queue: ingestion creates the table on the first queued change. Use the migration when you also want to reload the clinical tables from the JSON file.

Risk scores are the sum of each matching category, once:

| Change | Score |
|---|---:|
| Clinical classification from Benign or Likely benign to Pathogenic or Likely pathogenic | 50 |
| Any other `clinical_significance` change | 50 |
| Recommendation text | 40 |
| Gene-drug relationship (`drugname`, `lookupkey`, `guidelinename`, CPIC gene fields) | 40 |
| Evidence level or ClinVar review status | 30 |
| Cross-source conflict | 30 |
| Unrecognized field | 30 |
| Metadata only (`formatting`, `spelling`, `source_retrieved_at`, `content_sha256`) | 5 |

Metadata is not added when a clinical or unrecognized category also matches. An unrecognized change stays `pending`. Only a diff whose every field is on that metadata list, with a score below 10, is stored as `auto_accepted`. That status is not publication.

`change_type = conflict` is always pending and adds 30. The ingesters do not yet compare ClinVar with CPIC: the two staging tables do not share a join key, so no cross-source conflict is inferred automatically.

Review routes are on the gateway app and require `X-API-Key`. The key must be present in `REVIEWER_API_KEYS`, a JSON object of key to reviewer id, for example `{"replace-with-a-reviewer-key": "reviewer-name"}`. The reviewer id stored on the decision is the value from that map. Set `KNOWLEDGE_DATABASE_URL` to the knowledge-base PostgreSQL database. In development, if that setting is absent, ingestion, reports, and review use `DATABASE_URL` and say so. The gateway task database is separate and is not used for the queue. In production the two PostgreSQL databases must be different.

```
GET  /v1/review/queue?limit=50&offset=0
GET  /v1/review/queue/{id}
POST /v1/review/queue/{id}/approve
POST /v1/review/queue/{id}/reject
```

`GET /v1/review/queue` returns pending rows, highest `risk_score` first. Approve and reject are refused with `409` when the row is already final, except when the same reviewer repeats the same decision. A missing id is `404`. A missing or unknown key is `401`.

Local checks, from the project root with the virtualenv active:

```
python -m unittest discover -s tests -v
python run.py clinvar-ingest --source tests/fixtures/clinvar_variant_summary_sample.tsv
python run.py cpic-ingest
```

Knowledge-base schema changes use forward-only SQL migrations. The repository has no earlier migration history, so `0001_baseline` is the current schema and `0002_kb_version_snapshot_index` is the first incremental change. There is no `kb_snapshot` table: a snapshot is `kb_version.snapshot_version_id` plus rows in `kb_snapshot_entity`. Migrations do not load `data/parsed_knowledge_base_clean.json` and do not drop tables. `src/migrate_to_pg.py` remains a data load and still drops the six clinical tables; do not use it to upgrade an existing database.

Fresh local database, from the project root:

```
python run.py kb-migrate
python run.py kb-migrate --status
```

`kb-migrate` reads `KNOWLEDGE_DATABASE_URL`, or `DATABASE_URL` when that setting is absent and `GENOMIQ_ENV` is not production. `--status` prints the applied version and exits 1 when a packaged migration is still pending. A server deploy uses the same commands with `GENOMIQ_ENV=production` and an explicit `KNOWLEDGE_DATABASE_URL`. Pass `--url` only for a database other than the configured knowledge base. The gateway task database is not migrated by this command.

Database tests read `TEST_DATABASE_URL` from the process environment or from that one line in `.env`. They do not read `DATABASE_URL`, and `KB_SNAPSHOT_TEST_DATABASE_URL` is ignored. If `TEST_DATABASE_URL` is missing, or names the same host, port, and database as `DATABASE_URL`, the integration test fails before it opens a connection. `localhost` and `127.0.0.1` are the same host. Application code uses `KNOWLEDGE_DATABASE_URL` for ingestion, reports, and review. `DATABASE_URL` is only a development fallback when the dedicated setting is absent. The gateway reads `GATEWAY_DATABASE_URL` and does not read `DATABASE_URL`. Tests do not use either application URL.

These PowerShell commands create a disposable cluster and run the isolation checks against `genomiq_test` on port 55432. They do not run `src/migrate_to_pg.py`.

```powershell
$bin = "C:\Program Files\PostgreSQL\18\bin"
$data = Join-Path $env:TEMP "genomiq-test-pg"
& "$bin\initdb.exe" -D $data -U snapshot --auth=trust --encoding=UTF8 --locale=C
& "$bin\pg_ctl.exe" -D $data -l (Join-Path $data "server.log") -o "-p 55432 -h 127.0.0.1" -w start
& "$bin\createdb.exe" -h 127.0.0.1 -p 55432 -U snapshot genomiq_test
$env:TEST_DATABASE_URL = "postgresql://snapshot@127.0.0.1:55432/genomiq_test"
& .\.venv\Scripts\python.exe -m unittest tests.test_postgres_isolation -v
& "$bin\pg_ctl.exe" -D $data stop -m fast
```

`tests.test_publication_atomicity` and `tests.test_snapshot_query` create their own version tables and require `public` to start without `kb_version`. Run them before the modules that initialize the shared schema. `tests.test_kb_version`, `tests.test_review_queue`, `tests.test_clinvar_ingest`, and `tests.test_cpic_ingest` call `tests.schema_fixture.initialize_test_database`, which executes `SCHEMA_SQL` and inserts one group, gene, section, and pharmacogenomic row. That helper does not load `data/parsed_knowledge_base_clean.json`.

```powershell
& .\.venv\Scripts\python.exe -m unittest tests.test_publication_atomicity tests.test_snapshot_query tests.test_schema_fixture tests.test_kb_version tests.test_review_queue tests.test_clinvar_ingest tests.test_cpic_ingest -v
```

The ingest commands queue changes. They do not publish them. The sample ClinVar command reads the local fixture and does not download NCBI.

## Orchestration and versioning

The live `kb_*` tables remain the current clinical store. Publication does not rewrite those rows. Each published version stores an immutable snapshot pointer, the approved source record, and an audit row. The current version is one row in `kb_current`.

Approving `POST /v1/review/queue/{id}/approve` publishes inside the same transaction. If publication fails, the approval is rolled back and the change stays `pending`. `pending` and `rejected` changes are not published. A repeated approval by the same reviewer returns the existing version and does not publish again. A change queued against an older current version is rejected as stale.

A source-only ClinVar or CPIC approval still creates a new logical knowledge-base version. The approved source payload is stored in `kb_published_record`. When that payload has no `kb_entity` operation, the new version reuses the parent `snapshot_version_id` and does not copy snapshot rows. It does not change `kb_groups`, `kb_genes`, `kb_sections`, `kb_genotypes`, `kb_pgx`, or `kb_recommendations`. A new clinical snapshot is created only when the approved payload contains a valid `kb_entity` operation: `insert`, `update`, or `delete` of one group, gene, section, genotype, pharmacogenomic row, or recommendation.

`POST /v1/knowledge_base/rollback/{version_id}` requires the same reviewer API key. It creates a new version whose snapshot and published records match the selected version. Older versions stay in the database.

Reports record `knowledge_base_version_id` and `generated_at`. Without `--kb-version`, report generation still reads the live knowledge base. With `--kb-version`, the report uses that snapshot only.

```
python run.py report samples\test_report.txt --kb-version <version-id>
python run.py orchestrate
```

`python run.py orchestrate` is the scheduler and the worker. It stays in the foreground and serves `clinvar-tuesday` (`0 2 * * 2`) and `cpic-daily` (`0 3 * * *`) with timezone `UTC`. The flows call the existing ingest functions and do not approve or publish. A deployment row in the local Prefect database does not mean a schedule is running. Runs created by tests have no deployment id.

On Windows, from `C:\CParsing-Gen`:

```powershell
& .\.venv\Scripts\python.exe run.py orchestrate --check
& .\.venv\Scripts\python.exe run.py orchestrate
```

`--check` prints the schedules and does not start them. Leave the `orchestrate` window open. Stop it with Ctrl+C. Restart by stopping that process and running the same command again. While it is running, the process log should show both schedules, and `prefect deployment ls` should list `clinvar-tuesday` and `cpic-daily`. A served run is one whose deployment id is set. Do not treat `--check` or an old database row as a health check.

Failure notifications log `flow` and `error_class` only. To also POST `{"flow","error_class"}`, set `ORCHESTRATION_FAILURE_WEBHOOK_URL` to an `https://` endpoint you control before starting `orchestrate`. An empty or non-HTTP value stays log-only and does not stop the flow. This repository does not name the person who answers that endpoint.

`pg-backup` and `pg-restore` use `pg_dump` and `pg_restore` in custom format for the PostgreSQL knowledge database. The URL is an explicit argument. These commands do not read `DATABASE_URL`. Restore drops and recreates objects in the target database and refuses to run without `--force`. The target database must already exist. `python run.py backup` remains the SQLite and JSON snapshot.

```powershell
$bin = "C:\Program Files\PostgreSQL\18\bin"
$dump = Join-Path $env:TEMP "genomiq-kb.dump"
& .\.venv\Scripts\python.exe run.py pg-backup --url "postgresql://snapshot@127.0.0.1:55432/genomiq_test" --output $dump
& "$bin\createdb.exe" -h 127.0.0.1 -p 55432 -U snapshot genomiq_restore
& .\.venv\Scripts\python.exe run.py pg-restore --url "postgresql://snapshot@127.0.0.1:55432/genomiq_restore" --input $dump --force
```

Create the version tables by running an ingest or an approval. `python src/migrate_to_pg.py` also creates them. That command reloads the clinical tables from JSON; it does not drop `kb_version`. The first publication copies the live tables into a baseline snapshot once.

Живая БД хранится в `data/genedb/genes.sqlite`. Перед каждым `sync` автоматически создаётся бэкап в `data/backups/`.

OMIM: при наличии `OMIM_API_KEY` (https://omim.org/api) используется официальный REST; иначе — NCBI Entrez (`db=omim`), которого достаточно для ссылок вида https://omim.org/entry/601769. ClinVar — NCBI E-utilities. ClinPGx — https://api.clinpgx.org/ (лимит 2 запроса/с). Ключи кладутся в `.env` (см. `.env.example`).

Отдельные скрипты (`src/analyzer.py`, `src/export_for_review.py`, `scripts/*.py`) запускаются из корня проекта.

## API Gateway

Из корня репозитория `python -m pytest -q` по умолчанию запускает только тесты gateway.
Корневой `pytest.ini` ставит каталог `gateway` перед корневым `app.py` при импорте пакета `app`.
Для основного набора используйте `python -m unittest discover -s tests -v` с настроенным
тестовым PostgreSQL 16 и `TEST_DATABASE_URL`. Для запуска обоих наборов через pytest
в этом же окружении укажите оба каталога явно — `python -m pytest -q gateway/tests tests`.

Код из `genomiq-api-gateway` лежит в `gateway/`. Это приём запросов от лабораторной системы: `POST /v1/genomic-interpretations` ставит задачу в Redis, воркер пишет статус в БД. Веб-интерпретатор (`app.py`, `run.py`) остаётся отдельной точкой входа. Воркер вызывает `MockAIService` при `USE_MOCK_AI=true` (MTHFR C677T по подстрокам CT/TT/CC в `raw_data`). Для демо используйте `"raw_data": "rs1801133:CT"`. Подключение к `src/interpreter.py` — следующий шаг.

По умолчанию база задач — SQLite (`gateway/genomiq.db`); Redis нужен для очереди и rate limiting. Для PostgreSQL задайте `GATEWAY_DATABASE_URL`. Это не `DATABASE_URL` и не база знаний. Полная памятка по файлам, запуску и вехам: [docs/GENOMIQ_GATEWAY_GUIDE.md](docs/GENOMIQ_GATEWAY_GUIDE.md).

```
cd gateway
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
pytest
```
