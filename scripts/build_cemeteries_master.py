#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.request import Request, urlopen

import openpyxl

XLSX_PATH = Path(r"C:\SEO\out\Кладбища МО 01032026.xlsx")
OUT_DIR = Path("out")
SEO_INVENTORY_CSV = OUT_DIR / "seo_inventory.csv"
SITEMAP_INDEX_URL = "https://mosritual.net/sitemap_index.xml"
USER_AGENT = "Mozilla/5.0 (compatible; CemeteriesMasterBuilder/1.0; +https://mosritual.net)"

LEGACY_PREFIX = "/poleznaya-informaciya/ritualnaya-infrastruktura/mesto-na-kladbishhe/"
CEMETERIES_PREFIX = "/cemeteries/"

GENERIC_NAME_WORDS = {
    "кладбище",
    "кладбища",
    "муниципальное",
    "муниципальный",
    "муниципальная",
    "городское",
    "городской",
    "городская",
    "московская",
    "область",
    "московской",
}

PHONE_FIELDS = {"Телефоны", "Сотовый"}
MERGE_JOIN_FIELDS = {
    "Телефоны",
    "Сотовый",
    "Сайт",
    "Комментарий к адресу",
    "Дополнительно",
    "Время Работы",
}


def normalize_text(value: object) -> str:
    if value is None:
        return ""
    text = str(value).strip().lower().replace("ё", "е")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def normalize_alnum(value: object) -> str:
    text = normalize_text(value)
    text = re.sub(r"[^a-zа-я0-9 ]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def normalize_name(value: object) -> str:
    text = normalize_alnum(value)
    tokens = [t for t in text.split() if t and t not in GENERIC_NAME_WORDS]
    return " ".join(tokens).strip()


def normalize_address(value: object) -> str:
    text = normalize_alnum(value)
    text = text.replace("московская область", "мо")
    text = text.replace("московская обл", "мо")
    text = text.replace("город ", "г ")
    text = text.replace("район ", "р н ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def parse_float(value: object) -> Optional[float]:
    if value is None:
        return None
    text = str(value).strip().replace(",", ".")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def token_set(text: str) -> set[str]:
    return {t for t in text.split() if t}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    denom = max(len(a), len(b))
    return inter / denom if denom else 0.0


def fetch_xml(url: str, timeout: int = 30) -> bytes:
    req = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(req, timeout=timeout) as response:
        return response.read()


def extract_loc_urls(xml_data: bytes) -> list[str]:
    root = ET.fromstring(xml_data)
    urls: list[str] = []
    for elem in root.iter():
        tag = elem.tag.split("}", 1)[-1]
        if tag not in {"url", "sitemap"}:
            continue
        loc = None
        for child in elem:
            child_tag = child.tag.split("}", 1)[-1]
            if child_tag == "loc" and child.text:
                loc = child.text.strip()
                break
        if loc:
            urls.append(loc)
    return urls


def unique_keep_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        out.append(item)
    return out


@dataclass
class ExcelRecord:
    row_num: int
    values: Dict[str, object]
    name: str
    name_norm: str
    name_tokens: set[str]
    address_norm: str
    locality_norm: str
    district_norm: str
    lat: Optional[float]
    lon: Optional[float]

    def completeness_score(self) -> int:
        score = 0
        for key, value in self.values.items():
            if value in (None, ""):
                continue
            if key in {"Название", "Адрес", "X", "Y", "Телефоны", "Сотовый", "Сайт"}:
                score += 3
            else:
                score += 1
        return score


class DSU:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.rank = [0] * n

    def find(self, x: int) -> int:
        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])
        return self.parent[x]

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return
        if self.rank[ra] < self.rank[rb]:
            self.parent[ra] = rb
        elif self.rank[ra] > self.rank[rb]:
            self.parent[rb] = ra
        else:
            self.parent[rb] = ra
            self.rank[ra] += 1


def load_excel_records(path: Path) -> Tuple[List[str], List[ExcelRecord]]:
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb[wb.sheetnames[0]]
    headers = [ws.cell(1, i).value for i in range(1, ws.max_column + 1)]
    header_names = [str(h).strip() if h is not None else f"col_{i+1}" for i, h in enumerate(headers)]

    records: List[ExcelRecord] = []
    for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        row_map: Dict[str, object] = {header_names[i]: row[i] for i in range(len(header_names))}
        name = str(row_map.get("Название") or "").strip()
        if not name:
            continue
        address = row_map.get("Адрес")
        locality = row_map.get("Населенный Пункт")
        district = row_map.get("Район")
        lat = parse_float(row_map.get("Y"))
        lon = parse_float(row_map.get("X"))
        name_norm = normalize_name(name)
        records.append(
            ExcelRecord(
                row_num=row_num,
                values=row_map,
                name=name,
                name_norm=name_norm,
                name_tokens=token_set(name_norm),
                address_norm=normalize_address(address),
                locality_norm=normalize_alnum(locality),
                district_norm=normalize_alnum(district),
                lat=lat,
                lon=lon,
            )
        )
    return header_names, records


def coords_close(a: ExcelRecord, b: ExcelRecord, threshold: float = 0.003) -> bool:
    if a.lat is None or a.lon is None or b.lat is None or b.lon is None:
        return False
    return abs(a.lat - b.lat) <= threshold and abs(a.lon - b.lon) <= threshold


def are_duplicates(a: ExcelRecord, b: ExcelRecord) -> bool:
    # Strong same-name rules.
    if a.name_norm and a.name_norm == b.name_norm:
        if a.address_norm and b.address_norm and a.address_norm == b.address_norm:
            return True
        if coords_close(a, b):
            return True
        if a.locality_norm and b.locality_norm and a.locality_norm == b.locality_norm:
            return True
        if a.district_norm and b.district_norm and a.district_norm == b.district_norm:
            return True
        phone_a = normalize_alnum(a.values.get("Телефоны")) + " " + normalize_alnum(a.values.get("Сотовый"))
        phone_b = normalize_alnum(b.values.get("Телефоны")) + " " + normalize_alnum(b.values.get("Сотовый"))
        if phone_a.strip() and phone_b.strip() and phone_a.strip() == phone_b.strip():
            return True
        return False

    # Token-level name similarity with supporting signal.
    name_sim = jaccard(a.name_tokens, b.name_tokens)
    if name_sim >= 0.9 and (coords_close(a, b) or (a.address_norm and b.address_norm and a.address_norm == b.address_norm)):
        return True
    if name_sim >= 0.95 and a.locality_norm and b.locality_norm and a.locality_norm == b.locality_norm:
        return True
    return False


def merge_values(preferred: Dict[str, object], candidate: Dict[str, object], headers: List[str]) -> Dict[str, object]:
    out = dict(preferred)
    for h in headers:
        cur = out.get(h)
        nxt = candidate.get(h)
        cur_s = str(cur).strip() if cur is not None else ""
        nxt_s = str(nxt).strip() if nxt is not None else ""

        if not cur_s and nxt_s:
            out[h] = nxt
            continue
        if not nxt_s:
            continue

        if h in MERGE_JOIN_FIELDS and cur_s and nxt_s and cur_s != nxt_s:
            parts = [p.strip() for p in re.split(r"[|;,]", cur_s + "|" + nxt_s) if p.strip()]
            uniq_parts: List[str] = []
            seen = set()
            for p in parts:
                pn = normalize_text(p)
                if pn in seen:
                    continue
                seen.add(pn)
                uniq_parts.append(p)
            out[h] = " | ".join(uniq_parts)
    return out


def dedupe_and_merge(headers: List[str], records: List[ExcelRecord]) -> Tuple[List[Dict[str, object]], List[Dict[str, object]]]:
    dsu = DSU(len(records))
    for i in range(len(records)):
        for j in range(i + 1, len(records)):
            if are_duplicates(records[i], records[j]):
                dsu.union(i, j)

    groups: Dict[int, List[int]] = defaultdict(list)
    for idx in range(len(records)):
        groups[dsu.find(idx)].append(idx)

    merged_rows: List[Dict[str, object]] = []
    cluster_rows: List[Dict[str, object]] = []

    for cluster_id, idxs in groups.items():
        recs = [records[i] for i in idxs]
        recs_sorted = sorted(recs, key=lambda r: (r.completeness_score(), len(r.name)), reverse=True)
        base = recs_sorted[0]
        merged = dict(base.values)
        for r in recs_sorted[1:]:
            merged = merge_values(merged, r.values, headers)

        merged["__cluster_id"] = cluster_id
        merged["__source_rows"] = ",".join(str(r.row_num) for r in sorted(recs, key=lambda x: x.row_num))
        merged["__duplicates_in_cluster"] = len(recs) - 1
        merged["__name_norm"] = normalize_name(merged.get("Название"))
        merged["__address_norm"] = normalize_address(merged.get("Адрес"))
        merged_rows.append(merged)

        cluster_rows.append(
            {
                "cluster_id": cluster_id,
                "cluster_size": len(recs),
                "source_rows": merged["__source_rows"],
                "primary_name": str(merged.get("Название") or ""),
                "names_in_cluster": " | ".join(sorted({r.name for r in recs})),
            }
        )

    merged_rows.sort(key=lambda r: normalize_name(r.get("Название")))
    cluster_rows.sort(key=lambda r: int(r["cluster_size"]), reverse=True)
    return merged_rows, cluster_rows


def build_site_name_index() -> Tuple[set[str], Dict[str, str]]:
    sitemap_index_urls = extract_loc_urls(fetch_xml(SITEMAP_INDEX_URL))
    page_sitemaps = [u for u in sitemap_index_urls if "/page-sitemap" in u]
    cemeteries_sitemaps = [u for u in sitemap_index_urls if "/cemeteries-sitemap" in u]
    if not cemeteries_sitemaps:
        raise RuntimeError("cemeteries-sitemap.xml not found in sitemap_index.xml")

    cem_urls_raw: List[str] = []
    for cem_sitemap in cemeteries_sitemaps:
        cem_urls_raw.extend(extract_loc_urls(fetch_xml(cem_sitemap)))
    cem_urls = unique_keep_order(cem_urls_raw)
    legacy_urls_raw: List[str] = []
    for s in page_sitemaps:
        for u in extract_loc_urls(fetch_xml(s)):
            path = re.sub(r"^https?://[^/]+", "", u)
            if path.startswith(LEGACY_PREFIX) and path != LEGACY_PREFIX:
                legacy_urls_raw.append(u)
    site_urls = set(unique_keep_order(cem_urls + legacy_urls_raw))

    # Prefer H1/title from seo_inventory for name mapping.
    url_to_name: Dict[str, str] = {}
    if SEO_INVENTORY_CSV.exists():
        with SEO_INVENTORY_CSV.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                url = str(row.get("url") or "")
                if url not in site_urls:
                    continue
                h1 = str(row.get("h1") or "").strip()
                title = str(row.get("title") or "").strip()
                name_raw = h1 or title
                name_raw = re.sub(r"\s*-\s*Мосритуал\s*$", "", name_raw, flags=re.IGNORECASE)
                url_to_name[url] = name_raw

    # Fallback from slug if some URLs are missing in inventory.
    for u in site_urls:
        if u in url_to_name and url_to_name[u]:
            continue
        path = re.sub(r"^https?://[^/]+", "", u).strip("/")
        slug = path.split("/")[-1]
        slug = slug.replace("-", " ")
        url_to_name[u] = slug

    site_name_norms = {normalize_name(v) for v in url_to_name.values() if normalize_name(v)}
    return site_name_norms, url_to_name


def match_master_with_site(master_rows: List[Dict[str, object]], site_name_norms: set[str]) -> Tuple[List[Dict[str, object]], List[Dict[str, object]]]:
    matched: List[Dict[str, object]] = []
    to_create: List[Dict[str, object]] = []

    site_tokens = [(n, token_set(n)) for n in site_name_norms]

    for row in master_rows:
        name = str(row.get("Название") or "")
        name_norm = normalize_name(name)
        tokens = token_set(name_norm)
        if not name_norm:
            to_create.append(
                {
                    **row,
                    "__best_site_name_norm": "",
                    "__best_score": 0.0,
                }
            )
            continue

        if name_norm in site_name_norms:
            matched.append({**row, "__match_type": "exact", "__matched_name_norm": name_norm, "__match_score": 1.0})
            continue

        best_name = ""
        best_score = 0.0
        for s_name, s_tokens in site_tokens:
            score = jaccard(tokens, s_tokens)
            if score > best_score:
                best_score = score
                best_name = s_name
        if best_score >= 0.8:
            matched.append(
                {
                    **row,
                    "__match_type": "probable",
                    "__matched_name_norm": best_name,
                    "__match_score": round(best_score, 4),
                }
            )
        else:
            to_create.append(
                {
                    **row,
                    "__best_site_name_norm": best_name,
                    "__best_score": round(best_score, 4),
                }
            )
    return matched, to_create


def write_csv(path: Path, rows: List[Dict[str, object]], fieldnames: List[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            out = {k: row.get(k, "") for k in fieldnames}
            writer.writerow(out)


def write_xlsx(path: Path, rows: List[Dict[str, object]], fieldnames: List[str]) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "cemeteries_master"
    ws.append(fieldnames)
    for row in rows:
        ws.append([row.get(k, "") for k in fieldnames])
    wb.save(path)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    headers, records = load_excel_records(XLSX_PATH)
    merged_rows, cluster_rows = dedupe_and_merge(headers, records)

    site_name_norms, _ = build_site_name_index()
    matched_rows, to_create_rows = match_master_with_site(merged_rows, site_name_norms)

    exact_count = sum(1 for r in matched_rows if r.get("__match_type") == "exact")
    probable_count = sum(1 for r in matched_rows if r.get("__match_type") == "probable")

    master_fields = headers + [
        "__cluster_id",
        "__source_rows",
        "__duplicates_in_cluster",
        "__name_norm",
        "__address_norm",
    ]
    matched_fields = master_fields + ["__match_type", "__matched_name_norm", "__match_score"]
    to_create_fields = master_fields + ["__best_site_name_norm", "__best_score"]
    cluster_fields = ["cluster_id", "cluster_size", "source_rows", "primary_name", "names_in_cluster"]

    master_csv = OUT_DIR / "cemeteries_master_01032026.csv"
    master_xlsx = OUT_DIR / "cemeteries_master_01032026.xlsx"
    clusters_csv = OUT_DIR / "cemeteries_duplicate_clusters_01032026.csv"
    matched_csv = OUT_DIR / "cemeteries_matched_site_01032026.csv"
    to_create_csv = OUT_DIR / "cemeteries_to_create_01032026.csv"
    summary_json = OUT_DIR / "cemeteries_master_summary_01032026.json"

    write_csv(master_csv, merged_rows, master_fields)
    write_xlsx(master_xlsx, merged_rows, master_fields)
    write_csv(clusters_csv, cluster_rows, cluster_fields)
    write_csv(matched_csv, matched_rows, matched_fields)
    write_csv(to_create_csv, to_create_rows, to_create_fields)

    summary = {
        "input_file": str(XLSX_PATH),
        "input_rows_total": len(records),
        "input_unique_name_norm": len({r.name_norm for r in records if r.name_norm}),
        "master_rows_after_dedupe": len(merged_rows),
        "duplicates_collapsed": len(records) - len(merged_rows),
        "site_name_norm_count": len(site_name_norms),
        "matched_total": len(matched_rows),
        "matched_exact": exact_count,
        "matched_probable": probable_count,
        "to_create_total": len(to_create_rows),
        "outputs": {
            "master_csv": str(master_csv),
            "master_xlsx": str(master_xlsx),
            "clusters_csv": str(clusters_csv),
            "matched_csv": str(matched_csv),
            "to_create_csv": str(to_create_csv),
            "summary_json": str(summary_json),
        },
    }
    summary_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"INPUT_ROWS_TOTAL={summary['input_rows_total']}")
    print(f"MASTER_ROWS_AFTER_DEDUPE={summary['master_rows_after_dedupe']}")
    print(f"DUPLICATES_COLLAPSED={summary['duplicates_collapsed']}")
    print(f"MATCHED_EXACT={summary['matched_exact']}")
    print(f"MATCHED_PROBABLE={summary['matched_probable']}")
    print(f"TO_CREATE_TOTAL={summary['to_create_total']}")
    print(str(summary_json))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
