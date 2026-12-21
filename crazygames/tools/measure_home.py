import asyncio, json
from playwright.async_api import async_playwright
GAMES=["core-breaker","neon-orbit","2048-blitz","stack-pulse","berry-perfect","beat-drop","merge-meadow"]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for w,h in [(907,510),(800,450),(1920,1080)]:
            pg=await b.new_page(viewport={'width':w,'height':h})
            for g in GAMES:
                await pg.goto(f"https://popply-arcade.vercel.app/games/{g}/",wait_until='load')
                await pg.wait_for_timeout(400)
                info=await pg.evaluate("""() => {
                  const b=document.body, d=document.documentElement;
                  const els=[...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect();const s=getComputedStyle(e);return r.width>0&&r.height>0&&s.position!=='fixed'});
                  let minY=1e9,maxY=-1e9;
                  for(const e of els){const r=e.getBoundingClientRect(); if(r.height<4000){minY=Math.min(minY,r.top);maxY=Math.max(maxY,r.bottom);}}
                  return {scrollH:d.scrollHeight, bodyH:b.scrollHeight, innerH:innerHeight, minTop:Math.round(minY), maxBottom:Math.round(maxY)};
                }""")
                print(w,h,g,json.dumps(info))
            await pg.close()
        await b.close()
asyncio.run(main())
