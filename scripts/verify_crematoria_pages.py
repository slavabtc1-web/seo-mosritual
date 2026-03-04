from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = ROOT_DIR / "out" / "pass2_crematoria_html"
CHECKLIST_PATH = ROOT_DIR / "templates" / "crematoria_page_checklist.json"
REPORT_PATH = ROOT_DIR / "out" / "crematoria_pages_validation_report.json"


def _count(pattern: str, text: str) -> int:
    return len(re.findall(pattern, text, flags=re.I))


def _validate_one(path: Path, checklist: dict[str, Any]) -> dict[str, Any]:
    html = path.read_text(encoding="utf-8", errors="ignore")
    required_counts = checklist.get("required_counts", {})
    required_order = checklist.get("required_order", [])

    checks: dict[str, bool] = {
        "h1_exact_1": _count(r"<h1[ >]", html) == int(required_counts.get("h1", 1)),
        "services_exact_1": _count(r'class="seo-services-links"', html) == int(required_counts.get("seo-services-links", 1)),
        "faq_exact_1": _count(r'class="seo-faq-bottom"', html) == int(required_counts.get("seo-faq-bottom", 1)),
        "faq_json_ld_exact_1": _count(r'type="application/ld\+json"', html) == int(required_counts.get("faq_json_ld", 1)),
        "nearby_headings_present": all(
            marker in html for marker in ("3 ближайших кладбища", "3 ближайших храма", "3 ближайших морга")
        ),
        "nearby_cards_min_9": _count(r"<article style=", html) >= 9,
    }

    # Order check: ensure each marker exists and positions are non-decreasing.
    last_pos = -1
    order_ok = True
    missing_markers: list[str] = []
    for marker in required_order:
        pos = html.find(f'class="{marker}"')
        if pos == -1:
            missing_markers.append(marker)
            order_ok = False
            continue
        if pos < last_pos:
            order_ok = False
        last_pos = max(last_pos, pos)
    checks["order_ok"] = order_ok

    passed = all(checks.values())
    return {
        "file": str(path),
        "passed": passed,
        "checks": checks,
        "missing_order_markers": missing_markers,
    }


def run(input_dir: Path, checklist_path: Path, report_path: Path) -> dict[str, Any]:
    checklist = json.loads(checklist_path.read_text(encoding="utf-8"))
    files = sorted(input_dir.glob("*.html"))
    results = [_validate_one(path, checklist) for path in files]
    passed = sum(1 for x in results if x.get("passed"))
    report = {
        "files_total": len(results),
        "files_passed": passed,
        "files_failed": len(results) - passed,
        "results": results,
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate generated crematoria pages against universal checklist")
    parser.add_argument("--input-dir", default=str(INPUT_DIR))
    parser.add_argument("--checklist", default=str(CHECKLIST_PATH))
    parser.add_argument("--report", default=str(REPORT_PATH))
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report = run(Path(args.input_dir), Path(args.checklist), Path(args.report))
    print(f"FILES_TOTAL={report['files_total']}")
    print(f"FILES_PASSED={report['files_passed']}")
    print(f"FILES_FAILED={report['files_failed']}")
    print(f"REPORT={Path(args.report)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
