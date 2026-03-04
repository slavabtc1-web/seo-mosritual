# Правила генерации страниц кладбищ — Мосритуал (WordPress)

> **Эталон:** `https://mosritual.net/cemeteries/akulovskoe-kladbishhe/`  
> Все страницы **1 в 1 по структуре и вёрстке**. Меняется только контент (название, адрес, тексты, FAQ).  
> Стек: **Tailwind CSS (CDN)** + кастомные классы темы + vanilla JS инлайн.

---

## 1. ТЕХНИЧЕСКИЙ СТЕК И ПОДКЛЮЧЕНИЕ

Страница использует **Tailwind CSS через CDN** с кастомной конфигурацией и шрифт **Public Sans**.

### Обязательные скрипты в `<head>` (через WordPress wp_enqueue или прямо в шаблоне):

```html
<script src="https://cdn.tailwindcss.com?plugins=forms,container-queries" defer></script>
<script>
tailwind.config = {
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        "primary": "#8F3F3A",
        "background-light": "#F7F6F6",
        "border-gray": "#D9D9D9"
      },
      fontFamily: {
        "display": ["Public Sans", "sans-serif"]
      }
    }
  }
}
</script>
```

### Шрифт (уже в теме, подключён через @font-face):
```css
@font-face {
  font-family: 'Public Sans';
  font-style: normal;
  font-weight: 400 700 900;
  src: url('https://fonts.gstatic.com/s/publicsans/v21/ijwRs572Xtc6ZYQws9YVwnNGfJ4.woff2') format('woff2');
}
```

### CSS-правило для мобильного collapsible (добавить в тему):
```css
@media (max-width: 767px) {
  .cemetery-commerce .commerce-collapsible > .commerce-content { display: none; }
  .cemetery-commerce .commerce-collapsible.is-mobile-open > .commerce-content { display: block; }
}
```

---

## 2. ИСТОЧНИК ДАННЫХ

Каждый пост типа `cemeteries` связан с JSON-датасетом через поле `cemetery_dataset_id`.

| Поле датасета | Куда подставлять |
|---|---|
| `name` | H1, все вхождения `[название]` в заголовках секций |
| `address` | Блок «Официальная информация» → строка Адрес |
| `workTime` | Блок «Официальная информация» → строка Часы работы |
| `metro` + `metroTimes` | Блок «Официальная информация» → строка Метро/остановка |
| `contacts` | Блок «Официальная информация» → строка Телефон (формат `+7 (495) 291-33-51`) |
| `lat`, `lon` | iframe карты, кнопки Яндекс/Google, координаты в текстах |
| `city`, `region` | Контекст для генерации текстов |

**Правило:** если поле пустое — строка не выводится. Пустые ячейки с «—» **запрещены**.

---

## 3. СТРОГИЙ ПОРЯДОК СЕКЦИЙ

Порядок **нельзя менять**. Каждая секция — отдельный HTML-блок.

| № | Секция | Источник | Условие показа |
|---|---|---|---|
| 1 | H1 — название | Dataset: `name` | Всегда |
| 2 | Официальная информация + фото (2 колонки) | Dataset | Всегда |
| 3 | Как добраться | Генерируется | Всегда (placeholder если нет адреса) |
| 4 | Схема проезда (iframe + кнопки) | Dataset: `lat`/`lon` | Только если есть координаты |
| 5 | Полезные особенности | Генерируется | Всегда, `id="cemetery-unique-facts"` |
| 6 | Купить место (collapsible) | Из ACF-блока лотов | Только если лотов > 0 |
| 7 | Объекты поблизости (3 колонки) | Dataset / генерируется | По наличию данных |
| 8 | Описание + Услуги + Оформление + Тарифы + Доехать + Доступные услуги | Генерируется | Всегда |
| 9 | Пакеты услуг Мосритуал (sidebar) | **Фиксированный блок** | Всегда |
| 10 | Ритуальные услуги (CTA-сетка) | Фиксированные ссылки | Всегда |
| 11 | Наши товары (шорткод/плагин) | Системный вывод | Всегда |
| 12 | Частые вопросы (FAQ) | Генерируется | Всегда, `id="cemetery-faq"` |

**Якоря — обязательны на каждой странице:**
- `id="cemetery-unique-facts"` — на заголовке секции 5
- `id="cemetery-commerce"` — на обёртке блока с лотами/пакетами/услугами/товарами
- `id="cemetery-faq"` — на обёртке FAQ

---

## 4. HTML-ШАБЛОН СТРАНИЦЫ (полная структура)

### Обёртка страницы

```html
<!-- Хлебные крошки — выводятся ДО основного блока через плагин Breadcrumb NavXT -->
<div class="breadcrumbs">...</div>

<!-- H1 выводится через стандартный WordPress title-page блок темы -->
<div class="title-page"><h1>{{name}}</h1></div>

<!-- Основной контент страницы -->
<div class="flex-1 max-w-7xl mx-auto w-full px-4 md:px-6 py-2 lg:py-4 font-display">

  <!-- Дублирующий H2 (визуальный заголовок внутри контента) -->
  <h2 class="text-2xl md:text-4xl font-black text-slate-900 mb-8 tracking-tight">{{name}}</h2>

  <!-- СЕКЦИЯ 1+2: Официальная информация + фото -->
  <div id="cemetery-main-info">
    ...
  </div>

  <!-- СЕКЦИЯ id="cemetery-commerce": Лоты + Поблизости + Описание + Пакеты + Услуги + Товары -->
  <div id="cemetery-commerce" class="cemetery-commerce">
    ...
  </div>

  <!-- СЕКЦИЯ FAQ -->
  <div id="cemetery-faq" class="mb-16">
    ...
  </div>

</div>
```

> **Важно:** `<h1>` выводится **один раз** через `.title-page` ДО основного `div`. Внутри контента используется `<h2>` с тем же текстом — это визуальный заголовок блока, не дублирует H1 семантически только если тему это поддерживает. Проверить через DevTools.

---

## 5. СЕКЦИЯ 2 — ОФИЦИАЛЬНАЯ ИНФОРМАЦИЯ + ФОТО

Двухколоночная сетка: слева карточка с данными, справа слайдер фото.

```html
<div id="cemetery-main-info">
  <div class="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-12">

    <!-- ЛЕВАЯ КОЛОНКА: Карточка данных -->
    <div class="bg-white p-6 md:p-8 rounded-xl border border-border-gray shadow-sm flex flex-col justify-between">
      <div>
        <div class="flex items-center gap-2 text-primary font-bold mb-4">
          <span aria-hidden="true">●</span>
          <span>Официальная информация</span>
        </div>
        <ul class="space-y-4">

          <!-- Адрес — только если поле address не пустое -->
          <li class="flex gap-4">
            <span class="text-slate-400" aria-hidden="true">📍</span>
            <div>
              <p class="text-sm text-slate-500">Адрес</p>
              <p class="font-medium">{{address}}</p>
            </div>
          </li>

          <!-- Часы работы — только если поле workTime не пустое -->
          <li class="flex gap-4">
            <span class="text-slate-400" aria-hidden="true">🕘</span>
            <div>
              <p class="text-sm text-slate-500">Часы работы</p>
              <p class="font-medium">{{workTime}}</p>
            </div>
          </li>

          <!-- Метро — только если поле metro не пустое -->
          <li class="flex gap-4">
            <span class="text-slate-400" aria-hidden="true">🚇</span>
            <div>
              <p class="text-sm text-slate-500">Метро/остановка</p>
              <p class="font-medium text-sm">{{metro}} — {{metroTimes}}</p>
            </div>
          </li>

          <!-- Телефон — ТОЛЬКО ОДИН РАЗ на странице в этом блоке -->
          <li class="flex gap-4">
            <span class="text-slate-400" aria-hidden="true">📞</span>
            <div>
              <p class="text-sm text-slate-500">Телефон</p>
              <p class="font-medium text-sm">
                <a href="tel:+74952913351">+7 (495) 291-33-51</a>
              </p>
            </div>
          </li>

        </ul>
      </div>
      <!-- Футер карточки: статус + дата обновления -->
      <div class="mt-8 pt-6 border-t border-border-gray flex items-center justify-between text-xs text-slate-400 uppercase tracking-widest">
        <span>Статус: открытое</span>
        <span>Обновлено: {{дата}}</span>
      </div>
    </div>

    <!-- ПРАВАЯ КОЛОНКА: Слайдер фото -->
    <div class="relative group rounded-xl overflow-hidden aspect-video lg:aspect-auto h-full min-h-[300px] border border-border-gray">
      <picture id="hero-slide" class="absolute inset-0 w-full h-full object-cover">
        <source type="image/webp" data-lazy-srcset="{{фото_webp}}"/>
        <img decoding="async" class="absolute inset-0 w-full h-full object-cover"
             src="data:image/svg+xml,..." 
             alt="{{name}}, фото"
             data-lazy-src="{{фото_jpg}}"/>
      </picture>
      <div class="absolute inset-0 bg-gradient-to-t from-black/40 to-transparent"></div>
      <!-- Индикаторы слайдера -->
      <div class="absolute bottom-4 left-1/2 -translate-x-1/2 flex gap-2">
        <div class="w-2 h-2 rounded-full bg-white shadow-sm"></div>
        <div class="w-2 h-2 rounded-full bg-white/50 shadow-sm"></div>
        <div class="w-2 h-2 rounded-full bg-white/50 shadow-sm"></div>
      </div>
    </div>

  </div>
```

**⚠️ Правило телефона:** `+7 (495) 291-33-51` встречается **ровно один раз** в области от H1 до схемы проезда — только в этом блоке. В описательных текстах ниже телефон не дублировать.

---

## 6. СЕКЦИЯ 3 — КАК ДОБРАТЬСЯ

```html
  <div class="mb-16 bg-white p-6 md:p-8 rounded-xl border border-border-gray shadow-sm">
    <h3 class="text-2xl font-black mb-5">Как добраться</h3>
    <div class="space-y-4 text-slate-700">

      <div>
        <h4 class="font-bold">На авто</h4>
        <p>{{генерируется по адресу и координатам}}</p>
      </div>

      <div>
        <h4 class="font-bold">Общественным транспортом</h4>
        <p>{{генерируется: ближайшая остановка + расстояние пешком}}</p>
      </div>

      <div>
        <h4 class="font-bold">Такси</h4>
        <p>{{генерируется: как указать точку назначения}}</p>
      </div>

      <p><strong>Ближайшие ориентиры:</strong> {{генерируется}}</p>
      <p><strong>Где вход:</strong> {{генерируется}}</p>
      <p><strong>Где парковка:</strong> {{генерируется}}</p>
      <p><strong>На что обратить внимание зимой:</strong> {{генерируется}}</p>
      <p><strong>Координаты входа:</strong> {{lat}}, {{lon}}</p>
      <p><strong>Карты:</strong>
        <a href="https://yandex.ru/maps/?ll={{lon}},{{lat}}&z=16&pt={{lon}},{{lat}},pm2rdm"
           target="_blank" rel="nofollow noopener">Яндекс Карты</a>
        и
        <a href="https://www.google.com/maps/dir/?api=1&destination={{lat}},{{lon}}"
           target="_blank" rel="nofollow noopener">Google Maps</a>.
      </p>

    </div>
  </div>
```

**Ограничения генерации:** конкретика по адресу. Нельзя писать «живописный», «богатая история», «известные личности» без фактов. Если нет координат — короткий placeholder 1–2 предложения, не пустой блок.

---

## 7. СЕКЦИЯ 4 — СХЕМА ПРОЕЗДА (только если есть lat/lon)

```html
  <!-- ПОКАЗЫВАТЬ ТОЛЬКО если lat и lon заполнены -->
  <div class="mb-16 bg-white p-6 md:p-8 rounded-xl border border-border-gray shadow-sm">
    <div class="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-4 mb-5">
      <div>
        <h3 class="text-2xl font-black">Схема проезда</h3>
        <p class="text-sm text-slate-600 mt-2">Координаты входа: <strong>{{lat}}, {{lon}}</strong></p>
      </div>
      <!-- Кнопки карт -->
      <div class="flex flex-wrap gap-2">
        <a class="px-4 py-2 bg-primary text-white rounded-lg text-sm font-bold hover:opacity-90 transition-opacity"
           href="https://yandex.ru/maps/?rtext=~{{lat}},{{lon}}&rtt=auto"
           target="_blank" rel="nofollow noopener">Проложить маршрут</a>
        <a class="px-4 py-2 border border-primary text-primary rounded-lg text-sm font-bold hover:bg-primary/5 transition-colors"
           href="https://yandex.ru/maps/?ll={{lon}},{{lat}}&z=16&pt={{lon}},{{lat}},pm2rdm"
           target="_blank" rel="nofollow noopener">Открыть на карте</a>
        <a class="px-4 py-2 border border-slate-300 text-slate-700 rounded-lg text-sm font-bold hover:bg-slate-50 transition-colors"
           href="https://www.google.com/maps/dir/?api=1&destination={{lat}},{{lon}}"
           target="_blank" rel="nofollow noopener">Google Maps</a>
      </div>
    </div>

    <!-- Яндекс iframe карты -->
    <div class="overflow-hidden rounded-xl border border-border-gray">
      <iframe loading="lazy"
        src="about:blank"
        width="100%" height="420" frameborder="0" allowfullscreen="true"
        title="Карта проезда к {{name}}"
        data-rocket-lazyload="fitvidscompatible"
        data-lazy-src="https://yandex.ru/map-widget/v1/?ll={{lon}}%2C{{lat}}&z=16&pt={{lon}},{{lat}},pm2rdm">
      </iframe>
      <noscript>
        <iframe src="https://yandex.ru/map-widget/v1/?ll={{lon}}%2C{{lat}}&z=16&pt={{lon}},{{lat}},pm2rdm"
          width="100%" height="420" frameborder="0" allowfullscreen="true"></iframe>
      </noscript>
    </div>
  </div>
```

**Если координат нет — секцию не выводить вообще** (не оставлять пустой блок).

---

## 8. СЕКЦИЯ 5 — ПОЛЕЗНЫЕ ОСОБЕННОСТИ

```html
  <div class="mb-12 bg-white p-6 md:p-8 rounded-xl border border-border-gray shadow-sm">
    <h3 class="text-2xl font-black mb-4" id="cemetery-unique-facts">
      Полезные особенности {{name}} кладбища
    </h3>
    <ul class="list-disc pl-5 space-y-2 text-slate-700">
      <!-- 4–6 пунктов, генерируются по конкретике кладбища -->
      <li>Координаты входа: {{lat}}, {{lon}}. Для такси удобнее указывать входную группу.</li>
      <li>Ближайшая остановка: «{{metro}}», от неё около {{metroTimes}} пешком.</li>
      <li>Сезонный режим: {{workTime_лето}} и {{workTime_зима}}.</li>
      <li>Парковка находится рядом с входной зоной; в памятные даты приезжайте заранее.</li>
      <li>Перед визитом подготовьте паспорт и документы-основания.</li>
    </ul>
    <p class="text-sm text-slate-600 mt-4">
      Информацию по режиму и регламенту работ рекомендуем уточнять перед выездом по телефону и у администрации на месте.
    </p>
  </div>
</div><!-- конец #cemetery-main-info -->
```

---

## 9. СЕКЦИЯ 6 — КУПИТЬ МЕСТО (collapsible, только если есть лоты)

```html
<div id="cemetery-commerce" class="cemetery-commerce">

  <!-- БЛОК ЛОТОВ: скрыт по умолчанию, JS раскрывает если лотов > 0 -->
  <div id="lots-sale-block" class="mb-12 hidden">
    <details class="group bg-primary/5 rounded-xl border border-primary/20 overflow-hidden">
      <summary class="flex items-center justify-between p-6 cursor-pointer hover:bg-primary/10 transition-colors">
        <div class="flex items-center gap-4">
          <span class="text-primary text-3xl" aria-hidden="true">🛒</span>
          <div>
            <h3 class="font-bold text-lg text-primary">
              Купить место (доступно <span id="lots-sale-count">0</span>)
            </h3>
            <p class="text-sm text-slate-600">Официальные лоты через Департамент торговли и услуг</p>
          </div>
        </div>
        <span class="group-open:rotate-180 transition-transform" aria-hidden="true">▾</span>
      </summary>
      <div class="p-6 pt-0 border-t border-primary/10" id="lots-sale-body">
        <!-- JS заполняет карточки лотов из ACF-блока -->
      </div>
    </details>
  </div>
```

---

## 10. СЕКЦИЯ 7 — ОБЪЕКТЫ ПОБЛИЗОСТИ

```html
  <div class="mb-16">
    <h3 class="text-2xl font-black mb-8">Объекты поблизости</h3>
    <div class="grid grid-cols-1 md:grid-cols-3 gap-8">

      <div class="space-y-3">
        <h4 class="text-sm font-bold text-slate-400 uppercase tracking-widest border-b border-border-gray pb-2">
          Храмы и церкви
        </h4>
        <!-- По одному элементу на каждый объект: -->
        <p class="text-sm">{{название}} — {{расстояние}} км, {{время}} мин на авто</p>
      </div>

      <div class="space-y-3">
        <h4 class="text-sm font-bold text-slate-400 uppercase tracking-widest border-b border-border-gray pb-2">
          Морги
        </h4>
        <p class="text-sm">{{название}} — {{расстояние}} км, {{время}} мин на авто</p>
      </div>

      <div class="space-y-3">
        <h4 class="text-sm font-bold text-slate-400 uppercase tracking-widest border-b border-border-gray pb-2">
          Крематории
        </h4>
        <p class="text-sm">{{название}} — {{расстояние}} км, {{время}} мин на авто</p>
      </div>

    </div>
  </div>
```

**Если данных нет — секцию не выводить.** Не выводить колонку с пустым содержимым.

---

## 11. СЕКЦИЯ 8 — ОСНОВНЫЕ ТЕКСТЫ + ПАКЕТЫ (layout 2/3 + 1/3)

```html
  <div class="mb-16 grid grid-cols-1 lg:grid-cols-3 gap-12">

    <!-- ЛЕВАЯ ЧАСТЬ 2/3: основные тексты -->
    <div class="lg:col-span-2 space-y-6 text-slate-700 leading-relaxed">

      <h3 class="text-2xl font-black text-slate-900">Описание кладбища {{name}}</h3>
      <p>{{1–3 абзаца, конкретика: расположение, вход, особенности. БЕЗ шаблонных фраз.}}</p>

      <h3 class="text-2xl font-black text-slate-900">Услуги и виды захоронений</h3>
      <p>{{родственные захоронения, урны, уборка, памятники. По регламенту.}}</p>

      <h3 class="text-2xl font-black text-slate-900">
        Как оформить захоронение на кладбище {{name}}
      </h3>
      <ol class="list-decimal pl-6 space-y-2">
        <li>{{шаг 1}}</li>
        <li>{{шаг 2}}</li>
        <li>{{шаг 3}}</li>
        <li>{{шаг 4}}</li>
      </ol>

      <h3 class="text-2xl font-black text-slate-900">Тарифы на услуги кладбища {{name}}</h3>
      <p>{{общее описание без конкретных выдуманных цифр. Смета по запросу.}}</p>

      <h3 class="text-2xl font-black text-slate-900">
        Как добраться до {{name}} кладбища
      </h3>
      <p>{{краткое резюме: ориентиры, координаты, запас времени.}}</p>

      <!-- Блок "Доступные услуги сегодня" -->
      <div class="bg-white p-6 rounded-xl border border-border-gray">
        <h4 class="font-bold mb-4">Доступные услуги сегодня:</h4>
        <ul class="grid grid-cols-1 md:grid-cols-2 gap-y-3 gap-x-6 text-sm">
          <li>Подзахоронение в родственную могилу</li>
          <li>Захоронение урн в колумбарии</li>
          <li>Покос травы и уборка участка</li>
          <li>Установка и реставрация памятников</li>
        </ul>
      </div>

    </div>

    <!-- ПРАВАЯ ЧАСТЬ 1/3: пакеты услуг (ФИКСИРОВАННЫЙ БЛОК) -->
    <div class="lg:col-span-1">
      <div id="cemetery-commerce-packages"
           class="bg-white rounded-xl border border-border-gray divide-y divide-border-gray overflow-hidden commerce-collapsible"
           data-mobile-summary="Показать пакеты">
        <div class="commerce-content">

          <div class="p-6 bg-slate-50">
            <h4 class="font-bold">Пакеты услуг Мосритуал</h4>
            <p class="text-xs text-slate-500 mt-1">Форматы сопровождения</p>
          </div>

          <!-- Каждый пакет — details/summary аккордеон -->
          <details class="group">
            <summary class="p-5 flex justify-between items-center cursor-pointer hover:bg-slate-50">
              <span class="font-medium text-sm">Пакет «Эконом»</span>
              <span>▾</span>
            </summary>
            <div class="p-5 pt-0 text-sm text-slate-600">
              <ul class="list-disc pl-5 space-y-1">
                <li>Выезд ритуального агента.</li>
                <li>Оформление заказа и базовых документов.</li>
                <li>Гроб деревянный, обитый тканью.</li>
                <li>Похоронный комплект (подушка и покрывало).</li>
                <li>Катафальный автобус по часам.</li>
                <li>Доставка ритуальных принадлежностей.</li>
              </ul>
              <div class="mt-4 flex items-center justify-between gap-3 border-t border-border-gray pt-4">
                <span class="font-black text-primary text-base">от 29 500 ₽</span>
                <a href="tel:+74952913351"
                   class="px-4 py-2 bg-primary text-white rounded-lg text-sm font-bold">Заказать</a>
              </div>
            </div>
          </details>

          <!-- Стандарт, Стандарт+, Бизнес, Элит — по той же структуре details/summary -->
          <!-- Цены и состав пакетов НЕ ГЕНЕРИРОВАТЬ — копировать из эталона 1 в 1 -->

        </div>
      </div>
    </div>

  </div>
```

---

## 12. СЕКЦИЯ 10 — РИТУАЛЬНЫЕ УСЛУГИ (CTA-сетка)

```html
  <div id="cemetery-services" class="mb-16 commerce-collapsible"
       data-mobile-summary="Показать услуги">
    <h3 class="text-2xl font-black mb-8">Ритуальные услуги</h3>
    <div class="grid grid-cols-2 lg:grid-cols-4 gap-4 commerce-content">

      <a class="p-6 bg-white border border-border-gray rounded-xl hover:shadow-md transition-shadow group"
         href="https://mosritual.net/services/ritualnyjj-agent/">
        <p class="font-bold text-primary group-hover:underline">Ритуальный агент</p>
      </a>

      <a class="p-6 bg-white border border-border-gray rounded-xl hover:shadow-md transition-shadow group"
         href="https://mosritual.net/services/ritual-transport/">
        <p class="font-bold text-primary group-hover:underline">Ритуальный транспорт</p>
      </a>

      <a class="p-6 bg-white border border-border-gray rounded-xl hover:shadow-md transition-shadow group"
         href="https://mosritual.net/services/ustanovka-pamyatnika/">
        <p class="font-bold text-primary group-hover:underline">Установка памятника</p>
      </a>

      <a class="p-6 bg-white border border-border-gray rounded-xl hover:shadow-md transition-shadow group"
         href="https://mosritual.net/services/socialnye-pokhorony/">
        <p class="font-bold text-primary group-hover:underline">Социальные похороны</p>
      </a>

    </div>
  </div>
```

---

## 13. СЕКЦИЯ 11 — НАШИ ТОВАРЫ (шорткод)

```html
  <div id="cemetery-products" class="mb-16 commerce-collapsible"
       data-mobile-summary="Показать товары">
    <h3 class="text-2xl font-black mb-8">Наши товары</h3>
    <div class="commerce-content">
      <!-- Товары выводятся через плагин seo-random-products или шорткод -->
      <!-- Структура карточки товара: flex горизонтальный скролл, карточки flex:0 0 185px -->
      [seo_random_products] <!-- или PHP-вызов плагина -->
    </div>
  </div>
```

**Карточку товара не генерировать** — выводится системой. Структура карточки из эталона:
- `flex:0 0 185px`, `border:1px solid #d9d9d9`, `border-radius:8px`
- Фото `height:120px`, название, цена «от X руб.», кнопка «Заказать» `background:#b9544e`

---

## 14. СЕКЦИЯ 12 — FAQ (аккордеон)

**Класс секции:** внутри `#cemetery-faq`.  
**Структура:** `<details>` + `<summary>` с вопросом, `<div>` с ответом.

```html
</div><!-- конец #cemetery-commerce -->

<div id="cemetery-faq" class="mb-16">
  <h3 class="text-2xl font-black mb-8">Частые вопросы</h3>
  <div class="bg-white rounded-xl border border-border-gray overflow-hidden">

    <details class="group border-b border-border-gray">
      <summary class="p-6 flex justify-between items-center cursor-pointer">
        <span class="font-bold">Можно ли купить место на {{name}} кладбище?</span>
        <span aria-hidden="true">▾</span>
      </summary>
      <div class="px-6 pb-6 text-slate-600 text-sm">
        {{ответ}}
      </div>
    </details>

    <!-- Ещё 4–7 пар вопрос-ответ по той же структуре -->
    <!-- Последний details БЕЗ класса border-b -->

  </div>
</div>
```

**Темы FAQ для генерации (под конкретное кладбище):**
1. Можно ли купить место
2. Как оформить подзахоронение
3. Есть ли колумбарий
4. Можно ли приехать на личном авто / парковка
5. Какие документы нужны
6. Где точный вход (координаты)
7. Есть ли сезонные ограничения по работам

**Ограничения:** 5–8 вопросов. Конкретика кладбища. Ответы 1–3 предложения.

> **Примечание по CSS-классам FAQ:** в исходном промпте упоминаются классы `.seo-faq-bottom` и `.faq-item` с `<h3>` и `<p>`. В реальном эталоне используется `<details>`/`<summary>` — придерживаться структуры из эталона. Если плагин или тема требует `.seo-faq-bottom` + `.faq-item` — обернуть секцию дополнительно:
> ```html
> <section class="seo-faq-bottom">
>   <div class="faq-item"><h3>Вопрос</h3><p>Ответ</p></div>
> </section>
> ```

---

## 15. INLINE JS (обязателен в конце шаблона)

В конце страницы после всего HTML нужен `<script>` с тремя функциями:

### 1. Обработка лотов (автоматически показывает блок если лоты есть)

```javascript
// Берёт данные из ACF-блока wp-block-acf-block-place-layout-2
var lotsWrap = document.getElementById('lots-sale-block');
var lotsBody = document.getElementById('lots-sale-body');
var lotsCountEl = document.getElementById('lots-sale-count');
if (lotsWrap && lotsBody && lotsCountEl) {
  var srcBlock = document.querySelector('.wp-block-acf-block-place-layout-2');
  var rows = srcBlock ? srcBlock.querySelectorAll('tbody tr') : [];
  var realCount = rows.length;
  if (realCount > 0) {
    lotsCountEl.textContent = String(realCount);
    lotsWrap.classList.remove('hidden');
    var maxItems = Math.min(rows.length, 3);
    for (var r = 0; r < maxItems; r++) {
      var cols = rows[r].querySelectorAll('td');
      var title = cols[0] ? cols[0].textContent.trim() : 'Участок';
      var kind  = cols[1] ? cols[1].textContent.trim() : '';
      var price = cols[2] ? cols[2].textContent.trim() : '';
      lotsBody.insertAdjacentHTML('beforeend',
        '<div class="bg-white p-4 rounded-lg border border-border-gray flex flex-col md:flex-row md:items-center justify-between gap-4 mt-4">' +
        '<div><p class="font-bold">' + title + '</p><p class="text-xs text-slate-500">' + kind + '</p></div>' +
        '<div class="flex items-center gap-6"><span class="text-lg font-black">' + price + '</span></div>' +
        '</div>'
      );
    }
  }
}
```

### 2. Мобильный collapsible для коммерческих блоков

```javascript
var isMobile = window.matchMedia && window.matchMedia('(max-width: 767px)').matches;
if (isMobile) {
  var commerceBlocks = document.querySelectorAll('#cemetery-commerce .commerce-collapsible');
  commerceBlocks.forEach(function(block) {
    var heading = block.querySelector('h3, h4');
    var summaryText = block.getAttribute('data-mobile-summary') ||
      (heading ? ('Показать: ' + heading.textContent.trim()) : 'Показать раздел');
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'w-full text-left px-5 py-3 bg-white border border-border-gray rounded-lg font-semibold text-sm mb-3';
    btn.textContent = summaryText;
    btn.setAttribute('aria-expanded', 'false');
    block.insertBefore(btn, block.firstChild);
    btn.addEventListener('click', function() {
      var isOpen = block.classList.toggle('is-mobile-open');
      btn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    });
  });
}
```

### 3. Автослайдер фото (3 секунды)

```javascript
var heroNode = document.getElementById('hero-slide');
if (heroNode) {
  var img = heroNode.tagName === 'IMG' ? heroNode : heroNode.querySelector('img');
  if (img) {
    var slides = [
      '{{фото_1_url}}',
      '{{фото_2_url}}',
      '{{фото_3_url}}'
    ];
    var i = 0;
    img.src = slides[0];
    setInterval(function() {
      i = (i + 1) % slides.length;
      img.src = slides[i];
      img.setAttribute('data-lazy-src', slides[i]);
    }, 3000);
  }
}
```

**Если фото только одно** — массив slides из одного элемента, setInterval всё равно оставить (не сломает).

---

## 16. ПРАВИЛА ГЕНЕРАЦИИ КОНТЕНТА

### Что генерировать (AI-агент пишет):
- Секция «Как добраться» — по адресу, координатам, metro
- Секция «Полезные особенности» — 4–6 пунктов
- Секция «Описание кладбища» — 1–3 абзаца
- Секция «Услуги и виды захоронений» — 1 абзац
- Секция «Как оформить захоронение» — нумерованный список 3–5 шагов
- Секция «Тарифы» — 1 абзац БЕЗ выдуманных цифр
- Секция «Как добраться» (резюме) — 2–3 предложения
- FAQ — 5–8 вопросов-ответов

### Что НЕ генерировать (копировать из эталона):
- Пакеты услуг (состав, цены) — 1 в 1 из эталона
- Ссылки в блоке «Ритуальные услуги» — 1 в 1
- Блок товаров — системный вывод
- Структура HTML — 1 в 1

### Запрещённые фразы в текстах:
- «живописная часть города»
- «богатая история»
- «известные личности захоронены здесь»
- «уютный уголок»
- Любые выдуманные цифры в тарифах

### Объём:
- Минимум **~800 слов** по телу страницы
- Плотность ключевых запросов 1–3%

---

## 17. ЧЕКЛИСТ ПЕРЕД ПУБЛИКАЦИЕЙ

```
□ Ровно ОДИН H1 на странице (в .title-page)
□ Телефон +7 (495) 291-33-51 встречается ровно ОДИН РАЗ в зоне от H1 до схемы проезда
□ Присутствует id="cemetery-unique-facts"
□ Присутствует id="cemetery-commerce"
□ Присутствует id="cemetery-faq"
□ Кодировка UTF-8, нет символов Ð Ñ (mojibake)
□ Секция «Схема проезда» НЕ выводится если lat/lon пустые
□ Блок «Купить место» НЕ выводится если лотов = 0
□ Блок «Объекты поблизости» НЕ выводится если данных нет
□ Пустые строки в «Официальная информация» НЕ выводятся
□ Порядок в коммерческой части: 1) Услуги CTA → 2) Товары → 3) FAQ
□ Тексты пакетов услуг скопированы из эталона БЕЗ изменений
□ Inline JS присутствует (лоты + mobile collapsible + слайдер)
□ Tailwind CDN подключён с кастомным конфигом (цвета primary, border-gray)
□ Объём текста не менее ~800 слов
□ FAQ содержит 5–8 вопросов под конкретное кладбище
```

---

## 18. ПЕРЕМЕННЫЕ ДЛЯ ПОДСТАНОВКИ (сводка)

| Переменная | Откуда |
|---|---|
| `{{name}}` | dataset.name |
| `{{address}}` | dataset.address |
| `{{workTime}}` | dataset.workTime |
| `{{metro}}` | dataset.metro |
| `{{metroTimes}}` | dataset.metroTimes |
| `{{contacts}}` | dataset.contacts |
| `{{lat}}` | dataset.lat |
| `{{lon}}` | dataset.lon |
| `{{фото_1_url}}` | медиатека WP (основное фото поста) |
| `{{фото_2_url}}` | медиатека WP (второе фото, если есть) |
| `{{фото_3_url}}` | медиатека WP (третье фото, если есть) |
| `{{дата}}` | дата последнего обновления поста WP |
