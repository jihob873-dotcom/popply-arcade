#!/usr/bin/env python3
"""Headless verification for the Popply portal.

Serves site/ over localhost, then walks the lobby and all three live games on
desktop (1280x800) and mobile (390x844), plus the single-file build used by the
Pickle mini-app. Collects console errors, page errors, failed requests, checks
layout overflow, and writes screenshots to shots/.

    python3 tools/verify.py                        # local portal + single file
    python3 tools/verify.py --live https://...     # also check the deployed site

Exit code is 0 when nothing was reported, 1 otherwise.
"""
import json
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

# this container ships the X client libraries and a fontconfig file beside the tools
_LIBS = ROOT / "tools" / "libs"
if _LIBS.is_dir():
    os.environ["LD_LIBRARY_PATH"] = str(_LIBS) + (
        ":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else ""
    )
_FONTS = ROOT / "tools" / "fonts.conf"
if _FONTS.is_file():
    os.environ.setdefault("FONTCONFIG_FILE", str(_FONTS))

from playwright.sync_api import sync_playwright  # noqa: E402

LIVE = None
for i, arg in enumerate(sys.argv):
    if arg == "--live" and i + 1 < len(sys.argv):
        LIVE = sys.argv[i + 1].rstrip("/")

report = {"runs": {}, "checks": {}, "problems": []}


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class Recorder:
    def __init__(self, page):
        self.console = []
        self.errors = []
        self.failed = []
        page.on("console", lambda m: self.console.append((m.type, m.text)))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("requestfailed", lambda r: self.failed.append(r.url + " :: " + str(r.failure)))

    def summary(self):
        return {
            "console_errors": [x for x in self.console if x[0] == "error"],
            "page_errors": self.errors,
            "failed_requests": self.failed,
        }


def overflow(page):
    return page.evaluate(
        "() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth,"
        " bh: document.body.scrollHeight})"
    )


FRAME = "() => document.querySelector('#pFrame').contentWindow"


def frame_eval(page, expr):
    return page.evaluate("() => { const w = document.querySelector('#pFrame').contentWindow; return " + expr + "; }")


def play_blitz(page, moves=10):
    """Drive 2048 Blitz through its debug hook and return its state."""
    seq = ["left", "up", "right", "down"]
    for i in range(moves):
        frame_eval(page, "w.__BL.move('%s')" % seq[i % 4])
        page.wait_for_timeout(150)
    page.wait_for_timeout(250)
    return frame_eval(page, "w.__BL.state")


def open_card(page, game, touch=False):
    page.wait_for_selector('.card[data-id="%s"]' % game)
    if touch:
        page.tap('.card[data-id="%s"] .thumb' % game)
    else:
        page.click('.card[data-id="%s"] .thumb' % game)
    page.wait_for_selector(".player.on")
    page.wait_for_timeout(900)


def run_desktop(browser, base, tag="desktop", prefix="desktop"):
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
    page = ctx.new_page()
    rec = Recorder(page)
    out = {}

    page.goto(base + "/index.html", wait_until="load")
    page.wait_for_timeout(400)
    out["title"] = page.title()
    out["portal_state"] = page.evaluate("window.__PORTAL.state")
    out["overflow"] = overflow(page)
    out["cards"] = page.eval_on_selector_all(".card", "els => els.length")
    out["live_cards"] = page.eval_on_selector_all('.card[data-live="1"]', "els => els.length")
    out["hero_title"] = page.inner_text(".hero h1")
    out["hero_probe"] = page.evaluate("""() => {
        const b = document.getElementById('heroPlay'), a = document.querySelector('#heroArt .artplay');
        const q = s => (document.querySelector(s) || {}).textContent || '';
        return { play: b && b.getAttribute('data-play'), label: ((b && b.innerText) || '').trim(),
                 art: a && a.getAttribute('data-play'), sub: q('#heroSub'), tag: q('#heroArt .tagline'),
                 facts: q('.hero-facts'), progress: q('.hero-progress'),
                 art_svg: !!document.querySelector('#heroArt > svg'),
                 cards_first: (document.querySelector('.card') || {}).dataset ? document.querySelector('.card').dataset.id : null };
    }""")
    page.screenshot(path=str(SHOTS / (prefix + "-01-lobby-en.png")))

    # genre filters
    page.click('[data-filter="puzzle"]')
    page.wait_for_timeout(200)
    out["filter_puzzle_cards"] = page.eval_on_selector_all(".card", "els => els.length")
    out["filter_puzzle_live"] = page.eval_on_selector_all('.card[data-live="1"]', "els => els.length")
    page.screenshot(path=str(SHOTS / (prefix + "-02-filter-puzzle.png")))
    page.click('[data-filter="arcade"]')
    page.wait_for_timeout(150)
    out["filter_arcade_cards"] = page.eval_on_selector_all(".card", "els => els.length")
    page.click('[data-filter="all"]')
    page.wait_for_timeout(150)

    # search (english + korean)
    page.fill("#searchInput", "blitz")
    page.wait_for_timeout(200)
    out["search_blitz_cards"] = page.eval_on_selector_all(".card", "els => els.length")
    page.fill("#searchInput", "\ud0c0\uc774\ubc0d")
    page.wait_for_timeout(200)
    out["search_ko_berry_cards"] = page.eval_on_selector_all(".card", "els => els.length")
    page.fill("#searchInput", "\ube14\ub9ac\uce20")
    page.wait_for_timeout(200)
    out["search_ko_blitz_cards"] = page.eval_on_selector_all(".card", "els => els.length")
    page.fill("#searchInput", "")
    page.wait_for_timeout(150)

    # ---- game 1: stack pulse ----
    open_card(page, "stack-pulse")
    out["sp_loaded"] = page.frame_locator("#pFrame").locator("#title").inner_text()
    out["sp_best_before"] = page.evaluate("window.__PORTAL.state.bests['stack-pulse']")
    page.screenshot(path=str(SHOTS / (prefix + "-03-stack-start.png")))
    page.frame_locator("#pFrame").locator("#startBtn").click()
    page.wait_for_timeout(400)
    for _ in range(12):
        frame_eval(page, "w.__SP.perfectTap()")
        page.wait_for_timeout(140)
    out["sp_play_state"] = frame_eval(page, "w.__SP.state")
    page.screenshot(path=str(SHOTS / (prefix + "-04-stack-play.png")))
    frame_eval(page, "w.__SP.forceOver()")
    page.wait_for_timeout(900)
    out["sp_over_visible"] = frame_eval(page, "w.document.getElementById('overScreen').classList.contains('on')")
    page.screenshot(path=str(SHOTS / (prefix + "-05-stack-over.png")))
    out["sp_best_after"] = frame_eval(page, "w.__SP.state.best")
    page.click("#pBack")
    page.wait_for_timeout(400)
    out["sp_best_chip"] = page.inner_text('.card[data-id="stack-pulse"] .bestchip')

    # ---- game 2: berry perfect ----
    open_card(page, "berry-perfect")
    out["bp_loaded"] = frame_eval(page, "w.__BP ? 'hooks' : 'no-hooks'")
    page.screenshot(path=str(SHOTS / (prefix + "-06-berry-start.png")))
    frame_eval(page, "w.__BP.start()")
    page.wait_for_timeout(250)
    frame_eval(page, "w.__BP.skipCountdown()")
    page.wait_for_timeout(350)
    for _ in range(6):
        frame_eval(page, "w.__BP.tapPerfect(0)")
        page.wait_for_timeout(220)
    out["bp_play_state"] = frame_eval(page,
        "(function(){const s=w.__BP.state;return {score:s.score,perfects:s.perfects,best:s.best,screen:s.screen};})()")
    page.screenshot(path=str(SHOTS / (prefix + "-07-berry-play.png")))
    page.click("#pBack")
    page.wait_for_timeout(300)

    # ---- game 3: 2048 blitz (puzzle) ----
    open_card(page, "2048-blitz")
    out["bl_loaded"] = frame_eval(page, "w.__BL ? (w.document.getElementById('title').textContent) : 'no-hooks'")
    out["bl_genre_chip"] = page.inner_text("#pGenre")
    page.screenshot(path=str(SHOTS / (prefix + "-10-blitz-start.png")))
    frame_eval(page, "w.__BL.start()")
    page.wait_for_timeout(300)
    out["bl_state_start"] = frame_eval(page, "w.__BL.state")
    out["bl_play_state"] = play_blitz(page, 12)
    out["bl_board"] = frame_eval(page, "w.__BL.board")
    page.screenshot(path=str(SHOTS / (prefix + "-11-blitz-play.png")))
    frame_eval(page, "w.__BL.setTime(0.5)")
    page.wait_for_timeout(1400)
    out["bl_over_state"] = frame_eval(page, "w.__BL.state")
    out["bl_over_visible"] = frame_eval(page, "w.document.getElementById('overScreen').classList.contains('on')")
    out["bl_over_text"] = frame_eval(page, "w.document.getElementById('overScreen').innerText")
    page.screenshot(path=str(SHOTS / (prefix + "-12-blitz-over.png")))
    page.click("#pBack")
    page.wait_for_timeout(500)
    out["bl_best_chip"] = page.inner_text('.card[data-id="2048-blitz"] .bestchip')
    out["bl_portal_best"] = page.evaluate("window.__PORTAL.state.bests['2048-blitz']")

    # ---- game 4: core-breaker (stage campaign) ----
    open_card(page, "core-breaker")
    out["cb_hook"] = frame_eval(page, "w.__CB ? w.__CB.state.stage : null")
    page.screenshot(path=str(SHOTS / (prefix + "-13-core-start.png")))
    frame_eval(page, "w.__CB.start(1)")
    page.wait_for_timeout(300)
    frame_eval(page, "w.__CB.launch()")
    page.wait_for_timeout(700)
    out["cb_play_state"] = frame_eval(page, "w.__CB.state")
    page.screenshot(path=str(SHOTS / (prefix + "-14-core-play.png")))
    frame_eval(page, "w.__CB.forceClear()")
    page.wait_for_timeout(1400)
    out["cb_clear_screen"] = frame_eval(page, "w.document.getElementById('scrClear').classList.contains('on')")
    out["cb_clear_text"] = frame_eval(page, "w.document.getElementById('scrClear').innerText")
    out["cb_progress"] = frame_eval(page, "w.__CB.progress")
    out["cb_stars_copy"] = page.evaluate("localStorage.getItem('popply.stars')")
    page.screenshot(path=str(SHOTS / (prefix + "-15-core-clear.png")))
    page.click("#pBack")
    page.wait_for_timeout(400)
    out["cb_best_chip"] = page.inner_text('.card[data-id="core-breaker"] .bestchip') if page.query_selector('.card[data-id="core-breaker"] .bestchip') else None

    # ---- game 5: beat-drop (rhythm arcade) ----
    open_card(page, "beat-drop")
    out["bd_hook"] = frame_eval(page, "!!w.__BD")
    page.screenshot(path=str(SHOTS / (prefix + "-16-beat-start.png")))
    frame_eval(page, "w.__BD.start(1)")
    page.wait_for_timeout(250)
    hits = 0
    for _ in range(500):
        n = frame_eval(page, "w.__BD.nextNote()")
        if not n:
            break
        if n["dt"] <= 0.03:
            frame_eval(page, "w.__BD.press(%d)" % n["lane"])
            hits += 1
            if hits >= 8:
                break
        page.wait_for_timeout(15)
    out["bd_play_state"] = frame_eval(page, "w.__BD.state")
    page.screenshot(path=str(SHOTS / (prefix + "-17-beat-play.png")))
    frame_eval(page, "w.__BD.forceClear()")
    page.wait_for_timeout(1200)
    out["bd_clear_screen"] = frame_eval(page, "w.document.getElementById('scrClear').classList.contains('on')")
    out["bd_clear_text"] = frame_eval(page, "w.document.getElementById('scrClear').innerText")
    out["bd_progress"] = frame_eval(page, "w.__BD.progress")
    page.screenshot(path=str(SHOTS / (prefix + "-18-beat-clear.png")))
    page.click("#pBack")
    page.wait_for_timeout(400)
    out["bd_best_chip"] = page.inner_text('.card[data-id="beat-drop"] .bestchip') if page.query_selector('.card[data-id="beat-drop"] .bestchip') else None

    # ---- game 6: merge-meadow (stage merge puzzle) ----
    open_card(page, "merge-meadow")
    out["mm_hook"] = frame_eval(page, "!!w.__MM")
    out["mm_title"] = frame_eval(page, "(w.document.getElementById('title')||{}).textContent||''")
    page.screenshot(path=str(SHOTS / (prefix + "-19-merge-start.png")))
    frame_eval(page, "w.__MM.start(2)")
    page.wait_for_timeout(300)
    out["mm_state_start"] = frame_eval(page, "w.__MM.state")
    drops = 0
    for col in (2, 1, 3, 2, 4, 3, 1, 4, 0, 5, 2, 0):
        frame_eval(page, "w.__MM.drop(%d)" % col)
        page.wait_for_timeout(420)
        drops += 1
    out["mm_play_state"] = frame_eval(page, "w.__MM.state")
    page.screenshot(path=str(SHOTS / (prefix + "-20-merge-play.png")))
    frame_eval(page, "w.__MM.forceClear()")
    page.wait_for_timeout(900)
    out["mm_clear_visible"] = frame_eval(page, "w.document.getElementById('scrClear').classList.contains('on')")
    out["mm_clear_text"] = frame_eval(page, "w.document.getElementById('scrClear').innerText")
    out["mm_progress"] = frame_eval(page, "w.__MM.progress")
    page.screenshot(path=str(SHOTS / (prefix + "-21-merge-clear.png")))
    page.click("#pBack")
    page.wait_for_timeout(400)
    out["mm_best_chip"] = page.inner_text('.card[data-id="merge-meadow"] .bestchip') if page.query_selector('.card[data-id="merge-meadow"] .bestchip') else None
    out["mm_portal_best"] = page.evaluate("window.__PORTAL.state.bests['merge-meadow']")

    # ---- game 8: sky-hopper (12-stage cloud jumper) ----
    open_card(page, "sky-hopper")
    out["sh_hook"] = frame_eval(page, "!!w.__SH")
    out["sh_title"] = frame_eval(page, "(w.document.getElementById('title')||{}).textContent||''")
    out["sh_tiles"] = frame_eval(page, "w.document.querySelectorAll('#stageGrid [data-stage]').length")
    page.screenshot(path=str(SHOTS / (prefix + "-22-sky-home.png")))
    frame_eval(page, "w.__SH.start(1)")
    page.wait_for_timeout(350)
    out["sh_state_start"] = frame_eval(page, "({screen:w.__SH.state.screen, mode:w.__SH.state.mode, stage:w.__SH.state.stage, target:w.__SH.state.target, hint:w.__SH.state.hintT})")
    frame_eval(page, "w.__SH.autoPlay(35)")
    page.wait_for_timeout(2600)
    out["sh_play_state"] = frame_eval(page, "({screen:w.__SH.state.screen, stage:w.__SH.state.stage, score:w.__SH.state.score, altitude:w.__SH.state.altitude, collected:w.__SH.state.collected})")
    page.screenshot(path=str(SHOTS / (prefix + "-23-sky-play.png")))
    frame_eval(page, "w.__SH.stopAuto()")
    frame_eval(page, "w.__SH.forceClear()")
    page.wait_for_timeout(900)
    out["sh_clear_visible"] = frame_eval(page, "w.document.getElementById('scrClear').classList.contains('on')")
    out["sh_clear_text"] = frame_eval(page, "w.document.getElementById('scrClear').innerText")
    out["sh_progress"] = frame_eval(page, "w.__SH.progress")
    page.screenshot(path=str(SHOTS / (prefix + "-24-sky-clear.png")))
    frame_eval(page, "w.__SH.startEndless()")
    page.wait_for_timeout(300)
    out["sh_endless_start"] = frame_eval(page, "({screen:w.__SH.state.screen, mode:w.__SH.state.mode})")
    frame_eval(page, "w.__SH.autoPlay(35)")
    page.wait_for_timeout(2600)
    out["sh_endless_play"] = frame_eval(page, "({screen:w.__SH.state.screen, mode:w.__SH.state.mode, score:w.__SH.state.score, altitude:w.__SH.state.altitude})")
    page.screenshot(path=str(SHOTS / (prefix + "-25-sky-endless.png")))
    frame_eval(page, "w.__SH.stopAuto()")
    frame_eval(page, "w.__SH.forceOver()")
    page.wait_for_timeout(900)
    out["sh_over_visible"] = frame_eval(page, "w.document.getElementById('scrOver').classList.contains('on')")
    out["sh_over_text"] = frame_eval(page, "w.document.getElementById('scrOver').innerText")
    page.screenshot(path=str(SHOTS / (prefix + "-26-sky-over.png")))
    page.click("#pBack")
    page.wait_for_timeout(500)
    out["sh_best_chip"] = page.inner_text('.card[data-id="sky-hopper"] .bestchip') if page.query_selector('.card[data-id="sky-hopper"] .bestchip') else None
    out["sh_portal_best"] = page.evaluate("window.__PORTAL.state.bests['sky-hopper']")
    out["sh_portal_progress"] = page.evaluate("localStorage.getItem('popply.shprogress')")

    # ---- game 9: orbit-snap (gravity-snap arcade) ----
    open_card(page, "orbit-snap")
    out["os_hook"] = frame_eval(page, "!!w.__OS")
    out["os_title"] = frame_eval(page, "(w.document.getElementById('title')||{}).textContent||''")
    out["os_tiles"] = frame_eval(page, "w.document.querySelectorAll('#stageGrid [data-stage]').length")
    page.screenshot(path=str(SHOTS / (prefix + "-27-orbit-home.png")))
    frame_eval(page, "w.__OS.start(1)")
    page.wait_for_timeout(300)
    out["os_state_start"] = frame_eval(page, "({screen:w.__OS.state.screen, mode:w.__OS.state.mode, stage:w.__OS.state.stage, timeLeft:w.__OS.state.timeLeft, nodes:w.__OS.state.nodesLeft})")
    frame_eval(page, "w.__OS.autoPlay(80)")
    page.wait_for_timeout(2300)
    out["os_play_state"] = frame_eval(page, "({screen:w.__OS.state.screen, stage:w.__OS.state.stage, score:w.__OS.state.score, snaps:w.__OS.state.snaps, hits:w.__OS.state.hits, maxCombo:w.__OS.state.maxCombo, timeLeft:w.__OS.state.timeLeft})")
    frame_eval(page, "w.__OS.stopAuto()")
    page.screenshot(path=str(SHOTS / (prefix + "-28-orbit-play.png")))
    frame_eval(page, "w.__OS.forceClear()")
    page.wait_for_timeout(900)
    out["os_clear_visible"] = frame_eval(page, "w.document.getElementById('scrClear').classList.contains('on')")
    out["os_clear_text"] = frame_eval(page, "w.document.getElementById('scrClear').innerText")
    out["os_progress"] = frame_eval(page, "w.__OS.progress")
    page.screenshot(path=str(SHOTS / (prefix + "-29-orbit-clear.png")))
    frame_eval(page, "w.__OS.startEndless()")
    page.wait_for_timeout(300)
    out["os_endless_start"] = frame_eval(page, "({screen:w.__OS.state.screen, mode:w.__OS.state.mode})")
    frame_eval(page, "w.__OS.autoPlay(80)")
    page.wait_for_timeout(1300)
    out["os_endless_play"] = frame_eval(page, "({screen:w.__OS.state.screen, mode:w.__OS.state.mode, score:w.__OS.state.score, wave:w.__OS.state.wave})")
    page.screenshot(path=str(SHOTS / (prefix + "-30-orbit-endless.png")))
    frame_eval(page, "w.__OS.stopAuto()")
    frame_eval(page, "w.__OS.forceOver()")
    page.wait_for_timeout(900)
    out["os_over_visible"] = frame_eval(page, "w.document.getElementById('scrOver').classList.contains('on')")
    out["os_over_text"] = frame_eval(page, "w.document.getElementById('scrOver').innerText")
    page.screenshot(path=str(SHOTS / (prefix + "-31-orbit-over.png")))
    page.click("#pBack")
    page.wait_for_timeout(500)
    out["os_best_chip"] = page.inner_text('.card[data-id="orbit-snap"] .bestchip') if page.query_selector('.card[data-id="orbit-snap"] .bestchip') else None
    out["os_portal_best"] = page.evaluate("window.__PORTAL.state.bests['orbit-snap']")
    out["os_portal_progress"] = page.evaluate("localStorage.getItem('popply.osprogress')")

    # ---- game 10: slamlane (3D night-drive arcade) ----
    open_card(page, "slamlane")
    out["sl_hook"] = frame_eval(page, "!!w.__SL")
    out["sl_stage_data"] = frame_eval(page, "w.__SL.stages.length")
    # a fresh visit auto-starts stage 1 (zero-click onboarding); Home holds the 12-stage grid
    frame_eval(page, "w.__SL.home()")
    page.wait_for_timeout(350)
    out["sl_home_screen"] = frame_eval(page, "w.__SL.state.screen")
    out["sl_tiles"] = frame_eval(page, "w.document.querySelectorAll('#levels [data-stage]').length")
    out["sl_logo"] = frame_eval(page, "w.document.getElementById('logo').getAttribute('aria-label')||''")
    page.screenshot(path=str(SHOTS / (prefix + "-32-slamlane-home.png")))
    frame_eval(page, "w.__SL.start(1)")
    page.wait_for_timeout(300)
    out["sl_state_start"] = frame_eval(page, "({screen:w.__SL.state.screen, mode:w.__SL.state.mode, stage:w.__SL.state.stage, len:w.__SL.state.len})")
    # the bot + the fixed-step clock: software GL here is ~6fps, so fast-forward deterministically
    frame_eval(page, "(w.__SL.autoPlay(true), w.__SL.manual(true), 1)")
    out["sl_play_state"] = frame_eval(page, "(function(){ var s = w.__SL.advance(1500); return {time:s.time, screen:s.screen, score:s.score, smashed:s.smashed, z:s.z}; })()")
    frame_eval(page, "w.__SL.manual(false)")
    page.wait_for_timeout(600)
    page.screenshot(path=str(SHOTS / (prefix + "-33-slamlane-play.png")))
    frame_eval(page, "(w.__SL.autoPlay(false), w.__SL.forceClear(), 1)")
    page.wait_for_function("() => { const w = document.querySelector('#pFrame').contentWindow;"
                           " return !!(w && w.__SL && w.__SL.state.screen === 'clear'); }", timeout=20000)
    page.wait_for_function("() => { const w = document.querySelector('#pFrame').contentWindow;"
                           " const e = w && w.document.getElementById('clear'); return !!(e && e.classList.contains('on')); }", timeout=15000)
    out["sl_clear_visible"] = frame_eval(page, "w.document.getElementById('clear').classList.contains('on')")
    out["sl_clear_text"] = frame_eval(page, "w.document.getElementById('clear').innerText")
    out["sl_progress"] = frame_eval(page, "w.__SL.progress")
    page.screenshot(path=str(SHOTS / (prefix + "-34-slamlane-clear.png")))
    # home from the clear screen, then the endless Night Run
    frame_eval(page, "w.__SL.home()")
    page.wait_for_timeout(400)
    frame_eval(page, "w.__SL.endless()")
    page.wait_for_timeout(300)
    out["sl_endless_start"] = frame_eval(page, "({screen:w.__SL.state.screen, mode:w.__SL.state.mode})")
    frame_eval(page, "(w.__SL.autoPlay(true), w.__SL.manual(true), 1)")
    out["sl_endless_play"] = frame_eval(page, "(function(){ var s = w.__SL.advance(2000); return {screen:s.screen, mode:s.mode, score:s.score, z:s.z}; })()")
    frame_eval(page, "w.__SL.manual(false)")
    page.wait_for_timeout(500)
    page.screenshot(path=str(SHOTS / (prefix + "-35-slamlane-endless.png")))
    frame_eval(page, "w.__SL.forceOver()")
    page.wait_for_function("() => { const w = document.querySelector('#pFrame').contentWindow;"
                           " return !!(w && w.__SL && w.__SL.state.screen === 'over'); }", timeout=20000)
    page.wait_for_timeout(400)
    out["sl_over_visible"] = frame_eval(page, "w.document.getElementById('over').classList.contains('on')")
    out["sl_over_text"] = frame_eval(page, "w.document.getElementById('over').innerText")
    page.screenshot(path=str(SHOTS / (prefix + "-36-slamlane-over.png")))
    page.click("#pBack")
    page.wait_for_timeout(500)
    out["sl_best_chip"] = page.inner_text('.card[data-id="slamlane"] .bestchip') if page.query_selector('.card[data-id="slamlane"] .bestchip') else None
    out["sl_portal_best"] = page.evaluate("window.__PORTAL.state.bests['slamlane']")
    out["sl_portal_progress"] = page.evaluate("localStorage.getItem('popply.slprogress')")

    # ---- language switch ----
    page.click('[data-lang="ko"]')
    page.wait_for_timeout(400)
    out["lang_ko_hero"] = page.inner_text(".hero h1")
    out["lang_ko_filter"] = page.inner_text('[data-filter="all"]')
    out["lang_ko_blitz_title"] = page.inner_text('.card[data-id="2048-blitz"] h3')
    page.screenshot(path=str(SHOTS / (prefix + "-08-lobby-ko.png")))
    page.click('[data-lang="en"]')
    page.wait_for_timeout(350)

    # a game opened after the switch follows the portal language
    open_card(page, "2048-blitz")
    out["bl_lang_en"] = frame_eval(page, "w.__BL.state.lang")
    out["bl_start_btn_en"] = frame_eval(page, "w.document.getElementById('startBtn').textContent")
    page.screenshot(path=str(SHOTS / (prefix + "-09-player-en.png")))
    page.click("#pClose")
    page.wait_for_timeout(300)

    # ---- deep link with a challenge score ----
    page.goto(base + "/index.html?x=1#play=2048-blitz&c=200", wait_until="load")
    page.wait_for_timeout(1200)
    out["deeplink_open"] = page.evaluate("window.__PORTAL.state.open")
    out["deeplink_challenge"] = page.inner_text("#pChallenge")
    page.evaluate("window.__PORTAL.close()")
    page.wait_for_timeout(300)

    out["overflow_end"] = overflow(page)
    out.update(rec.summary())
    ctx.close()
    return out


def run_mobile(browser, base, prefix="mobile"):
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True, has_touch=True
    )
    page = ctx.new_page()
    rec = Recorder(page)
    out = {}

    page.goto(base + "/index.html", wait_until="load")
    page.wait_for_timeout(400)
    out["overflow"] = overflow(page)
    out["portal_state"] = page.evaluate("window.__PORTAL.state")
    page.screenshot(path=str(SHOTS / (prefix + "-01-lobby.png")))

    # stack pulse on touch
    open_card(page, "stack-pulse", touch=True)
    page.screenshot(path=str(SHOTS / (prefix + "-02-stack-start.png")))
    page.frame_locator("#pFrame").locator("#startBtn").tap()
    page.wait_for_timeout(400)
    for _ in range(6):
        frame_eval(page, "w.__SP.perfectTap()")
        page.wait_for_timeout(200)
    out["sp_state"] = frame_eval(page, "w.__SP.state")
    page.screenshot(path=str(SHOTS / (prefix + "-03-stack-play.png")))
    page.click("#pBack")
    page.wait_for_timeout(400)

    # berry perfect on touch
    open_card(page, "berry-perfect", touch=True)
    frame_eval(page, "w.__BP.start()")
    page.wait_for_timeout(250)
    frame_eval(page, "w.__BP.skipCountdown()")
    page.wait_for_timeout(450)
    for _ in range(5):
        frame_eval(page, "w.__BP.tapPerfect(0)")
        page.wait_for_timeout(240)
    out["bp_state"] = frame_eval(page,
        "(function(){const s=w.__BP.state;return {score:s.score,perfects:s.perfects,screen:s.screen};})()")
    page.screenshot(path=str(SHOTS / (prefix + "-04-berry-play.png")))
    page.click("#pBack")
    page.wait_for_timeout(350)

    # 2048 blitz on touch: swipe on the board plus a real drag
    open_card(page, "2048-blitz", touch=True)
    out["bl_state_start"] = frame_eval(page, "w.__BL.state")
    page.screenshot(path=str(SHOTS / (prefix + "-06-blitz-start.png")))
    frame_eval(page, "w.__BL.start()")
    page.wait_for_timeout(300)
    box = page.evaluate(
        "() => { const r = document.querySelector('#pFrame').contentWindow.document"
        ".getElementById('board').getBoundingClientRect();"
        " const f = document.querySelector('#pFrame').getBoundingClientRect();"
        " return {x:r.x+f.x, y:r.y+f.y, w:r.width, h:r.height}; }"
    )
    cx, cy = box["x"] + box["w"] / 2, box["y"] + box["h"] / 2
    # real swipes through the frame: left, right, up, down
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        page.mouse.move(cx - dx * box["w"] * 0.28, cy - dy * box["h"] * 0.28)
        page.mouse.down()
        page.mouse.move(cx + dx * box["w"] * 0.28, cy + dy * box["h"] * 0.28, steps=8)
        page.mouse.up()
        page.wait_for_timeout(280)
    out["bl_after_swipe"] = frame_eval(page, "w.__BL.state")
    out["bl_play_state"] = play_blitz(page, 10)
    out["bl_game_overflow"] = frame_eval(page,
        "({sw:w.document.documentElement.scrollWidth, iw:w.innerWidth, sh:w.document.documentElement.scrollHeight, ih:w.innerHeight})")
    page.screenshot(path=str(SHOTS / (prefix + "-07-blitz-play.png")))
    frame_eval(page, "w.__BL.forceOver()")
    page.wait_for_timeout(1200)
    out["bl_over_visible"] = frame_eval(page, "w.document.getElementById('overScreen').classList.contains('on')")
    page.screenshot(path=str(SHOTS / (prefix + "-08-blitz-over.png")))
    page.click("#pBack")
    page.wait_for_timeout(400)

    # merge meadow on touch: two real taps on columns
    out["mm_mobile_overflow"] = overflow(page)
    open_card(page, "merge-meadow", touch=True)
    page.frame_locator("#pFrame").locator("#startBtn").tap()
    page.wait_for_timeout(400)
    box = page.evaluate(
        "() => { const w = document.querySelector('#pFrame').contentWindow;"
        " const r = w.document.getElementById('cv').getBoundingClientRect();"
        " const g = w.__MM.geom; const f = document.querySelector('#pFrame').getBoundingClientRect();"
        " return {x:r.x+f.x, y:r.y+f.y, w:r.width, h:r.height, cell:g.cell, margin:g.margin}; }"
    )
    for col in (1, 1, 3, 3):
        page.touchscreen.tap(box["x"] + box["margin"] + box["cell"] * (col + 0.5),
                             box["y"] + box["h"] * 0.6)
        page.wait_for_timeout(540)
    out["mm_mobile_state"] = frame_eval(page, "w.__MM.state")
    out["mm_mobile_game_overflow"] = frame_eval(page,
        "({sw:w.document.documentElement.scrollWidth, iw:w.innerWidth, sh:w.document.documentElement.scrollHeight, ih:w.innerHeight})")
    page.screenshot(path=str(SHOTS / (prefix + "-09-merge-play.png")))
    page.click("#pBack")
    page.wait_for_timeout(350)

    # sky hopper on touch: tap the screen to steer onto the next cloud
    open_card(page, "sky-hopper", touch=True)
    page.frame_locator("#pFrame").locator("#startBtn").tap()
    page.wait_for_timeout(80)
    cb = page.evaluate("""() => { const f = document.querySelector('#pFrame'); const r = f.getBoundingClientRect();
        const c = f.contentDocument.getElementById('cv'); const cr = c.getBoundingClientRect();
        return {x:r.x + cr.x, y:r.y + cr.y, w:cr.width, h:cr.height}; }""")
    for _ in range(22):
        if frame_eval(page, "w.__SH.state.screen") != "play":
            break
        tx = frame_eval(page, "w.__SH.nextX()")
        sc = frame_eval(page, "w.__SH.geom.scale")
        cssx = max(14, min(cb["w"] - 14, tx * sc))
        page.touchscreen.tap(cb["x"] + cssx, cb["y"] + cb["h"] * 0.6)
        page.wait_for_timeout(210)
    out["sh_mobile_state"] = frame_eval(page, "w.__SH.state")
    out["sh_mobile_game_overflow"] = frame_eval(page,
        "({sw:w.document.documentElement.scrollWidth, iw:w.innerWidth, sh:w.document.documentElement.scrollHeight, ih:w.innerHeight})")
    page.screenshot(path=str(SHOTS / (prefix + "-10-sky-play.png")))
    page.click("#pBack")
    page.wait_for_timeout(350)

    # orbit snap on touch: every tap is a real touch at the anchor the solver proposes
    open_card(page, "orbit-snap", touch=True)
    page.frame_locator("#pFrame").locator("#startBtn").tap()
    page.wait_for_timeout(80)
    cb = page.evaluate("""() => { const f = document.querySelector('#pFrame'); const r = f.getBoundingClientRect();
        const c = f.contentDocument.getElementById('cv'); const cr = c.getBoundingClientRect();
        return {x:r.x + cr.x, y:r.y + cr.y, w:cr.width, h:cr.height}; }""")
    taps = 0
    for _ in range(46):
        if frame_eval(page, "w.__OS.state.screen") != "play":
            break
        a = frame_eval(page, "w.__OS.nextAnchor()")
        st = frame_eval(page, "w.__OS.state")
        if a and st["charges"] >= 1:
            page.touchscreen.tap(cb["x"] + a["x"], cb["y"] + a["y"])
            taps += 1
        page.wait_for_timeout(120)
    out["os_mobile_state"] = frame_eval(page, "w.__OS.state")
    out["os_mobile_taps"] = taps
    out["os_mobile_game_overflow"] = frame_eval(page,
        "({sw:w.document.documentElement.scrollWidth, iw:w.innerWidth, sh:w.document.documentElement.scrollHeight, ih:w.innerHeight})")
    page.screenshot(path=str(SHOTS / (prefix + "-11-orbit-play.png")))
    page.click("#pBack")
    page.wait_for_timeout(350)

    # slamlane on touch: a real drag steers, a real tap slams once the gauge is full
    open_card(page, "slamlane", touch=True)
    page.wait_for_timeout(400)
    out["sl_mobile_initial"] = frame_eval(page, "({screen:w.__SL.state.screen, stage:w.__SL.state.stage})")
    if out["sl_mobile_initial"]["screen"] != "play":
        page.frame_locator("#pFrame").locator('[data-act="play"]').tap()
        page.wait_for_timeout(300)
    cv = page.evaluate("""() => { const f = document.querySelector('#pFrame'); const r = f.getBoundingClientRect();
        const c = f.contentDocument.getElementById('gl'); const cr = c.getBoundingClientRect();
        return {x:r.x + cr.x, y:r.y + cr.y, w:cr.width, h:cr.height}; }""")
    x0 = frame_eval(page, "+w.__SL.state.x")
    page.mouse.move(cv["x"] + cv["w"] * 0.5, cv["y"] + cv["h"] * 0.7)
    page.mouse.down()
    page.mouse.move(cv["x"] + cv["w"] * 0.85, cv["y"] + cv["h"] * 0.7, steps=6)
    page.wait_for_timeout(700)
    page.mouse.up()
    x1 = frame_eval(page, "+w.__SL.state.x")
    out["sl_mobile_drag"] = {"x0": x0, "x1": x1}
    # the run opens with a 2.5s slam of its own: wait it out before the tap slam
    t0 = time.time()
    while time.time() - t0 < 9 and (frame_eval(page, "+w.__SL.state.slam") or 0) > 0:
        page.wait_for_timeout(150)
    frame_eval(page, "w.__SL.charge()")
    page.wait_for_timeout(150)
    page.touchscreen.tap(cv["x"] + cv["w"] * 0.5, cv["y"] + cv["h"] * 0.4)
    page.wait_for_timeout(300)
    out["sl_mobile_state"] = frame_eval(page, "({screen:w.__SL.state.screen, x:w.__SL.state.x, charge:w.__SL.state.charge, slam:w.__SL.state.slam})")
    out["sl_mobile_game_overflow"] = frame_eval(page,
        "({sw:w.document.documentElement.scrollWidth, iw:w.innerWidth, sh:w.document.documentElement.scrollHeight, ih:w.innerHeight})")
    page.screenshot(path=str(SHOTS / (prefix + "-12-slam-play.png")))
    page.click("#pBack")
    page.wait_for_timeout(350)

    page.click('[data-lang="ko"]')
    page.wait_for_timeout(400)
    page.screenshot(path=str(SHOTS / (prefix + "-05-lobby-ko.png")))
    out["overflow_ko"] = overflow(page)
    out.update(rec.summary())
    ctx.close()
    return out


def run_single(browser, path, prefix="single"):
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True, has_touch=True
    )
    page = ctx.new_page()
    rec = Recorder(page)
    out = {}
    page.goto(pathlib.Path(path).as_uri(), wait_until="load")
    page.wait_for_timeout(500)
    out["title"] = page.title()
    out["inline"] = page.evaluate("() => Object.keys(window.__INLINE_GAMES||{})")
    page.screenshot(path=str(SHOTS / (prefix + "-01-lobby.png")))

    # 2048 blitz inside the single file (srcdoc frame)
    open_card(page, "2048-blitz", touch=True)
    out["iframe_srcdoc"] = page.evaluate(
        "() => (document.querySelector('#pFrame').getAttribute('srcdoc')||'').length")
    out["bl_hook"] = frame_eval(page, "!!w.__BL")
    frame_eval(page, "w.__BL.start()")
    page.wait_for_timeout(300)
    out["bl_play"] = play_blitz(page, 8)
    page.screenshot(path=str(SHOTS / (prefix + "-02-blitz-play.png")))
    page.click("#pBack")
    page.wait_for_timeout(400)

    # stack pulse also still runs from the same build
    open_card(page, "stack-pulse", touch=True)
    out["sp_hook"] = frame_eval(page, "!!w.__SP")
    frame_eval(page, "w.__SP.start()")
    page.wait_for_timeout(300)
    for _ in range(4):
        frame_eval(page, "w.__SP.perfectTap()")
        page.wait_for_timeout(200)
    out["sp_state"] = frame_eval(page, "w.__SP.state")
    page.click("#pBack")
    page.wait_for_timeout(400)

    # best scores survive a reload of the single file
    before = page.evaluate("window.__PORTAL.state.bests")
    page.reload(wait_until="load")
    page.wait_for_timeout(500)
    out["bests_before_reload"] = before
    out["bests_after_reload"] = page.evaluate("window.__PORTAL.state.bests")
    out["bl_chip_after_reload"] = page.inner_text('.card[data-id="2048-blitz"] .bestchip') \
        if page.query_selector('.card[data-id="2048-blitz"] .bestchip') else None

    # stage game also runs from the single file
    open_card(page, "core-breaker", touch=True)
    out["single_cb_hook"] = frame_eval(page, "!!w.__CB")
    frame_eval(page, "w.__CB.start(1)")
    page.wait_for_timeout(250)
    frame_eval(page, "w.__CB.launch()")
    page.wait_for_timeout(500)
    out["single_cb_state"] = frame_eval(page, "w.__CB.state")
    page.click("#pBack")
    page.wait_for_timeout(400)

    # sky hopper also runs from the single file
    open_card(page, "sky-hopper", touch=True)
    out["single_sh_hook"] = frame_eval(page, "!!w.__SH")
    frame_eval(page, "w.__SH.start(1)")
    page.wait_for_timeout(350)
    out["single_sh_state"] = frame_eval(page, "({screen:w.__SH.state.screen, stage:w.__SH.state.stage, target:w.__SH.state.target})")
    page.click("#pBack")
    page.wait_for_timeout(400)

    # orbit snap also runs from the single file
    open_card(page, "orbit-snap", touch=True)
    out["single_os_hook"] = frame_eval(page, "!!w.__OS")
    frame_eval(page, "w.__OS.start(1)")
    page.wait_for_timeout(350)
    out["single_os_state"] = frame_eval(page, "({screen:w.__OS.state.screen, stage:w.__OS.state.stage, nodes:w.__OS.state.nodesLeft})")
    page.click("#pBack")
    page.wait_for_timeout(400)

    # slamlane also runs from the single file
    open_card(page, "slamlane", touch=True)
    out["single_sl_hook"] = frame_eval(page, "!!w.__SL")
    frame_eval(page, "w.__SL.start(1)")
    page.wait_for_timeout(400)
    out["single_sl_state"] = frame_eval(page, "({screen:w.__SL.state.screen, stage:w.__SL.state.stage, len:w.__SL.state.len})")
    page.click("#pBack")
    page.wait_for_timeout(400)
    page.screenshot(path=str(SHOTS / (prefix + "-03-bests.png")))
    out.update(rec.summary())
    ctx.close()
    return out


def run_live(browser, url):
    """Open the deployed URL as a stranger would and play the three games."""
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    rec = Recorder(page)
    out = {"url": url}
    resp = page.goto(url, wait_until="load")
    out["status"] = resp.status if resp else None
    page.wait_for_timeout(1200)
    out["title"] = page.title()
    out["portal_state"] = page.evaluate("window.__PORTAL.state")
    out["cards"] = page.eval_on_selector_all(".card", "els => els.length")
    out["live_cards"] = page.eval_on_selector_all('.card[data-live="1"]', "els => els.length")
    out["overflow"] = overflow(page)
    page.screenshot(path=str(SHOTS / "live-vercel.png"))

    results = {}
    for game in ("core-breaker", "stack-pulse", "berry-perfect", "2048-blitz", "beat-drop",
                 "merge-meadow", "sky-hopper", "orbit-snap", "slamlane"):
        open_card(page, game)
        results[game] = frame_eval(page,
            "({hooks:!!(w.__SP||w.__BP||w.__BL||w.__CB||w.__BD||w.__MM||w.__SH||w.__OS||w.__SL), title:(w.document.getElementById('title')||{}).textContent||''})")
        if game == "core-breaker":
            frame_eval(page, "w.__CB.start(1)")
            page.wait_for_timeout(300)
            frame_eval(page, "w.__CB.launch()")
            page.wait_for_timeout(900)
            results[game]["play"] = frame_eval(page, "w.__CB.state")
            page.screenshot(path=str(SHOTS / "live-vercel-core.png"))
        elif game == "2048-blitz":
            frame_eval(page, "w.__BL.start()")
            page.wait_for_timeout(250)
            results[game]["play"] = play_blitz(page, 8)
            page.screenshot(path=str(SHOTS / "live-vercel-blitz.png"))
        elif game == "stack-pulse":
            frame_eval(page, "w.__SP.start()")
            page.wait_for_timeout(250)
            for _ in range(5):
                frame_eval(page, "w.__SP.perfectTap()")
                page.wait_for_timeout(150)
            results[game]["play"] = frame_eval(page, "w.__SP.state")
        elif game == "beat-drop":
            frame_eval(page, "w.__BD.start(1)")
            page.wait_for_timeout(250)
            results[game]["play"] = frame_eval(page, "w.__BD.state")
            page.screenshot(path=str(SHOTS / "live-vercel-beat.png"))
        elif game == "merge-meadow":
            frame_eval(page, "w.__MM.start(3)")
            page.wait_for_timeout(250)
            for col in (2, 1, 3, 2, 4, 1, 3, 2):
                frame_eval(page, "w.__MM.drop(%d)" % col)
                page.wait_for_timeout(380)
            results[game]["play"] = frame_eval(page, "w.__MM.state")
            page.screenshot(path=str(SHOTS / "live-vercel-merge.png"))
        elif game == "sky-hopper":
            frame_eval(page, "w.__SH.start(1)")
            page.wait_for_timeout(300)
            frame_eval(page, "w.__SH.autoPlay(40)")
            page.wait_for_timeout(2200)
            results[game]["play"] = frame_eval(page, "({screen:w.__SH.state.screen, stage:w.__SH.state.stage, score:w.__SH.state.score, altitude:w.__SH.state.altitude})")
            frame_eval(page, "w.__SH.stopAuto()")
            page.screenshot(path=str(SHOTS / "live-vercel-sky.png"))
        elif game == "orbit-snap":
            frame_eval(page, "w.__OS.start(1)")
            page.wait_for_timeout(300)
            frame_eval(page, "w.__OS.autoPlay(80)")
            page.wait_for_timeout(1500)
            results[game]["play"] = frame_eval(page, "({screen:w.__OS.state.screen, stage:w.__OS.state.stage, score:w.__OS.state.score, snaps:w.__OS.state.snaps, hits:w.__OS.state.hits})")
            frame_eval(page, "w.__OS.stopAuto()")
            page.screenshot(path=str(SHOTS / "live-vercel-orbit.png"))
        elif game == "slamlane":
            frame_eval(page, "w.__SL.start(1)")
            page.wait_for_timeout(300)
            frame_eval(page, "(w.__SL.autoPlay(true), w.__SL.manual(true), 1)")
            results[game]["play"] = frame_eval(page, "(function(){ var s = w.__SL.advance(1500); return {screen:s.screen, stage:s.stage, score:s.score, smashed:s.smashed}; })()")
            frame_eval(page, "(w.__SL.manual(false), w.__SL.autoPlay(false), 1)")
            page.wait_for_timeout(500)
            page.screenshot(path=str(SHOTS / "live-vercel-slamlane.png"))
        page.click("#pBack")
        page.wait_for_timeout(350)
    out["games"] = results

    # legal pages must be live and free of placeholders
    for name in ("about", "privacy", "terms"):
        r = page.goto(url + "/" + name + ".html", wait_until="load")
        out[name + "_status"] = r.status if r else None
        body = page.inner_text("body")
        out[name + "_placeholder"] = ("TODO" in body) or ("added here before" in body) \
            or ("published here before" in body)
    out.update(rec.summary())
    ctx.close()
    return out


def main():
    port = free_port()
    server = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
        cwd=str(SITE), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    base = "http://127.0.0.1:%d" % port
    time.sleep(1.2)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
            report["runs"]["desktop"] = run_desktop(browser, base)
            report["runs"]["mobile"] = run_mobile(browser, base)
            report["runs"]["single"] = run_single(browser, ROOT / "pickle" / "popply-arcade.html")
            if LIVE:
                report["runs"]["live"] = run_live(browser, LIVE)
            browser.close()
    finally:
        server.terminate()

    d = report["runs"]["desktop"]
    report["checks"] = {
        "lobby_10_cards_all_live": d["cards"] == 10 and d["live_cards"] == 10,
        "puzzle_filter_2": d["filter_puzzle_cards"] == 2 and d["filter_puzzle_live"] == 2,
        "arcade_filter_5": d["filter_arcade_cards"] == 5,
        "merge_meadow_runs": d["mm_play_state"]["score"] > 0 and d["mm_play_state"]["bestTier"] >= 2,
        "merge_meadow_clear_screen": d["mm_clear_visible"] and "STAGE" in d["mm_clear_text"].upper(),
        "merge_meadow_unlock": d["mm_progress"]["unlocked"] >= 3 and len(d["mm_progress"]["stars"]) >= 1,
        "merge_meadow_best_chip": bool(d["mm_best_chip"]),
        "merge_meadow_portal_best": d["mm_portal_best"] > 0,
        "merge_meadow_mobile_drops": (
            report["runs"]["mobile"]["mm_mobile_state"]["dropsLeft"]
            <= report["runs"]["mobile"]["mm_mobile_state"]["dropsTotal"] - 2
            and sum(1 for row in report["runs"]["mobile"]["mm_mobile_state"]["board"] for v in row if v > 0) >= 1),
        "merge_meadow_mobile_no_hscroll": report["runs"]["mobile"]["mm_mobile_game_overflow"]["sw"]
            <= report["runs"]["mobile"]["mm_mobile_game_overflow"]["iw"],
        "search_en_blitz": d["search_blitz_cards"] == 1,
        "search_ko_berry": d["search_ko_berry_cards"] == 1,
        "search_ko_blitz": d["search_ko_blitz_cards"] == 1,
        "hero_is_slamlane": d["hero_title"].strip() == "Slamlane" and d["hero_probe"]["play"] == "slamlane"
            and d["hero_probe"]["art"] == "slamlane" and d["hero_probe"]["art_svg"]
            and "Slamlane" in d["hero_probe"]["label"] and "3D" in d["hero_probe"]["sub"]
            and "12 stages" in d["hero_probe"]["sub"] and "12 stages · Night Run" in d["hero_probe"]["tag"]
            and "3D" in d["hero_probe"]["facts"] and "/ 36" in d["hero_probe"]["progress"]
            and d["hero_probe"]["cards_first"] == "core-breaker",
        "hero_ko_is_slamlane": d["lang_ko_hero"].strip() == "슬램레인",
        "game1_stack_runs": d["sp_play_state"]["score"] > 0,
        "game1_best_saved": str(d["sp_best_after"]) == d["sp_best_chip"].replace(",", ""),
        "game2_berry_runs": d["bp_play_state"]["score"] > 0,
        "game3_blitz_runs": d["bl_play_state"]["score"] > 0 and d["bl_play_state"]["merges"] > 0,
        "game3_timer_earned": d["bl_play_state"]["timeLeft"] > 0,
        "game3_over_screen": d["bl_over_visible"],
        "game3_best_chip": bool(d["bl_best_chip"]),
        "game3_portal_best_copy": d["bl_portal_best"] > 0,
        "ko_lobby": "\ube14\ub9ac\uce20" in d["lang_ko_blitz_title"],
        "game_lang_en": d["bl_lang_en"] == "en" and d["bl_start_btn_en"].strip().lower() == "play",
        "deep_link": d["deeplink_open"] == "2048-blitz" and "200" in d["deeplink_challenge"],
        "desktop_no_hscroll": d["overflow"]["sw"] == d["overflow"]["iw"]
            and d["overflow_end"]["sw"] == d["overflow_end"]["iw"],
        "mobile_no_hscroll": report["runs"]["mobile"]["overflow"]["sw"]
            == report["runs"]["mobile"]["overflow"]["iw"],
        "mobile_blitz_swipe": report["runs"]["mobile"]["bl_after_swipe"]["moves"] >= 1,
        "mobile_blitz_runs": report["runs"]["mobile"]["bl_play_state"]["score"] > 0,
        "mobile_game_no_hscroll": report["runs"]["mobile"]["bl_game_overflow"]["sw"]
            <= report["runs"]["mobile"]["bl_game_overflow"]["iw"],
        "single_10_games": sorted(report["runs"]["single"]["inline"]) ==
            ["2048-blitz", "beat-drop", "berry-perfect", "core-breaker", "merge-meadow",
             "neon-orbit", "orbit-snap", "sky-hopper", "slamlane", "stack-pulse"],
        "single_cb_stage_runs": (report["runs"]["single"].get("single_cb_state") or {}).get("screen") == "play",
        "core_stage_plays": d["cb_play_state"]["bricks"] > 0 and d["cb_play_state"]["ball"]["live"],
        "core_clear_screen": d["cb_clear_screen"] and ("STAGE" in d["cb_clear_text"].upper()),
        "core_progress_saved": d["cb_progress"]["unlocked"] >= 2 and d["cb_progress"]["total"] >= 3,
        "core_portal_stars": (d["cb_stars_copy"] or "0") != "0",
        "core_best_chip": bool(d["cb_best_chip"]),
        "beat_drop_plays": d["bd_play_state"]["score"] > 0 and d["bd_play_state"]["combo"] > 0,
        "beat_drop_track_1": d["bd_play_state"]["track"] == 1 and d["bd_play_state"]["bpm"] == 100,
        "beat_drop_clear_screen": d["bd_clear_screen"] and ("TRACK" in d["bd_clear_text"].upper()),
        "beat_drop_unlock": d["bd_progress"]["unlocked"] >= 2 and d["bd_progress"]["total"] >= 1,
        "beat_drop_best_chip": bool(d["bd_best_chip"]),
        "single_blitz_runs": report["runs"]["single"]["bl_play"]["score"] > 0,
        "single_bests_persist": report["runs"]["single"]["bests_after_reload"]["2048-blitz"] > 0,
        "sky_hopper_runs": d["sh_state_start"]["screen"] == "play" and d["sh_play_state"]["altitude"] > 0,
        "sky_hopper_clear_screen": d["sh_clear_visible"] and "STAGE" in d["sh_clear_text"].upper(),
        "sky_hopper_unlock": d["sh_progress"]["unlocked"] >= 2 and len(d["sh_progress"]["stars"]) >= 1,
        "sky_hopper_best_chip": bool(d["sh_best_chip"]),
        "sky_hopper_portal_best": d["sh_portal_best"] > 0,
        "sky_hopper_portal_progress": "sky-hopper" in (d.get("sh_portal_progress") or ""),
        "sky_hopper_endless_score": d["sh_endless_play"]["mode"] == "endless" and d["sh_endless_play"]["altitude"] > 0,
        "sky_hopper_over_screen": d["sh_over_visible"],
        "sky_hopper_mobile_taps": report["runs"]["mobile"]["sh_mobile_state"]["altitude"] > 0,
        "sky_hopper_mobile_no_hscroll": report["runs"]["mobile"]["sh_mobile_game_overflow"]["sw"]
            <= report["runs"]["mobile"]["sh_mobile_game_overflow"]["iw"],
        "single_sh_runs": (report["runs"]["single"].get("single_sh_state") or {}).get("screen") == "play",
        "orbit_snap_runs": d["os_state_start"]["screen"] == "play" and d["os_play_state"]["score"] > 0
            and (d["os_play_state"]["snaps"] > 0 or d["os_play_state"]["hits"] > 0),
        "orbit_snap_clear_screen": d["os_clear_visible"] and "STAGE" in d["os_clear_text"].upper(),
        "orbit_snap_unlock": d["os_progress"]["unlocked"] >= 2 and len(d["os_progress"]["stars"]) >= 1,
        "orbit_snap_best_chip": bool(d["os_best_chip"]),
        "orbit_snap_portal_best": d["os_portal_best"] > 0,
        "orbit_snap_portal_progress": "orbit-snap" in (d.get("os_portal_progress") or ""),
        "orbit_snap_endless_score": d["os_endless_play"]["mode"] == "endless" and d["os_endless_play"]["score"] > 0,
        "orbit_snap_over_screen": d["os_over_visible"],
        "orbit_snap_mobile_taps": report["runs"]["mobile"]["os_mobile_state"]["snaps"] > 0
            and report["runs"]["mobile"]["os_mobile_state"]["score"] > 0,
        "orbit_snap_mobile_no_hscroll": report["runs"]["mobile"]["os_mobile_game_overflow"]["sw"]
            <= report["runs"]["mobile"]["os_mobile_game_overflow"]["iw"],
        "single_os_runs": (report["runs"]["single"].get("single_os_state") or {}).get("screen") == "play",
        "slamlane_runs": d["sl_state_start"]["screen"] == "play" and d["sl_play_state"]["score"] > 0
            and d["sl_play_state"]["smashed"] > 0,
        "slamlane_stages": d["sl_stage_data"] == 12 and d["sl_tiles"] == 12,
        "slamlane_home": d["sl_home_screen"] == "home" and d["sl_logo"] == "Slamlane",
        "slamlane_clear_screen": d["sl_clear_visible"] and "STAGE" in d["sl_clear_text"].upper(),
        "slamlane_unlock": d["sl_progress"]["unlocked"] >= 2 and len(d["sl_progress"]["stars"]) >= 1,
        "slamlane_best_chip": bool(d["sl_best_chip"]),
        "slamlane_portal_best": d["sl_portal_best"] > 0,
        "slamlane_portal_progress": "slamlane" in (d.get("sl_portal_progress") or ""),
        "slamlane_endless_score": d["sl_endless_start"]["mode"] == "endless" and d["sl_endless_start"]["screen"] == "play"
            and d["sl_endless_play"]["score"] > 0,
        "slamlane_over_screen": d["sl_over_visible"],
        "slamlane_mobile_drag": report["runs"]["mobile"]["sl_mobile_drag"]["x1"]
            > report["runs"]["mobile"]["sl_mobile_drag"]["x0"] + 0.2,
        "slamlane_mobile_slam": report["runs"]["mobile"]["sl_mobile_state"]["slam"] > 0
            and report["runs"]["mobile"]["sl_mobile_state"]["charge"] < 0.5,
        "slamlane_mobile_no_hscroll": report["runs"]["mobile"]["sl_mobile_game_overflow"]["sw"]
            <= report["runs"]["mobile"]["sl_mobile_game_overflow"]["iw"],
        "single_sl_runs": (report["runs"]["single"].get("single_sl_state") or {}).get("screen") == "play",
    }
    if LIVE:
        lv = report["runs"]["live"]
        report["checks"].update({
            "live_http_200": lv["status"] == 200,
            "live_lobby_10_live": lv["live_cards"] == 10,
            "live_no_hscroll": lv["overflow"]["sw"] == lv["overflow"]["iw"],
            "live_10_games_run": all(v.get("hooks") for v in lv["games"].values())
                and lv["games"]["2048-blitz"]["play"]["score"] > 0
                and lv["games"]["core-breaker"]["play"]["screen"] == "play"
                and lv["games"]["beat-drop"]["play"]["screen"] == "play"
                and lv["games"]["merge-meadow"]["play"]["dropsLeft"]
                < lv["games"]["merge-meadow"]["play"]["dropsTotal"]
                and lv["games"]["sky-hopper"]["play"]["screen"] == "play"
                and lv["games"]["sky-hopper"]["play"]["altitude"] > 0
                and lv["games"]["orbit-snap"]["play"]["score"] >= 0
                and lv["games"]["orbit-snap"]["play"]["screen"] in ("play", "clear")
                and lv["games"]["slamlane"]["play"]["screen"] == "play"
                and lv["games"]["slamlane"]["play"]["score"] > 0,
            "live_legal_pages": all(lv[n + "_status"] == 200 for n in ("about", "privacy", "terms"))
                and not any(lv[n + "_placeholder"] for n in ("about", "privacy", "terms")),
        })

    for name, r in report["runs"].items():
        for k in ("console_errors", "page_errors", "failed_requests"):
            if r.get(k):
                report["problems"].append({name: {k: r[k]}})
    failed = [k for k, v in report["checks"].items() if not v]

    print(json.dumps(report, indent=2, ensure_ascii=False))
    print("\nCHECKS: %d passed, %d failed" % (len(report["checks"]) - len(failed), len(failed)))
    if failed:
        print("FAILED:", ", ".join(failed))
    print("PROBLEMS:", len(report["problems"]))
    return 1 if (failed or report["problems"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
