#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import re
import subprocess
from difflib import SequenceMatcher
from pathlib import Path


DATE = "2026-03-03"
REPORTS = Path("docs/_cemeteries_data/reports")
DECISIONS = Path("docs/_cemeteries_data/decisions")

TRIAGE_PATH = REPORTS / f"unresolved_triage_{DATE}.json"
EXC_PROP_PATH = DECISIONS / f"exceptions_proposals_{DATE}.json"
V2_MAP_PATH = REPORTS / "map_dry_run_v2.json"
BASE_DATASET_PATH = Path("out/cemeteries_dataset.json")

OUT_CSV = REPORTS / f"review_queue_{DATE}.csv"
OUT_MD = REPORTS / f"review_queue_{DATE}.md"


def wp_text(args: list[str]) -> str:
    return subprocess.check_output(["wp", *args], text=True, encoding="utf-8", errors="replace")


def norm(s: str) -> str:
    s = (s or "").lower().strip()
    s = s.replace("ё", "е")
    s = re.sub(r"[\"'`.,:;!?()\[\]{}<>/\\|_+\-*]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def slug_tokens(slug: str) -> list[str]:
    return [t for t in (slug or "").lower().split("-") if len(t) >= 4 and t not in {"kladbishhe"}]


def extract_content_hints(html: str, slug: str) -> dict:
    txt = re.sub(r"<script[^>]*>.*?</script>", " ", html, flags=re.I | re.S)
    txt = re.sub(r"<style[^>]*>.*?</style>", " ", txt, flags=re.I | re.S)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = re.sub(r"\s+", " ", txt).strip()

    addr = ""
    for pat in [
        r"(?:Адрес|адрес|Местоположение|местоположение)\s*[:\-]\s*([^.]{8,260})",
        r"(?:Как добраться|как добраться)\s*[:\-]\s*([^.]{8,300})",
    ]:
        m = re.search(pat, txt)
        if m:
            addr = m.group(1).strip(" ,.;")
            break

    city = ""
    m_city = re.search(r"\bг\.\s*([А-Яа-яA-Za-z\-]{3,})", txt)
    if m_city:
        city = m_city.group(1)
    if not city:
        for t in slug_tokens(slug):
            if t in {"moskva", "moscow"}:
                city = "Москва"
                break

    phone = ""
    m_phone = re.search(r"(\+7|8)\s*\(?\d{3}\)?[\s\-]*\d{3}[\s\-]*\d{2}[\s\-]*\d{2}", txt)
    if m_phone:
        raw = m_phone.group(0)
        d = re.sub(r"\D", "", raw)
        if len(d) == 11:
            if d[0] == "8":
                d = "7" + d[1:]
            phone = f"+7 ({d[1:4]}) {d[4:7]}-{d[7:9]}-{d[9:11]}"

    lat = ""
    lon = ""
    mlat = re.search(r"(?:lat|latitude|широта)\s*[:= ]\s*(-?\d{1,2}\.\d+)", html, flags=re.I)
    mlon = re.search(r"(?:lng|lon|longitude|долгота)\s*[:= ]\s*(-?\d{1,3}\.\d+)", html, flags=re.I)
    if mlat:
        lat = mlat.group(1)
    if mlon:
        lon = mlon.group(1)
    coords = f"{lat},{lon}" if lat and lon else ""

    return {"addr_guess": addr, "city_guess": city, "phone_guess": phone, "coords_guess": coords}


def score_hint(slug: str, addr_guess: str, phone_guess: str, cand: dict) -> float:
    score = 0.0
    stoks = slug_tokens(slug)

    fields = " ".join(
        [
            str(cand.get("city") or ""),
            str(cand.get("region") or ""),
            str(cand.get("address") or ""),
        ]
    ).lower()
    if any(t in fields for t in stoks):
        score += 0.2

    if addr_guess and cand.get("address"):
        r = SequenceMatcher(None, norm(addr_guess), norm(str(cand.get("address") or ""))).ratio()
        if r >= 0.55:
            score += 0.2

    if phone_guess and cand.get("contacts"):
        if norm(phone_guess) == norm(str(cand.get("contacts") or "")):
            score += 0.1

    return round(score, 3)


def main() -> None:
    triage = json.loads(TRIAGE_PATH.read_text(encoding="utf-8"))
    exc_prop = json.loads(EXC_PROP_PATH.read_text(encoding="utf-8"))
    v2 = json.loads(V2_MAP_PATH.read_text(encoding="utf-8"))
    base_dataset = json.loads(BASE_DATASET_PATH.read_text(encoding="utf-8"))

    ds_map = {}
    for row in base_dataset:
        if isinstance(row, dict) and "id" in row:
            ds_map[str(row["id"])] = row

    needs_review_rows = exc_prop.get("needs_review", []) if isinstance(exc_prop, dict) else []
    ambiguous_ids = set(int(r["wp_id"]) for r in needs_review_rows if isinstance(r, dict) and "wp_id" in r)
    likely_skip_rows = [r for r in triage.get("items", []) if isinstance(r, dict) and r.get("category") == "likely_skip"]
    likely_skip_ids = set(int(r["wp_id"]) for r in likely_skip_rows)

    targets = {}
    for r in needs_review_rows:
        if isinstance(r, dict):
            targets[int(r["wp_id"])] = {
                "wp_id": int(r["wp_id"]),
                "wp_slug": str(r.get("wp_slug") or ""),
                "wp_title": str(r.get("wp_title") or ""),
                "category": "ambiguous_duplicate",
                "proposal_candidates": r.get("top_candidates", []),
            }
    for r in likely_skip_rows:
        wp_id = int(r["wp_id"])
        if wp_id not in targets:
            targets[wp_id] = {
                "wp_id": wp_id,
                "wp_slug": str(r.get("slug") or ""),
                "wp_title": str(r.get("title") or ""),
                "category": "likely_skip",
                "proposal_candidates": [],
            }

    # Map unmatched candidates from v2.
    v2_unmatched = {}
    for row in v2.get("unmatched", []):
        if isinstance(row, dict) and "wp_id" in row:
            v2_unmatched[int(row["wp_id"])] = row.get("candidates", [])

    queue = []
    for wp_id, item in sorted(targets.items()):
        slug = item["wp_slug"]
        title = item["wp_title"]
        category = item["category"]

        html = ""
        try:
            html = wp_text(["post", "get", str(wp_id), "--field=post_content"])
        except subprocess.CalledProcessError:
            html = ""
        hints = extract_content_hints(html, slug)

        candidate_ids = []
        if category == "ambiguous_duplicate":
            for c in (item.get("proposal_candidates") or []):
                ds_id = str(c.get("dataset_id") or "")
                if ds_id and ds_id in ds_map and not ds_id.startswith("override-wp-"):
                    candidate_ids.append(ds_id)
            for c in (v2_unmatched.get(wp_id) or []):
                ds_id = str(c.get("dataset_id") or "")
                if ds_id and ds_id in ds_map and not ds_id.startswith("override-wp-") and ds_id not in candidate_ids:
                    candidate_ids.append(ds_id)
            candidate_ids = candidate_ids[:5]
        else:
            # likely_skip: derive by name similarity on base dataset
            scored = []
            for ds_id, ds in ds_map.items():
                sim = SequenceMatcher(None, norm(title), norm(str(ds.get("name") or ""))).ratio()
                scored.append((sim, ds_id))
            candidate_ids = [ds_id for _, ds_id in sorted(scored, reverse=True)[:5]]

        candidates = []
        for ds_id in candidate_ids:
            ds = ds_map.get(ds_id, {})
            c = {
                "dataset_id": ds_id,
                "name": ds.get("name"),
                "city": ds.get("city"),
                "region": ds.get("region"),
                "address": ds.get("address"),
                "lat": ds.get("lat"),
                "lon": ds.get("lon"),
                "contacts": ds.get("contacts"),
            }
            c["hint"] = score_hint(slug, hints["addr_guess"], hints["phone_guess"], c)
            candidates.append(c)

        queue.append(
            {
                "wp_id": wp_id,
                "wp_slug": slug,
                "wp_title": title,
                "category": category,
                "addr_guess": hints["addr_guess"],
                "city_guess": hints["city_guess"],
                "phone_guess": hints["phone_guess"],
                "coords_guess": hints["coords_guess"],
                "notes": "",
                "candidates": candidates,
                "chosen_dataset_id": "",
                "decision": "",
            }
        )

    # CSV output
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    headers = [
        "wp_id",
        "wp_slug",
        "wp_title",
        "category",
        "addr_guess",
        "city_guess",
        "notes",
    ]
    for i in range(1, 6):
        headers.extend(
            [
                f"cand{i}_id",
                f"cand{i}_name",
                f"cand{i}_city",
                f"cand{i}_region",
                f"cand{i}_address",
                f"cand{i}_hint",
            ]
        )
    headers.extend(["chosen_dataset_id", "decision"])

    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=headers)
        w.writeheader()
        for row in queue:
            rec = {
                "wp_id": row["wp_id"],
                "wp_slug": row["wp_slug"],
                "wp_title": row["wp_title"],
                "category": row["category"],
                "addr_guess": row["addr_guess"],
                "city_guess": row["city_guess"],
                "notes": row["notes"],
                "chosen_dataset_id": "",
                "decision": "",
            }
            for idx in range(5):
                c = row["candidates"][idx] if idx < len(row["candidates"]) else {}
                n = idx + 1
                rec[f"cand{n}_id"] = c.get("dataset_id", "")
                rec[f"cand{n}_name"] = c.get("name", "")
                rec[f"cand{n}_city"] = c.get("city", "")
                rec[f"cand{n}_region"] = c.get("region", "")
                rec[f"cand{n}_address"] = c.get("address", "")
                rec[f"cand{n}_hint"] = c.get("hint", "")
            w.writerow(rec)

    # Markdown output
    lines = []
    lines.append(f"# Review Queue ({DATE})")
    lines.append("")
    lines.append(f"- Total rows: {len(queue)}")
    lines.append(f"- Ambiguous: {len(ambiguous_ids)}")
    lines.append(f"- Likely skip: {len(likely_skip_ids)}")
    lines.append("")
    for row in queue:
        lines.append(f"## `{row['wp_id']}` `{row['wp_slug']}`")
        lines.append(f"- **Title:** {row['wp_title']}")
        lines.append(f"- **Category:** {row['category']}")
        lines.append(f"- **Addr guess:** {row['addr_guess'] or '-'}")
        lines.append(f"- **City guess:** {row['city_guess'] or '-'}")
        lines.append(f"- **Phone guess:** {row['phone_guess'] or '-'}")
        lines.append(f"- **Coords guess:** {row['coords_guess'] or '-'}")
        lines.append("- **Candidates:**")
        if not row["candidates"]:
            lines.append("  - none")
        else:
            for c in row["candidates"]:
                lines.append(
                    f"  - `{c['dataset_id']}` {c.get('name') or ''} | {c.get('city') or '-'}, {c.get('region') or '-'} | {c.get('address') or '-'} | hint={c.get('hint')}"
                )
        lines.append("")
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")

    print(json.dumps({"review_queue_rows": len(queue)}, ensure_ascii=False, indent=2))
    print("TOP-10:")
    for row in queue[:10]:
        cand1 = row["candidates"][0] if row["candidates"] else {}
        print(
            f"{row['wp_id']} | {row['wp_slug']} | {row['category']} | cand1={cand1.get('dataset_id','')} | hint={cand1.get('hint','')}"
        )


if __name__ == "__main__":
    main()
