# Auto Sitemap Audit

- Generated at: `2026-03-02T10:44:59Z`
- Sitemap index: `https://mosritual.net/sitemap_index.xml`

## Core Metrics
- Total sitemap files: `11`
- Total URLs (raw): `1557`
- Unique URLs: `1556`
- Cemeteries URLs: `334`
- Legacy for-order URLs in sitemap: `0`
- Legacy mesto URLs in sitemap: `0`
- Utility URLs in sitemap: `0`

## Checks
- `PASS` Sitemap index reachable: found 11 child sitemaps
- `PASS` No for-order URLs in sitemap: count=0
- `PASS` No legacy mesto URLs in sitemap: count=0
- `PASS` No utility URLs in sitemap: count=0
- `PASS` Sample cemetery pages return HTTP 200: 200:https://mosritual.net/cemeteries/yastrebkovskoe-kladbishhe/, 200:https://mosritual.net/cemeteries/shherbinskoe-centralnoe-kladbishhe/, 200:https://mosritual.net/cemeteries/shhurovskoe-kladbishhe/
- `PASS` No mojibake on sampled cemetery pages: sample_mojibake_hits=0

## Recommended Actions
- Keep only canonical `/cemeteries/` URLs in sitemap.
- Keep utility pages out of sitemap (`cart`, `checkout`, `my-account`).
- Keep legacy paths on 301 and monitor redirect chains.
- Re-run this audit after every bulk publish or URL-structure change.
