#!/usr/bin/env python3
"""
Collect temples/churches/cathedrals from 2GIS for Moscow and Moscow Oblast.

Outputs:
- out/2gis_temples/temples_moscow_mo.json
- out/2gis_temples/temples_moscow_mo.csv
- out/2gis_temples/temples_moscow_mo.xlsx
- out/2gis_temples/photos/*
- out/2gis_temples/raw/*

Photo policy:
- Keep only one primary photo per place.
- Save final image as JPG after SEO-oriented transformation:
  metadata stripped + right-side crop by 1 pixel.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
from io import BytesIO
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

try:
    from openpyxl import Workbook  # type: ignore
except Exception:
    Workbook = None

try:
    from PIL import Image  # type: ignore
except Exception:
    Image = None


API_BASE = "https://catalog.api.2gis.com/3.0"
DEFAULT_TERMS = ["храм", "церковь", "собор"]
DEFAULT_LOCALE = "ru_RU"
USER_AGENT = "Mozilla/5.0 (compatible; 2GISTempleCollector/1.0)"
IMG_EXT_RE = re.compile(r"\.(?:jpg|jpeg|png|webp|gif)(?:\?|$)", re.IGNORECASE)
HTTP_URL_RE = re.compile(r"https?://[^\s\"'<>]+", re.IGNORECASE)

# Approximate bbox covering Moscow + entire Moscow Oblast.
MO_BBOX = {
    "min_lon": 35.10,
    "max_lon": 40.30,
    "min_lat": 54.05,
    "max_lat": 57.00,
}


@dataclass
class PlaceRecord:
    place_id: str
    name: str = ""
    address_name: str = ""
    full_address_name: str = ""
    region_id: str = ""
    point: str = ""
    lat: str = ""
    lon: str = ""
    rubrics: List[str] = field(default_factory=list)
    query_terms: Set[str] = field(default_factory=set)
    contacts_raw: List[str] = field(default_factory=list)
    phones: Set[str] = field(default_factory=set)
    emails: Set[str] = field(default_factory=set)
    websites: Set[str] = field(default_factory=set)
    socials: Set[str] = field(default_factory=set)
    work_hours: str = ""
    route_url: str = ""
    transport: Set[str] = field(default_factory=set)
    photo_urls: Set[str] = field(default_factory=set)  # Will hold at most one URL (primary photo).
    downloaded_photo_paths: List[str] = field(default_factory=list)
    source: str = "2GIS Catalog API"

    def to_json_dict(self) -> Dict[str, object]:
        return {
            "id": self.place_id,
            "name": self.name,
            "address_name": self.address_name,
            "full_address_name": self.full_address_name,
            "region_id": self.region_id,
            "point": self.point,
            "lat": self.lat,
            "lon": self.lon,
            "rubrics": sorted(self.rubrics),
            "query_terms": sorted(self.query_terms),
            "phones": sorted(self.phones),
            "emails": sorted(self.emails),
            "websites": sorted(self.websites),
            "socials": sorted(self.socials),
            "work_hours": self.work_hours,
            "route_url": self.route_url,
            "transport": sorted(self.transport),
            "contacts_raw": sorted(set(self.contacts_raw)),
            "photo_urls": sorted(self.photo_urls),
            "downloaded_photo_paths": self.downloaded_photo_paths,
            "source": self.source,
        }

    def to_flat_csv_dict(self) -> Dict[str, str]:
        return {
            "Название": self.name,
            "Контакты": "; ".join(sorted(set(self.contacts_raw))),
            "Время работы": self.work_hours,
            "Ссылка как проехать": self.route_url,
            "Телефон": "; ".join(sorted(self.phones)),
            "Сайт": "; ".join(sorted(self.websites)),
            "Транспорт": "; ".join(sorted(self.transport)),
            "Главное фото": "; ".join(sorted(self.photo_urls)),
            "Главное фото (файл)": "; ".join(self.downloaded_photo_paths),
            "id": self.place_id,
            "address_name": self.address_name,
            "full_address_name": self.full_address_name,
            "region_id": self.region_id,
            "point": self.point,
            "lat": self.lat,
            "lon": self.lon,
            "rubrics": "; ".join(sorted(self.rubrics)),
            "query_terms": "; ".join(sorted(self.query_terms)),
            "emails": "; ".join(sorted(self.emails)),
            "socials": "; ".join(sorted(self.socials)),
            "photo_count": str(len(self.photo_urls)),
            "downloaded_photo_count": str(len(self.downloaded_photo_paths)),
            "source": self.source,
        }


def normalize_space(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def slugify(value: str) -> str:
    value = normalize_space(value).lower()
    value = re.sub(r"[^a-z0-9а-яё_-]+", "_", value, flags=re.IGNORECASE)
    value = re.sub(r"_+", "_", value).strip("_")
    return value or "item"


def parse_point(point: object) -> Tuple[str, str]:
    if isinstance(point, dict):
        lat = str(point.get("lat") or "").strip()
        lon = str(point.get("lon") or "").strip()
        return lat, lon
    parts = [p.strip() for p in str(point or "").split(",")]
    if len(parts) == 2:
        lon, lat = parts[0], parts[1]
        return lat, lon
    return "", ""


def http_get_json(url: str, params: Dict[str, str], timeout: int) -> Dict[str, object]:
    query = urlencode(params)
    full_url = f"{url}?{query}"
    request = Request(full_url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=timeout) as response:
        payload = response.read().decode("utf-8", errors="replace")
    return json.loads(payload)


def safe_http_get_json(url: str, params: Dict[str, str], timeout: int) -> Tuple[Optional[Dict[str, object]], str]:
    try:
        return http_get_json(url, params, timeout), ""
    except HTTPError as exc:
        return None, f"HTTPError {exc.code}: {exc.reason}"
    except URLError as exc:
        return None, f"URLError: {exc.reason}"
    except Exception as exc:
        return None, f"Error: {exc}"


def grid_points(
    min_lon: float,
    max_lon: float,
    min_lat: float,
    max_lat: float,
    lon_step: float,
    lat_step: float,
) -> List[Tuple[float, float]]:
    points: List[Tuple[float, float]] = []
    lat = min_lat
    while lat <= max_lat:
        lon = min_lon
        while lon <= max_lon:
            points.append((round(lon, 6), round(lat, 6)))
            lon += lon_step
        lat += lat_step
    return points


def extract_contacts(item: Dict[str, object]) -> Tuple[List[str], Set[str], Set[str], Set[str], Set[str]]:
    contacts_raw: List[str] = []
    phones: Set[str] = set()
    emails: Set[str] = set()
    websites: Set[str] = set()
    socials: Set[str] = set()

    groups = item.get("contact_groups")
    if isinstance(groups, list):
        for group in groups:
            if not isinstance(group, dict):
                continue
            contacts = group.get("contacts")
            if not isinstance(contacts, list):
                continue
            for contact in contacts:
                if not isinstance(contact, dict):
                    continue
                ctype = str(contact.get("type") or "").lower()
                value = normalize_space(str(contact.get("value") or ""))
                text = normalize_space(str(contact.get("text") or ""))
                url = normalize_space(str(contact.get("url") or ""))
                print_text = normalize_space(str(contact.get("print_text") or ""))

                packed = " | ".join([x for x in [ctype, value, text, url, print_text] if x])
                if packed:
                    contacts_raw.append(packed)

                lower = " ".join([ctype, value, text, url, print_text]).lower()
                if value.startswith("+") or ctype == "phone":
                    if value:
                        phones.add(value)
                    if print_text and print_text.startswith("+"):
                        phones.add(print_text)
                if "@" in value:
                    emails.add(value)
                if "@" in text and "http" not in text:
                    emails.add(text)
                if url.startswith("http"):
                    if any(x in lower for x in ["vk", "telegram", "t.me", "instagram", "facebook", "ok.ru", "youtube"]):
                        socials.add(url)
                    else:
                        websites.add(url)
                if value.startswith("http"):
                    if any(x in value.lower() for x in ["vk", "telegram", "t.me", "instagram", "facebook", "ok.ru", "youtube"]):
                        socials.add(value)
                    else:
                        websites.add(value)

    return contacts_raw, phones, emails, websites, socials


def extract_work_hours(item: Dict[str, object]) -> str:
    schedule = item.get("schedule")
    if isinstance(schedule, dict):
        if bool(schedule.get("is_24x7")):
            return "Круглосуточно"
        description = normalize_space(str(schedule.get("description") or ""))
        comment = normalize_space(str(schedule.get("comment") or ""))
        day_order = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        chunks: List[str] = []
        for day in day_order:
            entry = schedule.get(day)
            if not isinstance(entry, dict):
                continue
            working_hours = entry.get("working_hours")
            if not isinstance(working_hours, list):
                continue
            slots: List[str] = []
            for wh in working_hours:
                if not isinstance(wh, dict):
                    continue
                frm = normalize_space(str(wh.get("from") or ""))
                to = normalize_space(str(wh.get("to") or ""))
                if frm and to:
                    slots.append(f"{frm}-{to}")
            if slots:
                chunks.append(f"{day}:{','.join(slots)}")
        assembled = "; ".join(chunks)
        return " | ".join([x for x in [description, comment, assembled] if x])[:2000]
    return ""


def extract_transport(item: Dict[str, object]) -> Set[str]:
    result: Set[str] = set()
    links = item.get("links")
    if not isinstance(links, dict):
        return result
    for key in ("nearest_stations", "nearest_platforms"):
        arr = links.get(key)
        if not isinstance(arr, list):
            continue
        for entry in arr:
            if not isinstance(entry, dict):
                continue
            name = normalize_space(str(entry.get("name") or ""))
            comment = normalize_space(str(entry.get("comment") or ""))
            if name and comment:
                result.add(f"{name} ({comment})")
            elif name:
                result.add(name)
    return result


def is_moscow_or_mo(item: Dict[str, object]) -> bool:
    adm_div = item.get("adm_div")
    if isinstance(adm_div, list):
        names = [normalize_space(str(x.get("name") or "")).lower() for x in adm_div if isinstance(x, dict)]
        if "москва" in names:
            return True
        if "московская область" in names:
            return True
    full = normalize_space(str(item.get("full_address_name") or "")).lower()
    if "московская область" in full:
        return True
    # Keep Moscow and New Moscow variations.
    if "москва" in full:
        return True
    return False


def extract_image_urls_anywhere(value: object) -> Set[str]:
    found: Set[str] = set()

    def walk(node: object) -> None:
        if isinstance(node, dict):
            for _k, v in node.items():
                walk(v)
            return
        if isinstance(node, list):
            for v in node:
                walk(v)
            return
        if isinstance(node, str):
            for candidate in HTTP_URL_RE.findall(node):
                if IMG_EXT_RE.search(candidate):
                    found.add(candidate)
            return

    walk(value)
    return found


def select_primary_photo_url(item: Dict[str, object]) -> str:
    # Prefer explicit main photo fields if they are available.
    explicit_candidates: List[str] = []

    external_content = item.get("external_content")
    if isinstance(external_content, list):
        for entry in external_content:
            if not isinstance(entry, dict):
                continue
            for key in ("main_photo_url", "photo_url"):
                val = normalize_space(str(entry.get(key) or ""))
                if val.startswith("http") and IMG_EXT_RE.search(val):
                    explicit_candidates.append(val)

    for key in ("main_photo_url", "photo_url"):
        val = normalize_space(str(item.get(key) or ""))
        if val.startswith("http") and IMG_EXT_RE.search(val):
            explicit_candidates.append(val)

    if explicit_candidates:
        return explicit_candidates[0]

    # Fallback to first discovered image URL anywhere in payload.
    discovered = sorted(extract_image_urls_anywhere(item))
    return discovered[0] if discovered else ""


def update_record_from_item(record: PlaceRecord, item: Dict[str, object], term: Optional[str] = None) -> None:
    record.name = normalize_space(str(item.get("name") or record.name))
    record.address_name = normalize_space(str(item.get("address_name") or record.address_name))
    record.full_address_name = normalize_space(str(item.get("full_address_name") or record.full_address_name))
    record.region_id = normalize_space(str(item.get("region_id") or record.region_id))
    point_raw = item.get("point")
    if isinstance(point_raw, dict):
        lat, lon = parse_point(point_raw)
        record.point = f"{lon},{lat}" if (lon and lat) else record.point
        record.lat = lat or record.lat
        record.lon = lon or record.lon
    else:
        point = normalize_space(str(point_raw or ""))
        if point:
            record.point = point
            lat, lon = parse_point(point)
            record.lat = lat
            record.lon = lon
    if record.point:
        lat, lon = parse_point(record.point)
        record.lat = lat
        record.lon = lon

    rubrics = item.get("rubrics")
    if isinstance(rubrics, list):
        names = [normalize_space(str(r.get("name") or "")) for r in rubrics if isinstance(r, dict)]
        record.rubrics = sorted(set([x for x in names if x]))

    if term:
        record.query_terms.add(term)

    contacts_raw, phones, emails, websites, socials = extract_contacts(item)
    record.contacts_raw.extend(contacts_raw)
    record.phones |= phones
    record.emails |= emails
    record.websites |= websites
    record.socials |= socials
    if not record.work_hours:
        record.work_hours = extract_work_hours(item)
    if not record.route_url and record.place_id:
        record.route_url = f"https://2gis.ru/geo/{record.place_id}"
    record.transport |= extract_transport(item)

    if not record.photo_urls:
        primary_photo = select_primary_photo_url(item)
        if primary_photo:
            record.photo_urls = {primary_photo}


def search_places(
    api_key: str,
    terms: Sequence[str],
    points: Sequence[Tuple[float, float]],
    radius_m: int,
    timeout: int,
    page_size: int,
    max_pages: int,
    locale: str,
    raw_dir: Path,
    save_raw: bool,
    sleep_s: float,
) -> Dict[str, PlaceRecord]:
    records: Dict[str, PlaceRecord] = {}
    endpoint = f"{API_BASE}/items"
    fields = ",".join(
        [
            "items.full_address_name",
            "items.adm_div",
            "items.address",
            "items.point",
            "items.rubrics",
            "items.contact_groups",
            "items.schedule",
            "items.org",
            "items.flags",
            "items.links",
            "items.external_content",
        ]
    )

    for term in terms:
        for idx, (lon, lat) in enumerate(points):
            page = 1
            while page <= max_pages:
                params = {
                    "key": api_key,
                    "q": term,
                    "type": "branch",
                    "point": f"{lon},{lat}",
                    "radius": str(radius_m),
                    "page_size": str(page_size),
                    "page": str(page),
                    "locale": locale,
                    "fields": fields,
                    "has_photos": "true",
                }
                payload, err = safe_http_get_json(endpoint, params, timeout=timeout)
                if err:
                    print(f"[WARN] search failed term={term} point={lon},{lat} page={page}: {err}")
                    break
                if payload is None:
                    break

                if save_raw:
                    raw_path = raw_dir / f"search_{slugify(term)}_{idx:03d}_p{page:03d}.json"
                    raw_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

                result = payload.get("result") if isinstance(payload, dict) else None
                items = result.get("items") if isinstance(result, dict) else None
                if not isinstance(items, list) or not items:
                    break

                for item in items:
                    if not isinstance(item, dict):
                        continue
                    if not is_moscow_or_mo(item):
                        continue
                    place_id = normalize_space(str(item.get("id") or ""))
                    if not place_id:
                        continue
                    if place_id not in records:
                        records[place_id] = PlaceRecord(place_id=place_id)
                    update_record_from_item(records[place_id], item, term=term)

                total = int(result.get("total") or 0) if isinstance(result, dict) else 0
                if total > 0 and page * page_size >= total:
                    break
                page += 1
                if sleep_s > 0:
                    time.sleep(sleep_s)

            print(f"[INFO] done term={term} point={idx + 1}/{len(points)} unique={len(records)}")
    return records


def fetch_details_by_ids(
    api_key: str,
    records: Dict[str, PlaceRecord],
    timeout: int,
    locale: str,
    raw_dir: Path,
    save_raw: bool,
    sleep_s: float,
) -> None:
    ids = sorted(records.keys())
    if not ids:
        return
    endpoint = f"{API_BASE}/items/byid"
    fields = ",".join(
        [
            "items.full_address_name",
            "items.adm_div",
            "items.address",
            "items.point",
            "items.rubrics",
            "items.contact_groups",
            "items.schedule",
            "items.org",
            "items.flags",
            "items.links",
            "items.external_content",
            "items.description",
            "items.reviews",
        ]
    )

    batch_size = 100
    for batch_index in range(0, len(ids), batch_size):
        batch = ids[batch_index : batch_index + batch_size]
        params = {
            "key": api_key,
            "id": ",".join(batch),
            "locale": locale,
            "fields": fields,
        }
        payload, err = safe_http_get_json(endpoint, params, timeout=timeout)
        if err:
            print(f"[WARN] byid failed for batch {batch_index // batch_size + 1}: {err}")
            continue
        if payload is None:
            continue

        if save_raw:
            raw_path = raw_dir / f"byid_batch_{batch_index // batch_size + 1:04d}.json"
            raw_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

        result = payload.get("result") if isinstance(payload, dict) else None
        items = result.get("items") if isinstance(result, dict) else None
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            if not is_moscow_or_mo(item):
                continue
            place_id = normalize_space(str(item.get("id") or ""))
            if not place_id or place_id not in records:
                continue
            update_record_from_item(records[place_id], item, term=None)
        print(f"[INFO] details batch done {batch_index + len(batch)}/{len(ids)}")
        if sleep_s > 0:
            time.sleep(sleep_s)


def download_binary(url: str, timeout: int) -> Optional[bytes]:
    try:
        req = Request(url, headers={"User-Agent": USER_AGENT})
        with urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except Exception:
        return None


def save_unique_seo_jpg(image_bytes: bytes, destination: Path) -> bool:
    if Image is None:
        raise RuntimeError("Pillow is not installed. Install it: pip install Pillow")
    try:
        with Image.open(BytesIO(image_bytes)) as img:
            # Normalize color mode and strip all metadata by recreating image data.
            if img.mode in ("RGBA", "LA"):
                bg = Image.new("RGB", img.size, (255, 255, 255))
                alpha = img.split()[-1]
                bg.paste(img, mask=alpha)
                normalized = bg
            else:
                normalized = img.convert("RGB")

            if normalized.width > 1:
                normalized = normalized.crop((0, 0, normalized.width - 1, normalized.height))

            # Do not pass EXIF/ICC/XMP on save -> metadata stripped.
            normalized.save(destination, format="JPEG", quality=92, optimize=True)
        return True
    except Exception:
        return False


def download_photos(records: Dict[str, PlaceRecord], photos_dir: Path, timeout: int, sleep_s: float) -> None:
    photos_dir.mkdir(parents=True, exist_ok=True)
    for i, record in enumerate(sorted(records.values(), key=lambda r: r.place_id), start=1):
        if not record.photo_urls:
            continue
        item_dir = photos_dir / f"{slugify(record.name)}_{slugify(record.place_id)[:16]}"
        item_dir.mkdir(parents=True, exist_ok=True)
        downloaded: List[str] = []
        primary_url = sorted(record.photo_urls)[0]
        dst = item_dir / "photo_main.jpg"
        image_bytes = download_binary(primary_url, timeout=timeout)
        ok = bool(image_bytes) and save_unique_seo_jpg(image_bytes or b"", dst)
        if ok and dst.exists() and dst.stat().st_size > 0:
            downloaded.append(dst.as_posix())
        else:
            if dst.exists():
                dst.unlink(missing_ok=True)
        if sleep_s > 0:
            time.sleep(sleep_s)
        record.downloaded_photo_paths = downloaded
        print(f"[INFO] photos {i}/{len(records)} id={record.place_id} downloaded={len(downloaded)}")


def export_json(path: Path, records: Dict[str, PlaceRecord]) -> None:
    rows = [r.to_json_dict() for r in sorted(records.values(), key=lambda x: x.place_id)]
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")


def export_csv(path: Path, records: Dict[str, PlaceRecord]) -> None:
    rows = [r.to_flat_csv_dict() for r in sorted(records.values(), key=lambda x: x.place_id)]
    if not rows:
        rows = [PlaceRecord(place_id="").to_flat_csv_dict()]
    fieldnames = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def export_xlsx(path: Path, records: Dict[str, PlaceRecord]) -> None:
    if Workbook is None:
        raise RuntimeError("openpyxl is not installed. Install it: pip install openpyxl")
    rows = [r.to_flat_csv_dict() for r in sorted(records.values(), key=lambda x: x.place_id)]
    if not rows:
        rows = [PlaceRecord(place_id="").to_flat_csv_dict()]

    wb = Workbook()
    ws = wb.active
    ws.title = "temples_moscow_mo"
    headers = list(rows[0].keys())
    ws.append(headers)
    for row in rows:
        ws.append([row.get(h, "") for h in headers])
    wb.save(path)


def dry_run_records() -> Dict[str, PlaceRecord]:
    rec = PlaceRecord(
        place_id="dry_run_001",
        name="Тестовый храм",
        address_name="Тестовая улица, 1",
        full_address_name="Москва, Тестовая улица, 1",
        region_id="dry",
        point="37.6173,55.7558",
    )
    rec.lat, rec.lon = parse_point(rec.point)
    rec.query_terms = {"храм"}
    rec.phones = {"+7 (495) 000-00-00"}
    rec.websites = {"https://example.org"}
    rec.photo_urls = {"https://example.org/photo.jpg"}
    rec.downloaded_photo_paths = []
    return {rec.place_id: rec}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Collect temples/churches/cathedrals from 2GIS")
    parser.add_argument("--api-key", type=str, default="", help="2GIS API key. Can also use 2GIS_API_KEY env var.")
    parser.add_argument("--out-dir", type=str, default="out/2gis_temples", help="Output directory")
    parser.add_argument("--radius", type=int, default=35000, help="Search radius in meters for each grid point")
    parser.add_argument("--page-size", type=int, default=50, help="Search page size")
    parser.add_argument("--max-pages", type=int, default=200, help="Max pages per point/query")
    parser.add_argument("--timeout", type=int, default=30, help="HTTP timeout in seconds")
    parser.add_argument("--locale", type=str, default=DEFAULT_LOCALE, help="Locale for API requests")
    parser.add_argument("--terms", type=str, default=",".join(DEFAULT_TERMS), help="Comma-separated search terms")
    parser.add_argument("--lon-step", type=float, default=0.70, help="Grid step on longitude")
    parser.add_argument("--lat-step", type=float, default=0.45, help="Grid step on latitude")
    parser.add_argument("--sleep-ms", type=int, default=100, help="Delay between requests in milliseconds")
    parser.add_argument("--skip-download", action="store_true", help="Skip photo downloading step")
    parser.add_argument("--save-raw", action="store_true", help="Save raw API responses in out/raw/")
    parser.add_argument("--max-points", type=int, default=0, help="Limit number of grid points (debug)")
    parser.add_argument("--dry-run", action="store_true", help="Run without API requests and write sample outputs")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    out_dir = Path(args.out_dir)
    raw_dir = out_dir / "raw"
    photos_dir = out_dir / "photos"
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_dir.mkdir(parents=True, exist_ok=True)
    photos_dir.mkdir(parents=True, exist_ok=True)

    json_path = out_dir / "temples_moscow_mo.json"
    csv_path = out_dir / "temples_moscow_mo.csv"
    xlsx_path = out_dir / "temples_moscow_mo.xlsx"

    if args.dry_run:
        if Image is None:
            print("Missing Pillow. Install dependencies first: python -m pip install -r scripts/requirements_2gis_temples.txt", file=sys.stderr)
            return 2
        records = dry_run_records()
        export_json(json_path, records)
        export_csv(csv_path, records)
        export_xlsx(xlsx_path, records)
        print("[INFO] dry-run complete")
        print(f"[INFO] wrote {json_path.as_posix()}")
        print(f"[INFO] wrote {csv_path.as_posix()}")
        print(f"[INFO] wrote {xlsx_path.as_posix()}")
        return 0

    api_key = normalize_space(args.api_key or os.environ.get("2GIS_API_KEY", ""))
    if not api_key:
        print("Missing API key. Use --api-key or set 2GIS_API_KEY.", file=sys.stderr)
        return 2
    if Image is None:
        print("Missing Pillow. Install dependencies first: python -m pip install -r scripts/requirements_2gis_temples.txt", file=sys.stderr)
        return 2

    terms = [normalize_space(t) for t in args.terms.split(",") if normalize_space(t)]
    if not terms:
        terms = list(DEFAULT_TERMS)

    points = grid_points(
        min_lon=MO_BBOX["min_lon"],
        max_lon=MO_BBOX["max_lon"],
        min_lat=MO_BBOX["min_lat"],
        max_lat=MO_BBOX["max_lat"],
        lon_step=max(0.1, float(args.lon_step)),
        lat_step=max(0.1, float(args.lat_step)),
    )
    if args.max_points > 0:
        points = points[: args.max_points]

    sleep_s = max(0.0, args.sleep_ms / 1000.0)
    print(f"[INFO] grid points: {len(points)}")
    print(f"[INFO] terms: {terms}")

    records = search_places(
        api_key=api_key,
        terms=terms,
        points=points,
        radius_m=max(100, int(args.radius)),
        timeout=max(1, int(args.timeout)),
        page_size=max(1, min(50, int(args.page_size))),
        max_pages=max(1, int(args.max_pages)),
        locale=args.locale,
        raw_dir=raw_dir,
        save_raw=bool(args.save_raw),
        sleep_s=sleep_s,
    )
    print(f"[INFO] unique after search: {len(records)}")

    fetch_details_by_ids(
        api_key=api_key,
        records=records,
        timeout=max(1, int(args.timeout)),
        locale=args.locale,
        raw_dir=raw_dir,
        save_raw=bool(args.save_raw),
        sleep_s=sleep_s,
    )
    print(f"[INFO] unique after details: {len(records)}")

    if not args.skip_download:
        download_photos(
            records=records,
            photos_dir=photos_dir,
            timeout=max(1, int(args.timeout)),
            sleep_s=sleep_s,
        )

    export_json(json_path, records)
    export_csv(csv_path, records)
    export_xlsx(xlsx_path, records)

    print(f"[INFO] wrote {json_path.as_posix()}")
    print(f"[INFO] wrote {csv_path.as_posix()}")
    print(f"[INFO] wrote {xlsx_path.as_posix()}")
    print(f"[INFO] total unique objects: {len(records)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
