import csv
import json
import pathlib


SRC = pathlib.Path(r"C:\SEO\out\sinagogi_source.csv")
OUT = pathlib.Path(r"C:\SEO\out\sinagogi_dataset.json")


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
        # Keep map quality high: skip records without coordinates.
        if lat is None or lon is None:
            continue
        item = {
            "id": idx,
            "name": (r.get("name") or "").strip(),
            "type": (r.get("type") or "").strip(),
            "address": (r.get("address") or "").strip(),
            "region": (r.get("region") or "").strip(),
            "city": (r.get("city") or "").strip(),
            "metro": (r.get("metro") or "").strip(),
            "contacts": (r.get("contacts") or "").strip(),
            "workTime": (r.get("work_time") or "").strip(),
            "lat": lat,
            "lon": lon,
            "sourceUrl": (r.get("source_url") or "").strip(),
        }
        if not item["name"] or not item["address"]:
            continue
        items.append(item)
        idx += 1

    OUT.write_text(
        json.dumps(items, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    print(f"written={OUT} count={len(items)}")


if __name__ == "__main__":
    main()
