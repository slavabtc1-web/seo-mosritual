import re
from urllib.request import Request, urlopen


URL = "https://mosritual.net/poleznaya-informaciya/gorodskie-uchrezhdeniya/zagsy-moskvy/"


def main() -> None:
    req = Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(req, timeout=60) as resp:
        html = resp.read().decode("utf-8", "replace")

    has_phrase = "Главное управление ЗАГС Московской области" in html
    strong_num_count = len(re.findall(r"<strong>\d+\.", html))
    print("has_main_phrase=", has_phrase)
    print("strong_num_count=", strong_num_count)


if __name__ == "__main__":
    main()

