import json
import pathlib
import re


HTML_PATH = pathlib.Path(r"C:\SEO\out\khramy_catalog_mock.html")
DATA_PATH = pathlib.Path(r"C:\SEO\out\khramy_dataset.json")


def format_address(item: dict) -> str:
    address = (item.get("address") or "").strip()
    region = (item.get("region") or "").strip()
    if region == "Москва":
        address = re.sub(r"^Москва,\s*Москва,\s*", "Москва, ", address, flags=re.I)
    if region == "Московская область":
        address = re.sub(r"^Московская область,\s*Московская область,\s*", "Московская область, ", address, flags=re.I)
    return re.sub(r"\s{2,}", " ", address).strip()


def build_route(item: dict) -> str:
    lat = item.get("lat")
    lon = item.get("lon")
    if lat is None or lon is None:
        return ""
    return f"https://yandex.ru/maps/?rtext=~{lat},{lon}&rtt=auto&z=16"


def normalize_key(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def build_postal_address(address: str, region: str, city: str) -> dict:
    parts = [p.strip() for p in (address or "").split(",") if p.strip()]
    postal_code = ""
    street_parts = []
    for part in parts:
        m = re.match(r"^(\d{6})(?:\s+|$)(.*)$", part)
        if m and not postal_code:
            postal_code = m.group(1)
            rest = m.group(2).strip()
            if rest:
                street_parts.append(rest)
        else:
            street_parts.append(part)

    # Убираем дубли региона/города в начале streetAddress.
    while street_parts and region and normalize_key(street_parts[0]) == normalize_key(region):
        street_parts.pop(0)
    while street_parts and city and normalize_key(street_parts[0]) == normalize_key(city):
        street_parts.pop(0)
    street_address = ", ".join(street_parts)
    payload = {
        "@type": "PostalAddress",
        "addressCountry": "RU",
    }
    if region:
        payload["addressRegion"] = region
    if city:
        payload["addressLocality"] = city
    if street_address:
        payload["streetAddress"] = street_address
    if postal_code:
        payload["postalCode"] = postal_code
    return payload


def main() -> None:
    html = HTML_PATH.read_text(encoding="utf-8")
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))

    cleaned = []
    for row in data:
        name = str(row.get("name") or "").strip()
        # Отсекаем технический шум из исходника.
        if not name or name.lower() in {"true", "false", "none", "nan"}:
            continue
        if len(name) < 3:
            continue
        cleaned.append(row)

    # Удаляем дубли по name+address, чтобы Top-100 был уникальным.
    unique = []
    seen = set()
    for row in sorted(cleaned, key=lambda x: (x.get("name") or "").lower()):
        name = (row.get("name") or "").strip()
        address = format_address(row)
        key = f"{normalize_key(name)}|{normalize_key(address)}"
        if key in seen:
            continue
        seen.add(key)
        unique.append(row)

    # Берем первые 100 по алфавиту, чтобы выдача была стабильной.
    top = unique[:100]

    items_html = []
    schema_items = []
    for i, item in enumerate(top, start=1):
        name = (item.get("name") or "").strip()
        address = format_address(item)
        region = (item.get("region") or "").strip()
        city = (item.get("city") or "").strip()
        route = build_route(item)
        route_html = f' <a href="{route}" rel="nofollow">Маршрут</a>' if route else ""
        items_html.append(f"<li><strong>{name}</strong> — {address}.{route_html}</li>")

        schema_items.append(
            {
                "@type": "ListItem",
                "position": i,
                "item": {
                    "@type": "Place",
                    "name": name,
                    "address": build_postal_address(address, region, city),
                },
            }
        )

    static_list = '<div class="top-static-list"><ul>\n' + "\n".join(items_html) + "\n</ul></div>"
    html = re.sub(
        r"<!-- STATIC_TOP100_START -->([\s\S]*?)<!-- STATIC_TOP100_END -->",
        f"<!-- STATIC_TOP100_START -->\n      {static_list}\n      <!-- STATIC_TOP100_END -->",
        html,
        count=1,
    )

    schema = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "Топ-100 храмов Москвы и Московской области",
        "numberOfItems": len(top),
        "itemListElement": schema_items,
    }
    html = re.sub(
        r'(<script type="application/ld\+json" id="itemListSchemaStatic">)([\s\S]*?)(</script>)',
        r"\1" + json.dumps(schema, ensure_ascii=False) + r"\3",
        html,
        count=1,
    )

    HTML_PATH.write_text(html, encoding="utf-8")
    print(f"injected top={len(top)}")


if __name__ == "__main__":
    main()

