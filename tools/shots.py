#!/usr/bin/env python3
"""Capture the Popply screenshots used in the QC reports.

    python3 tools/shots.py            # local site/
    python3 tools/shots.py --url ...  # deployed site
"""
import os
import pathlib
import socket
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
SHOTS = ROOT / "shots"
SHOTS.mkdir(exist_ok=True)

_LIBS = ROOT / "tools" / "libs"
if _LIBS.is_dir():
    os.environ["LD_LIBRARY_PATH"] = str(_LIBS) + (
        ":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
_FONTS = ROOT / "tools" / "fonts.conf"
if _FONTS.is_file():
    os.environ.setdefault("FONTCONFIG_FILE", str(_FONTS))

from playwright.sync_api import sync_playwright  # noqa: E402

ARGS = sys.argv[1:]
URL = next((ARGS[i + 1].rstrip("/") for i, a in enumerate(ARGS) if a == "--url"), None)
PREFIX = next((ARGS[i + 1] for i, a in enumerate(ARGS) if a == "--prefix"), "v2")


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def main():
    server = None
    base = URL
    if not base:
        port = free_port()
        server = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
                                  cwd=str(SITE), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1.2)
        base = "http://127.0.0.1:%d" % port
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])

            # desktop lobby
            ctx = browser.new_context(viewport={"width": 1440, "height": 900})
            page = ctx.new_page()
            page.goto(base + "/index.html", wait_until="load")
            page.wait_for_timeout(900)
            page.screenshot(path=str(SHOTS / (PREFIX + "-desktop-lobby.png")))
            page.evaluate("window.scrollTo(0, 640)")
            page.wait_for_timeout(400)
            page.screenshot(path=str(SHOTS / (PREFIX + "-desktop-catalog.png")))
            page.evaluate("window.scrollTo(0, 1300)")
            page.wait_for_timeout(400)
            page.screenshot(path=str(SHOTS / (PREFIX + "-desktop-about.png")))
            page.evaluate("window.scrollTo(0, 0)")
            # open the new game and play a little
            page.evaluate("window.__PORTAL.open('neon-orbit')")
            page.wait_for_selector(".player.on")
            page.wait_for_timeout(900)
            page.screenshot(path=str(SHOTS / (PREFIX + "-desktop-player.png")))
            page.evaluate("""() => { const w = document.querySelector('#pFrame').contentWindow;
                w.__NO.start(); }""")
            page.wait_for_timeout(500)
            for i in range(4):
                page.evaluate("""() => { const w = document.querySelector('#pFrame').contentWindow;
                    w.__NO.spawn(w.__NO.state.lane, 0.9); w.__NO.tap(); }""")
                page.wait_for_timeout(420)
            page.screenshot(path=str(SHOTS / (PREFIX + "-desktop-game4.png")))
            ctx.close()

            # mobile lobby + player
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                      is_mobile=True, has_touch=True)
            page = ctx.new_page()
            page.goto(base + "/index.html", wait_until="load")
            page.wait_for_timeout(900)
            page.screenshot(path=str(SHOTS / (PREFIX + "-mobile-lobby.png")))
            page.evaluate("window.scrollTo(0, 700)")
            page.wait_for_timeout(350)
            page.screenshot(path=str(SHOTS / (PREFIX + "-mobile-cards.png")))
            page.evaluate("window.scrollTo(0, 0)")
            page.evaluate("window.__PORTAL.open('neon-orbit')")
            page.wait_for_selector(".player.on")
            page.wait_for_timeout(900)
            page.screenshot(path=str(SHOTS / (PREFIX + "-mobile-player.png")))
            page.evaluate("""() => { const w = document.querySelector('#pFrame').contentWindow;
                const N = w.__NO; N.start(); N.clearRocks();
                N.spawn(N.state.lane, 0.9); }""")
            page.wait_for_timeout(150)
            page.evaluate("""() => { const w = document.querySelector('#pFrame').contentWindow;
                const N = w.__NO; N.tap(); N.spawn(N.state.lane, 2.2); N.spawn(1 - N.state.lane, 3.4); }""")
            page.wait_for_timeout(1100)
            page.screenshot(path=str(SHOTS / (PREFIX + "-game4-play.png")))
            page.evaluate("""() => { const w = document.querySelector('#pFrame').contentWindow;
                w.__NO.forceOver(); }""")
            page.wait_for_timeout(1400)
            page.screenshot(path=str(SHOTS / (PREFIX + "-game4-over.png")))
            ctx.close()

            # korean lobby
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                      is_mobile=True, has_touch=True)
            page = ctx.new_page()
            page.goto(base + "/index.html", wait_until="load")
            page.wait_for_timeout(600)
            page.click('[data-lang="ko"]')
            page.wait_for_timeout(500)
            page.screenshot(path=str(SHOTS / (PREFIX + "-mobile-ko.png")))
            ctx.close()

            browser.close()
    finally:
        if server:
            server.terminate()
    print("shots written to", SHOTS)


if __name__ == "__main__":
    main()
