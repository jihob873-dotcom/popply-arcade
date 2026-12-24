#!/usr/bin/env python3
"""Render the per-game social cards (1200x630) from real gameplay frames.

    python3 tools/og_cards.py            # capture frames + render site/assets/og-*.png
    python3 tools/og_cards.py --frames   # only re-capture the gameplay frames

The frame is a screenshot of the game itself, started through its own debug hook
(window.__CB.start / __NO.tap / ...) — no mock-up art. The typography is laid over
the card, never burned into the screenshot.
"""
from __future__ import annotations

import os
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
RAW = ROOT / "shots" / "game-raw"
RAW.mkdir(parents=True, exist_ok=True)
ASSETS = SITE / "assets"

_FONTS_CONF = pathlib.Path("/tmp/popply-fonts.conf")
_FONTS_CONF.write_text(
    '<?xml version="1.0"?>\n<!DOCTYPE fontconfig SYSTEM "fonts.dtd">\n<fontconfig>\n'
    '  <dir>/usr/share/fonts</dir>\n  <cachedir>/tmp/fc-cache-popply</cachedir>\n'
    '</fontconfig>\n', encoding="utf-8")
os.environ["FONTCONFIG_FILE"] = str(_FONTS_CONF)
os.environ.setdefault("LD_LIBRARY_PATH", str(ROOT / "tools" / "libs"))

from playwright.sync_api import sync_playwright  # noqa: E402

# one entry per game: how to reach a good action frame, and the card copy
CARDS = [
    dict(
        slug="core-breaker", accent="#6C4CFF", accent2="#B49CFF",
        title="Core Breaker", kicker="24-STAGE CAMPAIGN",
        hook="Break every block to crack the core.",
        chips=["24 hand-built stages", "Stars per clear", "No install"],
        frame="core-breaker-play.png",
    ),
    dict(
        slug="neon-orbit", accent="#2AA8FF", accent2="#7C5CFF",
        title="Neon Orbit", kicker="ONE-TAP DODGER",
        hook="Two orbits, one tap, no second chances.",
        chips=["Endless lanes", "Perfect-run flash", "No install"],
        frame="neon-orbit-play.png",
    ),
    dict(
        slug="stack-pulse", accent="#FF8A1F", accent2="#FFC24B",
        title="Stack Pulse", kicker="ONE-TAP STACKER",
        hook="Drop on the dead centre, keep the tower wide.",
        chips=["Combo notes", "One tap", "No install"],
        frame="stack-pulse-play.png",
    ),
    dict(
        slug="berry-perfect", accent="#1F7A4D", accent2="#D93A35",
        title="Berry Perfect", kicker="90-SECOND TIMING RUN",
        hook="Pick each berry at the reddest moment.",
        chips=["Ripeness timing", "Fever mode", "No install"],
        frame="berry-perfect-play.png",
        viewport=(520, 760), shot=dict(shotW=300, shotH=402, shotRight=176, shotTop=118, r=26),
    ),
    dict(
        slug="2048-blitz", accent="#6C4CFF", accent2="#2AA8FF",
        title="2048 Blitz", kicker="60-SECOND MERGE SPRINT",
        hook="Every merge buys you seconds.",
        chips=["4x4 board", "Clock bonus", "No install"],
        frame="2048-blitz-play.png",
    ),
    dict(
        slug="beat-drop", accent="#7C5CFF", accent2="#4FE3FF",
        title="Beat Drop", kicker="FOUR-LANE RHYTHM ARCADE",
        hook="Catch every note, keep the combo, unlock a faster track.",
        chips=["3 tracks", "PERFECT x4 combo", "No install"],
        frame="beat-drop-play.png",
    ),
    dict(
        slug="merge-meadow", accent="#2F8F4E", accent2="#7FD98A",
        title="Merge Meadow", kicker="SIX-STAGE MERGE PUZZLE",
        hook="Fuse matching fruit, chain the pop, grow the target.",
        chips=["6 stages", "Chain combos", "No install"],
        frame="merge-meadow-play.png",
        viewport=(900, 720),
    ),
    dict(
        slug="sky-hopper", accent="#2AA8FF", accent2="#FFB020",
        title="Sky Hopper", kicker="12-STAGE CLOUD JUMPER",
        hook="Bounce up cloud platforms, ride the springs and collect stars.",
        chips=["12 stages", "Endless climb", "No install"],
        frame="sky-hopper-play.png",
        viewport=(900, 720),
    ),
    dict(
        slug="orbit-snap", accent="#4FE3FF", accent2="#7C5CFF",
        title="Orbit Snap", kicker="GRAVITY-SNAP ARCADE",
        hook="Tap anywhere to drop a gravity anchor and bend the racing core into nodes and bombs.",
        chips=["12 stages", "Endless surge", "No install"],
        frame="orbit-snap-play.png",
        viewport=(1280, 800),
    ),
    dict(
        slug="slamlane", accent="#FF5A2E", accent2="#FFC21A",
        title="Slamlane", kicker="3D NIGHT-DRIVE ARCADE",
        hook="Skim past traffic to charge the gauge, then slam straight through it.",
        chips=["12 stages", "Endless Night Run", "3D"],
        frame="slamlane-play.png",
        viewport=(1280, 800),
    ),
]

PLAY_JS = {
    # keep the paddle under the ball so the frame shows a live rally, not a lost ball
    "core-breaker": """() => { const g = window.__CB; g.start(9); g.launch();
        window.__ap = setInterval(() => { const s = g.state;
          if (s.ball && s.paddle) g.setPaddle(s.ball.x); }, 40); }""",
    "neon-orbit": """() => { const g = window.__NO; g.start();
        for (let i = 0; i < 6; i++) g.tap(); }""",
    "stack-pulse": """async () => { const g = window.__SP; g.start();
        const wait = ms => new Promise(r => setTimeout(r, ms));
        await wait(500);
        for (let i = 0; i < 16; i++) { g.perfectTap(); await wait(430); } }""",
    "berry-perfect": """async () => { const g = window.__BP; g.start(); g.skipCountdown();
        const wait = ms => new Promise(r => setTimeout(r, ms));
        await wait(300);
        for (let i = 0; i < 6; i++) { g.tapPerfect(); await wait(260); } }""",
    "2048-blitz": """async () => { const g = window.__BL; g.start();
        const wait = ms => new Promise(r => setTimeout(r, ms));
        for (const d of ['left','up','right','down','left','left','up','right','down','left','up','right','down','left']) {
          g.move(d); await wait(160); } }""",
    "beat-drop": """() => { const g = window.__BD; g.start(1); g.autoPlay(true); }""",
    "merge-meadow": """async () => { const g = window.__MM; g.start(3);
        const wait = ms => new Promise(r => setTimeout(r, ms));
        g.fast(true);
        await wait(200);
        for (const c of [2,1,3,2,4,3,1,4,0,5,2,0,3,1,5,0,4,2]) { g.drop(c); await wait(140); }
        g.fast(false);
        await wait(900); }""",
    "sky-hopper": """async () => { const g = window.__SH; g.start(1); g.autoPlay(40);
        await new Promise(r => setTimeout(r, 1350)); }""",
    "orbit-snap": """async () => { const g = window.__OS; g.start(3); g.autoPlay(90);
        await new Promise(r => setTimeout(r, 1100)); }""",
    "slamlane": """() => { const g = window.__SL; g.level(2); g.start(2); g.autoPlay(true); g.manual(true);
        g.advance(2800); g.manual(false); }""",
}
WAIT = {"core-breaker": 3200, "neon-orbit": 1500, "stack-pulse": 600,
        "berry-perfect": 600, "2048-blitz": 500, "beat-drop": 12000, "merge-meadow": 700,
        "sky-hopper": 400, "orbit-snap": 300, "slamlane": 700}


def capture(pw) -> None:
    b = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    for c in CARDS:
        slug = c["slug"]
        vw, vh = c.get("viewport", (1280, 800))
        ctx = b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2)
        pg = ctx.new_page()
        pg.goto((SITE / "games" / slug / "index.html").as_uri(), wait_until="load")
        pg.wait_for_timeout(900)
        pg.evaluate(PLAY_JS[slug])
        if slug == "beat-drop":
            # keep hitting the next note through the debug hook: a still frame of a real combo
            t0 = time.time()
            while time.time() - t0 < 11:
                n = pg.evaluate("() => window.__BD.nextNote()")
                if n and abs(n["dt"]) < 0.045:
                    pg.evaluate("(l) => window.__BD.press(l)", n["lane"])
                    time.sleep(0.02)
                else:
                    time.sleep(0.008)
        elif slug == "slamlane":
            # the manual advance draws one frame; wait for the live loop to draw fresh ones
            f0 = pg.evaluate("() => window.__SL.perf.frames")
            pg.wait_for_function("(f) => window.__SL.perf.frames > f + 1", arg=f0, timeout=30000)
            pg.wait_for_timeout(120)
        else:
            pg.wait_for_timeout(WAIT[slug])
        out = RAW / c["frame"]
        pg.screenshot(path=str(out))
        print("frame", out.relative_to(ROOT), pg.evaluate(
            "() => (window.__CB||window.__NO||window.__SP||window.__BP||window.__BL||window.__BD||window.__MM||window.__SH||window.__OS||window.__SL).state.screen"))
        ctx.close()
        if slug == "core-breaker":
            # the itch cover band is wide and short: shoot the same rally in a 1280x600 field
            ctx = b.new_context(viewport={"width": 1280, "height": 600}, device_scale_factor=2)
            pg = ctx.new_page()
            pg.goto((SITE / "games" / slug / "index.html").as_uri(), wait_until="load")
            pg.wait_for_timeout(900)
            pg.evaluate(PLAY_JS[slug])
            pg.wait_for_timeout(WAIT[slug])
            pg.screenshot(path=str(RAW / "core-breaker-wide.png"))
            print("frame", (RAW / "core-breaker-wide.png").relative_to(ROOT), "1280x600")
            ctx.close()
    b.close()


TEMPLATE = """<!doctype html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:{w}px;height:{h}px}}
body{{font-family:'Liberation Sans','Helvetica Neue',Arial,sans-serif;background:#F4F3EE;color:#0E1020;
  position:relative;overflow:hidden;-webkit-font-smoothing:antialiased}}
.glow{{position:absolute;inset:0;background:
  radial-gradient(52% 60% at 6% 0%,{accent}22,transparent 62%),
  radial-gradient(44% 52% at 100% 100%,{accent2}1f,transparent 66%);}}
.rule{{position:absolute;left:{pad}px;right:{pad}px;top:{pad}px;height:2px;background:#0E1020;opacity:.14}}
.brand{{position:absolute;left:{pad}px;top:{pad2}px;display:flex;align-items:center;gap:12px;
  font-size:{brand}px;font-weight:700;letter-spacing:.24em;color:#0E1020}}
.mark{{width:{mark}px;height:{mark}px;border-radius:{markr}px;background:linear-gradient(145deg,#8266FF,#5A36F2);
  display:grid;place-items:center}}
.mark svg{{width:56%;height:56%}}
.copy{{position:absolute;left:{pad}px;top:{copyTop}px;width:{copyW}px}}
.kicker{{display:inline-block;font-size:{kick}px;font-weight:700;letter-spacing:.2em;color:#fff;
  background:{accent};padding:{kickPad};border-radius:999px}}
h1{{font-size:{h1}px;line-height:.92;letter-spacing:-.035em;font-weight:700;margin-top:{h1Gap}px}}
h1 em{{font-style:normal;color:{accent}}}
.hook{{margin-top:{hookGap}px;font-size:{hookSize}px;line-height:1.3;color:#3D3B4E;max-width:{copyW}px}}
.chips{{position:absolute;left:{pad}px;bottom:{pad}px;display:flex;gap:{chipGap}px;flex-wrap:wrap}}
.chip{{font-size:{chip}px;font-weight:700;color:#0E1020;background:#fff;border:1.5px solid #E1DED2;
  padding:{chipPad};border-radius:999px;white-space:nowrap}}
.chip.first{{background:{accent};border-color:{accent};color:#fff}}
.shot{{position:absolute;right:{shotRight}px;top:{shotTop}px;width:{shotW}px;height:{shotH}px;
  border-radius:{r}px;overflow:hidden;background:#0A0B12;border:{bezel}px solid #101226;
  box-shadow:0 {shadow}px {shadow2}px -{shadow}px rgba(14,16,32,.55)}}
.shot img{{width:100%;height:100%;object-fit:cover;object-position:CENTER}}
.foot{{position:absolute;right:{pad}px;bottom:{pad}px;font-size:{foot}px;font-weight:700;
  letter-spacing:.14em;color:#6F6C80}}
</style></head><body>
<div class="glow"></div><div class="rule"></div>
<div class="brand"><span class="mark"><svg viewBox="0 0 24 24"><path d="M8 5l12 7-12 7z" fill="#fff"/></svg></span>POPPLY</div>
<div class="copy">
  <span class="kicker">{kicker}</span>
  <h1>{titleHtml}</h1>
  <p class="hook">{hookText}</p>
</div>
<div class="shot"><img src="{img}"></div>
<div class="chips">{chips}</div>
<div class="foot">POPPLY-ARCADE.VERCEL.APP</div>
</body></html>
"""

SIZES = {
    "og": dict(w=1200, h=630, pad=56, pad2=86, brand=17, mark=34, markr=10, copyTop=150, copyW=480,
               kick=15, kickPad="9px 20px", h1=74, h1Gap=20, hookGap=16, hook=23, chip=17, chipPad="12px 18px",
               chipGap=10, shotTop=150, shotW=580, shotH=380, shotRight=56, r=18, bezel=6, shadow=46, shadow2=54, foot=15),
    # itch.io cover: 630x500 minimum, rendered at 2x and downscaled
    "itch": dict(w=1260, h=1000, pad=64, pad2=104, brand=22, mark=42, markr=12, copyTop=0, copyW=0,
                 kick=17, kickPad="10px 24px", h1=126, h1Gap=26, hookGap=26, hook=33, chip=20,
                 chipPad="14px 22px", chipGap=12, shotTop=0, shotW=0, shotH=0, r=26, bezel=8,
                 shadow=60, shadow2=70, foot=18),
}


def data_uri(path: pathlib.Path) -> str:
    import base64
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def render_cards(pw) -> None:
    b = pw.chromium.launch()
    for c in CARDS:
        for kind in ("og", "itch"):
            if kind == "itch" and c["slug"] != "core-breaker":
                continue
            s = SIZES[kind]
            title_html = c["title"].replace(" ", " <em>", 1) + "</em>"
            if kind == "itch":
                html = itch_template(c)
            else:
                sizes = {k: v for k, v in s.items() if k != "hook"}
                for k, v in c.get("shot", {}).items():
                    sizes[k] = v
                html = TEMPLATE.format(
                    accent=c["accent"], accent2=c["accent2"], kicker=c["kicker"], hookText=c["hook"], hookSize=s["hook"],
                    titleHtml=title_html, img=data_uri(RAW / c["frame"]),
                    chips="".join(
                        '<span class="chip%s">%s</span>' % (" first" if i == 0 else "", t)
                        for i, t in enumerate(c["chips"])),
                    **sizes)
            page = b.new_page(viewport={"width": s["w"], "height": s["h"]}, device_scale_factor=1)
            page.set_content(html, wait_until="load")
            page.wait_for_timeout(350)
            name = "og-%s" % c["slug"] if kind == "og" else "core-breaker-itch-cover"
            out = (ASSETS if kind == "og" else ROOT / "downloads") / (name + ".png")
            out.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(out))
            page.close()
            print("card", out.relative_to(ROOT), s["w"], "x", s["h"])
    b.close()


def itch_template(c: dict) -> str:
    """630x500 (rendered at 2x) itch.io cover: paper masthead, full-bleed gameplay band."""
    frame = RAW / "core-breaker-wide.png"
    if not frame.exists():
        frame = RAW / c["frame"]
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:1260px;height:1000px}}
body{{font-family:'Liberation Sans','Helvetica Neue',Arial,sans-serif;background:#F4F3EE;color:#0E1020;
  position:relative;overflow:hidden;-webkit-font-smoothing:antialiased}}
.glow{{position:absolute;left:0;right:0;top:0;height:410px;background:
  radial-gradient(46% 120% at 6% -10%,{c['accent']}2b,transparent 62%),
  radial-gradient(42% 110% at 98% -4%,{c['accent2']}26,transparent 64%);}}
.brand{{position:absolute;left:64px;top:46px;display:flex;align-items:center;gap:14px;
  font-size:22px;font-weight:700;letter-spacing:.26em}}
.mark{{width:44px;height:44px;border-radius:12px;background:linear-gradient(145deg,#8266FF,#5A36F2);
  display:grid;place-items:center}}
.mark svg{{width:56%;height:56%}}
.chips{{position:absolute;right:64px;top:52px;display:flex;gap:10px}}
.tag{{font-size:19px;font-weight:700;background:#fff;border:2px solid #E1DED2;border-radius:999px;padding:9px 20px}}
.tag.on{{background:{c['accent']};border-color:{c['accent']};color:#fff}}
h1{{position:absolute;left:58px;top:126px;font-size:118px;line-height:.92;letter-spacing:-.045em;font-weight:700}}
h1 em{{font-style:normal;color:{c['accent']}}}
.hook{{position:absolute;left:64px;top:284px;font-size:32px;line-height:1.22;color:#3D3B4E;width:1140px}}
.band{{position:absolute;left:0;right:0;top:410px;height:590px;overflow:hidden;background:#070A18;
  border-top:8px solid #101226;box-shadow:0 -26px 40px -34px rgba(14,16,32,.6)}}
.band img{{width:100%;height:100%;object-fit:cover;object-position:center center}}
.stats{{position:absolute;left:64px;bottom:28px;display:flex;gap:10px}}
.stat{{font-size:19px;font-weight:700;color:#0E1020;background:#F4F3EE;border-radius:999px;padding:9px 20px}}
</style></head><body>
<div class="glow"></div>
<div class="brand"><span class="mark"><svg viewBox="0 0 24 24"><path d="M8 5l12 7-12 7z" fill="#fff"/></svg></span>POPPLY</div>
<div class="chips"><span class="tag on">Free</span><span class="tag">24 stages</span><span class="tag">No install</span></div>
<h1>Core <em>Breaker</em></h1>
<p class="hook">A breakout built as a campaign: steel plates, armoured blocks, drifting rows &mdash;<br>and a paddle that narrows every stage.</p>
<div class="band"><img src="{data_uri(frame)}"></div>
</body></html>"""


def main() -> int:
    with sync_playwright() as pw:
        if "--frames" in sys.argv or not all((RAW / c["frame"]).exists() for c in CARDS):
            capture(pw)
        render_cards(pw)
    # itch wants 630x500; keep a 2x master too
    from PIL import Image
    master = ROOT / "downloads" / "core-breaker-itch-cover.png"
    im = Image.open(master)
    im2 = im.resize((630, 500), Image.LANCZOS)
    im.save(ROOT / "downloads" / "core-breaker-itch-cover@2x.png")
    im2.save(master)
    print("cover", master, im2.size, "master saved at 2x")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
