#!/usr/bin/env python3
"""Generate the three CrazyGames cover images for Core Breaker.

All artwork is drawn in code (no AI images, no game screenshots pasted in):
the brick wall, ball trail and paddle are the game's own visual language,
and the only text on the cover is the game's title, as CrazyGames requires.
"""
import asyncio
import json
import pathlib

from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "crazygames" / "covers"
OUT.mkdir(parents=True, exist_ok=True)

SIZES = [("cover-1920x1080.png", 1920, 1080, "landscape"),
         ("cover-800x1200.png", 800, 1200, "portrait"),
         ("cover-800x800.png", 800, 800, "square")]

HTML = r"""
<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;padding:0;background:#070A18;overflow:hidden}
canvas{display:block}
</style></head><body><canvas id="c"></canvas>
<script>
const P = %PARAMS%;
const cv = document.getElementById('c');
cv.width = P.w; cv.height = P.h;
const c = cv.getContext('2d');
const W = P.w, H = P.h;

function rr(x,y,w,h,r){ c.beginPath(); c.roundRect(x,y,w,h,r); }

// ---------- background ----------
let g = c.createRadialGradient(W*0.5, -H*0.15, H*0.05, W*0.5, H*0.45, Math.max(W,H)*0.95);
g.addColorStop(0, '#20265C'); g.addColorStop(0.45, '#0E1333'); g.addColorStop(1, '#05070F');
c.fillStyle = g; c.fillRect(0,0,W,H);

// faint grid
c.strokeStyle = 'rgba(160,170,255,0.055)'; c.lineWidth = Math.max(1, W/1400);
const step = Math.round(W/16);
for(let x=step; x<W; x+=step){ c.beginPath(); c.moveTo(x,0); c.lineTo(x,H); c.stroke(); }
for(let y=step; y<H; y+=step){ c.beginPath(); c.moveTo(0,y); c.lineTo(W,y); c.stroke(); }

// soft violet floor glow
g = c.createRadialGradient(W*0.62, H*0.95, 10, W*0.62, H*0.95, Math.max(W,H)*0.55);
g.addColorStop(0,'rgba(124,92,255,0.30)'); g.addColorStop(1,'rgba(124,92,255,0)');
c.fillStyle = g; c.fillRect(0,0,W,H);

// stars / dust
let seed = 20261217;
function rnd(){ seed = (seed*1664525 + 1013904223) % 4294967296; return seed/4294967296; }
for(let i=0;i<90;i++){
  const x = rnd()*W, y = rnd()*H*0.85, r = rnd()*1.6 + 0.4;
  c.fillStyle = `rgba(220,225,255,${0.10 + rnd()*0.38})`;
  c.beginPath(); c.arc(x,y,r,0,7); c.fill();
}

// ---------- layout anchors per aspect ----------
const L = P.mode === 'landscape';
const titleX = L ? W*0.065 : W*0.5;
const titleY = L ? H*0.40 : H*0.20;
const titleSize = L ? Math.min(W*0.088, H*0.19) : Math.min(W*0.145, H*0.105);
const wall = L
  ? {x: W*0.545, y: H*0.17, w: W*0.405, h: H*0.30, rows: 4, cols: 6}
  : {x: W*0.12,  y: H*0.40, w: W*0.76,  h: H*0.27, rows: 5, cols: 5};
const padY = L ? H*0.865 : H*0.885;
const padW = L ? W*0.235 : W*0.52, padH = Math.max(10, H*0.028);
const padX = L ? W*0.315 : (W-padW)/2;

// ---------- bricks ----------
const palette = ['#3BE8C0','#3BE8C0','#7C5CFF','#FFC24B','#FF4D6D','#B49CFF'];
const gap = Math.max(6, wall.w*0.012);
const bw = (wall.w - gap*(wall.cols-1))/wall.cols;
const bh = (wall.h - gap*(wall.rows-1))/wall.rows;
const broken = new Set([2, 9, 14, 19]);
let idx = 0;
for(let r=0; r<wall.rows; r++){
  for(let col=0; col<wall.cols; col++){
    const x = wall.x + col*(bw+gap), y = wall.y + r*(bh+gap);
    const k = idx++;
    if (broken.has(k)) {
      // broken brick: dark socket + shards
      c.fillStyle = 'rgba(7,10,24,0.85)';
      rr(x,y,bw,bh,Math.min(10,bh*0.28)); c.fill();
      c.strokeStyle = 'rgba(255,255,255,0.07)'; c.lineWidth = 2; c.stroke();
      for(let s=0;s<3;s++){
        const sx = x + bw*(0.25+s*0.25), sy = y + bh*0.55;
        c.fillStyle = 'rgba(180,156,255,0.35)';
        c.beginPath(); c.moveTo(sx,sy); c.lineTo(sx+7,sy-9); c.lineTo(sx+12,sy+2); c.closePath(); c.fill();
      }
      continue;
    }
    const colr = palette[k % palette.length];
    c.save();
    c.shadowColor = colr; c.shadowBlur = bh*0.55;
    const gr = c.createLinearGradient(x, y, x, y+bh);
    gr.addColorStop(0, colr); gr.addColorStop(1, shade(colr, -0.28));
    c.fillStyle = gr;
    rr(x,y,bw,bh,Math.min(10,bh*0.28)); c.fill();
    c.restore();
    // top highlight
    c.fillStyle = 'rgba(255,255,255,0.30)';
    rr(x+bw*0.08, y+bh*0.14, bw*0.84, Math.max(2,bh*0.10), bh*0.05); c.fill();
  }
}

function shade(hex, amt){
  const n = parseInt(hex.slice(1),16);
  let r=(n>>16)&255, gg=(n>>8)&255, b=n&255;
  r=Math.round(r*(1+amt)); gg=Math.round(gg*(1+amt)); b=Math.round(b*(1+amt));
  return `rgb(${Math.max(0,Math.min(255,r))},${Math.max(0,Math.min(255,gg))},${Math.max(0,Math.min(255,b))})`;
}

// ---------- ball + comet trail ----------
const ballX = L ? W*0.70 : W*0.64, ballY = L ? H*0.61 : H*0.70;
const trailStart = L ? {x: W*0.905, y: H*0.50} : {x: W*0.86, y: H*0.585};
let tg = c.createLinearGradient(trailStart.x, trailStart.y, ballX, ballY);
tg.addColorStop(0, 'rgba(180,156,255,0)'); tg.addColorStop(1, 'rgba(180,156,255,0.85)');
c.strokeStyle = tg; c.lineWidth = Math.max(4, H*0.008); c.lineCap = 'round';
c.beginPath();
c.moveTo(trailStart.x, trailStart.y);
c.quadraticCurveTo(L? W*0.83 : W*0.78, L? H*0.56 : H*0.64, ballX, ballY);
c.stroke();
// after-image dots
for(let i=0;i<7;i++){
  const t=i/7;
  const x = trailStart.x + (ballX-trailStart.x)*t, y = trailStart.y + (ballY-trailStart.y)*t + Math.sin(t*Math.PI)*H*0.02;
  c.fillStyle = `rgba(180,156,255,${0.05+0.16*t})`;
  c.beginPath(); c.arc(x,y,Math.max(2,(H*0.004)*(1+t)),0,7); c.fill();
}
c.save();
c.shadowColor = '#FFFFFF'; c.shadowBlur = Math.max(24, H*0.05);
c.fillStyle = '#FFFFFF';
c.beginPath(); c.arc(ballX, ballY, Math.max(7, H*0.016), 0, 7); c.fill();
c.restore();
// sparkle
c.strokeStyle = 'rgba(255,255,255,0.65)'; c.lineWidth = Math.max(2, H*0.003);
for(let a=0;a<4;a++){
  const ang = a*Math.PI/2 + Math.PI/4, len = Math.max(10,H*0.022);
  c.beginPath();
  c.moveTo(ballX+Math.cos(ang)*len*0.55, ballY+Math.sin(ang)*len*0.55);
  c.lineTo(ballX+Math.cos(ang)*len*1.25, ballY+Math.sin(ang)*len*1.25);
  c.stroke();
}

// ---------- paddle ----------
c.save();
c.shadowColor = '#7C5CFF'; c.shadowBlur = Math.max(26, H*0.055);
const pg = c.createLinearGradient(padX, padY, padX+padW, padY);
pg.addColorStop(0,'#B49CFF'); pg.addColorStop(0.5,'#7C5CFF'); pg.addColorStop(1,'#B49CFF');
c.fillStyle = pg;
rr(padX, padY, padW, padH, padH/2); c.fill();
c.restore();
c.fillStyle = 'rgba(255,255,255,0.55)';
rr(padX+padW*0.08, padY+padH*0.16, padW*0.84, Math.max(2,padH*0.18), padH*0.1); c.fill();

// ---------- title ----------
const title = ['CORE','BREAKER'];
c.textAlign = L ? 'left' : 'center';
c.textBaseline = 'middle';
const lh = titleSize*0.94;
const startY = titleY - lh*0.47;
title.forEach((line, i) => {
  c.font = `900 ${titleSize}px "Liberation Sans", Arial, sans-serif`;
  if (i === 1){
    c.save();
    c.shadowColor = 'rgba(124,92,255,0.95)'; c.shadowBlur = titleSize*0.35;
    c.fillStyle = '#B49CFF';
    c.fillText(line, titleX, startY + lh*(i+0.55));
    c.restore();
    c.fillStyle = 'rgba(255,255,255,0.16)';
    c.fillText(line, titleX, startY + lh*(i+0.55));
  } else {
    c.save();
    c.shadowColor = 'rgba(255,255,255,0.35)'; c.shadowBlur = titleSize*0.14;
    c.fillStyle = '#F4F3FF';
    c.fillText(line, titleX, startY + lh*(i+0.55));
    c.restore();
  }
});

// thin accent line under the title (no extra words)
const lineY = startY + lh*2.02;
c.strokeStyle = 'rgba(180,156,255,0.55)'; c.lineWidth = Math.max(2, H*0.0035);
const lineW = L ? titleSize*2.1 : titleSize*2.6;
const lineX = L ? titleX : (W-lineW)/2;
c.beginPath(); c.moveTo(lineX, lineY); c.lineTo(lineX+lineW, lineY); c.stroke();

// vignette
g = c.createRadialGradient(W/2,H/2,Math.min(W,H)*0.25,W/2,H/2,Math.max(W,H)*0.78);
g.addColorStop(0,'rgba(0,0,0,0)'); g.addColorStop(1,'rgba(0,0,0,0.55)');
c.fillStyle = g; c.fillRect(0,0,W,H);
</script></body></html>
"""


async def main():
    made = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, w, h, mode in SIZES:
            pg = await b.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
            html = HTML.replace("%PARAMS%", json.dumps({"w": w, "h": h, "mode": mode}))
            await pg.set_content(html, wait_until="load")
            await pg.wait_for_timeout(250)
            path = OUT / name
            await pg.screenshot(path=str(path), clip={"x": 0, "y": 0, "width": w, "height": h})
            made.append((name, path.stat().st_size))
            await pg.close()
        await b.close()
    for n, s in made:
        print(n, f"{s/1024:.0f} KB")


asyncio.run(main())
