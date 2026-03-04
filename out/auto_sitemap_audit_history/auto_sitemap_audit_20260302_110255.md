# Auto Sitemap Audit

- Generated at: `2026-03-02T11:02:55Z`
- Sitemap index: `https://mosritual.net/sitemap_index.xml`

## Core Metrics
- Total sitemap files: `11`
- Total URLs (raw): `1585`
- Unique URLs: `1583`
- Cemeteries URLs: `361`
- Legacy for-order URLs in sitemap: `0`
- Legacy mesto URLs in sitemap: `0`
- Utility URLs in sitemap: `0`

## Checks
- `PASS` Sitemap index reachable: found 11 child sitemaps
- `PASS` No for-order URLs in sitemap: count=0
- `PASS` No legacy mesto URLs in sitemap: count=0
- `PASS` No utility URLs in sitemap: count=0
- `PASS` Sample cemetery pages return HTTP 200: 200:https://mosritual.net/cemeteries/alabushevskoe-kladbishhe-5/, 200:https://mosritual.net/cemeteries/khovanskoe-kladbishhe-zapadnoe/, 200:https://mosritual.net/cemeteries/ivanovskoe-kladbishhe/
- `PASS` No mojibake on sampled cemetery pages: sample_mojibake_hits=0

## Recommended Actions
- Keep only canonical `/cemeteries/` URLs in sitemap.
- Keep utility pages out of sitemap (`cart`, `checkout`, `my-account`).
- Keep legacy paths on 301 and monitor redirect chains.
- Re-run this audit after every bulk publish or URL-structure change.
