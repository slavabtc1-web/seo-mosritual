import csv
import pathlib
import re
from collections import Counter

from openpyxl import load_workbook


SRC_XLSX = pathlib.Path(r"C:\SEO\out\Религия 28022026.xlsx")
OUT_DIR = pathlib.Path(r"C:\SEO\out")


def s(value) -> str:
    if value is None:
        return ""
    return str(value).strip()


def normalize_region(region_raw: str, city_raw: str) -> str:
    region = region_raw.lower()
    city = city_raw.lower()
    if city == "москва" or "г. москва" in city or "москва" in region and "область" not in region:
        return "Москва"
    if "московская область" in region:
        return "Московская область"
    return ""


def normalize_city(city_raw: str, region_norm: str) -> str:
    city = s(city_raw)
    city = re.sub(r"\s*\([^)]*\)\s*$", "", city).strip()
    if region_norm == "Москва":
        return "Москва"
    city = re.sub(r"^(г\.|город|пос\.|поселок|посёлок|д\.|деревня|с\.|село)\s*", "", city, flags=re.I).strip()
    city = re.sub(r"\s*(городской округ|муниципальный округ).*$", "", city, flags=re.I).strip()
    city = re.sub(r"\s*московская\s+обл.*$", "", city, flags=re.I).strip()
    return city


def make_address(region_norm: str, city_norm: str, addr_raw: str, addr_comment: str, index_raw: str) -> str:
    parts = []
    if region_norm:
        parts.append(region_norm)
    if city_norm and city_norm != "Москва":
        parts.append(city_norm)
    elif city_norm == "Москва":
        parts.append("Москва")
    if index_raw:
        parts.append(index_raw)
    if addr_raw:
        parts.append(addr_raw)
    if addr_comment:
        parts.append(addr_comment)
    return ", ".join([p for p in parts if p]).strip().strip(",")


def merge_phones(phone_main: str, phone_mobile: str) -> str:
    phones = []
    for raw in (phone_main, phone_mobile):
        v = s(raw)
        if v and v not in phones:
            phones.append(v)
    return " | ".join(phones)


def is_church_like(name: str, rubric: str, section: str, subsection: str, keyword: str) -> bool:
    # По запросу: храмы/церкви/соборы + часовни.
    rub = rubric.strip().lower()
    return rub in {"храмы / соборы / церкви", "часовни"}


def classify_object_type(name: str, rubric: str) -> str:
    n = name.lower()
    rub = rubric.lower()
    if "часовн" in n or rub == "часовни":
        return "Часовня"
    if "собор" in n:
        return "Собор"
    if "церков" in n:
        return "Церковь"
    return "Храм"


def main() -> None:
    wb = load_workbook(SRC_XLSX, read_only=True, data_only=True)
    ws = wb.active

    rows_out = []
    region_counter = Counter()
    rubric_counter = Counter()

    # A..AE
    for row_num, r in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        name = s(r[0])
        region_raw = s(r[3])            # D
        city_raw = s(r[4])              # E
        index_raw = s(r[6])             # G
        addr_raw = s(r[7])              # H
        addr_comment = s(r[8])          # I
        section = s(r[9])               # J
        subsection = s(r[10])           # K
        rubric = s(r[11])               # L
        keyword = s(r[12])              # M
        phone_main = s(r[13])           # N
        phone_mobile = s(r[14])         # O
        metro = s(r[15])                # P
        email = s(r[16])                # Q
        site = s(r[17])                 # R
        x_val = s(r[19])                # T (X)
        y_val = s(r[20])                # U (Y)
        work_time = s(r[27])            # AB

        region_norm = normalize_region(region_raw, city_raw)
        if not region_norm:
            continue
        if not is_church_like(name, rubric, section, subsection, keyword):
            continue

        city_norm = normalize_city(city_raw, region_norm)
        address = make_address(region_norm, city_norm, addr_raw, addr_comment, index_raw)
        if not address:
            continue

        # В файле X/Y: X хранит широту, Y долготу.
        lat = x_val
        lon = y_val

        row = {
            "name": name,
            "type": classify_object_type(name, rubric),
            "address": address,
            "contacts": merge_phones(phone_main, phone_mobile),
            "lat": lat,
            "lon": lon,
            "work_time": work_time,
            "transport": metro,
            "site": site,
            "email": email,
            "region": region_norm,
            "city": city_norm,
            "rubric": rubric,
            "source_row": row_num,
        }
        rows_out.append(row)
        region_counter[region_norm] += 1
        rubric_counter[rubric] += 1

    fields = [
        "name", "type", "address", "contacts", "lat", "lon", "work_time",
        "transport", "site", "email", "region", "city", "rubric", "source_row"
    ]

    variants = [
        ("religion_28022026_churches_moscow_mo_final.csv", None),
        ("religion_28022026_churches_moscow.csv", "Москва"),
        ("religion_28022026_churches_mo.csv", "Московская область"),
    ]
    for filename, region_filter in variants:
        data = [x for x in rows_out if region_filter is None or x["region"] == region_filter]
        with (OUT_DIR / filename).open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(data)

    def missing_count(key: str) -> int:
        return sum(1 for x in rows_out if not x.get(key))

    print(f"SOURCE: {SRC_XLSX}")
    print(f"TOTAL_FINAL: {len(rows_out)}")
    print(f"REGIONS: {dict(region_counter)}")
    print(
        "MISSING: "
        f"contacts={missing_count('contacts')}, "
        f"lat={missing_count('lat')}, "
        f"lon={missing_count('lon')}, "
        f"work_time={missing_count('work_time')}, "
        f"address={missing_count('address')}"
    )
    print("TOP_RUBRICS:")
    for k, v in rubric_counter.most_common(10):
        print(f"  {v} | {k}")
    print(f"WRITTEN: {OUT_DIR / 'religion_28022026_churches_moscow_mo_final.csv'}")


if __name__ == "__main__":
    main()

