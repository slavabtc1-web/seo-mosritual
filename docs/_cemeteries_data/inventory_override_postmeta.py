#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import subprocess
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path


DATE = "2026-03-04"
PATCH_PATH = Path("docs/_cemeteries_data/decisions/dataset_patch.json")
OUT_JSON = Path(f"docs/_cemeteries_data/reports/override_postmeta_inventory_{DATE}.json")
OUT_MD = Path(f"docs/_cemeteries_data/reports/override_postmeta_inventory_{DATE}.md")


SEM_PATTERNS = [
    r"addr",
    r"address",
    r"phone",
    r"tel",
    r"contact",
    r"lat",
    r"lng",
    r"lon",
    r"geo",
    r"coord",
    r"hour",
    r"time",
    r"work",
    r"metro",
    r"location",
]


@dataclass(frozen=True)
class MetaItem:
    meta_key: str
    meta_value: str


def wp_post_meta_list(wp_id: int) -> list[MetaItem]:
    raw = subprocess.check_output(
        ["wp", "post", "meta", "list", str(wp_id), "--format=json"],
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    data = json.loads(raw) if raw.strip() else []
    out: list[MetaItem] = []
    for row in data:
        if not isinstance(row, dict):
            continue
        k = str(row.get("meta_key") or "")
        v = str(row.get("meta_value") or "")
        if k:
            out.append(MetaItem(meta_key=k, meta_value=v))
    return out


def extract_override_wp_ids(patch: list[object]) -> list[int]:
    ids: list[int] = []
    for row in patch:
        if not isinstance(row, dict):
            continue
        rid = str(row.get("id") or "")
        if not rid.startswith("override-wp-"):
            continue
        tail = rid.replace("override-wp-", "").strip()
        if tail.isdigit():
            ids.append(int(tail))
    return ids


def main() -> None:
    if not PATCH_PATH.exists():
        raise SystemExit(f"Missing {PATCH_PATH}")
    patch = json.loads(PATCH_PATH.read_text(encoding="utf-8"))
    if not isinstance(patch, list):
        raise SystemExit("dataset_patch.json must be a JSON array")

    wp_ids = extract_override_wp_ids(patch)
    wp_ids = sorted(set(wp_ids))

    key_freq = Counter()
    key_to_values: dict[str, list[str]] = defaultdict(list)
    per_post: dict[str, dict[str, list[str]]] = {}
    failures: list[dict] = []

    sem_re = re.compile("(" + "|".join(SEM_PATTERNS) + ")", flags=re.I)

    for wp_id in wp_ids:
        try:
            items = wp_post_meta_list(wp_id)
        except subprocess.CalledProcessError as e:
            failures.append({"wp_id": wp_id, "reason": "wp_cli_failed", "details": str(e)})
            continue

        post_meta: dict[str, list[str]] = defaultdict(list)
        seen_keys = set()
        for it in items:
            post_meta[it.meta_key].append(it.meta_value)
            if it.meta_key not in seen_keys:
                key_freq[it.meta_key] += 1
                seen_keys.add(it.meta_key)
            # keep a few sample values per key globally
            if len(key_to_values[it.meta_key]) < 3:
                if it.meta_value not in key_to_values[it.meta_key]:
                    key_to_values[it.meta_key].append(it.meta_value)

        per_post[str(wp_id)] = dict(post_meta)

    all_keys = list(key_freq.keys())
    total_unique_keys = len(all_keys)

    semantic_keys = sorted([k for k in all_keys if sem_re.search(k)])
    semantic_examples = {k: key_to_values.get(k, [])[:3] for k in semantic_keys}

    top_keys = key_freq.most_common(80)

    report = {
        "date": DATE,
        "override_count": len(wp_ids),
        "wp_ids": wp_ids,
        "total_unique_meta_keys": total_unique_keys,
        "top_meta_keys_by_frequency": [{"meta_key": k, "wp_id_count": c} for k, c in top_keys],
        "semantic_key_patterns": SEM_PATTERNS,
        "semantic_keys": [{"meta_key": k, "wp_id_count": int(key_freq[k]), "examples": semantic_examples.get(k, [])} for k in semantic_keys],
        "matched_semantic_keys_count": len(semantic_keys),
        "failures": failures,
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    md_lines = []
    md_lines.append(f"# Override postmeta inventory ({DATE})")
    md_lines.append("")
    md_lines.append(f"- **override_count**: {len(wp_ids)}")
    md_lines.append(f"- **total_unique_meta_keys**: {total_unique_keys}")
    md_lines.append(f"- **matched_semantic_keys_count**: {len(semantic_keys)}")
    md_lines.append("")

    md_lines.append("## Top meta keys by frequency (how many wp_id contain the key)")
    md_lines.append("")
    for k, c in top_keys:
        md_lines.append(f"- `{k}`: {c}")

    md_lines.append("")
    md_lines.append("## Semantic keys (address/geo/phone/time/etc) + examples")
    md_lines.append("")
    if not semantic_keys:
        md_lines.append("_No semantic keys matched by patterns._")
    else:
        for k in semantic_keys:
            c = key_freq[k]
            ex = semantic_examples.get(k, [])
            md_lines.append(f"- `{k}`: {c}")
            for v in ex:
                vv = v.replace("\n", " ").strip()
                if len(vv) > 160:
                    vv = vv[:160] + "…"
                md_lines.append(f"  - `{vv}`")

    if failures:
        md_lines.append("")
        md_lines.append("## Failures")
        md_lines.append("")
        for f in failures:
            md_lines.append(f"- `{f.get('wp_id')}`: {f.get('reason')}")

    OUT_MD.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(json.dumps(
        {
            "override_count": len(wp_ids),
            "total_unique_meta_keys": total_unique_keys,
            "matched_semantic_keys_count": len(semantic_keys),
            "semantic_keys": semantic_keys,
            "failures_count": len(failures),
            "report_json": str(OUT_JSON),
            "report_md": str(OUT_MD),
        },
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    main()

