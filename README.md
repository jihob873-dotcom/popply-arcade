# Popply (포플리) — 브라우저 미니게임 포털

설치도, 가입도, 결제도 없이 **1초에 켜지는 무료 HTML5 게임 포털**입니다.
영어/한국어를 즉시 전환할 수 있고, 모든 게임·아트·사운드는 외부 의존성 없이 이 저장소 안에서 만들어집니다.

- **라이브 사이트**: <https://popply-arcade.vercel.app>
- **픽클 미니앱**: `Popply 아케이드` — `pickle://mini-app?id=49baeb78-9f5b-4de5-bac3-a821bee1eef8`
- **기획서**: [`PORTAL_PLAN.md`](PORTAL_PLAN.md)
- **문의·버그 제보**: [Issues](https://github.com/jihob873-dotcom/popply-arcade/issues)

> Popply is a free browser game portal: ten hand-built HTML5 games, English/Korean, zero external dependencies, no account and no data collection. Games load in about a second and play with one finger. The plan is a small, fast catalogue funded by advertising.

---

## 지금 플레이 가능한 게임 (10종)

| # | 게임 | 장르 | 한 줄 | 조작 |
|---|---|---|---|---|
| 1 | **Core Breaker** (코어 브레이커) | 스테이지 | 24개 스테이지를 차례로 격파. **빨라진 공 · 파워업 캡슐 4종(멀티·확장·레이저·불꽃) · 폭발 블록 · 오버드라이브 게이지** | 드래그 · 탭 · 방향키 |
| 2 | **Neon Orbit** (네온 오비트) | 리플렉스 | 두 궤도를 탭으로 오가며 암석 회피. 10연속마다 완벽 회피 연출 | 탭 · 클릭 · 스페이스 |
| 3 | **Stack Pulse** (스택 펄스) | 리플렉스 | 겹치는 순간을 탭해 하늘까지 블록 쌓기. 완벽한 탭이 콤보를 살립니다 | 탭 · 클릭 · 스페이스 |
| 4 | **Berry Perfect** (완벽한 수확) | 아케이드 | 가장 빨갛게 익은 순간 한 번만 탭해 수확 | 탭 |
| 5 | **2048 Blitz** (2048 블리츠) | 퍼즐 | 밀어서 타일을 합치며 60초 시계와 경쟁. **합칠 때마다 시간이 늘어납니다** | 스와이프 · 방향키 |
| 6 | **Beat Drop** (비트 드롭) | 리듬 | 4레인으로 떨어지는 노트를 판정선에서 받아내고, 클리어하면 더 빠른 트랙이 열립니다 (100 → 125 → 145 BPM) | D F J K · 1 2 3 4 · 레인 탭 |
| 7 | **Merge Meadow** (머지 메도우) | 퍼즐 | 6열 밭에 열매를 떨어뜨려 같은 열매끼리 합체. 6스테이지+엔들리스, 남은 열매로 별 1~3개 | 열 탭 · ←→ · SPACE |
| 8 | **Sky Hopper** (스카이 호퍼) | 아케이드 | 구름을 밟고 자동 점프로 하늘을 오르며 스프링·부서지는 구름·바람을 넘고 별을 모읍니다. 12스테이지 + 엔들리스 | ← → / A D · 드래그 · 포인터 |
| 9 | **Orbit Snap** (오빗 스냅) | 아케이드 | 화면 아무 곳이나 탭해 **중력 앵커**를 걸면 날아가는 코어가 그쪽으로 휘어 노드·폭탄을 연쇄로 터뜨립니다. 12스테이지 + 서지 엔들리스 | 탭 · 클릭 · 방향키+SPACE |
| 10 | **Slamlane** (슬램레인) | 스테이지 | 3D 야간 질주. 차량을 스쳐 게이지를 채우고 가득 차면 **슬램**으로 돌진. 12스테이지 · 나이트 런 엔들리스 — 점프 램프·역주행·장갑 트럭 보스·하이퍼 슬램 | ← → · 드래그 · SPACE |

준비 중(Soon): 없음 — 열 게임 모두 라이브입니다.

### 디자인 v20 (2026-12-30) — 포털 셸 AI 티 제거

포털 홈(`site/index.html`)의 셸만 다듬었습니다. 게임 10종·플레이어·저장 키·postMessage 계약은 그대로입니다. 감사·변경 표는 [`DESIGN_REVIEW_v20.md`](DESIGN_REVIEW_v20.md).

- **히어로**: eyebrow pill·점멸 점·방사광 3겹·카드 테두리/그림자를 삭제. 종이 위 열린 레이아웃(왼쪽 타이포·오른쪽 딥 다크 아트). 모바일은 제목→설명→Play→아트 순서라 첫 화면 안에 Play 버튼이 들어옵니다.
- **액센트 1색**: 바이올렛(강조)+잉크(행동). 그라디언트 텍스트·광택 스윕·방사광·글로우·`achGlow` 애니메이션 제거. 상태색은 NEW/HOT만.
- **통계·계속하기 밴드**: 그림자 카드 4장 → 얇은 규칙선 밴드. "Best records" 가짜 진행 바(0에서도 3%) 삭제. "Pick your mode" 다크 슬래브 2장 → "Continue playing" 라이트 2열(스테이지 맵 24칸 진행 + 2048 타임어택).
- **게임 카드**: 아트 위 라벨을 배지(있을 때만)+i 버튼만으로. 장르 중복·모드 배지·아트 칩 제거, 메타는 제목·설명(모바일 3줄)·`모드 · 특징` 한 줄. 호버 scale 1.05→1.02, 광택 스윕 삭제.
- **업적**: 🔒 이모지·전체 흐린 카드 → 배지 글리프(잠김 회색·달성 금색), 모바일 2열.
- **소개**: 좌측 공백 해소(전폭 소개 + 게임별 설명 2열 컬럼). "six small games" → "ten".
- **상세 시트**: 뷰포트보다 길 때 위가 잘리던 grid 중앙 정렬을 flex+auto margin으로 수정, 아트 16:9, 하단 Play+Close 한 줄.
- **모바일 헤더**: sticky 해제(스크롤하면 사라짐).
- 검증: qc 96/96 · verify 81/81 · playtest(데스크톱 4배치+모바일+static) blocker 0 / major 0 / minor 0 · 단일파일 773KB 재빌드.

### 디자인 v8 (2026-12-19)

- **Core Breaker 전면 개편 — "느리고 밋밋한 벽돌깨기" 탈피**:
  - **속도**: 기본 공 속도를 필드 기하평균(`√(W·H)`) 기준으로 바꿔 1스테이지 약 690px/s(1440 프레임 실측 696px/s, 기존 492px/s)에서 스테이지 24 약 1,400px/s까지. 패들에 맞을 때마다 미세 가속(rally 최대 ×1.32), 패들 속도를 실은 스매시 각도(±1.2rad), 가장자리 타격은 `SMASH!` 보너스.
  - **파워업 캡슐 4종**(블록 파괴 시 낙하, 1스테이지 첫 2개 파괴는 확정 드롭, 이후 약 5개마다 확정): `MULTI`(공 3개 분열, 최대 5개) · `WIDE`(패들 1.42배, 12초) · `LASER`(패들 양끝에서 0.3초마다 에너지탄, 10초) · `FIRE`(강철 외 블록을 관통하고 부술 때 폭발, 8초).
  - **오버드라이브 게이지**: 연쇄 타격으로 차는 HUD 게이지. 가득 차면 5.5초 오버드라이브 — 관통 불꽃 공 · 점수 ×2 · 이동속도 ×1.18 · 패들 확장, 파괴할 때마다 시간 소폭 연장.
  - **폭발 블록(BOMB)**: 8개 스테이지에 배치. 파괴하면 3×3 이웃 블록에 1 대미지(폭탄끼리 연쇄 폭발).
  - **멀티볼**: 공이 여러 개일 때 마지막 공을 잃을 때만 목숨 1 감소.
  - **계약 유지**: 24스테이지·`cb.*` 키·`postMessage`·`__CB` 훅(상태에 `balls`·`od`·`power` 추가, `spawnPower/givePower/overdrive/blast` 테스트 훅).
- **9호 Orbit Snap — 참신한 오리지널 트위스트**: 벽돌깨기·2048 같은 기존 장르 클론이 아니라 **중력 앵커 스냅**이 핵심 규칙.
  - **규칙**: 코어가 경기장을 스스로 튕겨 다닙니다. 화면 아무 곳이나 **탭**(또는 방향키 조준+SPACE, PC)하면 그 지점에 0.24초짜리 중력 앵커가 열려 코어의 진행 방향이 앵커 쪽으로 꺾입니다(최대 약 58°). 충전 3개(0.8초마다 회복), 코어가 앵커에 닿으면 `SNAP +50×콤보`.
  - **노드 3종**: 일반 노드, 2회 타격 장갑 노드, 폭탄 노드(반경 0.24 안의 노드를 연쇄 폭발). 1.8초 안의 연쇄로 콤보 배율 ×1~×8, 콤보가 오를수록 펜타토닉 판정음이 올라갑니다.
  - **모드**: 12스테이지(14~26초 제한, 클리어 별 1~3개 — 남은 시간 45%/20% 기준) + **서지 엔들리스**(22초 시계, 노드 파괴마다 +0.55초, 판을 비우면 다음 웨이브·+2초).
  - **모바일 60fps 규칙**: `shadowBlur` 0, 그라디언트는 리사이즈 시 배경 캐시 1회, DPR ≤ 2, `backdrop-filter` 0, HUD dirty-check, `prefers-reduced-motion` 존중.
  - **계약**: `os.best`·`os.mute`·`os.lang`·`os.progress`, `postMessage(score | progress | stage | lang)` (포털은 `popply.osprogress`에 별도 보관), `window.__OS` 훅(`state`·`progress`·`stages`·`nextAnchor`·`autoPlay`·`forceClear`·`forceOver`).
- **포털 v8**: 카탈로그 9종(아케이드 4종), 16:10 SVG 썸네일(`orbit-snap`), 업적 '아홉 게임 모두'(기록 9종), 상세 시트·Up next·OG 카드(`assets/og-orbit-snap.png`)·sitemap·about/terms/README 9종 기준.
- **검증(로컬)**: QC 85/85 · verify 66/66 · 실제 플레이테스트 blocker 0 / major 0 / minor 0 (Core Breaker 1~3스테이지 12.2/8.7/6.1초, Orbit Snap 1스테이지 3.3초·실탭 3회·시간 72% 잔여).

### 디자인 v7 (2026-12-19)

- **8호 Sky Hopper**: 구름·발판·스프링 부스터·움직이는 발판·부서지는 구름·바람을 지나 목표 고도에 닿는 수직 점프 아케이드. 12스테이지(목표 30m→202m, 별 1~3개 판정·해금 저장) + 엔들리스 최고 고도.
- **손맛**: 착지 스쿼시·점프 스트레치, 스프링 코일 압축·방출과 파티클, 별 수집 히트스톱(40~50ms)·링 충격파·펜타토닉 상승음, trauma 기반 사인 카메라 흔들림, Web Audio 실시간 합성(오디오 파일 0).
- **모바일 60fps 규칙**: 캔버스 `shadowBlur` 0(반투명 외곽 레이어로 대체), 그라디언트 리사이즈 시 1회 캐싱, DPR 상한 2, 플레이 화면 `backdrop-filter` 0, HUD dirty-check, `prefers-reduced-motion` 존중.
- **포털**: 카탈로그 8종·NEW 배지·16:10 SVG 썸네일(`sky-hopper`), 업적 '여덟 게임 모두', SOON 비움(작업 중 섹션 숨김), about/terms/sitemap/README 8종 기준, OG 카드 `assets/og-sky-hopper.png`.
- **계약**: `sh.best`·`sh.lang`·`sh.mute`·`sh.progress`, `postMessage(score | home | lang | progress)` (포털은 `popply.shprogress`에 별도 보관 — Core Breaker 진행을 덮지 않음), `window.__SH` 훅.

### 디자인 v4 (2026-12-14)

- **6호 Beat Drop**: 4레인 리듬 아케이드. 3트랙(100/125/145 BPM) 잠금 해제, 별 1~3개(정확도 75%·90%), PERFECT/GREAT/GOOD 판정과 콤보 배율 ×1~×4, 에너지 게이지 실패 조건, 트랙별 스크롤 속도.
- **오디오 파일 0개**: 킥·스네어·하이햇·베이스·리드를 Web Audio로 실시간 합성하고, 노트 판정음은 A단조 펜타토닉(440/523/659/784Hz)으로 레인별 음정을 냅니다. 히트음이 곡과 같은 조성이라 타격감이 음악 위에 얹힙니다.
- **판정 동기**: 비주얼·판정·음악 스케줄이 모두 `performance.now()` 기준 한 타임라인에서 계산되고, 첫 비트는 시작 시점에 맞춰 예약됩니다. 실제 키 입력으로 13/13 PERFECT, 모바일 레인 터치로 3/3 PERFECT를 반복 확인했습니다.
- **카탈로그 6종**: 로비 카드·썸네일·상세 시트·업적(여섯 게임 모두 기록)·SEO JSON-LD·sitemap·OG 카드(`og-beat-drop.png`)까지 6번째 게임 기준으로 확장.

### 디자인 v3 (2026-12-13)

- **스테이지 캠페인**: 5호 **Core Breaker** — 24스테이지, 별 1~3개, 스테이지 맵, 다음 스테이지 즉시 도전, `localStorage` 진행 저장.
- **나의 아케이드**: 로비 상단에 총 별(★/72), 클리어 스테이지(/24), 최고 기록 합계, 업적 배지를 실시간 반영하는 진행 밴드.
- **업적 8종**: 첫 불꽃·별 수집가·코어 잠수·무결점·아케이드 탐험가·별자리·절반 통과·코어 브레이커. 달성 시 플레이 중 토스트.
- **모드 구분**: 스테이지 챌린지 / 타임어택 / 엔들리스 배지를 카드·상세 시트·플레이어에 표시. 카드의 `i` 버튼은 게임 상세(긴 설명·조작 키캡·기록·진행)를 엽니다.
- **플레이어 프레임**: 스테이지 진행 칩, HOW, 미션, 조작 키캡, BEST를 상단에 정리. 베리 퍼펙트는 세로 560px 프레임으로 타이트하게 표시.
- **사운드/언어**: 포털 토글이 5개 게임 모두에 미러링.

검수는 [`QC_CHECKLIST.md`](QC_CHECKLIST.md)(10개 영역 · 실제 플레이테스트 PT 10항목 · 스테이지 S 10항목 포함)로 자동 측정합니다. 최신 결과는 아래 v8 항목과 QC 리포트를 봅니다.

### 2048 Blitz 설계 메모 — 3호의 손맛 기준

- **규칙은 첫 2초에 보인다**: 4×4 보드에 2·2 타일 두 개로 시작, 스와이프 한 번이면 합쳐진다.
- **한 판이 짧고 다시 하게 된다**: 60초에서 시작하고, 합체할 때마다 `0.45 + 타일값×0.012`초(최대 3초)가 더해진다. 잘하면 판이 길어지고, 못하면 1분 안에 끝난다.
- **실패가 억울하지 않다**: 시간이 없어서 끝나거나(Time's up), 자리가 없어서 끝난다(No moves left) — 둘 다 내 판단의 결과다.
- **피드백**: 합체음은 타일 단계(2→4→8…)마다 음이 올라가고, 연속 합체 콤보에서 한 음 더 얹힌다. 점수는 합체 지점에서 `+12` 같은 배지로 떠오르고, 신기록은 화면 배지와 팡파르로 알린다.
- **저장**: `bl.best`(최고점) / `bl.mute`(소리) / `bl.lang`(언어). 포털은 `popply.best.2048-blitz`에 사본을 두어, 저장소가 비어 있는 웹뷰에서도 최고점을 보여준다.

---

## 저장소 구조

```text
site/                        # 그대로 배포되는 정적 사이트 (의존성 0)
├─ index.html                # 로비 + 플레이어(iframe) 단일 파일 (v22)
├─ about.html privacy.html terms.html
├─ assets/legal.css og.png og-<game>.png
└─ games/
   ├─ core-breaker/index.html    # 5호 · 스테이지 (24 stages, 파워업·오버드라이브)
   ├─ neon-orbit/index.html      # 4호 · 리플렉스
   ├─ stack-pulse/index.html     # 1호 · 리플렉스
   ├─ berry-perfect/index.html   # 2호 · 아케이드
   ├─ 2048-blitz/index.html      # 3호 · 퍼즐
   ├─ beat-drop/index.html       # 6호 · 리듬
   ├─ merge-meadow/index.html    # 7호 · 머지 퍼즐
   ├─ sky-hopper/index.html      # 8호 · 수직 점프
   ├─ orbit-snap/index.html      # 9호 · 중력 앵커 스냅 (12 stages + surge)
   └─ slamlane/index.html        # 10호 · 3D 야간 질주 (12 stages + Night Run)
robots.txt sitemap.xml       # 검색 크롤러용
pickle/popply-arcade.html    # 픽클 미니앱용 단일 파일 (게임 10종 인라인, 785KB)
tools/build_single.py        # site/ → 미니앱 단일 파일 빌드
tools/qc_audit.py            # QC 체크리스트 자동 측정 (로컬·라이브)
tools/playtest.py            # 실제 마우스/키보드/터치 플레이테스트 + 스테이지 정적 검사
tools/deploy_vercel.py       # Vercel REST API 프로덕션 배포 (CLI 없이)
tools/shots.py               # 로비/플레이어/게임 스크린샷 일괄 촬영
tools/verify.py              # 헤드리스 회귀 검증 (데스크톱·모바일·단일파일·라이브)
tools/fonts.conf             # 이 컨테이너 전용 fontconfig (제품 코드와 무관)
shots/                       # 검증 스크린샷과 결과
PORTAL_PLAN.md               # 기획서
```

### 게임 계약(convention)

게임을 하나 더 붙이는 비용은 **폴더 하나 + 카탈로그 배열 한 줄**입니다.

| 항목 | 규칙 |
|---|---|
| 최고점 | `localStorage[<prefix>.best]` — 카탈로그의 `bestKey`와 일치해야 로비에 표시됨 |
| 언어 | `localStorage[<prefix>.lang]` — 로비가 전환 시 함께 기록 |
| 점수 알림 | `parent.postMessage({source:'popply-game', type:'score', game:'<id>', score, best}, '*')` |
| 홈 | `parent.postMessage({source:'popply-game', type:'home', game:'<id>'}, '*')` |
| 포털 → 게임 | `{source:'popply', type:'best', best}` · `{source:'popply', type:'lang', lang}` |

---

## 개발

```bash
# 로컬 실행 (로비: http://localhost:8000)
cd site && python3 -m http.server 8000

# 미니앱 단일 파일 재빌드
python3 tools/build_single.py

# 헤드리스 검증 — 데스크톱 1280×800, 모바일 390×844, 단일 파일
python3 tools/verify.py

# QC 체크리스트 자동 검수 (라이브 63개 체크)
python3 tools/qc_audit.py --url https://popply-arcade.vercel.app --tag live

# 실제 입력 플레이테스트 (마우스·키보드·390px 터치, 5종 + 스테이지 1→3)
python3 tools/playtest.py --tag final
python3 tools/playtest.py --static          # 24스테이지 데이터 정적 검사

# 공개 배포 URL까지 실측 검증 (HTTP 200·게임 4종 실제 실행·법적 페이지 포함)
python3 tools/verify.py --live https://popply-arcade.vercel.app

# CLI 없이 Vercel 프로덕션 배포
tools/deploy_vercel.py
```

- 의존성: Python 3 + Playwright(Chromium). 게임과 사이트 자체는 라이브러리가 없습니다.
- `tools/verify.py`는 콘솔 오류·페이지 오류·실패 요청 0, 가로 넘침 0, 로비/필터/검색/한영 전환, 게임 10종 실행·조작·최고점 저장, 스테이지 클리어·진행 저장, 라이브 URL까지 확인합니다.
- `tools/playtest.py`는 페이지 존재가 아니라 **실제 플레이 결과**를 봅니다: 점수·콤보·게임오버·1탭 재시작·음소거·입력 지연·390px 터치·더블탭 확대·스테이지 1→3 클리어와 난이도 곡선.

## 배포

Vercel 정적 배포(빌드 단계 없음). `site/` 폴더를 그대로 올립니다.

```bash
cd site
vercel link --project popply-arcade --scope jihob873-7259s-projects
vercel deploy --prod --yes
```

## 설계 원칙

- **외부 의존성 0**: CDN·웹폰트·이미지 파일 없음. 방문 계측은 Vercel Web Analytics(무료, 쿠키 없음)만 쓰고, `/_vercel/insights/*` 라우트가 필요하므로 **배포는 반드시 `tools/deploy_vercel.py`(static 빌더)** 로 합니다. 일반 파일 배포로 올리면 스크립트가 404가 됩니다. 썸네일은 인라인 SVG, 사운드는 Web Audio 합성, 아이콘은 인라인 SVG, 파비콘은 data URI.
- **모바일 우선**: 390×844에서 한 손 조작, 1280×800에서도 화면을 채우며 가로 넘침이 없습니다.
- **게임은 iframe으로 격리**: 게임 CSS/JS가 로비와 섞이지 않고, 각 게임을 단독 URL로도 열 수 있습니다.
- **개인정보를 모으지 않음**: 계정·가입 양식·서버 프로필이 없고, 점수와 설정은 기기 브라우저에만 저장됩니다. 방문 집계는 Vercel Web Analytics의 익명 집계(쿠키·IP 저장 없음)뿐이며 `privacy.html`에 그대로 적혀 있습니다.

## 수익화 현황

광고는 아직 켜지 않았습니다. AdSense(디스플레이·H5 게임 광고)는 게임 수와 콘텐츠가 쌓인 뒤 신청할 예정이며, 신청·`ads.txt` 배치는 운영자 승인 후에만 진행합니다. 자세한 판단 근거와 단가 가정은 [`PORTAL_PLAN.md`](PORTAL_PLAN.md) 5장에 있습니다.

## 라이선스

게임·아트워크·코드와 Popply 이름·로고는 운영자의 소유입니다. 개인적으로 플레이하고 링크를 공유하는 것은 자유롭지만, 복제·재판매·재배포는 허용하지 않습니다([이용약관](https://popply-arcade.vercel.app/terms.html)).
