#!/usr/bin/env python3
"""
Обогащение dataset_patch.json данными маршрутизации (Яндекс Distance Matrix API):
время и расстояние от кладбища до моргов и крематориев.

Ключ API задаётся переменной окружения YANDEX_ROUTING_API_KEY (не хранить в репо).

Использование:
  set YANDEX_ROUTING_API_KEY=your_key
  python docs/_cemeteries_data/enrich_patch_with_routes.py [--dry-run] [--limit N]

Читает: out/cemeteries_dataset_merged.json, docs/_cemeteries_data/decisions/dataset_patch.json,
         docs/_cemeteries_data/routing_targets.json
Кэш:    docs/_cemeteries_data/cache/
Пишет:  docs/_cemeteries_data/decisions/dataset_patch.json (с бэкапом)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# --- пути (от корня репо) ---
REPO_ROOT = Path(__file__).resolve().parents[2]
MERGED_PATH = REPO_ROOT / "out" / "cemeteries_dataset_merged.json"
PATCH_PATH = REPO_ROOT / "docs" / "_cemeteries_data" / "decisions" / "dataset_patch.json"
TARGETS_PATH = REPO_ROOT / "docs" / "_cemeteries_data" / "routing_targets.json"
BACKUPS_DIR = REPO_ROOT / "docs" / "_cemeteries_data" / "backups"
CACHE_DIR = REPO_ROOT / "docs" / "_cemeteries_data" / "cache"

# Максимум точек в одном запросе (лимит API 100, оставляем запас)
MATRIX_MAX_DEST = 25
# Пауза между запросами к API (сек), чтобы не упереться в 429
API_DELAY_SEC = 0.25


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _cache_key(lat: float, lon: float, morgs: list, crematoria: list) -> str:
    dest_ids = "|".join(t["id"] for t in morgs + crematoria)
    raw = f"{lat:.5f},{lon:.5f}|{dest_ids}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _yandex_route_url(lat1: float, lon1: float, lat2: float, lon2: float) -> str:
    """Ссылка на построение маршрута в Яндекс.Картах."""
    rtext = f"{lat1},{lon1}~{lat2},{lon2}"
    return f"https://yandex.ru/maps/?rtext={urllib.parse.quote(rtext)}&rtt=auto"


def _call_distancematrix(
    api_key: str,
    origin_lat: float,
    origin_lon: float,
    dests: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """
    Один запрос к Yandex Distance Matrix API.
    origins = одна точка (кладбище), destinations = список целей.
    Возвращает сырой ответ API (rows) или None при ошибке.
    """
    origins = f"{origin_lat},{origin_lon}"
    dest_str = "|".join(f"{d['lat']},{d['lon']}" for d in dests)
    params = {
        "apikey": api_key,
        "origins": origins,
        "destinations": dest_str,
        "mode": "driving",
    }
    url = "https://api.routing.yandex.net/v2/distancematrix?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            err = json.loads(body)
            if "errors" in err:
                print(f"[API error] {e.code}: {err['errors']}", flush=True)
            else:
                print(f"[API error] {e.code}: {body[:200]}", flush=True)
        except Exception:
            print(f"[API error] {e.code}: {body[:200]}", flush=True)
        return None
    except Exception as e:
        print(f"[API error] {e!r}", flush=True)
        return None
    if "errors" in data:
        print(f"[API errors] {data['errors']}", flush=True)
        return None
    return data


def call_yandex_routing(
    cemetery_lat: float,
    cemetery_lon: float,
    targets_morgs: list[dict[str, Any]],
    targets_crematoria: list[dict[str, Any]],
    api_key: str | None,
    use_cache: bool = True,
) -> dict[str, Any] | None:
    """
    Запрос к Yandex Distance Matrix API: от кладбища до всех моргов и крематориев.
    Результат: { "morgs": [...], "crematoria": [...] } с полями target_id, name, distance_km, duration_min, route_url.
    При отсутствии ключа или ошибке API возвращает None.
    """
    all_dests = targets_morgs + targets_crematoria
    if not all_dests:
        return {"morgs": [], "crematoria": []}

    cache_key = _cache_key(cemetery_lat, cemetery_lon, targets_morgs, targets_crematoria)
    cache_file = CACHE_DIR / f"routing_{cache_key}.json"

    if use_cache and cache_file.exists():
        try:
            cached = load_json(cache_file)
            return _parse_matrix_to_computed(
                cached["rows"],
                cached["dest_order"],
                targets_morgs,
                targets_crematoria,
                cemetery_lat,
                cemetery_lon,
            )
        except Exception as e:
            print(f"[cache read error] {e!r}", flush=True)

    if not api_key or not api_key.strip():
        return None

    # Лимит API: матрица не более 100. Разбиваем на батчи по MATRIX_MAX_DEST
    computed_morgs: list[dict[str, Any]] = []
    computed_crematoria: list[dict[str, Any]] = []
    dest_order: list[str] = []
    single_batch_data: dict[str, Any] | None = None
    single_batch_order: list[str] | None = None

    for i in range(0, len(all_dests), MATRIX_MAX_DEST):
        batch = all_dests[i : i + MATRIX_MAX_DEST]
        data = _call_distancematrix(api_key, cemetery_lat, cemetery_lon, batch)
        if data is None:
            return None
        rows = data.get("rows") or []
        if not rows or not rows[0].get("elements"):
            return None
        order_batch = [t["id"] for t in batch]
        dest_order.extend(order_batch)
        res = _parse_matrix_to_computed(
            rows, order_batch, targets_morgs, targets_crematoria, cemetery_lat, cemetery_lon
        )
        computed_morgs.extend(res.get("morgs", []))
        computed_crematoria.extend(res.get("crematoria", []))
        if len(all_dests) <= MATRIX_MAX_DEST:
            single_batch_data = data
            single_batch_order = order_batch
        time.sleep(API_DELAY_SEC)

    if use_cache and single_batch_data is not None and single_batch_order is not None:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        save_json(cache_file, {"rows": single_batch_data, "dest_order": single_batch_order})

    return {"morgs": computed_morgs, "crematoria": computed_crematoria}


def _parse_matrix_to_computed(
    rows: list[Any],
    dest_order: list[str],
    morgs: list[dict[str, Any]],
    crematoria: list[dict[str, Any]],
    origin_lat: float,
    origin_lon: float,
) -> dict[str, Any]:
    """Преобразует ответ matrix API в computed (morgs + crematoria)."""
    morg_ids = {t["id"] for t in morgs}
    by_id = {t["id"]: t for t in morgs + crematoria}
    computed_morgs: list[dict[str, Any]] = []
    computed_crematoria: list[dict[str, Any]] = []
    elements = (rows[0].get("elements") or []) if rows else []
    for idx, elem in enumerate(elements):
        if idx >= len(dest_order):
            break
        tid = dest_order[idx]
        t_info = by_id.get(tid)
        name = t_info.get("name", tid) if t_info else tid
        status = elem.get("status") or "FAIL"
        if status != "OK":
            continue
        dist_m = (elem.get("distance") or {}).get("value") or 0
        dur_s = (elem.get("duration") or {}).get("value") or 0
        dist_km = round(dist_m / 1000.0, 2)
        duration_min = max(1, round(dur_s / 60.0))
        target_lat = t_info.get("lat") if t_info else 0
        target_lon = t_info.get("lon") if t_info else 0
        route_url = _yandex_route_url(origin_lat, origin_lon, target_lat, target_lon) if t_info else ""
        item = {
            "target_id": tid,
            "name": name,
            "distance_km": dist_km,
            "duration_min": duration_min,
            "route_url": route_url,
        }
        if tid in morg_ids:
            computed_morgs.append(item)
        else:
            computed_crematoria.append(item)
    return {"morgs": computed_morgs, "crematoria": computed_crematoria}


def build_routing_structure(
    cemetery_lat: float,
    cemetery_lon: float,
    computed: dict[str, Any] | None,
    targets_morgs: list[dict[str, Any]],
    targets_crematoria: list[dict[str, Any]],
) -> dict[str, Any]:
    """Собирает объект routing по модели из ROUTING_DATA_MODEL.md."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    points = {
        "cemetery": {"lat": cemetery_lat, "lon": cemetery_lon},
        "targets": {"morgs": targets_morgs, "crematoria": targets_crematoria},
    }
    if computed is None:
        computed = {"morgs": [], "crematoria": []}
    return {
        "provider": "yandex",
        "updatedAt": now,
        "travelMode": "driving",
        "points": points,
        "computed": computed,
        "text_fragments": {},
    }


def get_targets_morgs_crematoria() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Загружает списки моргов и крематориев из routing_targets.json."""
    if not TARGETS_PATH.exists():
        return [], []
    data = load_json(TARGETS_PATH)
    morgs = data.get("morgs") if isinstance(data.get("morgs"), list) else []
    crematoria = data.get("crematoria") if isinstance(data.get("crematoria"), list) else []
    return morgs, crematoria


def main() -> None:
    parser = argparse.ArgumentParser(description="Enrich dataset_patch with Yandex routing (Distance Matrix API)")
    parser.add_argument("--dry-run", action="store_true", help="Не записывать patch, только вывести план и тест API")
    parser.add_argument("--limit", type=int, default=0, help="Макс. число кладбищ обработать (0 = все)")
    parser.add_argument("--no-cache", action="store_true", help="Игнорировать кэш, всегда запрашивать API")
    args = parser.parse_args()

    if not MERGED_PATH.exists():
        raise SystemExit(f"Merged dataset not found: {MERGED_PATH}")
    if not PATCH_PATH.exists():
        raise SystemExit(f"Patch not found: {PATCH_PATH}")

    morgs, crematoria = get_targets_morgs_crematoria()
    if not morgs and not crematoria:
        raise SystemExit(f"Targets not found or empty. Add morgs/crematoria to {TARGETS_PATH}")

    api_key = os.environ.get("YANDEX_ROUTING_API_KEY", "").strip()
    if not api_key and not args.dry_run:
        print("Warning: YANDEX_ROUTING_API_KEY not set. Set it for real API calls; without it computed will be empty.")

    merged = load_json(MERGED_PATH)
    patch = load_json(PATCH_PATH)
    if not isinstance(merged, list) or not isinstance(patch, list):
        raise SystemExit("merged and patch must be JSON arrays")

    with_geo = [
        row for row in merged
        if isinstance(row.get("lat"), (int, float)) and isinstance(row.get("lon"), (int, float))
    ]
    if args.limit > 0:
        with_geo = with_geo[: args.limit]

    patch_by_id: dict[str, int] = {}
    for i, row in enumerate(patch):
        key = str(row.get("id"))
        patch_by_id[key] = i

    updated = 0
    added = 0
    api_ok = 0
    api_fail = 0

    for row in with_geo:
        cid = row.get("id")
        if cid is None:
            continue
        key = str(cid)
        lat = float(row["lat"])
        lon = float(row["lon"])

        result = call_yandex_routing(lat, lon, morgs, crematoria, api_key, use_cache=not args.no_cache)
        if result and (result.get("morgs") or result.get("crematoria")):
            api_ok += 1
        else:
            api_fail += 1
        routing = build_routing_structure(lat, lon, result, morgs, crematoria)

        if key in patch_by_id:
            idx = patch_by_id[key]
            patch[idx]["routing"] = routing
            updated += 1
        else:
            patch.append({"id": cid, "routing": routing})
            patch_by_id[key] = len(patch) - 1
            added += 1

    if args.dry_run:
        print(f"[dry-run] would update {updated} patch entries, add {added} new; total with routing: {updated + added}")
        print(f"[dry-run] API: ok={api_ok}, fail/empty={api_fail}")
        if with_geo and result:
            sample = with_geo[-1]
            print(f"[dry-run] sample id={sample.get('id')} name={sample.get('name')}")
            print(json.dumps({"computed_sample": result}, ensure_ascii=False, indent=2))
        return

    BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUPS_DIR / f"dataset_patch.bak_{ts}_before_routing"
    shutil.copy2(PATCH_PATH, backup_path)
    save_json(PATCH_PATH, patch)
    print(json.dumps({
        "updated": updated,
        "added": added,
        "api_ok": api_ok,
        "api_fail": api_fail,
        "backup_path": str(backup_path),
        "patch_path": str(PATCH_PATH),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
