# Sync decisions from server → repo

Источник истины: **сервер**. Локальный репо должен отражать боевое состояние (patch=29, merged=390, with_meta=352/373).

## Шаг 1: На сервере — проверить и выгрузить файлы

Подключись к серверу (SSH) и выполни в **корне проекта** (где лежат `docs/`, `out/`):

```bash
# Проверка фактических counts
jq 'length' docs/_cemeteries_data/decisions/dataset_patch.json
jq '.by_wp_id | length' docs/_cemeteries_data/decisions/exceptions_map.json
jq '.by_wp_slug | length' docs/_cemeteries_data/decisions/exceptions_map.json
wp post list --post_type=cemeteries --post_status=publish --format=count
```

Создай архив с файлами decisions + опционально merged (структура как в репо):

```bash
mkdir -p /tmp/cemeteries_sync/decisions /tmp/cemeteries_sync/out
cp docs/_cemeteries_data/decisions/dataset_patch.json /tmp/cemeteries_sync/decisions/
cp docs/_cemeteries_data/decisions/exceptions_map.json /tmp/cemeteries_sync/decisions/
cp docs/_cemeteries_data/decisions/skip_list.json /tmp/cemeteries_sync/decisions/
cp docs/_cemeteries_data/DONE_READY_FOR_INDEX.md /tmp/cemeteries_sync/
cp docs/_cemeteries_data/CONTEXT.md /tmp/cemeteries_sync/
cp out/cemeteries_dataset_merged.json /tmp/cemeteries_sync/out/
cd /tmp && tar czvf cemeteries_sync.tar.gz cemeteries_sync/
# Дальше скачай cemeteries_sync.tar.gz на локальную машину (scp/sftp).
```

Либо через SFTP: скачай вручную в папку `docs/_cemeteries_data/sync_from_server/` с такой структурой:

- `sync_from_server/decisions/dataset_patch.json`
- `sync_from_server/decisions/exceptions_map.json`
- `sync_from_server/decisions/skip_list.json`
- `sync_from_server/DONE_READY_FOR_INDEX.md`
- `sync_from_server/CONTEXT.md`
- `sync_from_server/out/cemeteries_dataset_merged.json`

## Шаг 2: Локально — распаковать в staging (если был tarball)

Если скачал `cemeteries_sync.tar.gz`:

```bash
cd /path/to/SEO
mkdir -p docs/_cemeteries_data/sync_from_server
tar xzvf /path/to/cemeteries_sync.tar.gz -C docs/_cemeteries_data/sync_from_server --strip-components=1
```

Проверь: в `docs/_cemeteries_data/sync_from_server/` должны быть каталоги `decisions/`, `out/` и файлы `DONE_READY_FOR_INDEX.md`, `CONTEXT.md`.  
(На Windows: распаковать архив вручную в `docs\_cemeteries_data\sync_from_server\` с той же структурой.)

## Шаг 3: Локально — запустить sync (backup + apply)

Из корня репо:

```bash
python docs/_cemeteries_data/sync_decisions_from_server.py
```

Скрипт:

- для каждого существующего локального файла создаёт копию `*.bak_sync_YYYY-MM-DD`;
- копирует из `sync_from_server/` в целевые пути;
- выводит summary и counts (patch length, override-wp-* count, merged length).

## Шаг 4: После sync — enrichment по настоящему patch

Когда `dataset_patch.json` станет 29 записей (в т.ч. 28 override-wp-*):

```bash
python docs/_cemeteries_data/enrich_patch_from_wp_content.py
# просмотр отчёта, затем при необходимости:
python docs/_cemeteries_data/enrich_patch_from_wp_content.py --apply
docs/_cemeteries_data/run_merge_preview.sh
# проверка 5 URL с ?tdebug=1
```

В отчёт скинуть:

- `jq length docs/_cemeteries_data/decisions/dataset_patch.json` (после sync);
- сколько `updated_*` показывает dry-run enrichment.

---

БД не меняется. Меняются только файлы в репо (с бэкапами).
