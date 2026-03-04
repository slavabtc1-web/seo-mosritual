import json
import pathlib
import re


HTML_PATH = pathlib.Path(r"C:\SEO\out\khramy_catalog_mock.html")
DATA_PATH = pathlib.Path(r"C:\SEO\out\khramy_dataset.json")


def format_item(x: dict) -> str:
    name = (x.get("name") or "").strip()
    address = (x.get("address") or "").strip()
    obj_type = (x.get("type") or "Храм").strip()
    region = (x.get("region") or "").strip()
    city = (x.get("city") or "").strip()
    lat = x.get("lat")
    lon = x.get("lon")
    route = ""
    if lat is not None and lon is not None:
        route = f"https://yandex.ru/maps/?rtext=~{lat},{lon}&rtt=auto&z=16"
    meta = ", ".join([v for v in [obj_type, region, city] if v])
    if route:
        return f'<li><strong>{name}</strong> — {address} ({meta}) <a href="{route}" rel="nofollow">Маршрут</a></li>'
    return f"<li><strong>{name}</strong> — {address} ({meta})</li>"


def main() -> None:
    html = HTML_PATH.read_text(encoding="utf-8")
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))

    sample = data[:40]
    items_html = "\n".join(format_item(x) for x in sample)
    block = "<ul>\n" + items_html + "\n</ul>"

    pattern = re.compile(
        r"(<!-- NOSCRIPT_LIST_START -->)([\s\S]*?)(<!-- NOSCRIPT_LIST_END -->)",
        flags=re.M,
    )
    new_html = pattern.sub(r"\1\n" + block + "\n        " + r"\3", html, count=1)
    if new_html == html:
        raise RuntimeError("Noscript markers not found")
    HTML_PATH.write_text(new_html, encoding="utf-8")
    print("noscript list injected:", len(sample))


if __name__ == "__main__":
    main()

