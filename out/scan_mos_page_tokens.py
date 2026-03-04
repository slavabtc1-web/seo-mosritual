import pathlib

s = pathlib.Path(r"C:\SEO\out\_mos_place_5321037.html").read_text(encoding="utf-8", errors="ignore")
for token in ["eas-public-api", "photos/", "photo/", "easritual.mos.ru", "place/", "fetch(", "axios"]:
    idx = 0
    hits = 0
    print("\nTOKEN", token)
    while True:
        i = s.find(token, idx)
        if i == -1:
            break
        hits += 1
        print(s[max(0, i - 120): i + 200])
        idx = i + len(token)
        if hits >= 8:
            break
    print("hits_shown", hits)
