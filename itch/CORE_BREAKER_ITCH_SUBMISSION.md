# Core Breaker · itch.io 제출 패키지 (복사-붙여넣기용)

작성 2026-12-14 · 대상 빌드 `site/games/core-breaker/index.html` (24스테이지 캠페인, dev v3)
※ itch.io 로그인·업로드는 하지 않았습니다(G-0-6). 아래 값은 등록 화면에 그대로 붙여넣는 용도입니다.

## 0. 올릴 파일

| 용도 | 파일 | 규격 |
|---|---|---|
| 게임 업로드(ZIP) | `downloads/core-breaker-itch-web.zip` | 20.0 KB · `index.html` + `README.txt` |
| 커버 이미지 | `downloads/core-breaker-itch-cover.png` | 630×500 PNG |
| 커버 원본(2배) | `downloads/core-breaker-itch-cover@2x.png` | 1260×1000 PNG |
| 스크린샷 1 | `downloads/core-breaker-screenshot-1-home.png` | 1920×1200 |
| 스크린샷 2 | `downloads/core-breaker-screenshot-2-stagemap.png` | 1920×1200 |
| 스크린샷 3 | `downloads/core-breaker-screenshot-3-play.png` | 1920×1200 |

커버·스크린샷은 전부 **실제 게임 화면 캡처**입니다(AI 이미지 0장). 커버 타이포는 캔버스 위에 얹었고 스크린샷 안에 글자를 굽지 않았습니다.

---

## 1. 등록 화면 필드별 값

**Title**
```
Core Breaker
```

**Short description** (제목 아래 한 줄, 120자 이내)
```
A 24-stage breakout campaign: steel plates, armoured blocks and a paddle that narrows every stage. Free, in your browser.
```

**Project kind** → `HTML`
**Classification** → `Game`
**Pricing** → `No payments` (무료)
**Uploads** → `core-breaker-itch-web.zip` 업로드 후 **"This file will be played in the browser"** 체크
**Embed options** → `Mobile friendly` 켜기, `Fullscreen button` 켜기, `Orientation` → `Landscape`
**Genre** → `Action` (또는 `Puzzle`) · **Made with** → `HTML5`
**Release status** → `Released` · **Platforms** → `Windows`, `macOS`, `Linux`, `Web`(브라우저) 전부 체크 가능
**AI disclosure** → 이미지 없음(커버·스크린샷은 실제 게임 화면 캡처). 생성 AI 이미지·음원은 쓰지 않았으므로 고지 대상 없음

---

## 2. 영문 소개 (About this game — 그대로 붙여넣기)

```
Core Breaker is a breakout built as a campaign. Twenty-four stages, each one
hand-placed: steel plates that never break, two- and three-hit armour, rows that
drift sideways, a paddle that narrows and a ball that speeds up as you climb.

Clear a stage without losing a life and you take three stars. The stage map keeps
every star and every unlocked stage in this browser, so you can leave and come
back. Stage 12 runs on a 75-second clock; stage 16 splits the field in two.

No install, no account, no ads, no tracking. One HTML file.

HOW TO PLAY
· Move: drag, move the mouse, or ← →
· Launch: click, tap, or SPACE
· Pause: P
· Clear every breakable block. Steel blocks never break.
· 3 stars = clear without losing a life. 2 stars = one life lost. 1 star = cleared.
```

## 3. 국문 소개 3줄

```
코어 브레이커 — 24개 스테이지를 직접 배치한 브레이크아웃 캠페인입니다.
부서지지 않는 강철판, 두세 대 맞아야 깨지는 장갑 블록, 흐르는 줄, 스테이지마다 좁아지는 패들과 빨라지는 공이 나옵니다.
목숨을 잃지 않고 깨우면 별 3개, 진행 상황은 이 브라우저에 저장됩니다. 설치·가입·광고·추적 없이 한 개의 HTML 파일로 돕니다.
```

## 4. 태그 (10개까지, 있는 태그 그대로)

```
breakout, brick-breaker, arcade, 2d, singleplayer, short, score-attack, neon, keyboard, touch
```
※ itch 태그 입력창에서 하나씩 검색해 실제 존재하는 태그만 남기세요. 없으면 `arcade`, `2d`, `singleplayer`, `short`, `html5` 5개로 줄여도 충분합니다.

## 5. 조작법 가이드 (ZIP 안 README.txt와 동일)

| 동작 | 키보드·마우스 | 터치 |
|---|---|---|
| 패들 이동 | ← → 또는 마우스 이동 / 드래그 | 화면 드래그 |
| 공 발사 | SPACE 또는 클릭 | 탭 |
| 일시정지 | P | 상단 ⏸ 버튼 |
| 음소거 | 상단 스피커 버튼 | 상단 스피커 버튼 |

- 강철(회색) 블록은 부서지지 않습니다. 남은 블록을 모두 깨면 스테이지 클리어.
- 목숨을 잃지 않고 클리어하면 ★3, 한 번 잃으면 ★2, 그 외 ★1.
- 스테이지 맵에서 별과 해금 상태가 이 브라우저(localStorage)에 저장됩니다.

## 6. 등록 절차 체크리스트 (지호 님이 직접)

1. itch.io 로그인 → `Create new project`
2. Title / Short description / Classification / Kind(HTML) / Pricing 입력
3. ZIP 업로드 → **"This file will be played in the browser"** 체크 → Embed options 설정
4. Cover image `core-breaker-itch-cover.png` 업로드(630×500), 스크린샷 3장 업로드
5. About this game에 §2 영문 본문 붙여넣기, 태그 §4 입력
6. `Save & view page` → 미리보기에서 플레이 1회 확인 → `Published`

## 7. 검증 기록 (2026-12-14)

- ZIP을 풀어 로컬 HTTP로 서빙 후 Chromium에서 실행: `__CB` 훅 존재, `start(1)` → `launch()` 후 `screen=play`, `ball.live=true`, 블록 2개 남김, **콘솔 오류 0 · 실패 요청 0** → `shots/itch-zip-play.png`
- ZIP 안 `index.html`에 `_vercel/insights` 문자열 0건(itch 도메인에서 404 날 요소 제거), canonical·og:url 제거
- 외부 요청 0건(폰트·이미지·라이브러리 전부 인라인)

---

## 6. 태그 (2026-12-15 시장조사 반영 · 등록 화면 Tags 필드)

시장조사 표본(itch 「A Dance of Fire and Ice」·「Minato」, Newgrounds 「JollyWorld」)이 모두 카드에 태그를 달고 목록에서 검색·필터로 잡힌다. 우리 제출본에는 태그 필드가 비어 있었으므로 아래 5개로 채운다(최대 10개까지 가능, 5개로 제한 — 잡탕 태그는 목록 노출에 불리).

```
breakout
arcade
one-button
high-score
html5
```

- 근거·표본: `work/damgi-queue/benchmark-log.md` `## 2026-12-15 06:4x~07:0x`
- **남은 보완 1개**: 카드 GIF(실제 플레이 2~3초). itch 목록 카드는 GIF가 있을 때만 움직이는 미리보기로 노출된다 — 아직 미제작(업로드 승인 후 제작·검수).
- 업로드는 여전히 **미실행**(G-0-6: 외부 공개는 지호 님 승인 항목).
