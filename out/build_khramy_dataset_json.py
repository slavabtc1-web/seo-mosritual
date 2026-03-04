import csv
import json
import pathlib


SRC = pathlib.Path(r"C:\SEO\out\religion_28022026_churches_moscow_mo_final.csv")
OUT = pathlib.Path(r"C:\SEO\out\khramy_dataset.json")


def to_float(value: str):
    raw = (value or "").strip().replace(",", ".")
    if not raw:
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def main() -> None:
    rows = list(csv.DictReader(SRC.open("r", encoding="utf-8-sig", newline="")))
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
                "name": (r.get("name") or "").strip(),
                "type": (r.get("type") or "").strip(),
                "address": (r.get("address") or "").strip(),
                "region": (r.get("region") or "").strip(),
                "city": (r.get("city") or "").strip(),
                "metro": (r.get("transport") or "").strip(),
                "contacts": (r.get("contacts") or "").strip(),
                "workTime": (r.get("work_time") or "").strip(),
                "lat": lat,
                "lon": lon,
            }
        )
        idx += 1

    OUT.write_text(json.dumps(items, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"written={OUT} count={len(items)}")


if __name__ == "__main__":
    main()

