import csv
import pathlib
import re
from collections import Counter


SRC = pathlib.Path(r"c:\SEO\out\2gis_temples\temples_moscow_mo.csv")
OUT_DIR = pathlib.Path(r"c:\SEO\out\2gis_temples")

MO_CITY_HINTS = {
    "Балашиха", "Бронницы", "Видное", "Волоколамск", "Воскресенск", "Дзержинский",
    "Дмитров", "Долгопрудный", "Домодедово", "Дубна", "Егорьевск", "Жуковский",
    "Зарайск", "Звенигород", "Ивантеевка", "Истра", "Кашира", "Клин", "Коломна",
    "Королев", "Королёв", "Котельники", "Красногорск", "Краснознаменск", "Лобня",
    "Лосино-Петровский", "Луховицы", "Лыткарино", "Люберцы", "Можайск", "Мытищи",
    "Наро-Фоминск", "Ногинск", "Одинцово", "Орехово-Зуево", "Павловский Посад",
    "Подольск", "Протвино", "Пушкино", "Раменское", "Реутов", "Руза",
    "Сергиев Посад", "Серпухов", "Солнечногорск", "Ступино", "Фрязино", "Химки",
    "Чехов", "Шатура", "Щелково", "Щёлково", "Электросталь", "Электроугли", "Яхрома",
}

MOSCOW_HINTS = {
    "москва",
    "зеленоград",
    "щербинка",
    "троицк",
    "московский",
    "коммунарка",
    "внуково",
    "солнцево",
    "новопеределкино",
    "сосенки",
}


def clean_city_token(token: str) -> str:
    value = (token or "").strip()
    # Убираем служебные хвосты в скобках.
    value = re.sub(r"\s*\([^)]*\)\s*$", "", value).strip()
    value = re.sub(r"\s*\(.*$", "", value).strip()
    value = re.sub(r"\s*(городской округ|муниципальный округ).*$", "", value, flags=re.I).strip()
    value = re.sub(r"\s*московская\s+обл.*$", "", value, flags=re.I).strip()
    # Убираем распространенные префиксы.
    value = re.sub(r"^(г\.|город|пос\.|поселок|посёлок|д\.|деревня|с\.|село)\s*", "", value, flags=re.I).strip()
    return value


def classify_region(full_address: str, address_name: str = "") -> str:
    addr = (full_address or "").lower()
    addr_name = (address_name or "").lower()
    merged = f"{addr} | {addr_name}"

    if "московская область" in addr or "московская обл" in addr:
        return "Московская область"
    if any(hint in merged for hint in MOSCOW_HINTS):
        return "Москва"
    for city in MO_CITY_HINTS:
        city_l = city.lower()
        if re.search(rf"(^|,|\s){re.escape(city_l)}(\s|,|$)", merged):
            return "Московская область"
    # В этой базе целевая география только Москва и МО:
    # если нет явного признака Москвы, относим к МО.
    return "Московская область"


def extract_city(full_address: str, region: str, address_name: str = "") -> str:
    addr = (full_address or "").strip()

    if not addr and address_name:
        addr = address_name.strip()

    parts = [p.strip() for p in addr.split(",") if p.strip()] if addr else []
    if region == "Москва":
        if parts and "зеленоград" in parts[0].lower():
            return "Зеленоград"
        return "Москва"
    if region == "Московская область":
        if not parts:
            return ""
        if parts[0].lower().startswith("московская область") and len(parts) > 1:
            return clean_city_token(parts[1])
        return clean_city_token(parts[0])
    return "Москва"


def main() -> None:
    rows = list(csv.DictReader(SRC.open("r", encoding="utf-8-sig", newline="")))
    prepared = []
    region_counter = Counter()
    mo_city_counter = Counter()

    for r in rows:
        full_address = (r.get("full_address_name") or "").strip()
        address_name = (r.get("address_name") or "").strip()
        region = classify_region(full_address, address_name)
        city = extract_city(full_address, region, address_name)

        item = {
            "name": (r.get("Название") or "").strip(),
            "address": (full_address or address_name).strip(),
            "contacts": ((r.get("Контакты") or "").strip() or (r.get("Телефон") or "").strip()),
            "lat": (r.get("lat") or "").strip(),
            "lon": (r.get("lon") or "").strip(),
            "work_time": (r.get("Время работы") or "").strip(),
            "transport": (r.get("Транспорт") or "").strip(),
            "site": (r.get("Сайт") or "").strip(),
            "route_url": (r.get("Ссылка как проехать") or "").strip(),
            "source_id": (r.get("id") or "").strip(),
            "region": region,
            "city": city,
        }
        if not item["address"]:
            continue
        prepared.append(item)
        region_counter[region] += 1
        if region == "Московская область":
            mo_city_counter[city] += 1

    fields = [
        "name", "address", "contacts", "lat", "lon", "work_time",
        "transport", "site", "route_url", "source_id", "region", "city"
    ]

    variants = [
        ("temples_site_ready_all.csv", None),
        ("temples_site_ready_final.csv", None),
        ("temples_site_ready_moscow.csv", "Москва"),
        ("temples_site_ready_mo.csv", "Московская область"),
    ]
    for filename, region_filter in variants:
        data = [x for x in prepared if region_filter is None or x["region"] == region_filter]
        with (OUT_DIR / filename).open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(data)

    def missing_count(key: str) -> int:
        return sum(1 for x in prepared if not x.get(key))

    print(f"TOTAL: {len(prepared)}")
    print(f"REGIONS: {dict(region_counter)}")
    print(
        "MISSING: "
        f"contacts={missing_count('contacts')}, "
        f"lat={missing_count('lat')}, "
        f"lon={missing_count('lon')}, "
        f"work_time={missing_count('work_time')}, "
        f"address={missing_count('address')}"
    )
    print(f"TOP_MO_CITIES: {mo_city_counter.most_common(20)}")
    print(f"WRITTEN: {OUT_DIR / 'temples_site_ready_final.csv'}")


if __name__ == "__main__":
    main()

