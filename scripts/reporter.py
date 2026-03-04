from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from config import REPORTS_DIR


def _stats(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"total": 0, "avg_before": 0, "avg_after": 0, "pct_ge_97": 0.0}
    before = [int(r.get("score_before") or 0) for r in rows]
    after = [int(r.get("score_after") or 0) for r in rows]
    ge97 = sum(1 for x in after if x >= 97)
    return {
        "total": len(rows),
        "avg_before": round(sum(before) / len(before), 2),
        "avg_after": round(sum(after) / len(after), 2),
        "pct_ge_97": round((ge97 * 100.0) / len(after), 2),
    }


def save_report(rows: list[dict[str, Any]], filename_prefix: str = "report") -> tuple[Path, Path]:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    data = {
        "summary": _stats(rows),
        "pages": rows,
    }
    json_path = REPORTS_DIR / f"{filename_prefix}.json"
    html_path = REPORTS_DIR / f"{filename_prefix}.html"

    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "<html><head><meta charset='utf-8'><title>Cemeteries SEO Report</title></head><body>",
        "<h1>Cemeteries SEO Report</h1>",
        f"<p>Total: {data['summary']['total']}, Avg before: {data['summary']['avg_before']}, Avg after: {data['summary']['avg_after']}, %>=97: {data['summary']['pct_ge_97']}</p>",
        "<table border='1' cellpadding='6' cellspacing='0'>",
        "<tr><th>Slug</th><th>Score before</th><th>Score after</th><th>Status</th><th>Attempts</th><th>Model</th><th>Changed blocks</th><th>Created from scratch</th></tr>",
    ]
    for row in rows:
        changed = ", ".join(row.get("changed_blocks") or [])
        lines.append(
            "<tr>"
            f"<td>{row.get('slug','')}</td>"
            f"<td>{row.get('score_before',0)}</td>"
            f"<td>{row.get('score_after',0)}</td>"
            f"<td>{row.get('status','')}</td>"
            f"<td>{row.get('attempts',0)}</td>"
            f"<td>{row.get('model','')}</td>"
            f"<td>{changed}</td>"
            f"<td>{'yes' if row.get('created_from_scratch') else 'no'}</td>"
            "</tr>"
        )
    lines.append("</table></body></html>")
    html_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return json_path, html_path
