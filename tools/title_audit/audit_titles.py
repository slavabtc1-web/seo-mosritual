import argparse
import asyncio
import csv
import html
import random
import re
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx
from bs4 import BeautifulSoup


def add_cache_bust(url: str, stamp: int, idx: int) -> str:
    parts = urlsplit(url.strip())
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query["chk"] = f"{stamp}-{idx}"
    new_query = urlencode(query, doseq=True)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, new_query, parts.fragment))


def normalize_title(value: str) -> str:
    if not value:
        return ""
    value = html.unescape(value)
    value = re.sub(r"[\u2012\u2013\u2014\u2015\u2212]+", "-", value)
    value = re.sub(r"\s+", " ", value).strip().lower()
    return value


def parse_html_fields(body: str):
    soup = BeautifulSoup(body or "", "html.parser")
    title_tag = soup.find("title")
    title = title_tag.get_text(" ", strip=True) if title_tag else ""

    canonical = ""
    canonical_tag = soup.find("link", rel=lambda x: x and "canonical" in str(x).lower())
    if canonical_tag and canonical_tag.has_attr("href"):
        canonical = canonical_tag["href"].strip()

    og_title = ""
    og_tag = soup.find("meta", attrs={"property": "og:title"})
    if not og_tag:
        og_tag = soup.find("meta", attrs={"name": "og:title"})
    if og_tag and og_tag.has_attr("content"):
        og_title = og_tag["content"].strip()

    return title, canonical, og_title


async def fetch_one(
    client: httpx.AsyncClient,
    sem: asyncio.Semaphore,
    url: str,
    idx: int,
    stamp: int,
):
    req_url = add_cache_bust(url, stamp, idx)
    t0 = time.perf_counter()
    status = 0
    final_url = ""
    title = ""
    canonical = ""
    og_title = ""
    err = ""

    try:
        async with sem:
            await asyncio.sleep(random.uniform(0.05, 0.15))
            resp = await client.get(req_url)
        status = int(resp.status_code)
        final_url = str(resp.url)
        title, canonical, og_title = parse_html_fields(resp.text)
    except Exception as e:  # noqa: BLE001
        err = str(e).strip().replace("\n", " ")[:500]

    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    row = {
        "url": url,
        "status": status,
        "final_url": final_url,
        "title": title,
        "title_norm": normalize_title(title),
        "canonical": canonical,
        "og_title": og_title,
        "fetch_ms": elapsed_ms,
        "err": err,
    }
    return row


async def run_pass(
    urls: List[str],
    concurrency: int,
    out_csv_path: Path,
    timeout_sec: float,
    ua: str,
):
    out_csv_path.parent.mkdir(parents=True, exist_ok=True)
    stamp = int(time.time())
    sem = asyncio.Semaphore(concurrency)

    results: Dict[str, Dict[str, str]] = {}
    fail_429_503: List[str] = []

    async with httpx.AsyncClient(
        follow_redirects=True,
        timeout=httpx.Timeout(timeout_sec),
        headers={"User-Agent": ua, "Accept": "text/html,*/*;q=0.9"},
    ) as client:
        tasks = [asyncio.create_task(fetch_one(client, sem, u, i, stamp)) for i, u in enumerate(urls)]

        with out_csv_path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "url",
                    "status",
                    "final_url",
                    "title",
                    "title_norm",
                    "canonical",
                    "og_title",
                    "fetch_ms",
                    "err",
                ],
            )
            writer.writeheader()

            done = 0
            total = len(tasks)
            for coro in asyncio.as_completed(tasks):
                row = await coro
                writer.writerow(row)
                f.flush()
                results[row["url"]] = row
                if int(row["status"]) in (429, 503):
                    fail_429_503.append(row["url"])
                done += 1
                if done % 100 == 0 or done == total:
                    print(f"[pass concurrency={concurrency}] {done}/{total}")

    return results, fail_429_503


def write_final_csv(path: Path, rows: List[Dict[str, str]]):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "url",
                "status",
                "final_url",
                "title",
                "title_norm",
                "canonical",
                "og_title",
                "fetch_ms",
                "err",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)


def write_summary(path: Path, rows: List[Dict[str, str]]):
    ok = sum(1 for r in rows if 200 <= int(r["status"] or 0) < 400 and not r["err"])
    errors = len(rows) - ok

    by_title = defaultdict(list)
    empty_title = []
    for r in rows:
        norm = r["title_norm"]
        by_title[norm].append(r["url"])
        if not norm:
            empty_title.append(r["url"])

    dup_counter = Counter({k: len(v) for k, v in by_title.items() if k and len(v) > 1})
    top_dups = dup_counter.most_common(30)

    with path.open("w", encoding="utf-8") as f:
        f.write(f"total={len(rows)}\n")
        f.write(f"ok={ok}\n")
        f.write(f"errors={errors}\n")
        f.write(f"empty_title_count={len(empty_title)}\n\n")

        f.write("TOP 30 DUPS (title_norm)\n")
        f.write("=" * 80 + "\n")
        if not top_dups:
            f.write("No duplicate non-empty title_norm values found.\n")
        else:
            for i, (title_norm, count) in enumerate(top_dups, start=1):
                sample_urls = by_title[title_norm][:5]
                f.write(f"{i:02d}. count={count} | title_norm={title_norm}\n")
                for u in sample_urls:
                    f.write(f"    - {u}\n")
                f.write("\n")

        f.write("\nTOP EMPTY TITLE URLS (up to 30)\n")
        f.write("=" * 80 + "\n")
        for u in empty_title[:30]:
            f.write(f"- {u}\n")


def read_urls(path: Path) -> List[str]:
    urls = []
    seen = set()
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        u = raw.strip().lstrip("\ufeff")
        if not u or u.startswith("#"):
            continue
        if u not in seen:
            urls.append(u)
            seen.add(u)
    return urls


async def main_async(args):
    in_path = Path(args.input)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    urls = read_urls(in_path)
    print(f"Loaded URLs: {len(urls)}")

    pass1_csv = out_dir / "results_pass1.csv"
    pass2_csv = out_dir / "results_pass2_retry.csv"
    final_csv = out_dir / "results.csv"
    summary_path = out_dir / "summary.txt"

    ua = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    )

    results1, throttled = await run_pass(
        urls=urls,
        concurrency=args.concurrency,
        out_csv_path=pass1_csv,
        timeout_sec=args.timeout,
        ua=ua,
    )

    results = dict(results1)
    if throttled:
        retry_urls = sorted(set(throttled))
        print(f"Detected {len(retry_urls)} throttled URLs (429/503). Retrying with concurrency={args.fallback_concurrency} ...")
        results2, _ = await run_pass(
            urls=retry_urls,
            concurrency=args.fallback_concurrency,
            out_csv_path=pass2_csv,
            timeout_sec=args.timeout,
            ua=ua,
        )
        results.update(results2)

    final_rows = [results[u] for u in urls if u in results]
    write_final_csv(final_csv, final_rows)
    write_summary(summary_path, final_rows)
    print(f"Saved: {final_csv}")
    print(f"Saved: {summary_path}")


def build_parser():
    p = argparse.ArgumentParser(description="Multithreaded title audit")
    p.add_argument("--input", default="urls.txt", help="Input URLs file")
    p.add_argument("--out-dir", default="out", help="Output directory")
    p.add_argument("--concurrency", type=int, default=30, help="Primary concurrency")
    p.add_argument("--fallback-concurrency", type=int, default=10, help="Fallback concurrency on 429/503")
    p.add_argument("--timeout", type=float, default=20.0, help="Request timeout seconds")
    return p


if __name__ == "__main__":
    parser = build_parser()
    args = parser.parse_args()
    asyncio.run(main_async(args))
