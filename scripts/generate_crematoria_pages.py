from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
PAGES_DATA_PATH = ROOT_DIR / "docs" / "seo" / "crematoria" / "crematoria_pages_data.json"
NEARBY_MAP_PATH = ROOT_DIR / "out" / "crematoria_nearby_mapping.json"
MODULES_PATH = ROOT_DIR / "templates" / "crematoria_content_modules.json"
OUTPUT_DIR = ROOT_DIR / "out" / "pass2_crematoria_html"


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise RuntimeError(f"Expected object in {path}")
    return data


def _render_nearby_cards(items: list[dict[str, Any]]) -> str:
    cards: list[str] = []
    for item in items[:3]:
        title = str(item.get("title") or "").strip() or "Объект рядом"
        url = str(item.get("url") or "").strip() or "#"
        minutes = item.get("minutes")
        km = item.get("km")
        timing_bits: list[str] = []
        if isinstance(minutes, (int, float)):
            timing_bits.append(f"~{int(round(float(minutes)))} мин")
        if isinstance(km, (int, float)):
            timing_bits.append(f"{round(float(km), 1)} км")
        timing = ", ".join(timing_bits) if timing_bits else "Маршрут уточняйте перед выездом"
        cards.append(
            '<article style="padding:10px;border:1px solid #ddd;border-radius:8px;background:#fff;">'
            f'<a href="{url}" style="display:block;color:#8f3f3a;font-weight:700;text-decoration:none;">{title}</a>'
            f'<div style="font-size:14px;color:#555;margin-top:4px;">{timing}</div>'
            "</article>"
        )
    return "".join(cards)


def _render_faq_json_ld(faq_items: list[dict[str, str]]) -> str:
    entities = []
    for item in faq_items:
        q = str(item.get("q") or "").strip()
        a = str(item.get("a") or "").strip()
        if not q or not a:
            continue
        entities.append({"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}})
    payload = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": entities}
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def _render_page(slug: str, page: dict[str, Any], nearby: dict[str, Any], modules: dict[str, Any]) -> str:
    address = str(page.get("address") or "").strip()
    worktime = str(page.get("worktime") or "").strip()
    h1 = str(page.get("title_h1") or slug).strip()
    lat = page.get("lat")
    lon = page.get("lon")
    ll = f"{lon}%2C{lat}" if isinstance(lat, (int, float)) and isinstance(lon, (int, float)) else ""
    map_url = f"https://yandex.ru/map-widget/v1/?ll={ll}&z=14&l=map&text={h1}" if ll else "https://yandex.ru/maps/"
    route_url = f"https://yandex.ru/maps/?text={h1}%20{address}".replace(" ", "%20")
    routes = page.get("routes") if isinstance(page.get("routes"), dict) else {}
    timeline = modules.get("timeline_default") if isinstance(modules.get("timeline_default"), list) else []
    checklist = modules.get("documents_checklist_default") if isinstance(modules.get("documents_checklist_default"), list) else []
    comparison = page.get("comparison_items") if isinstance(page.get("comparison_items"), list) else []
    faq = page.get("faq") if isinstance(page.get("faq"), list) else []

    timeline_html = "".join(
        f'<li><strong>{str(item.get("title") or "").strip()}.</strong> {str(item.get("text") or "").strip()}</li>'
        for item in timeline
        if isinstance(item, dict)
    )
    docs_html = "".join(f"<li>{str(item).strip()}</li>" for item in checklist if str(item).strip())
    comparison_html = "".join(f"<li>{str(item).strip()}</li>" for item in comparison if str(item).strip())

    cemeteries = nearby.get("cemeteries") if isinstance(nearby.get("cemeteries"), list) else []
    temples = nearby.get("temples") if isinstance(nearby.get("temples"), list) else []
    morgues = nearby.get("morgues") if isinstance(nearby.get("morgues"), list) else []

    faq_cards = []
    for item in faq:
        if not isinstance(item, dict):
            continue
        q = str(item.get("q") or "").strip()
        a = str(item.get("a") or "").strip()
        if not q or not a:
            continue
        faq_cards.append(
            '<div style="margin:0 0 12px; padding:12px 14px; background:#fff; border:1px solid #dfdfdf; border-radius:8px;">'
            f'<h3 style="margin:0 0 6px; font-size:24px; line-height:1.3; color:#8f3f3a; font-weight:700;">{q}</h3>'
            f'<p style="margin:0; font-size:18px; line-height:1.6; color:#2f2f2f;">{a}</p>'
            "</div>"
        )

    return f"""<!-- wp:html -->
<section class="hero_intro" style="margin:24px 0 10px;">
  <h1>{h1}</h1>
  <p>Актуальная практическая страница по организации кремации: адрес, режим, маршруты, документы, порядок действий и блоки инфраструктуры рядом.</p>
  <p><strong>Адрес:</strong> {address}<br><strong>Режим:</strong> {worktime}</p>
  <p><a href="tel:+74952913351">+7 (495) 291-33-51</a> - круглосуточная консультация.</p>
</section>
<!-- /wp:html -->

<!-- wp:html -->
<section class="map_and_routes" style="margin:16px 0 12px;">
  <h2>Карта и маршруты</h2>
  <div style="border:1px solid #ddd;border-radius:8px;overflow:hidden;background:#fff;">
    <div style="padding:10px 12px;border-bottom:1px solid #eee;"><strong>Адрес на карте:</strong> {address}</div>
    <iframe src="{map_url}" width="100%" height="380" frameborder="0" allowfullscreen="true"></iframe>
  </div>
  <ul>
    <li><strong>Общественный транспорт:</strong> {routes.get("public_transport", "Уточняйте маршрут в день поездки.")}</li>
    <li><strong>На автомобиле:</strong> {routes.get("car", "Проверяйте дорожную ситуацию перед выездом.")}</li>
    <li><strong>Парковка:</strong> {routes.get("parking", "Информацию о парковке уточняйте заранее.")}</li>
  </ul>
  <p><a href="{route_url}" rel="nofollow noopener" target="_blank">Открыть маршрут в Яндекс Картах</a></p>
</section>
<!-- /wp:html -->

<!-- wp:html -->
<section class="timeline" style="margin:16px 0 12px;">
  <h2>Таймлайн организации</h2>
  <ol>{timeline_html}</ol>
</section>
<!-- /wp:html -->

<!-- wp:html -->
<section class="documents_checklist" style="margin:16px 0 12px;">
  <h2>Чек-лист документов</h2>
  <ul>{docs_html}</ul>
</section>
<!-- /wp:html -->

<!-- wp:html -->
<section class="cost_overview" style="margin:16px 0 12px;">
  <h2>Из чего складывается стоимость</h2>
  <p>Итоговая сумма формируется из базовой услуги, времени зала, логистики и дополнительных опций сопровождения.</p>
  <div style="padding:12px;border:1px solid #ddd;border-radius:8px;background:#fff;">
    <p style="margin:0 0 8px;">Перед оформлением запросите детальную смету с разделением на обязательные и дополнительные позиции.</p>
    <ul style="margin:0;padding-left:18px;">
      <li>Базовая услуга кремации и регламентный пакет.</li>
      <li>Время и формат зала прощания.</li>
      <li>Транспорт и логистика участников церемонии.</li>
      <li>Музыкальное, религиозное и организационное сопровождение.</li>
    </ul>
  </div>
</section>
<!-- /wp:html -->

<!-- wp:html -->
<section class="ceremony_steps" style="margin:16px 0 12px;">
  <h2>Как проходит церемония</h2>
  <p><strong>Шаг 1.</strong> Проверка документов и подтверждение времени.</p>
  <p><strong>Шаг 2.</strong> Прибытие и подготовка прощального зала.</p>
  <p><strong>Шаг 3.</strong> Проведение церемонии прощания.</p>
  <p><strong>Шаг 4.</strong> Кремация и оформление даты выдачи урны.</p>
</section>
<!-- /wp:html -->

<!-- wp:html -->
<section class="comparison" style="margin:16px 0 12px;">
  <h2>Сравнение с другими крематориями</h2>
  <p>{modules.get("comparison_intro", "")}</p>
  <ul>{comparison_html}</ul>
</section>
<!-- /wp:html -->

<!-- wp:html -->
<section class="nearby_3x3x3" style="margin:18px 0;padding:18px;border:1px solid #d9d9d9;border-radius:10px;background:#fff;">
  <h2>Рядом с крематорием</h2>
  <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;">
    <div><h3 style="font-size:20px;margin:0 0 8px;">3 ближайших кладбища</h3>{_render_nearby_cards(cemeteries)}</div>
    <div><h3 style="font-size:20px;margin:0 0 8px;">3 ближайших храма</h3>{_render_nearby_cards(temples)}</div>
    <div><h3 style="font-size:20px;margin:0 0 8px;">3 ближайших морга</h3>{_render_nearby_cards(morgues)}</div>
  </div>
</section>
<!-- /wp:html -->

<!-- wp:html -->
<section class="seo-services-links" style="margin:22px 0 10px; padding:20px 22px; background:#ffffff; border:1px solid #d9d9d9; border-radius:8px;">
  <h2>Полезные страницы и услуги</h2>
  <ul>
    <li><a href="https://mosritual.net/poleznaya-informaciya/neobkhodimye-dokumenty-na-pogrebenie/">Документы на погребение</a></li>
    <li><a href="https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/krematorii-moskvy/">Все крематории Москвы</a></li>
    <li><a href="https://mosritual.net/services/ritual-transport/">Ритуальный транспорт</a></li>
    <li><a href="https://mosritual.net/services/religioznoe-soprovozhdenie/">Религиозное сопровождение</a></li>
  </ul>
</section>
<!-- /wp:html -->

<!-- wp:html -->
<section class="seo-faq-bottom" style="margin:34px 0 0; padding:24px 26px; background:#ffffff; border:1px solid #d9d9d9; border-radius:8px;">
  <h2>FAQ</h2>
  {''.join(faq_cards)}
  <script type="application/ld+json">{_render_faq_json_ld([x for x in faq if isinstance(x, dict)])}</script>
</section>
<!-- /wp:html -->
"""


def run(slug: str | None, output_dir: Path) -> list[Path]:
    pages = _load_json(PAGES_DATA_PATH)
    nearby_map = _load_json(NEARBY_MAP_PATH)
    modules = _load_json(MODULES_PATH)
    output_dir.mkdir(parents=True, exist_ok=True)
    slugs = [slug] if slug else sorted(pages.keys())
    written: list[Path] = []
    for current_slug in slugs:
        page = pages.get(current_slug)
        if not isinstance(page, dict):
            raise RuntimeError(f"No page data for slug: {current_slug}")
        nearby = nearby_map.get(current_slug)
        if not isinstance(nearby, dict):
            raise RuntimeError(f"No nearby data for slug: {current_slug}")
        html = _render_page(current_slug, page, nearby, modules)
        target = output_dir / f"{current_slug}.html"
        target.write_text(html.strip() + "\n", encoding="utf-8")
        written.append(target)
    return written


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate crematoria SEO pages from universal template")
    parser.add_argument("--slug", default="", help="Generate only one slug")
    parser.add_argument("--output-dir", default=str(OUTPUT_DIR))
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    result = run(args.slug.strip() or None, Path(args.output_dir))
    for path in result:
        print(f"GENERATED={path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
