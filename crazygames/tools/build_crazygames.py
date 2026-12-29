#!/usr/bin/env python3
"""Build the standalone CrazyGames package for Core Breaker.

Source: work/arcade-portal/site/games/core-breaker/index.html
Output: work/arcade-portal/crazygames/build/index.html (+ zip)

Changes vs the portal build:
  1. drop POPPLY_SEO block (canonical/og/JSON-LD point at popply-arcade.vercel.app)
  2. drop POPPLY_ANALYTICS block (/_vercel/insights/script.js is not served on CrazyGames)
  3. English only: LANG is forced to 'en' and the KO language button is removed
  4. no messages to/from a parent portal (notify() is disabled, the portal listener is inert)
  5. short-viewport layout fix for CrazyGames iframe sizes (907x510, 800x450)
  6. <title> is the game name only
"""
import pathlib
import re
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[2]          # work/arcade-portal
SRC = ROOT / "site" / "games" / "core-breaker" / "index.html"
OUT = ROOT / "crazygames" / "build"
OUT.mkdir(parents=True, exist_ok=True)

html = SRC.read_text(encoding="utf-8")
before_len = len(html)
report = []


def sub_once(pattern, repl, label, flags=0):
    global html
    new, n = re.subn(pattern, lambda m: repl, html, count=1, flags=flags)
    report.append((label, n))
    html = new


# 1. SEO block
sub_once(r"<!-- POPPLY_SEO -->.*?<!-- /POPPLY_SEO -->",
         '<meta name="description" content="A 24-stage breakout campaign: steel plates, armoured blocks and a paddle that narrows every stage.">',
         "seo_block_removed", re.S)

# 2. analytics block
sub_once(r"<!-- POPPLY_ANALYTICS -->.*?<!-- /POPPLY_ANALYTICS -->", "", "analytics_block_removed", re.S)

# 3. title
sub_once(r"<title>Core Breaker — 24-stage breakout \| Popply</title>",
         "<title>Core Breaker</title>", "title")

# 3b. language button markup
sub_once(r'\s*<button class="iconbtn lang" id="btnLang" aria-label="Language">KO</button>',
         "", "lang_button_markup")

# 3c. language init -> always English
sub_once(r"var LANG = lsGet\(KEY\.lang, ''\) \|\| \(\(navigator\.language\|\|'en'\)\.toLowerCase\(\)\.indexOf\('ko'\)===0 \? 'ko' : 'en'\);",
         "var LANG = 'en';", "lang_forced_en")

# 3d. language button wiring + paint line
sub_once(r"\n  ui\('btnLang', function\(\)\{ LANG = LANG === 'en' \? 'ko' : 'en'; lsSet\(KEY\.lang, LANG\); applyLang\(\); \}\);",
         "", "lang_button_handler")
sub_once(r"\n    \$\('btnLang'\)\.textContent = LANG === 'en' \? 'KO' : 'EN';",
         "", "lang_button_paint")

# 4. no outgoing portal messages, no incoming portal messages
sub_once(r"function notify\(type, data\)\{\n    try\{",
         "function notify(type, data){\n    return; // standalone CrazyGames build: no host messaging\n    try{", "notify_disabled")
sub_once(r"if\(!d \|\| d\.source !== 'popply'\) return;",
         "return; // standalone CrazyGames build: host messages are ignored", "portal_listener_inert")
sub_once(r"var m = \{source:'popply-game', type:type, game:'core-breaker'\};",
         "var m = {};", "portal_message_payload")

# 5. short-viewport layout fix (CrazyGames 907x510 / 800x450 iframes)
sub_once(r'<div style="display:flex;justify-content:center;gap:8px;margin-top:16px">\s*<button class="iconbtn" id="btnSound2" aria-label="Sound">♪</button>\s*</div>',
         '<div class="homesound"><button class="iconbtn" id="btnSound2" aria-label="Sound">♪</button></div>',
         "sound_button_to_corner")

FIX = """
  /* CrazyGames iframe fit: the portal frame is 907x510 / 800x450 / 1080x607.
     The centered home card overflowed above the viewport (title clipped) below 560px. */
  #scrHome .card{position:relative;}
  .homesound{position:absolute;top:6px;right:2px;}
  @media (max-height:600px){
    .screen{padding-top:calc(env(safe-area-inset-top) + 8px);padding-bottom:10px;}
    .card h1{font-size:clamp(34px,8vw,52px);margin-top:10px;}
    .card .sub{margin-top:7px;font-size:12.5px;line-height:1.45;}
    .stats{margin-top:9px;}
    .stat{padding:7px 10px;}
    .home-actions{margin-top:10px;}
    .btn{height:48px;margin-top:7px;}
    .howto{margin-top:9px;}
    .howto div{padding:7px 6px;}
    .howto i{font-size:16px;margin-bottom:3px;}
    /* result screens cover the frozen playfield; compact them so buttons never sit on the paddle */
    #scrClear.on,#scrOver.on,#scrPause.on{background:radial-gradient(70% 70% at 50% 45%,rgba(7,10,24,.97),rgba(7,10,24,.93));}
    .clear-stars{height:56px;margin:12px 0 4px;gap:10px;}
    .clear-stars svg{width:44px;height:44px;}
    .clear-score{font-size:44px;}
    .clear-meta{margin-top:10px;}
    .clear-actions{margin-top:12px;}
    .over-title{font-size:32px;margin-top:6px;}
  }
  @media (max-height:470px){
    .card h1{font-size:34px;margin-top:6px;}
    .card .sub{font-size:12px;}
    .howto{margin-top:8px;gap:6px;}
    .howto div{padding:6px 4px;}
    .howto i{font-size:14px;margin-bottom:2px;}
    .howto b{font-size:9.5px;}
    .howto span{font-size:8px;}
  }
"""
sub_once(r"\n  @media \(prefers-reduced-motion:reduce\)\{", FIX + "\n  @media (prefers-reduced-motion:reduce){", "short_viewport_css")

# 7. v19: score-share text points at CrazyGames, not at the Popply portal
sub_once(r"var SHARE_URL = 'https://popply-arcade\.vercel\.app';",
         "var SHARE_URL = 'https://www.crazygames.com/game/core-breaker';", "share_url_crazygames")

# 8. v19: CrazyGames SDK v3 (video ads). Loaded only when hosted on crazygames.com (or ?useLocalSdk=true),
# so local verification and other hosts make no external request and the game code stays SDK-free there.
CG_SDK = """<script>
/* CrazyGames SDK v3 — video ads bridge. Hosted on crazygames.com only; off CrazyGames nothing is loaded. */
(function(){
  try{
    var host = location.hostname || '';
    if(!(/(^|\\.)crazygames\\.com$/i.test(host) || location.search.indexOf('useLocalSdk=true') !== -1)) return;
    var s = document.createElement('script');
    s.src = 'https://sdk.crazygames.com/crazygames-sdk-v3.js';
    s.onload = function(){ try{ if(window.CrazyGames && window.CrazyGames.SDK && window.CrazyGames.SDK.init){ var p = window.CrazyGames.SDK.init(); if(p && p.catch) p.catch(function(){}); } }catch(e){} };
    s.onerror = function(){};
    (document.head || document.documentElement).appendChild(s);
  }catch(e){}
})();
</script>
"""
sub_once(r"</head>", CG_SDK + "</head>", "crazygames_sdk_loader", flags=re.I)

# sanity: no popply / vercel references left (case-insensitive)
leftover = sorted(set(re.findall(r"(?i)popply|_vercel|vercel\.app", html)))
report.append(("leftover_portal_refs", len(leftover)))

OUT_FILE = OUT / "index.html"
OUT_FILE.write_text(html, encoding="utf-8")

zip_path = OUT / "core-breaker-crazygames.zip"
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(OUT_FILE, "index.html")

print("source bytes:", before_len, "->", len(html))
for label, n in report:
    print(f"  {label}: {n}")
if leftover:
    print("LEFTOVER:", leftover)
print("build:", OUT_FILE)
print("zip:  ", zip_path, f"{zip_path.stat().st_size/1024:.1f} KB")
