import hashlib
import json
from pathlib import Path


ROOT = Path("/home/s/slavab1j/mosritual.net/public_html/cemetery_data")
DATA_PATH = ROOT / "json" / "data.json"
OUT_PATH = ROOT / "tmp" / "lot_first330_offline_dups_report.json"


def sha1_file(path: Path) -> str:
    h = hashlib.sha1()
    with path.open("rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def main():
    payload = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    lot_ids = [int(x["id"]) for x in payload.get("list", [])[:330] if isinstance(x, dict) and x.get("id")]

    rows = []
    missing_json_or_invalid = 0
    for lot_id in lot_ids:
        json_path = ROOT / "json" / f"{lot_id}.json"
        if not json_path.exists():
            missing_json_or_invalid += 1
            continue

        try:
            lot_json = json.loads(json_path.read_text(encoding="utf-8"))
        except Exception:
            missing_json_or_invalid += 1
            continue

        photos = lot_json.get("photos") if isinstance(lot_json, dict) else None
        if not isinstance(photos, list):
            missing_json_or_invalid += 1
            continue

        for i in range(3):
            if i >= len(photos) or not isinstance(photos[i], dict):
                continue
            sc_id = photos[i].get("typeId")
            if not sc_id:
                continue
            img_path = ROOT / "images" / f"{lot_id}_{int(sc_id)}.jpg"
            if not img_path.exists():
                continue
            try:
                digest = sha1_file(img_path)
            except Exception:
                continue
            rows.append({"lot_id": lot_id, "key": i + 1, "sha1": digest, "path": str(img_path)})

    hash_map = {}
    for row in rows:
        hash_map.setdefault(row["sha1"], []).append(f"{row['lot_id']}:{row['key']}")

    duplicates = {h: refs for h, refs in hash_map.items() if len(refs) > 1}

    report = {
        "lots_target": 330,
        "lots_loaded": len(lot_ids),
        "rows_hashed": len(rows),
        "missing_json_or_invalid": missing_json_or_invalid,
        "unique_hashes": len(hash_map),
        "duplicate_groups": len(duplicates),
        "duplicate_refs_total": sum(len(v) for v in duplicates.values()),
        "duplicates": duplicates,
    }
    OUT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
