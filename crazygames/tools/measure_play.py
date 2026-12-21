import asyncio, json
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h in [(800, 450), (907, 510), (1080, 607)]:
            pg = await b.new_page(viewport={'width': w, 'height': h})
            await pg.goto("https://popply-arcade.vercel.app/games/merge-meadow/", wait_until='load')
            await pg.wait_for_timeout(500)
            await pg.evaluate("window.__MM.start(1)")
            await pg.wait_for_timeout(500)
            info = await pg.evaluate("""() => {
              const d=document.documentElement;
              const els=[...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect();const s=getComputedStyle(e);return r.width>0&&r.height>0&&s.position!=='fixed'&&r.height<4000});
              let minY=1e9,maxY=-1e9;
              for(const e of els){const r=e.getBoundingClientRect();minY=Math.min(minY,r.top);maxY=Math.max(maxY,r.bottom);}
              const g=window.__MM.geom;
              return {scrollH:d.scrollHeight, innerH:innerHeight, minTop:Math.round(minY), maxBottom:Math.round(maxY), geom:g};
            }""")
            print(w, h, json.dumps(info))
            await pg.screenshot(path=f"crazygames/test-shots/mm-play-{w}x{h}.png")
            await pg.close()
        await b.close()

asyncio.run(main())
