# DONE: готово к открытию индекса (индекс пока закрыт)

## 1) Статус

- "Готово к открытию индекса" = **ДА** (технически).
- "Индекс открыт" = **НЕТ** (`robots.txt` с `Disallow: /`).

## 2) Ограничения индексации (важно)

- `robots.txt`: `User-agent: *` + `Disallow: /`.
- WP `blog_public=1`.
- Meta robots по сайту в основном `index/follow`.
- Sitemap отдается.
- Правило: `robots.txt` не трогать до отдельного финального шага.

## 3) Данные и маппинг

- Base dataset: `out/cemeteries_dataset.json` = **361**.
- Patch принят: `docs/_cemeteries_data/decisions/dataset_patch.json` = **29** (`override-akulovskoe` + `28 override-wp-*`).
- Merged dataset: `out/cemeteries_dataset_merged.json` = **390**.
- WP publish `cemeteries`: **373**.
- `cemetery_dataset_id` проставлен safe:
  - wave1: **315**
  - wave2 (missing overrides): **+28** => **343**
  - wave3 (review decisions): **+9** => **352**
  - итого `with_meta` = **352 / 373**
- `skip_list` содержит каталог `11059`/`kladbishhe` и дополнительные wave3 `review_decisions_wave3_skip`.

## 4) Schema

- В `wp-content/themes/themename-child/functions.php` включен JSON-LD `Place` + `additionalType=Cemetery`.
- Обогащение по `cemetery_dataset_id` из merged dataset: `address`/`geo`/`telephone`/`openingHours` (если есть данные).
- RankMath schema не ломается (на проверках типично `ldjson=2`, местами больше из-за доп. блоков).

## 5) Smoke/проверки (подтверждено)

- Schema smoke (read-only): проверено **91 URL** (`70` с meta + `21` без meta).
- `http_200`: **91**, `non_200`: **0**.
- `found=0` при заданном `cemetery_dataset_id`: **0**.
- Среди `found=1`: `address=65`, `geo=65`, `telephone=63`.
- `schema-cemetery.log` `dataset_id_not_found`: **0**.
- Отчеты:
  - `docs/_cemeteries_data/reports/schema_smoke_2026-03-03.csv`
  - `docs/_cemeteries_data/reports/schema_smoke_2026-03-03.json`
  - `docs/_cemeteries_data/reports/schema_log_not_found_2026-03-03.txt`

## 6) Безопасность/откат

- Бэкапы и rollback-скрипты присутствуют:
  - wave1 backup: `docs/_cemeteries_data/backups/cemetery_dataset_id_before_apply_2026-03-03.json`
  - wave2 backup: `docs/_cemeteries_data/backups/cemetery_dataset_id_before_wave2_2026-03-03.json`
  - wave3 backup: `docs/_cemeteries_data/backups/cemetery_dataset_id_before_wave3_*`
- Правило: любые записи в БД только через safe apply + backup + verify.

## 7) Что НЕ сделано и следующий этап

Неблокирующие улучшения:

- Осталось **21 publish** без meta (hold/skip/прочие) — разруливать волнами.
- `override-wp` записи в patch часто без `address`/`geo`/`workTime` — можно наполнять.
- Привести дизайн/контент страниц к эталону Акуловского — итеративно и шаблонно.

## 8) Следующий этап: наполнение страниц (roadmap)

- Сформировать список `remaining_without_meta`.
- Закрывать hold волнами (`review -> wave4 apply`).
- Наполнять `dataset_patch` (`address`/`geo`/`workTime`) из контента WP или внешних источников.
- Постепенно приводить страницы к "стич-формату" по эталону, без ручной правки сотен страниц.

## Как понять, что можно открывать индекс

- [ ] Повторный smoke без критичных ошибок (`non_200=0`, `found0_with_meta=0`).
- [ ] Остаток без meta приемлем по бизнес-порогу и зафиксирован.
- [ ] Проверены schema-отчеты и логи (`dataset_id_not_found=0` или контролируемые исключения).
- [ ] Подтверждена готовность контента/шаблонов для индексации.
- [ ] `robots.txt` изменяется отдельным управляемым шагом с пост-проверкой sitemap/meta robots.
