#!/usr/bin/env python3
"""Deterministic frame capture for Core Breaker preview videos.

Drives crazygames/build/index.html with virtual time (rAF + performance.now hijacked)
so every rendered frame is exact and reproducible, and captures JPEG frames at
device-pixel resolution (1920x1080 landscape / 1080x1620 portrait).

  python3 capture_cb.py --aspect land --take land_main
  python3 capture_cb.py --aspect land --take land_dense --stage 14 --play2 5 --fps 60
  python3 capture_cb.py --aspect port --take port_main --home 0 --stage 1 --play2 20
"""
import argparse
import asyncio
import base64
import json
import pathlib
import socket
import subprocess
import sys
import time

from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]          # crazygames/
BUILD = ROOT / "build"
CAPDIR = ROOT / "videos" / "_capture"

ASPECTS = {
    "land": (960, 540, 2, (1920, 1080)),
    "port": (540, 810, 2, (1080, 1620)),
}

INIT = """
(() => {
  let rafQ = [];
  window.__vnow = 0;
  window.requestAnimationFrame = cb => { rafQ.push(cb); return rafQ.length; };
  window.cancelAnimationFrame = () => {};
  performance.now = () => window.__vnow;
  let s = %SEED%;
  Math.random = () => { s = (s * 1103515245 + 12345) & 0x7fffffff; return s / 0x7fffffff; };
  window.__step = (dt) => {
    window.__vnow += dt;
    const q = rafQ; rafQ = [];
    for (const cb of q) cb(window.__vnow);
    return rafQ.length;
  };
  window.__bot = (dt, mode) => {
    const s = window.__CB.state;
    if (s.screen === 'play' && s.ball) {
      const f = s.field, pad = s.paddle, b = s.ball;
      let aim = b.x;
      if (mode === 'steer' && b.live && b.vy > 0) {
        const board = window.__CB.board.filter(x => x.alive && !x.steel);
        let tx = b.x;
        if (board.length) {
          const best = board.reduce((a, c) => {
            const ax = f.gridX + (a.col + 0.5) * (f.brickW + f.gap);
            const cx = f.gridX + (c.col + 0.5) * (f.brickW + f.gap);
            return Math.abs(ax - b.x) <= Math.abs(cx - b.x) ? a : c;
          });
          tx = f.gridX + (best.col + 0.5) * (f.brickW + f.gap);
        }
        let off = Math.max(-pad.w * 0.32, Math.min(pad.w * 0.32, (tx - b.x) * 0.5));
        if ((pad.y - b.y) < 140) off *= 0.3;
        aim = b.x - off;
      }
      aim = Math.max(pad.w / 2, Math.min(f.w - pad.w / 2, aim));
      window.__CB.setPaddle(aim);
    }
    window.__step(dt);
    const q = window.__CB.state;
    return {screen: q.screen, stage: q.stage, bricks: q.bricksLeft, chain: q.chain,
            score: q.score, lives: q.lives, bx: q.ball ? q.ball.x : null,
            by: q.ball ? q.ball.y : null, live: q.ball ? q.ball.live : null,
            stars: q.stars, t: window.__vnow};
  };
})();
"""

# snap CSS animations/transitions so a state change never renders half-faded
SNAP_CSS = """
*{animation-duration:0s !important;animation-delay:0s !important;transition-duration:0s !important;transition-delay:0s !important;}
"""


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


class Take:
    def __init__(self, page, cdp, out, w, h, dsf, fps):
        self.page, self.cdp, self.out = page, cdp, out
        self.w, self.h, self.dsf, self.fps = w, h, dsf, fps
        self.i = 0
        self.t = 0.0
        self.log = []
        self.phase = "start"
        self.phase_t0 = 0.0

    async def step(self, mode="steer"):
        st = await self.page.evaluate("([dt,m]) => window.__bot(dt, m)", [1000.0 / self.fps, mode])
        r = await self.cdp.send("Page.captureScreenshot", {
            "format": "jpeg", "quality": 95,
            "clip": {"x": 0, "y": 0, "width": self.w, "height": self.h, "scale": self.dsf}})
        (self.out / f"f{self.i:05d}.jpg").write_bytes(base64.b64decode(r["data"]))
        self.log.append({"frame": self.i, **st})
        self.i += 1
        self.t = st["t"] / 1000.0
        return st

    def set_phase(self, name):
        self.phase = name
        self.phase_t0 = self.t

    def since(self):
        return self.t - self.phase_t0


async def click_css(page, x, y):
    await page.mouse.move(x, y)
    await page.mouse.click(x, y)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--aspect", choices=list(ASPECTS), required=True)
    ap.add_argument("--take", required=True)
    ap.add_argument("--stage", type=int, default=0, help="start this stage directly (no home screen)")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--home", type=float, default=1.5)
    ap.add_argument("--prelaunch", type=float, default=0.55)
    ap.add_argument("--clearhold", type=float, default=2.2)
    ap.add_argument("--play1max", type=float, default=40.0)
    ap.add_argument("--play2", type=float, default=3.5)
    ap.add_argument("--seed", type=int, default=20261217)
    args = ap.parse_args()

    w, h, dsf, (ow, oh) = ASPECTS[args.aspect]
    out = CAPDIR / args.take
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("f*.jpg"):
        f.unlink()

    port = free_port()
    srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
                           cwd=str(BUILD), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.8)
    t_start = time.time()
    take = None
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            ctx = await browser.new_context(viewport={"width": w, "height": h},
                                            device_scale_factor=dsf, has_touch=False)
            await ctx.add_init_script(INIT.replace("%SEED%", str(args.seed)))
            page = await ctx.new_page()
            await page.goto(f"http://127.0.0.1:{port}/index.html", wait_until="load")
            await page.wait_for_timeout(600)
            await page.add_style_tag(content=SNAP_CSS)
            await page.evaluate("() => { try { localStorage.setItem('cb.mute','1'); } catch(e){} }")
            cdp = await ctx.new_cdp_session(page)
            take = Take(page, cdp, out, w, h, dsf, args.fps)

            cvbox = await (await page.query_selector("#cv")).bounding_box()
            btnbox = await (await page.query_selector("#btnContinue")).bounding_box()

            def log(msg):
                print(f"[{take.i:5d}] t={take.t:6.2f}s {msg}", flush=True)

            async def launch():
                px = await page.evaluate("() => window.__CB.state.paddle")
                await click_css(page, cvbox["x"] + px["x"] + px["w"] / 2, cvbox["y"] + px["y"] + 4)

            if args.stage:
                await page.evaluate("(n) => window.__CB.start(n)", args.stage)
                take.set_phase("prelaunch")
                while take.since() < args.prelaunch:
                    await take.step("steer")
                await launch()
                log("launched")
                take.set_phase("play1")
                while take.since() < args.play2:
                    st = await take.step("steer")
                    if st["screen"] != "play":
                        log(f"screen -> {st['screen']} stars={st['stars']}")
                        break
                take.set_phase("done")
            else:
                take.set_phase("home")
                while take.since() < args.home:
                    await take.step("none")
                log("click Start")
                await click_css(page, btnbox["x"] + btnbox["width"] / 2, btnbox["y"] + btnbox["height"] / 2)

                take.set_phase("prelaunch")
                while take.since() < args.prelaunch:
                    await take.step("steer")
                await launch()
                log("launched")

                take.set_phase("play1")
                last = None
                while take.phase == "play1":
                    st = await take.step("steer")
                    if st["bricks"] != last:
                        log(f"bricks={st['bricks']} chain={st['chain']} score={st['score']} lives={st['lives']}")
                        last = st["bricks"]
                    if st["screen"] == "clear":
                        take.set_phase("clearhold")
                        log(f"STAGE CLEAR stars={st['stars']} score={st['score']}")
                    elif st["screen"] != "play":
                        take.set_phase("abort")
                        log(f"unexpected screen {st['screen']}")
                    elif take.since() > args.play1max:
                        take.set_phase("timeout")
                        log("play timeout")

                if take.phase == "clearhold":
                    while take.since() < args.clearhold:
                        await take.step("none")
                    nb = await (await page.query_selector("#btnNext")).bounding_box()
                    log("click Next stage")
                    await click_css(page, nb["x"] + nb["width"] / 2, nb["y"] + nb["height"] / 2)

                    take.set_phase("prelaunch2")
                    while take.since() < 0.5:
                        await take.step("steer")
                    await launch()
                    log("launched next stage")

                    take.set_phase("play2")
                    while take.since() < args.play2:
                        st = await take.step("steer")
                        if st["screen"] != "play":
                            log(f"screen -> {st['screen']}")
                            break
                    take.set_phase("done")

            await browser.close()
    finally:
        srv.terminate()

    meta = {"aspect": args.aspect, "fps": args.fps, "frames": take.i, "size": [ow, oh],
            "css": [w, h], "dsf": dsf, "seconds": round(take.t, 3), "log": take.log}
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    print(f"captured {take.i} frames ({take.t:.2f}s virtual) in {time.time() - t_start:.0f}s -> {out}")

asyncio.run(main())
