from __future__ import annotations

import csv
import re
from pathlib import Path
import sys

sys.path.insert(0, str(Path(r"C:\SEO")))

from scripts.create_missing_cemeteries_placeholders import (
    DEFAULT_SSH_HOST,
    DEFAULT_SSH_KEY,
    DEFAULT_WP_ROOT,
    PLAN_CSV,
    RESULTS_TXT,
    apply_payload,
    fetch_posts_by_type,
    save_plan_csv,
    slugify,
)


MASTER_CSV = Path(r"C:\SEO\out\cemeteries_master_01032026.csv")


def norm_name(value: str) -> str:
    text = str(value or "").strip().lower().replace("ё", "е")
    text = re.sub(r"[^a-zа-я0-9 ]+", " ", text)
    text = re.sub(r"\bкладбище\b|\bкладбища\b", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def build_payload(master_titles: list[str], existing_posts: list[dict[str, str]]) -> list[dict[str, str]]:
    existing_norm = {norm_name(str(p.get("post_title") or "")) for p in existing_posts}
    existing_norm.discard("")

    existing_slugs = {str(p.get("post_name") or "").strip() for p in existing_posts}
    payload: list[dict[str, str]] = []
    batch_norm_seen: set[str] = set()
    batch_slugs = set(existing_slugs)

    for title in master_titles:
        n = norm_name(title)
        if not n:
            continue
        if n in existing_norm:
            continue
        if n in batch_norm_seen:
            continue
        batch_norm_seen.add(n)

        base_slug = slugify(title)
        slug = base_slug
        idx = 2
        while slug in batch_slugs:
            slug = f"{base_slug}-{idx}"
            idx += 1
        batch_slugs.add(slug)
        payload.append({"title": title, "slug": slug})

    return payload


def read_master_titles(path: Path) -> list[str]:
    rows = list(csv.DictReader(path.open("r", encoding="utf-8-sig", newline="")))
    titles = []
    for row in rows:
        t = str(row.get("Название") or "").strip()
        if t:
            titles.append(t)
    return titles


def main(apply: bool = False) -> int:
    ssh_key = DEFAULT_SSH_KEY
    ssh_host = DEFAULT_SSH_HOST
    wp_root = DEFAULT_WP_ROOT

    master_titles = read_master_titles(MASTER_CSV)
    existing_posts = fetch_posts_by_type(ssh_key, ssh_host, wp_root, "cemeteries")
    payload = build_payload(master_titles, existing_posts)
    save_plan_csv(payload)

    print(f"MASTER_TITLES={len(master_titles)}")
    print(f"EXISTING_POSTS={len(existing_posts)}")
    print(f"TO_CREATE_PLAN={len(payload)}")
    print(f"PLAN_FILE={PLAN_CSV}")

    if not apply:
        return 0

    result = apply_payload(ssh_key, ssh_host, wp_root, payload)
    RESULTS_TXT.write_text(result + "\n", encoding="utf-8")
    print(f"RESULTS_FILE={RESULTS_TXT}")
    return 0


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    raise SystemExit(main(apply=args.apply))
