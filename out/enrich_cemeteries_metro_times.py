#!/usr/bin/env python3
import json
import math
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen

DATASET_PATH = Path(r"c:\SEO\out\cemeteries_dataset.json")
METRO_CATALOG_PATH = Path(r"c:\SEO\out\moscow_metro_catalog.json")
METRO_RAW_COORDS_URL = "https://raw.githubusercontent.com/pensnarik/subway-json/master/moscow.json"
CACHE_PATH = Path(r"c:\SEO\out\metro_station_coords_cache.json")
BACKUP_DIR = Path(r"c:\SEO\out\backup")
REPORT_PATH = Path(r"c:\SEO\out\metro_times_enrich_report.json")

WALK_KMH = 4.5
DRIVE_KMH = 22.0
WALK_PATH_FACTOR = 1.25
DRIVE_PATH_FACTOR = 1.35


def normalize(value: str) -> str:
    return " ".join((value or "").strip().lower().replace("ё", "е").split())


def parse_tokens(transport: str) -> list[str]:
    src = (transport or "").strip()
    if not src:
        return []
    out = []
    for p in src.replace("|", ";").split(";"):
        p = p.strip()
        if not p:
            continue
        if p.endswith(")") and "(" in p:
            p = p.rsplit("(", 1)[0].strip()
        if p:
            out.append(p)
    # dedupe preserving order
    seen = set()
    uniq = []
    for x in out:
        k = normalize(x)
        if not k or k in seen:
            continue
        seen.add(k)
        uniq.append(x)
    return uniq


def http_get_json(url: str, timeout: int = 40):
    req = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; cem-metro-enrich/1.0)"})
    with urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "ignore"))


def load_station_coords() -> dict:
    coords = {}
    raw = http_get_json(METRO_RAW_COORDS_URL, timeout=45)
    for row in raw:
        name = row.get("name")
        rec = row.get("coords") or {}
        lat = rec.get("lat")
        lon = rec.get("lon")
        if not name or lat is None or lon is None:
            continue
        k = normalize(name)
        if k not in coords:
            coords[k] = {"lat": float(lat), "lon": float(lon)}

    if CACHE_PATH.exists():
        try:
            cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
            for k, v in cache.items():
                if k not in coords and isinstance(v, dict) and "lat" in v and "lon" in v:
                    coords[k] = {"lat": float(v["lat"]), "lon": float(v["lon"])}
        except Exception:
            pass
    return coords


def ensure_coords_for_catalog(coords: dict, station_names: list[str]) -> dict:
    # Intentionally do not geocode online here to keep runtime predictable.
    # We only use coordinates from local cache + static metro source.
    if CACHE_PATH.exists():
        try:
            cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
            for name in station_names:
                k = normalize(name)
                if k in coords:
                    continue
                if k in cache and isinstance(cache[k], dict) and "lat" in cache[k] and "lon" in cache[k]:
                    coords[k] = {"lat": float(cache[k]["lat"]), "lon": float(cache[k]["lon"])}
        except Exception:
            pass
    return coords


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def estimate_walk_min(distance_km: float) -> int:
    return max(1, int(round((distance_km / WALK_KMH) * 60.0 * WALK_PATH_FACTOR)))


def estimate_drive_min(distance_km: float) -> int:
    return max(1, int(round((distance_km / DRIVE_KMH) * 60.0 * DRIVE_PATH_FACTOR)))


def main() -> None:
    data = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    backup = json.loads(json.dumps(data, ensure_ascii=False))
    metro_catalog = json.loads(METRO_CATALOG_PATH.read_text(encoding="utf-8"))
    catalog_names = [x.get("name", "").strip() for x in metro_catalog if x.get("name")]
    catalog_set = {normalize(x) for x in catalog_names}

    station_coords = load_station_coords()
    station_coords = ensure_coords_for_catalog(station_coords, catalog_names)

    updated = 0
    total_with_times = 0
    unresolved_tokens = set()

    for item in data:
        lat = item.get("lat")
        lon = item.get("lon")
        if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
            item["metroTimes"] = {}
            continue
        tokens = parse_tokens(item.get("metro", ""))
        stations = []
        for token in tokens:
            nk = normalize(token)
            if nk not in catalog_set:
                continue
            rec = station_coords.get(nk)
            if not rec:
                unresolved_tokens.add(token)
                continue
            stations.append({"name": token, "lat": rec["lat"], "lon": rec["lon"], "key": nk})

        if not stations:
            item["metroTimes"] = {}
            continue

        times = {}
        for st in stations:
            dist_km = haversine_km(float(lat), float(lon), st["lat"], st["lon"])
            times[st["name"]] = {"walkMin": estimate_walk_min(dist_km), "driveMin": estimate_drive_min(dist_km)}
        item["metroTimes"] = times
        total_with_times += len(times)
        updated += 1

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"cemeteries_dataset_before_metro_times_{ts}.json"
    backup_path.write_text(json.dumps(backup, ensure_ascii=False, indent=2), encoding="utf-8")
    DATASET_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    report = {
        "rows_total": len(data),
        "rows_with_times": updated,
        "station_time_entries_total": total_with_times,
        "unresolved_tokens_count": len(unresolved_tokens),
        "unresolved_tokens_sample": sorted(list(unresolved_tokens))[:30],
        "backup_path": str(backup_path),
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
