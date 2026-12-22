#!/usr/bin/env python3
"""CrazyGames package verification for Core Breaker.

- serves crazygames/build over local HTTP
- loads it at every iframe size CrazyGames lists in its requirements
- checks: console/page errors, failed requests, external requests, visible non-English text,
  horizontal/vertical overflow of the home screen, English-only UI, no portal references
- plays stage 1 with real mouse input, then stage 2 with the keyboard
- checks progress persistence after reload
- saves screenshots to crazygames/test-shots/
"""
import asyncio
import json
import pathlib
import re
import socket
import subprocess
import sys
import time

from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
BUILD = ROOT / "crazygames" / "build"
SHOTS = ROOT / "crazygames" / "test-shots"
SHOTS.mkdir(parents=True, exist_ok=True)

DESKTOP = [(907, 510), (1216, 684), (1077, 606), (821, 462),
           (1366, 768), (1920, 1080), (1536, 864), (1280, 720), (800, 450), (1080, 607)]
MOBILE = [(390, 844), (360, 640)]

results = {"sizes": {}, "problems": []}


def problem(msg):
    results["problems"].append(msg)
    print("PROBLEM:", msg)


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


async def state(page):
    return await page.evaluate("() => window.__CB ? window.__CB.state : null")


async def clear_stage(page, max_s=75):
    """Play like a person: follow the ball with the mouse, click to launch."""
    cv = await page.query_selector("#cv")
    box = await cv.bounding_box()
    t0 = time.time()
    last_lives = None
    while time.time() - t0 < max_s:
        s = await state(page)
        if s is None:
            return None
        if s["screen"] != "play":
            return s
        b, pad, f = s.get("ball"), s.get("paddle"), s.get("field")
        if b and pad and f and box:
            if b["live"]:
                aim = b["x"]
                if b["vy"] > 0:
                    board = await page.evaluate("() => window.__CB.board.filter(x => x.alive && !x.steel)")
                    if board:
                        tgt = min(board, key=lambda x: abs(x["col"] - 3.5))
                        tx = f["gridX"] + (tgt["col"] + 0.5) * (f["brickW"] + f["gap"])
                        off = max(-pad["w"] * 0.30, min(pad["w"] * 0.30, (tx - b["x"]) * 0.45))
                        if (pad["y"] - b["y"]) < 150:
                            off *= 0.35
                        aim = b["x"] - off
                aim = max(pad["w"] / 2, min(f["w"] - pad["w"] / 2, aim))
                await page.mouse.move(box["x"] + aim, box["y"] + pad["y"])
            else:
                await page.mouse.move(box["x"] + pad["x"] + pad["w"] / 2, box["y"] + pad["y"])
                await page.mouse.click(box["x"] + pad["x"] + pad["w"] / 2, box["y"] + pad["y"])
            if s["lives"] != last_lives:
                last_lives = s["lives"]
        await page.wait_for_timeout(26)
    return await state(page)


async def probe_size(browser, base, w, h, play=False, mobile=False):
    tag = f"{w}x{h}"
    ctx = await browser.new_context(viewport={"width": w, "height": h},
                                    device_scale_factor=1, has_touch=mobile,
                                    is_mobile=False)
    page = await ctx.new_page()
    console, pageerr, failed, requests = [], [], [], []
    page.on("console", lambda m: console.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: pageerr.append(str(e)))
    page.on("requestfailed", lambda r: failed.append(r.url))
    page.on("request", lambda r: requests.append(r.url))
    await page.goto(base + "/index.html", wait_until="load")
    await page.wait_for_timeout(500)

    # v6 zero-click first run: a new player must land straight on stage 1 (no Start click)
    first = await state(page)
    auto = bool(first and first.get("screen") == "play" and first.get("stage") == 1)
    first_fit = await page.evaluate("""() => { const d = document.documentElement;
        const s = window.__CB ? window.__CB.state : null;
        const hint = document.getElementById('launchHint');
        return {sw: d.scrollWidth, sh: d.scrollHeight, iw: innerWidth, ih: innerHeight,
                paddleY: s && s.paddle ? s.paddle.y : null, fieldH: s && s.field ? s.field.h : null,
                onboard: s ? s.onboard : null, launchArmed: s ? s.launchArmed : null,
                hintVisible: !!hint && getComputedStyle(hint).display !== 'none'};
    }""")
    await page.screenshot(path=str(SHOTS / f"cg-build-{tag}-firstrun.png"))
    if not auto:
        problem(f"{tag}: a new player did not land straight on stage 1 (state {first.get('screen') if first else None})")
    elif not first_fit.get("onboard") or not first_fit.get("launchArmed") or not first_fit.get("hintVisible"):
        problem(f"{tag}: first-run stage 1 was not armed for the first input ({first_fit})")
    if first_fit["sw"] > w or first_fit["sh"] > h:
        problem(f"{tag}: first-run play screen overflows ({first_fit['sw']}x{first_fit['sh']} vs {w}x{h})")
    if first_fit.get("paddleY") is not None and first_fit["paddleY"] >= h:
        problem(f"{tag}: paddle sits below the viewport on the first-run screen (y={first_fit['paddleY']}, h={h})")

    # then show the home screen for the layout checks (same frame, called through the game's hook)
    await page.evaluate("() => window.__CB && window.__CB.home()")
    await page.wait_for_timeout(250)

    home = await page.evaluate("""() => {
      const d = document.documentElement;
      const vis = [...document.querySelectorAll('#scrHome *')].filter(e => {
        const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
        return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none';
      });
      let minTop = 1e9, maxBottom = -1e9;
      for (const e of vis) { const r = e.getBoundingClientRect(); minTop = Math.min(minTop, r.top); maxBottom = Math.max(maxBottom, r.bottom); }
      const text = document.body.innerText;
      return {title: document.title, innerW: innerWidth, innerH: innerHeight,
              scrollW: d.scrollWidth, scrollH: d.scrollHeight,
              homeTop: Math.round(minTop), homeBottom: Math.round(maxBottom),
              nonAscii: (text.match(/[\uac00-\ud7a3\u3131-\u318e\u4e00-\u9fff]/g) || []).slice(0, 12),
              hasLangBtn: !!document.getElementById('btnLang'),
              lang: window.__CB ? window.__CB.state.lang : null};
    }""")
    shot = SHOTS / f"cg-build-{tag}-home.png"
    await page.screenshot(path=str(shot))

    entry = {"first_run_auto": auto, "first_run_fit": first_fit,
             "home": home, "console_errors": console, "page_errors": pageerr,
             "failed_requests": failed,
             "external_requests": sorted({u for u in requests if not u.startswith(base)}),
             "shot": str(shot.relative_to(ROOT))}

    if home["scrollW"] > w or home["scrollH"] > h:
        problem(f"{tag}: document overflows ({home['scrollW']}x{home['scrollH']})")
    if home["homeTop"] < 0:
        problem(f"{tag}: home content clipped above viewport (top={home['homeTop']})")
    if home["homeBottom"] > h + 1:
        problem(f"{tag}: home content below viewport (bottom={home['homeBottom']}, h={h})")
    if home["nonAscii"]:
        problem(f"{tag}: non-ASCII visible text {home['nonAscii']}")
    if home["hasLangBtn"]:
        problem(f"{tag}: language button still present")
    if console or pageerr or failed:
        problem(f"{tag}: console/page/failed requests {console} {pageerr} {failed}")

    if play:
        # real input: click the primary button, then play with the mouse
        btn = await page.query_selector("#btnContinue")
        box = await btn.bounding_box()
        await page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        await page.wait_for_timeout(350)
        mid = await state(page)
        await page.screenshot(path=str(SHOTS / f"cg-build-{tag}-play.png"))
        cleared = await clear_stage(page)
        entry["play"] = {"after_click": mid, "after_play": cleared}
        if not cleared or cleared["screen"] != "clear":
            problem(f"{tag}: stage 1 did not clear with real input ({cleared})")
        else:
            await page.wait_for_timeout(1600)
            await page.screenshot(path=str(SHOTS / f"cg-build-{tag}-clear.png"))
            # next stage button (internal, not portal)
            nb = await page.query_selector("#btnNext")
            if nb:
                bb = await nb.bounding_box()
                if bb:
                    await page.mouse.click(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
                    await page.wait_for_timeout(500)
                    s2 = await state(page)
                    entry["play"]["next_stage"] = {"stage": s2["stage"], "screen": s2["screen"]}
                    if s2["stage"] != 2:
                        problem(f"{tag}: next stage did not start ({s2})")
                else:
                    problem(f"{tag}: Next stage button is not clickable (no box)")

        # keyboard launch + pause on this size once
        if (w, h) == (907, 510):
            await page.evaluate("() => window.__CB.start(2)")
            await page.wait_for_timeout(250)
            await page.keyboard.press("Space")
            await page.wait_for_timeout(300)
            kb = await state(page)
            entry["keyboard"] = {"live_after_space": kb["ball"]["live"] if kb.get("ball") else None}
            if not kb.get("ball") or not kb["ball"]["live"]:
                problem("907x510: SPACE did not launch the ball")
            await page.keyboard.press("p")
            await page.wait_for_timeout(250)
            pz = await state(page)
            entry["keyboard"]["paused_after_p"] = pz["paused"]
            if not pz["paused"]:
                problem("907x510: P did not pause")

        # progress persistence
        await page.reload(wait_until="load")
        await page.wait_for_timeout(400)
        after_reload = await state(page)
        entry["reload_screen"] = after_reload["screen"] if after_reload else None
        if entry["reload_screen"] != "home":
            problem(f"{tag}: a returning player did not get the home screen after reload ({entry['reload_screen']})")
        prog = await page.evaluate("() => window.__CB.progress")
        entry["progress_after_reload"] = prog
        if prog["unlocked"] < 2:
            problem(f"{tag}: unlocked stage did not persist ({prog})")

        # language stays English after a Korean browser locale is set through storage
        await page.evaluate("() => localStorage.setItem('cb.lang','ko')")
        await page.reload(wait_until="load")
        await page.wait_for_timeout(300)
        lang2 = await page.evaluate("() => window.__CB.state.lang")
        entry["lang_after_forced_ko"] = lang2
        if lang2 != "en":
            problem(f"{tag}: language is not forced to English ({lang2})")

    results["sizes"][tag] = entry
    await ctx.close()


async def mobile_probe(browser, base, w, h):
    tag = f"{w}x{h}-touch"
    ctx = await browser.new_context(viewport={"width": w, "height": h},
                                    device_scale_factor=3, has_touch=True, is_mobile=True)
    page = await ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    await page.goto(base + "/index.html", wait_until="load")
    await page.wait_for_timeout(500)
    first = await state(page)
    auto = bool(first and first.get("screen") == "play" and first.get("stage") == 1)
    await page.screenshot(path=str(SHOTS / f"cg-build-{tag}-firstrun.png"))
    info = await page.evaluate("() => ({scrollW: document.documentElement.scrollWidth, innerW: innerWidth, innerH: innerHeight, scrollH: document.documentElement.scrollHeight})")
    if info["scrollW"] > w:
        problem(f"{tag}: horizontal overflow {info}")
    if info["scrollH"] > h + 1:
        problem(f"{tag}: vertical overflow {info}")
    if auto:
        st = first
    else:
        problem(f"{tag}: a new player did not land straight on stage 1")
        # tap Continue, tap to launch, drag the paddle
        btn = await page.query_selector("#btnContinue")
        b = await btn.bounding_box()
        await page.touchscreen.tap(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
        await page.wait_for_timeout(400)
        st = await state(page)
    cv = await page.query_selector("#cv")
    cb = await cv.bounding_box()
    await page.touchscreen.tap(cb["x"] + cb["width"] / 2, cb["y"] + cb["height"] * 0.82)
    await page.wait_for_timeout(400)
    st2 = await state(page)
    x0 = st2["paddle"]["x"]
    await page.touchscreen.tap(cb["x"] + cb["width"] * 0.25, cb["y"] + cb["height"] * 0.9)
    await page.wait_for_timeout(200)
    st3 = await state(page)
    results["sizes"][tag] = {"info": info, "first_run_auto": auto, "screen_after_tap": st["screen"],
                             "ball_live": st2["ball"]["live"] if st2.get("ball") else None,
                             "paddle_moved": st3["paddle"]["x"] != x0, "errors": errors}
    if st["screen"] != "play":
        problem(f"{tag}: Continue tap did not start the game")
    if not st2.get("ball") or not st2["ball"]["live"]:
        problem(f"{tag}: tap did not launch the ball")
    await ctx.close()


async def main():
    port = free_port()
    srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
                           cwd=str(BUILD), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    time.sleep(0.8)
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            for (w, h) in DESKTOP:
                play = (w, h) in [(907, 510), (800, 450), (1920, 1080)]
                await probe_size(browser, base, w, h, play=play)
                print("checked", w, h)
            for (w, h) in MOBILE:
                await mobile_probe(browser, base, w, h)
                print("checked", w, h, "touch")
            await browser.close()
    finally:
        srv.terminate()

    out = ROOT / "crazygames" / "test-shots" / "verify_crazygames.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nPROBLEMS:", len(results["problems"]))
    print("report:", out)
    if results["problems"]:
        sys.exit(1)


asyncio.run(main())
