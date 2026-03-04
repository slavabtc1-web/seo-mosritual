#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import re
import subprocess
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Dict, List, Tuple


DATASET_PATH = Path("out/cemeteries_dataset.json")
REPORTS_DIR = Path("docs/_cemeteries_data/reports")
REPORT_JSON = REPORTS_DIR / "map_dry_run.json"
UNMATCHED_CSV = REPORTS_DIR / "unmatched.csv"
DUPLICATES_CSV = REPORTS_DIR / "duplicates.csv"
AKULOV_SLUG = "akulovskoe-kladbishhe"


def norm_text(value: str) -> str:
    s = (value or "").strip().lower()
    s = s.replace("ё", "е")
    s = s.replace("№", " ")
    s = s.replace("n", " ")
    s = s.replace("им.", "им ")
    s = s.replace("пос.", "пос ")
    s = re.sub(r"[\"'`.,:;!?()\[\]{}<>/\\|_+\-*]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def norm_text_wo_cemetery(value: str) -> str:
    s = norm_text(value)
    s = re.sub(r"\bкладбище\b", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def wp_post_list() -> List[dict]:
    cmd = [
        "wp",
        "post",
        "list",
        "--post_type=cemeteries",
        "--posts_per_page=400",
        "--format=json",
        "--fields=ID,post_title,post_name",
    ]
    raw = subprocess.check_output(cmd, text=True, encoding="utf-8", errors="replace")
    rows = json.loads(raw) if raw.strip() else []
    if not isinstance(rows, list):
        return []
    return rows


@dataclass
class DatasetRow:
    dataset_id: object
    name: str
    address: str
    norm: str
    norm_wo: str


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    dataset_raw = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    dataset: List[DatasetRow] = []
    for row in dataset_raw:
        name = str(row.get("name") or "")
        dataset.append(
            DatasetRow(
                dataset_id=row.get("id"),
                name=name,
                address=str(row.get("address") or ""),
                norm=norm_text(name),
                norm_wo=norm_text_wo_cemetery(name),
            )
        )

    posts = wp_post_list()

    dataset_by_exact: Dict[str, List[int]] = {}
    dataset_by_norm: Dict[str, List[int]] = {}
    dataset_by_norm_wo: Dict[str, List[int]] = {}
    for i, d in enumerate(dataset):
        dataset_by_exact.setdefault(d.name, []).append(i)
        dataset_by_norm.setdefault(d.norm, []).append(i)
        dataset_by_norm_wo.setdefault(d.norm_wo, []).append(i)

    matched: List[dict] = []
    unmatched: List[dict] = []
    duplicates: List[dict] = []

    exact_count = 0
    normalized_count = 0

    wp_to_candidates: Dict[int, List[int]] = {}

    for p in posts:
        wp_id = int(p.get("ID"))
        title = str(p.get("post_title") or "")
        slug = str(p.get("post_name") or "")

        exact_idx = dataset_by_exact.get(title, [])
        norm = norm_text(title)
        norm_wo = norm_text_wo_cemetery(title)
        norm_idx = dataset_by_norm.get(norm, [])
        norm_wo_idx = dataset_by_norm_wo.get(norm_wo, [])

        chosen_idx = None
        method = None

        if len(exact_idx) == 1:
            chosen_idx = exact_idx[0]
            method = "exact"
            exact_count += 1
        else:
            merged = sorted(set(norm_idx + norm_wo_idx))
            if len(merged) == 1:
                chosen_idx = merged[0]
                method = "normalized"
                normalized_count += 1
            elif len(merged) > 1:
                duplicates.append(
                    {
                        "type": "ambiguous_wp_to_dataset",
                        "wp_id": wp_id,
                        "post_name": slug,
                        "post_title": title,
                        "candidate_dataset_ids": [dataset[i].dataset_id for i in merged],
                        "candidate_dataset_names": [dataset[i].name for i in merged],
                    }
                )

        if chosen_idx is not None:
            d = dataset[chosen_idx]
            matched.append(
                {
                    "wp_id": wp_id,
                    "post_name": slug,
                    "post_title": title,
                    "dataset_id": d.dataset_id,
                    "dataset_name": d.name,
                    "method": method,
                }
            )
            wp_to_candidates[wp_id] = [chosen_idx]
        else:
            # Build candidate suggestions for review.
            scored: List[Tuple[float, DatasetRow]] = []
            for d in dataset:
                score = SequenceMatcher(None, norm, d.norm).ratio()
                scored.append((score, d))
            top = sorted(scored, key=lambda x: x[0], reverse=True)[:10]
            candidates = [
                {
                    "dataset_id": t.dataset_id,
                    "dataset_name": t.name,
                    "score": round(s, 4),
                }
                for s, t in top
            ]
            unmatched.append(
                {
                    "wp_id": wp_id,
                    "post_name": slug,
                    "post_title": title,
                    "candidates": candidates,
                }
            )

    # Dataset reused by multiple WP posts.
    dataset_to_wp: Dict[object, List[dict]] = {}
    for m in matched:
        dataset_to_wp.setdefault(m["dataset_id"], []).append(m)
    for ds_id, rows in dataset_to_wp.items():
        if len(rows) > 1:
            duplicates.append(
                {
                    "type": "dataset_id_reused_by_multiple_wp",
                    "dataset_id": ds_id,
                    "rows": rows,
                }
            )

    akul_post = next((p for p in posts if str(p.get("post_name") or "") == AKULOV_SLUG), None)
    akul_hits = [
        d for d in dataset if re.search(r"акулов", d.name, flags=re.IGNORECASE)
    ]
    akul_block = {
        "wp_id": int(akul_post["ID"]) if akul_post else None,
        "wp_title": str(akul_post.get("post_title") or "") if akul_post else None,
        "wp_slug": AKULOV_SLUG,
        "dataset_hits_by_substring_akulov": len(akul_hits),
        "note": "dataset_missing_record" if len(akul_hits) == 0 else "dataset_present_name_mismatch",
    }

    report = {
        "dataset_total": len(dataset),
        "wp_total": len(posts),
        "matched_total": len(matched),
        "matched_exact_count": exact_count,
        "matched_normalized_count": normalized_count,
        "unmatched_count": len(unmatched),
        "duplicates_count": len(duplicates),
        "akulovskoe": akul_block,
        "matched": matched,
        "unmatched": unmatched,
        "duplicates": duplicates,
    }
    REPORT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    with UNMATCHED_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["wp_id", "post_name", "post_title", "top_candidate_1", "top_candidate_2", "top_candidate_3"])
        for row in unmatched:
            tops = row.get("candidates", [])[:3]
            fmt = [f'{c["dataset_id"]}|{c["dataset_name"]}|{c["score"]}' for c in tops]
            while len(fmt) < 3:
                fmt.append("")
            w.writerow([row["wp_id"], row["post_name"], row["post_title"], fmt[0], fmt[1], fmt[2]])

    with DUPLICATES_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["type", "key", "details_json"])
        for d in duplicates:
            key = d.get("dataset_id") or d.get("wp_id") or ""
            w.writerow([d.get("type", ""), key, json.dumps(d, ensure_ascii=False)])

    print(
        json.dumps(
            {
                "dataset_total": len(dataset),
                "wp_total": len(posts),
                "matched_total": len(matched),
                "matched_exact_count": exact_count,
                "matched_normalized_count": normalized_count,
                "unmatched_count": len(unmatched),
                "duplicates_count": len(duplicates),
                "akulovskoe": akul_block,
                "report_json": str(REPORT_JSON),
                "unmatched_csv": str(UNMATCHED_CSV),
                "duplicates_csv": str(DUPLICATES_CSV),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
