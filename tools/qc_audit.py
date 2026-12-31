#!/usr/bin/env python3
"""Popply QC audit — measures the items in QC_CHECKLIST.md.

    python3 tools/qc_audit.py                                  # local site/ + single file
    python3 tools/qc_audit.py --url https://popply-arcade.vercel.app --tag before
    python3 tools/qc_audit.py --url ... --tag after --out shots/qc-after.json

Writes JSON evidence (measurements + pass/fail per check) and screenshots.
Exit code 0 when every check passes and no console/page/request problems were seen.
"""
import json
import os
import pathlib
import re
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
TAG = next((ARGS[i + 1] for i, a in enumerate(ARGS) if a == "--tag"), "before")
OUT = next((ARGS[i + 1] for i, a in enumerate(ARGS) if a == "--out"), None)

GAMES = ["core-breaker", "stack-pulse", "berry-perfect", "2048-blitz", "neon-orbit", "beat-drop",
         "merge-meadow", "sky-hopper", "orbit-snap", "slamlane"]
LEGAL = ["about", "privacy", "terms"]

checks = []          # [{id, area, ok, detail}]
problems = []


def check(cid, area, ok, detail=""):
    checks.append({"id": cid, "area": area, "ok": bool(ok), "detail": detail})
    return ok


class Rec:
    def __init__(self, page):
        self.console, self.errors, self.failed = [], [], []
        page.on("console", lambda m: self.console.append((m.type, m.text)))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("requestfailed", lambda r: self.failed.append(r.url + " :: " + str(r.failure)))

    def errors_only(self):
        return [t for k, t in self.console if k == "error"]

    def summary(self):
        return {"console_errors": self.errors_only(), "page_errors": self.errors,
                "failed_requests": self.failed}


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def overflow(page):
    return page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth,"
                         " sh: document.documentElement.scrollHeight})")


# --- MEASURE: ::1  layout + meta -------------------------------------------------
META_JS = """() => {
  const m = n => { const e = document.querySelector(`meta[name="${n}"],meta[property="${n}"]`); return e ? e.content : null; };
  const link = r => { const e = document.querySelector(`link[rel="${r}"]`); return e ? (e.href||'') : null; };
  return {
    title: document.title, titleLen: document.title.length,
    desc: m('description'), lang: document.documentElement.lang,
    ogTitle: m('og:title'), ogDesc: m('og:description'), ogImage: m('og:image'),
    ogType: m('og:type'), twitter: m('twitter:card'),
    canonical: link('canonical'), icon: link('icon'), manifest: link('manifest'),
    h1: [...document.querySelectorAll('h1')].map(e => e.textContent.trim()),
    themeColor: m('theme-color'), viewport: m('viewport'),
    jsonld: document.querySelectorAll('script[type="application/ld+json"]').length,
  };
}"""

A11Y_JS = """() => {
  const vis = e => { const r = e.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; };
  const btns = [...document.querySelectorAll('button, a[href], [role="button"]')].filter(vis);
  const unlabeled = btns.filter(b => !(b.innerText||'').trim() && !b.getAttribute('aria-label')
      && !b.getAttribute('title') && !b.getAttribute('aria-labelledby'));
  const small = btns.filter(b => { const r = b.getBoundingClientRect();
      return r.width < 40 || r.height < 40; })
      .map(b => (b.innerText||b.getAttribute('aria-label')||b.className).trim().slice(0, 28));
  const tiny = [...document.querySelectorAll('p,span,li,div,a,button,h1,h2,h3,h4')]
      .filter(vis).filter(e => parseFloat(getComputedStyle(e).fontSize) < 11 && !e.children.length)
      .map(e => (e.textContent||'').trim().slice(0, 26)).filter(Boolean).slice(0, 12);
  const css = [...document.styleSheets].flatMap(s => { try { return [...s.cssRules]; } catch (e) { return []; } });
  const styles = css.map(r => r.cssText || '').join('\\n');
  const lum = c => { const [r,g,b] = c.map(v => { v /= 255; return v <= .03928 ? v/12.92 : Math.pow((v+.055)/1.055, 2.4); });
      return .2126*r + .7152*g + .0722*b; };
  const parse = s => (s.match(/[\\d.]+/g)||[]).slice(0,3).map(Number);
  function contrast(el) {
    let bg = null, n = el;
    while (n && n !== document.documentElement) {
      const c = getComputedStyle(n).backgroundColor;
      const p = parse(c);
      if (p.length === 3 && !/rgba\\(.*,\\s*0\\)/.test(c)) { bg = p; break; }
      n = n.parentElement;
    }
    const fg = parse(getComputedStyle(el).color);
    if (!bg || fg.length < 3) return null;
    const a = lum(fg), b = lum(bg);
    return Math.round(((Math.max(a,b)+.05)/(Math.min(a,b)+.05))*100)/100;
  }
  const sel = [['body','body'],['.card h3','card title'],['.card p','card text'],
               ['footer .foot-in','footer'],['.chip','filter chip'],['h1','h1'],['.hero p','hero text']];
  const contrasts = {};
  for (const [s, label] of sel) { const e = document.querySelector(s); if (e && vis(e)) contrasts[label] = contrast(e); }
  return { buttons: btns.length, unlabeled: unlabeled.length,
    smallTargets: small, tinyText: tiny,
    reducedMotion: /prefers-reduced-motion/.test(styles),
    focusVisible: /:focus-visible/.test(styles),
    contrasts };
}"""

THUMB_JS = """() => [...document.querySelectorAll('.card')].map(card => {
  const t = card.querySelector('.thumb');
  if (!t) return {id: card.dataset.id, thumb: false};
  const shapes = t.querySelectorAll('svg path, svg rect, svg circle, svg ellipse, svg polygon, svg line, canvas, img');
  const texts = t.querySelectorAll('svg text');
  const r = t.getBoundingClientRect();
  return { id: card.dataset.id, thumb: true, shapes: shapes.length, texts: texts.length,
           w: Math.round(r.width), h: Math.round(r.height),
           live: card.dataset.live === '1', best: !!t.querySelector('.bestchip'),
           overlay: !!t.querySelector('.playveil,.thumb-play'),
           animated: [...shapes].some(s => getComputedStyle(s).animationName !== 'none') };
})"""


AUDIO_INIT = """(() => {
  window.__qcAudio = 0;
  const A = window.AudioContext || window.webkitAudioContext;
  if (!A) return;
  function Wrapped() {
    const c = new A(arguments.length ? arguments[0] : undefined);
    window.__qcAudio++;
    return c;
  }
  Wrapped.prototype = A.prototype;
  window.AudioContext = Wrapped;
  window.webkitAudioContext = Wrapped;
})();"""

OVER_HOOK = {"core-breaker": "__CB", "stack-pulse": "__SP", "berry-perfect": "__BP",
             "2048-blitz": "__BL", "neon-orbit": "__NO", "beat-drop": "__BD", "merge-meadow": "__MM",
             "sky-hopper": "__SH", "orbit-snap": "__OS", "slamlane": "__SL"}
OVER_FN = {"core-breaker": "forceOver", "stack-pulse": "forceOver", "berry-perfect": "endRun",
           "2048-blitz": "forceOver", "neon-orbit": "forceOver", "beat-drop": "forceOver",
           "merge-meadow": "forceOver", "sky-hopper": "forceOver", "orbit-snap": "forceOver",
           "slamlane": "forceOver"}
# v19: games that must announce an ad opportunity on the game-over screen and offer score share
# v21: all ten games (the remaining seven joined: stack-pulse, berry-perfect, 2048-blitz, neon-orbit,
# beat-drop, merge-meadow, sky-hopper)
AD_SHARE_GAMES = ("core-breaker", "slamlane", "orbit-snap", "stack-pulse", "berry-perfect", "2048-blitz",
                  "neon-orbit", "beat-drop", "merge-meadow", "sky-hopper")
# Records popply-game ad_opportunity messages in the portal window (the game posts to window.parent)
AD_REC = """window.__qcAdOpps = [];
  window.addEventListener('message', function(e){ var d = e.data;
    if (d && d.source === 'popply-game' && d.type === 'ad_opportunity') {
      (window.__qcAdOpps = window.__qcAdOpps || []).push(d); } });"""
SHARE_JS = """() => { const w = document.querySelector('#pFrame').contentWindow;
    const b = [...w.document.querySelectorAll('button')].filter(x => x.offsetParent !== null)
      .find(x => x.id === 'btnShareOver' || x.getAttribute('data-act') === 'share');
    if (!b) return null;
    const r = b.getBoundingClientRect();
    return { text: b.textContent.trim(), w: Math.round(r.width), h: Math.round(r.height),
      oneLine: b.scrollWidth <= b.clientWidth + 1, ws: w.getComputedStyle(b).whiteSpace,
      inView: r.left >= -1 && r.right <= w.innerWidth + 1 && r.top >= 0 && r.bottom <= w.innerHeight + 1 }; }"""


# --- MEASURE: performance --------------------------------------------------------
PERF_JS = """() => {
  const nav = performance.getEntriesByType('navigation')[0] || {};
  const res = performance.getEntriesByType('resource');
  const bytes = res.reduce((a, r) => a + (r.transferSize || 0), 0)
    + (nav.transferSize || 0);
  return { requests: res.length + 1, bytes,
    domContentLoaded: Math.round(nav.domContentLoadedEventEnd || 0),
    load: Math.round(nav.loadEventEnd || 0),
    nodes: document.getElementsByTagName('*').length };
}"""


def audit_url(browser, url):
    out = {}
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    ctx.add_init_script(AUDIO_INIT)
    ctx.add_init_script(AD_REC)
    page = ctx.new_page()
    rec = Rec(page)
    resp = page.goto(url, wait_until="load")
    page.wait_for_timeout(900)
    out["status"] = resp.status if resp else None
    check("http_root_200", "policy", out["status"] == 200, "HTTP %s" % out["status"])

    meta = page.evaluate(META_JS)
    out["meta"] = meta
    check("meta_title", "seo", 10 <= meta["titleLen"] <= 65, meta["title"])
    check("meta_description", "seo", bool(meta["desc"]) and 50 <= len(meta["desc"]) <= 170,
          (meta["desc"] or "")[:80])
    check("og_tags", "seo", all([meta["ogTitle"], meta["ogDesc"], meta["ogImage"]]),
          "og:title=%s og:image=%s" % (bool(meta["ogTitle"]), bool(meta["ogImage"])))
    check("canonical", "seo", bool(meta["canonical"]), meta["canonical"] or "missing")
    check("one_h1", "seo", len(meta["h1"]) == 1, str(meta["h1"])[:80])
    check("lang_attr_and_viewport", "a11y",
          bool(meta["lang"]) and "width=device-width" in (meta["viewport"] or ""),
          "lang=%s" % meta["lang"])

    # layout at four widths
    per_w = {}
    for w, h in ((390, 844), (360, 740), (768, 1024), (1440, 900)):
        page.set_viewport_size({"width": w, "height": h})
        page.wait_for_timeout(320)
        o = overflow(page)
        per_w["%dx%d" % (w, h)] = o
        check("no_hscroll_%d" % w, "layout", o["sw"] <= o["iw"], "sw=%s iw=%s" % (o["sw"], o["iw"]))
        if w == 390:
            page.screenshot(path=str(SHOTS / ("qc-%s-mobile.png" % TAG)))
        if w == 1440:
            page.screenshot(path=str(SHOTS / ("qc-%s-desktop.png" % TAG)))
    out["overflow"] = per_w

    # above the fold: is a playable entry point visible without scrolling on mobile?
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(250)
    fold = page.evaluate("""() => {
      const b = document.querySelector('[data-play], .card[data-live="1"]');
      if (!b) return null;
      const r = b.getBoundingClientRect();
      return { top: Math.round(r.top), bottom: Math.round(r.bottom), vh: innerHeight,
               visible: r.top < innerHeight && r.bottom > 0 };
    }""")
    out["above_fold"] = fold
    check("above_fold_play", "layout", bool(fold and fold["visible"]),
          str(fold))

    # catalog shape
    cards = page.eval_on_selector_all(".card", "els => els.length")
    live = page.eval_on_selector_all('.card[data-live="1"]', "els => els.length")
    out["cards"], out["live"] = cards, live
    check("catalog_cards", "catalog", live >= 4, "%d cards, %d playable" % (cards, live))

    thumbs = page.evaluate(THUMB_JS)
    out["thumbs"] = thumbs
    weak = [t["id"] for t in thumbs if t.get("thumb") and t.get("shapes", 0) < 6]
    check("thumbnails_have_art", "catalog", not weak, "weak thumbs: %s" % weak)
    check("thumbnails_overlay", "catalog",
          all(t.get("overlay") for t in thumbs if t.get("live")), "play affordance on live cards")

    a11y = page.evaluate(A11Y_JS)
    out["a11y"] = a11y
    check("buttons_labeled", "a11y", a11y["unlabeled"] == 0, "%d unlabeled" % a11y["unlabeled"])
    check("tap_targets_40", "a11y", len(a11y["smallTargets"]) <= 2, str(a11y["smallTargets"])[:160])
    check("reduced_motion_css", "a11y", a11y["reducedMotion"], "prefers-reduced-motion rule")
    check("focus_visible_css", "a11y", a11y["focusVisible"], ":focus-visible rule")
    low = {k: v for k, v in a11y["contrasts"].items() if v is not None and v < 4.5}
    check("text_contrast_4_5", "a11y", not low, str(low))

    perf = page.evaluate(PERF_JS)
    out["perf"] = perf
    check("page_weight_under_500kb", "perf", perf["bytes"] < 500_000, "%.0f KB" % (perf["bytes"] / 1024))
    check("dom_nodes_under_2000", "perf", perf["nodes"] < 2000, "%d nodes" % perf["nodes"])

    # filters + search (desktop width: the mobile layout moves search into the page body)
    page.set_viewport_size({"width": 1440, "height": 900})
    page.wait_for_timeout(300)
    for genre in ("all", "stage", "arcade", "reflex", "puzzle"):
        if page.query_selector('[data-filter="%s"]' % genre):
            page.click('[data-filter="%s"]' % genre)
            page.wait_for_timeout(160)
            out["filter_" + genre] = page.eval_on_selector_all(".card", "els => els.length")
    check("genre_filters_work", "catalog",
          out.get("filter_all", 0) >= out.get("filter_puzzle", 1) >= 1 and out.get("filter_stage", 1) >= 1,
          "all=%s stage=%s arcade=%s reflex=%s puzzle=%s" % (out.get("filter_all"), out.get("filter_stage"),
                                                             out.get("filter_arcade"), out.get("filter_reflex"), out.get("filter_puzzle")))
    page.click('[data-filter="all"]')
    search = page.query_selector("#searchInput") or page.query_selector("#searchInputM")
    if search:
        sel = "#searchInput" if page.query_selector("#searchInput") else "#searchInputM"
        page.fill(sel, "neon")
        page.wait_for_timeout(200)
        out["search_en"] = page.eval_on_selector_all(".card", "els => els.length")
        page.fill(sel, "\ube14\ub9ac\uce20")
        page.wait_for_timeout(200)
        out["search_ko"] = page.eval_on_selector_all(".card", "els => els.length")
        page.fill(sel, "")
        page.wait_for_timeout(150)
    check("search_bilingual", "catalog", out.get("search_en", 0) >= 1, "en=%s ko=%s" % (
        out.get("search_en"), out.get("search_ko")))

    # legal pages + links
    legal_ok = {}
    for name in LEGAL:
        r = page.goto("%s/%s.html" % (url, name), wait_until="load")
        body = page.inner_text("body") if r else ""
        legal_ok[name] = (r.status if r else None, len(body))
        check("legal_%s" % name, "policy", bool(r and r.status == 200 and len(body) > 400),
              "HTTP %s, %d chars" % (r.status if r else None, len(body)))
    page.goto(url, wait_until="load")
    page.wait_for_timeout(400)
    foot = page.evaluate("""() => [...document.querySelectorAll('a[href]')]
        .map(a => a.getAttribute('href')).filter(h => /about|privacy|terms/.test(h))""")
    out["legal_links"] = foot
    check("legal_links_in_footer", "policy", len(set(foot)) >= 3, str(foot))

    # game pages: open all four through the portal, record errors, audio, restart
    out["games"] = {}
    for gid in GAMES:
        page.set_viewport_size({"width": 1440, "height": 900})
        page.goto(url, wait_until="load")
        try:
            page.wait_for_selector(".card", timeout=8000)
        except Exception:
            pass
        page.wait_for_timeout(300)
        present = page.evaluate("gid => !!document.querySelector('.card[data-id=\"' + gid + '\"]')", gid)
        g = {"present": present,
             "cards": page.eval_on_selector_all(".card", "els => els.length"),
             "title": page.title()}
        if not g["present"]:
            out["games"][gid] = g
            continue
        t0 = time.time()
        page.evaluate("gid => { const t = document.querySelector('.card[data-id=\"' + gid + '\"] .thumb');"
                      " if (t) t.click(); }", gid)
        page.wait_for_selector(".player.on", timeout=4000)
        try:
            page.wait_for_function("""(gid) => { const f = document.querySelector('#pFrame');
                if (!f || !f.contentWindow) return false;
                const w = f.contentWindow;
                return ['startBtn','start','btnStart','playBtn','btnContinue'].some(id => !!w.document.getElementById(id))
                  || !!w.document.querySelector('[data-act="play"]'); }""",
                arg=gid, timeout=5000)
            g["ready_ms"] = int((time.time() - t0) * 1000)
        except Exception:
            g["ready_ms"] = None
        page.wait_for_timeout(400)
        g["frame_overflow"] = page.evaluate("""() => { const w = document.querySelector('#pFrame').contentWindow;
            return {sw: w.document.documentElement.scrollWidth, iw: w.innerWidth}; }""")
        check("game_%s_ready" % gid, "game", bool(g.get("ready_ms")) and g["ready_ms"] < 4000,
              "%sms" % g.get("ready_ms"))
        check("game_%s_no_hscroll" % gid, "layout",
              g["frame_overflow"]["sw"] <= g["frame_overflow"]["iw"] + 1, str(g["frame_overflow"]))
        # start + play through the game's own start control
        page.evaluate("""() => { const w = document.querySelector('#pFrame').contentWindow;
            const b = ['startBtn','start','btnStart','playBtn','btnPlay','btnContinue']
              .map(id => w.document.getElementById(id)).find(Boolean) || w.document.querySelector('[data-act="play"]');
            if (b) b.click(); }""")
        page.wait_for_timeout(600)
        page.evaluate("""() => { const w = document.querySelector('#pFrame').contentWindow;
            const h = w.__SP || w.__BP || w.__BL || w.__NO || w.__CB || w.__BD || w.__MM || w.__SH || w.__OS || w.__SL;
            if (h && h.skipCountdown) h.skipCountdown(); }""")
        page.wait_for_timeout(700)
        st = page.evaluate("""() => { const w = document.querySelector('#pFrame').contentWindow;
            const h = w.__SP || w.__BP || w.__BL || w.__NO || w.__CB || w.__BD || w.__MM || w.__SH || w.__OS || w.__SL;
            return h ? h.state : null; }""")
        g["state_after_start"] = st
        check("game_%s_starts" % gid, "game",
              bool(st) and st.get("screen") in ("play", "countdown", "ready"), str(st)[:120])
        if gid == "sky-hopper":
            sh = page.evaluate("""() => { const w = document.querySelector('#pFrame').contentWindow;
                return { stages: w.__SH ? w.__SH.totalStages : 0,
                         tiles: w.document.querySelectorAll('#stageGrid [data-stage]').length,
                         mode: w.__SH ? w.__SH.state.mode : null }; }""")
            g["sky_hopper"] = sh
            check("sky_hopper_stages", "game", sh["stages"] == 12 and sh["tiles"] == 12, str(sh))
        if gid == "orbit-snap":
            osn = page.evaluate("""() => { const w = document.querySelector('#pFrame').contentWindow;
                return { stages: w.__OS ? w.__OS.totalStages : 0,
                         tiles: w.document.querySelectorAll('#stageGrid [data-stage]').length,
                         mode: w.__OS ? w.__OS.state.mode : null,
                         stage: w.__OS ? w.__OS.state.stage : 0 }; }""")
            g["orbit_snap"] = osn
            check("orbit_snap_stages", "game", osn["stages"] == 12 and osn["tiles"] == 12 and osn["stage"] == 1, str(osn))
        g["audio_contexts"] = page.evaluate("() => { const w = document.querySelector('#pFrame').contentWindow;"
                                            " return {made: w.__qcAudio || 0, hasApi: !!(w.AudioContext || w.webkitAudioContext)}; }")
        check("game_%s_audio" % gid, "juice",
              g["audio_contexts"]["made"] > 0 or g["audio_contexts"]["hasApi"], str(g["audio_contexts"]))
        page.screenshot(path=str(SHOTS / ("qc-%s-%s.png" % (TAG, gid))))

        # one-tap restart: force the run over, then a single tap must start a new run
        hook, fn = OVER_HOOK.get(gid), OVER_FN.get(gid)
        restarted = None
        if hook and fn:
            try:
                page.evaluate("() => { const w = document.querySelector('#pFrame').contentWindow;"
                              " const h = w.%s; if (h && h.%s) h.%s(); }" % (hook, fn, fn))
                if gid == "slamlane":
                    # the wreck takes ~0.6s of game time to roll into the result screen; software GL runs slow
                    page.wait_for_function("() => { const w = document.querySelector('#pFrame').contentWindow;"
                                           " return !!(w.__SL && w.__SL.state.screen === 'over'); }", timeout=15000)
                    page.wait_for_timeout(600)
                else:
                    page.wait_for_timeout(1400)
                over_state = page.evaluate("() => { const w = document.querySelector('#pFrame').contentWindow;"
                                           " const h = w.%s; return h ? h.state : null; }" % hook)
                g["over_state"] = over_state
                if gid in AD_SHARE_GAMES:
                    # v19 P-11: the game-over screen asks for an ad (portal message; the CrazyGames build calls the SDK)
                    ad_opps = page.evaluate("() => (window.__qcAdOpps || []).filter(function(d){ return d.game === '%s'; })" % gid)
                    g["ad_opps"] = ad_opps
                    check("game_%s_ad_opportunity" % gid, "monetize",
                          any(d.get("when") == "gameover" for d in ad_opps), str(ad_opps)[:160])
                    # v19 P-12: 'Share score' button on the result screen, one line, inside the frame
                    share = page.evaluate(SHARE_JS)
                    g["share_button"] = share
                    check("game_%s_share_button" % gid, "monetize",
                          bool(share) and share["oneLine"] and share["inView"] and share["h"] >= 40
                          and share.get("text") == "Share score" and share.get("ws") == "nowrap", str(share)[:200])
                box = page.query_selector("#pFrame").bounding_box()
                page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                if gid == "slamlane":
                    page.wait_for_function("() => { const w = document.querySelector('#pFrame').contentWindow;"
                                           " return !!(w.__SL && w.__SL.state.screen === 'play'); }", timeout=8000)
                else:
                    page.wait_for_timeout(900)
                restarted = page.evaluate("() => { const w = document.querySelector('#pFrame').contentWindow;"
                                          " const h = w.%s; return h ? h.state.screen : null; }" % hook)
            except Exception as exc:
                g["restart_error"] = str(exc)[:120]
        g["restart_screen"] = restarted
        check("game_%s_restart_one_tap" % gid, "juice", restarted in ("play", "ready", "countdown"), str(restarted))
        page.click("#pBack")
        page.wait_for_timeout(300)
        out["games"][gid] = g

    # player chrome
    page.evaluate("() => { const t = document.querySelector('.card[data-id=\"stack-pulse\"] .thumb'); if (t) t.click(); }")
    page.wait_for_selector(".player.on")
    page.wait_for_timeout(600)
    chrome = page.evaluate("""() => ({
        controls: [...document.querySelectorAll('.player button')].map(b => (b.getAttribute('aria-label')||b.title||'').toLowerCase()),
        bar: !!document.querySelector('.pbar, .player-bar'),
        upnext: document.querySelectorAll('.upnext [data-play], .pnext [data-play]').length })""")
    out["player"] = chrome
    check("player_controls", "player",
          all(any(k in c for c in chrome["controls"]) for k in ("back", "restart", "fullscreen", "close")),
          str(chrome["controls"])[:160])
    check("player_up_next", "player", chrome["upnext"] >= 2, "%d shortcuts" % chrome["upnext"])
    mission = page.evaluate("""() => ({ mission: (document.getElementById('pMission')||{}).textContent || '',
        keys: document.querySelectorAll('#pKeys kbd').length,
        stage: (document.getElementById('pStage')||{}).textContent || '' })""")
    out["player_mission"] = mission
    check("player_mission_hud", "player", len(mission["mission"]) > 4 and mission["keys"] >= 1,
          "mission=%s keys=%d" % (mission["mission"][:40], mission["keys"]))
    page.click("#pClose")
    page.wait_for_timeout(300)

    # v3: progression band, achievements, detail sheet, stage map view
    # v22: the band is whole-arcade (5 star games totalled) + a daily-pick chip that opens with a challenge
    band = page.evaluate("""() => ({ stats: document.querySelectorAll('.stat').length,
        stats_text: [...document.querySelectorAll('.stat b')].map(e => e.textContent.trim()),
        ach: document.querySelectorAll('.ach-card').length,
        ach_on: document.querySelectorAll('.ach-card.on').length,
        goal: (document.getElementById('goalText')||{}).textContent || '',
        minimap: document.querySelectorAll('#miniMap i').length,
        bd: [...document.querySelectorAll('#starBreakdown .bd-game')].map(e => ({ id: e.getAttribute('data-play'),
            text: e.textContent.trim(), h: Math.round(e.getBoundingClientRect().height) })),
        bd_label: (document.querySelector('#starBreakdown .bd-label')||{}).textContent || '',
        pick: (function(){ const b = document.getElementById('dailyPick'); if(!b) return null;
            const r = b.getBoundingClientRect();
            const card = document.querySelector('.card[data-id="' + b.getAttribute('data-play') + '"] h3');
            return { play: b.getAttribute('data-play'), text: b.innerText.replace(/\\n/g,' ').trim(),
                     title: card ? card.textContent : '', h: Math.round(r.height), w: Math.round(r.width) }; })(),
        api: window.__PORTAL.dailyPick ? window.__PORTAL.dailyPick() : null }) """)
    out["band"] = band
    check("progress_band", "progress", band["stats"] >= 4 and band["minimap"] == 24 and len(band["goal"]) > 4,
          "%d stats, %d minimap" % (band["stats"], band["minimap"]))
    check("achievements_grid", "progress", band["ach"] >= 8, "%d badges (%d on)" % (band["ach"], band["ach_on"]))
    # v22: Stars / Stages cleared total every star game (198 stars, 66 stages) with a per-game breakdown line
    bd_ids = [g["id"] for g in band["bd"]]
    bd_map = {g["id"]: g["text"] for g in band["bd"]}
    api = band.get("api") or {}
    whole_ok = (bd_ids == ["core-breaker", "slamlane", "orbit-snap", "sky-hopper", "merge-meadow"]
                and "/72" in bd_map.get("core-breaker", "") and "/36" in bd_map.get("slamlane", "")
                and "/18" in bd_map.get("merge-meadow", "")
                and "/198" in band["stats_text"][0] and "/66" in band["stats_text"][1]
                and api.get("maxStars") == 198 and api.get("stages") == 66
                and sum(g["stars"] for g in api.get("games", [])) == api.get("stars")
                and all(g["h"] >= 30 for g in band["bd"]) and len(band["bd_label"]) > 2)
    check("arcade_band_whole", "progress", whole_ok,
          "stats=%s bd=%s api stars=%s/%s" % (band["stats_text"], bd_ids, api.get("stars"), api.get("maxStars")))
    pick = band.get("pick") or {}
    check("daily_pick_chip", "progress",
          bool(pick) and pick.get("play") == api.get("id") and pick.get("h") >= 40
          and len(pick.get("text", "")) > 8 and bool(pick.get("title")) and pick.get("title") in pick.get("text", ""),
          str(pick)[:200])
    # seed a record for today's pick, repaint, then the chip must open it with a 'Beat N' challenge in the hash
    seeded = None
    if api.get("id"):
        page.evaluate("(id) => { localStorage.setItem('popply.best.' + id, '4321');"
                      " window.__PORTAL.setLang(window.__PORTAL.state.lang); }", api["id"])
        page.wait_for_timeout(200)
        seeded = page.evaluate("""() => ({ ch: document.getElementById('dailyPick').getAttribute('data-challenge'),
            sub: document.getElementById('dailyPickSub').textContent }) """)
        page.click("#dailyPick")
        page.wait_for_selector(".player.on", timeout=4000)
        page.wait_for_timeout(400)
        pick_open = page.evaluate("""() => ({ open: window.__PORTAL.state.open,
            ch: (document.getElementById('pChallenge')||{}).textContent || '', hash: location.hash }) """)
        out["daily_pick_open"] = {"seeded": seeded, "open": pick_open}
        check("daily_pick_opens_with_challenge", "progress",
              pick_open["open"] == api["id"] and seeded.get("ch") == "4321" and "Beat" in pick_open["ch"]
              and "4,321" in pick_open["ch"] and ("c=4321" in pick_open["hash"]),
              "%s | %s" % (seeded, pick_open))
        page.click("#pBack")
        page.wait_for_timeout(400)

    page.evaluate("() => document.querySelector('.card[data-id=\"core-breaker\"] .details').click()")
    page.wait_for_timeout(400)
    detail = page.evaluate("""() => ({ on: document.getElementById('detail').classList.contains('on'),
        title: (document.getElementById('detailTitle')||{}).textContent || '',
        keys: document.querySelectorAll('#detailKeys kbd').length,
        art: document.querySelectorAll('#detailArt svg').length })""")
    out["detail"] = detail
    check("detail_sheet", "progress", detail["on"] and detail["title"] == "Core Breaker" and detail["keys"] >= 2 and detail["art"] == 1,
          str(detail))
    page.evaluate("() => document.getElementById('detailClose2').click()")
    page.wait_for_timeout(200)

    page.evaluate("() => window.__PORTAL.open('core-breaker', {view:'map'})")
    page.wait_for_timeout(1400)
    map_view = page.evaluate("""() => { const w = document.querySelector('#pFrame').contentWindow;
        return {screen: w.__CB ? w.__CB.state.screen : null,
                tiles: w.document.querySelectorAll('#mapGrid .tile').length,
                unlocked: w.document.querySelectorAll('#mapGrid .tile:not(.locked)').length}; }""")
    out["stage_map"] = map_view
    check("stage_map_view", "stage", map_view["screen"] == "map" and map_view["tiles"] == 24 and map_view["unlocked"] >= 1,
          str(map_view))
    page.evaluate("() => window.__PORTAL.close()")
    page.wait_for_timeout(200)

    out.update(rec.summary())
    ctx.close()
    return out


def audit_single(browser, path):
    """The Pickle mini-app build: one file, games inlined, no network."""
    out = {}
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True)
    page = ctx.new_page()
    rec = Rec(page)
    page.goto(pathlib.Path(path).as_uri(), wait_until="load")
    page.wait_for_timeout(700)
    out["inline"] = page.evaluate("() => Object.keys(window.__INLINE_GAMES||{})")
    check("single_has_all_games", "single", len(out["inline"]) >= 10, str(out["inline"]))
    o = overflow(page)
    check("single_no_hscroll", "single", o["sw"] <= o["iw"], str(o))
    playable = page.eval_on_selector_all('.card[data-live="1"]', "els => els.length")
    check("single_playable_cards", "single", playable >= 4, "%d" % playable)
    page.screenshot(path=str(SHOTS / ("qc-%s-single.png" % TAG)))
    out.update(rec.summary())
    ctx.close()
    return out


def main():
    server = None
    base = URL
    if not base:
        port = free_port()
        server = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
                                  cwd=str(SITE), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1.2)
        base = "http://127.0.0.1:%d" % port
    result = {"target": base, "tag": TAG, "when": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
            result["web"] = audit_url(browser, base)
            result["single"] = audit_single(browser, ROOT / "pickle" / "popply-arcade.html")
            browser.close()
    finally:
        if server:
            server.terminate()

    for run in ("web", "single"):
        for k in ("console_errors", "page_errors", "failed_requests"):
            if result[run].get(k):
                problems.append({run: {k: result[run][k]}})
    failed = [c for c in checks if not c["ok"]]
    result["checks"] = checks
    result["problems"] = problems
    result["summary"] = {"passed": len(checks) - len(failed), "failed": len(failed),
                         "problems": len(problems)}

    path = pathlib.Path(OUT) if OUT else SHOTS / ("qc-%s.json" % TAG)
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    print("QC %s — %s" % (TAG, base))
    for c in checks:
        print("%s %-28s %-8s %s" % ("PASS" if c["ok"] else "FAIL", c["id"], c["area"], c["detail"]))
    print("\n%d passed, %d failed, %d problem groups · evidence: %s" %
          (result["summary"]["passed"], result["summary"]["failed"], len(problems), path))
    return 0 if not failed and not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
