import json
import pathlib
from collections import defaultdict


SRC = pathlib.Path(r"c:\SEO\out\moscow_metro_raw.json")
OUT = pathlib.Path(r"c:\SEO\out\moscow_metro_catalog.json")


def main() -> None:
    raw = json.loads(SRC.read_text(encoding="utf-8"))
    by_name = defaultdict(lambda: {"name": "", "lines": []})

    for row in raw:
        name = (row.get("name") or "").strip()
        line = (row.get("line") or "").strip()
        color = (row.get("hex") or "#9CA3AF").strip()
        if not name or not line:
            continue
        rec = by_name[name]
        rec["name"] = name
        exists = any(x["line"] == line for x in rec["lines"])
        if not exists:
            rec["lines"].append({"line": line, "color": color})

    result = sorted(by_name.values(), key=lambda x: x["name"])
    OUT.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"written={OUT} count={len(result)}")


if __name__ == "__main__":
    main()

