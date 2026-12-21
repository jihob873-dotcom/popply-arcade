#!/usr/bin/env python3
"""Render the 1080x1620 backdrop used behind the portrait preview video.

The frame is the portrait cover (crazygames/covers/cover-800x1200.png) with one change:
the brick wall area becomes a live gameplay window. Title, accent line, paddle and
background use the cover's own geometry and drawing code, so the title card fades
into this frame without anything jumping.

Window: x=0..1080, y=600..1208 (16:9, full width).
"""
import asyncio
import json
import pathlib

from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]          # crazygames/
OUT = ROOT / "videos" / "_frames"
OUT.mkdir(parents=True, exist_ok=True)

W, H = 1080, 1620
WIN = {"x": 0, "y": 600, "w": 1080, "h": 608}

HTML = r"""
<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;padding:0;background:#070A18;overflow:hidden}canvas{display:block}
</style></head><body><canvas id="c"></canvas>
<script>
const W = %W%, H = %H%, WIN = %WIN%;
const cv = document.getElementById('c');
cv.width = W; cv.height = H;
const c = cv.getContext('2d');
function rr(x,y,w,h,r){ c.beginPath(); c.roundRect(x,y,w,h,r); }

// ---------- background (cover recipe) ----------
let g = c.createRadialGradient(W*0.5, -H*0.15, H*0.05, W*0.5, H*0.45, Math.max(W,H)*0.95);
g.addColorStop(0, '#20265C'); g.addColorStop(0.45, '#0E1333'); g.addColorStop(1, '#05070F');
c.fillStyle = g; c.fillRect(0,0,W,H);

c.strokeStyle = 'rgba(160,170,255,0.055)'; c.lineWidth = Math.max(1, W/1400);
const step = Math.round(W/16);
for(let x=step; x<W; x+=step){ c.beginPath(); c.moveTo(x,0); c.lineTo(x,H); c.stroke(); }
for(let y=step; y<H; y+=step){ c.beginPath(); c.moveTo(0,y); c.lineTo(W,y); c.stroke(); }

// violet floor glow (cover) + a soft glow hugging the live window
g = c.createRadialGradient(W*0.62, H*0.95, 10, W*0.62, H*0.95, Math.max(W,H)*0.55);
g.addColorStop(0,'rgba(124,92,255,0.30)'); g.addColorStop(1,'rgba(124,92,255,0)');
c.fillStyle = g; c.fillRect(0,0,W,H);

g = c.createRadialGradient(W*0.5, WIN.y + WIN.h*0.5, 60, W*0.5, WIN.y + WIN.h*0.5, W*0.85);
g.addColorStop(0,'rgba(124,92,255,0.16)'); g.addColorStop(1,'rgba(124,92,255,0)');
c.fillStyle = g; c.fillRect(0,0,W,H);

// stars / dust (cover)
let seed = 20261217;
function rnd(){ seed = (seed*1664525 + 1013904223) % 4294967296; return seed/4294967296; }
for(let i=0;i<110;i++){
  const x = rnd()*W, y = rnd()*H;
  if (y > WIN.y - 16 && y < WIN.y + WIN.h + 16) continue;
  c.fillStyle = `rgba(220,225,255,${0.10 + rnd()*0.38})`;
  c.beginPath(); c.arc(x, y, rnd()*1.6 + 0.4, 0, 7); c.fill();
}

// ---------- title (cover geometry) ----------
const titleSize = Math.min(W*0.145, H*0.105);   // 156 px on the 800x1200 cover too
const titleY = H*0.20;
const lh = titleSize*0.94;
const startY = titleY - lh*0.47;
c.textAlign = 'center'; c.textBaseline = 'middle';
['CORE','BREAKER'].forEach((line,i) => {
  c.font = `900 ${titleSize}px "Liberation Sans", Arial, sans-serif`;
  if (i === 1){
    c.save();
    c.shadowColor = 'rgba(124,92,255,0.95)'; c.shadowBlur = titleSize*0.35;
    c.fillStyle = '#B49CFF';
    c.fillText(line, W/2, startY + lh*(i+0.55));
    c.restore();
    c.fillStyle = 'rgba(255,255,255,0.16)';
    c.fillText(line, W/2, startY + lh*(i+0.55));
  } else {
    c.save();
    c.shadowColor = 'rgba(255,255,255,0.35)'; c.shadowBlur = titleSize*0.14;
    c.fillStyle = '#F4F3FF';
    c.fillText(line, W/2, startY + lh*(i+0.55));
    c.restore();
  }
});
const lineY = startY + lh*2.02;
c.strokeStyle = 'rgba(180,156,255,0.55)'; c.lineWidth = Math.max(2, H*0.0035);
const lineW = titleSize*2.6;
c.beginPath(); c.moveTo((W-lineW)/2, lineY); c.lineTo((W+lineW)/2, lineY); c.stroke();

// ---------- window edges: glow + hairline ----------
let eg = c.createLinearGradient(0, WIN.y - 80, 0, WIN.y);
eg.addColorStop(0,'rgba(124,92,255,0)'); eg.addColorStop(1,'rgba(124,92,255,0.18)');
c.fillStyle = eg; c.fillRect(0, WIN.y - 80, W, 80);
eg = c.createLinearGradient(0, WIN.y + WIN.h, 0, WIN.y + WIN.h + 120);
eg.addColorStop(0,'rgba(124,92,255,0.22)'); eg.addColorStop(1,'rgba(124,92,255,0)');
c.fillStyle = eg; c.fillRect(0, WIN.y + WIN.h, W, 120);
c.fillStyle = 'rgba(180,156,255,0.28)';
c.fillRect(0, WIN.y - 1, W, 2);
c.fillRect(0, WIN.y + WIN.h - 1, W, 2);

// ---------- caption line (HUD typography, facts only) ----------
c.textAlign = 'center'; c.textBaseline = 'middle';
c.font = `700 27px "Liberation Sans", Arial, sans-serif`;
c.fillStyle = 'rgba(180,156,255,0.78)';
const caption = '24 STAGES  ·  3 STARS  ·  NO INSTALL';
// manual letter-spacing (canvas letterSpacing is not reliable across versions)
const sp = 4.2;
let tw = 0; for (const ch of caption) tw += c.measureText(ch).width + sp;
tw -= sp;
let cx = W/2 - tw/2;
c.textAlign = 'left';
for (const ch of caption){ c.fillText(ch, cx, H*0.883); cx += c.measureText(ch).width + sp; }
// ---------- vignette ----------

// ---------- vignette ----------
g = c.createRadialGradient(W/2,H/2,Math.min(W,H)*0.25,W/2,H/2,Math.max(W,H)*0.78);
g.addColorStop(0,'rgba(0,0,0,0)'); g.addColorStop(1,'rgba(0,0,0,0.55)');
c.fillStyle = g; c.fillRect(0,0,W,H);
</script></body></html>
"""


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        html = (HTML.replace("%W%", str(W)).replace("%H%", str(H))
                    .replace("%WIN%", json.dumps(WIN)))
        await pg.set_content(html, wait_until="load")
        await pg.wait_for_timeout(300)
        path = OUT / "portrait_backdrop.png"
        await pg.screenshot(path=str(path), clip={"x": 0, "y": 0, "width": W, "height": H})
        print("wrote", path, path.stat().st_size // 1024, "KB")
        await b.close()

asyncio.run(main())
