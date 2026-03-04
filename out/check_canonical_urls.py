import re
from urllib.request import Request, urlopen


URLS = [
    "https://mosritual.net/poleznaya-informaciya/neobkhodimye-dokumenty-na-pogrebenie/",
    "https://mosritual.net/kontakty/",
    "https://mosritual.net/services/",
]


def fetch(url: str) -> str:
    req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", "replace")


def main() -> None:
    for u in URLS:
        html = fetch(u)
        c = re.search(r'<link[^>]+rel=["\']canonical["\'][^>]*href=["\'](.*?)["\']', html, re.I | re.S)
        canon = c.group(1).strip() if c else ""
        print(u)
        print("  has_canonical=", bool(canon))
        if canon:
            print("  canonical=", canon)


if __name__ == "__main__":
    main()

