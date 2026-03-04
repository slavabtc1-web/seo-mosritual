import re
from urllib.request import Request, urlopen


URL = "https://mosritual.net/poleznaya-informaciya/neobkhodimye-dokumenty-na-pogrebenie/"


def main() -> None:
    req = Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(req, timeout=60) as resp:
        html = resp.read().decode("utf-8", "replace")

    def safe(s: str) -> str:
        return (s or "").encode("unicode_escape").decode("ascii", "ignore")

    # meta description tags (could be multiple)
    md_tags = re.findall(r'(<meta[^>]+name=["\']description["\'][^>]*>)', html, re.I | re.S)
    md = ""
    if md_tags:
        m = re.search(r'content=["\'](.*?)["\']', md_tags[0], re.I | re.S)
        if m:
            md = m.group(1).strip()

    # canonical link
    canon = ""
    c = re.search(r'<link[^>]+rel=["\']canonical["\'][^>]*href=["\'](.*?)["\']', html, re.I | re.S)
    if c:
        canon = c.group(1).strip()

    print("has_new_desc=", "Какие документы нужны для похорон" in html)
    print("meta_desc_count=", len(md_tags))
    if md_tags:
        print("meta_desc_tag_0=", safe(md_tags[0]))
        if len(md_tags) > 1:
            print("meta_desc_tag_1=", safe(md_tags[1]))
    print("meta_desc=", safe(md))
    print("canonical=", canon)
    print("has_rankmath_marker=", ("rank-math" in html) or ("rankmath" in html))
    print("canonical_word_count=", html.lower().count("canonical"))


if __name__ == "__main__":
    main()

