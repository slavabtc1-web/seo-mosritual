from __future__ import annotations

from pathlib import Path


TARGET = Path(__file__).resolve().parent / "khramy_catalog_mock.html"
REQUIRED_MARKERS = [
    'id="itemListSchema"',
    '"organizationSchema"',
    '"localBusinessSchema"',
    '"productOfferSchema"',
]


def main() -> None:
    text = TARGET.read_text(encoding="utf-8")
    missing = [x for x in REQUIRED_MARKERS if x not in text]
    if missing:
        print("Schema check: FAIL")
        for item in missing:
            print("Missing:", item)
        raise SystemExit(1)
    print("Schema check: OK")


if __name__ == "__main__":
    main()
