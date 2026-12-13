# Popply (포플리) — 브라우저 미니게임 포털

설치도, 가입도, 결제도 없이 **1초에 켜지는 무료 HTML5 게임 포털**입니다.
영어/한국어를 즉시 전환할 수 있고, 모든 게임·아트·사운드는 외부 의존성 없이 이 저장소 안에서 만들어집니다.

- **라이브 사이트**: <https://popply-arcade.vercel.app>
- **픽클 미니앱**: `Popply 아케이드` — `pickle://mini-app?id=49baeb78-9f5b-4de5-bac3-a821bee1eef8`
- **기획서**: [`PORTAL_PLAN.md`](PORTAL_PLAN.md)
- **문의·버그 제보**: [Issues](https://github.com/jihob873-dotcom/popply-arcade/issues)

> Popply is a free browser game portal: three hand-built HTML5 games, English/Korean, zero external dependencies, no account and no data collection. Games load in about a second and play with one finger. The plan is a small, fast catalogue funded by advertising.

---

## 지금 플레이 가능한 게임 (4종)

| # | 게임 | 장르 | 한 줄 | 조작 |
|---|---|---|---|---|
| 1 | **Stack Pulse** (스택 펄스) | 리플렉스 | 겹치는 순간을 탭해 하늘까지 블록 쌓기. 완벽한 탭이 콤보를 살립니다 | 탭 · 클릭 · 스페이스 |
| 2 | **Berry Perfect** (완벽한 수확) | 아케이드 | 가장 빨갛게 익은 순간 한 번만 탭해 수확 | 탭 |
| 3 | **2048 Blitz** (2048 블리츠) | 퍼즐 | 밀어서 타일을 합치며 60초 시계와 경쟁. **합칠 때마다 시간이 늘어납니다** | 스와이프 · 방향키 |
| 4 | **Neon Orbit** (네온 오비트) | 리플렉스 | 두 궤도를 탭으로 오가며 암석 회피. 10연속마다 완벽 회피 연출 | 탭 · 클릭 · 스페이스 |

준비 중(Soon): Merge Meadow · Beat Drop · Neon Reflex.

### 디자인 v2 (2026-12-13)

로비는 **게임이 먼저 보이는** 구조로 다시 만들었습니다 — 히어로에 신작의 실제 플레이 화면, 카드마다 그 게임의 오브젝트를 그린 16:10 썸네일(외부 이미지 0장), 장르 칩·BEST 배지·호버 애니메이션. 플레이어는 **다크 몰입 스테이지**에 상단 6개 컨트롤(홈·사운드·재시작·전체화면·닫기·BEST)과 하단 **Up next** 3종을 둡니다. 사운드 토글은 포털 값 하나로 4개 게임에 미러링됩니다.

검수는 [`QC_CHECKLIST.md`](QC_CHECKLIST.md)(8개 영역 70여 항목)와 `tools/qc_audit.py`로 자동 측정합니다. 현재 라이브 결과: **53/53 PASS · 콘솔/페이지 오류 0** ([QC_REPORT_002](QC_REPORT_002.md)).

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
├─ index.html                # 로비 + 플레이어(iframe) 단일 파일
├─ about.html privacy.html terms.html
├─ assets/legal.css
└─ games/
   ├─ neon-orbit/index.html      # 4호 · 리플렉스 (2026-12-13 v2 신작)
   ├─ stack-pulse/index.html     # 1호 · 리플렉스
   ├─ berry-perfect/index.html   # 2호 · 아케이드 (기존 quick-launch-game)
   └─ 2048-blitz/index.html      # 3호 · 퍼즐
assets/og.png                # 1200×630 공유 이미지
robots.txt sitemap.xml       # 검색 크롤러용
pickle/popply-arcade.html    # 픽클 미니앱용 단일 파일 (게임 4종 인라인)
tools/build_single.py        # site/ → 미니앱 단일 파일 빌드
tools/qc_audit.py            # QC 체크리스트 자동 측정 (로컬·라이브)
tools/shots.py               # 로비/플레이어/게임 스크린샷 일괄 촬영
tools/verify.py              # 헤드리스 회귀 검증 (데스크톱·모바일·단일파일·라이브)
tools/fonts.conf             # 이 컨테이너 전용 fontconfig (제품 코드와 무관)
shots/                       # 검증 스크린샷과 결과(_report.txt)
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

# QC 체크리스트 자동 검수 (라이브 53개 체크)
python3 tools/qc_audit.py --url https://popply-arcade.vercel.app --tag final

# 공개 배포 URL까지 실측 검증 (HTTP 200·게임 3종·법적 페이지 포함)
python3 tools/verify.py --live https://popply-arcade.vercel.app
```

- 의존성: Python 3 + Playwright(Chromium). 게임과 사이트 자체는 라이브러리가 없습니다.
- `tools/verify.py`는 콘솔 오류·페이지 오류·실패 요청 0, 가로 넘침 0, 로비/필터/검색/한영 전환, 게임 3종 실행·조작·최고점 저장, 라이브 URL까지 확인하고 통과 여부를 종료 코드로 돌려줍니다.

## 배포

Vercel 정적 배포(빌드 단계 없음). `site/` 폴더를 그대로 올립니다.

```bash
cd site
vercel link --project popply-arcade --scope jihob873-7259s-projects
vercel deploy --prod --yes
```

## 설계 원칙

- **외부 의존성 0**: CDN·웹폰트·이미지 파일·트래커 없음. 썸네일은 인라인 SVG, 사운드는 Web Audio 합성, 아이콘은 인라인 SVG, 파비콘은 data URI.
- **모바일 우선**: 390×844에서 한 손 조작, 1280×800에서도 화면을 채우며 가로 넘침이 없습니다.
- **게임은 iframe으로 격리**: 게임 CSS/JS가 로비와 섞이지 않고, 각 게임을 단독 URL로도 열 수 있습니다.
- **개인정보를 모으지 않음**: 계정·가입 양식·서버 프로필이 없고, 점수와 설정은 기기 브라우저에만 저장됩니다.

## 수익화 현황

광고는 아직 켜지 않았습니다. AdSense(디스플레이·H5 게임 광고)는 게임 수와 콘텐츠가 쌓인 뒤 신청할 예정이며, 신청·`ads.txt` 배치는 운영자 승인 후에만 진행합니다. 자세한 판단 근거와 단가 가정은 [`PORTAL_PLAN.md`](PORTAL_PLAN.md) 5장에 있습니다.

## 라이선스

게임·아트워크·코드와 Popply 이름·로고는 운영자의 소유입니다. 개인적으로 플레이하고 링크를 공유하는 것은 자유롭지만, 복제·재판매·재배포는 허용하지 않습니다([이용약관](https://popply-arcade.vercel.app/terms.html)).
