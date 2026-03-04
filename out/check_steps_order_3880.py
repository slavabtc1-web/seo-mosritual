import re
from urllib.request import Request, urlopen


URL = "https://mosritual.net/poleznaya-informaciya/neobkhodimye-dokumenty-na-pogrebenie/"


def strip_tags(s: str) -> str:
    return re.sub(r"<[^>]+>", " ", s or "")


def main() -> None:
    req = Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(req, timeout=60) as resp:
        html = resp.read().decode("utf-8", "replace")

    m = re.search(r"<ol[^>]*>(.*?)</ol>", html, flags=re.I | re.S)
    if not m:
        print("NO_OL")
        return
    lis = re.findall(r"<li[^>]*>(.*?)</li>", m.group(1), flags=re.I | re.S)
    items = [" ".join(strip_tags(x).split()) for x in lis]
    def safe(s: str) -> str:
        return (s or "").encode("unicode_escape").decode("ascii", "ignore")
    for i, t in enumerate(items, 1):
        print(f"{i}. {safe(t)}")


if __name__ == "__main__":
    main()

