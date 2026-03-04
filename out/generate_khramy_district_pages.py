from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DATASET_PATH = ROOT / "khramy_dataset.json"
OUT_DIR = ROOT / "district_pages_khramy"

DISTRICTS = [
    {"name": "ЦАО", "slug": "cao", "lat": 55.751244, "lon": 37.618423},
    {"name": "САО", "slug": "sao", "lat": 55.838926, "lon": 37.525502},
    {"name": "ЮАО", "slug": "yuao", "lat": 55.623199, "lon": 37.681331},
    {"name": "ЗАО", "slug": "zao", "lat": 55.724625, "lon": 37.437001},
]


def load_dataset() -> list[dict]:
    raw = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    return [x for x in raw if x.get("lat") is not None and x.get("lon") is not None]


def distance_km(a_lat: float, a_lon: float, b_lat: float, b_lon: float) -> float:
    import math

    to_rad = lambda d: d * math.pi / 180.0
    d_lat = to_rad(b_lat - a_lat)
    d_lon = to_rad(b_lon - a_lon)
    x = (
        math.sin(d_lat / 2) ** 2
        + math.cos(to_rad(a_lat)) * math.cos(to_rad(b_lat)) * math.sin(d_lon / 2) ** 2
    )
    return 6371.0 * (2 * math.atan2(math.sqrt(x), math.sqrt(1 - x)))


def build_page(district: dict, temples: list[dict]) -> str:
    ranked = []
    for item in temples:
        km = distance_km(district["lat"], district["lon"], item["lat"], item["lon"])
        ranked.append((km, item))
    ranked.sort(key=lambda x: x[0])
    nearest = ranked[:30]
    rows = []
    for km, item in nearest:
        route = f"https://yandex.ru/maps/?rtext=~{item['lat']},{item['lon']}&rtt=auto&z=16"
        mt_route = f"https://yandex.ru/maps/?rtext=~{item['lat']},{item['lon']}&rtt=mt&z=16"
        rows.append(
            "<li><strong>{name}</strong> — {addr}. До района: {km:.1f} км. "
            "<a href='{route}' rel='nofollow'>Маршрут</a> | "
            "<a href='{mt_route}' rel='nofollow'>Общественный транспорт</a></li>".format(
                name=item.get("name", "Без названия"),
                addr=item.get("address", "Адрес уточняется"),
                km=km,
                route=route,
                mt_route=mt_route,
            )
        )
    body = "\n".join(rows)
    return f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Храмы рядом с районом {district["name"]} — ближайшие объекты и маршрут</title>
  <meta name="description" content="Подборка храмов рядом с районом {district["name"]}: адреса, расстояние, быстрый маршрут на авто и общественном транспорте.">
</head>
<body>
  <h1>Храмы рядом с районом {district["name"]}</h1>
  <p>Автоматическая локальная подборка для быстрого выбора ближайших объектов.</p>
  <ul>
  {body}
  </ul>
</body>
</html>"""


def main() -> None:
    temples = load_dataset()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for district in DISTRICTS:
        html = build_page(district, temples)
        (OUT_DIR / f"{district['slug']}.html").write_text(html, encoding="utf-8")
    report_path = OUT_DIR / "district_pages_report.csv"
    with report_path.open("w", encoding="utf-8", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=["slug", "name", "output_file"])
        writer.writeheader()
        for district in DISTRICTS:
            writer.writerow(
                {
                    "slug": district["slug"],
                    "name": district["name"],
                    "output_file": str((OUT_DIR / f"{district['slug']}.html").name),
                }
            )
    print(f"Generated district pages: {OUT_DIR}")


if __name__ == "__main__":
    main()
