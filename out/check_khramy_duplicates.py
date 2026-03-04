# -*- coding: utf-8 -*-
"""Проверка дублей в датасете храмов (CSV и JSON)."""
import csv
import json
import re
from pathlib import Path
from collections import defaultdict

CSV_PATH = Path(r"d:\SEO\out\religion_28022026_churches_moscow_mo_final.csv")
JSON_PATH = Path(r"d:\SEO\out\khramy_dataset.json")


def norm(s):
    """Нормализация строки для сравнения."""
    if not s or not isinstance(s, str):
        return ""
    s = s.lower().strip()
    s = re.sub(r"\s+", " ", s)
    return s


def main():
    # 1) Загрузка CSV
    rows = []
    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            lat_s = (r.get("lat") or "").strip().replace(",", ".")
            lon_s = (r.get("lon") or "").strip().replace(",", ".")
            try:
                lat = float(lat_s) if lat_s else None
                lon = float(lon_s) if lon_s else None
            except ValueError:
                lat, lon = None, None
            rows.append({
                "name": (r.get("name") or "").strip(),
                "address": (r.get("address") or "").strip(),
                "lat": lat,
                "lon": lon,
                "region": (r.get("region") or "").strip(),
                "city": (r.get("city") or "").strip(),
            })

    total = len(rows)
    print(f"Всего записей в CSV: {total}\n")

    # 2) Дубли по координатам (lat, lon)
    by_coords = defaultdict(list)
    for i, r in enumerate(rows):
        if r["lat"] is not None and r["lon"] is not None:
            key = (round(r["lat"], 6), round(r["lon"], 6))
            by_coords[key].append((i + 2, r["name"], r["address"]))  # +2 = header + 0-based

    coord_dups = {k: v for k, v in by_coords.items() if len(v) > 1}
    print(f"Дубли по координатам (одинаковые lat,lon): {len(coord_dups)} групп")
    if coord_dups:
        n_show = 0
        for (lat, lon), items in sorted(coord_dups.items(), key=lambda x: -len(x[1]))[:15]:
            print(f"  ({lat}, {lon}): {len(items)} записей")
            for row_num, name, addr in items[:3]:
                print(f"    строка {row_num}: {name[:60]}...")
            if len(items) > 3:
                print(f"    ... и ещё {len(items) - 3}")
            n_show += 1
        if len(coord_dups) > 15:
            print(f"  ... и ещё {len(coord_dups) - 15} групп")
    total_dup_rows_coord = sum(len(v) for v in coord_dups.values())
    unique_by_coord = total - sum(len(v) - 1 for v in coord_dups.values())
    print(f"  Уникальных по координатам: ~{unique_by_coord}\n")

    # 3) Дубли по нормализованному названию
    by_name = defaultdict(list)
    for i, r in enumerate(rows):
        n = norm(r["name"])
        if n:
            by_name[n].append((i + 2, r["name"], r["address"], r["lat"], r["lon"]))

    name_dups = {k: v for k, v in by_name.items() if len(v) > 1}
    print(f"Дубли по названию (нормализованному): {len(name_dups)} групп")
    if name_dups:
        for name_norm, items in sorted(name_dups.items(), key=lambda x: -len(x[1]))[:10]:
            print(f"  \"{name_norm[:55]}...\": {len(items)} записей" if len(name_norm) > 55 else f"  \"{name_norm}\": {len(items)} записей")
            for row_num, name, addr, lat, lon in items[:2]:
                print(f"    строка {row_num}, coords {lat},{lon}")
        if len(name_dups) > 10:
            print(f"  ... и ещё {len(name_dups) - 10} групп")
    print()

    # 4) Дубли по адресу (нормализованному)
    by_addr = defaultdict(list)
    for i, r in enumerate(rows):
        a = norm(r["address"])
        if a and len(a) > 10:
            by_addr[a].append((i + 2, r["name"], r["address"]))

    addr_dups = {k: v for k, v in by_addr.items() if len(v) > 1}
    print(f"Дубли по адресу (нормализованному): {len(addr_dups)} групп")
    if addr_dups:
        for addr_norm, items in sorted(addr_dups.items(), key=lambda x: -len(x[1]))[:8]:
            print(f"  {len(items)} записей: {addr_norm[:70]}...")
        if len(addr_dups) > 8:
            print(f"  ... и ещё {len(addr_dups) - 8} групп")
    print()

    # 5) JSON — только количество и проверка на дубли по id
    if JSON_PATH.exists():
        data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
        print(f"Записей в khramy_dataset.json: {len(data)}")
        ids = [x.get("id") for x in data if "id" in x]
        if ids:
            from collections import Counter
            id_counts = Counter(ids)
            dup_ids = {k: c for k, c in id_counts.items() if c > 1}
            if dup_ids:
                print(f"  Дубли по id в JSON: {dup_ids}")
            else:
                print("  Дубли по id в JSON: нет")
    print("\n--- Итог ---")
    print(f"Строк в CSV: {total}")
    print(f"Групп с одинаковыми координатами: {len(coord_dups)} (затронуто строк: {total_dup_rows_coord})")
    print(f"Групп с одинаковым названием: {len(name_dups)}")
    print(f"Групп с одинаковым адресом: {len(addr_dups)}")


if __name__ == "__main__":
    main()
