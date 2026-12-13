#!/usr/bin/env python3
"""Render site/assets/og.png (1200x630) from the live lobby layout."""
import os, pathlib, socket, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
os.environ["LD_LIBRARY_PATH"] = str(ROOT / "tools" / "libs")
os.environ.setdefault("FONTCONFIG_FILE", str(ROOT / "tools" / "fonts.conf"))
from playwright.sync_api import sync_playwright

s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
                       cwd=str(SITE), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.2)
try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        pg.goto("http://127.0.0.1:%d/index.html" % port, wait_until="load")
        pg.wait_for_timeout(1400)
        out = SITE / "assets" / "og.png"
        pg.screenshot(path=str(out))
        print("wrote", out, out.stat().st_size // 1024, "KB")
        b.close()
finally:
    srv.terminate()
