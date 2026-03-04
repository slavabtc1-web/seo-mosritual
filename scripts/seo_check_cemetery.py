#!/usr/bin/env python3
import argparse
import json
import re
import sys
from urllib.request import Request, urlopen


def fetch_html(url: str) -> str:
    req = Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache",
        },
    )
    with urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", "ignore")


def extract_jsonld_types(html: str):
    scripts = re.findall(
        r"<script[^>]+type=[\"']application/ld\+json[\"'][^>]*>(.*?)</script>",
        html,
        flags=re.I | re.S,
    )
    types = []
    parse_errors = 0

    def walk(node):
        if isinstance(node, dict):
            t = node.get("@type")
            if isinstance(t, list):
                types.extend(t)
            elif isinstance(t, str):
                types.append(t)
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    for script in scripts:
        payload = script.strip()
        if not payload:
            continue
        try:
            data = json.loads(payload)
            walk(data)
        except Exception:
            parse_errors += 1

    return scripts, types, parse_errors


def check(title: str, ok: bool, fail_msg: str, pass_msg: str):
    state = "PASS" if ok else "FAIL"
    msg = pass_msg if ok else fail_msg
    points = 20 if ok else 0
    return {"title": title, "ok": ok, "state": state, "msg": msg, "points": points}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--url",
        default="https://mosritual.net/cemeteries/akulovskoe-kladbishhe/",
        help="Cemetery URL to validate",
    )
    args = parser.parse_args()

    html = fetch_html(args.url)
    scripts, types, parse_errors = extract_jsonld_types(html)
    type_set = set(types)

    has_faq = "FAQPage" in type_set
    has_breadcrumb = "BreadcrumbList" in type_set
    has_place_or_cemetery = "Place" in type_set or "Cemetery" in type_set

    has_commerce_marker = 'id="cemetery-commerce"' in html
    has_faq_marker = 'id="cemetery-faq"' in html
    has_mobile_logic_marker = "commerce-collapsible" in html
    has_unique_facts = (
        "Полезные особенности Акуловского кладбища" in html
        or 'id="cemetery-unique-facts"' in html
    )

    results = [
        check(
            "JSON-LD FAQPage",
            has_faq and parse_errors == 0,
            "FAQPage не найден в JSON-LD или есть ошибки парсинга JSON-LD.",
            "FAQPage найден и JSON-LD парсится корректно.",
        ),
        check(
            "JSON-LD BreadcrumbList",
            has_breadcrumb and parse_errors == 0,
            "BreadcrumbList не найден в JSON-LD или есть ошибки парсинга JSON-LD.",
            "BreadcrumbList найден и JSON-LD парсится корректно.",
        ),
        check(
            "JSON-LD Place/Cemetery",
            has_place_or_cemetery and parse_errors == 0,
            "Place/Cemetery не найден в JSON-LD или есть ошибки парсинга JSON-LD.",
            "Place/Cemetery найден и JSON-LD парсится корректно.",
        ),
        check(
            "Mobile commerce markers",
            has_commerce_marker and has_faq_marker and has_mobile_logic_marker,
            "Нет обязательных mobile-маркеров: #cemetery-commerce, #cemetery-faq или commerce-collapsible.",
            "Найдены #cemetery-commerce, #cemetery-faq и маркеры mobile-сворачивания.",
        ),
        check(
            "Unique facts block",
            has_unique_facts,
            "Блок уникальных фактов не найден (заголовок/якорь).",
            "Блок уникальных фактов найден.",
        ),
    ]

    score = sum(item["points"] for item in results)
    status = "PASS" if score >= 95 else "WARN" if score >= 75 else "FAIL"
    top_fixes = [f"- {r['msg']}" for r in results if not r["ok"]]

    print(f"URL: {args.url}")
    print(f"LD_JSON_SCRIPTS: {len(scripts)}")
    print(f"JSON_PARSE_ERRORS: {parse_errors}")
    print(f"TYPES: {sorted(type_set)}")
    print("")
    print("CHECKS:")
    for r in results:
        print(f"[{r['state']}] {r['title']}: {r['msg']}")
    print("")
    print(f"SCORE: {score}/100")
    print(f"STATUS: {status}")
    print("Top fixes:")
    if top_fixes:
        print("\n".join(top_fixes))
    else:
        print("- none")

    return 0 if score >= 95 else 1


if __name__ == "__main__":
    sys.exit(main())
