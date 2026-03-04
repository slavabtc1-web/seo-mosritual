import csv
import json
import shutil
from pathlib import Path
from urllib.parse import urlparse

base = Path(r"C:\home\s\slavab1j\tools\mosritual_seo_pass1")
out = base / "out"
phase_dir = out / "cemeteries_phase1"
profiles_src = out / "profiles"
kernels_src = out / "kernels"

results_src = out / "results_cemeteries_phase1.csv"
summary_src = out / "summary_cemeteries_phase1.txt"
urls_src = Path(r"C:\SEO\out\cemeteries_urls.txt")
kernel_src = out / "kernel_cemeteries_phase1.csv"
kernel_top_src = out / "kernel_cemeteries_top200.csv"

phase_profiles = phase_dir / "profiles"
phase_kernels = phase_dir / "kernels"
phase_profiles.mkdir(parents=True, exist_ok=True)
phase_kernels.mkdir(parents=True, exist_ok=True)

# helpers

def url_to_slug(url: str) -> str:
    parsed = urlparse(url)
    path = parsed.path.strip("/")
    if not path:
        return "home"
    slug = path.replace("/", "_").replace("-", "_")
    return "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in slug)[:120] or "page"

# load target urls from results file (authoritative for this phase)
target_urls = []
with results_src.open("r", encoding="utf-8", newline="") as f:
    r = csv.DictReader(f)
    for row in r:
        u = (row.get("url") or "").strip()
        if u:
            target_urls.append(u)

# copy profile/kernel jsons
copied_profiles = 0
copied_kernels = 0
for u in target_urls:
    slug = url_to_slug(u)
    p_src = profiles_src / f"{slug}.json"
    k_src = kernels_src / f"{slug}.json"
    if p_src.exists():
        shutil.copy2(p_src, phase_profiles / p_src.name)
        copied_profiles += 1
    if k_src.exists():
        shutil.copy2(k_src, phase_kernels / k_src.name)
        copied_kernels += 1

# copy summary/result/kernel files
shutil.copy2(results_src, phase_dir / "results.csv")
shutil.copy2(summary_src, phase_dir / "summary.txt")
if urls_src.exists():
    shutil.copy2(urls_src, phase_dir / "urls.txt")
if kernel_src.exists():
    shutil.copy2(kernel_src, phase_dir / "kernel_global.csv")
if kernel_top_src.exists():
    shutil.copy2(kernel_top_src, phase_dir / "kernel_top200.csv")

# write manifest
manifest = {
    "target_urls": len(target_urls),
    "profiles_copied": copied_profiles,
    "kernels_copied": copied_kernels,
    "source_results": str(results_src),
}
(phase_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

print(f"PHASE_DIR={phase_dir}")
print(f"URLS={len(target_urls)}")
print(f"PROFILES={copied_profiles}")
print(f"KERNELS={copied_kernels}")
