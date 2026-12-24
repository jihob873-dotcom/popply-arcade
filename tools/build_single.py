#!/usr/bin/env python3
"""Build the single-file Popply portal for the Pickle mini-app.

The static site (site/) loads each game with an <iframe src="games/...">.
The mini-app runs one .html file, so this build inlines every game document
into `window.__INLINE_GAMES`; the portal then feeds them to the iframe with
`srcdoc` instead of a path. Nothing else differs.

The build also trims the weight of the single file (QC M-06: < 600 KB):
  * every inline <script> / <style> is minified with esbuild when an esbuild
    binary is available (env ESBUILD_BIN, PATH, tools/bin, or a node_modules
    copy in the workspace); otherwise a conservative pure-Python minifier
    removes comments and redundant whitespace without touching string/regex
    literals;
  * HTML comments, blank lines and leading indentation are dropped;
  * JSON-LD, the inline game blob and any script with src= are left untouched.
The served site/ files are never modified by this — only pickle/popply-arcade.html.

Usage: python3 tools/build_single.py [--no-minify]
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
OUT = ROOT / "pickle" / "popply-arcade.html"
TARGET_BYTES = 600 * 1024  # QC M-06
HARD_CAP_BYTES = 1024 * 1024  # QC M-06 exception (v15): absolute ceiling when the 10th game is inlined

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
    ("slamlane", SITE / "games" / "slamlane" / "index.html"),
]


# --------------------------------------------------------------------------
# minifiers
# --------------------------------------------------------------------------
def find_esbuild():
    """Locate an esbuild binary, or None (the Python fallback then runs)."""
    cands = []
    env = os.environ.get("ESBUILD_BIN")
    if env:
        cands.append(env)
    w = shutil.which("esbuild")
    if w:
        cands.append(w)
    cands.append(str(ROOT / "tools" / "bin" / "esbuild"))
    cands.append(str(ROOT / "node_modules" / "esbuild" / "bin" / "esbuild"))
    ws = ROOT.parent.parent  # the shared workspace root
    try:
        for p in sorted(ws.glob("*/node_modules/esbuild/bin/esbuild")):
            cands.append(str(p))
        for p in sorted((ws / "tools-node").glob("*/bin/esbuild")):
            cands.append(str(p))
    except OSError:
        pass
    for c in cands:
        try:
            cp = pathlib.Path(c)
            if cp.is_file() and os.access(str(cp), os.X_OK):
                return str(cp)
        except OSError:
            continue
    return None


ESBUILD = find_esbuild()

_IDENT = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_$")
_KW_BEFORE_REGEX = {"return", "typeof", "instanceof", "in", "of", "new", "delete", "void",
                    "throw", "case", "do", "else", "yield", "await"}
_REGEX_PREV_PUNCT = set("({[,;:!?=&|+-*%<>~^")


def minify_js_fallback(src):
    """Conservative comment/whitespace strip that respects strings and regex literals."""
    out = []
    i, n = 0, len(src)
    prev = ""  # last identifier/keyword or punctuation char (for regex detection)

    def regex_allowed():
        if prev == "":
            return True
        if prev in _KW_BEFORE_REGEX:
            return True
        return len(prev) == 1 and prev in _REGEX_PREV_PUNCT

    while i < n:
        c = src[i]
        if c in " \t\r\n\f\v":
            while i < n and src[i] in " \t\r\n\f\v":
                i += 1
            out.append(" ")
            continue
        if c == "/" and i + 1 < n and src[i + 1] == "/":
            while i < n and src[i] != "\n":
                i += 1
            continue
        if c == "/" and i + 1 < n and src[i + 1] == "*":
            j = src.find("*/", i + 2)
            i = n if j < 0 else j + 2
            out.append(" ")
            continue
        if c in "'\"" or c == "`":
            q = c
            j = i + 1
            while j < n:
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == q:
                    j += 1
                    break
                j += 1
            out.append(src[i:j])
            i = j
            prev = "str"
            continue
        if c == "/" and regex_allowed():
            j = i + 1
            in_cls = False
            while j < n:
                ch = src[j]
                if ch == "\\":
                    j += 2
                    continue
                if ch == "[":
                    in_cls = True
                elif ch == "]":
                    in_cls = False
                elif ch == "/" and not in_cls:
                    j += 1
                    break
                elif ch == "\n":
                    break
                j += 1
            while j < n and src[j].isalpha():
                j += 1
            out.append(src[i:j])
            i = j
            prev = "regex"
            continue
        if c in _IDENT:
            j = i
            while j < n and src[j] in _IDENT:
                j += 1
            word = src[i:j]
            out.append(word)
            i = j
            prev = word
            continue
        out.append(c)
        i += 1
        prev = c

    s = "".join(out)

    def need_space(a, b):
        if a in _IDENT and b in _IDENT:
            return True
        if a == b and a in "+-":
            return True
        if a == "/" and b in "/*":
            return True
        return False

    res = []
    for k, ch in enumerate(s):
        if ch == " ":
            if res and res[-1] == " ":
                continue
            a = res[-1] if res else ""
            b = s[k + 1] if k + 1 < len(s) else ""
            if a and b and need_space(a, b):
                res.append(ch)
            continue
        res.append(ch)
    return "".join(res).strip()


def minify_css_fallback(src):
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    out = []
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if c in "'\"":
            j = i + 1
            while j < n:
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == c:
                    j += 1
                    break
                j += 1
            out.append(src[i:j])
            i = j
            continue
        if c in " \t\r\n\f":
            while i < n and src[i] in " \t\r\n\f":
                i += 1
            out.append(" ")
            continue
        out.append(c)
        i += 1
    t = "".join(out)
    t = re.sub(r"\s*([{};:,>])\s*", r"\1", t)
    t = t.replace(";}", "}")
    return t.strip()


def _esbuild(args, code):
    p = subprocess.run([ESBUILD] + args, input=code.encode("utf-8"), capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode("utf-8", "replace")[:300])
    return p.stdout.decode("utf-8").strip()


def minify_js(code):
    if not code.strip():
        return code
    if ESBUILD:
        try:
            return _esbuild(["--minify", "--loader=js", "--log-level=error"], code)
        except Exception as exc:  # noqa: BLE001 — fall back rather than fail the build
            print("esbuild js failed, using Python fallback: %s" % exc, file=sys.stderr)
    return minify_js_fallback(code)


def minify_css(code):
    if not code.strip():
        return code
    if ESBUILD:
        try:
            return _esbuild(["--minify", "--loader=css", "--log-level=error"], code)
        except Exception as exc:  # noqa: BLE001
            print("esbuild css failed, using Python fallback: %s" % exc, file=sys.stderr)
    return minify_css_fallback(code)


SCRIPT_RE = re.compile(r"<script\b([^>]*)>(.*?)</script>", re.S | re.I)
STYLE_RE = re.compile(r"<style\b([^>]*)>(.*?)</style>", re.S | re.I)
COMMENT_RE = re.compile(r"<!--(?!\[if).*?-->", re.S)


def minify_document(html):
    """Minify one full HTML document (inline scripts/styles + HTML whitespace)."""

    def _script(m):
        attrs, body = m.group(1), m.group(2)
        low = attrs.lower()
        if ("application/ld+json" in low or "application/json" in low
                or 'data-min="off"' in low or "popply-inline-games" in low
                or re.search(r"\bsrc\s*=", low)):
            return m.group(0)
        return "<script" + attrs + ">" + minify_js(body) + "</script>"

    def _style(m):
        attrs, body = m.group(1), m.group(2)
        return "<style" + attrs + ">" + minify_css(body) + "</style>"

    html = SCRIPT_RE.sub(_script, html)
    html = STYLE_RE.sub(_style, html)
    html = COMMENT_RE.sub("", html)
    lines = [ln.strip() for ln in html.split("\n")]
    return "\n".join(ln for ln in lines if ln)


def main() -> int:
    no_minify = "--no-minify" in sys.argv[1:]
    index = (SITE / "index.html").read_text(encoding="utf-8")
    sources = {}
    raw_size = 0
    for gid, path in GAMES:
        if not path.exists():
            print(f"missing game: {path}", file=sys.stderr)
            return 1
        # each game document is inlined: drop its analytics block too
        doc = re.sub(r"<!-- POPPLY_ANALYTICS -->.*?<!-- /POPPLY_ANALYTICS -->\n?",
                     "", path.read_text(encoding="utf-8"), count=1, flags=re.S)
        raw_size += len(doc.encode("utf-8"))
        sources[gid] = doc if no_minify else minify_document(doc)

    # JSON is valid JS; escaping "</" keeps the HTML parser from closing our <script>.
    blob = json.dumps(sources, ensure_ascii=False).replace("</", "<\\/")

    marker = "<script>\n(function(){\n  'use strict';"
    if marker not in index:
        print("portal script marker not found", file=sys.stderr)
        return 1

    inject = (
        "<script id=\"popply-inline-games\">\n"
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

    if not no_minify:
        html = minify_document(html)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    size = OUT.stat().st_size
    tool = "esbuild" if ESBUILD else "python-fallback"
    print(f"wrote {OUT.relative_to(ROOT)} ({size/1024:.1f} KB, {size} bytes) with {len(sources)} games "
          f"[minify: {'off' if no_minify else tool}]")
    for gid, s in sources.items():
        print(f"  - {gid}: {len(s.encode('utf-8'))/1024:.1f} KB")
    if size > HARD_CAP_BYTES:
        print(f"ERROR: {size/1024:.1f} KB is over the {HARD_CAP_BYTES/1024:.0f} KB absolute ceiling (QC M-06)", file=sys.stderr)
        return 1
    if size > TARGET_BYTES:
        print(f"WARNING: {size/1024:.1f} KB is over the {TARGET_BYTES/1024:.0f} KB target (QC M-06); "
              f"v15 exception allows up to {HARD_CAP_BYTES/1024:.0f} KB with 10 games inlined", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
