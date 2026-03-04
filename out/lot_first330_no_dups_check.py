import argparse
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


DATA_JSON = Path("/home/s/slavab1j/mosritual.net/public_html/cemetery_data/json/data.json")
DOCROOT = Path("/home/s/slavab1j/mosritual.net/public_html")
SCR_URL = "http://127.0.0.1/cemetery_data/scr.php?id={lot_id}&key={key}"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def sha1_file(path: Path) -> str:
    h = hashlib.sha1()
    with path.open("rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def request_scr(opener, lot_id: int, key: int, timeout: float):
    req = urllib.request.Request(
        SCR_URL.format(lot_id=lot_id, key=key),
        method="GET",
        headers={"Host": "mosritual.net", "User-Agent": "Mozilla/5.0"},
    )
    try:
        with opener.open(req, timeout=timeout) as resp:
            ct = (resp.headers.get("Content-Type") or "").lower()
            body = ""
            if "application/json" in ct:
                body = resp.read(4096).decode("utf-8", "ignore")
            return {
                "status": resp.status,
                "content_type": ct,
                "body": body,
                "location": (resp.headers.get("Location") or ""),
            }
    except urllib.error.HTTPError as e:
        ct = (e.headers.get("Content-Type") or "").lower() if e.headers else ""
        body = e.read(4096).decode("utf-8", "ignore")
        return {
            "status": e.code,
            "content_type": ct,
            "body": body,
            "location": (e.headers.get("Location") or "") if e.headers else "",
        }
    except Exception as ex:
        return {"status": -1, "content_type": "", "body": str(ex), "location": ""}


def classify(status: int, content_type: str, body: str) -> str:
    b = (body or "").lower()
    if status == 302:
        return "ok_redirect"
    if status == 200 and "application/json" in (content_type or ""):
        if "retry_later" in b:
            return "retry_later"
        if "error loading image" in b:
            return "no_image_or_unavailable"
        if '"error":true' in b:
            return "json_error_other"
        return "json_ok_other"
    if status == 503:
        return "http_503"
    if status == 403:
        return "http_403"
    if status == 500:
        return "http_500"
    if status == -1:
        return "network_error"
    return f"http_{status}"


def handle_one(opener, lot_id: int, key: int, timeout: float, retries: int):
    for attempt in range(retries):
        row = request_scr(opener, lot_id, key, timeout)
        cls = classify(row["status"], row["content_type"], row["body"])
        row["class"] = cls
        row["lot_id"] = lot_id
        row["key"] = key

        if cls in ("http_503", "network_error") and attempt < retries - 1:
            time.sleep(0.4 * (attempt + 1))
            continue

        if cls == "ok_redirect":
            loc = row.get("location", "")
            if loc.startswith("/"):
                file_path = DOCROOT / loc.lstrip("/")
                if file_path.exists() and file_path.is_file():
                    try:
                        row["sha1"] = sha1_file(file_path)
                        row["image_path"] = str(file_path)
                    except Exception as ex:
                        row["sha1_error"] = str(ex)
                else:
                    row["missing_file"] = str(file_path)
        return row

    return {
        "lot_id": lot_id,
        "key": key,
        "status": -1,
        "content_type": "",
        "body": "unreachable",
        "location": "",
        "class": "network_error",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=330)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=float, default=7.0)
    parser.add_argument("--retries", type=int, default=4)
    parser.add_argument("--out", type=str, required=True)
    args = parser.parse_args()

    payload = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    src = payload.get("list", [])[: args.limit]
    lot_ids = [int(x["id"]) for x in src if isinstance(x, dict) and x.get("id")]
    tasks = [(lot_id, key) for lot_id in lot_ids for key in (1, 2, 3)]

    opener = urllib.request.build_opener(NoRedirect())
    started = time.time()
    rows = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [
            pool.submit(handle_one, opener, lot_id, key, args.timeout, args.retries)
            for lot_id, key in tasks
        ]
        for fut in as_completed(futures):
            rows.append(fut.result())

    summary = {}
    for row in rows:
        summary[row["class"]] = summary.get(row["class"], 0) + 1

    hash_to_refs = {}
    for row in rows:
        sha1 = row.get("sha1")
        if not sha1:
            continue
        ref = f"{row['lot_id']}:{row['key']}"
        hash_to_refs.setdefault(sha1, []).append(ref)

    duplicates = {h: refs for h, refs in hash_to_refs.items() if len(refs) > 1}

    report = {
        "lots_checked": len(lot_ids),
        "requests_total": len(tasks),
        "elapsed_sec": round(time.time() - started, 2),
        "summary": summary,
        "unique_hashes": len(hash_to_refs),
        "duplicate_hash_groups": len(duplicates),
        "duplicate_refs_total": sum(len(v) for v in duplicates.values()),
        "duplicates": duplicates,
    }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
