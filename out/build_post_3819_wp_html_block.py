from pathlib import Path
import re

SRC = Path(r"C:\SEO\out\khramy_catalog_mock.html")
DST = Path(r"C:\SEO\out\post_3819_wp_content.html")


def main() -> None:
    html = SRC.read_text(encoding="utf-8")
    style_chunks = re.findall(r"<style[^>]*>[\s\S]*?</style>", html, flags=re.I)
    style_bundle = "\n".join(style_chunks).strip()
    m = re.search(r"<body[^>]*>([\s\S]*?)</body>", html, flags=re.I)
    body = m.group(1).strip() if m else html
    payload = (style_bundle + "\n\n" + body).strip() if style_bundle else body
    # Gutenberg HTML block: protects raw JS/HTML from wpautop paragraph wrapping.
    out = "<!-- wp:html -->\n" + payload + "\n<!-- /wp:html -->\n"
    DST.write_text(out, encoding="utf-8")
    print(f"written: {DST}")


if __name__ == "__main__":
    main()

