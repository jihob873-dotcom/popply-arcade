# Popply 협업 가이드

Popply(포플리)는 설치·가입·결제 없이 바로 켜지는 무료 HTML5 게임 포털입니다.
이 문서는 **채우(@hongchaeu4)를 포함한 협업자**가 같은 방식으로 작업·검수·제안할 수 있도록 최소 규칙만 정리합니다.
기준 문서는 [`QC_CHECKLIST.md`](QC_CHECKLIST.md)이고, 라이브는 <https://popply-arcade.vercel.app> 입니다.

## 1. 브랜치 · PR 흐름

- **`main`에는 직접 push하지 않습니다.** 모든 변경은 브랜치 → Pull Request → 리뷰 → `main` 병합 순서로 들어갑니다.
- 브랜치 이름:
  - `feat/<주제>` — 새 기능·개선 (예: `feat/score-share-toast`)
  - `fix/<주제>` — 버그·레이아웃 수정 (예: `fix/mobile-share-button-wrap`)
  - `game/<게임명>` — 게임별 작업 (예: `game/stack-pulse`)
  - `docs/<주제>` — 문서만
- PR 제목은 커밋 컨벤션과 같은 접두어를 씁니다. (예: `fix(stack-pulse): 결과 화면 버튼 줄바꿈`)
- 리뷰·병합 책임자는 [`@jihob873-dotcom`](https://github.com/jihob873-dotcom)입니다(`.github/CODEOWNERS`). 리뷰 없이 병합하지 않습니다.
- PR 본문은 자동으로 뜨는 템플릿(`.github/pull_request_template.md`)을 채웁니다: 변경 요약 · 관련 이슈 · 영향 범위 · 테스트 결과 · 스크린샷.
- 버그·아이디어는 Issue 템플릿(`.github/ISSUE_TEMPLATE/`)으로 먼저 남겨도 좋습니다.

## 2. 커밋 컨벤션

| 접두어 | 뜻 | 예 |
|---|---|---|
| `feat:` | 새 기능·게임·화면 | `feat(beat-drop): 결과 화면에 Share score 버튼` |
| `fix:` | 버그·깨짐 수정 | `fix(portal): 모바일 390px 가로 스크롤 제거` |
| `style:` | 문구·CSS·디자인만 (동작 변화 없음) | `style: 결과 화면 버튼 간격 정리` |
| `docs:` | 문서·주석 | `docs: CONTRIBUTING 추가` |
| `test:` | 검수 도구·검사 항목 | `test: share_ad_check에 2048-blitz 추가` |

- 한 커밋은 한 가지 일만. 게임 코드를 고치면 그 게임 이름을 scope로 적습니다: `fix(sky-hopper): …`
- 커밋 메시지 본문에는 **무엇을 · 왜 · 어떻게 확인했는지**를 2~5줄로 남깁니다.

## 3. 로컬 실행 · 빌드 · 테스트

필요 환경: Python 3.10+ · Playwright(Chromium) · `tools/libs`의 공유 라이브러리(검수 도구가 자동으로 `LD_LIBRARY_PATH`에 넣습니다).

```bash
# 정적 서버로 바로 보기
python3 -m http.server 8000 --directory site      # → http://127.0.0.1:8000

# 1) 자동 QC (포털·카탈로그·단일 파일·게임 훅) — 현재 110검사
python3 tools/qc_audit.py --tag local
python3 tools/qc_audit.py --url https://popply-arcade.vercel.app --tag my-change

# 2) 광고 기회 훅 + 결과 화면 '점수 공유' 10종 전수 — 현재 214검사
python3 tools/share_ad_check.py --tag local
python3 tools/share_ad_check.py --url https://popply-arcade.vercel.app --tag my-change

# 3) 포털·게임 10종·단일 파일 스모크 — 현재 81검사
python3 tools/verify.py

# 4) 실제 입력 플레이테스트 (원하는 게임만 골라서)
python3 tools/playtest.py --games stack-pulse,2048-blitz --tag my-change

# 5) 픽클 미니앱용 단일 파일 빌드 → pickle/popply-arcade.html (600KB 목표, 1MB 상한)
python3 tools/build_single.py

# 6) Core Breaker CrazyGames 패키지 (게임을 고쳤을 때만)
python3 crazygames/tools/build_crazygames.py
LD_LIBRARY_PATH=$PWD/tools/libs FONTCONFIG_FILE=$PWD/tools/fonts.conf \
  python3 crazygames/tools/verify_crazygames.py
```

- 결과 JSON과 스크린샷은 `shots/`에 `qc-<tag>*`, `share-ad-check-<tag>.json`, `v21-<tag>-…png` 형태로 남습니다. **스크린샷은 직접 열어 육안 확인**합니다(겹침·잘림·줄바꿈은 자동 검사가 다 잡지 못합니다).
- PR에 붙일 테스트 결과는 **실제로 돌린 명령과 통과 수**를 그대로 적습니다.
- 모바일(390px)·데스크톱(1280px) 양쪽에서 결과 화면을 확인합니다.

## 4. 배포 · 미니앱 동기화 권한

- **배포(`https://popply-arcade.vercel.app`)와 픽클 미니앱 갱신은 `main`에 병합된 변경만 대상으로, 지호 님이 실행합니다.**
  협업자 PR에서는 배포·업로드·계정 관련 명령을 실행하지 않습니다.
- 배포 도구는 Vercel CLI가 아니라 `python3 tools/deploy_vercel.py`(정적 빌더)를 씁니다. 인증 토큰은 **저장소 밖**(`../horti-team-room/credentials.json`)에 있고, 로그·커밋에 절대 남기지 않습니다.
- 미니앱 갱신은 `mini-app list`로 `seen`을 확인한 뒤 `mini-app update <id> --file work/arcade-portal/pickle/popply-arcade.html --seen <seen>`으로 합니다.
- **비밀값 금지**: API 키·토큰·비밀번호·개인 연락처·주소를 코드·문서·이슈·PR 어디에도 쓰지 않습니다. 이 저장소는 공개(public)입니다. 문의·버그 제보는 GitHub Issues로 받습니다.

## 5. 폴더 구조

```
work/arcade-portal/
├─ site/                        배포되는 정적 사이트 (Vercel 배포 대상)
│  ├─ index.html                포털 로비·플레이어 (GAMES 카탈로그, i18n, postMessage 허브)
│  ├─ games/<id>/index.html     게임 10종 (각각 단일 HTML, 외부 의존성 0)
│  ├─ assets/                   OG 카드·파비콘 등
│  └─ about.html · privacy.html · terms.html · sitemap.xml · robots.txt
├─ tools/                       검수·빌드·배포 스크립트
│  ├─ qc_audit.py               QC_CHECKLIST 항목 자동 측정 (110검사)
│  ├─ share_ad_check.py         광고 훅(P-11)·점수 공유(P-12) 10종 검수 (214검사)
│  ├─ verify.py                 포털·게임·단일 파일 스모크 (81검사)
│  ├─ playtest.py               실제 입력 플레이테스트
│  ├─ build_single.py           픽클 미니앱용 단일 파일 빌드
│  ├─ deploy_vercel.py          Vercel 정적 배포
│  └─ add_seo.py · og_cards.py · shots.py …
├─ crazygames/                  Core Breaker CrazyGames 독립 빌드·제출 문서·커버·영상
├─ pickle/popply-arcade.html    미니앱 단일 파일 (빌드 산출물)
├─ shots/                       검수 JSON·스크린샷 증거
├─ vendor/                      참고 스킬 문서
├─ QC_CHECKLIST.md              검수 기준 + 버전별 델타 (v21)
├─ PORTAL_PLAN.md · README.md · DESIGN_REVIEW_v20.md
└─ CONTRIBUTING.md · .github/   협업 규칙·템플릿
```

### 게임 10종 (`site/games/<id>/index.html`)

`core-breaker` · `slamlane` · `orbit-snap` · `stack-pulse` · `berry-perfect` · `2048-blitz` · `neon-orbit` · `beat-drop` · `merge-meadow` · `sky-hopper`

## 6. 게임을 고칠 때 지키는 계약

- **외부 요청 0** (이미지·CDN·웹폰트·외부 스크립트 없음). 모든 아트·사운드는 HTML 안에서 그려냅니다.
- **결과 화면(게임오버·클리어)**: 진입 시 `adOpportunity(when)` 1회(세션당 60초 쿨다운, CrazyGames SDK가 있으면 `requestAd('midgame')`, 없으면 포털 `postMessage({source:'popply-game', type:'ad_opportunity', game, when, score, stage})`) + 1줄 `Share score`/`점수 공유` 버튼(`Copied!`/`복사됨`, 클립보드 차단 시 `#shareBox` 선택 상자). 훅 `adInfo`·`shareInfo` 노출. 자세한 기준은 `QC_CHECKLIST.md` P-11·P-12.
- **저장 키**: 최고점 `*.best` · 언어 `*.lang` · 음소거 `*.mute`, 게임별 진행 키. 포털 토글이 전 게임에 미러링됩니다.
- **포털 메시지**: `{source:'popply-game', type:'score'|'home'|'lang'|'progress'|'ad_opportunity', game, …}`.
- **테스트 훅**: `window.__XX`(`state`·`start`·`forceOver`·`forceClear`·`adInfo`·`shareInfo` …) — `qc_audit.py`·`share_ad_check.py`·`playtest.py`가 씁니다.
- **모바일 60fps 규칙**: 실시간 `shadowBlur` 금지 · 그라디언트는 리사이즈 1회 캐싱 · `DPR ≤ 2` · `backdrop-filter` 금지 · HUD DOM dirty-check.
- 게임을 새로 추가하면: `site/games/<id>/index.html` → `site/index.html`의 `GAMES`·`THUMBS` → `tools/build_single.py`의 `GAMES` → `tools/qc_audit.py`의 `OVER_HOOK`/`OVER_FN`/`AD_SHARE_GAMES` → `tools/share_ad_check.py`의 `GAMES`/`TEXT_WORDS` → `sitemap.xml`·`about` 문구.
