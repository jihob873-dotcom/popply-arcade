#!/usr/bin/env python3
"""Build and verify the itch.io upload for Core Breaker.

    python3 tools/build_itch.py             # build downloads/core-breaker-itch-web.zip + verify it runs
    python3 tools/build_itch.py --no-verify # build only

The zip holds index.html at its root (what itch.io's HTML player opens) plus a
short README. The Vercel analytics loader and the canonical link are removed from
the copy, because itch.io serves the file from its own html.itch.zone origin.
"""
from __future__ import annotations

import pathlib
import re
import shutil
import socket
import subprocess
import sys
import time
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "site" / "games" / "core-breaker" / "index.html"
OUT_DIR = ROOT / "downloads"
ZIP_PATH = OUT_DIR / "core-breaker-itch-web.zip"

README = """Core Breaker — 24-stage breakout campaign
Popply · https://popply-arcade.vercel.app/games/core-breaker/

HOW TO PLAY
  Drag / move the mouse, or use the left and right arrow keys, to slide the paddle.
  Click, tap, or press SPACE to launch the ball.
  Clear every breakable block to finish a stage. Steel plates never break.
  Clear a stage without losing a life for three stars; the stage map keeps your
  stars and unlocked stages in this browser (localStorage). P pauses.

  Touch: drag anywhere to move, tap to launch. Works in landscape and portrait.

BUILD
  One HTML file. No libraries, no network requests, no accounts, no analytics.
  Sound is generated in the browser (WebAudio); mute with the speaker button.

LICENCE
  (c) 2026 Popply. All rights reserved. Play freely; do not redistribute this
  build without permission.
"""


def build_html() -> str:
    html = SRC.read_text(encoding="utf-8")
    html = re.sub(r"<!-- POPPLY_ANALYTICS -->.*?<!-- /POPPLY_ANALYTICS -->\n?", "", html, count=1, flags=re.S)
    # itch serves the page from its own origin: a canonical to our domain would be wrong there
    html = re.sub(r'<link rel="canonical"[^>]*>\n?', "", html)
    html = re.sub(r'<meta property="og:url"[^>]*>\n?', "", html)
    html = html.replace('<meta property="og:type" content="website">',
                        '<meta property="og:type" content="website">\n'
                        '<meta name="generator" content="Popply build_itch.py">')
    assert "_vercel/insights" not in html, "analytics loader survived the strip"
    return html


def build_zip(html: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("index.html", html)
        z.writestr("README.txt", README)
    print(f"wrote {ZIP_PATH.relative_to(ROOT)} ({ZIP_PATH.stat().st_size / 1024:.1f} KB)")


def verify() -> int:
    """Unpack to a scratch dir, serve it the way itch's player does, and play a stage."""
    import os
    tmp = ROOT / "shots" / "itch-verify"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    with zipfile.ZipFile(ZIP_PATH) as z:
        names = z.namelist()
        z.extractall(tmp)
    print("zip entries:", names)

    os.environ["FONTCONFIG_FILE"] = "/tmp/popply-fonts.conf"
    os.environ.setdefault("LD_LIBRARY_PATH", str(ROOT / "tools" / "libs"))
    from playwright.sync_api import sync_playwright

    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
                           cwd=str(tmp), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.0)
    ok = True
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
            ctx = b.new_context(viewport={"width": 1024, "height": 700}, device_scale_factor=2)
            pg = ctx.new_page()
            errors, failed = [], []
            pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.on("requestfailed", lambda r: failed.append(r.url))
            pg.goto(f"http://127.0.0.1:{port}/index.html", wait_until="load")
            pg.wait_for_timeout(1200)
            has_hook = pg.evaluate("() => !!window.__CB")
            title = pg.title()
            pg.evaluate("() => { const g = window.__CB; g.start(1); g.launch(); }")
            pg.wait_for_timeout(1200)
            st = pg.evaluate("() => { const s = window.__CB.state; return {screen: s.screen, ballLive: !!(s.ball && s.ball.live), bricksLeft: s.bricksLeft, lives: s.lives}; }")
            pg.screenshot(path=str(ROOT / "shots" / "itch-zip-play.png"))
            print("hook:", has_hook, "| title:", title)
            print("state:", st)
            print("console errors:", errors)
            print("failed requests:", failed)
            ok = has_hook and st["screen"] == "play" and st["ballLive"] and not errors and not failed
            b.close()
    finally:
        srv.terminate()
    print("ZIP PLAYS:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main() -> int:
    html = build_html()
    build_zip(html)
    if "--no-verify" in sys.argv:
        return 0
    return verify()


if __name__ == "__main__":
    raise SystemExit(main())
