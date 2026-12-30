# Annotation Engine · исследовательская аннотация

`annotation.service` принимает запрос и управляет попытками. `annotation.engine` заново проверяет NormalizationOutcome на зарегистрированной последовательности через GN-edit/1, вызывает провайдера и сохраняет результат. `annotation.vep` сопоставляет точный аллель и разбирает JSON обоих провайдеров. `annotation.local` отвечает за процесс и проверку кэша. Gateway и CLI вызывают этот же код.

## Установка и БД

В активном окружении проекта из корня установите зависимости корня и gateway. В PowerShell задайте `$env:PYTHONPATH="$PWD/src"`. В `WES_WGS_DATABASE_URL` укажите отдельную БД WES/WGS. Подключение к основной KB в качестве запасного не используется. Применяйте миграции доверенной ролью после проверки адреса и резервной копии.

```powershell
python -c "import psycopg, dbconfig; from wes_wgs_schema.migrate import upgrade; dbconfig.validate_database_configuration(); url=dbconfig.wes_wgs_database_url(); c=psycopg.connect(url or exit('WES_WGS_DATABASE_URL required')); print(upgrade(c)); c.close()"
```

Версия 0009 хранит неизменяемые артефакты, запуски, события, утверждения и представление annotation_transcript. 0010 добавляет annotation_request, annotation_request_event, индексы и представление annotation_evidence. Старые запуски читаются через get. Состав манифеста зависит от версии. Для возврата приложения к 0009 остановите обработчики и верните прежний код без удаления новых таблиц. Для физического отката используйте проверенное восстановление копии в отдельной БД. Мигратор проверяет контрольные суммы применённых версий.

Нужна доверенная роль с чтением реестра, SELECT и INSERT в semantic_edit_v1, edit_context_v1 и таблицах annotation_*. Миграция не расширяет привилегии runtime. Не предоставляйте конечным пользователям доступ к роли загрузки. Утверждения и локальные артефакты могут содержать сторонние данные.

## Выбор провайдера

Вход `outcome.json` — результат `NormalizationOutcome.to_json()`. Нужны зарегистрированные FASTA и FAI. В примерах замените пути и ID индекса на значения вашего релиза.

```powershell
$env:GENOMIQ_FASTA="D:\reference\GRCh38.fa"
$env:GENOMIQ_FAI="D:\reference\GRCh38.fa.fai"
$env:GENOMIQ_INDEX_ID="fai"
$env:GENOMIQ_VEP="D:\tools\vep.exe"
$env:GENOMIQ_VEP_CACHE="D:\reference\vep"
python -m annotation capabilities local
python -m annotation check local
python -m annotation run outcome.json --provider local --key local-example
python -m annotation check remote
python -m annotation run outcome.json --provider remote --send-to-ensembl --key remote-example
```

По умолчанию выбран local. Старый флаг --send-to-ensembl без --provider выбирает remote. Сочетание local с отправкой отвергается. Режима auto нет. Сбой локальной установки не приводит к передаче координат. Команда check remote запрашивает только версии. Выполнение remote отправляет координаты и ALT в Ensembl. Требуется разрешение на передачу. Параметры --fasta, --fai и --index-id имеют приоритет над окружением.

**Локально.** Установите [Ensembl VEP](https://www.ensembl.org/info/docs/tools/vep/script/vep_download.html) с зависимостями и стандартным кэшем homo_sapiens GRCh38 для той же основной версии. Укажите исполняемый файл или разместите vep в PATH. На Linux это может быть исполняемый Perl-скрипт. На Windows нужен непосредственно запускаемый файл, без cmd/bat. В режиме WSL запускайте проект в той же среде с соответствующими путями. Автоматической установки нет.

Ожидается каталог `<cache>/homo_sapiens/<release>_GRCh38/`. Проверьте info.txt с табуляцией, полями species, assembly и cache_version или version. Версия извлекается из вывода vep --help и сверяется с метаданными. Если файл не содержит версии, оператор после независимой проверки релиза создаёт рядом genomiq-cache.json с полями release и info_sha256 (строка SHA-256 исходных байтов info.txt). Само имя каталога не подтверждает релиз. Доверие в этом случае основано на проверке оператора.

check local проверяет метаданные и наличие файлов. При выполнении дополнительно сверяются SHA-256 FASTA и соседнего .fai с реестром, наличие gzip-фрагментов `<chrom>/<start>-<end>.gz` для позиции. Сохраняются хеши этих фрагментов, но нет проверки всего дистрибутива кэша. Процесс получает одну строку формата ensembl через stdin с флагами --offline --cache --json --mane --symbol. Тайм-аут по умолчанию 120 секунд. JSON из stdout хранится как исходные байты, аргументы, stderr, код и длительность доступны в execution. Используйте доверенный исполняемый файл, кэш и окружение. --offline не заменяет системную изоляцию сети.

**REST.** Адаптер проверяет info/data и info/software до и после запроса GRCh38, использует mane=1 и не следует перенаправлениям. До трёх попыток на запрос при сетевом сбое, 429 или временной ошибке сервера, с ограниченным ожиданием Retry-After. При смене или невозможности повторного подтверждения версии исходный ответ сохраняется с UNKNOWN и статусом BLOCKED. Точный серверный кэш неизвестен.

## Объекты, значения и ограничения

Поддерживаются только подтверждённые GN-edit/1 для ядерных хромосом GRCh38 человека, SNV и чистых вставок/удалений 1–50 оснований. Сборка, хромосома, координаты, направление и аллели должны совпасть. Внешние ID остаются ссылками. Типы MNV, complex, SV, CNV, repeat, haplotype, gene, region, transcript, protein дают UNSUPPORTED при отдельном запросе типа без применимой нормализованной модели. Для новых форм нужны проверенная идентичность и провайдер. Модель VCF и нормализация не менялись.

Категории в annotation.domain охватывают гены, транскрипты, функциональные последствия и термины SO, белковые изменения, частоты, утверждения источников, знания о генах, геномный контекст, прогнозы, исследовательские ссылки и метаданные. capabilities показывает доступное подмножество. Значения имеют происхождение observed, computed, source_assertion или зарезервированное curated. ZERO сохраняет измеренный 0. UNKNOWN, NOT_REPORTED, NOT_FOUND, NOT_APPLICABLE, NOT_ASSESSED, AMBIGUOUS, CONFLICTING, UNSUPPORTED и ERROR имеют разный смысл. Не все состояния выдаются нынешними источниками. Противоречащие флаги somatic одного ID доступны раздельно. Пустой массив транскриптов отличается от отсутствующего поля. При неполных записях сохраняются пригодные результаты и индексы неполных. Клинических выводов нет.

Учитываются только частоты точной ALT для afr, amr, eas, eur и sas. В GeneDB хранится выборочная проекция. ClinVar staging не подтверждает историю выпусков и всех submitter. Для CPIC нет проверенной связи каждого руководства с конкретным edit. Эти хранилища не служат адаптерами вариантных утверждений. Ссылки ClinVar из VEP остаются внешними ссылками. Условия использования сохраняются в rights каждого артефакта. UNKNOWN или REVIEW_REQUIRED не разрешают публикацию. Внешнего маршрута выдачи сырого ответа нет. Не пересылайте файлы или вывод raw без отдельного подтверждения прав.

## Запросы, история и воспроизведение

```powershell
python -m annotation status $requestId
python -m annotation retry $requestId
python -m annotation get $runId
python -m annotation coverage $runId
python -m annotation history $semanticKey
python -m annotation raw $runId
python -m annotation replay $runId
python -m annotation reprocess $runId
python -m annotation compare $runId $otherRunId
```

В Python используйте service.submit(conn, outcome=outcome, provider="local", key="example"), service.execute(conn, request_id), service.status, service.compare. Для исполнителя нужно отдельное соединение psycopg с autocommit=True без открытой транзакции. engine.query(conn, run_id) возвращает результат, манифест, происхождение, утверждения, время получения и права. engine.saved_artifact(conn, run) сверяет идентичность и SHA-256. engine.history(conn, semantic_key) возвращает ID запусков. Прямой вызов engine.annotate остаётся доступным для синхронного исполнения без очереди.

PENDING соответствует сохранённому запросу, RUNNING — началу попытки. COMPLETED означает разобранные транскрипты. PARTIAL отражает отсутствие или неполноту транскриптов, BLOCKED — отсутствие ресурсов или нарушенную привязку, FAILED — технический сбой, UNSUPPORTED — неподдержанный объект. Необязательные категории перечислены в missing_categories. Ошибки исполнения смотрите в events, output.reason и manifest.execution. Успешное сохранение результата и завершение попытки атомарны.

Отпечаток запроса включает нормализованный вход, версию движка, провайдера, разрешение на отправку и родительский запуск. Изменение тела под тем же ключом вызывает конфликт. Один запрос защищён блокировкой сессии PostgreSQL. После обрыва соединения retry отмечает прерванную попытку и запускает следующую. Успешные повторы возвращают исходный запуск. Автоматического фонового сканирования зависших запросов нет. Для нового обращения к обновлённому источнику или после изменения локальной конфигурации используйте новый --key.

replay читает готовый результат. reprocess повторно обрабатывает сохранённые байты без сети с текущим парсером и проверенным референсом, фиксируя parent_run. Для исторического исполнения нужен соответствующий код. compare сопоставляет идентичность, манифесты и выходы. Различный порядок полей в сетевом JSON может изменить хеш исходного артефакта. raw возвращает локальное base64-представление с правами.

## Gateway

В доверенной среде задайте GENOMIQ_ANNOTATION_TOKEN и перечисленные выше пути на сервере. Без токена маршруты отключены. Запускайте Gateway как описано в README. Передавайте Authorization: Bearer с секретом оператора по защищённому соединению. Это общий операторский доступ без изоляции арендаторов. Не публикуйте его как общедоступный API.

- POST /v1/annotations/requests принимает JSON с полем normalized (объект из outcome.json), provider и send_to_ensembl. Для неподдержанного объекта допустимо `{"object_type":"CNV"}`. Заголовок Idempotency-Key необязателен. Ответ 202 содержит request_id. Пути клиента не принимаются.
- GET /v1/annotations/requests/{request_id} возвращает состояние, историю попыток и run_id при наличии.
- POST /v1/annotations/requests/{request_id}/retry запускает обработку незавершённых запросов и повтор FAILED или BLOCKED.
- GET /v1/annotations/runs/{run_id} показывает результат без локальных аргументов процесса. GET /v1/annotations/capabilities/{provider} описывает возможности.

Используются FastAPI BackgroundTasks и отдельное соединение на обработчик. После перезапуска процесса нужно повторно отправить запрос или вызвать retry. Недоступная БД даёт ошибку сервиса. Валидация отклоняет неверные данные до постановки в очередь.

Из корня запустите `python -m unittest discover -s tests -v`, в gateway — `python -m pytest -q`. Контролируемый дочерний процесс проверяет интерфейс локального VEP и передачу результата в PostgreSQL. Для подтверждения совместимости с конкретной установкой необходим отдельный запуск с её реальным кэшем.

## Проверка

`python -m unittest tests.test_annotation -v` использует синтетические ответы и отдельную временную БД PostgreSQL 16. Нужен TEST_DATABASE_URL на loopback с нестандартным портом и правом CREATE DATABASE. Сетевой пример запускается отдельно.

```powershell
python scripts/annotation_example.py "$env:TEMP/genomiq-ensembl116-22.seq"
```

Пример создаёт и удаляет собственную БД, сверяет хеши, регистрирует референс, нормализует публичный rs4680, вызывает VEP и проверяет повтор и чтение после переподключения. Файл содержит только последовательность ASCII без перевода строки. Получен 30.12.2026 в 15:29 UTC из [Ensembl REST sequence](https://rest.ensembl.org/documentation/info/sequence_region), human, 22:1..50818468:1, блоки по 5 млн оснований, конкатенация seq. SHA-256 `a71d7250ee1bef5c444afa768f5fb4cac8d3c87e0b6ab76644c1a748e8d114b3`. В коде закреплены хеши последовательности и манифеста. Ресурсы и ответы не входят в репозиторий.

[Ensembl VEP region](https://rest.ensembl.org/documentation/info/vep_region_get) с mane=1, [выпуск данных](https://rest.ensembl.org/documentation/info/data) и [версия ПО](https://rest.ensembl.org/documentation/info/software) на проверке 116. Точная версия кеша и независимые версии вложенных источников не установлены. [Условия Ensembl / EMBL-EBI](https://www.ensembl.org/info/about/legal/disclaimer.html) отдельно оговаривают ограничения сторонних материалов. Коммерческое использование, перераспространение и требования сторонних правообладателей для совокупного ответа остаются непроверенными.
