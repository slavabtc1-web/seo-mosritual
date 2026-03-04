from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CSV = ROOT_DIR / "docs" / "seo" / "crematoria" / "crematoria_nearby_map.csv"
DEFAULT_JSON = ROOT_DIR / "out" / "crematoria_nearby_mapping.json"
DEFAULT_REPORT = ROOT_DIR / "out" / "crematoria_nearby_coverage_report.json"

ALLOWED_TYPES = {"cemetery", "temple", "morgue"}
REQUIRED_PER_TYPE = 3


def _as_number(value: str) -> float | None:
    raw = (value or "").strip().replace(",", ".")
    if not raw:
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def _load_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"CSV not found: {path}")
    rows = list(csv.DictReader(path.open("r", encoding="utf-8-sig", newline="")))
    if not rows:
        return []
    expected = {
        "crematorium_slug",
        "entity_type",
        "entity_slug",
        "title",
        "url",
        "thumb",
        "minutes",
        "km",
        "source",
        "last_verified_at",
    }
    missing = sorted(expected.difference(rows[0].keys()))
    if missing:
        raise RuntimeError(f"CSV misses required columns: {', '.join(missing)}")
    return rows


def _build_mapping(rows: list[dict[str, str]]) -> tuple[dict[str, Any], dict[str, Any]]:
    mapping: dict[str, Any] = {}
    errors: list[str] = []
    grouped: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))

    for idx, row in enumerate(rows, start=2):
        crematorium_slug = (row.get("crematorium_slug") or "").strip()
        entity_type = (row.get("entity_type") or "").strip().lower()
        if not crematorium_slug:
            errors.append(f"Row {idx}: crematorium_slug is empty")
            continue
        if entity_type not in ALLOWED_TYPES:
            errors.append(f"Row {idx}: invalid entity_type '{entity_type}'")
            continue

        entry = {
            "slug": (row.get("entity_slug") or "").strip(),
            "title": (row.get("title") or "").strip(),
            "url": (row.get("url") or "").strip(),
            "thumb": (row.get("thumb") or "").strip(),
            "minutes": _as_number(row.get("minutes") or ""),
            "km": _as_number(row.get("km") or ""),
            "source": (row.get("source") or "").strip(),
            "last_verified_at": (row.get("last_verified_at") or "").strip(),
        }
        grouped[crematorium_slug][entity_type].append(entry)

    complete_count = 0
    coverage: dict[str, Any] = {}
    for slug, by_type in sorted(grouped.items()):
        item = {
            "cemeteries": by_type.get("cemetery", [])[:REQUIRED_PER_TYPE],
            "temples": by_type.get("temple", [])[:REQUIRED_PER_TYPE],
            "morgues": by_type.get("morgue", [])[:REQUIRED_PER_TYPE],
        }
        mapping[slug] = item
        counts = {
            "cemeteries": len(item["cemeteries"]),
            "temples": len(item["temples"]),
            "morgues": len(item["morgues"]),
        }
        complete = all(v >= REQUIRED_PER_TYPE for v in counts.values())
        if complete:
            complete_count += 1
        coverage[slug] = {"counts": counts, "complete_3x3x3": complete}

    report = {
        "rows_total": len(rows),
        "slugs_total": len(mapping),
        "slugs_complete_3x3x3": complete_count,
        "errors": errors,
        "coverage": coverage,
    }
    return mapping, report


def run(input_csv: Path, output_json: Path, output_report: Path) -> None:
    rows = _load_rows(input_csv)
    mapping, report = _build_mapping(rows)
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_report.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(mapping, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    output_report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"MAPPING_JSON={output_json}")
    print(f"COVERAGE_REPORT={output_report}")
    print(f"SLUGS_TOTAL={report['slugs_total']}")
    print(f"SLUGS_COMPLETE_3x3x3={report['slugs_complete_3x3x3']}")
    print(f"ERRORS={len(report['errors'])}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build 3x3x3 nearby mapping for crematorium pages")
    parser.add_argument("--input-csv", default=str(DEFAULT_CSV))
    parser.add_argument("--output-json", default=str(DEFAULT_JSON))
    parser.add_argument("--output-report", default=str(DEFAULT_REPORT))
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    run(Path(args.input_csv), Path(args.output_json), Path(args.output_report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
