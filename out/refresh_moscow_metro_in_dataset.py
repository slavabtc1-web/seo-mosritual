#!/usr/bin/env python3
import json
import math
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen


DATASET_PATH = Path(r"c:\SEO\out\cemeteries_dataset.json")
METRO_CATALOG_PATH = Path(r"c:\SEO\out\moscow_metro_catalog.json")
CACHE_PATH = Path(r"c:\SEO\out\metro_station_coords_cache.json")
BACKUP_DIR = Path(r"c:\SEO\out\backup")

PENSNARIK_URL = "https://raw.githubusercontent.com/pensnarik/subway-json/master/moscow.json"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search?format=jsonv2&limit=1&q="

MAX_STATIONS_PER_CEMETERY = 6
MAX_NEARBY_KM = 6.0


def normalize(value: str) -> str:
    return " ".join((value or "").strip().lower().replace("ё", "е").split())


def http_get_json(url: str, timeout: int = 30):
    req = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; metro-refresh/1.0)"})
    with urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "ignore"))


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def load_cache() -> dict:
    if not CACHE_PATH.exists():
        return {}
    try:
        return json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_cache(cache: dict) -> None:
    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")


def fetch_station_coords_from_source() -> dict:
    src = http_get_json(PENSNARIK_URL, timeout=45)
    out = {}
    for row in src:
        name = (row or {}).get("name")
        coords = (row or {}).get("coords") or {}
        lat = coords.get("lat")
        lon = coords.get("lon")
        if not name or lat is None or lon is None:
            continue
        key = normalize(name)
        if key not in out:
            out[key] = {"lat": float(lat), "lon": float(lon), "source": "pensnarik"}
    return out


def geocode_station(name: str):
    q = quote(f"станция метро {name}, Москва")
    url = NOMINATIM_URL + q
    try:
        data = http_get_json(url, timeout=30)
        if not data:
            return None
        first = data[0]
        return {"lat": float(first["lat"]), "lon": float(first["lon"]), "source": "nominatim"}
    except Exception:
        return None


def ensure_station_coords(station_names: list[str]) -> dict:
    coords_map = fetch_station_coords_from_source()
    cache = load_cache()

    for k, v in cache.items():
        if isinstance(v, dict) and "lat" in v and "lon" in v:
            coords_map[k] = {"lat": float(v["lat"]), "lon": float(v["lon"]), "source": v.get("source", "cache")}

    missing = [name for name in station_names if normalize(name) not in coords_map]
    for idx, name in enumerate(missing, start=1):
        rec = geocode_station(name)
        if rec:
            coords_map[normalize(name)] = rec
            cache[normalize(name)] = rec
        # Respect Nominatim usage policy.
        time.sleep(1.1)
        if idx % 10 == 0:
            save_cache(cache)
    save_cache(cache)
    return coords_map


def main() -> None:
    data = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    original_data = json.loads(json.dumps(data, ensure_ascii=False))
    metro_catalog = json.loads(METRO_CATALOG_PATH.read_text(encoding="utf-8"))
    station_names = [x.get("name", "").strip() for x in metro_catalog if x.get("name")]
    station_names = sorted(set(station_names), key=lambda s: normalize(s))
    coords_map = ensure_station_coords(station_names)

    stations = []
    for name in station_names:
        key = normalize(name)
        rec = coords_map.get(key)
        if not rec:
            continue
        stations.append({"name": name, "lat": float(rec["lat"]), "lon": float(rec["lon"])})

    updated = 0
    skipped_no_coords = 0
    total_moscow = 0
    samples = []

    for row in data:
        if (row.get("region") or "").strip() != "Москва":
            continue
        total_moscow += 1
        lat = row.get("lat")
        lon = row.get("lon")
        if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
            skipped_no_coords += 1
            continue

        ranked = sorted(
            stations,
            key=lambda s: haversine_km(float(lat), float(lon), s["lat"], s["lon"]),
        )
        nearest_name = ranked[0]["name"] if ranked else ""
        within = []
        for s in ranked:
            d = haversine_km(float(lat), float(lon), s["lat"], s["lon"])
            if d <= MAX_NEARBY_KM:
                within.append((d, s["name"]))
        within.sort(key=lambda x: x[0])
        selected = [name for _, name in within]
        if nearest_name and nearest_name not in selected:
            selected = [nearest_name] + selected
        if not selected and nearest_name:
            selected = [nearest_name]

        selected = selected[:MAX_STATIONS_PER_CEMETERY]
        new_metro = "; ".join(selected)
        old_metro = (row.get("metro") or "").strip()
        if new_metro and new_metro != old_metro:
            row["metro"] = new_metro
            updated += 1
            if len(samples) < 30:
                samples.append({"name": row.get("name"), "old": old_metro, "new": new_metro})

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"cemeteries_dataset_before_metro_refresh_{ts}.json"
    backup_path.write_text(json.dumps(original_data, ensure_ascii=False, indent=2), encoding="utf-8")
    # Write final dataset for publish.
    DATASET_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    report = {
        "total_moscow_rows": total_moscow,
        "updated_rows": updated,
        "skipped_no_coords": skipped_no_coords,
        "stations_catalog_total": len(station_names),
        "stations_with_coords": len(stations),
        "backup_path": str(backup_path),
        "samples": samples,
    }
    report_path = Path(r"c:\SEO\out\metro_refresh_report_moscow.json")
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
