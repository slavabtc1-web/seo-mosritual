#!/usr/bin/env python3
import json
import re
import subprocess
from html import escape
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError

SSH_KEY = r"C:\Users\Administrator\.ssh\beget_slavab1j_root_ed25519"
SSH_HOST = "slavab1j_root@slavab1j.beget.tech"
WP_ROOT = "/home/s/slavab1j/mosritual.net/public_html"
REMOTE_APPLY = "/home/s/slavab1j/remote_wp_eval_update_post_from_file.php"

POST_ID = 11059
SLUG = "kladbishhe"
URL = "https://mosritual.net/cemeteries/kladbishhe/"

LOCAL_WP_CONTENT = Path(r"C:\SEO\out\post_11059_wp_content.html")
LOCAL_DATASET = Path(r"C:\SEO\out\cemeteries_dataset.json")
LOCAL_URLS = Path(r"C:\SEO\out\cemeteries_urls.txt")
REMOTE_WP_CONTENT = f"/home/s/slavab1j/post_{POST_ID}_catalog_tmp.html"
REMOTE_DATASET = f"{WP_ROOT}/out/cemeteries_dataset.json"
LOCAL_MU_PLUGIN = Path(r"C:\SEO\wp-content\mu-plugins\aaa-cemeteries-catalog-ssr.php")
REMOTE_MU_PLUGIN = f"{WP_ROOT}/wp-content/mu-plugins/aaa-cemeteries-catalog-ssr.php"
VERIFY_ARTIFACTS_DIR = Path(r"C:\SEO\out\verify_kladbishhe")
SSR_COUNT = 24
H1_TITLE = "Кладбища Москвы и Московской области"
SEO_TITLE = "Кладбища Москвы и Московской области"
SEO_DESC = (
    "Каталог кладбищ Москвы и Московской области: поиск по названию, "
    "фильтры по региону и городу, карта и переход к карточкам кладбищ."
)
VERIFY_CASES = [
    ("base", URL, "Кладбища Москвы и Московской области"),
    ("base_page2", URL + "?page=2", "Кладбища Москвы и Московской области"),
    ("moskva", URL + "?region=moskva", "Кладбища Москвы"),
    ("moskva_page2", URL + "?region=moskva&page=2", "Кладбища Москвы"),
    ("mo", URL + "?region=moskovskaya-oblast", "Кладбища Московской области"),
    ("mo_page2", URL + "?region=moskovskaya-oblast&page=2", "Кладбища Московской области"),
]


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return p.stdout.strip()


def ssh(remote_cmd: str) -> str:
    return run(["ssh", "-i", SSH_KEY, SSH_HOST, remote_cmd])


def scp_upload(local_path: Path, remote_path: str) -> None:
    run(["scp", "-i", SSH_KEY, str(local_path), f"{SSH_HOST}:{remote_path}"])


def normalize_name(value: str) -> str:
    s = (value or "").strip().lower()
    s = s.replace("ё", "е")
    s = re.sub(r"[\"'`]", "", s)
    s = re.sub(r"\s+", " ", s)
    return s


def display_suffix(item: dict) -> str:
    city = str(item.get("city", "")).strip()
    if city and city.lower() not in {"москва", "московская область"}:
        return city
    address = str(item.get("address", "")).strip()
    first = address.split(",")[0].strip() if address else ""
    if first and first.lower() not in {"москва", "московская область"}:
        return first
    region = str(item.get("region", "")).strip()
    return region or city or first


def slugify_ru(value: str) -> str:
    table = {
        "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e",
        "ж": "zh", "з": "z", "и": "i", "й": "i", "к": "k", "л": "l", "м": "m",
        "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
        "ф": "f", "х": "kh", "ц": "c", "ч": "ch", "ш": "sh", "щ": "shh",
        "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    }
    src = normalize_name(value)
    out = []
    for ch in src:
        if ch in table:
            out.append(table[ch])
        elif ch.isalnum():
            out.append(ch)
        else:
            out.append("-")
    slug = "".join(out)
    slug = re.sub(r"-{2,}", "-", slug).strip("-")
    return slug


def extract_slug_from_url(url: str) -> str:
    path = urlparse(url.strip()).path.strip("/")
    parts = [p for p in path.split("/") if p]
    if len(parts) >= 2 and parts[0] == "cemeteries":
        return parts[1].lower()
    return ""


def build_slug_set(urls_path: Path) -> set[str]:
    slugs: set[str] = set()
    for line in urls_path.read_text(encoding="utf-8").splitlines():
        slug = extract_slug_from_url(line)
        if slug:
            slugs.add(slug)
    return slugs


def slug_candidates(name: str) -> list[str]:
    base = slugify_ru(name)
    base = re.sub(r"-kladbishhe$", "", base)
    base = re.sub(r"-+$", "", base)
    candidates = []
    if base:
        candidates.extend(
            [
                base + "-kladbishhe",
                base + "-kladbishhe-5",
                base + "-municipalnoe-kladbishhe",
                base + "-musulmanskoe-kladbishhe",
                base + "-kladbishhe-zapadnoe",
            ]
        )
    dedup = []
    seen = set()
    for c in candidates:
        if c and c not in seen:
            dedup.append(c)
            seen.add(c)
    return dedup


def resolve_slug(name: str, slug_set: set[str]) -> str:
    for candidate in slug_candidates(name):
        if candidate in slug_set:
            return candidate
    normalized = slugify_ru(name)
    if normalized:
        prefix = normalized[:8]
        for slug in slug_set:
            if slug.startswith(prefix) and slug.endswith("kladbishhe"):
                return slug
    return ""


def load_dataset(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    items = []
    for item in data:
        if not isinstance(item, dict):
            continue
        if not item.get("name"):
            continue
        lat = item.get("lat")
        lon = item.get("lon")
        if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
            continue
        items.append(item)
    return items


def build_enriched_items(dataset: list[dict], slug_set: set[str]) -> list[dict]:
    counts: dict[str, int] = {}
    for item in dataset:
        key = normalize_name(str(item.get("name", "")))
        if not key:
            continue
        counts[key] = counts.get(key, 0) + 1
    enriched = []
    for item in dataset:
        row = dict(item)
        row["slug"] = resolve_slug(str(item.get("name", "")), slug_set)
        name = str(item.get("name", "")).strip()
        key = normalize_name(name)
        if key and counts.get(key, 0) > 1:
            suffix = display_suffix(item)
            row["display_name"] = f"{name} ({suffix})" if suffix else name
        else:
            row["display_name"] = name
        enriched.append(row)
    enriched.sort(key=lambda x: normalize_name(str(x.get("name", ""))))
    return enriched


def route_url(item: dict) -> str:
    return f"https://yandex.ru/maps/?rtext=~{item['lat']},{item['lon']}&rtt=auto&z=15"


def render_ssr_card(item: dict) -> str:
    name = escape(str(item.get("display_name") or item.get("name", "")))
    region = escape(str(item.get("region", ""))) or "—"
    item_type = escape(str(item.get("type", ""))) or "Кладбище"
    address = escape(str(item.get("address", ""))) or "—"
    metro = escape(str(item.get("metro", ""))) or "—"
    slug = str(item.get("slug", "")).strip()
    details_btn = (
        f'<a class="cem-btn" href="/cemeteries/{escape(slug)}/">Карточка кладбища</a>'
        if slug
        else ""
    )
    return (
        '<article class="cem-card">'
        f'<span class="cem-tag">{region}</span>'
        f"<p><strong>Тип:</strong> {item_type}</p>"
        f'<h3 class="cem-card-title">{name}</h3>'
        f"<p><strong>Адрес:</strong> {address}</p>"
        f"<p><strong>Метро/остановка:</strong> {metro}</p>"
        '<div class="cem-actions">'
        '<button type="button" data-focus-map="0" class="cem-primary">Показать на карте</button>'
        f"{details_btn}"
        f'<a class="cem-btn" target="_blank" rel="noopener noreferrer" href="{escape(route_url(item))}">Маршрут в Яндекс Картах</a>'
        "</div>"
        "</article>"
    )


def inject_ssr(html: str, items: list[dict]) -> str:
    linked_items = [x for x in items if x.get("slug")]
    ssr_items = linked_items[:SSR_COUNT]
    total = len(items)
    shown = len(ssr_items)
    cards_html = "\n".join(render_ssr_card(item) for item in ssr_items)
    html = re.sub(
        r'(id="cemResultMeta">).*?(</p>)',
        rf"\1Показано: {shown} из {total}\2",
        html,
        flags=re.S,
    )
    html = re.sub(
        r'(<section[^>]+id="cemCards"[^>]*>).*?(</section>)',
        rf"\1\n{cards_html}\n\2",
        html,
        flags=re.S,
    )
    slug_map = {normalize_name(str(x.get("name", ""))): x.get("slug", "") for x in linked_items if x.get("slug")}
    slug_map_json = json.dumps(slug_map, ensure_ascii=False)
    html = re.sub(
        r"const DETAIL_URLS = \{.*?\};",
        f"const DETAIL_URLS = {slug_map_json};",
        html,
        flags=re.S,
    )
    return html


def prepare_wp_content() -> None:
    dataset = load_dataset(LOCAL_DATASET)
    slug_set = build_slug_set(LOCAL_URLS)
    items = build_enriched_items(dataset, slug_set)
    src = LOCAL_WP_CONTENT.read_text(encoding="utf-8")
    updated = inject_ssr(src, items)
    LOCAL_WP_CONTENT.write_text(updated, encoding="utf-8")


def write_artifacts(case: str, html: str, cards_html: str, report: dict) -> None:
    VERIFY_ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    (VERIFY_ARTIFACTS_DIR / f"{case}_v1_raw.html").write_text(html, encoding="utf-8")
    (VERIFY_ARTIFACTS_DIR / f"{case}_v2_cards.html").write_text(cards_html, encoding="utf-8")
    (VERIFY_ARTIFACTS_DIR / f"{case}_v3_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def verify_case(case_name: str, url: str, expected_h1: str) -> dict:
    req = Request(url, headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache", "Pragma": "no-cache"})
    try:
        html = urlopen(req, timeout=45).read().decode("utf-8", "ignore")
    except HTTPError as e:
        return {
            "case": case_name,
            "url": url,
            "http_200": False,
            "status_code": e.code,
            "hard_fail": True,
            "hard_fail_reasons": [f"HTTP_{e.code}"],
        }
    found_zero_pattern = re.compile(r"Найдено\s*[:：]?\s*0", re.IGNORECASE)
    shown_pattern = re.compile(r"Показано\s*[:：]?\s*(\d+)\s*из\s*(\d+)", re.IGNORECASE)
    cards_section_match = re.search(
        r'<section[^>]*id=["\']cemCards["\'][^>]*>(.*?)</section>',
        html,
        re.IGNORECASE | re.DOTALL,
    )
    cards_section_html = cards_section_match.group(1) if cards_section_match else ""
    cards_links = re.findall(
        r'(?:https?://[^"\']+)?/cemeteries/[a-z0-9-]+/?',
        cards_section_html,
        re.IGNORECASE,
    )
    h1_match = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.IGNORECASE | re.DOTALL)
    h1_text = re.sub(r"<[^>]+>", "", h1_match.group(1)).strip() if h1_match else ""
    shown_match = shown_pattern.search(html)
    shown_count = int(shown_match.group(1)) if shown_match else 0
    total_count = int(shown_match.group(2)) if shown_match else 0
    services_section_match = re.search(
        r'<section[^>]*class=["\'][^"\']*seo-services-links[^"\']*["\'][^>]*>(.*?)</section>',
        html,
        re.IGNORECASE | re.DOTALL,
    )
    services_section_html = services_section_match.group(1) if services_section_match else ""
    has_packages_in_services_block = bool(
        re.search(r"Пакеты\s+услуг|/services/pakety-uslug/?", services_section_html, re.IGNORECASE)
    )
    products_count = html.count("Наши товары")
    faq_index = html.find("Часто задаваемые вопросы")
    products_index = html.find("Наши товары")
    products_after_faq = faq_index != -1 and products_index != -1 and products_index > faq_index
    canonical_match = re.search(r'<link rel="canonical" href="([^"]+)"', html, re.IGNORECASE)
    robots_match = re.search(r'<meta name="robots" content="([^"]+)"', html, re.IGNORECASE)

    hard_fail_reasons: list[str] = []
    is_page2_case = case_name.endswith("page2")
    if found_zero_pattern.search(html):
        hard_fail_reasons.append("FOUND_ZERO_IN_HTML")
    if len(cards_links) == 0:
        hard_fail_reasons.append("NO_CEMETERY_LINKS_IN_CARDS")
    if len(cards_links) < 10:
        hard_fail_reasons.append("LESS_THAN_10_CEMETERY_LINKS")
    if h1_text != expected_h1:
        hard_fail_reasons.append("H1_MISMATCH")
    if not shown_match:
        hard_fail_reasons.append("RESULT_META_MISSING")
    if total_count <= 0:
        hard_fail_reasons.append("RESULT_META_TOTAL_ZERO")
    if is_page2_case and "page=2" not in (canonical_match.group(1) if canonical_match else ""):
        hard_fail_reasons.append("PAGE2_CANONICAL_MISSING")
    if has_packages_in_services_block:
        hard_fail_reasons.append("PACKAGES_LINK_STILL_IN_SERVICES_BLOCK")
    if products_count != 1:
        hard_fail_reasons.append("PRODUCTS_BLOCK_COUNT_NOT_ONE")
    if not products_after_faq:
        hard_fail_reasons.append("PRODUCTS_BLOCK_POSITION_INVALID")

    case_report = {
        "case": case_name,
        "url": url,
        "http_200": True,
        "no_mojibake": ("Ð" not in html and "Ñ" not in html),
        "h1_text": h1_text,
        "h1_expected": expected_h1,
        "h1_ok": h1_text == expected_h1,
        "cards_cemetery_links_count": len(cards_links),
        "cards_cemetery_links_examples": cards_links[:10],
        "shown_count": shown_count,
        "total_count": total_count,
        "result_meta_ok": bool(shown_match) and total_count > 0,
        "has_found_zero_marker": bool(found_zero_pattern.search(html)),
        "has_packages_in_services_block": has_packages_in_services_block,
        "products_blocks": products_count,
        "products_after_faq": products_after_faq,
        "has_cem_filter_links": bool(re.search(r'id=["\']cemFilterLinks["\']', html, re.IGNORECASE)),
        "has_cem_seo_text": ("cem-seo-text" in html),
        "canonical": canonical_match.group(1) if canonical_match else "",
        "robots": robots_match.group(1) if robots_match else "",
        "hard_fail": bool(hard_fail_reasons),
        "hard_fail_reasons": hard_fail_reasons,
    }
    write_artifacts(case_name, html, cards_section_html, case_report)
    return case_report


def verify() -> dict:
    cases = [verify_case(name, url, h1) for name, url, h1 in VERIFY_CASES]
    case_map = {c["case"]: c for c in cases}
    for base_case, page2_case in [("base", "base_page2"), ("moskva", "moskva_page2"), ("mo", "mo_page2")]:
        first_base = (case_map.get(base_case, {}).get("cards_cemetery_links_examples") or [""])[0]
        first_page2 = (case_map.get(page2_case, {}).get("cards_cemetery_links_examples") or [""])[0]
        if first_base and first_page2 and first_base == first_page2:
            case_map[page2_case]["hard_fail"] = True
            case_map[page2_case]["hard_fail_reasons"].append("PAGE2_NOT_DIFFERENT_FROM_PAGE1")
    hard_fail_cases = [c["case"] for c in cases if c["hard_fail"]]
    return {
        "summary": {
            "cases_total": len(cases),
            "hard_fail_cases": hard_fail_cases,
            "hard_fail": bool(hard_fail_cases),
            "artifacts_dir": str(VERIFY_ARTIFACTS_DIR),
        },
        "cases": cases,
    }


def apply() -> None:
    if not LOCAL_WP_CONTENT.exists():
        raise FileNotFoundError(f"Missing file: {LOCAL_WP_CONTENT}")
    if not LOCAL_DATASET.exists():
        raise FileNotFoundError(f"Missing file: {LOCAL_DATASET}")
    if not LOCAL_URLS.exists():
        raise FileNotFoundError(f"Missing file: {LOCAL_URLS}")
    if not LOCAL_MU_PLUGIN.exists():
        raise FileNotFoundError(f"Missing file: {LOCAL_MU_PLUGIN}")

    prepare_wp_content()

    scp_upload(LOCAL_WP_CONTENT, REMOTE_WP_CONTENT)
    scp_upload(LOCAL_DATASET, REMOTE_DATASET)
    scp_upload(LOCAL_MU_PLUGIN, REMOTE_MU_PLUGIN)

    ssh(f'cd "{WP_ROOT}" && wp eval-file "{REMOTE_APPLY}" {POST_ID} "{REMOTE_WP_CONTENT}"')
    ssh(f'cd "{WP_ROOT}" && wp post update {POST_ID} --post_title="{H1_TITLE}"')
    ssh(f'cd "{WP_ROOT}" && wp post meta update {POST_ID} _yoast_wpseo_title "{SEO_TITLE}"')
    ssh(f'cd "{WP_ROOT}" && wp post meta update {POST_ID} _yoast_wpseo_metadesc "{SEO_DESC}"')
    ssh(f'cd "{WP_ROOT}" && wp post meta update {POST_ID} rank_math_title "{SEO_TITLE}"')
    ssh(f'cd "{WP_ROOT}" && wp post meta update {POST_ID} rank_math_description "{SEO_DESC}"')
    ssh(f'cd "{WP_ROOT}" && wp cache flush')
    ssh(
        "rm -rf "
        f'"{WP_ROOT}/wp-content/cache/wp-rocket/mosritual.net/cemeteries/{SLUG}*" '
        f'"{WP_ROOT}/wp-content/cache/wp-rocket/mosritual.net/cemeteries/{SLUG}/*"'
    )


def main() -> None:
    apply()
    report = verify()
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
