# Модель данных: маршрутизация до моргов и крематориев (Яндекс)

Документ описывает JSON-структуру, которую мы добавляем в `dataset_patch.json` для каждого кладбища при обогащении через Яндекс Маршрутизацию. Данные хранятся **только в patch**, не в WP-контенте.

---

## Корневой ключ в записи patch: `routing`

Для каждой записи в patch (по `id` dataset) может присутствовать объект:

```json
"routing": { ... }
```

Структура ниже.

---

## Структура `routing`

| Поле | Тип | Обязательное | Описание |
|------|-----|--------------|----------|
| `provider` | string | да | Пока всегда `"yandex"` |
| `updatedAt` | string | да | ISO 8601 datetime обновления (UTC) |
| `travelMode` | string | да | Режим: пока только `"driving"` |
| `points` | object | да | Исходные точки (кладбище + цели) |
| `computed` | object | да | Результаты: время/расстояние до каждой цели |
| `text_fragments` | object | нет | Готовые текстовые фрагменты для блоков/FAQ |

---

### `points`

Исходные гео-точки для расчёта маршрутов.

```json
"points": {
  "cemetery": {
    "lat": 55.751244,
    "lon": 37.618423
  },
  "targets": {
    "morgs": [
      {
        "id": "morg-1",
        "name": "Морг ГКБ №1",
        "lat": 55.760,
        "lon": 37.620,
        "address": "Москва, ул. Примерная, 1",
        "phone": "+7 (495) 123-45-67"
      }
    ],
    "crematoria": [
      {
        "id": "crem-1",
        "name": "Крематорий Хованский",
        "lat": 55.740,
        "lon": 37.600,
        "address": "Московская обл., ...",
        "phone": null
      }
    ]
  }
}
```

- `points.cemetery` — координаты кладбища (из merged dataset).
- `points.targets.morgs` / `points.targets.crematoria` — списки целей с `id`, `name`, `lat`, `lon`, опционально `address`, `phone`.

---

### `computed`

Результаты расчёта маршрутов от кладбища до каждой цели.

```json
"computed": {
  "morgs": [
    {
      "target_id": "morg-1",
      "name": "Морг ГКБ №1",
      "distance_km": 12.5,
      "duration_min": 18,
      "route_url": "https://yandex.ru/maps/..."
    }
  ],
  "crematoria": [
    {
      "target_id": "crem-1",
      "name": "Крематорий Хованский",
      "distance_km": 8.2,
      "duration_min": 14,
      "route_url": "https://yandex.ru/maps/..."
    }
  ]
}
```

- `target_id` — связь с элементом из `points.targets.*`.
- `distance_km` — длина маршрута в км.
- `duration_min` — время в минутах.
- `route_url` — опционально, ссылка на Яндекс.Карты.

---

### `text_fragments` (опционально)

Готовые тексты для вывода на странице и в FAQ/Schema.

```json
"text_fragments": {
  "nearby_morgs_text": "От кладбища до морга ГКБ №1 — около 18 мин на машине (12.5 км).",
  "nearby_crematoria_text": "До Хованского крематория — примерно 14 мин (8.2 км)."
}
```

Формируются по шаблону из `computed` (можно генерировать в скрипте или отдельным шагом).

---

## Пример полной записи в patch для одного кладбища

Запись в `docs/_cemeteries_data/decisions/dataset_patch.json` (фрагмент одной записи с `routing`):

```json
{
  "id": 42,
  "name": "Примеровское кладбище",
  "routing": {
    "provider": "yandex",
    "updatedAt": "2026-03-03T12:00:00Z",
    "travelMode": "driving",
    "points": {
      "cemetery": { "lat": 55.751244, "lon": 37.618423 },
      "targets": {
        "morgs": [
          {
            "id": "morg-1",
            "name": "Морг ГКБ №1",
            "lat": 55.760,
            "lon": 37.620,
            "address": "Москва, ул. Примерная, 1",
            "phone": "+7 (495) 123-45-67"
          }
        ],
        "crematoria": [
          {
            "id": "crem-1",
            "name": "Крематорий Хованский",
            "lat": 55.740,
            "lon": 37.600,
            "address": "Московская обл., п. Хованский",
            "phone": null
          }
        ]
      }
    },
    "computed": {
      "morgs": [
        {
          "target_id": "morg-1",
          "name": "Морг ГКБ №1",
          "distance_km": 12.5,
          "duration_min": 18,
          "route_url": "https://yandex.ru/maps/..."
        }
      ],
      "crematoria": [
        {
          "target_id": "crem-1",
          "name": "Крематорий Хованский",
          "distance_km": 8.2,
          "duration_min": 14,
          "route_url": "https://yandex.ru/maps/..."
        }
      ]
    },
    "text_fragments": {
      "nearby_morgs_text": "От кладбища до морга ГКБ №1 — около 18 мин на машине (12.5 км).",
      "nearby_crematoria_text": "До Хованского крематория — примерно 14 мин (8.2 км)."
    }
  }
}
```

Для записей только с переопределениями (без полного объекта кладбища из base) в patch может быть только `id` + `routing`; при мерже с `merge_dataset_with_patch.py` поле `routing` попадёт в merged.

---

## Источники целей (morgs / crematoria)

- Список моргов и крематориев с координатами хранится отдельно (файл или конфиг скрипта).
- Скрипт `enrich_patch_with_routes.py` подставляет эти списки в `points.targets`, затем вызывает API маршрутизации и заполняет `computed` и при необходимости `text_fragments`.

---

## Версионирование

- При изменении структуры увеличивать версию в имени полей или добавить поле `routingVersion` (например `1`).
- `updatedAt` всегда обновляется при пересчёте маршрутов.
