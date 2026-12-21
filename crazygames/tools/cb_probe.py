import asyncio, json
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h in [(907, 510), (800, 450), (1920, 1080)]:
            pg = await b.new_page(viewport={'width': w, 'height': h})
            await pg.goto("https://popply-arcade.vercel.app/games/core-breaker/", wait_until='load')
            await pg.wait_for_timeout(500)
            await pg.evaluate("window.__CB.start(1)")
            await pg.wait_for_timeout(600)
            info = await pg.evaluate("""() => {
              const d=document.documentElement, cv=document.querySelector('canvas');
              const r=cv.getBoundingClientRect();
              const fs=[...document.querySelectorAll('body *')].filter(e=>e.children.length===0&&e.textContent.trim()).map(e=>parseFloat(getComputedStyle(e).fontSize)).filter(n=>n>0);
              return {canvas:{x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)}, minFont:Math.min(...fs), scrollH:d.scrollHeight, innerH:innerHeight};
            }""")
            print(w, h, json.dumps(info))
            await pg.screenshot(path=f"crazygames/test-shots/cb-play-{w}x{h}.png")
            await pg.close()
        await b.close()

asyncio.run(main())
