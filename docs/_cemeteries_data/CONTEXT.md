# CONTEXT PACK: Mosritual / Cemeteries

## 1) TL;DR

- Проект: WordPress-сайт Mosritual, контур страниц `/cemeteries/<slug>/`.
- Цель текущего цикла: подготовить контент/данные/разметку к будущему открытию индекса, **но сейчас индекс не открывать**.
- Главный источник истины по карточкам: `out/cemeteries_dataset.json`.
- Текущий этап: наполнение страниц и закрытие остатка без meta (21), плюс заполнение patch-данных для `override-wp`.
- Технически готово к открытию индекса: см. `docs/_cemeteries_data/DONE_READY_FOR_INDEX.md` (индекс пока закрыт `robots.txt`).
- По верифицированным артефактам: есть dry-run v2, decisions, safe-apply/rollback/merge скрипты.
- Для эталона используется URL: `https://mosritual.net/cemeteries/akulovskoe-kladbishhe/`.
- Schema-only rollout уже внедрён (Place + `additionalType=Cemetery`, минимум `name` и `url`).
- По inventory: у `cemeteries` нет стабильного ACF/meta-набора для `address/geo/phone/hours` (см. артефакты).
- Ключевое ограничение: не менять индексирующие настройки до финального smoke.
- Строгий запрет: не трогать `robots.txt` и не открывать индекс.

## 2) Индексация и ограничения (строго)

- Текущее целевое состояние (контрольное): `robots.txt` содержит `User-agent: *` + `Disallow: /`.
  - Проверить командой: `curl -s https://mosritual.net/robots.txt`
- `blog_public=1`, meta robots в основном `index/follow`, sitemap отдается.
  - Проверить командой: `wp option get blog_public`
  - Проверить командой: `curl -I https://mosritual.net/sitemap_index.xml`
- Индекс **НЕ открывать** до завершения всех этапов из раздела "Текущий этап и план".
- Любые изменения индексации делать только отдельным шагом после финального smoke.

## 3) Архитектура данных (истина)

- Dataset: `out/cemeteries_dataset.json` (референс: 361 записей).
  - Проверить командой: `python3 -c "import json;print(len(json.load(open('out/cemeteries_dataset.json','r',encoding='utf-8'))))"`
- WP publish по `post_type=cemeteries`: референс 373.
  - Разница с dataset (373 vs 361) требует отдельного разбора: лишние/дубли/служебные/отсутствующие в dataset.
- MU-плагин читает dataset из `ABSPATH . 'out/cemeteries_dataset.json'`:
  - Файл: `wp-content/mu-plugins/aaa-cemeteries-catalog-ssr.php`.
- В dataset базово отсутствует надёжный `slug` для прямого 1:1 маппинга.

## 4) Что уже сделано (факты)

- Эталонная страница: `https://mosritual.net/cemeteries/akulovskoe-kladbishhe/`.
- Бэкап эталона в репо: `docs/_cemeteries_data/backups/akulovskoe_2026-03-03/live_akulovskoe.html`.
- Архив `.tar.gz` для этого бэкапа: в текущем репо не найден.
  - Проверить командой: `rg --files docs/_cemeteries_data/backups | rg "akulovskoe_2026-03-03.*\\.tar\\.gz"`
- Schema-only rollout: на `is_singular('cemeteries')` добавлен JSON-LD `Place` с `additionalType` = `https://schema.org/Cemetery` (минимум `name`, `url`).
  - Подтверждается в `live_akulovskoe.html` (есть отдельный `<script type="application/ld+json">` с `@type=Place`).
- Privileged inventory: нет стабильных ACF/meta полей для `address/geo/phone/hours` по `cemeteries`.
  - См.: `docs/_cemeteries_data/fields_inventory_2026-03-02.md`.
- v1 dry-run (референс последнего отчета): `wp_total=373`, `matched_total=331`, `unmatched=42`, `duplicates=24`.
  - Переснять/подтвердить командой: `bash docs/_cemeteries_data/run_map_dry_run.sh`
- v2 dry-run (подтверждено артефактами): `wp_total_publish=373`, `excluded=1` (`catalog`), `used=372`, `matched_disambiguated=12`, `unmatched=29`, `duplicates=14`.
  - Артефакт: `docs/_cemeteries_data/reports/map_dry_run_v2.json`.
- Merge/apply выполнены:
  - `out/cemeteries_dataset_merged.json` = `390`.
  - wave1 apply: `315`.
  - wave2 apply: `+28` -> `343`.
  - wave3 apply: `+9` -> `352`.
  - Итог: `with_meta=352 / 373`.
- Финальный schema smoke (read-only): `91 URL` (`70` с meta + `21` без), `http_200=91`, `non_200=0`, `found0_with_meta=0`.
  - Артефакты: `docs/_cemeteries_data/reports/schema_smoke_2026-03-03.csv`, `docs/_cemeteries_data/reports/schema_smoke_2026-03-03.json`.
- Akulovskoe:
  - substring `"акулов"` в dataset = 0 (отмечено в decision report).
  - В `live_akulovskoe.html` `FAQPage` JSON-LD отсутствует; `ld+json` на странице есть (включая RankMath + кастомный Place).
  - Проверить командой: `rg -n "FAQPage|application/ld\\+json|акулов|akulov" docs/_cemeteries_data/backups/akulovskoe_2026-03-03/live_akulovskoe.html`

## 5) Ключевые файлы и папки (пути)

- Dataset:
  - `out/cemeteries_dataset.json`
- Reports:
  - `docs/_cemeteries_data/reports/map_dry_run_v2.json`
  - `docs/_cemeteries_data/reports/unmatched_v2.csv`
  - `docs/_cemeteries_data/reports/duplicates_v2.csv`
  - `docs/_cemeteries_data/reports/schema_smoke_2026-03-03.csv`
  - `docs/_cemeteries_data/reports/schema_smoke_2026-03-03.json`
  - `docs/_cemeteries_data/reports/schema_log_not_found_2026-03-03.txt`
  - `docs/_cemeteries_data/reports/excluded_v2.csv` (ожидается после запуска v2 dry-run; в текущем списке файлов отсутствует, проверить повторным запуском)
- Decisions:
  - `docs/_cemeteries_data/decisions/exceptions_map.json` (включая wave3 exceptions)
  - `docs/_cemeteries_data/decisions/skip_list.json` (`11059` / `kladbishhe` + wave3 skip)
  - `docs/_cemeteries_data/decisions/dataset_patch.json` (`override-akulovskoe`, note: `needs_geo,needs_address,needs_worktime`)
  - `docs/_cemeteries_data/decisions/review_decisions_template_2026-03-03.csv`
  - `docs/_cemeteries_data/decisions/decision_report.md`
- Status:
  - `docs/_cemeteries_data/DONE_READY_FOR_INDEX.md`
- Скрипты:
  - Папка `docs/_cemeteries_data/scripts` в текущем репо не найдена.
  - Используются run-скрипты в `docs/_cemeteries_data/`:
    - `run_map_dry_run.sh`
    - `run_map_dry_run_v2.sh`
    - `run_merge_preview.sh`
    - `run_apply_safe.sh`
    - `run_rollback_safe.sh`
    - `run_privileged_inventory.sh`
- Theme/MU:
  - Child theme functions (целевой путь): `wp-content/themes/themename-child/functions.php` (в текущем репо не найден, проверить активную тему через WP-CLI)
  - MU plugin: `wp-content/mu-plugins/aaa-cemeteries-catalog-ssr.php`

## 6) Текущий этап и план (конкретно)

### A) Статус готовности к индексу

- Технически: готово к открытию индекса (см. `docs/_cemeteries_data/DONE_READY_FOR_INDEX.md`).
- Организационно: индекс все еще закрыт (`robots.txt` не менять до отдельного финального шага).

### B) Наполнение страниц (новый этап)

- Сформировать `remaining_without_meta` по publish-страницам (`21` без meta на текущий момент).
- Разруливать hold волнами: review -> apply (только подтвержденные соответствия).
- Политика по skip: сохранить publish/draft/redirect отдельным решением, без массовых ручных правок.

### C) Patch enrichment для `override-wp`

- Приоритет: заполнить `address`/`geo`/`workTime` там, где это подтверждается источниками.
- Источники: контент WP и/или внешние справочные данные с последующей проверкой.
- Ограничение: не подставлять неподтвержденные факты.

### D) Итеративный контент/UI этап

- Постепенно приводить страницы к эталону Акуловского шаблонно (блоки/шорткоды), без ручной правки сотен страниц.

## 7) Правила безопасности (обязательно)

- Не менять `robots.txt`, не открывать индекс.
- Не делать массовые ручные правки контента страниц.
- Любая запись в БД только через safe-apply скрипты с backup и rollback.
- Любые неоднозначные матчи решать только через decisions:
  - `exceptions_map.json`
  - `skip_list.json`
  - `dataset_patch.json`
- Любые schema-изменения внедрять добавочным JSON-LD, не ломая RankMath schema.

## 8) Команды / шпаргалка

- Запуск v2 dry-run:
  - `bash docs/_cemeteries_data/run_map_dry_run_v2.sh`
- Просмотр ключевых отчетов:
  - `python3 -m json.tool docs/_cemeteries_data/reports/map_dry_run_v2.json | sed -n '1,120p'`
  - `sed -n '1,40p' docs/_cemeteries_data/reports/unmatched_v2.csv`
  - `sed -n '1,40p' docs/_cemeteries_data/reports/duplicates_v2.csv`
- merge-preview:
  - `bash docs/_cemeteries_data/run_merge_preview.sh`
- safe apply:
  - `bash docs/_cemeteries_data/run_apply_safe.sh`
- rollback:
  - `bash docs/_cemeteries_data/run_rollback_safe.sh <backup_json_path>`
- Проверка `live_akulovskoe.html` на `ld+json` / `FAQPage`:
  - `rg -n "application/ld\\+json|FAQPage" docs/_cemeteries_data/backups/akulovskoe_2026-03-03/live_akulovskoe.html`

## 9) Сводка последних запусков

- `run_map_dry_run.sh` (v1, референс): `wp_total=373`, `matched_total=331`, `unmatched=42`, `duplicates=24`.
- `run_map_dry_run_v2.sh` (по `map_dry_run_v2.json`):
  - `wp_total_publish=373`
  - `excluded=1`
  - `used=372`
  - `matched_disambiguated=12`
  - `unmatched=29`
  - `duplicates=14`
- Decision-pack:
  - `exceptions_map`: `8598` + `akulovskoe-kladbishhe` -> `override-akulovskoe`
  - `skip_list`: `11059` + `kladbishhe` -> `catalog_hub_page`
  - `dataset_patch`: `override-akulovskoe` (`needs_geo,needs_address,needs_worktime`)
- Safe apply waves:
  - wave1: `315`
  - wave2: `+28` -> `343`
  - wave3: `+9` -> `352`
  - итог: `with_meta=352 / 373`
- Schema smoke (`2026-03-03`, read-only):
  - выборка: `91 URL` (`70` с meta + `21` без)
  - `http_200=91`, `non_200=0`
  - `found0_with_meta=0`
  - среди `found=1`: `address=65`, `geo=65`, `telephone=63`
  - `dataset_id_not_found` в логе: `0`

## 10) Артефакты текущего шага

- Основной context pack: `docs/_cemeteries_data/CONTEXT.md`
- Статус готовности: `docs/_cemeteries_data/DONE_READY_FOR_INDEX.md`
- Решения: `docs/_cemeteries_data/decisions/*`
- Пример review-процесса: `docs/_cemeteries_data/decisions/review_decisions_template_2026-03-03.csv`
- Отчеты: `docs/_cemeteries_data/reports/*`
- Smoke-отчеты:
  - `docs/_cemeteries_data/reports/schema_smoke_2026-03-03.csv`
  - `docs/_cemeteries_data/reports/schema_smoke_2026-03-03.json`
  - `docs/_cemeteries_data/reports/schema_log_not_found_2026-03-03.txt`
- Эталонный бэкап HTML: `docs/_cemeteries_data/backups/akulovskoe_2026-03-03/live_akulovskoe.html`

## 11) Как обновлять этот файл

Обновлять после каждого большого шага (dry-run, decisions update, merge-preview, apply, rollback, schema, smoke).

### Чеклист обновления

- [ ] Обновить раздел **Текущий этап и план** (что завершено, что следующий шаг).
- [ ] Обновить раздел **Сводка последних запусков** (новые числа и дата).
- [ ] Обновить раздел **Артефакты текущего шага** (новые файлы/отчеты/бэкапы).
- [ ] Если появились новые исключения/override: обновить ссылки на `exceptions_map/skip_list/dataset_patch`.
- [ ] Если менялись schema-правила: зафиксировать, что RankMath не ломается.
- [ ] Проверить, что в документе нет непроверенных утверждений без пометки "проверить командой ...".
- [ ] Подтвердить, что правило "индекс не открывать" осталось явно зафиксировано.

### Последние изменения

- `2026-03-03`: создан единый CONTEXT pack; зафиксированы текущие dry-run метрики, decisions, ограничения по индексации, безопасный план A->F и команды.
- `2026-03-03`: создан `DONE_READY_FOR_INDEX.md`, подтвержден зеленый schema smoke, зафиксировано `with_meta=352/373`, этап переключен на наполнение страниц.
