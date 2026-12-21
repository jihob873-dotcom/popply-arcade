import asyncio, json
from playwright.async_api import async_playwright

URL = "https://popply-arcade.vercel.app/games/merge-meadow/"


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h, tag in [(907, 510, 'cg-907x510'), (1280, 720, 'cg-1280x720'),
                          (800, 450, 'cg-800x450'), (1920, 1080, 'cg-1920x1080')]:
            pg = await b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=1)
            errs = []
            fails = []
            pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
            pg.on('requestfailed', lambda r: fails.append(r.url))
            await pg.goto(URL, wait_until='load')
            await pg.wait_for_timeout(700)
            st = await pg.evaluate("() => ({mm: !!window.__MM, scrollW: document.documentElement.scrollWidth, innerW: innerWidth, scrollH: document.documentElement.scrollHeight, innerH: innerHeight, title: document.title})")
            await pg.screenshot(path=f"crazygames/test-shots/live-{tag}-home.png")
            try:
                await pg.get_by_text("Play stage 1", exact=False).first.click(timeout=3000)
            except Exception as e:
                st['click_err'] = str(e)[:120]
            await pg.wait_for_timeout(500)
            await pg.screenshot(path=f"crazygames/test-shots/live-{tag}-play.png")
            hook = await pg.evaluate("() => { try { var s=window.__MM.state(); return {lang:s.lang, screen:s.screen, drops:s.drops, stage:s.stage}; } catch(e){ return String(e); } }")
            print(tag, json.dumps({'st': st, 'hook': hook, 'console_errors': errs, 'failed': fails}, ensure_ascii=False))
            await pg.close()
        await b.close()

asyncio.run(main())
