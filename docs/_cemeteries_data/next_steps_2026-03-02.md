# Next steps (2026-03-02)

1. Run privileged inventory on production host (required)
- Execute exact commands with authenticated `wp-cli` to get active plugins, ACF tables, and full postmeta key distribution for `post_type=cemeteries`.
- Save outputs into this same folder for traceability.

2. Decide canonical source for factual fields
- If structured fields already exist in custom table/dataset (`cemeteries_dataset.json` or upstream XLSX/master table), choose it as source of truth.
- If not, create migration to postmeta (or ACF fields) with normalized keys: `cemetery_address`, `cemetery_lat`, `cemetery_lng`, `cemetery_phone`, `cemetery_opening_hours`.

3. Schema enrichment implementation
- Extend current `Place` JSON-LD only with factual non-empty values from source fields.
- Add `image` from thumbnail when `_thumbnail_id` resolves to media URL.
- Add `FAQPage` only when FAQ is stored as structured field/repeater; do not infer from free-text HTML.

4. Rollout strategy for 361 cemeteries
- Implement one schema builder path used by all cemetery templates (stitch and legacy outputs), so schema is template-agnostic.
- Run batch validation: HTTP 200, no mojibake, one SEO block, one FAQ block, required schema entities.

5. Gate before opening index
- Keep robots closed until data source is unified and schema enrichment is verified at scale.
- Then proceed with live SEO gate threshold on representative batch.