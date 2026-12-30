# Core Breaker — CrazyGames 제출값 (복사-붙여넣기용)

작성 2026-12-17 · 갱신 2026-12-31 (v21) · 대상 빌드 `crazygames/build/index.html` (CrazyGames 독립 실행판)
※ CrazyGames 개발자 계정 생성·업로드는 하지 않았습니다. 아래 값은 제출 화면에 그대로 넣는 용도입니다.
※ v21 갱신: **Ads: Yes**(게임오버 전환 광고 `midgame` 사용, 60초 쿨다운) · 빌드 크기·해시 최신화 · SDK v3 로더는 crazygames.com 호스트에서만 동작.

## 0. 올릴 파일

| 용도 | 파일 | 규격 | 확인 |
|---|---|---|---|
| 게임 빌드(ZIP) | `crazygames/build/core-breaker-crazygames.zip` | **39.7 KB** · `index.html` 1개(137.9 KB) · ZIP SHA-256 앞 16자 `ff98b7651d2859b4` · `index.html` SHA-256 앞 16자 `ec943f23723b3c69` | ZIP 루트에 `index.html` |
| 커버 가로 | `crazygames/covers/cover-1920x1080.png` | 1920×1080 (16:9) | 제목만 있음, 테두리·아이콘·문구 없음 |
| 커버 세로 | `crazygames/covers/cover-800x1200.png` | 800×1200 (2:3) | 같은 팔레트·구도 |
| 커버 정사각 | `crazygames/covers/cover-800x800.png` | 800×800 (1:1) | 같은 팔레트·구도 |
| 미리보기 영상(가로) | `crazygames/videos/core-breaker-preview-1920x1080.mp4` | **1920×1080 · 18.55초 · 60fps · 4.2MB · 오디오 0** | 커버 1.4초 → 홈 → 1클릭 시작 → 3별 클리어 → 다음 스테이지 → 14스테이지 |
| 미리보기 영상(세로) | `crazygames/videos/core-breaker-preview-1080x1620.mp4` | **1080×1620 · 18.55초 · 60fps · 2.4MB · 오디오 0** | 커버 1.4초 → 2:3 구도(제목·플레이 창·"24 STAGES · 3 STARS · NO INSTALL") |

커버 3종은 코드로 그린 **원본 아트**입니다(AI 이미지 0장, 게임 화면 캡처를 그대로 붙이지 않음). 게임의 벽돌·공·패들·글로우를 같은 색으로 다시 구성했고, 글자는 게임 제목 하나만 넣었습니다.

---

## 1. 제출 화면 필드별 값

**Game name**
```
Core Breaker
```

**Short description** (한 줄 소개)
```
A 24-stage breakout campaign: steel plates, armoured blocks, and a paddle that narrows every stage.
```

**Description** (긴 소개 — 그대로 붙여넣기)
```
Core Breaker is a breakout built as a campaign. Twenty-four hand-placed stages: steel plates that never break, armour that takes two or three hits, rows that drift sideways, a paddle that narrows and a ball that speeds up as you climb.

Clear a stage without losing a life and you take three stars. The stage map keeps every star and every unlocked stage in this browser, so you can leave and come back at stage 17 tomorrow.

Stage 12 runs on a 75-second clock. Stage 16 splits the field in two. Stage 24 is the core.

No install, no account.
```

**Instructions / controls** (조작법 필드)
```
Move the paddle: mouse, drag, or ← →
Launch the ball: click, tap, or SPACE
Pause: P   ·   Sound: speaker button
Clear every breakable block. Grey steel blocks never break.
3 stars = clear without losing a life, 2 stars = one life lost, 1 star = cleared.
```

**Category** → `Arcade` (보조 태그로 `Skill`)
**Tags** (있는 태그 중에서 고르기)
```
breakout, brick breaker, arcade, 2d, singleplayer, high score, skill, keyboard, touch
```
**Orientation** → `Landscape`
**Mobile support** → `Yes` (390×844·360×640 터치 실측 통과)
**In-game purchases** → `No`
**Ads** → `Yes`
  - 광고는 CrazyGames SDK v3로만 요청합니다. SDK 스크립트와 `SDK.init()`은 호스트가 `crazygames.com`(또는 `?useLocalSdk=true`)일 때만 로드되며, 포털·로컬 빌드에서는 외부 요청이 0건입니다.
  - **`midgame`** — 게임오버·스테이지 클리어 **결과 화면에 진입할 때 1회** `requestAd('midgame', {adStarted, adFinished, adError})` 호출. 세션당 **60초 쿨다운**(같은 세션에서 바로 재도전·연속 클리어해도 두 번째 요청 없음 — `__CB.adInfo.count`로 실측). 광고 재생 중에는 오디오를 duck(`adStarted`에서 suspend, `adFinished`/`adError`에서 resume)하고, `adError`에서도 게임 흐름을 막지 않습니다.
  - **`rewarded`** — **현재 사용 안 함.** 향후 부활·보상형 기능(예: 목숨 회복, 추가 아이템)을 넣을 때만 쓰도록 남겨 둔 구분이며, 이 빌드에는 rewarded 광고 호출이 없습니다.
  - 광고 외 수익·구독·인앱 결제 없음. 포털(Popply) 빌드에는 광고를 띄우지 않고, 도달 횟수만 `localStorage['popply.adOpps']`에 기록합니다.
**Multiplayer / Account / Login** → `No`
**Languages** → `English` only
**Age rating** → PEGI 12 / 13세 이상 (폭력·유혈·도박·채팅 없음)
**Technology** → `HTML5` (단일 HTML 파일, 라이브러리 0)

---

## 1b. 광고 사용 명세 (v21 · Ads: Yes)

| 구분 | 호출 위치 | 쿨다운 | 비고 |
|---|---|---|---|
| `midgame` | 게임오버(목숨 소진)·스테이지 클리어 결과 화면 진입 시 1회 | 세션당 60초 | 결과 화면이 열릴 때만. 일시정지·홈 복귀는 호출 안 함 |
| `rewarded` | 없음(향후 부활·보상형용으로 예약) | — | 이 빌드에 호출 0건 |

- SDK v3 로더: 호스트가 `crazygames.com`일 때만 `<script src="https://sdk.crazygames.com/crazygames-sdk-v3.js">`를 넣고 `CrazyGames.SDK.init()`을 호출합니다. 그 밖의 호스트(로컬 검수 포함)에서는 SDK 요청 자체가 없습니다(`leftover_portal_refs: 0`).
- SDK가 없거나(포털 빌드·로컬) `requestAd`가 없으면 조용히 넘어가고 포털에는 `{source:'popply-game', type:'ad_opportunity', game, when, score, stage}`만 보냅니다(광고 없음).
- 게임오버 말고 **스테이지 클리어**에서도 같은 훅이 불립니다(둘 다 결과 화면). 두 화면이 60초 안에 연달아 열리면 두 번째는 요청하지 않습니다.
- 결과 화면의 `Share score` 버튼은 이 빌드에서 `https://www.crazygames.com/game/core-breaker` 링크로 공유합니다(포털 빌드는 `https://popply-arcade.vercel.app/#play=core-breaker&c=<score>`).

---

## 2. 심사용 메모 (QA 팀에 전할 설명)

- **English only.** 포털판에 있던 KO 언어 토글은 제거했고, 브라우저 언어가 한국어여도 영어로 고정됩니다(강제 `localStorage['cb.lang']='ko'` 후 재로드 실측).
- **Cross-promotion 없음.** Popply 로고·링크·홈 버튼·"more games" 없음. 외부 요청 0건(모든 크기에서 request 목록이 자기 자신뿐).
- **CrazyGames 전체화면 버튼을 만들지 않았습니다.** 게임 안에 자체 전체화면 버튼이 없습니다(요구사항: 자체 전체화면 버튼 금지).
- **1클릭으로 플레이.** 홈에서 `Start · Stage 1` 한 번 → 바로 공 발사 안내가 뜨고 탭/클릭/SPACE로 시작.
- **진행 저장.** `localStorage['cb.progress']`에 별·해금 스테이지 저장. 스테이지 1 클리어 후 새로고침해도 2스테이지가 열린 상태(실측).
- **모바일.** `touch-action:manipulation`, `user-select:none`, 더블탭 확대 없음, 390·360 폭 가로 넘침 0.
- **프레임 크기.** CrazyGames가 제시한 907×510, 1216×684, 1077×606, 821×462, 1366×768, 1920×1080, 1536×864, 1280×720, 800×450, 1080×607에서 홈 화면이 잘리지 않도록 짧은 높이용 레이아웃을 넣었습니다(포털 원본은 907×510에서 제목이 위로 잘렸음 — §4 참조).

---

## 3. CrazyGames 요구사항 대조표 (공식 문서, 2026-12-17 확인)

| 요구사항 (출처) | 이 빌드 |
|---|---|
| 영어 지원 필수 (`requirements/gameplay`) | 영어 전용, 한국어 문자열 0건(가시 텍스트 스캔) |
| 외부·내부 게임/플랫폼 교차 홍보 금지 (`gameplay`) | Popply 참조 0건(빌드 후 `popply` 검색 0) |
| 자체 전체화면 버튼 금지 (`gameplay`) | 없음 |
| 초기 다운로드 50MB 이하, 파일 1,500개 이하, 상대 경로만 (`technical`) | 20.5KB ZIP·파일 1개·외부 경로 0 |
| 4GB 크로미움북에서 부드럽게 (Canvas 2D, DOM 최소) | 정적 1파일, 프레임 60fps(포털 QC 기록), 콘솔 오류 0 |
| 마우스·키보드·터치 지원 (`technical`) | 3종 모두 실측(마우스로 1스테이지 클리어, SPACE 발사, 터치 탭·드래그) |
| 16:9 iframe·모바일에서 텍스트 판독 (`gameplay`) | 907×510~1920×1080 전 크기 스크린샷 확인, 라벨 9.5px 이상 |
| PEGI 12·13세 이상 (`gameplay`) | 해당 없음(선정적·폭력적 표현 없음) |
| 커버 3종 16:9·2:3·1:1, 제목 외 문구 금지 (`requirements/game-covers`) | 1920×1080·800×1200·800×800, 제목만 |
| 미리보기 영상 15~20초·1080p 가로/세로·무음·50MB 이하 (`game-covers`) | **제작 완료** — 18.55초·1920×1080/1080×1620·오디오 트랙 0·4.2MB/2.4MB (§7) |

---

## 4. 이번 빌드에서 원본과 달라진 점 (근거 포함)

| # | 변경 | 이유 / 근거 |
|---|---|---|
| 1 | `POPPLY_SEO` 블록 삭제(canonical·og·JSON-LD) | `popply-arcade.vercel.app` 주소가 남으면 외부 링크·교차 홍보로 읽힐 수 있음 |
| 2 | `POPPLY_ANALYTICS` 블록 삭제 | `/_vercel/insights/script.js`는 CrazyGames에서 404 |
| 3 | 제목 `Core Breaker`로 축약 | 포털 이름 제거 |
| 4 | KO 버튼·언어 사전 전환 제거, `LANG='en'` 고정 | 영어 전용 요구, 한국어 브라우저에서도 영어 유지 |
| 5 | 부모 포털 메시지(송신·수신) 무력화 | 포털 없이 단독 실행, 외부와 통신하지 않음 |
| 6 | 짧은 높이(≤600px) 레이아웃 추가 | 원본은 907×510에서 홈 콘텐츠가 위로 53px 잘리고 아래로 51px 넘쳤음(실측 `minTop=-53, maxBottom=561`). 수정 후 `32~476` |
| 7 | 결과 화면(클리어·게임오버)을 짧은 높이에서 압축하고 배경을 진하게 | 907×510에서 얼어붙은 패들이 `Stage map` 버튼 위로 비쳐 보였음 |
| 8 | 홈 사운드 버튼을 카드 우상단으로 이동 | 하단 도구 줄이 510px에서 잘렸음 |
| 9 | (v19) 결과 화면에 `Share score` 버튼 1줄 추가 | 공유 문구·링크는 CrazyGames 주소로 치환 |
| 10 | (v19) 게임오버·클리어 시 `requestAd('midgame')` + 60초 쿨다운 | CrazyGames SDK v3 권장: 사망·레벨 완료 같은 자연스러운 지점, HTML5는 콜백 3종(`adStarted`/`adFinished`/`adError`) 필수 |
| 11 | (v19) SDK v3 로더를 `crazygames.com` 호스트에서만 로드 | 로컬·다른 호스트에서 외부 요청 0건 유지 |

---

## 5. 검증 결과 (2026-12-17 최초 / 2026-12-31 v21 빌드로 재확인)

- **v21 재확인(2026-12-31)**: `crazygames/tools/build_crazygames.py` 재빌드 → `crazygames/build/index.html` 141,189B · ZIP 39.7KB · `leftover_portal_refs: 0` · `verify_crazygames.py` 12개 크기 **PROBLEMS 0**(`crazygames/test-shots/verify_crazygames.json`) · 결과 화면 광고 훅·공유 버튼은 포털 빌드 기준 `tools/share_ad_check.py` 라이브 10종 전수 PASS로 검증
- **11개 크기 전부 문제 0건** (`crazygames/test-shots/verify_crazygames.json`)
  - 데스크톱 10종: 907×510 · 1216×684 · 1077×606 · 821×462 · 1366×768 · 1920×1080 · 1536×864 · 1280×720 · 800×450 · 1080×607
  - 모바일 2종: 390×844 · 360×640 (터치)
- 907×510·800×450·1920×1080에서 **실제 마우스로 스테이지 1 클리어**(3별, 1,330점) → `Next stage` 실제 클릭 → 2스테이지 진입
- 907×510에서 **SPACE 발사·P 일시정지** 동작
- 스테이지 1 클리어 후 새로고침 → `unlocked: 2`, `stars: {1: 3}` 유지
- `localStorage['cb.lang']='ko'` 강제 후 재로드 → `lang: 'en'`
- 콘솔 오류 0 · 페이지 오류 0 · 실패 요청 0 · **외부 요청 0**
- 한국어·중국어 가시 텍스트 0건, 언어 버튼 없음, 문서 넘침 0

스크린샷: `crazygames/test-shots/cg-build-{크기}-home.png`, `-play.png`, `-clear.png`

---

## 6. 아직 남은 것

1. **CrazyGames 개발자 계정 생성·게임 업로드** — 지호 님 승인 필요(2027-01-10 제출 재개 예약).
2. **커버 3종 검수** — 지호 님 확인 전입니다(코드로 그린 시안).
3. (선택) 원본 포털에도 §4의 6~8번 레이아웃 수정 반영 — 현재는 CrazyGames 빌드에만 적용, 라이브 사이트는 그대로입니다.
4. **v21 시점 빌드 크기·해시** — §0의 최신 값(39.7 KB / `index.html` 137.9 KB / SHA-256 앞 16자 `ec943f23723b3c69`)으로 제출 화면 확인. 업로드 전 `build_crazygames.py`를 한 번 더 돌리면 동일한 `index.html`이 나옵니다.
5. **rewarded 광고** — 이번 빌드에는 없음. 부활·보상형 기능을 넣을 때만 추가.

미리보기 영상 2종은 §7대로 제작 완료했습니다(2026-12-17).

## 7. 미리보기 영상 — 제작 완료본 (2026-12-17)

| | 가로 | 세로 |
|---|---|---|
| 파일 | `crazygames/videos/core-breaker-preview-1920x1080.mp4` (사본 `downloads/`) | `crazygames/videos/core-breaker-preview-1080x1620.mp4` (사본 `downloads/`) |
| 해상도·프레임 | 1920×1080 · 60fps · H.264 High · yuv420p(tv) | 1080×1620 · 60fps · H.264 High · yuv420p(tv) |
| 길이 | 18.55초 (1113프레임) | 18.53초 (1112프레임) |
| 오디오 | **트랙 없음** (`ffprobe -select_streams a` → 0) | **트랙 없음** |
| 용량 | 4.2 MB | 2.4 MB |
| SHA-256 앞 16자 | `bd018cd0dfb4cf3d` | `0c2323c6571f5839` |

**구성 (두 영상 동일한 플레이 장면)**

| 구간 | 내용 |
|---|---|
| 0.00–1.40 | 커버 이미지 그대로(천천히 1.0→1.05 푸시인) |
| 1.40–2.90 | 홈 화면 → `Start · Stage 1` 실제 클릭(2.90초) |
| 2.90–3.45 | 플레이 화면 `TAP TO LAUNCH` → 클릭으로 공 발사(3.45초) |
| 3.45–9.05 | 1스테이지 실제 플레이 — 벽돌 파괴 4.12 / 5.48 / 9.03초, `+60` 콤보 표시 |
| 9.05–10.35 | **STAGE CLEAR · ★★★ · 1,330점** (9.73초에서 정지 구간 0.9초만 잘라냄) |
| 10.35–10.87 | `Next stage` 클릭 → 2스테이지 시작·발사(10.87초) |
| 10.87–14.38 | 2스테이지 플레이 — 벽돌 2개 파괴 |
| 14.38–18.55 | 14스테이지(Fast Lane, 16블록·장갑 2) 실제 플레이로 마무리 |

- 가로는 게임이 프레임을 꽉 채웁니다(검은 여백·잘림 없음). 세로는 커버를 그대로 쓴 2:3 구도로, 커버의 벽돌 벽 자리에 실제 플레이 창(1080×608)이 들어갑니다. 제목·부제 위치는 커버와 동일 좌표입니다.
- 마우스 커서·"Play Now" 문구·앱 아이콘·검은 화면 전환 없음.
- 세로 영상 캡션 `24 STAGES · 3 STARS · NO INSTALL`은 게임 사실 그대로입니다(스테이지 24개, 별 1~3개, 웹 실행).

**재현 명령 (같은 프레임이 나옵니다)**

```bash
cd work/arcade-portal
L=$PWD/tools/libs; F=$PWD/tools/fonts.conf
LD_LIBRARY_PATH=$L FONTCONFIG_FILE=$F python3 crazygames/tools/capture_cb.py --aspect land --take land_main
LD_LIBRARY_PATH=$L FONTCONFIG_FILE=$F python3 crazygames/tools/capture_cb.py --aspect land --take land_dense --stage 14 --prelaunch 0.5 --play2 6
LD_LIBRARY_PATH=$L FONTCONFIG_FILE=$F python3 crazygames/tools/make_portrait_backdrop.py
python3 crazygames/tools/build_preview_videos.py
```

녹화는 실시간 캡처가 아니라 가상 시간(rAF·performance.now 고정)으로 프레임을 한 장씩 떠서 만들었습니다. 그래서 60fps가 정확하고, 같은 시드면 같은 영상이 다시 나옵니다. 시작/중간/끝 확인용 정지 프레임은 `crazygames/videos/keyframes/`에 있습니다.
