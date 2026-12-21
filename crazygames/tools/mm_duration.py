import asyncio, json, time
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 907, "height": 510})
        await pg.goto("https://popply-arcade.vercel.app/games/merge-meadow/", wait_until="load")
        await pg.wait_for_timeout(500)
        for stage in (1, 2):
            await pg.evaluate(f"window.__MM.start({stage})")
            await pg.wait_for_timeout(400)
            t0 = time.time()
            await pg.evaluate("window.__MM.autoPlay(200)")
            res = None
            while time.time() - t0 < 180:
                s = await pg.evaluate("window.__MM.state")
                if s["screen"] != "play":
                    res = s
                    break
                await pg.wait_for_timeout(250)
            await pg.evaluate("window.__MM.stopAuto()")
            dt = round(time.time() - t0, 1)
            print(stage, dt, "s", json.dumps({"screen": res["screen"] if res else None,
                  "score": res["score"] if res else None,
                  "dropsLeft": res["dropsLeft"] if res else None,
                  "stars": res["stars"] if res else None}, ensure_ascii=False))
        await b.close()

asyncio.run(main())
