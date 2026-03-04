import csv
import json
import pathlib
import re


CSV_PATH = pathlib.Path(r"C:\SEO\out\religion_28022026_churches_moscow_mo_final.csv")
HTML_PATH = pathlib.Path(r"C:\SEO\out\khramy_catalog_mock.html")


def s(value: str) -> str:
    return (value or "").strip()


def to_float(value: str):
    v = s(value).replace(",", ".")
    if not v:
        return None
    try:
        return float(v)
    except ValueError:
        return None


def main() -> None:
    rows = list(csv.DictReader(CSV_PATH.open("r", encoding="utf-8-sig", newline="")))
    items = []
    idx = 1
    for r in rows:
        lat = to_float(r.get("lat", ""))
        lon = to_float(r.get("lon", ""))
        if lat is None or lon is None:
            continue
        items.append(
            {
                "id": idx,
                "name": s(r.get("name", "")),
                "address": s(r.get("address", "")),
                "region": s(r.get("region", "")),
                "metro": s(r.get("transport", "")),
                "contacts": s(r.get("contacts", "")),
                "workTime": s(r.get("work_time", "")),
                "lat": lat,
                "lon": lon,
            }
        )
        idx += 1

    js_array = json.dumps(items, ensure_ascii=False, separators=(",", ":"))
    html = HTML_PATH.read_text(encoding="utf-8")

    pattern = re.compile(r"const temples = \[[\s\S]*?\];\s*\n\s*const metroStations = ", re.M)
    replacement = f"const temples = {js_array};\n\n    const metroStations = "
    new_html = pattern.sub(replacement, html, count=1)
    if new_html == html:
        raise RuntimeError("Failed to locate temples array for replacement")

    HTML_PATH.write_text(new_html, encoding="utf-8")
    print(f"Injected {len(items)} records into {HTML_PATH}")


if __name__ == "__main__":
    main()

