# Аннотация GN-edit/1 через Ensembl VEP

Первая реализация P-TIM-4 использует модель и проверку TIM-58. Для области TIM-59 реализован сетевой VEP region, без локального кеша VEP. Код в `src/annotation` принимает `NormalizationOutcome` с подтверждённым референсом. Он не меняет импорт VCF. Для работы нужны зарегистрированные FASTA/FAI, GRCh38 человека и обычная ядерная хромосома 1–22, X или Y. Поддерживаются SNV и чистые indel длиной до 50 оснований.

## Запуск

В PowerShell из корня проекта с активным окружением установить `$env:PYTHONPATH="$PWD/src"`. Задать отдельный `WES_WGS_DATABASE_URL` и проверить его назначение перед применением миграций. Для подготовленной БД с версией 0009 первый вызов не нужен.

```powershell
python -c "import psycopg, dbconfig; from wes_wgs_schema.migrate import upgrade; dbconfig.validate_database_configuration(); url=dbconfig.wes_wgs_database_url(); assert url; c=psycopg.connect(url); print(upgrade(c)); c.close()"
python -m annotation run outcome.json --fasta ref.fa --fai ref.fa.fai --index-id fai --send-to-ensembl
python -m annotation get $runId
python -m annotation history $semanticKey
python -m annotation replay $runId --fasta ref.fa --fai ref.fa.fai --index-id fai
```

Входной файл создаёт `NormalizationOutcome.to_json()`. В примере `fai` — ID индекса в реестре. Значения run_id и semantic_key возвращает первая команда аннотации. Только run передаёт координаты и ALT внешнему сервису. Не использовать для закрытых данных без разрешения. Исходная аллель и метаданные нормализации остаются в локальной БД. Требуется доверенная роль загрузки с правами чтения реестра, SELECT и INSERT в semantic_edit_v1, edit_context_v1 и таблицах annotation_*. Миграция не расширяет привилегии runtime. Для подключения через ограниченную роль потребуется согласовать доступ к записи.

В Python доступны `annotation.engine.annotate(conn, outcome, reader, online=True)`, `annotate(conn, outcome, reader, local_config=Config(...))`, `query(conn, run_id)`, `history(conn, semantic_key)` и `saved_artifact(conn, run)`. По умолчанию сеть выключена. При передаче artifact вызывающая сторона отвечает за доверие к сохранённому ответу. Предпочтителен autocommit с явной транзакцией внутри annotate. Если транзакция уже открыта, commit остаётся за вызывающим кодом.

## Локальный VEP cache

Локальный режим использует тот же нормализованный GN-edit/1, `vep.project()` и контракт хранения, что и REST. Он запускает Ensembl VEP как отдельный процесс с `--cache --offline`, `--format region` и JSONL-выводом. Вызов не отправляет координаты на Ensembl REST. Требуется установленный VEP и каталог кеша с точной структурой:

```text
<cache-dir>/
  homo_sapiens/
    <release>_GRCh38/
```

Версия ПО VEP должна иметь тот же major release, что и cache release. FASTA передаётся тот же, который проверяется по зарегистрированному reference release. Пример:

```powershell
python -m annotation run-local outcome.json --fasta ref.fa --fai ref.fa.fai --index-id fai --vep-executable "C:\\tools\\ensembl-vep\\vep" --cache-dir "D:\\vep-cache" --cache-release 116
```

CLI фиксирует в run manifest режим LOCAL_OFFLINE, software release, cache release, species, assembly, параметры запуска и digest последовательности референсного контига. Исходные stdout-байты VEP сохраняются как artifact без JSON-пересериализации. Смена cache release или software release создаёт отдельный provenance и отдельный run. Если кеш отсутствует, несовместим с ПО или VEP завершается с ошибкой/timeout, запуск не принимает частичный stdout как результат.

На этом этапе проверяется наличие каталога cache release и совпадение его номера с major release VEP; полная криптографическая проверка содержимого всех файлов кеша пока не реализована. Поэтому установленный каталог кеша должен быть неизменяемым и управляться как версионированный dependency. Перед production rollout нужно добавить проверяемый cache package manifest/digest.

## Семантика хранения

Миграция `0009_annotation.sql` добавляет к wes_wgs артефакты, запуски, события, утверждения и представление annotation_transcript. Релиз и источник записаны в артефакте. Нормализованные проекции находятся в JSONB результата, пути locator указывают на оригинальный JSON. Транскриптные последствия отделены от наблюдений частоты, синонимов и ссылок на публикации. Противоречащие записи сохраняются отдельно. Источник не служит основанием для диагноза или рекомендации.

События PENDING, RUNNING и конечное состояние фиксируются одной транзакцией после получения ответа. Это журнал синхронного исполнения без очереди и восстановления незавершённых сетевых вызовов. COMPLETED означает полученные транскриптные последствия. PARTIAL означает отсутствие таких последствий в корректном ответе, BLOCKED — невозможность подтвердить привязку или отсутствие источника, FAILED — ошибку запроса или формата, UNSUPPORTED — неподдержанный вход нормализации. Для run/replay только COMPLETED даёт код выхода 0. Для популяций принимаются только явно переданные частоты конкретной ALT для afr, amr, eas, eur и sas. Ноль сохраняется. Отсутствие значения не заменяется нулём. Пустой массив транскриптов и пропущенное поле различаются.

Повтор тех же байтов и входов под той же версией возвращает старый запуск, сохраняя первое время получения. Два сетевых запроса могут различаться порядком полей. Тогда сохраняются разные артефакты и запуски. Replay использует исходные байты, локальный референс и установленный код. Для исторического воспроизведения нужна соответствующая версия кода. Смена алгоритма требует увеличения версии движка или адаптера.

## Проверка

`python -m unittest tests.test_annotation -v` использует синтетические ответы и отдельную временную БД PostgreSQL 16. Нужен TEST_DATABASE_URL на loopback с нестандартным портом и правом CREATE DATABASE. Сетевой пример запускается отдельно.

```powershell
python scripts/annotation_example.py "$env:TEMP/genomiq-ensembl116-22.seq"
```

Пример создаёт и удаляет собственную БД, сверяет хеши, регистрирует референс, нормализует публичный rs4680, вызывает VEP и проверяет повтор и чтение после переподключения. Файл содержит только последовательность ASCII без перевода строки. Получен 30.12.2026 в 15:29 UTC из [Ensembl REST sequence](https://rest.ensembl.org/documentation/info/sequence_region), human, 22:1..50818468:1, блоки по 5 млн оснований, конкатенация seq. SHA-256 `a71d7250ee1bef5c444afa768f5fb4cac8d3c87e0b6ab76644c1a748e8d114b3`. В коде закреплены хеши последовательности и манифеста. Ресурсы и ответы не входят в репозиторий.

[Ensembl VEP region](https://rest.ensembl.org/documentation/info/vep_region_get) с mane=1, [выпуск данных](https://rest.ensembl.org/documentation/info/data) и [версия ПО](https://rest.ensembl.org/documentation/info/software) на проверке 116. Точная версия кеша и независимые версии вложенных источников не установлены. [Условия Ensembl / EMBL-EBI](https://www.ensembl.org/info/about/legal/disclaimer.html) отдельно оговаривают ограничения сторонних материалов. Коммерческое использование, перераспространение и требования сторонних правообладателей для совокупного ответа остаются непроверенными.
