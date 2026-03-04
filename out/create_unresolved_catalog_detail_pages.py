#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(r"c:\SEO\out")))
sys.path.insert(0, str(Path(r"c:\SEO")))

import remote_apply_kladbishhe_catalog_page as catalog_apply
from scripts.create_missing_cemeteries_placeholders import (
    DEFAULT_SSH_HOST,
    DEFAULT_SSH_KEY,
    DEFAULT_WP_ROOT,
    apply_payload,
    fetch_posts_by_type,
)


DATASET_PATH = Path(r"c:\SEO\out\cemeteries_dataset.json")
URLS_PATH = Path(r"c:\SEO\out\cemeteries_urls.txt")
PLAN_PATH = Path(r"c:\SEO\out\unresolved_catalog_pages_plan.json")
RESULTS_PATH = Path(r"c:\SEO\out\unresolved_catalog_pages_results.txt")


def main(apply: bool = False) -> int:
    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    slug_set = catalog_apply.build_slug_set(URLS_PATH)
    existing_posts = fetch_posts_by_type(DEFAULT_SSH_KEY, DEFAULT_SSH_HOST, DEFAULT_WP_ROOT, "cemeteries")
    existing_slugs = {str(x.get("post_name") or "").strip() for x in existing_posts}

    payload: list[dict[str, str]] = []
    for row in dataset:
        title = str(row.get("name") or "").strip()
        if not title:
            continue
        if catalog_apply.resolve_slug(title, slug_set):
            continue
        candidates = catalog_apply.slug_candidates(title)
        if not candidates:
            continue
        slug = candidates[0]
        idx = 2
        while slug in existing_slugs:
            slug = f"{candidates[0]}-{idx}"
            idx += 1
        existing_slugs.add(slug)
        payload.append({"title": title, "slug": slug})

    PLAN_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"UNRESOLVED_TO_CREATE={len(payload)}")
    print(f"PLAN={PLAN_PATH}")

    if not apply:
        return 0

    result = apply_payload(DEFAULT_SSH_KEY, DEFAULT_SSH_HOST, DEFAULT_WP_ROOT, payload)
    RESULTS_PATH.write_text(result + "\n", encoding="utf-8")
    print(f"RESULTS={RESULTS_PATH}")
    return 0


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    raise SystemExit(main(apply=args.apply))
