import json
import pathlib
import ssl
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed


DATA_JSON = pathlib.Path("/home/s/slavab1j/mosritual.net/public_html/cemetery_data/json/data.json")
OUT_JSON = pathlib.Path("/home/s/slavab1j/mosritual.net/public_html/cemetery_data/tmp/warm_next150_report.json")
BASE = "https://mosritual.net/cemetery_data/scr.php?id={id}&key={key}"
LIMIT = 150
WORKERS = 8
TIMEOUT = 12


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_once(opener, lot_id: int, key: int):
    url = BASE.format(id=lot_id, key=key)
    req = urllib.request.Request(url, method="GET")
    try:
        with opener.open(req, timeout=TIMEOUT) as resp:
            ct = (resp.headers.get("Content-Type") or "").lower()
            body = b""
            if "application/json" in ct:
                body = resp.read(4096)
            return {"lot_id": lot_id, "key": key, "status": resp.status, "content_type": ct, "body": body.decode("utf-8", "ignore")}
    except urllib.error.HTTPError as e:
        ct = (e.headers.get("Content-Type") or "").lower() if e.headers else ""
        body = e.read(4096).decode("utf-8", "ignore")
        location = (e.headers.get("Location") if e.headers else "") or ""
        return {
            "lot_id": lot_id,
            "key": key,
            "status": e.code,
            "content_type": ct,
            "location": location,
            "body": body,
        }
    except Exception as ex:
        return {"lot_id": lot_id, "key": key, "status": -1, "error": str(ex)}


def classify(result: dict) -> str:
    status = result.get("status")
    body = (result.get("body") or "").lower()
    if status == 302:
        return "ok_redirect"
    if status == 200 and "application/json" in (result.get("content_type") or ""):
        if "retry_later" in body:
            return "retry_later"
        if "error loading image" in body:
            return "no_image_or_unavailable"
        return "json_response"
    if status in (500, 404, 403):
        return f"http_{status}"
    if status == -1:
        return "network_error"
    return "other"


def main():
    payload = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    lots = payload.get("list", [])[:LIMIT]
    lot_ids = [int(x["id"]) for x in lots if isinstance(x, dict) and x.get("id")]

    ctx = ssl.create_default_context()
    opener = urllib.request.build_opener(NoRedirect(), urllib.request.HTTPSHandler(context=ctx))

    tasks = [(lot_id, key) for lot_id in lot_ids for key in (1, 2, 3)]
    results = []
    started = time.time()
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        fut_map = {ex.submit(fetch_once, opener, lot_id, key): (lot_id, key) for lot_id, key in tasks}
        for fut in as_completed(fut_map):
            results.append(fut.result())

    summary = {}
    for r in results:
        cls = classify(r)
        summary[cls] = summary.get(cls, 0) + 1
        r["class"] = cls

    report = {
        "lots_requested": len(lot_ids),
        "photo_requests": len(tasks),
        "elapsed_sec": round(time.time() - started, 2),
        "summary": summary,
        "results_sample": results[:120],
    }
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
