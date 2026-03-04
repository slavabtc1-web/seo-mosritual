import argparse
import json
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


DATA_JSON = Path("/home/s/slavab1j/mosritual.net/public_html/cemetery_data/json/data.json")
BASE_URL = "http://127.0.0.1/cemetery_data/scr.php?id={lot_id}&key={key}"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def classify(status: int, content_type: str, body: str) -> str:
    ct = (content_type or "").lower()
    b = (body or "").lower()
    if status == 302:
        return "ok_redirect"
    if status == 200 and "application/json" in ct:
        if "retry_later" in b:
            return "retry_later"
        if "error loading image" in b:
            return "no_image_or_unavailable"
        if '"error":true' in b:
            return "json_error_other"
        return "json_ok_other"
    if status == 403:
        return "forbidden"
    if status == 500:
        return "http_500"
    if status == -1:
        return "network_error"
    return f"http_{status}"


def request_one(opener, lot_id: int, key: int, timeout: float):
    url = BASE_URL.format(lot_id=lot_id, key=key)
    req = urllib.request.Request(
        url,
        method="GET",
        headers={"Host": "mosritual.net", "User-Agent": "Mozilla/5.0"},
    )
    try:
        with opener.open(req, timeout=timeout) as resp:
            ct = resp.headers.get("Content-Type", "")
            body = ""
            if "application/json" in ct.lower():
                body = resp.read(4096).decode("utf-8", "ignore")
            return {"lot_id": lot_id, "key": key, "status": resp.status, "content_type": ct, "body": body}
    except urllib.error.HTTPError as e:
        ct = e.headers.get("Content-Type", "") if e.headers else ""
        body = e.read(4096).decode("utf-8", "ignore")
        return {"lot_id": lot_id, "key": key, "status": e.code, "content_type": ct, "body": body}
    except Exception as ex:
        return {"lot_id": lot_id, "key": key, "status": -1, "content_type": "", "body": str(ex)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--limit", type=int, default=150)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--timeout", type=float, default=4.0)
    parser.add_argument("--out", type=str, required=True)
    args = parser.parse_args()

    payload = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    source = payload.get("list", [])
    chunk = source[args.offset : args.offset + args.limit]
    lot_ids = [int(x["id"]) for x in chunk if isinstance(x, dict) and x.get("id")]
    tasks = [(lot_id, key) for lot_id in lot_ids for key in (1, 2, 3)]

    opener = urllib.request.build_opener(NoRedirect())
    started = time.time()
    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(request_one, opener, lot_id, key, args.timeout) for lot_id, key in tasks]
        for fut in as_completed(futures):
            row = fut.result()
            row["class"] = classify(row["status"], row["content_type"], row["body"])
            results.append(row)

    summary = {}
    by_lot = {}
    for row in results:
        summary[row["class"]] = summary.get(row["class"], 0) + 1
        by_lot.setdefault(str(row["lot_id"]), []).append(row["class"])

    problematic_ids = sorted(
        int(k) for k, classes in by_lot.items() if any(c != "ok_redirect" for c in classes)
    )

    report = {
        "offset": args.offset,
        "limit": args.limit,
        "lots_in_chunk": len(lot_ids),
        "requests_total": len(tasks),
        "elapsed_sec": round(time.time() - started, 2),
        "summary": summary,
        "problematic_lot_ids": problematic_ids,
    }
    Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
