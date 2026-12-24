#!/usr/bin/env python3
"""Add the free Vercel Web Analytics loader and per-page SEO meta to site/.

Idempotent: every block is wrapped in markers and replaced, not duplicated.

    python3 tools/add_seo.py            # apply
    python3 tools/add_seo.py --check    # verify without writing (exit 1 if a page is missing a block)

The analytics block is fenced by POPPLY_ANALYTICS markers so build_single.py can
drop it from the single-file mini-app build, where /_vercel/insights/ does not exist.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
ORIGIN = "https://popply-arcade.vercel.app"

BEGIN = "<!-- POPPLY_ANALYTICS -->"
END = "<!-- /POPPLY_ANALYTICS -->"

ANALYTICS = """{begin}
<script>
/* Vercel Web Analytics (free on Hobby). Skipped on local/file origins so the
   QC and playtest runs never take a 404 on /_vercel/insights/script.js. */
window.va = window.va || function () {{ (window.vaq = window.vaq || []).push(arguments); }};
(function () {{
  var h = location.hostname;
  if (location.protocol === 'file:' || !h || h === 'localhost' || h === '127.0.0.1' ||
      h === '0.0.0.0' || h === '[::1]') return;
  var s = document.createElement('script');
  s.src = '/_vercel/insights/script.js';
  s.defer = true;
  document.head.appendChild(s);
}})();
</script>
{end}""".format(begin=BEGIN, end=END)

# id, canonical slug, <title>, meta description, og copy, ld+json payload
GAMES = [
    dict(
        slug="core-breaker",
        title="Core Breaker — 24-stage breakout | Popply",
        desc="A free 24-stage breakout campaign: faster balls, armoured blocks, bomb blocks, four power "
             "capsules and an Overdrive gauge that doubles every hit.",
        og_title="Core Breaker — a 24-stage breakout with power-ups and Overdrive",
        og_desc="Steel plates, bomb blocks and four capsules: multi-ball, wide paddle, laser and fireball. "
                "Charge Overdrive and turn a rally into a rampage.",
        genre="Breakout / Arcade",
        name="Core Breaker",
        alt="코어 브레이커",
    ),
    dict(
        slug="neon-orbit",
        title="Neon Orbit — one-tap orbit dodger | Popply",
        desc="A one-tap endless dodger: hop between two orbits around a glowing core, slip past the "
             "rocks on both lanes, and see how long you last before one touches you.",
        og_title="Neon Orbit — one tap, two orbits, no second chances",
        og_desc="Tap to switch orbit. Every dodge is a point, every tenth dodge is a perfect run flash, "
                "and the lanes speed up the longer you survive.",
        genre="Reflex / Endless",
        name="Neon Orbit",
        alt="네온 오비트",
    ),
    dict(
        slug="stack-pulse",
        title="Stack Pulse — one-tap stacking combo | Popply",
        desc="A one-tap stacker: drop each sliding block on the dead centre to keep the tower wide, "
             "hold the combo, and hear the note rise a semitone with every perfect tap.",
        og_title="Stack Pulse — stack to the sky, one perfect tap at a time",
        og_desc="Miss the centre and the overhang is sliced off. Hit it and you keep the full width, "
                "plus a combo note that climbs a semitone.",
        genre="Arcade / Endless",
        name="Stack Pulse",
        alt="스택 펄스",
    ),
    dict(
        slug="berry-perfect",
        title="Berry Perfect — timing harvest game | Popply",
        desc="A 90-second timing game: pick each berry at peak ripeness, keep the combo, and spend "
             "coins on slower ripening and extra beds. Early is wasted, late breaks it.",
        og_title="Berry Perfect — pick every berry at the reddest moment",
        og_desc="Beds ripen one by one under a moving ripeness bar. Too early and you lose the berry, "
                "too late and the combo resets.",
        genre="Timing / Arcade",
        name="Berry Perfect",
        alt="완벽한 수확",
    ),
    dict(
        slug="2048-blitz",
        title="2048 Blitz — 60-second merge sprint | Popply",
        desc="The 4x4 merge puzzle on a 60-second clock: every merge adds time in proportion to the "
             "tile you made, and the run ends when the clock or the board runs out.",
        og_title="2048 Blitz — 2048 against a 60-second clock",
        og_desc="A big merge buys a long breath. Slide, merge, and keep the clock alive as long as you can.",
        genre="Puzzle",
        name="2048 Blitz",
        alt="2048 블리츠",
    ),
    dict(
        slug="beat-drop",
        title="Beat Drop — four-lane rhythm arcade | Popply",
        desc="A four-lane rhythm arcade with a soundtrack synthesised in the browser: three tracks at "
             "100, 125 and 145 BPM that unlock as you clear them, with stars for accuracy.",
        og_title="Beat Drop — a four-lane rhythm arcade, free in your browser",
        og_desc="Notes fall to the line on four lanes. PERFECT and GREAT keep the combo climbing to "
                "x4; misses drain your energy. Clear a track and the next runs faster.",
        genre="Rhythm / Arcade",
        name="Beat Drop",
        alt="비트 드롭",
    ),
    dict(
        slug="merge-meadow",
        title="Merge Meadow — six-stage merge puzzle | Popply",
        desc="A six-column merge puzzle: drop a fruit, fuse matching pairs into the next one, and grow the stage target "
             "before your drops run out. Six stages and an endless meadow.",
        og_title="Merge Meadow — a six-column merge puzzle, free in your browser",
        og_desc="Matching fruits fuse into the next one, and one fusion can set off the next. Six stages, a bigger "
                "target each time, stars for the drops you save.",
        genre="Puzzle / Merge",
        name="Merge Meadow",
        alt="머지 메도우",
    ),
    dict(
        slug="sky-hopper",
        title="Sky Hopper — 12-stage cloud jumper | Popply",
        desc="Bounce from cloud to cloud, ride spring boosters and dodge the wind while collecting stars. "
             "Twelve stages and an endless climb, free in your browser.",
        og_title="Sky Hopper — a 12-stage cloud jumper, free in your browser",
        og_desc="Landing bounces you automatically: steer with the arrows or a drag, ride springs, "
                "shatter wispy clouds and collect stars for a three-star clear.",
        genre="Arcade / Platformer",
        name="Sky Hopper",
        alt="스카이 호퍼",
    ),
    dict(
        slug="orbit-snap",
        title="Orbit Snap — gravity-snap arcade | Popply",
        desc="A free gravity-snap arcade: tap anywhere to drop a gravity anchor and bend a racing energy "
             "core into nodes and bombs. Twelve stages and an endless surge, in your browser.",
        og_title="Orbit Snap — bend the core, snap every node",
        og_desc="Tap anywhere to drop a gravity anchor. The core bends toward it — chain nodes and bombs "
                "with one snap before the clock runs out.",
        genre="Arcade / Physics",
        name="Orbit Snap",
        alt="오빗 스냅",
    ),
    dict(
        slug="slamlane",
        title="Slamlane — 3D night-drive arcade | Popply",
        desc="A free 3D night-drive arcade: skim past traffic to fill the gauge, then slam straight through it. "
             "Twelve stages and an endless Night Run, in your browser.",
        og_title="Slamlane — skim the traffic, then slam straight through it",
        og_desc="A 3D night drive: close passes charge the gauge, and a full gauge turns your car into a battering ram "
                "for a few seconds. Twelve stages and an endless Night Run.",
        genre="Arcade / 3D",
        name="Slamlane",
        alt="슬램레인",
    ),
]

LEGAL = [
    ("about.html", "About Popply — the free browser arcade of ten hand-built HTML5 games, "
                   "who makes it and why it stays free to play."),
    ("privacy.html", "Popply's privacy policy: what the free browser arcade does and does not "
                     "collect, how anonymous analytics are used, and what stays on your device."),
    ("terms.html", "The terms for playing Popply, a free browser arcade of ten HTML5 games. "
                   "No install, no account, no purchase."),
]


def game_meta(g: dict) -> str:
    url = f"{ORIGIN}/games/{g['slug']}/"
    ld = {
        "@context": "https://schema.org",
        "@type": "VideoGame",
        "name": g["name"],
        "alternateName": g["alt"],
        "url": url,
        "description": g["desc"],
        "genre": g["genre"],
        "gamePlatform": "Web browser",
        "applicationCategory": "GameApplication",
        "operatingSystem": "Any (runs in a web browser)",
        "playMode": "SinglePlayer",
        "inLanguage": ["en", "ko"],
        "isAccessibleForFree": True,
        "image": f"{ORIGIN}/assets/og-{g['slug']}.png",
        "publisher": {"@type": "Organization", "name": "Popply", "url": ORIGIN + "/"},
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD",
                   "availability": "https://schema.org/InStock"},
        "isPartOf": {"@type": "WebSite", "name": "Popply", "url": ORIGIN + "/"},
    }
    lines = [
        "<!-- POPPLY_SEO -->",
        f'<meta name="description" content="{g["desc"]}">',
        f'<link rel="canonical" href="{url}">',
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="Popply">',
        f'<meta property="og:title" content="{g["og_title"]}">',
        f'<meta property="og:description" content="{g["og_desc"]}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:image" content="{ORIGIN}/assets/og-{g["slug"]}.png">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta property="og:locale" content="en_US">',
        '<meta property="og:locale:alternate" content="ko_KR">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{g["og_title"]}">',
        f'<meta name="twitter:description" content="{g["og_desc"]}">',
        f'<meta name="twitter:image" content="{ORIGIN}/assets/og-{g["slug"]}.png">',
        '<script type="application/ld+json">',
        json.dumps(ld, ensure_ascii=False, separators=(",", ":")),
        "</script>",
        "<!-- /POPPLY_SEO -->",
    ]
    return "\n".join(lines)


LOBBY_LD = {
    "@context": "https://schema.org",
    "@type": "ItemList",
    "name": "Popply games",
    "itemListElement": [
        {"@type": "ListItem", "position": i + 1,
         "item": {"@type": "VideoGame", "name": g["name"], "alternateName": g["alt"],
                  "url": f"{ORIGIN}/games/{g['slug']}/", "genre": g["genre"],
                  "gamePlatform": "Web browser", "applicationCategory": "GameApplication",
                  "operatingSystem": "Any (runs in a web browser)", "playMode": "SinglePlayer",
                  "isAccessibleForFree": True,
                  "image": f"{ORIGIN}/assets/og-{g['slug']}.png",
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}}
        for i, g in enumerate(GAMES)
    ],
}

LOBBY_BLOCK = ("<!-- POPPLY_SEO_LOBBY -->\n"
               '<script type="application/ld+json">\n'
               + json.dumps(LOBBY_LD, ensure_ascii=False, separators=(",", ":"))
               + "\n</script>\n<!-- /POPPLY_SEO_LOBBY -->")


def upsert(html: str, block: str, begin: str, end: str, anchor: str, after: bool = True) -> str:
    """Put `block` where the markers are, else next to `anchor` (after it by default)."""
    pattern = re.compile(re.escape(begin) + r".*?" + re.escape(end), re.S)
    if pattern.search(html):
        return pattern.sub(lambda _m: block, html, count=1)
    if after:
        idx = html.index(anchor) + len(anchor)
    else:
        idx = html.index(anchor)
    head, tail = html[:idx], html[idx:]
    return head + ("\n" if after else "") + block + ("\n" if not after else "") + tail


def main() -> int:
    check = "--check" in sys.argv
    report = []

    def apply(path: pathlib.Path, fn) -> None:
        html = path.read_text(encoding="utf-8")
        new = fn(html)
        changed = new != html
        if changed and not check:
            path.write_text(new, encoding="utf-8")
        report.append((path.relative_to(SITE).as_posix(), changed))

    def page_fn(game: dict | None = None, desc: str | None = None):
        def fn(html: str) -> str:
            if game:
                html = re.sub(r"<title>.*?</title>", "<title>" + game["title"] + "</title>",
                              html, count=1)
                html = upsert(html, game_meta(game), "<!-- POPPLY_SEO -->", "<!-- /POPPLY_SEO -->",
                              "</title>")
            elif desc:
                html = upsert(html, f'<!-- POPPLY_SEO -->\n<meta name="description" content="{desc}">\n'
                                    f'<!-- /POPPLY_SEO -->',
                              "<!-- POPPLY_SEO -->", "<!-- /POPPLY_SEO -->", "</title>")
            html = upsert(html, ANALYTICS, BEGIN, END, "</head>", after=False)
            return html
        return fn

    apply(SITE / "index.html", page_fn())
    for name, desc in LEGAL:
        apply(SITE / name, page_fn(desc=desc))
    for g in GAMES:
        apply(SITE / "games" / g["slug"] / "index.html", page_fn(game=g))

    # lobby: an ItemList of every game, kept in step with GAMES above
    lobby = SITE / "index.html"
    html = lobby.read_text(encoding="utf-8")
    fresh = upsert(html, LOBBY_BLOCK, "<!-- POPPLY_SEO_LOBBY -->",
                   "<!-- /POPPLY_SEO_LOBBY -->", "</script>")
    if fresh != html:
        if not check:
            lobby.write_text(fresh, encoding="utf-8")
        report.append(("index.html (ItemList)", True))

    for name, changed in report:
        print(("would change " if check else "changed ") + name if changed else "ok        " + name)
    missing = [n for n, c in report if check and c]
    if check and missing:
        print("missing blocks:", missing)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
