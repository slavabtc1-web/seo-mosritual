# Fields inventory (2026-03-02)

## Scope and method
- Environment in this workspace has no `wp` binary (`wp-cli` is unavailable), so direct `wp plugin list` / `wp db query` could not be executed from here.
- Data profiled via public REST endpoints (`/wp-json/wp/v2/cemeteries`) and public page JSON-LD extraction for a sample.
- Existing local artifacts reviewed: `out/cem_meta_key_counts.sql`, `out/cem_meta_keys.sql`, `out/post_8598_meta.csv`.

## ACF presence checks
- Public API namespaces do not include `acf/v3`.
- Public endpoint `/wp-json/wp/v2/plugins` exists but returns `401`, so active plugin list is not readable anonymously.
- In publicly exposed cemeteries REST `meta`, ACF linkage signatures were not observed (`field_XXXXXXXX`, `_fieldname`).

## Public cemeteries meta keys (aggregated)
- Total cemeteries fetched via REST: 373
- Distinct public `meta` keys: 1
- Full list with counts: `meta_keys_top200_2026-03-02.txt`
- Candidate semantic keys list: `meta_keys_candidates_2026-03-02.txt`

## Findings relevant to rich Place schema
- Public REST meta for cemeteries exposes only key(s) intended for rendering helpers (currently observed key: `inline_featured_image`).
- No public structured meta keys for `address`, `geo`, `telephone`, `opening hours` found.
- Page-level JSON-LD already contains `Place` + `additionalType: Cemetery` (from theme rollout), but enrichment fields are usually absent unless another source is wired.

## Likely data locations
- SEO/indexing keys are in `wp_postmeta` (e.g., `rank_math_*`, `_yoast_*`, `_thumbnail_id`) per local snapshot `out/post_8598_meta.csv`.
- Catalog card factual fields (address/lat/lon/metro) are present in dataset-driven SSR logic (`wp-content/mu-plugins/aaa-cemeteries-catalog-ssr.php` reads `out/cemeteries_dataset.json`), but this is catalog flow, not guaranteed per-single post meta.
