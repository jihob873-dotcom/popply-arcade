#!/usr/bin/env python3
"""Build the single-file Popply portal for the Pickle mini-app.

The static site (site/) loads each game with an <iframe src="games/...">.
The mini-app runs one .html file, so this build inlines both game documents
into `window.__INLINE_GAMES`; the portal then feeds them to the iframe with
`srcdoc` instead of a path. Nothing else differs.

Usage: python3 tools/build_single.py
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
OUT = ROOT / "pickle" / "popply-arcade.html"

GAMES = [
    ("core-breaker", SITE / "games" / "core-breaker" / "index.html"),
    ("neon-orbit", SITE / "games" / "neon-orbit" / "index.html"),
    ("stack-pulse", SITE / "games" / "stack-pulse" / "index.html"),
    ("berry-perfect", SITE / "games" / "berry-perfect" / "index.html"),
    ("2048-blitz", SITE / "games" / "2048-blitz" / "index.html"),
    ("beat-drop", SITE / "games" / "beat-drop" / "index.html"),
    ("merge-meadow", SITE / "games" / "merge-meadow" / "index.html"),
    ("sky-hopper", SITE / "games" / "sky-hopper" / "index.html"),
    ("orbit-snap", SITE / "games" / "orbit-snap" / "index.html"),
]


def main() -> int:
    index = (SITE / "index.html").read_text(encoding="utf-8")
    sources = {}
    for gid, path in GAMES:
        if not path.exists():
            print(f"missing game: {path}", file=sys.stderr)
            return 1
        # each game document is inlined verbatim: drop its analytics block too
        sources[gid] = re.sub(r"<!-- POPPLY_ANALYTICS -->.*?<!-- /POPPLY_ANALYTICS -->\n?",
                              "", path.read_text(encoding="utf-8"), count=1, flags=re.S)

    # JSON is valid JS; escaping "</" keeps the HTML parser from closing our <script>.
    blob = json.dumps(sources, ensure_ascii=False).replace("</", "<\\/")

    marker = "<script>\n(function(){\n  'use strict';"
    if marker not in index:
        print("portal script marker not found", file=sys.stderr)
        return 1

    inject = (
        "<script>\n"
        "/* inline game documents (single-file build) */\n"
        "window.__INLINE_GAMES = " + blob + ";\n"
        "</script>\n\n" + marker
    )
    html = index.replace(marker, inject, 1)

    # the mini-app is not served from Vercel: /_vercel/insights/script.js would only 404
    html = re.sub(r"<!-- POPPLY_ANALYTICS -->.*?<!-- /POPPLY_ANALYTICS -->\n?", "", html, count=1, flags=re.S)

    # the mini-app has no sibling pages: drop the legal links instead of leaving dead <a>
    html = re.sub(
        r'<div class="foot-links" id="footLinks">.*?</div>',
        '<div class="foot-links" id="footLinks" hidden></div>',
        html, count=1, flags=re.S)
    html = html.replace("</style>", "#footLinks{display:none}\n</style>", 1)
    html = html.replace("<title>Popply — Free Browser Games</title>",
                        "<title>Popply 아케이드</title>", 1)
    html = html.replace('<meta name="theme-color" content="#F4F3EE">',
                        '<meta name="theme-color" content="#F4F3EE">\n<meta name="apple-mobile-web-app-capable" content="yes">', 1)
    # a single file has no site origin: drop the canonical/og:url tags that would point at the web build
    html = re.sub(r'<link rel="canonical"[^>]*>\n?', '', html)
    html = re.sub(r'<meta property="og:url"[^>]*>\n?', '', html)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    size = OUT.stat().st_size
    print(f"wrote {OUT.relative_to(ROOT)} ({size/1024:.1f} KB) with {len(sources)} games")
    for gid, s in sources.items():
        print(f"  - {gid}: {len(s)/1024:.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
