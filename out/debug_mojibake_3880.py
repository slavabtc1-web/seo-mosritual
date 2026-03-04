from urllib.request import Request, urlopen


URL = "https://mosritual.net/poleznaya-informaciya/neobkhodimye-dokumenty-na-pogrebenie/"


def main() -> None:
    req = Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(req, timeout=60) as resp:
        body = resp.read()
        status = getattr(resp, "status", 200)
        ctype = resp.headers.get("Content-Type", "")
    html = body.decode("utf-8", errors="replace")

    bads = [("LATIN_ETH", "Ð"), ("LATIN_N_TILDE", "Ñ"), ("REPLACEMENT", "\uFFFD")]
    print(f"HTTP={status}")
    print(f"Content-Type={ctype}")
    for name, ch in bads:
        print(f"count({name})={html.count(ch)}")

    for name, ch in bads:
        idx = html.find(ch)
        if idx != -1:
            start = max(0, idx - 120)
            end = min(len(html), idx + 240)
            snippet = html[start:end].replace("\n", " ")
            # Print as escaped ASCII to avoid console encoding issues
            snippet_esc = snippet.encode("unicode_escape").decode("ascii", "ignore")
            print(f"\nFIRST {name} AT {idx}\n{snippet_esc}")
            break


if __name__ == "__main__":
    main()

