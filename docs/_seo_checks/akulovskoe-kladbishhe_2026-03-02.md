# SEO Check — akulovskoe-kladbishhe (2026-03-02)

## 1) Fetch

- URL: https://mosritual.net/cemeteries/akulovskoe-kladbishhe/
- Saved: c:/SEO/docs/_seo_checks/artifacts/akulovskoe.html

## 2) Meta

- title: Акуловское кладбище
- description: Акуловское кладбище: адрес, режим посещения, схема проезда, документы и инфраструктура. На странице собраны справочные данные, блок «Рядом», услуги и FAQ.
- canonical: https://mosritual.net/cemeteries/akulovskoe-kladbishhe/
- robots: follow, index, max-snippet:-1, max-video-preview:-1, max-image-preview:large

## 3) Headings

H1_COUNT: 1
- H1 1: Акуловское кладбище

H2_TOP10:
- H2 1: Акуловское кладбище
- H2 2: Заказать звонок
- H2 3: Оставить отзыв

## 4) Structured data (JSON-LD)

LD_JSON_SCRIPTS: 3
TYPES_FOUND: ['Answer', 'Article', 'BreadcrumbList', 'FAQPage', 'GeoCoordinates', 'ImageObject', 'ListItem', 'OpeningHoursSpecification', 'Organization', 'Person', 'Place', 'PostalAddress', 'Question', 'WebPage', 'WebSite']
HAS_FAQPage: True
HAS_BreadcrumbList: True
HAS_Place_or_Cemetery: True

## 5) Images

IMG_COUNT: 35
ALT_PRESENT: 35
ALT_MISSING: 0
LAZY_LOADING: 0
WEBP_REF: 0

## 6) Links

HREF_TOTAL: 135
INTERNAL_APPROX: 110
BAD_HREFS_COUNT: 0

## 7) Score

**SCORE: 100/100**

### Checklist summary
- PASS: H1 ровно один
- WARN: Title длина неидеальна (19)
- PASS: Description длина OK
- PASS: Canonical OK
- PASS: FAQPage найден
- PASS: BreadcrumbList найден
- PASS: Place/Cemetery найден
- PASS: ALT пропуски <10%
- PASS: Плохих href нет

### Top fixes (если есть WARN/FAIL)
1. Критичных технич. провалов нет; улучшать контентную уникальность и UX/performance.

## 8) Where to fix (candidates)

- Template H1 rendering: `wp-content/themes/themename/page.php`.
- Page-level JSON-LD hook: `wp-content/themes/themename-child/functions.php` (`wp_head`).
- Cemetery gallery render: `wp-content/themes/themename/inc/theme/blocks/block-gallery/render.php`.
- Page content blocks source: `wp_posts.post_content` (ACF blocks `block-gallery`, `block-infov2`, `block-only-map`).

## 9) Reproduction commands

1. `curl -sS -L -H 'Cache-Control: no-cache' -H 'Pragma: no-cache' 'https://mosritual.net/cemeteries/akulovskoe-kladbishhe/' -o docs/_seo_checks/artifacts/akulovskoe.html`
2. Python checks for meta/headings/schema/images/links (as in checklist prompt).
3. Optional browser verification: view-source search `application/ld+json`, check console errors, validate in Rich Results Test.

