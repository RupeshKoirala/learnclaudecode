#!/usr/bin/env python3
"""Turn a built site/ into redirect stubs pointing at the canonical domain.

Used only by the GitHub Pages workflow, so the old github.io address forwards
to https://cc.rupeshkoirala.com/ page by page. Usage: python3 tools/redirect_pages.py site
"""
import sys
from pathlib import Path

TARGET = "https://cc.rupeshkoirala.com/"
STUB = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<title>Moved to cc.rupeshkoirala.com</title>'
        '<link rel="canonical" href="{url}"><meta http-equiv="refresh" content="0; url={url}">'
        '</head><body><p>This course has moved to <a href="{url}">{url}</a>.</p></body></html>\n')
# On a missing page, keep the path after /learnclaudecode/ and send it to the same path on the new domain.
NOT_FOUND = STUB.replace('</head>', '<script>location.replace("' + TARGET +
                         '" + location.pathname.replace(/^\\/learnclaudecode\\/?/, "") + location.hash)</script></head>')


def main(root):
    site = Path(root)
    for page in site.rglob("*.html"):
        rel = page.relative_to(site).as_posix()
        url = TARGET + ("" if rel == "index.html" else rel)
        page.write_text((NOT_FOUND if rel == "404.html" else STUB).format(url=TARGET if rel == "404.html" else url),
                        encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "site")
