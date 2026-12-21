#!/usr/bin/env python3
"""Fast headless bot probe: how long does a stage take to clear with a steering bot?

No screenshots: only virtual-time stepping, so a minute of play costs seconds.
"""
import asyncio, json, pathlib, socket, subprocess, sys, time
from playwright.async_api import async_playwright

BUILD = pathlib.Path(__file__).resolve().parents[1] / "build"

INIT = """
(() => {
  let rafQ = [];
  window.__vnow = 0;
  window.requestAnimationFrame = cb => { rafQ.push(cb); return rafQ.length; };
  window.cancelAnimationFrame = () => {};
  performance.now = () => window.__vnow;
  let s = 20261217;
  Math.random = () => { s = (s * 1103515245 + 12345) & 0x7fffffff; return s / 0x7fffffff; };
  window.__step = (dt) => { window.__vnow += dt; const q = rafQ; rafQ = []; for (const cb of q) cb(window.__vnow); return rafQ.length; };
  window.__bot = (dt, mode) => {
    const s = window.__CB.state;
    if (s.screen === 'play' && s.ball) {
      const f = s.field, pad = s.paddle, b = s.ball;
      let aim = b.x;
      if (mode === 'steer' && b.live && b.vy > 0) {
        // steer the return toward a live brick near the ball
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
    return q;
  };
})();
"""


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


async def run_stage(page, stage, limit_s=30, mode="steer", fps=60):
    await page.evaluate("(n) => window.__CB.start(n)", stage)
    await page.evaluate("() => window.__CB.launch()")
    dt = 1000.0 / fps
    n = int(limit_s * fps)
    hits = 0
    prev = None
    first_hit = None
    for i in range(n):
        q = await page.evaluate("([dt, m]) => window.__bot(dt, m)", [dt, mode])
        if prev is None:
            prev = q["bricksLeft"]
        if q["bricksLeft"] != prev:
            hits += 1
            if first_hit is None:
                first_hit = i / fps
            prev = q["bricksLeft"]
        if q["screen"] != "play":
            return {"screen": q["screen"], "seconds": round(i / fps, 2), "hits": hits,
                    "first_hit": first_hit, "stars": q["stars"], "score": q["score"], "lives": q["lives"]}
    return {"screen": "timeout", "seconds": limit_s, "hits": hits, "first_hit": first_hit}


async def main():
    port = free_port()
    srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
                           cwd=str(BUILD), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.8)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch()
            for (w, h, tag) in [(960, 540, "land"), (540, 810, "port")]:
                ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
                await ctx.add_init_script(INIT)
                page = await ctx.new_page()
                await page.goto(f"http://127.0.0.1:{port}/index.html", wait_until="load")
                await page.wait_for_timeout(400)
                for stage in ([1, 2, 3, 6, 8, 9, 14, 20] if tag == "land" else [1, 3, 6, 8]):
                    for mode in (["steer"] if tag == "land" else ["steer"]):
                        r = await run_stage(page, stage, limit_s=40, mode=mode)
                        print(f"{tag} stage {stage:2d} {mode:5s} -> {r}", flush=True)
                await ctx.close()
            await b.close()
    finally:
        srv.terminate()

asyncio.run(main())
