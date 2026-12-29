#!/usr/bin/env python3
"""v19 검수 — 게임오버 광고 기회 훅(P-11) + 결과 화면 '점수 공유'(P-12)

    python3 tools/share_ad_check.py                       # local site/
    python3 tools/share_ad_check.py --url https://popply-arcade.vercel.app --tag v19-live

대상: 대표작 3종(Core Breaker · SLAMLANE · Orbit Snap), 데스크톱 1280×800 · 모바일 390×844(터치)
확인:
  * 게임오버 결과 화면 진입 시 포털 메시지 {source:'popply-game', type:'ad_opportunity', when:'gameover'} 1회
  * 60초 쿨다운: 같은 세션에서 곧바로 다시 게임오버/클리어해도 두 번째 요청이 나가지 않음
  * 결과 화면 'Share score' 버튼: 한 줄(nowrap) · 줄바꿈 깨짐 없음 · 같은 줄 버튼과 겹침 없음 · 화면 안
  * 클릭(터치) → 'Copied!' 피드백 + 공유 텍스트(점수·스테이지·popply-arcade.vercel.app 링크)
  * 콘솔/페이지 오류 0, 가로 스크롤 0
스크린샷: shots/v19-<tag>-<viewport>-<game>-{over,over-copied,clear}.png
결과 JSON: shots/share-ad-check-<tag>.json
"""
import json
import os
import pathlib
import socket
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
SHOTS = ROOT / "shots"
SHOTS.mkdir(exist_ok=True)

_LIBS = ROOT / "tools" / "libs"
if _LIBS.is_dir():
    os.environ["LD_LIBRARY_PATH"] = str(_LIBS) + (
        ":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
_FONTS = ROOT / "tools" / "fonts.conf"
if _FONTS.is_file():
    os.environ.setdefault("FONTCONFIG_FILE", str(_FONTS))

from playwright.sync_api import sync_playwright  # noqa: E402

ARGS = sys.argv[1:]
URL = next((ARGS[i + 1].rstrip("/") for i, a in enumerate(ARGS) if a == "--url"), None)
TAG = next((ARGS[i + 1] for i, a in enumerate(ARGS) if a == "--tag"), "local")

GAMES = (("core-breaker", "__CB"), ("slamlane", "__SL"), ("orbit-snap", "__OS"))
LINK = "popply-arcade.vercel.app"

results = {"tag": TAG, "target": URL or "local site/", "checks": [], "problems": []}


def check(cid, ok, detail=""):
    results["checks"].append({"id": cid, "ok": bool(ok), "detail": str(detail)[:300]})
    print("%s %-44s %s" % ("PASS" if ok else "FAIL", cid, str(detail)[:160]))
    if not ok:
        results["problems"].append({"id": cid, "detail": str(detail)[:300]})


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


AD_REC = """window.__adOpps = [];
  window.addEventListener('message', function(e){ var d = e.data;
    if (d && d.source === 'popply-game' && d.type === 'ad_opportunity') window.__adOpps.push(d); });"""

# inner-frame helpers ---------------------------------------------------------
WAIT_OVER = """h => { const w = document.querySelector('#pFrame').contentWindow; const H = w && w[h];
  if (!H || H.state.screen !== 'over') return false;
  const on = w.document.querySelectorAll('.screen.on, .scr.on').length > 0;
  return on; }"""
WAIT_CLEAR = """h => { const w = document.querySelector('#pFrame').contentWindow; const H = w && w[h];
  if (!H || H.state.screen !== 'clear') return false;
  const on = w.document.querySelectorAll('.screen.on, .scr.on').length > 0;
  return on; }"""

BTN_JS = """(a) => { const h = a.h, which = a.which; const w = document.querySelector('#pFrame').contentWindow; const d = w.document;
  const vis = [...d.querySelectorAll('button')].filter(b => b.offsetParent !== null);
  const b = vis.find(x => which === 'over' ? (x.id === 'btnShareOver' || x.getAttribute('data-act') === 'share' || x.id === 'btnShareClear')
                                            : (x.id === 'btnShareClear' || x.getAttribute('data-act') === 'share'));
  if (!b) return null;
  const r = b.getBoundingClientRect();
  const sameRow = vis.filter(x => x !== b).map(x => ({ el: x, r: x.getBoundingClientRect() }))
    .filter(o => o.r.width > 50 && Math.abs((o.r.top + o.r.bottom) / 2 - (r.top + r.bottom) / 2) < r.height / 2)
    .map(o => ({ t: o.el.textContent.trim().slice(0, 18), left: Math.round(o.r.left), right: Math.round(o.r.right),
                 top: Math.round(o.r.top), w: Math.round(o.r.width) }));
  const overlap = sameRow.some(o => !(o.right <= r.left + 0.5 || o.left >= r.right - 0.5));
  const rowTopOff = sameRow.some(o => Math.abs(o.top - Math.round(r.top)) > 2);
  return { text: b.textContent.trim(), left: Math.round(r.left), right: Math.round(r.right),
    top: Math.round(r.top), bottom: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height),
    iw: w.innerWidth, ih: w.innerHeight,
    sw: b.scrollWidth, cw: b.clientWidth, oneLine: b.scrollWidth <= b.clientWidth + 1,
    ws: w.getComputedStyle(b).whiteSpace, rowMates: sameRow.map(o => o.t), overlap, rowTopOff,
    inView: r.left >= -1 && r.right <= w.innerWidth + 1 && r.top >= 0 && r.bottom <= w.innerHeight + 1 }; }"""

CLICK_PT = """(a) => { const h = a.h, which = a.which; const w = document.querySelector('#pFrame').contentWindow; const d = w.document;
  const vis = [...d.querySelectorAll('button')].filter(b => b.offsetParent !== null);
  const b = vis.find(x => which === 'over' ? (x.id === 'btnShareOver' || x.getAttribute('data-act') === 'share' || x.id === 'btnShareClear')
                                            : (x.id === 'btnShareClear' || x.getAttribute('data-act') === 'share'));
  if (!b) return null;
  const r = b.getBoundingClientRect(), f = document.querySelector('#pFrame').getBoundingClientRect();
  return { x: f.left + r.left + r.width / 2, y: f.top + r.top + r.height / 2 }; }"""

AFTER_CLICK = """(a) => { const h = a.h, which = a.which; const w = document.querySelector('#pFrame').contentWindow; const d = w.document;
  const vis = [...d.querySelectorAll('button')].filter(b => b.offsetParent !== null);
  const b = vis.find(x => which === 'over' ? (x.id === 'btnShareOver' || x.getAttribute('data-act') === 'share' || x.id === 'btnShareClear')
                                            : (x.id === 'btnShareClear' || x.getAttribute('data-act') === 'share'));
  const H = w[h];
  return { text: b ? b.textContent.trim() : null, share: H.shareInfo, ad: H.adInfo, screen: H.state.screen,
    overflow: { sw: d.documentElement.scrollWidth, iw: w.innerWidth } }; }"""


def run_viewport(browser, base, name, width, height, mobile, touch):
    ctx = browser.new_context(viewport={"width": width, "height": height},
                              device_scale_factor=(3 if mobile else 1), is_mobile=mobile, has_touch=touch)
    ctx.add_init_script(AD_REC)
    for gid, hook in GAMES:
        prefix = "v19-%s-%s-%s" % (TAG, name, gid)
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append(str(e)))
        try:
            page.goto(base + "/index.html", wait_until="load")
            page.wait_for_timeout(450)
            page.evaluate("gid => window.__PORTAL.open(gid)", gid)
            page.wait_for_function("h => { const w = document.querySelector('#pFrame').contentWindow; return !!(w && w[h]); }",
                                   arg=hook, timeout=12000)
            page.wait_for_timeout(650)
            # start stage 1 if we are not already in play (Core Breaker's first run auto-starts)
            page.evaluate("h => { const w = document.querySelector('#pFrame').contentWindow; const H = w[h]; if (H.state.screen !== 'play' && H.start) H.start(1); }", hook)
            page.wait_for_timeout(700)

            # ---- game over ----
            page.evaluate("h => { const w = document.querySelector('#pFrame').contentWindow; w[h].forceOver(); }", hook)
            page.wait_for_function(WAIT_OVER, arg=hook, timeout=15000)
            page.wait_for_timeout(350)
            page.screenshot(path=str(SHOTS / (prefix + "-over.png")))
            opps = page.evaluate("() => window.__adOpps.slice()")
            check("%s %s ad_opportunity(gameover)" % (name, gid),
                  any(d.get("game") == gid and d.get("when") == "gameover" for d in opps), opps)
            ad1 = page.evaluate("h => document.querySelector('#pFrame').contentWindow[h].adInfo", hook)
            check("%s %s adInfo count 1" % (name, gid), ad1 and ad1.get("count") == 1, ad1)

            b = page.evaluate(BTN_JS, {"h": hook, "which": "over"})
            check("%s %s over share button" % (name, gid),
                  bool(b) and b["text"] == "Share score" and b["oneLine"] and b["inView"]
                  and b["h"] >= 40 and b["ws"] == "nowrap" and not b["overlap"] and not b["rowTopOff"], b)
            pt = page.evaluate(CLICK_PT, {"h": hook, "which": "over"})
            if pt:
                if touch:
                    page.touchscreen.tap(pt["x"], pt["y"])
                else:
                    page.mouse.click(pt["x"], pt["y"])
                page.wait_for_timeout(350)
            after = page.evaluate(AFTER_CLICK, {"h": hook, "which": "over"})
            page.screenshot(path=str(SHOTS / (prefix + "-over-copied.png")))
            txt = (after.get("share") or {}).get("text") or ""
            check("%s %s share click feedback 'Copied!'" % (name, gid), after.get("text") == "Copied!", after.get("text"))
            check("%s %s share text has score/stage/link" % (name, gid),
                  (after.get("share") or {}).get("count", 0) >= 1 and LINK in txt and "Stage" in txt and "pts" in txt,
                  txt)
            check("%s %s no hscroll on result screen" % (name, gid),
                  after["overflow"]["sw"] <= after["overflow"]["iw"] + 1, after["overflow"])

            # ---- cooldown: a second result screen inside 60 s must NOT ask again ----
            page.evaluate("h => { const w = document.querySelector('#pFrame').contentWindow; w[h].start(1); }", hook)
            page.wait_for_timeout(600)
            page.evaluate("h => { const w = document.querySelector('#pFrame').contentWindow; w[h].forceOver(); }", hook)
            page.wait_for_function(WAIT_OVER, arg=hook, timeout=15000)
            page.wait_for_timeout(350)
            opps2 = page.evaluate("() => window.__adOpps.slice()")
            ad2 = page.evaluate("h => document.querySelector('#pFrame').contentWindow[h].adInfo", hook)
            check("%s %s ad cooldown suppresses second request" % (name, gid),
                  len(opps2) == 1 and ad2.get("count") == 1, {"opps": len(opps2), "ad": ad2})

            # ---- stage clear ----
            page.evaluate("h => { const w = document.querySelector('#pFrame').contentWindow; w[h].start(1); }", hook)
            page.wait_for_timeout(600)
            page.evaluate("h => { const w = document.querySelector('#pFrame').contentWindow; w[h].forceClear(); }", hook)
            page.wait_for_function(WAIT_CLEAR, arg=hook, timeout=15000)
            page.wait_for_timeout(350)
            page.screenshot(path=str(SHOTS / (prefix + "-clear.png")))
            cb = page.evaluate(BTN_JS, {"h": hook, "which": "clear"})
            check("%s %s clear share button" % (name, gid),
                  bool(cb) and cb["text"] == "Share score" and cb["oneLine"] and cb["inView"]
                  and cb["h"] >= 40 and cb["ws"] == "nowrap" and not cb["overlap"] and not cb["rowTopOff"], cb)
            pt = page.evaluate(CLICK_PT, {"h": hook, "which": "clear"})
            if pt:
                if touch:
                    page.touchscreen.tap(pt["x"], pt["y"])
                else:
                    page.mouse.click(pt["x"], pt["y"])
                page.wait_for_timeout(350)
            cafter = page.evaluate(AFTER_CLICK, {"h": hook, "which": "clear"})
            ctxt = (cafter.get("share") or {}).get("text") or ""
            check("%s %s clear share click feedback" % (name, gid), cafter.get("text") == "Copied!", cafter.get("text"))
            check("%s %s clear share text has score/stage/link" % (name, gid),
                  (cafter.get("share") or {}).get("count", 0) >= 2 and LINK in ctxt and "Stage" in ctxt and "pts" in ctxt, ctxt)
            check("%s %s no hscroll on clear screen" % (name, gid),
                  cafter["overflow"]["sw"] <= cafter["overflow"]["iw"] + 1, cafter["overflow"])
            check("%s %s console/page errors 0" % (name, gid), not errs, errs[:3])
        except Exception as exc:  # one broken game must not hide the others
            check("%s %s crashed" % (name, gid), False, repr(exc)[:240])
        page.close()
    ctx.close()


def ko_check(browser, base, name="ko"):
    """Korean labels: '점수 공유' → '복사됨'."""
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    try:
        page.goto(base + "/index.html", wait_until="load")
        page.wait_for_timeout(400)
        page.evaluate("() => window.__PORTAL.setLang('ko')")
        page.evaluate("() => window.__PORTAL.open('core-breaker')")
        page.wait_for_function("() => { const w = document.querySelector('#pFrame').contentWindow; return !!(w && w.__CB); }", timeout=12000)
        page.wait_for_timeout(700)
        page.evaluate("() => { const w = document.querySelector('#pFrame').contentWindow; if (w.__CB.state.screen === 'play') w.__CB.forceClear(); }")
        page.wait_for_function(WAIT_CLEAR, arg="__CB", timeout=12000)
        page.wait_for_timeout(300)
        page.screenshot(path=str(SHOTS / ("v19-%s-%s-ko-clear.png" % (TAG, name))))
        b = page.evaluate(BTN_JS, {"h": "__CB", "which": "clear"})
        page.evaluate("() => window.__PORTAL.setLang('en')")
        check("%s core-breaker KO share label" % name, bool(b) and b["text"] == "점수 공유" and b["oneLine"] and not b["overlap"], b)
    except Exception as exc:
        check("%s ko crashed" % name, False, repr(exc)[:200])
    page.close()
    ctx.close()


def fallback_check(browser, base):
    """Pickle mini-app webview: no share sheet, no clipboard → the share text is shown selectable (long-press copy)."""
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx.add_init_script("""try{ Object.defineProperty(navigator, 'clipboard', { value: undefined, configurable: true }); }catch(e){}
      try{ Object.defineProperty(navigator, 'share', { value: undefined, configurable: true }); }catch(e){}
      try{ document.execCommand = function(){ return false; }; }catch(e){}""")
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append(str(e)))
    try:
        page.goto(base + "/index.html", wait_until="load")
        page.wait_for_timeout(400)
        page.evaluate("() => window.__PORTAL.open('core-breaker')")
        page.wait_for_function("() => { const w = document.querySelector('#pFrame').contentWindow; return !!(w && w.__CB); }", timeout=12000)
        page.wait_for_timeout(700)
        page.evaluate("() => { const w = document.querySelector('#pFrame').contentWindow; if (w.__CB.state.screen !== 'play') w.__CB.start(1); }")
        page.wait_for_timeout(600)
        page.evaluate("() => { const w = document.querySelector('#pFrame').contentWindow; w.__CB.forceOver(); }")
        page.wait_for_function(WAIT_OVER, arg="__CB", timeout=12000)
        page.wait_for_timeout(350)
        pt = page.evaluate(CLICK_PT, {"h": "__CB", "which": "over"})
        page.touchscreen.tap(pt["x"], pt["y"])
        page.wait_for_timeout(400)
        box = page.evaluate("""() => { const w = document.querySelector('#pFrame').contentWindow; const b = w.document.getElementById('shareBox');
            if (!b) return null; const r = b.getBoundingClientRect(); const s = b.querySelector('span');
            return { on: b.classList.contains('on'), text: s ? s.textContent : '', us: s ? w.getComputedStyle(s).userSelect : null,
              inView: r.top >= 0 && r.bottom <= w.innerHeight + 1 && r.left >= 0 && r.right <= w.innerWidth + 1 }; }""")
        page.screenshot(path=str(SHOTS / ("v19-%s-fallback-noclipboard.png" % TAG)))
        check("fallback share text box when clipboard is blocked",
              bool(box) and box["on"] and LINK in box["text"] and box["us"] == "text" and box["inView"], box)
        check("fallback console errors 0", not errs, errs[:3])
    except Exception as exc:
        check("fallback crashed", False, repr(exc)[:200])
    page.close()
    ctx.close()


def main():
    server = None
    base = URL
    if not base:
        port = free_port()
        server = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
                                  cwd=str(SITE), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1.0)
        base = "http://127.0.0.1:%d" % port
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--enable-unsafe-swiftshader"])
            run_viewport(br, base, "desktop1280", 1280, 800, False, False)
            run_viewport(br, base, "mobile390", 390, 844, True, True)
            ko_check(br, base)
            fallback_check(br, base)
            br.close()
    finally:
        if server:
            server.terminate()
    failed = [c for c in results["checks"] if not c["ok"]]
    results["summary"] = {"passed": len(results["checks"]) - len(failed), "failed": len(failed)}
    out = SHOTS / ("share-ad-check-%s.json" % TAG)
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n%d passed, %d failed · %s" % (results["summary"]["passed"], len(failed), out))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
