#!/usr/bin/env bash
set -euo pipefail

DATE="${DATE:-$(date +%F)}"
OUT_DIR="${OUT_DIR:-docs/_cemeteries_data}"
mkdir -p "$OUT_DIR"

log(){ echo "[$(date +%T)] $*"; }

log "== Env checks =="
command -v php >/dev/null 2>&1 || { echo "ERROR: php not found"; exit 2; }
command -v wp  >/dev/null 2>&1 || { echo "ERROR: wp-cli not found"; exit 2; }

log "php: $(php -v | head -n 1)"
log "wp:  $(wp --info | head -n 1)"

log "== WP checks =="
wp core is-installed >/dev/null
echo "home: $(wp option get home)" | tee "$OUT_DIR/wp_env_${DATE}.txt"
echo "siteurl: $(wp option get siteurl)" | tee -a "$OUT_DIR/wp_env_${DATE}.txt"
echo "stylesheet: $(wp option get stylesheet)" | tee -a "$OUT_DIR/wp_env_${DATE}.txt"
echo "template: $(wp option get template)" | tee -a "$OUT_DIR/wp_env_${DATE}.txt"

log "== 1) Meta keys top300 (cemeteries) =="
wp db query "
SELECT pm.meta_key, COUNT(*) c
FROM wp_posts p
JOIN wp_postmeta pm ON pm.post_id=p.ID
WHERE p.post_type='cemeteries'
GROUP BY pm.meta_key
ORDER BY c DESC
LIMIT 300;
" --skip-column-names > "$OUT_DIR/meta_keys_top300_${DATE}.txt"

log "== 2) Candidate meta keys (addr/geo/phone/hours/etc) =="
wp db query "
SELECT DISTINCT pm.meta_key
FROM wp_posts p
JOIN wp_postmeta pm ON pm.post_id=p.ID
WHERE p.post_type='cemeteries'
AND (
  pm.meta_key LIKE '%addr%' OR pm.meta_key LIKE '%address%' OR
  pm.meta_key LIKE '%phone%' OR pm.meta_key LIKE '%tel%' OR pm.meta_key LIKE '%contact%' OR
  pm.meta_key LIKE '%lat%' OR pm.meta_key LIKE '%lng%' OR pm.meta_key LIKE '%lon%' OR
  pm.meta_key LIKE '%geo%' OR pm.meta_key LIKE '%coord%' OR
  pm.meta_key LIKE '%hour%' OR pm.meta_key LIKE '%time%' OR pm.meta_key LIKE '%work%' OR
  pm.meta_key LIKE '%map%' OR pm.meta_key LIKE '%route%' OR pm.meta_key LIKE '%metro%'
);
" --skip-column-names > "$OUT_DIR/meta_keys_candidates_${DATE}.txt"

log "== 3) ACF-like detection (field_*, _fieldname pairs) =="
wp db query "
SELECT COUNT(*) AS acf_field_key_rows
FROM wp_posts p
JOIN wp_postmeta pm ON pm.post_id=p.ID
WHERE p.post_type='cemeteries'
AND pm.meta_key LIKE 'field_%';
" --skip-column-names > "$OUT_DIR/acf_field_key_count_${DATE}.txt"

wp db query "
SELECT pm.meta_key, COUNT(*) c
FROM wp_posts p
JOIN wp_postmeta pm ON pm.post_id=p.ID
WHERE p.post_type='cemeteries'
AND (pm.meta_key LIKE 'field_%' OR pm.meta_key LIKE '\_%')
GROUP BY pm.meta_key
ORDER BY c DESC
LIMIT 120;
" --skip-column-names > "$OUT_DIR/acf_like_keys_top120_${DATE}.txt"

log "== 4) Sample-10 posts + candidate meta values =="
# Pick 10 latest cemeteries
wp post list --post_type=cemeteries --posts_per_page=10 --orderby=date --order=DESC --fields=ID,post_name,post_title --format=csv > "$OUT_DIR/sample_10_posts_${DATE}.csv"

# Dump meta for those 10 posts (all keys)
DATE="$DATE" OUT_DIR="$OUT_DIR" python3 - <<'PY'
import csv
import json
import os
import pathlib
import subprocess

date = os.environ.get("DATE")
out_dir = os.environ.get("OUT_DIR", "docs/_cemeteries_data")
posts_path = f"{out_dir}/sample_10_posts_{date}.csv"
meta_out = f"{out_dir}/sample_10_postmeta_{date}.json"

rows = []
with open(posts_path, newline="", encoding="utf-8") as f:
    r = csv.DictReader(f)
    for row in r:
        rows.append(row)

def wp_meta(pid):
    cmd = f"wp post meta list {pid} --format=json"
    raw = subprocess.check_output(["bash", "-lc", cmd], text=True)
    items = json.loads(raw) if raw.strip() else []
    m = {}
    for it in items:
        k = it.get("meta_key")
        v = it.get("meta_value")
        m.setdefault(k, []).append(v)
    return m

out = []
for row in rows:
    pid = row["ID"]
    out.append(
        {
            "ID": int(pid),
            "post_name": row.get("post_name", ""),
            "post_title": row.get("post_title", ""),
            "meta": wp_meta(pid),
        }
    )

pathlib.Path(meta_out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("Wrote", meta_out)
PY

log "== 5) Dataset mapping probe (slug/title -> dataset.id) =="
# Try to map using dataset JSON by exact title match and fallback by address substring.
DATE="$DATE" OUT_DIR="$OUT_DIR" python3 - <<'PY'
import csv
import json
import os
import pathlib
import re

date = os.environ.get("DATE")
out_dir = os.environ.get("OUT_DIR", "docs/_cemeteries_data")

dataset_paths = ["out/cemeteries_dataset.json", "wp-content/out/cemeteries_dataset.json"]
dataset = None
used = None
for p in dataset_paths:
    if os.path.exists(p):
        used = p
        dataset = json.loads(pathlib.Path(p).read_text("utf-8"))
        break

if dataset is None:
    print("Dataset not found in", dataset_paths)
    raise SystemExit(0)

def norm(s):
    s = (s or "").strip().lower()
    s = re.sub(r"\s+", " ", s)
    return s

by_name = {}
for it in dataset:
    by_name.setdefault(norm(it.get("name", "")), []).append(it)

posts_path = f"{out_dir}/sample_10_posts_{date}.csv"
rows = []
with open(posts_path, newline="", encoding="utf-8") as f:
    r = csv.DictReader(f)
    for row in r:
        rows.append(row)

matched = 0
pairs = []
for row in rows:
    title = row.get("post_title", "")
    cand = by_name.get(norm(title), [])
    if cand:
        matched += 1
        pairs.append(
            {
                "post_id": row["ID"],
                "post_title": title,
                "dataset_id": cand[0].get("id"),
                "dataset_name": cand[0].get("name"),
            }
        )
    else:
        pairs.append(
            {
                "post_id": row["ID"],
                "post_title": title,
                "dataset_id": None,
                "dataset_name": None,
            }
        )

out_path = f"{out_dir}/dataset_mapping_probe_{date}.json"
pathlib.Path(out_path).write_text(
    json.dumps(
        {
            "dataset_used": used,
            "matched_exact_name": matched,
            "total": len(rows),
            "pairs": pairs,
        },
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)
print("Wrote", out_path)
PY

log "== DONE =="
echo "Artifacts in: $OUT_DIR"
ls -la "$OUT_DIR" | sed -n '1,200p'
