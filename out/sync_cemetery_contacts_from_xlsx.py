import csv
import json
import re
import subprocess
from pathlib import Path

import openpyxl


ROOT = Path(r"C:\home\s\slavab1j\tools\mosritual_seo_pass1")
OUT = ROOT / "out"
XLSX_PATH = Path(r"C:\SEO\out\Кладбища МО 01032026.xlsx")

POSTS_CSV = OUT / "cemeteries_posts.csv"
HTML_DIR = OUT / "pass2_cemeteries_html"
FAQ_DIR = OUT / "pass2_cemeteries_faq"

MATCHED_CSV = OUT / "contact_sync_65_matches.csv"
UNMATCHED_CSV = OUT / "contact_sync_23_unmatched_existing_slugs.csv"
REMAINING_XLSX = OUT / "cemeteries_remaining_for_creation.xlsx"


PHONE_RE = re.compile(r"(?:\+7|8)\s*[\(\-]?\s*\d{3}\s*[\)\-]?\s*\d{3}\s*[\-]?\s*\d{2}\s*[\-]?\s*\d{2}")
TEL_RE = re.compile(r"tel:\+?\d{11}")


def norm_name(s: str) -> str:
    s = (s or "").lower()
    s = s.replace("мосритуал", " ")
    s = re.sub(r"[\(\)\[\],\.\-_/]", " ", s)
    s = re.sub(r"\bкладбище\b", " ", s)
    s = re.sub(r"\bкладбища\b", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def extract_phones(raw: str) -> list[str]:
    raw = raw or ""
    chunks = re.split(r"[;,/]", raw)
    out = []
    for c in chunks:
        d = re.sub(r"\D", "", c)
        if len(d) == 11 and d[0] in ("7", "8"):
            d = "7" + d[1:]
        if len(d) == 11 and d.startswith("7"):
            fmt = f"+7 {d[1:4]} {d[4:7]}-{d[7:9]}-{d[9:11]}"
            out.append(fmt)
    return sorted(set(out))


def phone_to_tel(phone: str) -> str:
    d = re.sub(r"\D", "", phone or "")
    if len(d) == 11 and d[0] in ("7", "8"):
        d = "7" + d[1:]
    return f"tel:+{d}" if len(d) == 11 else "tel:+74952913351"


def slug_to_file_slug(slug: str) -> str:
    return slug.replace("-", "_")


def replace_contacts(text: str, primary_phone: str) -> str:
    new_text = PHONE_RE.sub(primary_phone, text)
    new_text = TEL_RE.sub(phone_to_tel(primary_phone), new_text)
    return new_text


def run_apply(slug: str) -> tuple[bool, str]:
    cmd = [
        "py",
        "-3",
        str(ROOT / "run_wp_apply_cemetery_generated.py"),
        "--apply",
        "--slug",
        slug,
        "--force",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    output = (proc.stdout or "") + (("\n" + proc.stderr) if proc.stderr else "")
    return proc.returncode == 0, output[-2000:]


def main() -> None:
    posts = list(csv.DictReader(POSTS_CSV.open(encoding="utf-8")))
    posts_map = {row["post_name"].strip(): row for row in posts if row.get("post_name")}
    post_norm = {slug: norm_name(row.get("post_title", "")) for slug, row in posts_map.items()}

    wb = openpyxl.load_workbook(XLSX_PATH, read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]
    headers = [c for c in next(ws.iter_rows(min_row=1, max_row=1, values_only=True))]
    idx = {h: i for i, h in enumerate(headers)}

    x_rows = []
    by_norm = {}
    for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        name = str(row[idx["Название"]] or "").strip()
        phones_raw = str(row[idx["Телефоны"]] or "").strip()
        mobile_raw = str(row[idx["Сотовый"]] or "").strip()
        phones = extract_phones(phones_raw + (";" + mobile_raw if mobile_raw else ""))
        if not name:
            continue
        item = {
            "_row_idx": row_idx,
            "Название": name,
            "Телефоны": phones_raw,
            "Сотовый": mobile_raw,
            "Адрес": str(row[idx["Адрес"]] or "").strip(),
            "Время Работы": str(row[idx["Время Работы"]] or "").strip(),
            "Метро (Остановка)": str(row[idx["Метро (Остановка)"]] or "").strip(),
            "phones_list": phones,
            "_norm": norm_name(name),
            "_raw_row": row,
        }
        x_rows.append(item)
        by_norm.setdefault(item["_norm"], []).append(item)

    matched = []
    unmatched_slugs = []
    used_rows = set()

    for slug, nm in post_norm.items():
        cands = by_norm.get(nm, [])
        if not cands:
            unmatched_slugs.append(slug)
            continue
        # Prefer row with non-empty phones.
        cands = sorted(cands, key=lambda x: (len(x["phones_list"]) == 0, x["_row_idx"]))
        chosen = cands[0]
        used_rows.add(chosen["_row_idx"])
        primary_phone = chosen["phones_list"][0] if chosen["phones_list"] else "+7 495 291-33-51"

        fs = slug_to_file_slug(slug)
        html_path = HTML_DIR / f"{fs}.html"
        faq_path = FAQ_DIR / f"{fs}.html"
        html_changed = False
        faq_changed = False

        if html_path.exists():
            txt = html_path.read_text(encoding="utf-8", errors="replace")
            new_txt = replace_contacts(txt, primary_phone)
            if new_txt != txt:
                html_path.write_text(new_txt, encoding="utf-8")
                html_changed = True
        if faq_path.exists():
            txt = faq_path.read_text(encoding="utf-8", errors="replace")
            new_txt = replace_contacts(txt, primary_phone)
            if new_txt != txt:
                faq_path.write_text(new_txt, encoding="utf-8")
                faq_changed = True

        ok, out = run_apply(slug)
        matched.append(
            {
                "slug": slug,
                "post_title": posts_map[slug].get("post_title", ""),
                "xlsx_row": chosen["_row_idx"],
                "xlsx_name": chosen["Название"],
                "primary_phone": primary_phone,
                "all_phones": "; ".join(chosen["phones_list"]),
                "html_changed": int(html_changed),
                "faq_changed": int(faq_changed),
                "apply_ok": int(ok),
                "apply_output_tail": out.replace("\n", " ")[:500],
            }
        )

    with MATCHED_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "slug",
                "post_title",
                "xlsx_row",
                "xlsx_name",
                "primary_phone",
                "all_phones",
                "html_changed",
                "faq_changed",
                "apply_ok",
                "apply_output_tail",
            ],
        )
        w.writeheader()
        w.writerows(matched)

    with UNMATCHED_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["slug", "post_title"])
        for slug in unmatched_slugs:
            w.writerow([slug, posts_map[slug].get("post_title", "")])

    # Remaining rows in XLSX for future page creation: rows not matched to current 88 by exact normalized name.
    wb_out = openpyxl.Workbook()
    ws_out = wb_out.active
    ws_out.title = "remaining_for_creation"
    ws_out.append(headers)
    for item in x_rows:
        if item["_row_idx"] not in used_rows:
            ws_out.append(item["_raw_row"])
    wb_out.save(REMAINING_XLSX)

    summary = {
        "posts_total": len(posts_map),
        "matched_updated": len(matched),
        "unmatched_existing_slugs": len(unmatched_slugs),
        "xlsx_total_rows": len(x_rows),
        "xlsx_remaining_rows": len(x_rows) - len(used_rows),
        "matched_csv": str(MATCHED_CSV),
        "unmatched_csv": str(UNMATCHED_CSV),
        "remaining_xlsx": str(REMAINING_XLSX),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
