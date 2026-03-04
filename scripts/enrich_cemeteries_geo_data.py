#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
import os
import re
import threading
from difflib import SequenceMatcher
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import quote_plus
from urllib.request import Request, urlopen

import openpyxl


ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT_DIR / "out"
DOCS_DIR = ROOT_DIR / "docs"

DATASET_PATH = OUT_DIR / "cemeteries_dataset.json"
XLSX_PATH = OUT_DIR / "Кладбища МО 01032026.xlsx"
MAP_REPORT_V2_PATH = DOCS_DIR / "_cemeteries_data" / "reports" / "map_dry_run_v2.json"
METRO_CATALOG_PATH = OUT_DIR / "moscow_metro_catalog.json"
TEMPLES_2GIS_PATH = OUT_DIR / "2gis_temples" / "temples_moscow_mo.json"
CREMATORIA_PAGES_DATA_PATH = DOCS_DIR / "seo" / "crematoria" / "crematoria_pages_data.json"
MORGUES_AUDIT_PATH = OUT_DIR / "final_morgi_audit_all.json"

MASTER_WITH_SLUGS_PATH = OUT_DIR / "master_with_slugs.json"
MASTER_ISSUES_PATH = OUT_DIR / "master_with_slugs_issues.json"
NEARBY_PATH = OUT_DIR / "cemeteries_nearby_mapping.json"
TRANSPORT_PATH = OUT_DIR / "cemeteries_transport_mapping.json"
REPORT_PATH = OUT_DIR / "cemeteries_geo_enrich_report.json"
ROUTE_CACHE_PATH = OUT_DIR / "route_cache.json"
MORGUES_CATALOG_CACHE_PATH = OUT_DIR / "morgues_catalog_cache.json"

MORGUES_BASE_URL = "https://mosritual.net"
CREMATORIA_BASE_URL = (
    "https://mosritual.net/poleznaya-informaciya/ritualnaya-infrastruktura/krematorii-moskvy/"
)
CEMETERIES_BASE_URL = "https://mosritual.net/cemeteries/"

UA = "Mozilla/5.0 (compatible; cemeteries-geo-enrich/1.0)"

FALLBACK_DRIVE_KMH = 30.0
FALLBACK_PATH_FACTOR = 1.28
TOP_N = 3
MAX_HTTP_WORKERS = 16
MAX_ROUTE_WORKERS = 20


def normalize_text(value: Any) -> str:
    text = str(value or "").strip().lower().replace("ё", "е")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def slugify_ru(value: str) -> str:
    table = {
        "а": "a",
        "б": "b",
        "в": "v",
        "г": "g",
        "д": "d",
        "е": "e",
        "ё": "e",
        "ж": "zh",
        "з": "z",
        "и": "i",
        "й": "y",
        "к": "k",
        "л": "l",
        "м": "m",
        "н": "n",
        "о": "o",
        "п": "p",
        "р": "r",
        "с": "s",
        "т": "t",
        "у": "u",
        "ф": "f",
        "х": "h",
        "ц": "c",
        "ч": "ch",
        "ш": "sh",
        "щ": "sch",
        "ъ": "",
        "ы": "y",
        "ь": "",
        "э": "e",
        "ю": "yu",
        "я": "ya",
    }
    src = normalize_text(value)
    raw = []
    for ch in src:
        if ch in table:
            raw.append(table[ch])
        elif re.match(r"[a-z0-9]", ch):
            raw.append(ch)
        else:
            raw.append("-")
    out = "".join(raw)
    out = re.sub(r"-{2,}", "-", out).strip("-")
    return out or "cemetery"


def parse_float(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(",", ".")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def http_get(url: str, timeout: int = 25) -> str:
    req = Request(url, headers={"User-Agent": UA})
    with urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "ignore")


def http_get_json(url: str, timeout: int = 25) -> Any:
    return json.loads(http_get(url, timeout=timeout))


def geocode_query(query: str) -> tuple[float, float] | None:
    query = query.strip()
    if not query:
        return None

    yandex_key = os.getenv("YANDEX_GEOCODER_API_KEY", "").strip()
    if yandex_key:
        try:
            url = (
                "https://geocode-maps.yandex.ru/1.x/"
                f"?apikey={quote_plus(yandex_key)}&format=json&geocode={quote_plus(query)}"
            )
            data = http_get_json(url, timeout=20)
            members = (
                data.get("response", {})
                .get("GeoObjectCollection", {})
                .get("featureMember", [])
            )
            if members:
                pos = (
                    members[0]
                    .get("GeoObject", {})
                    .get("Point", {})
                    .get("pos", "")
                )
                parts = pos.split()
                if len(parts) == 2:
                    lon = parse_float(parts[0])
                    lat = parse_float(parts[1])
                    if lat is not None and lon is not None:
                        return (float(lat), float(lon))
        except Exception:
            pass

    # Fallback geocode when Yandex key is unavailable.
    try:
        url = (
            "https://nominatim.openstreetmap.org/search"
            f"?q={quote_plus(query)}&format=json&limit=1"
        )
        data = http_get_json(url, timeout=20)
        if isinstance(data, list) and data:
            lat = parse_float(data[0].get("lat"))
            lon = parse_float(data[0].get("lon"))
            if lat is not None and lon is not None:
                return (float(lat), float(lon))
    except Exception:
        pass
    return None


def estimate_drive(distance_km: float) -> tuple[float, int]:
    km = max(0.1, float(distance_km) * FALLBACK_PATH_FACTOR)
    minutes = max(1, int(round((km / FALLBACK_DRIVE_KMH) * 60.0)))
    return round(km, 1), minutes


@dataclass
class Candidate:
    slug: str
    title: str
    url: str
    lat: float
    lon: float
    thumb: str
    source: str


class RouteProvider:
    def __init__(self, route_cache_path: Path) -> None:
        self.route_cache_path = route_cache_path
        self.yandex_api_key = os.getenv("YANDEX_ROUTING_API_KEY", "").strip()
        self._lock = threading.Lock()
        self.cache: dict[str, dict[str, Any]] = {}
        if self.route_cache_path.exists():
            try:
                self.cache = json.loads(self.route_cache_path.read_text(encoding="utf-8"))
            except Exception:
                self.cache = {}

    def _cache_key(self, origin: tuple[float, float], dest: tuple[float, float]) -> str:
        return f"{origin[0]:.6f},{origin[1]:.6f}->{dest[0]:.6f},{dest[1]:.6f}"

    def _save_cache(self) -> None:
        self.route_cache_path.write_text(
            json.dumps(self.cache, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def _query_yandex(self, origin: tuple[float, float], dest: tuple[float, float]) -> dict[str, Any] | None:
        if not self.yandex_api_key:
            return None
        lat1, lon1 = origin
        lat2, lon2 = dest
        url = (
            "https://api.routing.yandex.net/v2/route"
            f"?apikey={quote_plus(self.yandex_api_key)}"
            f"&waypoints={lon1},{lat1}|{lon2},{lat2}"
            "&mode=driving&results=1"
        )
        try:
            raw = http_get_json(url, timeout=22)
        except Exception:
            return None

        routes = raw.get("routes")
        if not isinstance(routes, list) or not routes:
            return None
        route0 = routes[0]
        legs = route0.get("legs")
        if not isinstance(legs, list) or not legs:
            return None
        summary = legs[0].get("summary") or {}
        distance_m = parse_float(summary.get("length"))
        duration_s = parse_float(summary.get("duration"))
        if distance_m is None or duration_s is None:
            return None
        return {
            "km": round(distance_m / 1000.0, 1),
            "minutes": max(1, int(round(duration_s / 60.0))),
            "source": "yandex-routing-api",
        }

    def measure_drive(self, origin: tuple[float, float], dest: tuple[float, float]) -> dict[str, Any]:
        key = self._cache_key(origin, dest)
        rec = self.cache.get(key)
        if isinstance(rec, dict):
            return rec

        result = self._query_yandex(origin, dest)
        if not result:
            km_geo = haversine_km(origin[0], origin[1], dest[0], dest[1])
            km, minutes = estimate_drive(km_geo)
            result = {"km": km, "minutes": minutes, "source": "fallback-haversine-estimate"}

        with self._lock:
            self.cache[key] = result
        return result

    def flush(self) -> None:
        with self._lock:
            self._save_cache()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_cemeteries() -> list[dict[str, Any]]:
    data = load_json(DATASET_PATH)
    if not isinstance(data, list):
        raise RuntimeError("cemeteries_dataset.json must be list")
    return data


def load_dataset_id_to_slug() -> dict[int, str]:
    report = load_json(MAP_REPORT_V2_PATH)
    out: dict[int, str] = {}
    for row in report.get("matched", []):
        ds = row.get("dataset_id")
        slug = row.get("post_name")
        if isinstance(ds, int) and isinstance(slug, str) and slug:
            out[ds] = slug
    return out


def load_xlsx_name_index() -> dict[str, dict[str, Any]]:
    wb = openpyxl.load_workbook(XLSX_PATH, data_only=True, read_only=True)
    ws = wb[wb.sheetnames[0]]
    header = [str(v).strip() if v is not None else "" for v in next(ws.iter_rows(min_row=1, max_row=1, values_only=True))]
    idx = {name: i for i, name in enumerate(header)}

    out: dict[str, dict[str, Any]] = {}
    for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        name = str(row[idx.get("Название", -1)] or "").strip()
        if not name:
            continue
        key = normalize_text(name)
        row_data = {
            "row_num": row_num,
            "name": name,
            "address": str(row[idx.get("Адрес", -1)] or "").strip(),
            "metro_stop": str(row[idx.get("Метро (Остановка)", -1)] or "").strip(),
            "lat_y": parse_float(row[idx.get("Y", -1)]),
            "lon_x": parse_float(row[idx.get("X", -1)]),
        }
        if key not in out:
            out[key] = row_data
    return out


def merge_master_with_slugs(cemeteries: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    id_slug = load_dataset_id_to_slug()
    xlsx_index = load_xlsx_name_index()
    out_master: list[dict[str, Any]] = []
    issues: list[dict[str, Any]] = []

    used_slugs: set[str] = set()
    for row in cemeteries:
        cid = int(row.get("id"))
        name = str(row.get("name") or "").strip()
        name_key = normalize_text(name)

        slug = id_slug.get(cid, "").strip()
        if not slug:
            slug = slugify_ru(name).replace("_", "-")
        if slug in used_slugs:
            slug = f"{slug}-{cid}"
        used_slugs.add(slug)

        xlsx_data = xlsx_index.get(name_key)
        merged = dict(row)
        merged["slug"] = slug
        if isinstance(xlsx_data, dict):
            merged["xlsx_row_num"] = xlsx_data["row_num"]
            merged["xlsx_metro_stop"] = xlsx_data["metro_stop"]
            if not isinstance(merged.get("lat"), (int, float)) and xlsx_data.get("lat_y") is not None:
                merged["lat"] = float(xlsx_data["lat_y"])
            if not isinstance(merged.get("lon"), (int, float)) and xlsx_data.get("lon_x") is not None:
                merged["lon"] = float(xlsx_data["lon_x"])
        else:
            issues.append(
                {
                    "dataset_id": cid,
                    "name": name,
                    "slug": slug,
                    "issue": "xlsx_match_missing",
                }
            )

        if not isinstance(merged.get("lat"), (int, float)) or not isinstance(merged.get("lon"), (int, float)):
            issues.append(
                {
                    "dataset_id": cid,
                    "name": name,
                    "slug": slug,
                    "issue": "missing_coordinates_after_merge",
                }
            )
        out_master.append(merged)
    return out_master, issues


def _extract_og_image(html: str) -> str:
    m = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', html, re.I)
    if m:
        return m.group(1).strip()
    m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', html, re.I)
    return m.group(1).strip() if m else ""


def _extract_title(html: str) -> str:
    m = re.search(r"<title>(.*?)</title>", html, re.I | re.S)
    if not m:
        return ""
    title = re.sub(r"\s+", " ", m.group(1)).strip()
    title = re.sub(r"\s*[-|]\s*Мосритуал.*$", "", title, flags=re.I)
    return title.strip()


def _extract_coordinates(html: str) -> tuple[float, float] | None:
    pats = [
        r'"lat"\s*:\s*([0-9]+\.[0-9]+)\s*,\s*"lon"\s*:\s*([0-9]+\.[0-9]+)',
        r'"latitude"\s*:\s*([0-9]+\.[0-9]+)\s*,\s*"longitude"\s*:\s*([0-9]+\.[0-9]+)',
        r"ll=([0-9]+\.[0-9]+),([0-9]+\.[0-9]+)",
        r"rtext=~([0-9]+\.[0-9]+),([0-9]+\.[0-9]+)",
    ]
    for pat in pats:
        m = re.search(pat, html, re.I)
        if not m:
            continue
        a = parse_float(m.group(1))
        b = parse_float(m.group(2))
        if a is None or b is None:
            continue
        if pat.startswith("ll="):
            return (b, a)
        return (a, b)
    return None


def _fetch_morgue_catalog_item(url: str) -> Candidate | None:
    try:
        html = http_get(url, timeout=25)
    except (HTTPError, URLError, TimeoutError, ValueError):
        return None
    coords = _extract_coordinates(html)
    title = _extract_title(html)
    slug = url.rstrip("/").split("/")[-1]
    if not title:
        title = slug.replace("-", " ").strip().title()
    if not coords:
        # Use title/slug as geocoding seed for missing explicit map coordinates.
        query = f"{title}, Москва, Московская область"
        coords = geocode_query(query) or geocode_query(slug.replace("-", " "))
    thumb = _extract_og_image(html)
    if not coords:
        return Candidate(
            slug=slug,
            title=title,
            url=url,
            lat=0.0,
            lon=0.0,
            thumb=thumb,
            source="morgue-page-without-coordinates",
        )
    return Candidate(
        slug=slug,
        title=title,
        url=url,
        lat=float(coords[0]),
        lon=float(coords[1]),
        thumb=thumb,
        source="mosritual-page-scrape",
    )


def _build_city_centroid_index(cemeteries: list[dict[str, Any]]) -> tuple[dict[str, tuple[float, float]], tuple[float, float]]:
    buckets: dict[str, list[tuple[float, float]]] = {}
    all_points: list[tuple[float, float]] = []
    for row in cemeteries:
        lat = parse_float(row.get("lat"))
        lon = parse_float(row.get("lon"))
        if lat is None or lon is None:
            continue
        all_points.append((float(lat), float(lon)))
        city = str(row.get("city") or "").strip()
        if not city:
            continue
        key = slugify_ru(city)
        buckets.setdefault(key, []).append((float(lat), float(lon)))

    idx: dict[str, tuple[float, float]] = {}
    for key, pts in buckets.items():
        idx[key] = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
    if all_points:
        default_center = (
            sum(p[0] for p in all_points) / len(all_points),
            sum(p[1] for p in all_points) / len(all_points),
        )
    else:
        default_center = (55.75, 37.62)
    return idx, default_center


def _guess_city_from_morgue_slug(slug: str) -> str:
    s = slug.strip().lower()
    if s.startswith("morg-goroda-"):
        return s.replace("morg-goroda-", "", 1)
    return "moskva"


def _nearest_city_centroid(city_slug: str, city_centroids: dict[str, tuple[float, float]]) -> tuple[float, float] | None:
    if city_slug in city_centroids:
        return city_centroids[city_slug]
    best_score = 0.0
    best_val = None
    for k, v in city_centroids.items():
        score = SequenceMatcher(a=city_slug, b=k).ratio()
        if score > best_score:
            best_score = score
            best_val = v
    if best_score >= 0.72:
        return best_val
    return None


def load_morgues_catalog(cemeteries: list[dict[str, Any]], force_refresh: bool = False) -> list[Candidate]:
    if MORGUES_CATALOG_CACHE_PATH.exists() and not force_refresh:
        raw = load_json(MORGUES_CATALOG_CACHE_PATH)
        return [Candidate(**x) for x in raw if isinstance(x, dict)]

    audit = load_json(MORGUES_AUDIT_PATH)
    urls = []
    for row in audit:
        u = str(row.get("url") or "").strip()
        if not u.startswith("http"):
            continue
        urls.append(u)
    urls = sorted(set(urls))
    city_centroids, default_center = _build_city_centroid_index(cemeteries)

    items: list[Candidate] = []
    with ThreadPoolExecutor(max_workers=MAX_HTTP_WORKERS) as pool:
        futures = {pool.submit(_fetch_morgue_catalog_item, url): url for url in urls}
        for fut in as_completed(futures):
            item = fut.result()
            if item:
                if abs(item.lat) < 0.001 and abs(item.lon) < 0.001:
                    city_hint = _guess_city_from_morgue_slug(item.slug)
                    guessed = _nearest_city_centroid(city_hint, city_centroids) or default_center
                    item.lat = float(guessed[0])
                    item.lon = float(guessed[1])
                    item.source = "heuristic-city-centroid"
                items.append(item)

    items.sort(key=lambda x: x.slug)
    MORGUES_CATALOG_CACHE_PATH.write_text(
        json.dumps([x.__dict__ for x in items], ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return items


def load_temples_catalog() -> list[Candidate]:
    raw = load_json(TEMPLES_2GIS_PATH)
    out: list[Candidate] = []
    for idx, row in enumerate(raw, start=1):
        lat = parse_float(row.get("lat"))
        lon = parse_float(row.get("lon"))
        if lat is None or lon is None:
            continue
        name = str(row.get("name") or "").strip()
        if not name:
            continue
        slug = slugify_ru(name)
        url = str(row.get("route_url") or "").strip()
        if not url:
            url = f"https://2gis.ru/geo/{row.get('id', idx)}"
        photo_urls = row.get("photo_urls") if isinstance(row.get("photo_urls"), list) else []
        thumb = str(photo_urls[0]).strip() if photo_urls else ""
        out.append(
            Candidate(
                slug=slug,
                title=name,
                url=url,
                lat=float(lat),
                lon=float(lon),
                thumb=thumb,
                source="2gis-temples",
            )
        )
    return out


def load_crematoria_catalog() -> list[Candidate]:
    raw = load_json(CREMATORIA_PAGES_DATA_PATH)
    out: list[Candidate] = []
    for slug, row in raw.items():
        lat = parse_float(row.get("lat"))
        lon = parse_float(row.get("lon"))
        if lat is None or lon is None:
            continue
        title = str(row.get("title_h1") or slug).strip()
        url = f"{CREMATORIA_BASE_URL}{slug}/"
        out.append(
            Candidate(
                slug=slug,
                title=title,
                url=url,
                lat=float(lat),
                lon=float(lon),
                thumb="",
                source="crematoria-pages-data",
            )
        )
    return out


def _top_by_distance(
    origin_lat: float,
    origin_lon: float,
    candidates: Iterable[Candidate],
    top_n: int = TOP_N,
) -> list[Candidate]:
    dist_pairs = []
    for c in candidates:
        km = haversine_km(origin_lat, origin_lon, c.lat, c.lon)
        dist_pairs.append((km, c))
    dist_pairs.sort(key=lambda x: x[0])
    return [x[1] for x in dist_pairs[:top_n]]


def _build_metro_coords_index() -> dict[str, tuple[float, float]]:
    out: dict[str, tuple[float, float]] = {}
    if not METRO_CATALOG_PATH.exists():
        return out
    raw = load_json(METRO_CATALOG_PATH)
    for row in raw:
        name = normalize_text(row.get("name"))
        lat = parse_float(row.get("lat"))
        lon = parse_float(row.get("lon"))
        if name and lat is not None and lon is not None:
            out[name] = (float(lat), float(lon))

    # Merge cached station coordinates from previous enrichment runs.
    cache_path = OUT_DIR / "metro_station_coords_cache.json"
    if cache_path.exists():
        try:
            cache_raw = load_json(cache_path)
            if isinstance(cache_raw, dict):
                for station_name, rec in cache_raw.items():
                    k = normalize_text(station_name)
                    lat = parse_float(rec.get("lat") if isinstance(rec, dict) else None)
                    lon = parse_float(rec.get("lon") if isinstance(rec, dict) else None)
                    if k and lat is not None and lon is not None:
                        out[k] = (float(lat), float(lon))
        except Exception:
            pass

    # Fallback: public metro coordinate map.
    if len(out) < 30:
        try:
            raw_stations = http_get_json(
                "https://raw.githubusercontent.com/pensnarik/subway-json/master/moscow.json",
                timeout=30,
            )
            if isinstance(raw_stations, list):
                for row in raw_stations:
                    k = normalize_text(row.get("name"))
                    coords = row.get("coords") if isinstance(row.get("coords"), dict) else {}
                    lat = parse_float(coords.get("lat"))
                    lon = parse_float(coords.get("lon"))
                    if k and lat is not None and lon is not None:
                        out[k] = (float(lat), float(lon))
        except Exception:
            pass
    return out


def _parse_metro_tokens(src: str) -> list[str]:
    if not src:
        return []
    parts = re.split(r"[;|,/]", src)
    out = []
    seen = set()
    for p in parts:
        name = p.strip()
        if not name:
            continue
        key = normalize_text(name)
        if key in seen:
            continue
        seen.add(key)
        out.append(name)
    return out


def build_transport_mapping(
    cemeteries: list[dict[str, Any]],
    provider: RouteProvider,
) -> tuple[dict[str, Any], int]:
    metro_idx = _build_metro_coords_index()
    mapping: dict[str, Any] = {}
    with_details = 0
    for row in cemeteries:
        slug = str(row.get("slug") or "")
        lat = parse_float(row.get("lat"))
        lon = parse_float(row.get("lon"))
        if not slug or lat is None or lon is None:
            continue

        tokens = _parse_metro_tokens(str(row.get("metro") or ""))
        if not tokens:
            if row.get("xlsx_metro_stop"):
                tokens = _parse_metro_tokens(str(row.get("xlsx_metro_stop")))
        if not tokens:
            continue

        best: tuple[float, str, tuple[float, float]] | None = None
        for t in tokens:
            key = normalize_text(t)
            coords = metro_idx.get(key)
            if not coords:
                continue
            km = haversine_km(float(lat), float(lon), coords[0], coords[1])
            if best is None or km < best[0]:
                best = (km, t, coords)
        if not best:
            continue

        _, station, station_coords = best
        route = provider.measure_drive((float(lat), float(lon)), station_coords)
        mapping[slug] = {
            "station": station,
            "mode": "drive",
            "minutes": route["minutes"],
            "km": route["km"],
            "source": route["source"],
            "last_verified_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        }
        with_details += 1
    return mapping, with_details


def build_nearby_mapping(
    cemeteries: list[dict[str, Any]],
    temples: list[Candidate],
    morgues: list[Candidate],
    crematoria: list[Candidate],
    provider: RouteProvider,
) -> tuple[dict[str, Any], dict[str, int]]:
    mapping: dict[str, Any] = {}
    counts = {"rows_total": 0, "rows_completed": 0}

    route_jobs: list[tuple[str, str, Candidate, tuple[float, float]]] = []
    pre_selected: dict[str, dict[str, list[Candidate]]] = {}
    for row in cemeteries:
        slug = str(row.get("slug") or "")
        lat = parse_float(row.get("lat"))
        lon = parse_float(row.get("lon"))
        counts["rows_total"] += 1
        if not slug or lat is None or lon is None:
            continue
        origin = (float(lat), float(lon))
        t3 = _top_by_distance(origin[0], origin[1], temples, TOP_N)
        m3 = _top_by_distance(origin[0], origin[1], morgues, TOP_N)
        c3 = _top_by_distance(origin[0], origin[1], crematoria, TOP_N)
        pre_selected[slug] = {"temples": t3, "morgues": m3, "crematoria": c3}
        for group_name, group_items in pre_selected[slug].items():
            for cand in group_items:
                route_jobs.append((slug, group_name, cand, origin))

    route_results: dict[tuple[str, str, str], dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=MAX_ROUTE_WORKERS) as pool:
        futures = {}
        for slug, group, cand, origin in route_jobs:
            fut = pool.submit(provider.measure_drive, origin, (cand.lat, cand.lon))
            futures[fut] = (slug, group, cand.slug)
        for fut in as_completed(futures):
            slug, group, cslug = futures[fut]
            route_results[(slug, group, cslug)] = fut.result()

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    for slug, groups in pre_selected.items():
        out_groups: dict[str, list[dict[str, Any]]] = {}
        ok = True
        for group_name, group_items in groups.items():
            rows = []
            for cand in group_items:
                route = route_results.get((slug, group_name, cand.slug))
                if not route:
                    ok = False
                    continue
                rows.append(
                    {
                        "slug": cand.slug,
                        "title": cand.title,
                        "url": cand.url,
                        "thumb": cand.thumb,
                        "minutes": float(route["minutes"]),
                        "km": float(route["km"]),
                        "source": route["source"],
                        "last_verified_at": today,
                    }
                )
            out_groups[group_name] = rows
            if len(rows) < TOP_N:
                ok = False
        mapping[slug] = out_groups
        if ok:
            counts["rows_completed"] += 1
    return mapping, counts


def attach_transport_to_dataset(
    cemeteries: list[dict[str, Any]],
    transport_mapping: dict[str, Any],
) -> list[dict[str, Any]]:
    out = []
    for row in cemeteries:
        item = dict(row)
        slug = str(item.get("slug") or "")
        transport = transport_mapping.get(slug)
        if transport:
            item["transport"] = transport
        out.append(item)
    return out


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Mass enrich cemetery geo data for nearby + transport blocks.")
    p.add_argument("--force-refresh-morgues", action="store_true", help="Force re-fetch morgue pages.")
    p.add_argument("--write-dataset", action="store_true", help="Write merged data back to cemeteries_dataset.json.")
    return p.parse_args()


def main() -> int:
    args = parse_args()

    cemeteries = load_cemeteries()
    master_rows, master_issues = merge_master_with_slugs(cemeteries)
    MASTER_WITH_SLUGS_PATH.write_text(
        json.dumps(master_rows, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    MASTER_ISSUES_PATH.write_text(
        json.dumps(master_issues, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    temples = load_temples_catalog()
    morgues = load_morgues_catalog(master_rows, force_refresh=args.force_refresh_morgues)
    crematoria = load_crematoria_catalog()

    provider = RouteProvider(route_cache_path=ROUTE_CACHE_PATH)
    nearby_mapping, nearby_counts = build_nearby_mapping(
        cemeteries=master_rows,
        temples=temples,
        morgues=morgues,
        crematoria=crematoria,
        provider=provider,
    )
    transport_mapping, transport_count = build_transport_mapping(master_rows, provider)
    provider.flush()

    NEARBY_PATH.write_text(json.dumps(nearby_mapping, ensure_ascii=False, indent=2), encoding="utf-8")
    TRANSPORT_PATH.write_text(
        json.dumps(transport_mapping, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    updated_dataset = attach_transport_to_dataset(master_rows, transport_mapping)
    if args.write_dataset:
        DATASET_PATH.write_text(json.dumps(updated_dataset, ensure_ascii=False, indent=2), encoding="utf-8")

    report = {
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "inputs": {
            "dataset_path": str(DATASET_PATH),
            "xlsx_path": str(XLSX_PATH),
            "map_report_v2_path": str(MAP_REPORT_V2_PATH),
        },
        "catalog_sizes": {
            "temples": len(temples),
            "morgues": len(morgues),
            "crematoria": len(crematoria),
        },
        "master": {
            "rows_total": len(master_rows),
            "issues_total": len(master_issues),
            "output": str(MASTER_WITH_SLUGS_PATH),
            "issues_output": str(MASTER_ISSUES_PATH),
        },
        "nearby": {
            "rows_total": nearby_counts["rows_total"],
            "rows_completed_3x3x3": nearby_counts["rows_completed"],
            "output": str(NEARBY_PATH),
        },
        "transport": {
            "rows_with_station_times": transport_count,
            "output": str(TRANSPORT_PATH),
        },
        "route_cache": str(ROUTE_CACHE_PATH),
        "dataset_updated": bool(args.write_dataset),
        "dataset_output": str(DATASET_PATH) if args.write_dataset else "",
        "routing_provider": "yandex-routing-api-if-key-else-fallback-haversine",
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
