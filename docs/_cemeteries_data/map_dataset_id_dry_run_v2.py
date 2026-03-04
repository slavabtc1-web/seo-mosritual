#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import re
import subprocess
from dataclasses import dataclass
from difflib import SequenceMatcher
from html import unescape
from pathlib import Path
from typing import Dict, List, Tuple


DATASET_PATH = Path("out/cemeteries_dataset.json")
REPORTS_DIR = Path("docs/_cemeteries_data/reports")
REPORT_JSON = REPORTS_DIR / "map_dry_run_v2.json"
UNMATCHED_CSV = REPORTS_DIR / "unmatched_v2.csv"
DUPLICATES_CSV = REPORTS_DIR / "duplicates_v2.csv"
EXCLUDED_CSV = REPORTS_DIR / "excluded_v2.csv"
AKULOV_SLUG = "akulovskoe-kladbishhe"

STOP_WORDS = {
    "кладбище",
    "город",
    "городское",
    "область",
    "район",
    "поселок",
    "пос",
    "деревня",
    "улица",
    "ул",
    "дом",
    "д",
    "корпус",
    "микрорайон",
    "московская",
    "москва",
}


def run_wp_json(args: List[str]) -> object:
    raw = subprocess.check_output(["wp", *args], text=True, encoding="utf-8", errors="replace")
    return json.loads(raw) if raw.strip() else []


def run_wp_text(args: List[str]) -> str:
    return subprocess.check_output(["wp", *args], text=True, encoding="utf-8", errors="replace")


def translit_ru_to_lat(s: str) -> str:
    m = {
        "а": "a",
        "б": "b",
        "в": "v",
        "г": "g",
        "д": "d",
        "е": "e",
        "ё": "e",
        "ж": "zh",
        "з": "z",
        "и": "i",
        "й": "y",
        "к": "k",
        "л": "l",
        "м": "m",
        "н": "n",
        "о": "o",
        "п": "p",
        "р": "r",
        "с": "s",
        "т": "t",
        "у": "u",
        "ф": "f",
        "х": "h",
        "ц": "ts",
        "ч": "ch",
        "ш": "sh",
        "щ": "sch",
        "ъ": "",
        "ы": "y",
        "ь": "",
        "э": "e",
        "ю": "yu",
        "я": "ya",
    }
    out = []
    for ch in (s or "").lower():
        out.append(m.get(ch, ch))
    return "".join(out)


def norm_text(value: str) -> str:
    s = (value or "").strip().lower()
    s = s.replace("ё", "е")
    s = s.replace("№", " ")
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


def tokenize_words(value: str) -> List[str]:
    parts = re.findall(r"[a-zA-Zа-яА-Я0-9]+", value.lower())
    out = []
    for p in parts:
        if len(p) < 4:
            continue
        if p in STOP_WORDS:
            continue
        out.append(p)
    return out


def strip_html(html: str) -> str:
    text = re.sub(r"<script[^>]*>.*?</script>", " ", html, flags=re.I | re.S)
    text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def extract_address_from_content(html: str) -> str:
    if not html:
        return ""
    text = strip_html(html)
    patterns = [
        r"(?:адрес|местоположение)\s*[:\-]\s*([^.]{8,200})",
        r"(?:как добраться)\s*[:\-]\s*([^.]{8,240})",
    ]
    for pat in patterns:
        m = re.search(pat, text, flags=re.I)
        if m:
            return m.group(1).strip(" .;,-")
    return ""


def is_excluded_post(post_name: str, post_title: str) -> Tuple[bool, str]:
    slug = (post_name or "").strip().lower()
    title = (post_title or "").strip().lower()
    if slug == "kladbishhe":
        return True, "slug_kladbishhe"
    if "кладбища москвы" in title:
        return True, "title_contains_кладбища_москвы"
    return False, ""


@dataclass
class DatasetRow:
    dataset_id: object
    name: str
    address: str
    city: str
    region: str
    norm: str
    norm_wo: str
    sig_tokens_lat: set


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    dataset_raw = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    dataset: List[DatasetRow] = []

    for row in dataset_raw:
        name = str(row.get("name") or "")
        address = str(row.get("address") or "")
        city = str(row.get("city") or "")
        region = str(row.get("region") or "")
        sig_src = " ".join([city, region, address])
        sig_tokens = tokenize_words(sig_src)
        sig_tokens_lat = {translit_ru_to_lat(t) for t in sig_tokens}
        dataset.append(
            DatasetRow(
                dataset_id=row.get("id"),
                name=name,
                address=address,
                city=city,
                region=region,
                norm=norm_text(name),
                norm_wo=norm_text_wo_cemetery(name),
                sig_tokens_lat=sig_tokens_lat,
            )
        )

    posts_raw = run_wp_json(
        [
            "post",
            "list",
            "--post_type=cemeteries",
            "--post_status=publish",
            "--posts_per_page=500",
            "--format=json",
            "--fields=ID,post_title,post_name",
        ]
    )
    posts_all = posts_raw if isinstance(posts_raw, list) else []

    excluded = []
    posts = []
    for p in posts_all:
        wp_id = int(p.get("ID"))
        slug = str(p.get("post_name") or "")
        title = str(p.get("post_title") or "")
        is_exc, reason = is_excluded_post(slug, title)
        if is_exc:
            excluded.append({"wp_id": wp_id, "post_name": slug, "post_title": title, "reason": reason})
        else:
            posts.append({"wp_id": wp_id, "post_name": slug, "post_title": title})

    ds_exact: Dict[str, List[int]] = {}
    ds_norm: Dict[str, List[int]] = {}
    ds_norm_wo: Dict[str, List[int]] = {}
    for i, d in enumerate(dataset):
        ds_exact.setdefault(d.name, []).append(i)
        ds_norm.setdefault(d.norm, []).append(i)
        ds_norm_wo.setdefault(d.norm_wo, []).append(i)

    matched = []
    unresolved = []
    duplicates = []
    matched_exact = 0
    matched_norm = 0
    matched_dis = 0

    # phase 1: deterministic exact/normalized
    for p in posts:
        wp_id = p["wp_id"]
        title = p["post_title"]
        slug = p["post_name"]

        ex = ds_exact.get(title, [])
        if len(ex) == 1:
            d = dataset[ex[0]]
            matched.append(
                {
                    "wp_id": wp_id,
                    "post_name": slug,
                    "post_title": title,
                    "dataset_id": d.dataset_id,
                    "dataset_name": d.name,
                    "method": "exact",
                }
            )
            matched_exact += 1
            continue

        norm = norm_text(title)
        norm_wo = norm_text_wo_cemetery(title)
        merged = sorted(set(ds_norm.get(norm, []) + ds_norm_wo.get(norm_wo, [])))

        if len(merged) == 1:
            d = dataset[merged[0]]
            matched.append(
                {
                    "wp_id": wp_id,
                    "post_name": slug,
                    "post_title": title,
                    "dataset_id": d.dataset_id,
                    "dataset_name": d.name,
                    "method": "normalized",
                }
            )
            matched_norm += 1
        else:
            unresolved.append({"wp_id": wp_id, "post_name": slug, "post_title": title})

    # phase 2: disambiguation for unresolved
    post_content_cache: Dict[int, str] = {}
    for row in unresolved:
        wp_id = row["wp_id"]
        post_content_cache[wp_id] = run_wp_text(["post", "get", str(wp_id), "--field=post_content"])

    unmatched = []
    for row in unresolved:
        wp_id = row["wp_id"]
        slug = row["post_name"]
        title = row["post_title"]
        slug_tokens = [t for t in slug.lower().split("-") if t and len(t) >= 3]
        content_address = extract_address_from_content(post_content_cache.get(wp_id, ""))
        title_norm = norm_text(title)

        scored: List[dict] = []
        for d in dataset:
            name_sim = SequenceMatcher(None, title_norm, d.norm).ratio()
            if content_address:
                address_sim = SequenceMatcher(
                    None, norm_text(content_address), norm_text(d.address)
                ).ratio()
            else:
                address_sim = 0.0

            slug_bonus = 0.0
            for tok in slug_tokens:
                if tok in d.sig_tokens_lat:
                    slug_bonus = 1.0
                    break

            total = 0.65 * name_sim + 0.25 * address_sim + 0.10 * slug_bonus
            scored.append(
                {
                    "dataset_id": d.dataset_id,
                    "dataset_name": d.name,
                    "name_sim": round(name_sim, 4),
                    "address_sim": round(address_sim, 4),
                    "slug_bonus": round(slug_bonus, 4),
                    "total_score": round(total, 4),
                }
            )

        scored = sorted(scored, key=lambda x: x["total_score"], reverse=True)
        top10 = scored[:10]
        best = top10[0]
        second = top10[1] if len(top10) > 1 else None
        margin = best["total_score"] - (second["total_score"] if second else 0.0)

        if second is not None and margin < 0.08:
            unmatched.append(
                {
                    "wp_id": wp_id,
                    "post_name": slug,
                    "post_title": title,
                    "content_address": content_address,
                    "candidates": top10,
                    "reason": f"low_margin_{round(margin,4)}",
                }
            )
        else:
            matched.append(
                {
                    "wp_id": wp_id,
                    "post_name": slug,
                    "post_title": title,
                    "dataset_id": best["dataset_id"],
                    "dataset_name": best["dataset_name"],
                    "method": "disambiguated",
                    "best_score": best["total_score"],
                    "margin": round(margin, 4),
                }
            )
            matched_dis += 1

    # duplicates checks
    ds_to_rows: Dict[object, List[dict]] = {}
    for m in matched:
        ds_to_rows.setdefault(m["dataset_id"], []).append(m)
    for ds_id, rows in ds_to_rows.items():
        if len(rows) > 1:
            duplicates.append(
                {
                    "type": "dataset_id_reused_by_multiple_wp",
                    "dataset_id": ds_id,
                    "wp_ids": [r["wp_id"] for r in rows],
                    "wp_titles": [r["post_title"] for r in rows],
                }
            )

    akul_post = next((p for p in posts_all if str(p.get("post_name") or "") == AKULOV_SLUG), None)
    akul_hits = [
        d
        for d in dataset
        if ("акулов" in d.name.lower()) or ("akulov" in translit_ru_to_lat(d.name.lower()))
    ]
    akul_block = {
        "wp_id": int(akul_post["ID"]) if akul_post else None,
        "wp_title": str(akul_post.get("post_title") or "") if akul_post else None,
        "wp_slug": AKULOV_SLUG,
        "dataset_hits_by_substring_akulov": len(akul_hits),
        "note": "dataset_missing_record" if len(akul_hits) == 0 else "dataset_present_name_mismatch",
    }

    report = {
        "summary": {
            "dataset_total": len(dataset),
            "wp_total_publish": len(posts_all),
            "wp_excluded": len(excluded),
            "wp_used": len(posts),
            "matched_exact": matched_exact,
            "matched_norm": matched_norm,
            "matched_disambiguated": matched_dis,
            "unmatched": len(unmatched),
            "duplicates": len(duplicates),
        },
        "akulovskoe": akul_block,
        "matched": matched,
        "unmatched": unmatched,
        "duplicates": duplicates,
        "excluded": excluded,
    }
    REPORT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    with UNMATCHED_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "wp_id",
                "post_name",
                "post_title",
                "reason",
                "content_address",
                "top_candidate_1",
                "top_candidate_2",
                "top_candidate_3",
            ]
        )
        for row in unmatched:
            cands = row.get("candidates", [])[:3]
            out = [
                f'{c["dataset_id"]}|{c["dataset_name"]}|name={c["name_sim"]}|addr={c["address_sim"]}|slug={c["slug_bonus"]}|total={c["total_score"]}'
                for c in cands
            ]
            while len(out) < 3:
                out.append("")
            w.writerow(
                [
                    row["wp_id"],
                    row["post_name"],
                    row["post_title"],
                    row["reason"],
                    row.get("content_address", ""),
                    out[0],
                    out[1],
                    out[2],
                ]
            )

    with DUPLICATES_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dataset_id", "wp_ids", "wp_titles"])
        for d in duplicates:
            w.writerow(
                [
                    d.get("dataset_id", ""),
                    "|".join(str(x) for x in d.get("wp_ids", [])),
                    " | ".join(d.get("wp_titles", [])),
                ]
            )

    with EXCLUDED_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["wp_id", "post_name", "post_title", "reason"])
        for row in excluded:
            w.writerow([row["wp_id"], row["post_name"], row["post_title"], row["reason"]])

    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    print(json.dumps({"akulovskoe": akul_block}, ensure_ascii=False, indent=2))
    print(str(REPORT_JSON))
    print(str(UNMATCHED_CSV))
    print(str(DUPLICATES_CSV))
    print(str(EXCLUDED_CSV))


if __name__ == "__main__":
    main()
