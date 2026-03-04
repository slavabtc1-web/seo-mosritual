import re
from collections import Counter
from urllib.request import Request, urlopen


URL = "https://mosritual.net/poleznaya-informaciya/neobkhodimye-dokumenty-na-pogrebenie/"


def fetch(url: str) -> tuple[int, str]:
    req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(req, timeout=60) as resp:
        status = getattr(resp, "status", 200)
        body = resp.read()
        # Use declared charset when possible; fallback to utf-8 replace
        ctype = resp.headers.get("Content-Type", "")
    html = body.decode("utf-8", errors="replace")
    return status, html


def strip_tags(s: str) -> str:
    return re.sub(r"<[^>]+>", " ", s or "")


def first_group(pat: str, html: str) -> str:
    m = re.search(pat, html, flags=re.I | re.S)
    return (m.group(1).strip() if m else "")


def main() -> None:
    status, html = fetch(URL)

    title = first_group(r"<title>(.*?)</title>", html)
    meta_desc = first_group(r"<meta[^>]+name=['\"]description['\"][^>]+content=['\"](.*?)['\"]", html)
    canonical = first_group(r"<link[^>]+rel=['\"]canonical['\"][^>]+href=['\"](.*?)['\"]", html)
    h1_raw = first_group(r"<h1[^>]*>(.*?)</h1>", html)
    h1 = " ".join(strip_tags(h1_raw).split())
    h2_raw = re.findall(r"<h2[^>]*>(.*?)</h2>", html, flags=re.I | re.S)
    h2 = [" ".join(strip_tags(x).split()) for x in h2_raw]
    h2_counts = Counter([x for x in h2 if x])
    dup_h2 = {k: v for k, v in h2_counts.items() if v > 1}

    has_faq_schema = bool(re.search(r"schema\.org/(FAQPage|Question)", html, flags=re.I))
    questions = len(re.findall(r"itemtype=['\"]https?://schema\.org/Question['\"]", html, flags=re.I))

    # quick content sanity
    has_intro_phrase = ("Необходимые документы на погребение" in html) or ("документы на погребение" in html.lower())
    has_bo13_strong = "БО-13" in html or "БО‑13" in html
    has_form16 = "Форма №16" in html or "форма №16" in html
    has_sk = "Следственного комитета" in html or "Следственный комитет" in html

    def safe(s: str) -> str:
        # Avoid Windows console encoding issues
        return (s or "").encode("unicode_escape").decode("ascii", "ignore")

    print(f"HTTP={status}")
    print(f"TITLE={safe(title)}")
    print(f"META_DESC={safe(meta_desc)}")
    print(f"CANONICAL={canonical}")
    print(f"H1={safe(h1)}")
    print(f"H2_COUNT={len(h2)}")
    # Print duplicates safely
    print("H2_DUPLICATES=" + safe(str(dup_h2)))
    print(f"FAQ_SCHEMA={has_faq_schema}")
    print(f"FAQ_QUESTION_COUNT={questions}")
    print(f"HAS_INTRO_PHRASE={has_intro_phrase}")
    print(f"MENTIONS_BO13={has_bo13_strong}")
    print(f"MENTIONS_FORM16={has_form16}")
    print(f"MENTIONS_SK={has_sk}")


if __name__ == "__main__":
    main()

