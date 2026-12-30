#!/usr/bin/env python3
"""Design review screenshots for the Popply portal shell.

    python3 tools/design_shots.py --prefix before          # local site/
    python3 tools/design_shots.py --prefix live --url https://popply-arcade.vercel.app

Writes to shots/design/: desktop 1280x800 (first viewport + full page),
mobile 390x844 (first viewport + full page), plus catalog and detail sheet.
"""
import os
import pathlib
import socket
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
OUT = ROOT / "shots" / "design"
OUT.mkdir(parents=True, exist_ok=True)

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
PREFIX = next((ARGS[i + 1] for i, a in enumerate(ARGS) if a == "--prefix"), "shot")
LANG = next((ARGS[i + 1] for i, a in enumerate(ARGS) if a == "--lang"), "en")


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
            browser = p.chromium.launch()

            for name, vw, vh, dsf in (("desktop", 1280, 800, 1), ("mobile", 390, 844, 2)):
                ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dsf)
                page = ctx.new_page()
                page.goto(base + "/index.html", wait_until="load")
                page.wait_for_timeout(700)
                if LANG == "ko":
                    page.evaluate("document.querySelector('[data-lang=\"ko\"]').click()")
                    page.wait_for_timeout(400)
                page.screenshot(path=str(OUT / ("%s-%s-1st.png" % (PREFIX, name))))
                page.screenshot(path=str(OUT / ("%s-%s-full.png" % (PREFIX, name))), full_page=True)
                # horizontal overflow check
                info = page.evaluate("""() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
                    h: document.documentElement.scrollHeight})""")
                print(name, info)
                # detail sheet
                page.evaluate("document.querySelector('.card[data-live=\"1\"] .details') && document.querySelector('.card[data-live=\"1\"] .details').click()")
                page.wait_for_timeout(500)
                page.screenshot(path=str(OUT / ("%s-%s-detail.png" % (PREFIX, name))))
                page.keyboard.press("Escape")
                page.wait_for_timeout(300)
                ctx.close()

            browser.close()
    finally:
        if server:
            server.terminate()


if __name__ == "__main__":
    main()
