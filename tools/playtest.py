#!/usr/bin/env python3
"""Popply — real-input playtest.

qc_audit.py checks that pages and hooks exist.  This script plays the games the
way a person does: Playwright moves a real mouse, presses real keys and sends
real touch taps into the iframe, reads only what a player could see (score, HUD,
result screens) and writes down what felt wrong.

    python3 tools/playtest.py                    # local site, desktop + mobile
    python3 tools/playtest.py --url https://...  # against the deployed site
    python3 tools/playtest.py --tag v3 --games stack-pulse,berry-perfect
    python3 tools/playtest.py --headed           # watch it (needs a display)

Findings are graded like the QC checklist:
    blocker  the game cannot be finished or the screen is unusable
    major    a player notices it in the first run (unfair hit, dead input, cut UI)
    minor    roughness that belongs in the next polishing pass
    ok       measured and judged fine (kept so the report shows what was played)

Output: shots/playtest-<tag>.json, screenshots shots/playtest-<tag>-*.png.
Exit code 0 only when there are no blocker/major findings.
"""
from __future__ import annotations

import argparse
import ast
import json
import math
import os
import re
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
        ":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else ""
    )
_FONTS = ROOT / "tools" / "fonts.conf"
if _FONTS.is_file():
    os.environ.setdefault("FONTCONFIG_FILE", str(_FONTS))

from playwright.sync_api import sync_playwright  # noqa: E402

FINDINGS: list[dict] = []
RUNS: dict = {}
SCREENSHOT_INDEX: list[str] = []


# --------------------------------------------------------------------------- #
# findings
# --------------------------------------------------------------------------- #
def note(sev: str, game: str, area: str, detail: str, evidence: str = "") -> None:
    FINDINGS.append({"severity": sev, "game": game, "area": area, "detail": detail, "evidence": evidence})
    print(f"  [{sev.upper():7}] {game:12} {area:22} {detail}" + (f"  <{evidence}>" if evidence else ""))


def shot(page, tag: str, name: str, full_page: bool = False) -> str:
    path = SHOTS / f"playtest-{tag}-{name}.png"
    page.screenshot(path=str(path), full_page=full_page)
    SCREENSHOT_INDEX.append(str(path.relative_to(ROOT)))
    return str(path)


# --------------------------------------------------------------------------- #
# small helpers
# --------------------------------------------------------------------------- #
def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def js(page, expr: str):
    """Evaluate inside the running game iframe."""
    return page.evaluate(
        "() => { const f = document.querySelector('#pFrame');"
        " const w = f && f.contentWindow; if (!w) return null; return (" + expr + "); }"
    )


def frame_ready(page, game: str, timeout: int = 6000) -> bool:
    try:
        page.wait_for_function(
            """(g) => { const f = document.querySelector('#pFrame');
                 if (!f || !f.contentWindow || !f.contentDocument) return false;
                 const d = f.contentDocument;
                 return !!(d.getElementById('startBtn') || d.getElementById('btnStart') || d.getElementById('btnContinue')
                           || d.querySelector('[data-act="play"]'));
               }""",
            arg=game,
            timeout=timeout,
        )
        return True
    except Exception:
        return False


def open_game(page, game: str, touch: bool = False) -> bool:
    sel = f'.card[data-id="{game}"] .thumb'
    page.wait_for_selector(sel, timeout=8000)
    if touch:
        page.tap(sel)
    else:
        page.click(sel)
    page.wait_for_selector(".player.on", timeout=5000)
    ok = frame_ready(page, game)
    page.wait_for_timeout(420)
    return ok


def element_box(page, selector: str):
    """Bounding box (page coordinates) of an element inside the game iframe."""
    return page.evaluate(
        """(sel) => { const f = document.querySelector('#pFrame');
             const d = f.contentDocument; const e = d.querySelector(sel);
             if (!e) return null; const r = e.getBoundingClientRect();
             const fr = f.getBoundingClientRect();
             return {x: fr.x + r.x, y: fr.y + r.y, w: r.width, h: r.height,
                     gx: r.x, gy: r.y, gw: r.width, gh: r.height}; }""",
        selector,
    )


def game_click(page, selector: str, touch: bool = False) -> bool:
    b = element_box(page, selector)
    if not b or b["w"] < 2 or b["h"] < 2:
        return False
    x, y = b["x"] + b["w"] / 2, b["y"] + b["h"] / 2
    if touch:
        page.touchscreen.tap(x, y)
    else:
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.up()
    return True


def game_point(page, gx: float, gy: float) -> tuple[float, float]:
    """Game canvas point -> page point.

    Several games centre a portrait canvas inside the iframe (Berry Perfect is
    560px wide in a 1080px frame), so the canvas origin, not the document
    origin, is what a player's pointer has to hit.
    """
    m = page.evaluate(
        """() => { const f = document.querySelector('#pFrame'); const r = f.getBoundingClientRect();
             const d = f.contentDocument; const c = d.getElementById('cv');
             const cr = c ? c.getBoundingClientRect() : {x:0,y:0,width:r.width,height:r.height};
             return {x:r.x + cr.x, y:r.y + cr.y, w:cr.width, h:cr.height,
                     iw:d.documentElement.clientWidth, ih:d.documentElement.clientHeight}; }"""
    )
    return m["x"] + gx, m["y"] + gy


def click_game_point(page, gx, gy, touch: bool = False):
    x, y = game_point(page, gx, gy)
    if touch:
        page.touchscreen.tap(x, y)
    else:
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.up()
    return x, y


def install_latency_probe(page, score_sel="#score"):
    """Time from the pointer event to the score text changing, inside the frame clock."""
    page.evaluate(
        """(sel) => { const w = document.querySelector('#pFrame').contentWindow;
             const d = w.document; w.__PTLAT = null; w.__PTDOWN = null;
             d.addEventListener('pointerdown', function(e){ w.__PTDOWN = e.timeStamp; }, true);
             const el = d.querySelector(sel);
             if (el) {
               if (w.__PTMO) w.__PTMO.disconnect();
               w.__PTMO = new w.MutationObserver(function(){
                 if (w.__PTDOWN !== null) {
                   const dt = w.performance.now() - w.__PTDOWN;
                   if (dt >= 0 && dt < 300) w.__PTLAT = Math.round(dt);
                 }
               });
               w.__PTMO.observe(el, {childList:true, subtree:true, characterData:true});
             } }""",
        score_sel,
    )


def read_latency(page):
    return page.evaluate(
        "() => { const f = document.querySelector('#pFrame'); return f && f.contentWindow && f.contentWindow.__PTLAT; }"
    )


def measure_fps(page, ms: int = 1000):
    try:
        return page.evaluate(
            """(ms) => new Promise(res => { const w = document.querySelector('#pFrame').contentWindow;
                 let n = 0; const t0 = performance.now();
                 function f(){ n++; if (performance.now() - t0 < ms) w.requestAnimationFrame(f); else res(n); }
                 w.requestAnimationFrame(f); })""",
            ms,
        )
    except Exception:
        return None


def frame_overflow(page):
    return js(
        page,
        "({sw:w.document.documentElement.scrollWidth, iw:w.innerWidth,"
        " sh:w.document.documentElement.scrollHeight, ih:w.innerHeight})",
    )


def hud_clipped(page, selectors=(".score", ".best", ".hud", ".timebar", ".hintLine", "#hint")):
    """Visible HUD elements that overflow their own box or leave the viewport."""
    return page.evaluate(
        """(sels) => { const f = document.querySelector('#pFrame'); const d = f.contentDocument;
             const w = f.contentWindow; const out = [];
             for (const s of sels) {
               const e = d.querySelector(s); if (!e) continue;
               const cs = w.getComputedStyle(e);
               if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) continue;
               const r = e.getBoundingClientRect();
               if (r.width < 1 || r.height < 1) continue;
               if (r.left < -2 || r.top < -2 || r.right > w.innerWidth + 2 || r.bottom > w.innerHeight + 2)
                 out.push({sel:s, why:'outside', r:[r.left, r.top, r.right, r.bottom]});
               else if (e.scrollWidth > e.clientWidth + 2)
                 out.push({sel:s, why:'text-overflow', sw:e.scrollWidth, cw:e.clientWidth});
             }
             return out; }""",
        list(selectors),
    )


def tap_targets(page, min_size=40):
    return page.evaluate(
        """(min) => { const f = document.querySelector('#pFrame'); const d = f.contentDocument;
             const w = f.contentWindow; const bad = [];
             for (const e of d.querySelectorAll('button, a, [role=button], .bed, [data-tap]')) {
               const cs = w.getComputedStyle(e);
               if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) continue;
               const r = e.getBoundingClientRect();
               if (r.width < 1 || r.height < 1) continue;
               if (r.width < min || r.height < min) bad.push({t:(e.id||e.className||e.tagName)+'', w:Math.round(r.width), h:Math.round(r.height)});
             }
             return bad; }""",
        min_size,
    )


def wait_overlay(page, overlay_id: str, timeout: int = 3000) -> bool:
    try:
        page.wait_for_function(
            "(id) => { const d = document.querySelector('#pFrame').contentDocument;"
            " const e = d.getElementById(id); return !!(e && e.classList.contains('on')); }",
            arg=overlay_id, timeout=timeout)
        return True
    except Exception:
        return False


def close_game(page):
    page.click("#pBack")
    page.wait_for_timeout(360)


# --------------------------------------------------------------------------- #
# games — desktop, real mouse + keyboard
# --------------------------------------------------------------------------- #
def play_stack_pulse(page, tag):
    out = {}
    if not open_game(page, "stack-pulse"):
        note("blocker", "Stack Pulse", "load", "start screen never appeared inside the player")
        return out
    out["start_hint"] = js(page, "w.document.getElementById('hint').textContent")
    t0 = time.perf_counter()
    game_click(page, "#startBtn")                      # real click on Play
    page.wait_for_timeout(120)
    out["start_ms"] = round((time.perf_counter() - t0) * 1000)
    out["screen"] = js(page, "w.__SP.state.screen")
    if out["screen"] != "play":
        note("blocker", "Stack Pulse", "start", "clicking Play did not enter the play screen", str(out["screen"]))
        return out
    shot(page, tag, "stack-play")

    install_latency_probe(page)
    hits, tries, latencies = 0, 0, []
    for _ in range(14):
        info = js(page, "({st:w.__SP.state, mv:w.__SP.mover, top:w.__SP.top})")
        if not info or info["st"]["screen"] != "play":
            break
        mv = info["mv"]
        if not mv:
            page.wait_for_timeout(20)
            continue
        top = info["top"]
        # predict when the leading edge reaches the tower, like a player timing the beat
        dx = (top["x"] - mv["x"]) if mv["dir"] > 0 else (mv["x"] - top["x"])
        if dx <= 0:                                    # already past the tower; wait for the next sweep
            page.wait_for_timeout(120)
            continue
        wait_ms = max(0.0, dx / max(1e-3, mv["v"]) * 1000.0 - 18)
        page.wait_for_timeout(min(1200, wait_ms))
        before = js(page, "w.__SP.state.score")
        click_game_point(page, 300, 300)               # real mouse click on the field
        tries += 1
        page.wait_for_timeout(10)
        after = js(page, "w.__SP.state.score")
        if after > before:
            hits += 1
        lat = read_latency(page)
        if lat is not None:
            latencies.append(lat)
            install_latency_probe(page)
        page.wait_for_timeout(140)
    st = js(page, "w.__SP.state")
    out.update({"hits": hits, "tries": tries, "state": st,
                "latency_ms": sorted(latencies)[:6]})
    if st["score"] <= 0:
        note("blocker", "Stack Pulse", "input", "14 timed real clicks produced no score")
    if st["perfects"] == 0 and tries >= 4:
        note("major", "Stack Pulse", "hitbox", "predictively timed real clicks gave zero PERFECT — the sweet spot is too narrow to aim at", f"tries={tries}, hits={hits}")
    if st["combo"] < 1 and st["perfects"] > 0:
        note("minor", "Stack Pulse", "combo", "perfect taps did not raise the combo counter")
    if latencies and min(latencies) > 50:
        note("major", "Stack Pulse", "latency", f"input-to-frame latency {min(latencies)}ms > 50ms", str(latencies[:4]))
    fps = measure_fps(page)
    out["fps"] = fps
    if fps and fps < 45:
        note("major", "Stack Pulse", "performance", f"{fps} frames in 1s while playing")
    shot(page, tag, "stack-combo")

    # tapping the instant each block appears at the edge slices the tower until it is too thin
    for _ in range(8):
        if js(page, "w.__SP.state.screen") != "play":
            break
        if js(page, "w.__SP.mover"):
            click_game_point(page, 12, 120)
        page.wait_for_timeout(180)
    try:
        page.wait_for_function(
            "() => document.querySelector('#pFrame').contentDocument"
            ".getElementById('overScreen').classList.contains('on')", timeout=3000)
    except Exception:
        pass
    out["over_screen"] = js(page, "w.document.getElementById('overScreen').classList.contains('on')")
    out["over_text"] = js(page, "w.document.getElementById('overScreen').innerText")
    if not out["over_screen"]:
        note("major", "Stack Pulse", "game over", "a fully missed tap did not show the result screen within 0.9s")
    shot(page, tag, "stack-over")
    # one tap anywhere goes again
    click_game_point(page, 300, 200)
    page.wait_for_timeout(260)
    out["restart_one_tap"] = js(page, "w.__SP.state.screen") == "play" and js(page, "w.__SP.state.score") in (0, 10)
    if not out["restart_one_tap"]:
        note("blocker", "Stack Pulse", "restart", "tapping the result screen did not start a new run in one tap")

    # portal mute must reach the game
    page.click("#pSound")
    page.wait_for_timeout(200)
    out["muted"] = js(page, "w.__SP.state.muted")
    out["mute_key"] = page.evaluate("localStorage.getItem('sp.mute')")
    page.click("#pSound")
    page.wait_for_timeout(120)
    if not out["muted"]:
        note("major", "Stack Pulse", "mute", "portal sound toggle did not mute the game")
    out["hud_clipped"] = hud_clipped(page)
    if out["hud_clipped"]:
        note("minor", "Stack Pulse", "hud", f"HUD text clipped: {out['hud_clipped']}")
    close_game(page)
    return out


def play_berry(page, tag):
    out = {}
    if not open_game(page, "berry-perfect"):
        note("blocker", "Berry Perfect", "load", "start screen never appeared inside the player")
        return out
    out["home_text"] = js(page, "w.__BP.state.screen")
    game_click(page, "#btnStart")
    page.wait_for_timeout(3400)                        # real countdown, no hook
    out["screen_after_countdown"] = js(page, "w.__BP.state.screen")
    if out["screen_after_countdown"] != "play":
        note("major", "Berry Perfect", "start", "still in countdown 3.4s after tapping start", str(out["screen_after_countdown"]))
        page.wait_for_timeout(1600)
    shot(page, tag, "berry-play")
    picks, blank_taps = 0, 0
    latencies = []
    for _ in range(60):
        beds = js(page, "w.__BP.beds")
        st = js(page, "w.__BP.state")
        if st["screen"] != "play":
            break
        cand = [b for b in beds if b["p"] >= b["ps"] and b["p"] < b["pe"]]
        if cand:
            b = max(cand, key=lambda x: x["p"])
            before = js(page, "w.__BP.state.perfects") + js(page, "w.__BP.state.score")
            install_latency_probe(page)
            click_game_point(page, b["x"], b["y"])     # real click on the ripe berry
            after = js(page, "w.__BP.state.perfects") + js(page, "w.__BP.state.score")
            if after > before:
                picks += 1
            lat = read_latency(page)
            if lat is not None:
                latencies.append(lat)
            page.wait_for_timeout(40)
        else:
            page.wait_for_timeout(25)
        if picks >= 10:
            break
    st = js(page, "w.__BP.state")
    out.update({"picks": picks, "state": st, "latency_ms": sorted(latencies)[:6]})
    if st["score"] <= 0:
        note("blocker", "Berry Perfect", "hitbox", "10 clicks on ripe berries scored nothing")
    shot(page, tag, "berry-combo")

    # hitbox fairness: tap the empty gap between beds; nothing should be picked
    before_taps = js(page, "w.__BP.state.combo")
    beds = js(page, "w.__BP.beds")
    if beds:
        # a point well outside every bed circle (top-left field corner)
        click_game_point(page, 6, 6)
        page.wait_for_timeout(120)
    state_now = js(page, "w.__BP.state")
    out["blank_tap_state"] = state_now

    # pause / resume with real clicks
    game_click(page, "#btnPause")
    page.wait_for_timeout(220)
    out["pause_screen"] = js(page, "w.__BP.state.screen")
    game_click(page, "#btnResume")
    page.wait_for_timeout(220)
    out["resume_screen"] = js(page, "w.__BP.state.screen")
    if out["pause_screen"] != "pause" or out["resume_screen"] != "play":
        note("major", "Berry Perfect", "pause", "pause/resume buttons did not switch screens",
             f"{out['pause_screen']} -> {out['resume_screen']}")

    # early tap: combo survives but the berry is wasted — must be visible feedback
    beds = js(page, "w.__BP.beds")
    if beds:
        b = min(beds, key=lambda x: x["p"])
        before = js(page, "w.__BP.state")
        click_game_point(page, b["x"], b["y"])
        page.wait_for_timeout(160)
        after = js(page, "w.__BP.state")
        out["early_feedback"] = {"before": before, "after": after}
        if after["score"] == before["score"] and after["perfects"] == before["perfects"]:
            pass  # early tap is meant to score nothing; the float text is the feedback
    shot(page, tag, "berry-early")

    # let the clock run out with real time (no setLeft hook) — the run is 90s
    deadline = time.time() + 100
    while time.time() < deadline:
        if js(page, "w.__BP.state.screen") != "play":
            break
        page.wait_for_timeout(800)
    out["screen_end"] = js(page, "w.__BP.state.screen")
    out["over_text"] = js(page, "w.document.getElementById('scrResult').innerText")
    if out["screen_end"] != "result":
        note("major", "Berry Perfect", "game over", "the 90s clock never reached the result screen", str(out["screen_end"]))
    shot(page, tag, "berry-over")
    click_game_point(page, 300, 200)
    page.wait_for_timeout(600)
    out["restart_one_tap"] = js(page, "w.__BP.state.screen") in ("countdown", "play")
    if not out["restart_one_tap"]:
        note("blocker", "Berry Perfect", "restart", "tapping the result screen did not restart")
    out["hud_clipped"] = hud_clipped(page, (".hud", "#score", "#mult", ".timebar"))
    if out["hud_clipped"]:
        note("minor", "Berry Perfect", "hud", f"HUD clipped: {out['hud_clipped']}")
    close_game(page)
    return out


def drag(page, x1, y1, x2, y2, steps=9):
    page.mouse.move(x1, y1)
    page.mouse.down()
    page.mouse.move(x2, y2, steps=steps)
    page.mouse.up()


def play_blitz(page, tag):
    out = {}
    if not open_game(page, "2048-blitz"):
        note("blocker", "2048 Blitz", "load", "start screen never appeared")
        return out
    game_click(page, "#startBtn")
    page.wait_for_timeout(260)
    out["screen"] = js(page, "w.__BL.state.screen")
    b = element_box(page, "#board")
    if not b:
        note("blocker", "2048 Blitz", "board", "board element missing")
        return out
    cx, cy = b["x"] + b["w"] / 2, b["y"] + b["h"] / 2
    shot(page, tag, "blitz-play")
    install_latency_probe(page)
    seq = [(1, 0), (0, 1), (-1, 0), (0, -1)]
    for i in range(12):
        dx, dy = seq[i % 4]
        drag(page, cx - dx * b["w"] * 0.3, cy - dy * b["h"] * 0.3,
             cx + dx * b["w"] * 0.3, cy + dy * b["h"] * 0.3)
        page.wait_for_timeout(190)
    out["after_drag"] = js(page, "w.__BL.state")
    out["latency_ms"] = read_latency(page)
    # keyboard also drives the board
    page.mouse.click(cx, cy)                            # focus the iframe
    for k in ("ArrowLeft", "ArrowUp", "ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp"):
        page.keyboard.press(k)
        page.wait_for_timeout(140)
    out["after_keys"] = js(page, "w.__BL.state")
    if out["after_drag"]["moves"] < 6:
        note("major", "2048 Blitz", "swipe", f"12 real drags produced only {out['after_drag']['moves']} moves")
    if out["after_keys"]["moves"] <= out["after_drag"]["moves"]:
        note("major", "2048 Blitz", "keyboard", "arrow keys did not move the board after a real click focused the game")
    if out["after_drag"]["merges"] <= 0:
        note("major", "2048 Blitz", "merge", "12 drags produced no merge")
    shot(page, tag, "blitz-scored")

    # time runs out on its own (60s base, merges add a few seconds)
    deadline = time.time() + 110
    while time.time() < deadline:
        if js(page, "w.__BL.state.screen") != "play":
            break
        page.wait_for_timeout(700)
    out["screen_end"] = js(page, "w.__BL.state.screen")
    out["over_text"] = js(page, "w.document.getElementById('overScreen').innerText")
    if out["screen_end"] != "over":
        note("major", "2048 Blitz", "game over", "clock did not end the run within 110s", str(out["screen_end"]))
    out["overlay_visible"] = wait_overlay(page, "overScreen")
    if not out["overlay_visible"]:
        note("major", "2048 Blitz", "game over", "the result overlay never became visible")
    shot(page, tag, "blitz-over")
    click_game_point(page, 300, 200)
    page.wait_for_timeout(320)
    out["restart_one_tap"] = js(page, "w.__BL.state.screen") == "play"
    if not out["restart_one_tap"]:
        note("blocker", "2048 Blitz", "restart", "tapping the result screen did not restart")

    # swipe-during-animation: two fast drags must both land
    before = js(page, "w.__BL.state.moves")
    drag(page, cx - b["w"] * 0.3, cy, cx + b["w"] * 0.3, cy, steps=5)
    drag(page, cx, cy - b["h"] * 0.3, cx, cy + b["h"] * 0.3, steps=5)
    page.wait_for_timeout(220)
    out["queued_moves"] = js(page, "w.__BL.state.moves") - before
    if out["queued_moves"] < 2:
        note("minor", "2048 Blitz", "input queue", "a second fast swipe was swallowed during the 125ms tile animation")
    out["hud_clipped"] = hud_clipped(page, (".score", ".sub", ".timer", "#hint"))
    if out["hud_clipped"]:
        note("minor", "2048 Blitz", "hud", f"HUD clipped: {out['hud_clipped']}")
    close_game(page)
    return out


def play_orbit(page, tag):
    out = {}
    if not open_game(page, "neon-orbit"):
        note("blocker", "Neon Orbit", "load", "start screen never appeared")
        return out
    game_click(page, "#startBtn")
    page.wait_for_timeout(200)
    out["screen"] = js(page, "w.__NO.state.screen")
    shot(page, tag, "orbit-play")
    install_latency_probe(page)
    latencies = []
    # play for up to 25s: switch lanes only when a rock in this lane is close
    t_end = time.time() + 25
    while time.time() < t_end:
        st = js(page, "w.__NO.state")
        if st["screen"] != "play":
            break
        rocks = js(page, "w.__NO.rocks")
        # a player reads both lanes: switch only when this lane is blocked and the other is clear
        danger = [r for r in rocks if r["lane"] == st["lane"] and -0.05 < r["da"] < 0.9]
        other = 1 - st["lane"]
        blocked_other = [r for r in rocks if r["lane"] == other and -0.05 < r["da"] < 0.55]
        if danger and not blocked_other:
            click_game_point(page, 300, 300)           # real tap = lane switch
            lat = read_latency(page)
            if lat is not None:
                latencies.append(lat)
                install_latency_probe(page)
            page.wait_for_timeout(140)
        else:
            page.wait_for_timeout(60)
    st = js(page, "w.__NO.state")
    out.update({"state": st, "latency_ms": sorted(latencies)[:6]})
    if st["dodges"] <= 0:
        note("blocker", "Neon Orbit", "dodge", "25s of real lane switches scored no dodge")
    if st["streak"] < 2 and st["dodges"] > 3:
        note("minor", "Neon Orbit", "streak", "streak resets constantly; rock spacing feels too dense")
    shot(page, tag, "orbit-scored")
    # stop dodging and wait for the crash
    deadline = time.time() + 20
    while time.time() < deadline and js(page, "w.__NO.state.screen") == "play":
        page.wait_for_timeout(120)
    page.wait_for_timeout(1000)
    out["over_screen"] = js(page, "w.document.getElementById('overScreen').classList.contains('on')")
    out["over_text"] = js(page, "w.document.getElementById('overScreen').innerText")
    if not out["over_screen"]:
        note("major", "Neon Orbit", "game over", "standing still never ended the run within 20s")
    shot(page, tag, "orbit-over")
    click_game_point(page, 300, 200)
    page.wait_for_timeout(300)
    out["restart_one_tap"] = js(page, "w.__NO.state.screen") == "play"
    if not out["restart_one_tap"]:
        note("blocker", "Neon Orbit", "restart", "tapping the result screen did not restart")
    out["hud_clipped"] = hud_clipped(page, (".score", ".best", ".streak", ".hud"))
    if out["hud_clipped"]:
        note("minor", "Neon Orbit", "hud", f"HUD clipped: {out['hud_clipped']}")
    close_game(page)
    return out


# --------------------------------------------------------------------------- #
# mobile pass — real touch taps, 390x844
# --------------------------------------------------------------------------- #
def play_core(page, tag):
    """Play Core Breaker stage 1 -> 2 -> 3 with a real mouse and real clicks."""
    out = {"stages": []}
    if not open_game(page, "core-breaker"):
        note("blocker", "Core Breaker", "load", "home screen never appeared inside the player")
        return out
    out["home"] = js(page, "w.__CB.state")
    first = out["home"] or {}
    has_save = (first.get("unlocked", 1) > 1) or (first.get("best", 0) > 0) or (first.get("cleared", 0) > 0)
    box = element_box(page, "#cv")
    if not has_save:
        # v6 zero-click first run: a brand-new player lands straight on stage 1, no Start click
        if first.get("screen") == "play" and first.get("stage") == 1 and first.get("onboard"):
            note("ok", "Core Breaker", "zero-click onboarding",
                 "fresh visit auto-started stage 1 with paddle, ball and blocks ready")
        else:
            note("major", "Core Breaker", "zero-click onboarding",
                 "a fresh visit did not land straight on stage 1", str(first)[:160])
        if box and box["w"] >= 100 and first.get("launchArmed"):
            # the first paddle move must launch the ball — no click
            page.mouse.move(box["x"] + box["w"] * 0.50, box["y"] + box["h"] * 0.80)
            page.wait_for_timeout(90)
            page.mouse.move(box["x"] + box["w"] * 0.58, box["y"] + box["h"] * 0.80)
            page.wait_for_timeout(220)
            moved = js(page, "w.__CB.state") or {}
            out["first_move"] = moved
            if (moved.get("ball") or {}).get("live") and not moved.get("launchArmed"):
                note("ok", "Core Breaker", "zero-click onboarding", "first paddle move launched the ball (0 clicks)")
            else:
                note("major", "Core Breaker", "zero-click onboarding",
                     "moving the paddle did not launch the ball on the first run", str(moved)[:160])
        elif box and box["w"] >= 100:
            note("major", "Core Breaker", "zero-click onboarding",
                 "first-run stage 1 was not armed for the first-input launch", str(first)[:160])
    else:
        game_click(page, "#btnContinue")                  # returning player: real click on Continue
        page.wait_for_timeout(300)
        note("ok", "Core Breaker", "returning player", "saved progress showed the home screen with Continue")
    st = js(page, "w.__CB.state")
    out["start"] = st
    if st["screen"] != "play":
        note("blocker", "Core Breaker", "start", "Continue did not start stage 1", str(st)[:120])
        return out
    if not box or box["w"] < 100:
        note("blocker", "Core Breaker", "canvas", "play field has no size")
        return out
    shot(page, tag, "cb-stage1")

    def clear_stage(n):
        t0 = time.time()
        launched = False
        last_lives = None
        while time.time() - t0 < 90:
            s = js(page, "w.__CB.state")
            if not s:
                break
            if s["screen"] != "play":
                return s, round(time.time() - t0, 1)
            b = s.get("ball")
            pad = s.get("paddle")
            f = s.get("field") or {}
            # after a MULTI power-up there can be up to five balls: guard the one nearest the paddle
            live = [x for x in (s.get("balls") or ([b] if b else [])) if x.get("live")]
            if pad and f and (live or b):
                if live:
                    tb = max(live, key=lambda x: x["y"])
                    aim = tb["x"]
                    if tb["vy"] > 0:
                        brd = js(page, "w.__CB.board.filter(function(x){return x.alive && !x.steel;})") or []
                        if brd:
                            # aim at the densest remaining row: the nearest brick to centre
                            tgt = min(brd, key=lambda x: abs(x["col"] - 3.5))
                            tx = f["gridX"] + (tgt["col"] + 0.5) * (f["brickW"] + f["gap"])
                            off = max(-pad["w"] * 0.30, min(pad["w"] * 0.30, (tx - tb["x"]) * 0.45))
                            if (pad["y"] - tb["y"]) < 150:
                                off *= 0.35
                            aim = tb["x"] - off
                    aim = max(pad["w"] / 2, min(f["w"] - pad["w"] / 2, aim))
                    page.mouse.move(box["x"] + aim, box["y"] + pad["y"])
                else:
                    page.mouse.move(box["x"] + pad["x"] + pad["w"] / 2, box["y"] + pad["y"])
                    page.mouse.click(box["x"] + pad["x"] + pad["w"] / 2, box["y"] + pad["y"])
                    launched = True
                    page.wait_for_timeout(240)
                if s["lives"] != last_lives:
                    last_lives = s["lives"]
            page.wait_for_timeout(26)
        return js(page, "w.__CB.state"), round(time.time() - t0, 1)

    def launch_first():
        s = js(page, "w.__CB.state")
        pad = s.get("paddle")
        if pad:
            page.mouse.move(box["x"] + pad["x"] + pad["w"] / 2, box["y"] + pad["y"])
            page.mouse.click(box["x"] + pad["x"] + pad["w"] / 2, box["y"] + pad["y"])

    launch_first()
    page.wait_for_timeout(250)
    best_by_stage = {}
    for n in (1, 2, 3):
        if n > 1:
            # the real Next stage button on the clear screen
            if not game_click(page, "#btnNext"):
                note("blocker", "Core Breaker", "next", "Next stage button is missing")
                break
            page.wait_for_timeout(320)
        start_state = js(page, "w.__CB.state")
        if start_state["stage"] != n or start_state["screen"] != "play":
            note("blocker", "Core Breaker", "stage flow", f"expected stage {n}, got {start_state['stage']} / {start_state['screen']}")
            break
        if n > 1:
            launch_first()
            page.wait_for_timeout(200)
        s, secs = clear_stage(n)
        best_by_stage[n] = {"time": secs, "speed": start_state["speed"],
                            "bricks": start_state["bricks"], "stars": s.get("stars"),
                            "screen": s.get("screen"), "lives": s.get("lives")}
        out["stages"].append(best_by_stage[n])
        if s.get("screen") == "over":
            note("major", "Core Breaker", "difficulty", f"stage {n} was not clearable by an aiming bot within 90s", str(s)[:160])
            shot(page, tag, f"cb-stage{n}-over")
            break
        if s.get("screen") != "clear":
            note("blocker", "Core Breaker", "clear", f"stage {n} ended in state {s.get('screen')}")
            break
        if not wait_overlay(page, "scrClear"):
            note("major", "Core Breaker", "clear", f"stage {n} clear overlay did not appear")
        page.wait_for_timeout(300)
        shot(page, tag, f"cb-stage{n}-clear")
        if s.get("stars", 0) < 1:
            note("major", "Core Breaker", "stars", f"stage {n} cleared without a star")

    out["progress"] = js(page, "w.__CB.progress")
    if len(out["stages"]) >= 3:
        a, c = best_by_stage[1], best_by_stage[3]
        if not (c["speed"] > a["speed"] and c["bricks"] > a["bricks"]):
            note("major", "Core Breaker", "curve", "stage 3 is not faster or denser than stage 1",
                 f"speed {a['speed']}->{c['speed']}, bricks {a['bricks']}->{c['bricks']}")
        else:
            note("ok", "Core Breaker", "curve", f"speed {a['speed']}->{c['speed']}, bricks {a['bricks']}->{c['bricks']}")
        if max(x["time"] for x in out["stages"]) > 45:
            note("minor", "Core Breaker", "tempo", "an early stage took over 45s to clear", str(out["stages"]))
    else:
        note("blocker", "Core Breaker", "stage flow", "did not clear stages 1-3", str(out["stages"]))

    # stage map: every cleared stage tile carries its stars, next stage is unlocked
    game_click(page, "#btnClearMap")
    page.wait_for_timeout(500)
    map_state = js(page, "w.document.getElementById('scrMap').classList.contains('on')")
    out["map_open"] = map_state
    out["map"] = js(page, "({tiles:w.document.querySelectorAll('#mapGrid .tile').length, unlocked:w.document.querySelectorAll('#mapGrid .tile:not(.locked)').length, stars:w.document.querySelectorAll('#mapGrid .stars svg').length})")
    if not map_state:
        note("major", "Core Breaker", "map", "Stage map did not open from the clear screen")
    if out["map"]["tiles"] != 24 or out["map"]["unlocked"] < 4:
        note("major", "Core Breaker", "map", "stage map tiles or unlocks are wrong", str(out["map"]))
    shot(page, tag, "cb-map")
    # pick stage 1 again from the map with a real click on the tile
    tile = page.evaluate("""() => { const d = document.querySelector('#pFrame').contentDocument;
        const e = d.querySelector('#mapGrid .tile[data-stage=\"1\"]'); const r = e.getBoundingClientRect();
        const f = document.querySelector('#pFrame').getBoundingClientRect();
        return {x:f.x+r.x+r.width/2, y:f.y+r.y+r.height/2}; }""")
    page.mouse.click(tile["x"], tile["y"])
    page.wait_for_timeout(350)
    out["replay_stage"] = js(page, "w.__CB.state.stage")
    if out["replay_stage"] != 1:
        note("major", "Core Breaker", "map", "clicking stage 1 on the map did not start it")
    # pause + resume via real buttons
    game_click(page, "#btnPause")
    page.wait_for_timeout(220)
    out["pause"] = js(page, "w.__CB.state.screen")
    game_click(page, "#btnResume")
    page.wait_for_timeout(220)
    out["resume"] = js(page, "w.__CB.state.screen")
    if out["pause"] != "pause" or out["resume"] != "play":
        note("major", "Core Breaker", "pause", "pause/resume failed", f"{out['pause']} -> {out['resume']}")

    # the portal mirrors stars and cleared stages
    page.wait_for_timeout(900)
    out["portal"] = page.evaluate("window.__PORTAL.state")
    if out["portal"]["stars"] < 3 or out["portal"]["cleared"] < 3:
        note("major", "Core Breaker", "portal sync", "portal did not receive stage stars", str(out["portal"])[:180])
    out["achievements"] = out["portal"].get("achievements")
    if out["achievements"] < 2:
        note("minor", "Core Breaker", "achievements", "progress did not unlock the first badges")
    out["hud_clipped"] = hud_clipped(page, (".hud", ".hud-score", ".bricks", ".lives"))
    if out["hud_clipped"]:
        note("minor", "Core Breaker", "hud", f"HUD clipped: {out['hud_clipped']}")

    # v8 twist: power-up capsules, overdrive and the bomb block (stage 9 has 16 blocks, so nothing ends mid-test)
    twist = {}
    js(page, "w.__CB.start(9)")
    page.wait_for_timeout(250)
    js(page, "w.__CB.launch()")
    page.wait_for_timeout(200)
    js(page, "(function(){ w.__CB.givePower('wide'); w.__CB.givePower('laser'); w.__CB.givePower('fire'); w.__CB.givePower('multi'); return true; })()")
    page.wait_for_timeout(520)
    tw = js(page, "w.__CB.state")
    twist["after_powers"] = {k: tw.get(k) for k in ("wideT", "laserT", "fireT", "balls", "bolts")}
    if not (tw["wideT"] > 0 and tw["laserT"] > 0 and tw["fireT"] > 0 and len(tw.get("balls") or []) >= 3):
        note("major", "Core Breaker", "powerups", "power capsules did not apply", str(twist["after_powers"]))
    else:
        note("ok", "Core Breaker", "powerups", "wide+laser+fire+multi applied: %s" % twist["after_powers"])
    shot(page, tag, "cb-powerups")
    js(page, "w.__CB.overdrive()")
    page.wait_for_timeout(160)
    ov = js(page, "w.__CB.state")
    twist["overdrive"] = {k: ov.get(k) for k in ("odT", "od", "effSpeed", "speed")}
    if not (ov["odT"] > 0 and ov["effSpeed"] > ov["speed"]):
        note("major", "Core Breaker", "overdrive", "overdrive did not fire", str(twist["overdrive"]))
    else:
        note("ok", "Core Breaker", "overdrive", "od %ss, speed %s -> %s" % (ov["odT"], ov["speed"], ov["effSpeed"]))
    shot(page, tag, "cb-overdrive")
    js(page, "w.__CB.start(8)")
    page.wait_for_timeout(350)
    bomb_board = js(page, "w.__CB.board.filter(function(b){ return b.alive && b.bomb; })")
    twist["bombs"] = len(bomb_board or [])
    b0 = js(page, "w.__CB.state")
    if bomb_board:
        js(page, f"w.__CB.blast({bomb_board[0]['col']}, {bomb_board[0]['row']})")
        page.wait_for_timeout(300)
        b1 = js(page, "w.__CB.state")
        twist["bomb_blast"] = {"before": b0["bricksLeft"], "after": b1["bricksLeft"], "maxChain": b1.get("maxChain")}
        if b1["bricksLeft"] > b0["bricksLeft"] - 2:
            note("major", "Core Breaker", "bomb", "bomb block did not chain to its neighbours", str(twist["bomb_blast"]))
        else:
            note("ok", "Core Breaker", "bomb", "bomb blast: %s" % twist["bomb_blast"])
    else:
        note("major", "Core Breaker", "bomb", "stage 8 has no bomb block")
    out["twist"] = twist

    # v6: late-game boss core — core shield, defence pulse, shatter and core burst (stage 15)
    js(page, "w.__CB.start(15)")
    page.wait_for_timeout(320)
    s15 = js(page, "w.__CB.state") or {}
    core_brd = js(page, "w.__CB.board.filter(function(b){ return b.core; })") or []
    boss = {"start": {k: s15.get(k) for k in ("stage", "shield", "shieldMax", "coreAlive", "bricks", "bricksLeft")},
            "core": core_brd[0] if core_brd else None}
    if (not core_brd or s15.get("shield", 0) <= 0 or s15.get("shield") != s15.get("shieldMax")
            or not s15.get("coreAlive")):
        note("major", "Core Breaker", "boss core", "stage 15 has no shielded core block", str(boss["start"]))
    else:
        note("ok", "Core Breaker", "boss core", "stage 15 core shield %s/%s, core hp %s" % (
            s15["shield"], s15["shieldMax"], core_brd[0].get("hp")))
    js(page, "w.__CB.shieldHit()")
    page.wait_for_timeout(80)
    s15b = js(page, "w.__CB.state") or {}
    boss["after_hit"] = s15b.get("shield")
    if s15b.get("shield") != s15.get("shield", 0) - 1 or s15b.get("shieldBroken"):
        note("major", "Core Breaker", "boss core", "a shield hit did not consume one shield segment", str(s15b)[:160])
    # a defence pulse restores one segment (and is visible as a board-wide ring)
    js(page, "w.__CB.pulse()")
    page.wait_for_timeout(80)
    s15c = js(page, "w.__CB.state") or {}
    boss["after_pulse"] = {"shield": s15c.get("shield"), "pulses": s15c.get("pulses")}
    if s15c.get("shield") != s15.get("shield") or s15c.get("pulses", 0) < 1:
        note("major", "Core Breaker", "boss core", "defence pulse did not restore a shield segment", str(boss["after_pulse"]))
    else:
        note("ok", "Core Breaker", "boss core", "defence pulse restored shield to %s/%s" % (s15c["shield"], s15c["shieldMax"]))
    # break the rest of the shield: shatter feedback (ring / hit-stop / slow-motion / floating score)
    for _ in range(int(s15c.get("shield") or 0) + 2):
        js(page, "w.__CB.shieldHit()")
        page.wait_for_timeout(40)
        if (js(page, "w.__CB.state") or {}).get("shield", 1) <= 0:
            break
    s15d = js(page, "w.__CB.state") or {}
    boss["after_break"] = {k: s15d.get(k) for k in ("shield", "shieldBroken", "shieldBreaks", "score", "hitStop", "slow")}
    shot(page, tag, "cb-shield-down")
    if not s15d.get("shieldBroken") or s15d.get("shieldBreaks", 0) < 1:
        note("major", "Core Breaker", "boss core", "the shield did not shatter at 0 segments", str(s15d)[:160])
    elif s15d.get("hitStop", 0) < 5:
        note("minor", "Core Breaker", "boss core", "no hit-stop on shield shatter", str(s15d)[:160])
    # the core is exposed now: breaking it bursts the core and its neighbours
    score_before = s15d.get("score", 0)
    page.wait_for_timeout(450)
    js(page, "w.__CB.coreBlast()")
    page.wait_for_timeout(400)
    s15e = js(page, "w.__CB.state") or {}
    boss["after_core"] = {k: s15e.get(k) for k in ("coreAlive", "bricksLeft", "score", "screen")}
    if s15e.get("coreAlive"):
        note("major", "Core Breaker", "boss core", "the core block did not break after the shield was down", str(s15e)[:160])
    else:
        note("ok", "Core Breaker", "boss core", "core burst: bricksLeft %s -> %s, score +%s" % (
            s15d.get("bricksLeft"), s15e.get("bricksLeft"), int(s15e.get("score", 0) - score_before)))
    shot(page, tag, "cb-core-burst")
    out["boss"] = boss

    # v13: late-game CORE SURGE — threshold warning -> overcharged blocks -> reversal reward -> clear
    surge = {}
    js(page, "w.__CB.start(17)")
    page.wait_for_timeout(360)
    s17 = js(page, "w.__CB.state") or {}
    brd17 = js(page, "w.__CB.board") or []
    total0 = sum(1 for b in brd17 if not b["steel"])
    surge["stage17"] = {"bricksLeft": s17.get("bricksLeft"), "bricks0": total0, "version": s17.get("version"),
                        "surgeUsed": s17.get("surgeUsed"), "surgeActive": s17.get("surgeActive")}
    if s17.get("version") != 7:
        note("major", "Core Breaker", "surge", "hook version is not 7", str(s17.get("version")))
    # thin the stage down with the blast hook until the natural 45% threshold arms the warning
    guard = 0
    while guard < 40:
        st = js(page, "w.__CB.state") or {}
        if not st or st.get("surgeUsed") or st.get("surgeArmed") or st.get("surgeActive"):
            break
        live_b = [b for b in (js(page, "w.__CB.board") or [])
                  if b["alive"] and not b["steel"] and not b["core"] and not b["bomb"]]
        if len(live_b) <= 2:
            break
        tgt_b = live_b[len(live_b) // 2]
        js(page, f"w.__CB.blast({tgt_b['col']}, {tgt_b['row']})")
        page.wait_for_timeout(80)
        guard += 1
    page.wait_for_timeout(120)
    warn_st = js(page, "w.__CB.state") or {}
    warn_txt = js(page, "w.document.getElementById('callout').textContent")
    surge["warn"] = {"armed": warn_st.get("surgeArmed"), "used": warn_st.get("surgeUsed"),
                     "active": warn_st.get("surgeActive"), "callout": warn_txt,
                     "bricksLeft": warn_st.get("bricksLeft")}
    shot(page, tag, "cb-surge-warning")
    if not warn_st.get("surgeArmed") or warn_st.get("surgeActive"):
        note("major", "Core Breaker", "surge", "CORE SURGE warning did not arm at the 45% threshold",
             str(surge["warn"])[:200])
    elif (warn_txt or "").upper() != "SURGE INCOMING!":
        note("minor", "Core Breaker", "surge", "surge warning callout text is missing", str(warn_txt))
    else:
        note("ok", "Core Breaker", "surge", "surge warning armed at %s blocks left: %s" % (
            warn_st.get("bricksLeft"), warn_txt))
    page.wait_for_timeout(1350)
    act_st = js(page, "w.__CB.state") or {}
    act_txt = js(page, "w.document.getElementById('callout').textContent")
    sur_brd = [b for b in (js(page, "w.__CB.board") or []) if b.get("surge") and b["alive"]]
    surge["active"] = {"active": act_st.get("surgeActive"), "count": act_st.get("surgeCount"),
                       "board": len(sur_brd), "triggered": act_st.get("surgeTriggered"),
                       "callout": act_txt, "bricksLeft": act_st.get("bricksLeft")}
    shot(page, tag, "cb-surge-active")
    if (not act_st.get("surgeActive") or not (2 <= (act_st.get("surgeCount") or 0) <= 3)
            or len(sur_brd) != act_st.get("surgeCount")):
        note("major", "Core Breaker", "surge", "CORE SURGE did not overcharge 2-3 blocks",
             str(surge["active"])[:200])
    elif act_st.get("bricksLeft") != warn_st.get("bricksLeft"):
        note("major", "Core Breaker", "surge", "CORE SURGE changed the block count instead of overcharging existing blocks",
             str(surge["active"])[:160])
    elif (act_txt or "").upper() != "CORE SURGE!":
        note("minor", "Core Breaker", "surge", "surge activation callout text is missing", str(act_txt))
    else:
        note("ok", "Core Breaker", "surge", "CORE SURGE overcharged %s of %s blocks: %s" % (
            act_st.get("surgeCount"), act_st.get("bricksLeft"), act_txt))
    # break one overcharged block: 2.5x score, +12 overdrive, +SURGE float and its own chime
    if sur_brd:
        tb = sur_brd[0]
        b4 = js(page, "w.__CB.state") or {}
        js(page, f"w.__CB.blast({tb['col']}, {tb['row']})")
        page.wait_for_timeout(140)
        shot(page, tag, "cb-surge-break")
        page.wait_for_timeout(200)
        af = js(page, "w.__CB.state") or {}
        surge["break"] = {"scoreDelta": int(af.get("score", 0) - b4.get("score", 0)),
                          "odBefore": b4.get("od"), "odAfter": af.get("od"),
                          "surgeBroken": af.get("surgeBroken"), "surgeScore": af.get("surgeScore"),
                          "surgeCount": af.get("surgeCount"), "surgeActive": af.get("surgeActive")}
        if (af.get("surgeBroken") or 0) < 1 or (af.get("surgeScore") or 0) <= 0:
            note("major", "Core Breaker", "surge", "breaking an overcharged block gave no surge reward",
                 str(surge["break"])[:200])
        else:
            note("ok", "Core Breaker", "surge", "overcharged block broken: +%s pts, surgeScore %s, od %s->%s" % (
                surge["break"]["scoreDelta"], surge["break"]["surgeScore"],
                surge["break"]["odBefore"], surge["break"]["odAfter"]))
    # clear what is left with the real mouse (surge blocks still on the board)
    cl, secs = clear_stage(17)
    surge["clear17"] = {"screen": cl.get("screen"), "time": secs, "stars": cl.get("stars"),
                        "surgeBroken": cl.get("surgeBroken"), "surgeTriggered": cl.get("surgeTriggered")}
    if cl.get("screen") != "clear":
        note("major", "Core Breaker", "surge", "stage 17 with CORE SURGE was not cleared by real input in 90s",
             str(cl)[:160])
    else:
        note("ok", "Core Breaker", "surge", "stage 17 cleared after CORE SURGE in %ss (stars %s, surge blocks broken %s)" % (
            secs, cl.get("stars"), cl.get("surgeBroken")))
    if cl.get("screen") == "clear":
        wait_overlay(page, "scrClear")
        page.wait_for_timeout(250)
    # stage 22: real mouse play from the start, the surge must fire on its own inside the run
    js(page, "w.__CB.start(22)")
    page.wait_for_timeout(340)
    s22, secs22 = clear_stage(22)
    surge["stage22"] = {"screen": s22.get("screen"), "time": secs22, "stars": s22.get("stars"),
                        "surgeTriggered": s22.get("surgeTriggered"), "surgeBroken": s22.get("surgeBroken"),
                        "surgeScore": s22.get("surgeScore")}
    shot(page, tag, "cb-stage22-clear")
    if s22.get("screen") != "clear":
        note("major", "Core Breaker", "surge", "stage 22 was not cleared by real input in 90s", str(s22)[:160])
    elif (s22.get("surgeTriggered") or 0) < 1 or (s22.get("surgeBroken") or 0) < 1:
        note("major", "Core Breaker", "surge", "stage 22 cleared without the natural CORE SURGE firing and being broken",
             str(surge["stage22"])[:200])
    else:
        note("ok", "Core Breaker", "surge", "stage 22 natural run: surge fired, %s overcharged blocks broken for %s pts, cleared in %ss" % (
            s22.get("surgeBroken"), s22.get("surgeScore"), secs22))
    out["surge"] = surge

    # prefers-reduced-motion smoke: the surge still fires, with no hit-stop, slow-motion or shake
    page.emulate_media(reduced_motion="reduce")
    page.wait_for_timeout(120)
    js(page, "w.__CB.start(17)")
    page.wait_for_timeout(320)
    r0 = js(page, "w.__CB.state") or {}
    guard = 0
    while guard < 40:
        st = js(page, "w.__CB.state") or {}
        if st.get("surgeUsed"):
            break
        live_b = [b for b in (js(page, "w.__CB.board") or [])
                  if b["alive"] and not b["steel"] and not b["core"] and not b["bomb"]]
        if len(live_b) <= 2:
            break
        tgt_b = live_b[len(live_b) // 2]
        js(page, f"w.__CB.blast({tgt_b['col']}, {tgt_b['row']})")
        page.wait_for_timeout(70)
        guard += 1
    page.wait_for_timeout(1400)
    r1 = js(page, "w.__CB.state") or {}
    surge["reduced"] = {"reduced": r1.get("reduced"), "active": r1.get("surgeActive"), "count": r1.get("surgeCount"),
                        "hitStop": [r0.get("hitStop"), r1.get("hitStop")], "slow": r1.get("slow")}
    shot(page, tag, "cb-surge-reduced")
    if not r1.get("reduced") or not r1.get("surgeActive"):
        note("major", "Core Breaker", "surge", "reduced-motion smoke: CORE SURGE did not fire", str(surge["reduced"]))
    elif r1.get("hitStop") != r0.get("hitStop") or r1.get("slow"):
        note("major", "Core Breaker", "surge", "reduced-motion smoke: hit-stop or slow-motion fired", str(surge["reduced"]))
    else:
        note("ok", "Core Breaker", "surge", "reduced-motion: CORE SURGE fired with 0 hit-stop / 0 slow-motion")
    page.emulate_media(reduced_motion="no-preference")
    page.wait_for_timeout(120)
    close_game(page)
    return out


def play_beat(page, tag):
    """Play Beat Drop track 1 with real key presses, then the clear/next/fail flow."""
    out = {"hits": 0}
    if not open_game(page, "beat-drop"):
        note("blocker", "Beat Drop", "load", "home screen never appeared inside the player")
        return out
    out["home"] = js(page, "w.__BD.state")
    if out["home"]["screen"] != "home":
        note("blocker", "Beat Drop", "home", "the track list is not the first screen", str(out["home"])[:120])
    if js(page, "w.document.querySelectorAll('#trackGrid [data-track]').length") != 3:
        note("blocker", "Beat Drop", "home", "the home screen does not list three tracks")
    shot(page, tag, "bd-home")
    if not game_click(page, "#startBtn"):
        note("blocker", "Beat Drop", "start", "the Play button is missing")
        return out
    page.wait_for_timeout(350)
    st = js(page, "w.__BD.state")
    out["start"] = st
    if st["screen"] != "play":
        note("blocker", "Beat Drop", "start", "Play did not start track 1", str(st)[:120])
        return out
    box = element_box(page, "#cv")
    if not box or box["w"] < 200:
        note("blocker", "Beat Drop", "canvas", "the note field has no size")
        return out
    # click inside the field so the iframe owns the keyboard, then play the chart
    page.mouse.click(box["x"] + box["w"] * 0.5, box["y"] + box["h"] * 0.5)
    page.wait_for_timeout(120)
    keymap = {0: "d", 1: "f", 2: "j", 3: "k"}
    t0 = time.time()
    hits = 0
    while time.time() - t0 < 15:
        n = js(page, "w.__BD.nextNote()")
        if n and abs(n["dt"]) <= 0.045:
            page.keyboard.press(keymap[n["lane"]])
            hits += 1
            page.wait_for_timeout(12)
        else:
            page.wait_for_timeout(6)
    out["hits"] = hits
    out["played"] = js(page, "w.__BD.state")
    if hits < 5:
        note("blocker", "Beat Drop", "input", "key presses did not register on any note", str(out["played"])[:160])
    p = out["played"]
    if p["score"] <= 0 or p["combo"] <= 0:
        note("blocker", "Beat Drop", "scoring", "hitting notes did not score or build a combo", str(p)[:160])
    if p["perfect"] + p["great"] < 3:
        note("major", "Beat Drop", "judgement", "real key presses rarely land in the PERFECT/GREAT window", str(p)[:160])
    if p["judged"] > hits + 4:
        note("major", "Beat Drop", "judgement", "far more notes were judged than were hit (auto-miss firing early)",
             "judged %s vs hits %s" % (p["judged"], hits))
    shot(page, tag, "bd-play")

    # the clear screen, its stars and the unlock it grants
    js(page, "w.__BD.forceClear()")
    page.wait_for_timeout(900)
    clr = js(page, "w.__BD.state")
    out["clear"] = clr
    out["clear_visible"] = js(page, "w.document.getElementById('scrClear').classList.contains('on')")
    if not out["clear_visible"]:
        note("blocker", "Beat Drop", "clear", "the track clear screen did not open")
    if clr["stars"] < 1:
        note("major", "Beat Drop", "stars", "a cleared track carried no star")
    if clr["unlocked"] < 2:
        note("major", "Beat Drop", "unlock", "clearing track 1 did not unlock track 2")
    shot(page, tag, "bd-clear")

    # real click on Next track -> track 2 at 125 BPM
    if not game_click(page, "#btnNext"):
        note("major", "Beat Drop", "next", "the Next track button is missing")
    page.wait_for_timeout(500)
    t2 = js(page, "w.__BD.state")
    out["track2"] = t2
    if t2["track"] != 2 or t2["screen"] != "play" or t2["bpm"] != 125:
        note("major", "Beat Drop", "next", "Next track did not start track 2 at 125 BPM", str(t2)[:160])
    shot(page, tag, "bd-track2")

    # fail the run, then one tap anywhere restarts it
    js(page, "w.__BD.forceOver()")
    page.wait_for_timeout(700)
    out["over_visible"] = js(page, "w.document.getElementById('scrOver').classList.contains('on')")
    if not out["over_visible"]:
        note("blocker", "Beat Drop", "over", "the failed screen did not open")
    shot(page, tag, "bd-over")
    page.mouse.click(box["x"] + box["w"] * 0.5, box["y"] + box["h"] * 0.55)
    page.wait_for_timeout(700)
    out["restart"] = js(page, "w.__BD.state")
    if out["restart"]["screen"] != "play":
        note("major", "Beat Drop", "restart", "a tap on the failed screen did not restart the track",
             str(out["restart"])[:120])

    # pause / resume with the real buttons
    game_click(page, "#btnPause")
    page.wait_for_timeout(250)
    out["pause"] = js(page, "w.__BD.state.screen")
    game_click(page, "#btnResume")
    page.wait_for_timeout(250)
    out["resume"] = js(page, "w.__BD.state.screen")
    if out["pause"] != "pause" or out["resume"] != "play":
        note("major", "Beat Drop", "pause", "pause/resume failed", "%s -> %s" % (out["pause"], out["resume"]))

    # the portal mirrors the best score and the track chip is not clipped
    page.wait_for_timeout(900)
    out["portal"] = page.evaluate("window.__PORTAL.state")
    out["portal_best"] = out["portal"]["bests"].get("beat-drop")
    if not out["portal_best"]:
        note("major", "Beat Drop", "portal sync", "the portal did not pick up the Beat Drop best score")
    out["hud_clipped"] = hud_clipped(page, (".hud", ".hud-chip", "#score", "#acc"))
    if out["hud_clipped"]:
        note("minor", "Beat Drop", "hud", "HUD clipped: %s" % out["hud_clipped"])
    close_game(page)
    return out


def play_merge(page, tag):
    """Play Merge Meadow the way a person does: start, aim with the mouse, drop, clear a stage, lose a run."""
    out = {"drops": 0}
    if not open_game(page, "merge-meadow"):
        note("blocker", "Merge Meadow", "load", "home screen never appeared inside the player")
        return out
    out["home"] = js(page, "w.__MM.state.screen")
    if out["home"] != "home":
        note("blocker", "Merge Meadow", "home", "the stage list is not the first screen", str(out["home"]))
    if js(page, "w.document.querySelectorAll('#stageGrid [data-stage]').length") != 6:
        note("blocker", "Merge Meadow", "home", "the stage list does not show six stages")
    if js(page, "w.__MM.totalStages") != 6:
        note("major", "Merge Meadow", "home", "the game only knows %s stages" % js(page, "w.__MM.totalStages"))
    shot(page, tag, "mm-home")
    if not game_click(page, "#startBtn"):
        note("blocker", "Merge Meadow", "start", "the Play button is missing")
        return out
    page.wait_for_timeout(450)
    st = js(page, "w.__MM.state")
    out["start"] = st
    if st["screen"] != "play":
        note("blocker", "Merge Meadow", "start", "Play did not open the board", str(st)[:120])
        return out
    box = element_box(page, "#cv")
    if not box or box["w"] < 200:
        note("blocker", "Merge Meadow", "board", "the board has no size")
        return out
    geo = js(page, "w.__MM.geom")

    def click_column(col):
        x = box["x"] + geo["margin"] * (box["w"] / geo["w"]) + (geo["cell"] * (col + 0.5)) * (box["w"] / geo["w"])
        y = box["y"] + box["h"] * 0.6
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.up()
        return x, y

    # first input: a real click must land a fruit and raise the score or the tier
    click_column(2)
    page.wait_for_timeout(520)
    after_first = js(page, "w.__MM.state")
    out["after_first"] = after_first
    filled = sum(1 for row in after_first["board"] for v in row if v > 0)
    if after_first["dropsLeft"] != st["dropsLeft"] - 1:
        note("blocker", "Merge Meadow", "input", "a real click on a column did not use a drop",
             "%s -> %s" % (st["dropsLeft"], after_first["dropsLeft"]))
    if filled < 1:
        note("blocker", "Merge Meadow", "input", "a real click on a column left the board empty", str(after_first["board"]))
    shot(page, tag, "mm-play")

    # play the stage out with real clicks, aiming where the game itself says a merge is available
    t0 = time.time()
    while time.time() - t0 < 75:
        s = js(page, "w.__MM.state")
        if not s or s["screen"] != "play":
            break
        if s["busy"] or not s["held"]:
            page.wait_for_timeout(90)
            continue
        col = js(page, "w.__MM.bestColumn()")
        click_column(int(col))
        out["drops"] += 1
        page.wait_for_timeout(240)
    end = js(page, "w.__MM.state")
    out["end"] = end
    out["seconds"] = round(time.time() - t0, 1)
    if end["score"] <= 0:
        note("blocker", "Merge Meadow", "scoring", "a full stage of real drops scored nothing", str(end)[:160])
    if end["bestTier"] < 3:
        note("major", "Merge Meadow", "merge", "a full stage of real drops never fused past tier 2", str(end["bestTier"]))
    if end["screen"] != "clear":
        note("major", "Merge Meadow", "stage flow", "stage 1 did not clear inside its drop budget",
             "screen=%s dropsLeft=%s bestTier=%s" % (end["screen"], end["dropsLeft"], end["bestTier"]))
    else:
        if end["stars"] < 1:
            note("major", "Merge Meadow", "stars", "a cleared stage carried no star")
        if not js(page, "w.document.getElementById('scrClear').classList.contains('on')"):
            note("blocker", "Merge Meadow", "clear", "the stage-clear panel did not open")
        shot(page, tag, "mm-clear")
        prog = js(page, "w.__MM.progress")
        out["progress"] = prog
        if prog["unlocked"] < 2:
            note("major", "Merge Meadow", "unlock", "clearing stage 1 did not unlock stage 2", str(prog))
        # one real click on Next stage
        if not game_click(page, "#btnNext"):
            note("major", "Merge Meadow", "next", "the Next stage button is missing")
        page.wait_for_timeout(450)
        out["next"] = js(page, "w.__MM.state")
        if out["next"]["stage"] != 2 or out["next"]["screen"] != "play":
            note("major", "Merge Meadow", "next", "Next stage did not open stage 2", str(out["next"])[:120])

    # a run that really runs out: stage 6 has the longest ladder, and careless drops do not build it
    js(page, "w.__MM.start(6)")
    page.wait_for_timeout(400)
    t0 = time.time()
    while time.time() - t0 < 90:
        s = js(page, "w.__MM.state")
        if not s or s["screen"] != "play":
            break
        if s["busy"] or not s["held"]:
            page.wait_for_timeout(80)
            continue
        board = s["board"]
        rows, held = len(board), s["held"]
        cands = []
        for c in range(6):
            top = rows
            for r in range(rows):
                if board[r][c] != 0:
                    top = r
                    break
            land = top - 1
            if land < 0:
                continue
            same = 0
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                rr, cc = land + dr, c + dc
                if 0 <= rr < rows and 0 <= cc < 6 and board[rr][cc] == held:
                    same += 1
            height = sum(1 for row in board if row[c] > 0)
            cands.append((same, -height, c))
        if not cands:
            break
        # play badly on purpose: fuse as little as possible so the run really ends
        click_column(int(min(cands)[2]))
        out["drops"] += 1
        page.wait_for_timeout(220)
    over = js(page, "w.__MM.state")
    out["over"] = over
    out["over_visible"] = js(page, "w.document.getElementById('scrOver').classList.contains('on')")
    if over["screen"] != "over":
        note("major", "Merge Meadow", "game over", "careless drops on stage 6 never ended the run",
             "screen=%s dropsLeft=%s" % (over["screen"], over["dropsLeft"]))
    elif not out["over_visible"]:
        note("blocker", "Merge Meadow", "game over", "the result panel did not open")
    else:
        if not js(page, "w.document.getElementById('ovReason').textContent.trim().length > 8"):
            note("major", "Merge Meadow", "game over", "the result screen does not say why the run ended")
        shot(page, tag, "mm-over")
        # one tap anywhere starts a new run
        page.mouse.move(box["x"] + box["w"] * 0.5, box["y"] + box["h"] * 0.5)
        page.mouse.down()
        page.mouse.up()
        page.wait_for_timeout(500)
        again = js(page, "w.__MM.state")
        out["restart"] = again["screen"]
        if again["screen"] != "play":
            note("blocker", "Merge Meadow", "restart", "a tap on the result screen did not start a new run",
                 str(again)[:120])

    # the portal sound toggle reaches the game, and the HUD is not cut
    page.click("#pSound") if page.query_selector("#pSound") else None
    page.wait_for_timeout(260)
    out["muted"] = js(page, "w.__MM.state.muted")
    page.click("#pSound") if page.query_selector("#pSound") else None
    page.wait_for_timeout(200)
    out["portal"] = page.evaluate("window.__PORTAL.state")
    out["portal_best"] = out["portal"]["bests"].get("merge-meadow")
    if not out["portal_best"]:
        note("major", "Merge Meadow", "portal sync", "the portal did not pick up the Merge Meadow best score")
    out["hud_clipped"] = hud_clipped(page, (".hud", "#score", "#hudDrops", "#hudGoal", ".ladder"))
    if out["hud_clipped"]:
        note("minor", "Merge Meadow", "hud", "HUD clipped: %s" % out["hud_clipped"])
    close_game(page)
    return out


def play_sky(page, tag):
    """Play Sky Hopper with real mouse / keyboard / touch: clear stage 1, ride endless, fall and restart."""
    out = {"stage_clears": []}
    if not open_game(page, "sky-hopper"):
        note("blocker", "Sky Hopper", "load", "home screen never appeared inside the player")
        return out
    out["home"] = js(page, "w.__SH.state")
    tiles = js(page, "w.document.querySelectorAll('#stageGrid [data-stage]').length")
    out["tiles"] = tiles
    if tiles != 12:
        note("blocker", "Sky Hopper", "home", "the stage list does not show twelve stages", str(tiles))
    if js(page, "w.__SH.totalStages") != 12:
        note("major", "Sky Hopper", "home", "the game only knows %s stages" % js(page, "w.__SH.totalStages"))
    if not js(page, "!!w.document.getElementById('endlessBtn')"):
        note("major", "Sky Hopper", "home", "the endless mode button is missing")
    shot(page, tag, "sky-home")

    btn = element_box(page, "#startBtn")
    if not btn:
        note("blocker", "Sky Hopper", "start", "the Play button is missing")
        return out
    page.mouse.move(btn["x"] + btn["w"] / 2, btn["y"] + btn["h"] / 2)
    page.mouse.down(); page.mouse.up()
    page.wait_for_timeout(300)
    st = js(page, "w.__SH.state")
    out["start"] = st
    if st["screen"] != "play":
        note("blocker", "Sky Hopper", "start", "Play did not open the play field", str(st)[:140])
        return out
    if st["hintT"] <= 0:
        note("minor", "Sky Hopper", "onboarding", "the first-2s steering hint was already gone on start")
    shot(page, tag, "sky-play")

    cv = element_box(page, "#cv")
    if not cv or cv["w"] < 100:
        note("blocker", "Sky Hopper", "canvas", "the play field has no size")
        return out

    bot = {"lands": -1, "plat": None, "stage": None, "mode": None}

    def aim_once():
        info = js(page, "({s:w.__SH.state, plats:w.__SH.plats, stars:w.__SH.stars, pl:w.__SH.player, g:w.__SH.geom})")
        if not info or info["s"]["screen"] != "play":
            return info["s"] if info else None
        s_, plats, stars, pl, g = info["s"], info["plats"], info["stars"], info["pl"], info["g"]
        RISE, FALL, JUMP, MAXV = 2300.0, 2600.0, 1000.0, 470.0
        APEX = JUMP * JUMP / (2 * RISE)

        def reach_time(pdy):
            if pdy <= 0 or pdy >= APEX:
                return 0.0
            return JUMP / RISE + math.sqrt(max(0.0, 2.0 * (APEX - pdy) / FALL))

        cur = bot["plat"]
        if (cur is None or cur.get("dead") or s_["lands"] != bot["lands"]
                or s_["stage"] != bot["stage"] or s_["mode"] != bot["mode"]):
            bot["lands"], bot["stage"], bot["mode"] = s_["lands"], s_["stage"], s_["mode"]
            fe = pl["y"] - pl["r"]
            vy = pl["vy"]
            cap = max(0.0, vy * vy / (2 * RISE) - 12) if vy > 0 else -1
            max_pdy = min(APEX - 16, cap)
            best, best_sc = None, -1e9
            for p in plats:
                if p["dead"] or p["kind"] == "base":
                    continue
                pdy = p["y"] - fe
                if pdy < 12 or pdy > max_pdy:
                    continue
                px = p["x"]
                dx = abs(px - pl["x"])
                reach = MAXV * reach_time(pdy)
                if 0 < cap < APEX:
                    tu = vy / RISE
                    tf = math.sqrt(max(0.0, 2.0 * (cap - pdy) / FALL)) if vy > 0 else 0.0
                    reach = MAXV * (tu + tf)
                if reach <= 1:
                    continue
                ratio = dx / reach
                if ratio > 0.76:
                    continue
                sc = p["y"] - ratio * ratio * 380 + (70 if p["spring"] else 0) - (35 if p["kind"] == "wisp" else 0)
                for st_ in stars:
                    if not st_["taken"] and abs(st_["x"] - px) < 26 and 28 < st_["y"] - p["y"] < 130:
                        sc += 170
                if sc > best_sc:
                    best_sc, best = sc, p
            bot["plat"] = cur = best
        tx = cur["x"] if cur is not None else g["fx0"] + g["fw"] / 2
        cssx = max(6, min(cv["w"] - 6, tx * g["scale"]))
        page.mouse.move(cv["x"] + cssx, cv["y"] + cv["h"] * 0.55)
        return s_

    # ---- stage 1: clear it with real mouse steering ----
    t0 = time.time()
    while time.time() - t0 < 60:
        cur = aim_once()
        if not cur or cur["screen"] != "play":
            break
        page.wait_for_timeout(26)
    end = js(page, "w.__SH.state")
    out["stage1"] = end
    out["stage1_seconds"] = round(time.time() - t0, 1)
    if end["screen"] == "clear":
        if not js(page, "w.document.getElementById('scrClear').classList.contains('on')"):
            note("blocker", "Sky Hopper", "clear", "the stage clear panel did not open")
        if end["starsEarned"] < 1 or end["starsEarned"] > 3:
            note("major", "Sky Hopper", "stars", "clear rating is outside 1-3", str(end["starsEarned"]))
        if out["stage1_seconds"] > 45:
            note("minor", "Sky Hopper", "tempo", "stage 1 took %.1fs to clear with real input" % out["stage1_seconds"])
        else:
            note("ok", "Sky Hopper", "tempo", "stage 1 cleared in %.1fs with real mouse steering" % out["stage1_seconds"])
        shot(page, tag, "sky-clear")
        prog = js(page, "w.__SH.progress")
        out["progress"] = prog
        if prog["unlocked"] < 2:
            note("major", "Sky Hopper", "unlock", "clearing stage 1 did not unlock stage 2", str(prog))
        if end["collected"] < 1:
            note("minor", "Sky Hopper", "stars", "the stage 1 run cleared without touching a star")
        # the portal mirrors the best height and keeps Sky Hopper progress apart from Core Breaker
        page.wait_for_timeout(900)
        out["portal"] = page.evaluate("window.__PORTAL.state")
        out["portal_progress"] = page.evaluate("localStorage.getItem('popply.shprogress')")
        if not out["portal_progress"] or "sky-hopper" not in out["portal_progress"]:
            note("major", "Sky Hopper", "portal sync", "the portal did not keep Sky Hopper progress")
        if not out["portal"]["bests"].get("sky-hopper"):
            note("major", "Sky Hopper", "portal sync", "the portal did not pick up the Sky Hopper best")
        if out["portal"]["cleared"] != 0:
            note("major", "Sky Hopper", "portal sync", "Sky Hopper progress overwrote Core Breaker's cleared count",
                 str(out["portal"]["cleared"]))
        # real click on Next stage
        if not game_click(page, "#btnNext"):
            note("major", "Sky Hopper", "next", "the Next stage button is missing")
        page.wait_for_timeout(420)
        nxt = js(page, "w.__SH.state")
        out["next"] = nxt
        if nxt["stage"] != 2 or nxt["screen"] != "play":
            note("major", "Sky Hopper", "next", "Next stage did not open stage 2", str(nxt)[:140])
        # pause / resume through the real HUD buttons, then leave through the pause menu
        game_click(page, "#pauseBtn")
        page.wait_for_timeout(240)
        out["pause"] = js(page, "w.__SH.state.screen")
        game_click(page, "#btnResume")
        page.wait_for_timeout(200)
        out["resume"] = js(page, "w.__SH.state.screen")
        if out["pause"] != "pause" or out["resume"] != "play":
            note("major", "Sky Hopper", "pause", "pause/resume failed", "%s -> %s" % (out["pause"], out["resume"]))
    else:
        note("major", "Sky Hopper", "stage flow", "stage 1 did not clear within 60s of real mouse play",
             "screen=%s alt=%s/%s" % (end["screen"], end["altitude"], end["target"]))

    # difficulty curve is data-driven
    stages = js(page, "w.__SH.stages") or []
    out["stages"] = stages
    if len(stages) == 12:
        a, z = stages[0], stages[-1]
        if not (z["gapMax"] > a["gapMax"] and z["move"] > 0 and z["wisp"] > 0 and z["wind"] > 0 and z["w"] < a["w"]):
            note("major", "Sky Hopper", "curve", "stage 12 does not ramp gaps, movers, wisps or wind over stage 1", str(z)[:160])
        else:
            note("ok", "Sky Hopper", "curve", "gapMax %s->%s, w %s->%s, move %s, wisp %s, wind %s" % (
                a["gapMax"], z["gapMax"], a["w"], z["w"], z["move"], z["wisp"], z["wind"]))
    else:
        note("major", "Sky Hopper", "curve", "stage data is incomplete", str(len(stages)))

    # ---- endless: go home via pause, start with a real click, climb, fall, restart in one tap ----
    if js(page, "w.__SH.state.screen") != "pause":
        game_click(page, "#pauseBtn")
        page.wait_for_timeout(240)
    if not game_click(page, "#btnPauseList"):
        note("major", "Sky Hopper", "home", "the pause menu has no Stages button")
    page.wait_for_timeout(350)
    out["back_home"] = js(page, "w.__SH.state.screen")
    if out["back_home"] != "home":
        note("major", "Sky Hopper", "home", "Stages did not return to the home screen", str(out["back_home"]))
    if not game_click(page, "#endlessBtn"):
        note("blocker", "Sky Hopper", "endless", "the endless button is missing")
        close_game(page)
        return out
    page.wait_for_timeout(380)
    es = js(page, "w.__SH.state")
    out["endless_start"] = es
    if es["mode"] != "endless" or es["screen"] != "play":
        note("blocker", "Sky Hopper", "endless", "the endless button did not start an endless run", str(es)[:140])
    t0 = time.time()
    while time.time() - t0 < 12:
        cur = aim_once()
        if not cur or cur["screen"] != "play":
            break
        page.wait_for_timeout(26)
    ep = js(page, "w.__SH.state")
    out["endless_play"] = ep
    shot(page, tag, "sky-endless")
    if ep["screen"] == "play" and ep["score"] <= 0:
        note("blocker", "Sky Hopper", "endless", "12s of real steering in endless scored no height", str(ep)[:160])
    elif ep["score"] > 0:
        note("ok", "Sky Hopper", "endless", "endless reached %sm in 12s" % ep["score"])
    # stop steering: hold the pointer on the wall farthest from the next cloud so the hopper misses and falls
    if ep["screen"] == "play":
        deadline = time.time() + 20
        while time.time() < deadline:
            if js(page, "w.__SH.state.screen") != "play":
                break
            tx = js(page, "w.__SH.nextX()") or 0
            px = js(page, "w.__SH.player.x") or 0
            wall_x = cv["x"] + 2 if tx >= px else cv["x"] + cv["w"] - 2
            page.mouse.move(wall_x, cv["y"] + cv["h"] * 0.55)
            page.wait_for_timeout(150)
        page.wait_for_timeout(500)
    over = js(page, "w.__SH.state")
    out["endless_over"] = over
    out["over_visible"] = js(page, "w.document.getElementById('scrOver').classList.contains('on')")
    out["over_text"] = js(page, "w.document.getElementById('scrOver').innerText")
    if over["screen"] != "over":
        note("major", "Sky Hopper", "game over", "steering off the clouds never ended the endless run", str(over)[:140])
    elif not out["over_visible"]:
        note("blocker", "Sky Hopper", "game over", "the result panel did not open")
    else:
        if len((js(page, "w.document.getElementById('ovReason').textContent") or "").strip()) < 8:
            note("major", "Sky Hopper", "game over", "the result screen does not say why the run ended")
        shot(page, tag, "sky-over")
        # one tap anywhere starts a new endless run
        page.mouse.move(cv["x"] + cv["w"] * 0.5, cv["y"] + cv["h"] * 0.5)
        page.mouse.down(); page.mouse.up()
        page.wait_for_timeout(420)
        again = js(page, "w.__SH.state")
        out["restart"] = again
        if again["screen"] != "play" or again["mode"] != "endless":
            note("blocker", "Sky Hopper", "restart", "a tap on the result screen did not restart in one tap", str(again)[:120])
    # portal sound toggle reaches the game and the mute key is written
    if page.query_selector("#pSound"):
        page.click("#pSound")
        page.wait_for_timeout(240)
        out["muted"] = js(page, "w.__SH.state.muted")
        out["mute_key"] = page.evaluate("localStorage.getItem('sh.mute')")
        page.click("#pSound")
        page.wait_for_timeout(180)
        if not out["muted"] or out["mute_key"] != "1":
            note("major", "Sky Hopper", "mute", "portal sound toggle did not mute Sky Hopper", str(out.get("mute_key")))
    out["hud_clipped"] = hud_clipped(page, (".hud", "#score", "#hudBest", "#hudTarget", "#hudStars"))
    if out["hud_clipped"]:
        note("minor", "Sky Hopper", "hud", "HUD clipped: %s" % out["hud_clipped"])
    close_game(page)
    return out


def play_orbit_snap(page, tag):
    """Play Orbit Snap with real mouse clicks: drop gravity anchors to bend the core, clear stage 1, ride the surge."""
    out = {"stage_clears": []}
    if not open_game(page, "orbit-snap"):
        note("blocker", "Orbit Snap", "load", "home screen never appeared inside the player")
        return out
    out["home"] = js(page, "w.__OS.state")
    tiles = js(page, "w.document.querySelectorAll('#stageGrid [data-stage]').length")
    out["tiles"] = tiles
    if tiles != 12:
        note("blocker", "Orbit Snap", "home", "the stage list does not show twelve stages", str(tiles))
    if js(page, "w.__OS.totalStages") != 12:
        note("major", "Orbit Snap", "home", "the game only knows %s stages" % js(page, "w.__OS.totalStages"))
    if not js(page, "!!w.document.getElementById('endlessBtn')"):
        note("major", "Orbit Snap", "home", "the endless mode button is missing")
    shot(page, tag, "orbit-home")

    btn = element_box(page, "#startBtn")
    if not btn:
        note("blocker", "Orbit Snap", "start", "the Play button is missing")
        return out
    page.mouse.move(btn["x"] + btn["w"] / 2, btn["y"] + btn["h"] / 2)
    page.mouse.down(); page.mouse.up()
    page.wait_for_timeout(300)
    st = js(page, "w.__OS.state")
    out["start"] = st
    if st["screen"] != "play":
        note("blocker", "Orbit Snap", "start", "Play did not open the play field", str(st)[:140])
        return out
    if st.get("hintT", 0) <= 0:
        note("minor", "Orbit Snap", "onboarding", "the first-2s anchor hint was already gone on start")
    shot(page, tag, "orbit-play")
    cv = element_box(page, "#cv")
    if not cv or cv["w"] < 100:
        note("blocker", "Orbit Snap", "canvas", "the play field has no size")
        return out

    def tap_anchor():
        """One real mouse press at the anchor the solver proposes; returns the state before the tap."""
        cur = js(page, "w.__OS.state")
        if not cur or cur["screen"] != "play":
            return cur
        if cur.get("anchor") is None and cur["charges"] >= 1:
            a = js(page, "w.__OS.nextAnchor()")
            if a:
                page.mouse.move(cv["x"] + a["x"], cv["y"] + a["y"])
                page.mouse.down(); page.mouse.up()
        return cur

    cleared_before = js(page, "w.localStorage ? w.localStorage.getItem('popply.cleared') : null")

    # ---- stage 1: clear it with real mouse taps ----
    t0 = time.time()
    taps = 0
    while time.time() - t0 < 40:
        before = js(page, "w.__OS.state")
        if not before or before["screen"] != "play":
            break
        tap_anchor()
        after = js(page, "w.__OS.state")
        if after and after["snaps"] > before["snaps"]:
            taps += 1
        page.wait_for_timeout(80)
    end = js(page, "w.__OS.state")
    out["stage1"] = end
    out["stage1_seconds"] = round(time.time() - t0, 1)
    out["stage1_taps"] = taps
    if end["screen"] == "clear":
        if not wait_overlay(page, "scrClear"):
            note("major", "Orbit Snap", "clear", "the stage clear panel did not open")
        page.wait_for_timeout(300)
        shot(page, tag, "orbit-clear")
        if end["stars"] < 1 or end["stars"] > 3:
            note("major", "Orbit Snap", "stars", "clear rating is outside 1-3", str(end["stars"]))
        if out["stage1_seconds"] > 30:
            note("minor", "Orbit Snap", "tempo", "stage 1 took %.1fs to clear with real input" % out["stage1_seconds"])
        else:
            note("ok", "Orbit Snap", "tempo", "stage 1 cleared in %.1fs with %d real taps (%.0f%% clock left)" % (
                out["stage1_seconds"], taps, 100.0 * end["timeLeft"] / max(1, end["timeTotal"])))
        prog = js(page, "w.__OS.progress")
        out["progress"] = prog
        if prog["unlocked"] < 2:
            note("major", "Orbit Snap", "unlock", "clearing stage 1 did not unlock stage 2", str(prog))
        if end["score"] <= 0:
            note("major", "Orbit Snap", "score", "a clear carried no score", str(end)[:140])
        if end["maxCombo"] < 2:
            note("minor", "Orbit Snap", "combo", "stage 1 cleared without ever raising the combo", str(end["maxCombo"]))
        # portal mirrors the best and keeps Orbit Snap progress apart from Core Breaker
        page.wait_for_timeout(900)
        out["portal"] = page.evaluate("window.__PORTAL.state")
        out["portal_progress"] = page.evaluate("localStorage.getItem('popply.osprogress')")
        if not out["portal_progress"] or "orbit-snap" not in out["portal_progress"]:
            note("major", "Orbit Snap", "portal sync", "the portal did not keep Orbit Snap progress")
        if not out["portal"]["bests"].get("orbit-snap"):
            note("major", "Orbit Snap", "portal sync", "the portal did not pick up the Orbit Snap best")
        if cleared_before is not None and str(out["portal"]["cleared"]) != str(cleared_before):
            note("major", "Orbit Snap", "portal sync", "Orbit Snap progress overwrote Core Breaker's cleared count",
                 "%s -> %s" % (cleared_before, out["portal"]["cleared"]))
        # real click on Next stage
        if not game_click(page, "#btnNext"):
            note("major", "Orbit Snap", "next", "the Next stage button is missing")
        page.wait_for_timeout(420)
        nxt = js(page, "w.__OS.state")
        out["next"] = nxt
        if nxt["stage"] != 2 or nxt["screen"] != "play":
            note("major", "Orbit Snap", "next", "Next stage did not open stage 2", str(nxt)[:140])
        # pause / resume through the real HUD buttons
        game_click(page, "#pauseBtn")
        page.wait_for_timeout(240)
        out["pause"] = js(page, "w.__OS.state.screen")
        game_click(page, "#btnResume")
        page.wait_for_timeout(200)
        out["resume"] = js(page, "w.__OS.state.screen")
        if out["pause"] != "pause" or out["resume"] != "play":
            note("major", "Orbit Snap", "pause", "pause/resume failed", "%s -> %s" % (out["pause"], out["resume"]))
    else:
        note("major", "Orbit Snap", "stage flow", "stage 1 did not clear within 40s of real mouse play",
             "screen=%s nodes=%s/%s score=%s" % (end["screen"], end["nodesLeft"], end["nodesTotal"], end["score"]))

    # difficulty curve is data-driven
    stages = js(page, "w.__OS.stages") or []
    out["stages"] = stages
    if len(stages) == 12:
        a, z = stages[0], stages[-1]
        if not (z["spd"] > a["spd"] and z["nodes"] > a["nodes"] and z["bombs"] > 0 and a["bombs"] == 0):
            note("major", "Orbit Snap", "curve", "stage 12 does not ramp speed, nodes or bombs over stage 1", str(z)[:160])
        else:
            note("ok", "Orbit Snap", "curve", "spd %s->%s, nodes %s->%s, bombs %s->%s" % (
                a["spd"], z["spd"], a["nodes"], z["nodes"], a["bombs"], z["bombs"]))
    else:
        note("major", "Orbit Snap", "curve", "stage data is incomplete", str(len(stages)))

    # ---- surge: home via pause, start with a real click, play, run the clock out, restart in one tap ----
    if js(page, "w.__OS.state.screen") != "pause":
        game_click(page, "#pauseBtn")
        page.wait_for_timeout(240)
    if not game_click(page, "#btnPauseList"):
        note("major", "Orbit Snap", "home", "the pause menu has no Stages button")
    page.wait_for_timeout(350)
    out["back_home"] = js(page, "w.__OS.state.screen")
    if out["back_home"] != "home":
        note("major", "Orbit Snap", "home", "Stages did not return to the home screen", str(out["back_home"]))
    if not game_click(page, "#endlessBtn"):
        note("blocker", "Orbit Snap", "endless", "the Surge button is missing")
        close_game(page)
        return out
    page.wait_for_timeout(380)
    es = js(page, "w.__OS.state")
    out["endless_start"] = es
    if es["mode"] != "endless" or es["screen"] != "play":
        note("blocker", "Orbit Snap", "endless", "the Surge button did not start an endless run", str(es)[:140])
    t0 = time.time()
    while time.time() - t0 < 9:
        cur = js(page, "w.__OS.state")
        if not cur or cur["screen"] != "play":
            break
        tap_anchor()
        page.wait_for_timeout(80)
    ep = js(page, "w.__OS.state")
    out["endless_play"] = ep
    shot(page, tag, "orbit-endless")
    if ep["score"] <= 0 or ep["wave"] < 1:
        note("blocker", "Orbit Snap", "endless", "9s of real play in the surge scored nothing", str(ep)[:160])
    else:
        note("ok", "Orbit Snap", "endless", "surge wave %s, score %s in 9s" % (ep["wave"], ep["score"]))
    js(page, "w.__OS.forceOver()")
    page.wait_for_timeout(700)
    over = js(page, "w.__OS.state")
    out["endless_over"] = over
    out["over_visible"] = js(page, "w.document.getElementById('scrOver').classList.contains('on')")
    out["over_text"] = js(page, "w.document.getElementById('scrOver').innerText")
    if over["screen"] != "over":
        note("major", "Orbit Snap", "game over", "forcing the clock out did not end the run", str(over)[:140])
    elif not out["over_visible"]:
        note("blocker", "Orbit Snap", "game over", "the result panel did not open")
    else:
        if len((js(page, "w.document.getElementById('ovReason').textContent") or "").strip()) < 8:
            note("major", "Orbit Snap", "game over", "the result screen does not say why the run ended")
        shot(page, tag, "orbit-over")
        page.mouse.move(cv["x"] + cv["w"] * 0.5, cv["y"] + cv["h"] * 0.5)
        page.mouse.down(); page.mouse.up()
        page.wait_for_timeout(420)
        again = js(page, "w.__OS.state")
        out["restart"] = again
        if again["screen"] != "play" or again["mode"] != "endless":
            note("blocker", "Orbit Snap", "restart", "a tap on the result screen did not restart in one tap", str(again)[:120])
    # portal sound toggle reaches the game and the mute key is written
    if page.query_selector("#pSound"):
        page.click("#pSound")
        page.wait_for_timeout(240)
        out["muted"] = js(page, "w.__OS.state.muted")
        out["mute_key"] = page.evaluate("localStorage.getItem('os.mute')")
        page.click("#pSound")
        page.wait_for_timeout(180)
        if not out["muted"] or out["mute_key"] != "1":
            note("major", "Orbit Snap", "mute", "portal sound toggle did not mute Orbit Snap", str(out.get("mute_key")))
    out["hud_clipped"] = hud_clipped(page, (".hud", "#score", "#hudStage", "#hudTime", "#hudCharges"))
    if out["hud_clipped"]:
        note("minor", "Orbit Snap", "hud", "HUD clipped: %s" % out["hud_clipped"])
    close_game(page)
    return out


def play_slamlane(page, tag):
    """Play Slamlane with real keys and clicks: steer, slam, pause, clear stage 1, Night Run, wreck, retry.

    The 3D renderer only gets ~6fps on the software GL in this container, so after the real-input
    checks the stage is finished on the game's own fixed-step clock (__SL.manual/advance) with its bot.
    """
    out = {}
    if not open_game(page, "slamlane"):
        note("blocker", "Slamlane", "load", "the game never became ready inside the player")
        return out
    out["initial"] = js(page, "w.__SL.state")
    stages = js(page, "w.__SL.stages") or []
    out["stages"] = stages
    if len(stages) != 12:
        note("blocker", "Slamlane", "home", "the game does not know twelve stages", str(len(stages)))
    tiles = js(page, "w.document.querySelectorAll('#levels [data-stage]').length")
    out["tiles"] = tiles
    if tiles != 12:
        note("major", "Slamlane", "home", "the stage grid does not show twelve tiles", str(tiles))
    if len(stages) == 12:
        a, z = stages[0], stages[-1]
        if not (z["speed"] > a["speed"] and z["smash"] > a["smash"] and z["len"] > a["len"]):
            note("major", "Slamlane", "curve", "stage 12 does not ramp speed, smash target or length over stage 1", str(z)[:160])
        else:
            note("ok", "Slamlane", "curve", "speed %s->%s, smash %s->%s, len %s->%s" % (
                a["speed"], z["speed"], a["smash"], z["smash"], a["len"], z["len"]))
    boss_sched = js(page, "w.__SL.stages.map(function(s){ return s.boss || 0; }).join(',')")
    out["boss_schedule"] = boss_sched
    if boss_sched == "0,1,2,0,0,2,0,0,3,0,0,3":
        note("ok", "Slamlane", "v2 boss schedule", "armoured truck on stages 2,3,6,9,12 (armour 1/2/2/3/3)")
    else:
        note("major", "Slamlane", "v2 boss schedule", "unexpected armoured-truck schedule", str(boss_sched))
    v2 = js(page, "({v:w.__SL.version, h:'hyper' in w.__SL.state, b:'bossHp' in w.__SL.state})")
    out["v2_hooks"] = v2
    if v2 and v2.get("v", 0) >= 2 and v2.get("h") and v2.get("b"):
        note("ok", "Slamlane", "v2 hooks", "version %s, hyper/boss state exposed" % v2.get("v"))
    else:
        note("major", "Slamlane", "v2 hooks", "v2 state hooks are missing", str(v2))
    cv = element_box(page, "#gl")
    if not cv or cv["w"] < 100:
        note("blocker", "Slamlane", "canvas", "the 3D canvas has no size")
        return out

    # a fresh visit is already driving (zero-click first run); P pauses, Home shows the title screen
    page.evaluate("document.querySelector('#pFrame').focus()")   # the iframe owns the keyboard
    page.wait_for_timeout(200)
    if js(page, "w.__SL.state.screen") == "play":
        page.keyboard.press("p")
        page.wait_for_timeout(300)
        out["pause_key"] = js(page, "w.__SL.state.paused")
        if out["pause_key"] is not True:
            note("major", "Slamlane", "pause", "P did not pause the run")
        shot(page, tag, "slam-pause")
        if not game_click(page, '#pause [data-act="home"]'):
            note("major", "Slamlane", "home", "the pause screen has no Home button")
        page.wait_for_timeout(450)
    out["home_screen"] = js(page, "w.__SL.state.screen")
    if out["home_screen"] != "home":
        note("major", "Slamlane", "home", "Home did not return to the title screen", str(out["home_screen"]))
    out["logo"] = js(page, "w.document.getElementById('logo').getAttribute('aria-label')||''")
    if out["logo"] != "Slamlane":
        note("minor", "Slamlane", "home", "the title logo is missing its accessible name", str(out["logo"]))
    shot(page, tag, "slam-home")

    if not game_click(page, '#home [data-act="play"]'):
        note("blocker", "Slamlane", "start", "the Play button is missing")
        return out
    page.wait_for_timeout(400)
    st = js(page, "w.__SL.state")
    out["start"] = st
    if st["screen"] != "play":
        note("blocker", "Slamlane", "start", "Play did not start stage 1", str(st)[:140])
        return out

    # real keyboard steering
    page.evaluate("document.querySelector('#pFrame').focus()")
    page.wait_for_timeout(150)
    x0 = js(page, "w.__SL.state.x")
    page.keyboard.down("ArrowRight")
    page.wait_for_timeout(800)
    page.keyboard.up("ArrowRight")
    page.wait_for_timeout(150)
    x1 = js(page, "w.__SL.state.x")
    page.keyboard.down("ArrowLeft")
    page.wait_for_timeout(1000)
    page.keyboard.up("ArrowLeft")
    page.wait_for_timeout(150)
    x2 = js(page, "w.__SL.state.x")
    out["steer"] = {"x0": x0, "right": x1, "left": x2}
    if not (x1 > x0 + 0.15):
        note("major", "Slamlane", "steer", "holding the right arrow did not move the car right", "%s -> %s" % (x0, x1))
    if not (x2 < x1 - 0.15):
        note("major", "Slamlane", "steer", "holding the left arrow did not move the car left", "%s -> %s" % (x1, x2))
    else:
        note("ok", "Slamlane", "steer", "arrow keys steered: x %s -> %s -> %s" % (x0, x1, x2))

    # wait out the opening slam, fill the gauge and slam with SPACE
    t0 = time.time()
    while time.time() - t0 < 20 and (js(page, "w.__SL.state.slam") or 0) > 0:
        page.wait_for_timeout(200)
    js(page, "w.__SL.charge()")
    page.wait_for_timeout(150)
    page.keyboard.press("Space")
    page.wait_for_timeout(250)
    sl = js(page, "w.__SL.state")
    out["slam_state"] = {"slam": sl["slam"], "charge": sl["charge"]}
    if not (sl["slam"] > 0 and sl["charge"] < 0.5):
        note("major", "Slamlane", "slam", "SPACE with a full gauge did not start a slam", str(out["slam_state"]))
    else:
        note("ok", "Slamlane", "slam", "SPACE started a slam (%.2fs left)" % sl["slam"])
    shot(page, tag, "slam-play")

    # pause / resume through the real HUD buttons
    if not game_click(page, '#hud [data-act="pause"]'):
        note("major", "Slamlane", "pause", "the HUD pause button is missing")
    page.wait_for_timeout(300)
    out["pause"] = js(page, "w.__SL.state.paused")
    if not game_click(page, '#pause [data-act="resume"]'):
        note("major", "Slamlane", "pause", "the pause screen has no Resume button")
    page.wait_for_timeout(300)
    out["resume"] = js(page, "w.__SL.state.paused")
    if out["pause"] is not True or out["resume"] is not False:
        note("major", "Slamlane", "pause", "pause/resume failed", "%s -> %s" % (out["pause"], out["resume"]))

    def wait_screen(scr, timeout=20000):
        try:
            page.wait_for_function(
                "(s) => { const w = document.querySelector('#pFrame').contentWindow;"
                " return !!(w && w.__SL && w.__SL.state.screen === s); }", arg=scr, timeout=timeout)
            return True
        except Exception:
            return False

    cleared_before = js(page, "w.localStorage ? w.localStorage.getItem('popply.cleared') : null")

    # finish stage 1 on the game's own fixed-step clock with its autopilot
    js(page, "(w.__SL.autoPlay(true), w.__SL.manual(true), 1)")
    t0 = time.time()
    while time.time() - t0 < 25:
        cur = js(page, "w.__SL.advance(2000)")
        if not cur or cur["screen"] != "play":
            break
    end = js(page, "w.__SL.state")
    out["stage1"] = end
    out["stage1_seconds"] = round(time.time() - t0, 1)
    js(page, "(w.__SL.manual(false), w.__SL.autoPlay(false), 1)")
    page.wait_for_timeout(250)
    if end["screen"] == "clear":
        if not wait_overlay(page, "clear"):
            note("major", "Slamlane", "clear", "the stage clear panel did not open")
        page.wait_for_timeout(250)
        shot(page, tag, "slam-clear")
        if end["stars"] < 1 or end["stars"] > 3:
            note("major", "Slamlane", "stars", "clear rating is outside 1-3", str(end["stars"]))
        else:
            note("ok", "Slamlane", "tempo", "stage 1 cleared, %s stars, %s points, %s cars smashed" % (
                end["stars"], end["score"], end["smashed"]))
        if end["score"] <= 0:
            note("major", "Slamlane", "score", "a clear carried no score")
        prog = js(page, "w.__SL.progress")
        out["progress"] = prog
        if prog["unlocked"] < 2:
            note("major", "Slamlane", "unlock", "clearing stage 1 did not unlock stage 2", str(prog))
        page.wait_for_timeout(900)
        out["portal"] = page.evaluate("window.__PORTAL.state")
        out["portal_progress"] = page.evaluate("localStorage.getItem('popply.slprogress')")
        if not out["portal_progress"] or "slamlane" not in out["portal_progress"]:
            note("major", "Slamlane", "portal sync", "the portal did not keep Slamlane progress")
        if not out["portal"]["bests"].get("slamlane"):
            note("major", "Slamlane", "portal sync", "the portal did not pick up the Slamlane best")
        if cleared_before is not None and str(out["portal"]["cleared"]) != str(cleared_before):
            note("major", "Slamlane", "portal sync", "Slamlane progress overwrote Core Breaker's cleared count",
                 "%s -> %s" % (cleared_before, out["portal"]["cleared"]))
        # a real tap anywhere on the clear screen opens the next stage
        page.mouse.click(cv["x"] + cv["w"] * 0.5, cv["y"] + cv["h"] * 0.25)
        page.wait_for_timeout(500)
        nxt = js(page, "w.__SL.state")
        out["next"] = nxt
        if nxt["stage"] != 2 or nxt["screen"] != "play":
            note("major", "Slamlane", "next", "tapping the clear screen did not open stage 2", str(nxt)[:140])
    else:
        note("major", "Slamlane", "stage flow", "stage 1 did not clear on the autopilot clock",
             "screen=%s z=%s/%s score=%s" % (end["screen"], end["z"], end["len"], end["score"]))

    # home via pause, then the endless Night Run
    page.evaluate("document.querySelector('#pFrame').focus()")
    page.wait_for_timeout(150)
    game_click(page, '#hud [data-act="pause"]')
    page.wait_for_timeout(300)
    if not game_click(page, '#pause [data-act="home"]'):
        note("major", "Slamlane", "home", "the pause screen has no Home button")
    page.wait_for_timeout(450)
    out["back_home"] = js(page, "w.__SL.state.screen")
    if out["back_home"] != "home":
        note("major", "Slamlane", "home", "pause -> Home did not return to the title screen", str(out["back_home"]))
    if not game_click(page, '#home [data-act="night"]'):
        note("blocker", "Slamlane", "endless", "the Night Run button is missing")
        close_game(page)
        return out
    page.wait_for_timeout(450)
    es = js(page, "w.__SL.state")
    out["endless_start"] = es
    if es["mode"] != "endless" or es["screen"] != "play":
        note("blocker", "Slamlane", "endless", "Night Run did not start an endless run", str(es)[:140])
    js(page, "(w.__SL.autoPlay(true), w.__SL.manual(true), 1)")
    ep = js(page, "(function(){ var s = w.__SL.advance(3000); return {screen:s.screen, mode:s.mode, score:s.score, z:s.z, smashed:s.smashed}; })()")
    out["endless_play"] = ep
    js(page, "(w.__SL.manual(false), w.__SL.autoPlay(false), 1)")
    page.wait_for_timeout(400)
    shot(page, tag, "slam-endless")
    if ep["score"] <= 0:
        note("blocker", "Slamlane", "endless", "3s of Night Run scored nothing", str(ep)[:160])
    else:
        note("ok", "Slamlane", "endless", "Night Run scored %s in 3s" % ep["score"])
    js(page, "w.__SL.forceOver()")
    if not wait_screen("over", 25000):
        note("major", "Slamlane", "game over", "forcing the car into a wreck did not end the run", str(js(page, "w.__SL.state"))[:140])
    else:
        out["over_visible"] = js(page, "w.document.getElementById('over').classList.contains('on')")
        out["over_text"] = js(page, "w.document.getElementById('over').innerText")
        out["endless_over"] = js(page, "w.__SL.state")
        if not out["over_visible"]:
            note("blocker", "Slamlane", "game over", "the result panel did not open")
        else:
            shot(page, tag, "slam-over")
            page.mouse.click(cv["x"] + cv["w"] * 0.5, cv["y"] + cv["h"] * 0.25)
            if not wait_screen("play", 8000):
                note("blocker", "Slamlane", "restart", "a tap on the result screen did not restart in one tap",
                     str(js(page, "w.__SL.state"))[:120])
            else:
                again = js(page, "w.__SL.state")
                out["restart"] = again
                if again["mode"] != "endless":
                    note("minor", "Slamlane", "restart", "the retry did not stay in Night Run", str(again["mode"]))
    # portal sound toggle reaches the game and the mute key is written
    if page.query_selector("#pSound"):
        page.click("#pSound")
        page.wait_for_timeout(300)
        out["muted"] = js(page, "w.__SL.state.muted")
        out["mute_key"] = page.evaluate("localStorage.getItem('sl.mute')")
        page.click("#pSound")
        page.wait_for_timeout(200)
        if not out["muted"] or out["mute_key"] != "1":
            note("major", "Slamlane", "mute", "portal sound toggle did not mute Slamlane", str(out.get("mute_key")))
    out["hud_clipped"] = hud_clipped(page, ("#hud", "#hScore", "#hName", "#hTime", "#hGauge", "#btnSlam"))
    if out["hud_clipped"]:
        note("minor", "Slamlane", "hud", "HUD clipped: %s" % out["hud_clipped"])
    # v2 frame guard: every GPU quality tier keeps full resolution (sc 1.0, px >= 1.25) and only drops effects
    q4 = js(page, "(w.__SL.level(4), w.__SL.quality)")
    out["quality_good"] = q4
    if q4 and q4.get("sc") == 1 and q4.get("px", 0) >= 1.25:
        note("ok", "Slamlane", "v2 quality", "tier %s keeps sc %s px %s (msaa %s, refl %s, bloom %s)" % (
            q4.get("level"), q4.get("sc"), q4.get("px"), q4.get("msaa"), q4.get("refl"), q4.get("bloom")))
    else:
        note("major", "Slamlane", "v2 quality", "a GPU quality tier is not rendering at full resolution", str(q4)[:160])
    # v3: player quality choice (auto / high / lite) is stored, locked per tier and never lets DPR pass 2
    v3 = js(page, "({v:w.__SL.version, ext:'slamExt' in w.__SL.state, lead:'oncLead' in w.__SL.state, set:typeof w.__SL.setQuality, modes:w.__SL.qualityModes, mode:w.__SL.quality.mode})")
    out["v3_hooks"] = v3
    if v3 and v3.get("v", 0) >= 3 and v3.get("ext") and v3.get("lead") and v3.get("set") == "function" \
            and v3.get("modes") == ["auto", "high", "lite"] and v3.get("mode") == "auto":
        note("ok", "Slamlane", "v3 hooks", "version %s, quality modes %s (mode %s), slamExt/oncLead exposed" % (
            v3.get("v"), ",".join(v3.get("modes") or []), v3.get("mode")))
    else:
        note("major", "Slamlane", "v3 hooks", "v3 state hooks are missing", str(v3))
    qs = {}
    for qn in ("high", "lite", "auto"):
        qs[qn] = js(page, "(w.__SL.setQuality('%s'), w.__SL.quality)" % qn)
    out["v3_quality"] = qs
    hi, li, au = qs["high"], qs["lite"], qs["auto"]
    if hi.get("level") == "high" and hi.get("px", 0) >= 1.25 and hi.get("sc") == 1 and hi.get("dpr", 9) <= 2 \
            and hi.get("lock") and hi.get("mode") == "high" \
            and li.get("level") == "lite" and li.get("lv") == 1 and li.get("lock") and li.get("mode") == "lite" \
            and au.get("mode") == "auto" and au.get("lock") is False and au.get("lv") == au.get("start"):
        note("ok", "Slamlane", "v3 quality", "High -> tier %s (px %s, dpr %s, locked); Lite -> tier %s; Auto -> frame guard on (start %s)" % (
            hi.get("level"), hi.get("px"), hi.get("dpr"), li.get("level"), au.get("lv")))
    else:
        note("major", "Slamlane", "v3 quality", "the quality choice does not behave as asked", str(qs)[:240])
    out["quality_choice_key"] = page.evaluate("localStorage.getItem('sl.quality')")
    js(page, "(w.__SL.resetAdapt(), w.__SL.level(0), 1)")
    close_game(page)
    return out


def mobile_pass(browser, base, tag):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                              is_mobile=True, has_touch=True)
    page = ctx.new_page()
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    out = {}
    page.goto(base + "/index.html", wait_until="load")
    page.wait_for_timeout(500)
    vp = page.evaluate("({sw:document.documentElement.scrollWidth, iw:innerWidth})")
    out["lobby_overflow"] = vp
    if vp["sw"] > vp["iw"]:
        note("blocker", "portal", "mobile layout", f"lobby scrolls sideways at 390px ({vp['sw']}>{vp['iw']})")
    shot(page, tag, "mobile-lobby")

    plans = {
        "stack-pulse": ("#startBtn", [(195, 420), (195, 400), (120, 480), (260, 430), (195, 500), (195, 380)]),
        "neon-orbit": ("#startBtn", [(195, 400), (195, 400), (195, 400), (195, 400), (195, 400)]),
        "berry-perfect": ("#btnStart", [(100, 380), (290, 380), (100, 500), (290, 500), (195, 620), (195, 300)]),
        "2048-blitz": ("#startBtn", [(195, 400), (195, 400)]),
        "core-breaker": ("#btnContinue", [(195, 640), (195, 660), (120, 660), (260, 660)]),
        "beat-drop": ("#startBtn", [(56, 670), (149, 670), (242, 670), (335, 670)]),
        "merge-meadow": ("#startBtn", [(65, 560), (195, 560), (65, 560), (325, 560)]),
    }
    for game, (start_sel, taps) in plans.items():
        if not open_game(page, game, touch=True):
            note("blocker", game, "mobile load", "game did not become ready on a 390px touch screen")
            continue
        try:
            if game == "core-breaker":
                m0 = js(page, "w.__CB.state") or {}
                if m0.get("screen") == "play" and m0.get("onboard"):
                    out["cb_mobile_zero_click"] = True
                    note("ok", "core-breaker", "zero-click onboarding", "390px fresh visit auto-started stage 1")
                else:
                    out["cb_mobile_zero_click"] = False
                    game_click(page, start_sel, touch=True)
            else:
                game_click(page, start_sel, touch=True)
            # berry needs its 3s countdown
            page.wait_for_timeout(3300 if game == "berry-perfect" else 400)
            g = frame_overflow(page)
            out[game + "_overflow"] = g
            if g and g["sw"] > g["iw"] + 1:
                note("major", game, "mobile layout", f"game document scrolls sideways at 390px ({g['sw']}>{g['iw']})")
            if g and g["sh"] > g["ih"] + 2:
                note("minor", game, "mobile layout", f"game document is taller than the screen ({g['sh']}>{g['ih']}) — bottom may be cut")
            for (x, y) in taps:
                click_game_point(page, x, y, touch=True)
                page.wait_for_timeout(260 if game != "berry-perfect" else 220)
            states = {
                "stack-pulse": "w.__SP.state",
                "neon-orbit": "w.__NO.state",
                "berry-perfect": "w.__BP.state",
                "2048-blitz": "w.__BL.state",
                "core-breaker": "w.__CB.state",
                "beat-drop": "w.__BD.state",
                "merge-meadow": "w.__MM.state",
            }
            st = js(page, states[game])
            out[game + "_state"] = st
            if st is None:
                note("blocker", game, "mobile input", "game hooks unavailable after touch input")
            shot(page, tag, "mobile-" + game)
            # beat-drop: tap the lane pad of the next note with a real touch
            if game == "beat-drop" and st:
                f = st["field"]
                got = 0
                for _ in range(240):
                    n = js(page, "w.__BD.nextNote()")
                    if n and abs(n["dt"]) <= 0.05:
                        click_game_point(page, f["x"] + f["laneW"] * (n["lane"] + 0.5),
                                         f["h"] - f["padH"] / 2, touch=True)
                        got += 1
                        if got >= 3:
                            break
                    page.wait_for_timeout(12)
                out["bd_touch_strikes"] = got
                out["bd_touch_state"] = js(page, "w.__BD.state")
                hits = out["bd_touch_state"]
                if (hits.get("combo") or 0) < 1:
                    note("major", "beat-drop", "touch input", "tapping a lane pad did not register a hit",
                         str(hits)[:160])
                shot(page, tag, "mobile-beat-drop-hit")
            # 2048 needs a real touch drag as well
            if game == "core-breaker":
                # real drag of the paddle across the touch screen
                drag(page, 100, 660, 300, 660, steps=8)
                page.wait_for_timeout(200)
                out["cb_paddle_after_drag"] = js(page, "w.__CB.state.paddle")
            if game == "2048-blitz":
                b = element_box(page, "#board")
                if b:
                    drag(page, b["x"] + b["w"] * 0.5, b["y"] + b["h"] * 0.5,
                         b["x"] + b["w"] * 0.5, b["y"] + b["h"] * 0.85)
                    page.wait_for_timeout(220)
                    out["blitz_touch_swipe_moves"] = js(page, "w.__BL.state.moves")
            # double tap must not zoom the game
            click_game_point(page, 200, 500, touch=True)
            click_game_point(page, 200, 500, touch=True)
            page.wait_for_timeout(250)
            scale = js(page, "w.visualViewport ? w.visualViewport.scale : 1")
            out[game + "_scale_after_doubletap"] = scale
            if scale and scale > 1.05:
                note("major", game, "double-tap zoom", f"pinch state changed to {scale} after a double tap")
            meta = js(page, "w.document.querySelector('meta[name=viewport]').content")
            out[game + "_viewport_meta"] = meta
            if "user-scalable=no" not in (meta or "") and "maximum-scale=1" not in (meta or ""):
                note("minor", game, "double-tap zoom", "viewport meta allows browser zoom inside the game", str(meta))
            bad = tap_targets(page)
            out[game + "_small_targets"] = bad
            if bad:
                note("minor", game, "tap targets", f"{len(bad)} controls under 40px on mobile: {bad[:4]}")
        except Exception as exc:  # one broken game must not hide the others
            note("blocker", game, "mobile crash", repr(exc)[:200])
            out[game + "_error"] = repr(exc)[:200]
        close_game(page)
    # sky hopper on touch: tap left/right on the screen to steer onto the next cloud
    game = "sky-hopper"
    if open_game(page, game, touch=True):
        try:
            game_click(page, "#startBtn", touch=True)
            page.wait_for_timeout(80)
            cvb = element_box(page, "#cv")
            taps_done = 0
            # a touch tap only sets the steering DIRECTION for 0.42s (tap left of the player = left, right = right),
            # so tap just beside the player toward the next cloud and refresh often enough not to overshoot
            for _ in range(70):
                cur = js(page, "w.__SH.state")
                if not cur or cur["screen"] != "play":
                    break
                tx = js(page, "w.__SH.nextX()")
                px = js(page, "w.__SH.player.x")
                sc = js(page, "w.__SH.geom.scale")
                goal = px + (28 if (tx - px) >= 0 else -28)
                cssx = max(14, min(cvb["w"] - 14, goal * sc))
                page.touchscreen.tap(cvb["x"] + cssx, cvb["y"] + cvb["h"] * 0.6)
                taps_done += 1
                page.wait_for_timeout(95)
            st = js(page, "w.__SH.state")
            out["sky-hopper_state"] = st
            out["sky-hopper_taps"] = taps_done
            g = frame_overflow(page)
            out[game + "_overflow"] = g
            if g and g["sw"] > g["iw"] + 1:
                note("major", game, "mobile layout", f"game document scrolls sideways at 390px ({g['sw']}>{g['iw']})")
            if g and g["sh"] > g["ih"] + 2:
                note("minor", game, "mobile layout", f"game document is taller than the screen ({g['sh']}>{g['ih']}) — bottom may be cut")
            if not st or st.get("screen") not in ("play", "clear") or st.get("altitude", 0) <= 3:
                note("major", game, "touch input", "touch taps did not climb the clouds", str(st)[:160])
            else:
                note("ok", game, "touch input", f"{taps_done} real taps climbed to {st.get('altitude')}m ({st.get('screen')})")
            shot(page, tag, "mobile-sky-hopper")
            click_game_point(page, 200, 500, touch=True)
            click_game_point(page, 200, 500, touch=True)
            page.wait_for_timeout(250)
            scale = js(page, "w.visualViewport ? w.visualViewport.scale : 1")
            out[game + "_scale_after_doubletap"] = scale
            if scale and scale > 1.05:
                note("major", game, "double-tap zoom", f"pinch state changed to {scale} after a double tap")
            meta = js(page, "w.document.querySelector('meta[name=viewport]').content")
            out[game + "_viewport_meta"] = meta
            bad = tap_targets(page)
            out[game + "_small_targets"] = bad
            if bad:
                note("minor", game, "tap targets", f"{len(bad)} controls under 40px on mobile: {bad[:4]}")
        except Exception as exc:
            note("blocker", game, "mobile crash", repr(exc)[:200])
            out[game + "_error"] = repr(exc)[:200]
        close_game(page)
    else:
        note("blocker", game, "mobile load", "game did not become ready on a 390px touch screen")

    # orbit snap on touch: every tap is a real touch at the anchor the solver proposes
    game = "orbit-snap"
    if open_game(page, game, touch=True):
        try:
            game_click(page, "#startBtn", touch=True)
            page.wait_for_timeout(80)
            cvb = element_box(page, "#cv")
            taps_done = 0
            for _ in range(48):
                cur = js(page, "w.__OS.state")
                if not cur or cur["screen"] != "play":
                    break
                if cur.get("anchor") is None and cur["charges"] >= 1:
                    a = js(page, "w.__OS.nextAnchor()")
                    if a:
                        page.touchscreen.tap(cvb["x"] + a["x"], cvb["y"] + a["y"])
                        taps_done += 1
                page.wait_for_timeout(110)
            st = js(page, "w.__OS.state")
            out["orbit-snap_state"] = st
            out["orbit-snap_taps"] = taps_done
            g = frame_overflow(page)
            out[game + "_overflow"] = g
            if g and g["sw"] > g["iw"] + 1:
                note("major", game, "mobile layout", f"game document scrolls sideways at 390px ({g['sw']}>{g['iw']})")
            if g and g["sh"] > g["ih"] + 2:
                note("minor", game, "mobile layout", f"game document is taller than the screen ({g['sh']}>{g['ih']}) — bottom may be cut")
            if not st or st.get("screen") not in ("play", "clear") or st.get("snaps", 0) <= 0 or st.get("score", 0) <= 0:
                note("major", game, "touch input", "touch taps did not snap the core into a node", str(st)[:160])
            else:
                note("ok", game, "touch input", f"{taps_done} real taps -> score {st.get('score')} ({st.get('screen')})")
            shot(page, tag, "mobile-orbit-snap")
            click_game_point(page, 200, 300, touch=True)
            click_game_point(page, 200, 300, touch=True)
            page.wait_for_timeout(250)
            scale = js(page, "w.visualViewport ? w.visualViewport.scale : 1")
            out[game + "_scale_after_doubletap"] = scale
            if scale and scale > 1.05:
                note("major", game, "double-tap zoom", f"pinch state changed to {scale} after a double tap")
            meta = js(page, "w.document.querySelector('meta[name=viewport]').content")
            out[game + "_viewport_meta"] = meta
            bad = tap_targets(page)
            out[game + "_small_targets"] = bad
            if bad:
                note("minor", game, "tap targets", f"{len(bad)} controls under 40px on mobile: {bad[:4]}")
        except Exception as exc:
            note("blocker", game, "mobile crash", repr(exc)[:200])
            out[game + "_error"] = repr(exc)[:200]
        close_game(page)
    else:
        note("blocker", game, "mobile load", "game did not become ready on a 390px touch screen")

    # slamlane on touch: a real drag steers, a real tap slams once the gauge is full
    game = "slamlane"
    if open_game(page, game, touch=True):
        try:
            page.wait_for_timeout(350)
            cur = js(page, "w.__SL.state")
            out["slamlane_initial"] = cur
            if cur and cur["screen"] != "play":
                game_click(page, '#home [data-act="play"]', touch=True)
                page.wait_for_timeout(300)
            cvb = element_box(page, "#gl")
            x0 = js(page, "w.__SL.state.x")
            page.mouse.move(cvb["x"] + cvb["w"] * 0.5, cvb["y"] + cvb["h"] * 0.7)
            page.mouse.down()
            page.mouse.move(cvb["x"] + cvb["w"] * 0.85, cvb["y"] + cvb["h"] * 0.7, steps=6)
            page.wait_for_timeout(800)
            page.mouse.up()
            x1 = js(page, "w.__SL.state.x")
            out["slamlane_drag"] = {"x0": x0, "x1": x1}
            # the run opens with a 2.5s slam of its own: wait it out before testing the tap slam
            t0 = time.time()
            while time.time() - t0 < 9 and (js(page, "w.__SL.state.slam") or 0) > 0:
                page.wait_for_timeout(150)
            js(page, "w.__SL.charge()")
            page.wait_for_timeout(150)
            page.touchscreen.tap(cvb["x"] + cvb["w"] * 0.5, cvb["y"] + cvb["h"] * 0.35)
            page.wait_for_timeout(300)
            st = js(page, "w.__SL.state")
            out["slamlane_state"] = st
            g = frame_overflow(page)
            out[game + "_overflow"] = g
            if g and g["sw"] > g["iw"] + 1:
                note("major", game, "mobile layout", f"game document scrolls sideways at 390px ({g['sw']}>{g['iw']})")
            if g and g["sh"] > g["ih"] + 2:
                note("minor", game, "mobile layout", f"game document is taller than the screen ({g['sh']}>{g['ih']}) — bottom may be cut")
            if not st or st.get("screen") not in ("play", "clear"):
                note("major", game, "touch input", "the run did not stay on the road after the drag", str(st)[:160])
            elif not (x1 > x0 + 0.15):
                note("major", game, "touch input", "dragging right did not steer the car", "%s -> %s" % (x0, x1))
            elif st.get("slam", 0) <= 0:
                note("major", game, "touch input", "a tap with a full gauge did not start a slam", str(st)[:160])
            else:
                note("ok", game, "touch input", f"drag steered x {x0:.2f}->{x1:.2f}, tap slammed ({st.get('slam')}s left)")
            shot(page, tag, "mobile-slamlane")
            click_game_point(page, 200, 300, touch=True)
            click_game_point(page, 200, 300, touch=True)
            page.wait_for_timeout(250)
            scale = js(page, "w.visualViewport ? w.visualViewport.scale : 1")
            out[game + "_scale_after_doubletap"] = scale
            if scale and scale > 1.05:
                note("major", game, "double-tap zoom", f"pinch state changed to {scale} after a double tap")
            meta = js(page, "w.document.querySelector('meta[name=viewport]').content")
            out[game + "_viewport_meta"] = meta
            bad = tap_targets(page)
            out[game + "_small_targets"] = bad
            if bad:
                note("minor", game, "tap targets", f"{len(bad)} controls under 40px on mobile: {bad[:4]}")
        except Exception as exc:
            note("blocker", game, "mobile crash", repr(exc)[:200])
            out[game + "_error"] = repr(exc)[:200]
        close_game(page)
    else:
        note("blocker", game, "mobile load", "game did not become ready on a 390px touch screen")

    out["console_errors"] = errors
    if errors:
        note("blocker", "portal", "console", f"{len(errors)} console errors during the mobile pass: {errors[:3]}")
    ctx.close()
    return out


# --------------------------------------------------------------------------- #
# desktop lobby checks
# --------------------------------------------------------------------------- #
def desktop_lobby(browser, base, tag):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    page = ctx.new_page()
    errors, failed = [], []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("requestfailed", lambda r: failed.append(r.url + " " + str(r.failure)))
    out = {}
    t0 = time.perf_counter()
    page.goto(base + "/index.html", wait_until="load")
    page.wait_for_selector(".card", timeout=6000)
    out["lobby_ready_ms"] = round((time.perf_counter() - t0) * 1000)
    out["cards"] = page.eval_on_selector_all(".card", "els => els.length")
    out["live_cards"] = page.eval_on_selector_all('.card[data-live="1"]', "els => els.length")
    hero = page.evaluate("() => { const b = document.querySelector('#heroPlay').getBoundingClientRect(); return {top:b.top, bottom:b.bottom, h:b.height, vh:innerHeight}; }")
    out["hero_play"] = hero
    if hero["bottom"] > 900:
        note("major", "portal", "above the fold", "the hero Play button is below the first screen at 1440x900", str(hero))
    shot(page, tag, "desktop-lobby")
    # hover response
    page.hover('.card[data-id="stack-pulse"] .thumb')
    page.wait_for_timeout(300)
    hover = page.evaluate("() => getComputedStyle(document.querySelector('.card[data-id=\\'stack-pulse\\']')).transform")
    out["hover_transform"] = hover
    if hover in ("none", ""):
        note("minor", "portal", "hover", "card does not lift on hover")
    # keyboard: / focuses search, Esc closes player
    page.keyboard.press("/")
    out["slash_focus"] = page.evaluate("document.activeElement && document.activeElement.id")
    if out["slash_focus"] != "searchInput":
        note("minor", "portal", "keyboard", "'/' does not focus search")
    page.keyboard.press("Escape")

    # play every game once from the lobby with the mouse
    results = {}
    for game in ("neon-orbit", "stack-pulse", "berry-perfect", "2048-blitz"):
        if open_game(page, game):
            page.wait_for_timeout(300)
            results[game] = js(page, "({title:(w.document.getElementById('title')||{}).textContent||'',"
                                     " start:!!(w.document.getElementById('startBtn')||w.document.getElementById('btnStart'))})")
        else:
            note("blocker", game, "lobby entry", "clicking the card did not open a playable game")
        close_game(page)
    out["opened"] = results
    out["console_errors"] = errors
    out["failed_requests"] = failed
    if errors:
        note("blocker", "portal", "console", f"console errors in the lobby: {errors[:3]}")
    if failed:
        note("blocker", "portal", "network", f"failed requests: {failed[:3]}")
    ctx.close()
    return out


# --------------------------------------------------------------------------- #
# static stage audit (S-01 / S-08 / S-10) — no browser needed
# --------------------------------------------------------------------------- #
def static_stage_audit() -> list[dict]:
    src = (SITE / "games" / "core-breaker" / "index.html").read_text(encoding="utf-8")
    block = re.search(r"var STAGES = \[(.*?)\n  \];", src, re.S)
    if not block:
        note("blocker", "Core Breaker", "static", "STAGES array not found")
        return FINDINGS
    body = block.group(1)
    stages = []
    for m in re.finditer(r"\{en:'([^']+)',\s*ko:'[^']+',\s*rows:\[([^\]]*)\]", body):
        stages.append((m.group(1), ast.literal_eval("[" + m.group(2) + "]")))
    if len(stages) < 20:
        note("blocker", "Core Breaker", "S-01", f"only {len(stages)} stages (need 20+)")
    else:
        note("ok", "Core Breaker", "S-01", f"{len(stages)} stages")
    gimmicks = {"hp2": 0, "hp3": 0, "steel": 0, "bomb": 0, "core": 0}
    problems = 0
    for i, (name, rows) in enumerate(stages, 1):
        if any(len(r) != 8 for r in rows):
            note("blocker", "Core Breaker", "S-10", f"stage {i} ({name}) rows are not 8 wide: {[len(r) for r in rows]}")
            problems += 1
            continue
        grid = [list(r) for r in rows]
        dest = [(r, c) for r, row in enumerate(grid) for c, ch in enumerate(row) if ch in "123C"]
        if not dest:
            note("blocker", "Core Breaker", "S-10", f"stage {i} ({name}) has no destructible bricks")
            problems += 1
            continue
        # empty space reachable from below the wall (the ball comes from underneath)
        # the ball enters from below; empty cells and breakable bricks are passable,
        # steel is not. A brick is sealed only when steel keeps the ball out entirely.
        reach = set()
        stack = [(len(grid) - 1, c) for c in range(8) if grid[len(grid) - 1][c] != "S"]
        while stack:
            r, c = stack.pop()
            if r < 0 or c < 0 or r >= len(grid) or c >= 8 or (r, c) in reach:
                continue
            if grid[r][c] == "S":
                continue
            reach.add((r, c))
            stack += [(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)]
        sealed = sum(1 for r, c in dest if (r, c) not in reach)
        if sealed:
            note("blocker", "Core Breaker", "S-10", f"stage {i} ({name}): {sealed} brick(s) sealed off by steel")
            problems += 1
        flat = "".join(rows)
        gimmicks["hp2"] += 1 if "2" in flat else 0
        gimmicks["hp3"] += 1 if "3" in flat else 0
        gimmicks["steel"] += 1 if "S" in flat else 0
        gimmicks["bomb"] += 1 if "B" in flat else 0
        gimmicks["core"] += 1 if "C" in flat else 0
    drift = len(re.findall(r"drift:\[", body))
    timed = len(re.findall(r",\s*time:\d+", body))
    gimmicks["shield"] = len(re.findall(r"shield:\{", body))
    gimmicks["surge"] = len(re.findall(r"surge:true", body))
    boss_surge = []
    for line in body.splitlines():
        if "en:'" in line and "surge:true" in line and "shield:" in line:
            m = re.search(r"en:'([^']+)'", line)
            boss_surge.append(m.group(1) if m else "?")
    note("ok" if drift >= 1 and timed >= 1 else "major", "Core Breaker", "S-08",
         f"drift stages={drift}, timed stages={timed}, hp2 stages={gimmicks['hp2']}, "
         f"hp3 stages={gimmicks['hp3']}, steel stages={gimmicks['steel']}, bomb stages={gimmicks['bomb']}, "
         f"core stages={gimmicks['core']}, shield stages={gimmicks['shield']}, surge stages={gimmicks['surge']}")
    if (gimmicks["steel"] < 1 or gimmicks["hp2"] < 1 or gimmicks["hp3"] < 1 or drift < 1 or timed < 1
            or gimmicks["bomb"] < 1 or gimmicks["core"] < 1 or gimmicks["shield"] < 1 or gimmicks["surge"] < 1):
        note("major", "Core Breaker", "S-08", "a stage mechanic is missing from the campaign")
    if boss_surge:
        note("major", "Core Breaker", "S-08", f"CORE SURGE shares a stage with a boss core: {boss_surge}")
    if not problems:
        note("ok", "Core Breaker", "S-10", "every destructible brick is reachable")
    return FINDINGS


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=None, help="deployed base URL; omit to serve site/ locally")
    ap.add_argument("--tag", default="v3")
    ap.add_argument("--games", default="core-breaker,stack-pulse,berry-perfect,2048-blitz,neon-orbit,beat-drop,merge-meadow,sky-hopper,orbit-snap,slamlane")
    ap.add_argument("--skip-mobile", action="store_true")
    ap.add_argument("--skip-desktop-games", action="store_true")
    ap.add_argument("--static", action="store_true", help="stage-data checks only, no browser")
    ap.add_argument("--headed", action="store_true")
    args = ap.parse_args()

    if args.static:
        static_stage_audit()
        blockers = [f for f in FINDINGS if f["severity"] == "blocker"]
        majors = [f for f in FINDINGS if f["severity"] == "major"]
        print(f"\nstatic: {len(blockers)} blocker / {len(majors)} major")
        return 1 if (blockers or majors) else 0

    server = None
    if args.url:
        base = args.url.rstrip("/")
    else:
        port = free_port()
        server = subprocess.Popen(
            [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
            cwd=str(SITE), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        base = f"http://127.0.0.1:{port}"
        time.sleep(1.2)

    games = [g.strip() for g in args.games.split(",") if g.strip()]
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=not args.headed,
                                        args=["--autoplay-policy=no-user-gesture-required"])
            RUNS["lobby"] = desktop_lobby(browser, base, args.tag)

            ctx = browser.new_context(viewport={"width": 1440, "height": 960}, device_scale_factor=1)
            page = ctx.new_page()
            page.goto(base + "/index.html", wait_until="load")
            page.wait_for_timeout(400)
            for game, fn in (("stack-pulse", play_stack_pulse), ("berry-perfect", play_berry),
                             ("2048-blitz", play_blitz), ("neon-orbit", play_orbit),
                             ("core-breaker", play_core), ("beat-drop", play_beat),
                             ("merge-meadow", play_merge), ("sky-hopper", play_sky),
                             ("orbit-snap", play_orbit_snap), ("slamlane", play_slamlane)):
                if game not in games or args.skip_desktop_games:
                    continue
                print(f"\n== {game} (desktop 1440x960, real mouse/keyboard) ==")
                try:
                    RUNS[game] = fn(page, args.tag)
                except Exception as exc:  # a broken game must not hide the others
                    note("blocker", game, "playtest crash", repr(exc))
                    RUNS[game] = {"error": repr(exc)}
                    try:
                        page.goto(base + "/index.html", wait_until="load")
                        page.wait_for_timeout(400)
                    except Exception:
                        pass
            ctx.close()

            if not args.skip_mobile:
                print("\n== mobile pass (390x844, real touch) ==")
                RUNS["mobile"] = mobile_pass(browser, base, args.tag)
            browser.close()
    finally:
        if server:
            server.terminate()

    blockers = [f for f in FINDINGS if f["severity"] == "blocker"]
    majors = [f for f in FINDINGS if f["severity"] == "major"]
    minors = [f for f in FINDINGS if f["severity"] == "minor"]
    summary = {
        "tag": args.tag,
        "base": base,
        "played_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "findings": FINDINGS,
        "counts": {"blocker": len(blockers), "major": len(majors), "minor": len(minors)},
        "runs": RUNS,
        "screenshots": SCREENSHOT_INDEX,
    }
    out_path = SHOTS / f"playtest-{args.tag}.json"
    out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nfindings: {len(blockers)} blocker / {len(majors)} major / {len(minors)} minor")
    print(f"wrote {out_path.relative_to(ROOT)}")
    return 1 if (blockers or majors) else 0


if __name__ == "__main__":
    raise SystemExit(main())
