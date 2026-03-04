#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path


DATE = "2026-03-03"
TRIAGE_JSON = Path(f"docs/_cemeteries_data/reports/unresolved_triage_{DATE}.json")
DUP_CSV = Path("docs/_cemeteries_data/reports/duplicates_v2.csv")

PATCH_OUT = Path(f"docs/_cemeteries_data/decisions/patch_proposals_{DATE}.json")
EXC_OUT = Path(f"docs/_cemeteries_data/decisions/exceptions_proposals_{DATE}.json")
SKIP_OUT = Path(f"docs/_cemeteries_data/decisions/skip_proposals_{DATE}.json")


def wp_text(args: list[str]) -> str:
    return subprocess.check_output(["wp", *args], text=True, encoding="utf-8", errors="replace")


def extract_from_content(html: str) -> dict:
    txt = re.sub(r"<script[^>]*>.*?</script>", " ", html, flags=re.I | re.S)
    txt = re.sub(r"<style[^>]*>.*?</style>", " ", txt, flags=re.I | re.S)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = re.sub(r"\s+", " ", txt).strip()

    address = None
    for pat in [
        r"(?:Адрес|адрес|Местоположение|местоположение)\s*[:\-]\s*([^.]{8,240})",
        r"(?:Как добраться|как добраться)\s*[:\-]\s*([^.]{8,260})",
    ]:
        m = re.search(pat, txt)
        if m:
            address = m.group(1).strip(" ,.;")
            break

    work_time = None
    for pat in [
        r"(?:Режим|режим|Время работы|время работы|График|график)\s*[:\-]\s*([^.]{4,120})",
    ]:
        m = re.search(pat, txt)
        if m:
            work_time = m.group(1).strip(" ,.;")
            break

    phone = None
    m_phone = re.search(r"(\+7|8)\s*\(?\d{3}\)?[\s\-]*\d{3}[\s\-]*\d{2}[\s\-]*\d{2}", txt)
    if m_phone:
        raw = m_phone.group(0)
        digits = re.sub(r"\D", "", raw)
        if len(digits) == 11:
            if digits[0] == "8":
                digits = "7" + digits[1:]
            phone = f"+7 ({digits[1:4]}) {digits[4:7]}-{digits[7:9]}-{digits[9:11]}"

    lat = None
    lon = None
    mlat = re.search(r"(?:lat|latitude|широта)\s*[:= ]\s*(-?\d{1,2}\.\d+)", html, flags=re.I)
    mlon = re.search(r"(?:lng|lon|longitude|долгота)\s*[:= ]\s*(-?\d{1,3}\.\d+)", html, flags=re.I)
    if mlat:
        lat = mlat.group(1)
    if mlon:
        lon = mlon.group(1)

    city = None
    region = None
    if address:
        a_low = address.lower()
        if "москва" in a_low:
            city = "Москва"
        if "московская область" in a_low:
            region = "Московская область"

    return {
        "address": address,
        "contacts": phone,
        "workTime": work_time,
        "lat": lat,
        "lon": lon,
        "city": city,
        "region": region,
    }


def load_duplicate_dataset_ids() -> set[str]:
    if not DUP_CSV.exists():
        return set()
    lines = DUP_CSV.read_text(encoding="utf-8", errors="replace").splitlines()[1:]
    out = set()
    for ln in lines:
        if not ln.strip():
            continue
        ds = ln.split(",", 1)[0].strip()
        if ds:
            out.add(ds)
    return out


def main() -> None:
    triage = json.loads(TRIAGE_JSON.read_text(encoding="utf-8"))
    items = triage.get("items", [])
    duplicate_dataset_ids = load_duplicate_dataset_ids()

    patch_proposals = []
    exceptions_auto_ok = []
    exceptions_needs_review = []
    skip_proposals = []

    for row in items:
        wp_id = int(row["wp_id"])
        slug = str(row["slug"])
        title = str(row["title"])
        category = str(row["category"])
        notes = str(row.get("notes", ""))

        if category == "missing_in_dataset":
            try:
                content = wp_text(["post", "get", str(wp_id), "--field=post_content"])
            except subprocess.CalledProcessError:
                content = ""
            extracted = extract_from_content(content)
            needs = []
            if not extracted["address"]:
                needs.append("needs_address")
            if not extracted["workTime"]:
                needs.append("needs_worktime")
            if not extracted["contacts"]:
                needs.append("needs_contacts")
            if not (extracted["lat"] and extracted["lon"]):
                needs.append("needs_geo")

            patch_proposals.append(
                {
                    "id": f"override-wp-{wp_id}",
                    "name": title,
                    "address": extracted["address"],
                    "contacts": extracted["contacts"],
                    "workTime": extracted["workTime"],
                    "lat": extracted["lat"],
                    "lon": extracted["lon"],
                    "region": extracted["region"],
                    "city": extracted["city"],
                    "metro": None,
                    "metroTimes": None,
                    "type": None,
                    "note": "from_wp_missing_in_base_dataset;" + ",".join(needs),
                    "wp_ref": {"wp_id": wp_id, "wp_slug": slug},
                }
            )

        elif category == "ambiguous_duplicate":
            cands = row.get("candidates", [])[:3]
            top_id = str(row.get("top_candidate_id") or "")
            top_score = float(row.get("top_candidate_score") or 0)
            conflict = top_id in duplicate_dataset_ids
            if top_id and top_score >= 0.80 and not conflict:
                best = cands[0] if cands else {}
                exceptions_auto_ok.append(
                    {
                        "wp_id": wp_id,
                        "wp_slug": slug,
                        "wp_title": title,
                        "dataset_id": top_id,
                        "score": top_score,
                        "dataset_address": best.get("address"),
                    }
                )
            else:
                exceptions_needs_review.append(
                    {
                        "wp_id": wp_id,
                        "wp_slug": slug,
                        "wp_title": title,
                        "top_candidates": cands,
                        "reason": notes or "ambiguous_duplicate",
                    }
                )

        elif category == "likely_skip":
            skip_proposals.append(
                {"wp_id": wp_id, "wp_slug": slug, "wp_title": title, "reason": notes or "likely_skip"}
            )

    PATCH_OUT.write_text(json.dumps(patch_proposals, ensure_ascii=False, indent=2), encoding="utf-8")
    EXC_OUT.write_text(
        json.dumps(
            {"auto_ok": exceptions_auto_ok, "needs_review": exceptions_needs_review},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    SKIP_OUT.write_text(json.dumps(skip_proposals, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(
        {
            "patch_proposals_count": len(patch_proposals),
            "exceptions_auto_ok_count": len(exceptions_auto_ok),
            "exceptions_needs_review_count": len(exceptions_needs_review),
            "skip_proposals_count": len(skip_proposals),
        },
        ensure_ascii=False,
        indent=2,
    ))

    enriched = [p for p in patch_proposals if p.get("address") and p.get("lat") and p.get("lon")]
    print("TOP-10 patch proposals with address+lat/lon:")
    for row in enriched[:10]:
        print(
            f"- {row['wp_ref']['wp_id']} {row['wp_ref']['wp_slug']} | {row.get('address')} | {row.get('lat')},{row.get('lon')}"
        )


if __name__ == "__main__":
    main()
