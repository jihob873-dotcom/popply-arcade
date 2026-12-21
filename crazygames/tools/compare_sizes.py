import asyncio, json
from playwright.async_api import async_playwright

GAMES = ["core-breaker", "neon-orbit", "2048-blitz", "stack-pulse", "berry-perfect", "beat-drop", "merge-meadow"]


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 907, 'height': 510}, device_scale_factor=1)
        for g in GAMES:
            await pg.goto(f"https://popply-arcade.vercel.app/games/{g}/", wait_until='load')
            await pg.wait_for_timeout(600)
            await pg.screenshot(path=f"crazygames/test-shots/compare-907-{g}-home.png")
            info = await pg.evaluate("""() => {
              const cv = document.querySelector('canvas');
              const r = cv ? cv.getBoundingClientRect() : null;
              const fs = [...document.querySelectorAll('body *')].filter(e=>e.children.length===0 && e.textContent.trim())
                .map(e=>parseFloat(getComputedStyle(e).fontSize)).filter(n=>n>0);
              return {hasCanvas: !!cv, canvas: r ? {x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)} : null,
                      minFont: fs.length? Math.min(...fs):null,
                      scrollW: document.documentElement.scrollWidth};
            }""")
            print(g, json.dumps(info))
        await b.close()

asyncio.run(main())
