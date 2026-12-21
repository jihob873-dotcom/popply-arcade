import asyncio, json, subprocess, sys, socket, time, pathlib
from playwright.async_api import async_playwright
ROOT=pathlib.Path(__file__).resolve().parents[2]
BUILD=ROOT/"crazygames"/"build"
s=socket.socket(); s.bind(("127.0.0.1",0)); port=s.getsockname()[1]; s.close()
srv=subprocess.Popen([sys.executable,"-m","http.server",str(port),"--bind","127.0.0.1"],cwd=str(BUILD),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(0.6)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        pg=await b.new_page(viewport={"width":907,"height":510})
        await pg.goto(f"http://127.0.0.1:{port}/index.html")
        await pg.wait_for_timeout(400)
        await pg.evaluate("window.__CB.start(1)")
        await pg.wait_for_timeout(300)
        await pg.evaluate("window.__CB.forceClear()")
        for ms in (300,700,1200,2500):
            await pg.wait_for_timeout(ms if ms==300 else ms-prev if False else 0)
            await pg.wait_for_timeout(300)
            info=await pg.evaluate("""() => [...document.querySelectorAll('#clearStars svg')].map(s=>({op:getComputedStyle(s).opacity, tr:getComputedStyle(s).transform, cls:s.getAttribute('class')}))""")
            print(ms, info)
            await pg.screenshot(path=f"crazygames/test-shots/clear-timing-{ms}.png")
        await b.close()
asyncio.run(main())
srv.terminate()
