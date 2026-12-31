# Popply QC 검수 기준 (v1.1)

> 대상: `work/arcade-portal` — 웹 포털 `https://popply-arcade.vercel.app` + 게임 5종(코어 브레이커 포함) + 픽클 미니앱(`49baeb78-9f5b-4de5-bac3-a821bee1eef8`)
> 작성: 2026-12-13 · 근거: 지호 님 지시("게임에 집중 · 웹 디자인 전면 개편 · 검수 항목을 만들어 지속적으로 키워줘")
> v1.1(2026-12-13): **실제 플레이테스트(PT)**와 **스테이지 진행/난이도 곡선(S)** 영역 추가 — 페이지·요소 존재가 아니라 손으로 만졌을 때의 결과를 출시 게이트에 넣는다.
> 이 문서는 **선택 기준이 아니라 출시 게이트**다. 아래 기준을 만족하지 못하면 배포하지 않는다.

---

## 0. 운영 규칙

| 항목 | 규칙 |
|---|---|
| 심각도 | **Blocker**(출시 불가) · **Major**(당일 수정) · **Minor**(다음 주) |
| 판정 | 각 항목은 `PASS` / `FAIL` 두 가지로만 적는다. 애매하면 FAIL이다. |
| 증거 | 모든 FAIL에는 수치·스크린샷 경로·재현 절차 중 최소 1개를 붙인다. |
| 자동 측정 | `python3 tools/qc_audit.py --url <주소> --tag <회차>` → `shots/qc-<회차>.json`. 체크 ID가 이 문서의 ID와 1:1로 대응한다. |
| 수동 측정 | 자동화가 못 잡는 항목(디자인 인상, 손맛, 3초 룰)은 스크린샷을 **직접 열어 보고** 판정하고, 판정 문장을 리포트에 남긴다. |
| 회차 | 파일명 `QC_REPORT_<NNN>.md`. 새 검수는 이전 리포트의 FAIL이 모두 닫혔는지부터 확인한다. |
| 릴리스 게이트 | Blocker 0 · Major 0 · 콘솔/페이지 오류 0 · 404 0 · 가로 스크롤 0 일 때만 `vercel deploy --prod`. |

---

## A. 비주얼 / 포털 디자인 (V)

| ID | 검수 항목 | 통과 기준 | 측정 방법 | 심각도 |
|---|---|---|---|---|
| V-01 | 첫 화면 임팩트 | 390×844 첫 화면에 **플레이 가능한 진입점**이 1개 이상 보이고, 히어로가 화면 높이의 45%를 넘지 않는다 | `above_fold_play`, 스크린샷 육안 | Major |
| V-02 | 히어로가 게임을 보여준다 | 히어로 아트가 해당 게임의 **실제 플레이 화면**(보드·타워·궤도 등)을 재현하고, 텍스트만 있는 카드가 아니다 | 스크린샷 육안 | Major |
| V-03 | 썸네일 = 게임 화면 | 카드 썸네일마다 그래픽 요소 6개 이상, 게임의 실제 오브젝트(블록·베리·타일·행성)가 보이고, 단순 이모지/텍스트 박스가 아니다 | `thumbnails_have_art`, 육안 | Blocker |
| V-04 | 썸네일 생동감 | 라이브 카드 썸네일에 CSS 애니메이션(움직이는 오브젝트) 1개 이상, `prefers-reduced-motion`에서 정지 | DOM `animationName` 검사, 육안 | Minor |
| V-05 | 컬러 위계 | 배경/표면/본문/강조 4단이 구분되고, 강조색은 한 화면에 2계열 이하. 파스텔만으로 화면을 채우지 않는다 | 스크린샷 육안 | Major |
| V-06 | 타이포 위계 | 제목 대비 본문 크기비 ≥ 1.6배, 본문 ≥ 14px(모바일 13px), 자간 -0.02em 이하의 큰 제목 1개 | DOM 폰트 크기 측정 | Major |
| V-07 | 여백/정렬 | 카드 그리드 간격이 390에서 12~16px, 1440에서 16~24px로 일정. 카드 높이 편차 ±8px 이내 | 스크린샷·rect 측정 | Minor |
| V-08 | 아케이드 톤 일관성 | 로비(밝은 톤)와 플레이 프레임(어두운 몰입 톤)이 **의도된 대비**로 읽히고, 중간에 어중간한 톤이 없다 | 스크린샷 육안 | Major |
| V-09 | 호버/포커스 반응 | 데스크톱에서 카드 호버 시 4px 이내 부상 + 플레이 오버레이 표시, 120~260ms 이징 | DOM/육안 | Minor |
| V-10 | 배지 위계 | NEW/HOT/BEST 배지가 겹치지 않고, 배지 3종 이하. '준비 중' 카드는 플레이 카드와 명확히 구분 | 스크린샷 육안 | Minor |
| V-11 | 이미지 0장 원칙 | 외부 CDN·웹폰트·이미지 파일 요청 0 (아트는 인라인 SVG/CSS) | 네트워크 요청 목록 | Minor |
| V-12 | 다크 모드 | `prefers-color-scheme: dark`에서 본문 대비 4.5:1 이상 유지(또는 명시적으로 라이트 고정 + `color-scheme: light`) | 육안·contrast 측정 | Minor |

## B. 게임 플레이 & 손맛 (J)

| ID | 검수 항목 | 통과 기준 | 측정 방법 | 심각도 |
|---|---|---|---|---|
| J-01 | 3초 룰 | 시작 후 3초 안에 (a) 조작법 한 줄, (b) 첫 입력 유도, (c) 조작 대상이 화면에 보인다 | 육안 + 스크린샷 | Blocker |
| J-02 | 첫 입력까지 시간 | 카드 클릭 → 게임 시작 버튼 노출까지 1.5초 이내(로컬), 4초 이내(라이브) | `game_<id>_ready` | Major |
| J-03 | 효과음 | 시작·핵심 성공·실패에 Web Audio 합성음이 있고, AudioContext가 실제로 생성된다 | `game_<id>_audio` + 육안/청취 | Blocker |
| J-04 | 음소거 | 게임 안에서 1탭으로 음소거, 상태가 `localStorage`에 남고 재시작 후 유지 | 훅/수동 | Major |
| J-05 | 시각 피드백 | 성공 시 파티클 또는 스케일 팝, 실패 시 화면 흔들림/플래시 중 1개 이상 | 육안 + 코드 확인 | Major |
| J-06 | 콤보/연속 보상 | 연속 성공에 대한 가시적 보상(콤보 배지·음 상승·배율)이 있다 | 육안 | Major |
| J-07 | 최고점 저장 | `localStorage[<prefix>.best]` + 포털 사본 `popply.best.<id>` 둘 다 갱신, 새로고침 후 카드 배지 유지 | 훅·새로고침 | Blocker |
| J-08 | 재시작 1탭 | 결과 화면에서 **화면 아무 곳 1탭**으로 새 판 시작(버튼까지 2탭이면 FAIL) | `game_<id>_restart_one_tap` | Blocker |
| J-09 | 조작 반응성 | 입력 지연 체감 0: 포인터다운 즉시 상태 변화, 스와이프는 125ms 애니메이션 중 다음 입력을 큐잉/플러시 | 육안·코드 확인 | Major |
| J-10 | 3입력 지원 | 터치·마우스·키보드(스페이스/방향키) 모두 동작, 게임별 힌트 문구 표기 | 수동 | Major |
| J-11 | 실패 이유 명시 | 끝났을 때 이유를 문장으로 보여준다(시간 종료/자리 없음/빗나감 등) | 육안 | Major |
| J-12 | 한 판 길이 | 30초~2분. 5분 초과 세션 없음 | 수동 3판 | Minor |
| J-13 | 한/영 | 게임 내 모든 UI 문구가 언어 토글을 따르고, 로비 언어와 어긋나지 않는다 | `game_<id>` lang 훅 | Major |

## C. 기술 / 성능 / 오류 (T)

| ID | 검수 항목 | 통과 기준 | 측정 방법 | 심각도 |
|---|---|---|---|---|
| T-01 | 콘솔 오류 | 로비·게임 4종·법적 페이지 콘솔 error 0 | `qc_audit` problems | Blocker |
| T-02 | 페이지 오류 | uncaught exception 0 | 동일 | Blocker |
| T-03 | 실패 요청 | 4xx/5xx, net::ERR 0 | 동일 | Blocker |
| T-04 | 깨진 링크 | 사이트 내 `<a href>` 전부 HTTP 200 (외부 링크 제외) | 크롤 | Blocker |
| T-05 | 가로 스크롤 | 360·390·768·1440에서 `scrollWidth ≤ innerWidth` | `no_hscroll_*` | Blocker |
| T-06 | 게임 프레임 넘침 | iframe 안 게임 문서도 가로 넘침 0 | `game_<id>_no_hscroll` | Major |
| T-07 | 무게 | 로비 HTML 160KB 이하(게임 5종 인라인 SVG 포스터 포함), 전체 요청 500KB 이하, 요청 수 10개 이하 | `page_weight_*` | Minor |
| T-08 | DOM 크기 | 로비 DOM 2,000 노드 이하 | `dom_nodes_*` | Minor |
| T-09 | 반응 속도 | 로비 로드 1.5초 이내(로컬), 게임 로드 1.5초 이내 | perf 측정 | Major |
| T-10 | 저장소 | 게임별 키 네임스페이스 분리(`sp.*`, `bp.*`, `bl.*`, `no.*`), 키 충돌 0 | 코드/DOM | Major |
| T-11 | iframe 격리 | 게임 CSS/JS가 로비를 오염시키지 않음(로비 스타일 변화 0) | 육안 | Minor |
| T-12 | 런타임 폴백 | 미니앱에서 `srcdoc` 미렌더 시 Blob 폴백 동작 | 수동(픽클) | Major |
| T-13 | 리사이즈 | 창 회전/리사이즈 후 캔버스·레이아웃 재계산, 넘침 0 | 수동 | Major |

## D. 수익화 / 운영 / 정책 (P)

| ID | 검수 항목 | 통과 기준 | 측정 방법 | 심각도 |
|---|---|---|---|---|
| P-01 | 법적 페이지 | `about/privacy/terms` HTTP 200, 본문 400자 이상, 플레이스홀더 0 | `legal_*` | Blocker |
| P-02 | 법적 링크 | 푸터에서 3개 모두 연결 | `legal_links_in_footer` | Major |
| P-03 | 광고 방해 없음 | 플레이 프레임 안에 광고·팝업·외부 스크립트 0 (현재 광고 미탑재 유지) | 코드/네트워크 | Blocker |
| P-04 | SEO 기본 | title 10~65자, description 50~170자, og:title/og:description/og:image, canonical | `meta_*`, `og_tags`, `canonical` | Major |
| P-05 | 크롤러 파일 | `robots.txt` 200 + `sitemap.xml` 200(게임 URL 포함) | HTTP | Minor |
| P-06 | 구조화 데이터 | JSON-LD 1개 이상(WebSite/ItemList) | DOM | Minor |
| P-07 | 콘텐츠 두께 | 각 게임에 제목·설명·조작법·팁 텍스트가 페이지에 존재(캔버스뿐인 빈 페이지 금지) | 육안/DOM 텍스트 | Major |
| P-08 | 언어 전환 | EN/KO 토글이 로비·카드·플레이어·게임까지 전파, `html[lang]` 갱신 | 수동 | Major |
| P-09 | 공유 | 최고점 챌린지 딥링크(`#play=<id>&c=<n>`) 동작, 문구 표시 | `deep_link` | Minor |
| P-10 | 개인정보 | 계정·쿠키·추적 스크립트 0, 저장은 localStorage만 | 코드 | Blocker |
| P-11 | 게임오버 광고 기회 훅 | **10종 전체**가 **게임오버/클리어 결과 화면 진입 시 광고 기회 1회**를 보낸다 — 포털 `postMessage({source:'popply-game', type:'ad_opportunity', game, when:'gameover'|'clear', score})` 또는 CrazyGames 빌드의 `window.CrazyGames.SDK.ad.requestAd('midgame', {adStarted, adFinished, adError})`. **세션당 60초 쿨다운**으로 연속 요청 0. SDK 없는 로컬·라이브에서 콘솔 오류 0. 포털은 광고를 띄우지 않고 `popply.adOpps`에 횟수만 기록 | `game_<id>_ad_opportunity`, `tools/share_ad_check.py` | Major |
| P-12 | 결과 화면 점수 공유 | **10종 전체** 결과 화면(게임오버·클리어)에 `Share score`/`점수 공유` 버튼 **1줄**(nowrap) — 점수·스테이지·`https://popply-arcade.vercel.app/#play=<id>&c=<score>` 텍스트를 `navigator.share` 또는 `navigator.clipboard.writeText`(폴백 `execCommand('copy')`)로 복사하고 `Copied!`/`복사됨` 피드백 1.6초. 클립보드가 막힌 미니앱 웹뷰에서는 같은 문구를 길게 눌러 복사할 수 있는 선택 상자를 보여준다. 390px·1280px에서 줄바꿈·겹침 0, 가로 스크롤 0 | `game_<id>_share_button`, `tools/share_ad_check.py` | Major |
| P-13 | 목표 세션 3분+ | **Poki Player Fit 기준: 500명 중 125명(25%)이 3분 이상 플레이**. 한 판은 30초~2분(J-12)이되 결과 화면의 `다음 스테이지`/`다시 도전`/`점수 공유`로 세션이 이어져 **평균 세션 3분+**를 목표로 한다. 측정: 세션 시간 7일 창(Vercel Analytics 로그인 필요 — 현재 미확인) | 세션 시간(지표) · 표본 4(kuyimobile 2026-02-03) | Major |

## E. 반응형 / 접근성 (R)

| ID | 검수 항목 | 통과 기준 | 측정 방법 | 심각도 |
|---|---|---|---|---|
| R-01 | 터치 타깃 | 모든 버튼·링크 ≥ 40×40px (모바일), 주요 CTA ≥ 44px | `tap_targets_40` | Major |
| R-02 | 명암비 | 본문 4.5:1, 큰 제목 3:1 이상 | `text_contrast_4_5` | Major |
| R-03 | 라벨 | 아이콘 버튼에 aria-label/title, 이미지에 대체 텍스트 | `buttons_labeled` | Major |
| R-04 | 포커스 | `:focus-visible` 스타일 존재, 키보드만으로 카드 진입/실행 가능 | `focus_visible_css` + 수동 | Major |
| R-05 | 모션 최소화 | `prefers-reduced-motion`에서 애니메이션 정지 | `reduced_motion_css` | Minor |
| R-06 | 키보드 단축키 | `/` 검색, `Esc` 닫기, `Space/Enter` 실행 | 수동 | Minor |
| R-07 | 모바일 안전영역 | 노치/홈 인디케이터 침범 0 (`env(safe-area-inset-*)`) | 육안 | Minor |
| R-08 | 확대/스크롤 | 게임 화면이 세로 스크롤 없이 한 화면에 들어오고, 핀치 확대를 막지 않는다(게임 캔버스 예외) | 수동 | Minor |

## F. 카탈로그 / 콘텐츠 운영 (C)

| ID | 검수 항목 | 통과 기준 | 측정 방법 | 심각도 |
|---|---|---|---|---|
| C-01 | 플레이 가능 수 | 라이브 5종 이상, '준비 중' 카드 수 ≤ 라이브 수 | `catalog_cards` | Blocker |
| C-02 | 장르 필터 | All/Arcade/Reflex/Puzzle 모두 1종 이상 결과, 카운트 표시 | `genre_filters_work` | Major |
| C-03 | 검색 | 영문·한글 제목 모두 검색됨(대소문자 무시) | `search_bilingual` | Major |
| C-04 | 카드 정보 | 제목·한 줄 설명·장르·조작·예상 플레이 시간이 카드에 있다 | 육안 | Major |
| C-05 | 최고점 배지 | 플레이 기록이 있는 카드에 BEST 배지가 보인다 | 육안/훅 | Major |
| C-06 | 추천 동선 | 플레이어 하단에 다른 게임 바로가기 2개 이상 | `player_up_next` | Major |
| C-07 | 첫 문장 품질 | 카드 설명이 잘리지 않고 2줄 이내로 완결 | 육안 | Minor |
| C-08 | 브랜드 일관성 | 로고·이름·파비콘·테마컬러가 모든 페이지에서 동일 | 육안 | Minor |

## G. 픽클 미니앱 (M)

| ID | 검수 항목 | 통과 기준 | 측정 방법 | 심각도 |
|---|---|---|---|---|
| M-01 | 단일 파일 | `pickle/popply-arcade.html`에 게임 5종 인라인, 외부 요청 0 | `single_has_5_games` | Blocker |
| M-02 | 실행 | 미니앱에서 로비→4종 플레이 가능, 세로 넘침 없음 | `single_*` + 수동 | Blocker |
| M-03 | 저장 유지 | 미니앱 재실행 후 최고점 유지 | 수동 | Major |
| M-04 | 딥링크 없음 | `about/privacy/terms` 링크 숨김 처리(미니앱에 없는 페이지) | `#footLinks hidden` | Minor |
| M-05 | 무음 | iPhone(iOS) `AudioContext` 부재 시 조용히 동작(예외 0) | 코드 확인 | Major |
| M-06 | 크기 | 단일 파일 < 600KB · **v15 예외**: 10호 `SLAMLANE` 인라인으로 600KB 목표를 넘지만 **1MB 절대 상한 이내**(2026-12-24 v15 예외 기록 — `build_single.py` HARD_CAP_BYTES=1MB, 넘으면 exit 1) | 파일 크기 | Minor |

## I. 실제 플레이테스트 (PT)

> 자동: `python3 tools/playtest.py --tag <회차>` → `shots/playtest-<회차>.json`. 마우스·키보드·터치를 **실제로 보내** 점수·게임오버·재시작·음소거까지 확인한다. 통과 기준은 blocker 0 · major 0.

| ID | 검수 항목 | 통과 기준 | 측정 방법 | 심각도 |
|---|---|---|---|---|
| PT-01 | 실제 입력으로 플레이 | 5종 각각 실제 마우스/터치/키 입력으로 1판 이상 진행 (점수 또는 판 변화 발생) | `runs.<game>` | Blocker |
| PT-02 | 점수·콤보 발생 | 실제 입력으로 점수 > 0, 콤보/배율/연쇄 중 1개 이상 발생 | `runs.<game>.state` | Blocker |
| PT-03 | 게임오버 도달 | 실제 플레이로 결과 화면까지 도달(강제 종료 훅 사용 금지: Berry는 90초 실시간) | `over_screen` / `screen_end` | Major |
| PT-04 | 재시작 1탭 | 결과 화면 아무 곳 1탭으로 새 판 시작 | `restart_one_tap` | Blocker |
| PT-05 | 음소거 동기화 | 포털 사운드 버튼 1탭 → 게임 내부 `muted` + `*.mute` 키 동시 반영 | `muted` / `mute_key` | Major |
| PT-06 | 히트박스 공정성 | Stack PERFECT 창이 실제로 맞출 수 있고, Neon 충돌 창이 암석 크기와 일치, Berry 탭 판정이 베드 안에서만 발생 | `perfects` · `lastCrash` · 빈 곳 탭 | Major |
| PT-07 | 입력 지연 | 포인터 이벤트 → DOM 점수 갱신 ≤ 50ms (프레임 60fps 유지) | `latency_ms` · `fps` | Major |
| PT-08 | 모바일 실입력 | 390×844 터치로 5종 모두 조작, 더블탭 확대 0(`scale=1`), 화면 잘림 0 | `mobile` 런 | Blocker |
| PT-09 | 플레이 중 오류 | 실제 플레이·결과·재시작 전 구간 콘솔/페이지 오류 0 | `console_errors` | Blocker |
| PT-10 | 초반 템포 | 첫 입력까지 3초 이내, 스테이지 1은 15초 이내 클리어 가능 | `start_ms` · `stages[0].time` | Major |

## J. 스테이지 진행 / 난이도 곡선 (S)

> 대상: 게임 5호 `Core Breaker`. 자동: `tools/playtest.py`의 `core-breaker` 런 + `tools/qc_audit.py`의 `stage_map_view`.

| ID | 검수 항목 | 통과 기준 | 측정 방법 | 심각도 |
|---|---|---|---|---|
| S-01 | 스테이지 수 | 20스테이지 이상 (현재 24) | `__CB.totalStages` | Blocker |
| S-02 | 실제 연속 클리어 | 실제 조작으로 1→2→3스테이지 클리어 | `runs.core-breaker.stages` | Blocker |
| S-03 | 해금·저장 | 클리어 시 다음 스테이지 해금, `cb.progress` JSON과 포털 사본(`popply.stars/cleared`)에 저장 | `progress` · `portal` | Blocker |
| S-04 | 별 평가 | 목숨 0손실=3별, 1손실=2별, 그 외 1별 | `stars` | Major |
| S-05 | 스테이지 맵 | 24타일·잠금 표시·클리어 별 표시·현재 스테이지 강조 | `map.tiles` · 육안 | Major |
| S-06 | 즉시 다음 도전 | 클리어 화면의 `Next stage` 1탭으로 다음 스테이지 시작 | `stage flow` | Major |
| S-07 | 난이도 곡선 | 후반 스테이지가 초반보다 빠르고(공 속도) 블록이 많다 | `curve` | Major |
| S-08 | 기믹 다양성 | 2·3 HP 장갑, 강철(무적), 흐르는 줄, 제한 시간이 스테이지 데이터에 존재 | `STAGES` 코드 | Major |
| S-09 | 재실행 유지 | 새로고침 후 해금·별 유지 | `localStorage` 재로드 | Major |
| S-10 | 클리어 가능성 | 모든 스테이지의 파괴 가능 블록이 강철에 완전히 가려지지 않음(정적 검사) | `tools/playtest.py --static` | Blocker |

## K. 목표 세션 3분 기준 (v19 · 2026-12-30)

> 근거: **Poki Player Fit Test — 500명 중 125명(25%)이 3분 이상 플레이하면 통과**(kuyimobile 2026-02-03). Playgama 실측은 런치→플레이 20%·평균 2:39에서 $0(표본 3, 2026-12-29).

- **목표**: 대표작(Core Breaker·SLAMLANE·Orbit Snap) 세션은 **3분+**다. 한 판(30초~2분, J-12)이 여러 판으로 이어져 3분을 넘기도록 결과 화면의 `다음 스테이지`/`다시 도전`/`점수 공유` 한 줄 동선을 유지한다.
- **유지 항목(매 회차 회귀 검수)**: ① 게임오버·클리어 결과 화면의 **광고 기회 훅(P-11)** ② **점수 공유 버튼(P-12)** — `python3 tools/share_ad_check.py --url https://popply-arcade.vercel.app --tag <회차>` → **0 failed**, `qc_audit.py`의 `game_<id>_ad_opportunity`·`game_<id>_share_button` 6검사 PASS.
- **측정**: 세션 시간(7일 창). Vercel Analytics 로그인 전까지 지표는 '미확인'으로 기록하고, 확인 후 25% 기준선을 분기별로 본다.
- **금지**: 플레이를 늘리려는 과금·강제 대기 없음. 광고는 결과 화면에서만, 60초 쿨다운 안에서만 요청한다(P-11). 포털 화면에는 광고를 표시하지 않는다(P-03 유지).

---

## H. 출시 절차 (릴리스 게이트)

1. `python3 tools/qc_audit.py` (로컬) → FAIL 0
2. `python3 tools/playtest.py` (로컬, 실제 입력) → blocker 0 · major 0
3. 스크린샷 **직접 육안 검수** (모바일 390 / 데스크톱 1440 / 게임 5종 플레이 / 결과 화면 / 스테이지 맵)
4. `python3 tools/qc_audit.py --url https://popply-arcade.vercel.app --tag <회차>` → FAIL 0
5. `python3 tools/playtest.py --url https://popply-arcade.vercel.app --tag <회차>` → blocker 0 · major 0
6. `mini-app update` 후 픽클 화면 확인
7. `QC_REPORT_<NNN>.md` 작성 → FAIL 목록과 조치 기록
8. 로컬 git 커밋 (푸시는 권한 확인 후)

---

## 부록 — 자동 체크 ID ↔ 스크립트 대응

| 체크 ID | 스크립트 키 |
|---|---|
| V-01 | `above_fold_play` |
| V-03 | `thumbnails_have_art` |
| V-09 | `thumbnails_overlay` |
| T-01~03 | `problems` (console_errors/page_errors/failed_requests) |
| T-05 | `no_hscroll_360/390/768/1440` |
| T-07/T-08 | `page_weight_under_500kb`, `dom_nodes_under_2000` |
| P-01~02 | `legal_*`, `legal_links_in_footer` |
| P-04 | `meta_title`, `meta_description`, `og_tags`, `canonical` |
| R-01~05 | `tap_targets_40`, `text_contrast_4_5`, `buttons_labeled`, `focus_visible_css`, `reduced_motion_css` |
| C-01~03, C-06 | `catalog_cards`, `genre_filters_work`, `search_bilingual`, `player_up_next` |
| J-02/J-03/J-08 | `game_<id>_ready`, `game_<id>_audio`, `game_<id>_restart_one_tap` |
| M-01~02 | `single_has_5_games`, `single_playable_cards`, `single_no_hscroll` |
| PT-01~10 | `playtest.json`의 `runs`, `findings` (별도 스크립트) |
| S-01~09 | `playtest.json`의 `runs.core-breaker`, `stage_map_view` |
| S-10 | `playtest.py --static` (스테이지 패턴 정적 검사) |
| V3-01 | `progress_band`, `achievements_grid` |
| V3-02 | `detail_sheet`, `player_mission_hud` |
| V3-03 | `stage_map_view` |
| V3-04 | `arcade_band_whole`, `daily_pick_chip`, `daily_pick_opens_with_challenge` (v22) |
| P-11 | `game_<id>_ad_opportunity` (qc_audit) · `share_ad_check.py`의 `ad_opportunity(gameover)`·`ad cooldown` |
| P-12 | `game_<id>_share_button` (qc_audit) · `share_ad_check.py`의 `share button`·`share click feedback`·`share text`·`fallback share text box` |
| P-13 | 세션 시간 지표(자동 아님 — Vercel Analytics 확인 후 7일 창으로 본다) |

---

## v8 델타 (2026-12-19 · 카탈로그 9종 · 검사 키 이름 기준)

> 위 표의 "게임 5종/⑤" 표기는 v3 시점 기록입니다. 이후 v5~v8에서 게임이 늘며 자동 검사 키 이름이 바뀌었습니다. 현재(9종) 기준:

| 항목 | 현재 키 / 기준 |
|---|---|
| 카탈로그 | `.card` 9장, 라이브 9장 (`lobby_9_cards_all_live`), 아케이드 필터 4장(`arcade_filter_4`), 퍼즐 2장(`puzzle_filter_2`) |
| 업적 | 8개(내용: '아홉 게임 모두 기록'), `all5` goal 9 |
| 단일 파일 | `single_has_all_games`: `pickle/popply-arcade.html`에 9종 인라인(`single_9_games`) — 빌드 시 esbuild(없으면 Python 폴백)로 인라인 JS/CSS·HTML 공백 최소화 → **552.8KB(566,103B)**, 600KB 목표(M-06) 이내 (2026-12-21 v9 경량화, 구 726.7KB) |
| 게임 훅 | `__CB` core-breaker(24) · `__NO` neon-orbit · `__SP` stack-pulse · `__BP` berry-perfect · `__BL` 2048-blitz · `__BD` beat-drop · `__MM` merge-meadow · `__SH` sky-hopper(12) · `__OS` orbit-snap(12) |
| 게임별 스테이지 | `stage_map_view`(core-breaker 24) · `sky_hopper_stages`(12) · `orbit_snap_stages`(12 + tiles 12) |
| 진행 저장 | `popply.cbprogress`(CB) · `popply.shprogress`(Sky Hopper) · `popply.osprogress`(Orbit Snap) — 서로 덮지 않음(`orbit_snap_progress`, `single_os_runs`) |
| 실제 입력 | `playtest.py` 데스크톱 9종 + 모바일 390×844: Orbit Snap `nextAnchor` 솔버 좌표에 실마우스 클릭/실터치, Core Breaker 파워업 4종·오버드라이브·폭탄 연쇄(`twist`) |
| 손맛(v9) | 9종 전 게임에 v6 손맛 패턴 적용 완료(2026-12-21): Core Breaker·Neon Orbit·Merge Meadow는 12-17 v6, Stack Pulse·Berry Perfect·2048 Blitz·Beat Drop은 12-21 v9 — trauma 사인 흔들림·단일 마감 히트스톱(15~28ms)·링 충격파·흰 스파크·상승 음정·`prefers-reduced-motion` 존중 |
| 검증 | `qc_audit.py` 85/85 · `verify.py --live` 71/71 · `playtest.py` 0 blocker/0 major/0 minor |
| 배포 | `tools/deploy_vercel.py`만 사용(CLI 배포는 `/_vercel/insights/script.js` 404를 만듦) |

## v11 델타 (2026-12-23 · Core Breaker v6 — 제로클릭 첫 판 + 보스 코어/코어 실드)

| 항목 | 현재 기준 |
|---|---|
| 제로클릭 첫 판 (J-20) | `cb.*` 기록이 전혀 없는 신규 플레이어가 게임에 들어오면 홈/Start 없이 **바로 Stage 1 코트**로 진입(`__CB.state.screen=='play'`, `stage==1`, `onboard==true`). 패들을 움직이거나(포인터 이동·방향키) 첫 탭/스페이스로 즉시 공 발사(`launchArmed`). 포털 `restore`/`view` 메시지·기존 저장 기록이 있으면 기존 홈 화면·맵 뷰 유지. `playtest.py`의 `zero-click onboarding`(데스크톱·모바일)과 `verify_crazygames.py`의 `first_run_auto`(12해상도)가 검사 |
| 보스 코어 (S-11) | 후반 15 `Heart of Core`(실드 5·회복 8s·코어 HP 6) · 20 `Armor Wall`(6·9s·7) · 24 `The Core`(8·10s·8). 스테이지 행의 `C`가 코어 블록, `shield:{hp,regen}`이 코어 실드. 실드가 1 이상이면 코어는 데미지를 받지 않고 공은 튕겨나며 한 세그먼트씩 감소(`shieldHit`). **방어 펄스**: `regen`초마다 실드 +1(최대치까지)과 보드 전체 링·사운드·플로팅. 실드 0이면 **실드 해체**(첫 해체: 링·히트스톱 90ms·슬로모션·+500·OD+10, 재해체 +150), 코어 격파 시 대폭발(히트스톱 120ms·슬로모션·+1,000·주변 블록 2데미지). HUD 실드 칩(`Shield n/m`), 클리어 화면 다음 스테이지 태그 `core shield`, `__CB.state.shield/shieldMax/shieldBroken/coreAlive/pulses`, `__CB.shieldHit()/pulse()/coreBlast()`, `__CB.version==6` |
| 툴 | `playtest.py` static S-08·S-10에 `C`(코어)·`shield` 가산, `play_core`에 제로클릭·보스 코어 검사 추가 · `verify_crazygames.py`는 첫 진입 자동 시작·첫 판 화면 맞춤 검사 후 `__CB.home()`으로 홈 레이아웃 검사, 재방문 reload→홈 확인 |
| 검증 (v6) | 로컬·라이브 `qc_audit.py` 85/85 · `verify.py --live` 66/66 · `playtest.py` 라이브 분할(a/b/m) 0 blocker/0 major/0 minor · `verify_crazygames.py` PROBLEMS 0 · 단일 파일 564.2KB(577,772B) |
| 배포 (v6) | `dpl_5M1xecf7y1ogt8nE2QFa1HMNpCf3` READY · https://popply-arcade.vercel.app |

## v13 델타 (2026-12-24 · Core Breaker v7 — 후반 CORE SURGE 위기 이벤트)

| 항목 | 현재 기준 |
|---|---|
| CORE SURGE (S-11 후속) | 보스 코어 스테이지(15·20·24)를 뺀 후반 5개 스테이지 — 17 Drift Wall · 19 Narrow Drift · 21 Maze · 22 Overdrive · 23 The Vault — 에 `surge:true`. 그 스테이지의 파괴 가능 블록 수가 **45% 이하**(그리고 2개 이상 남았을 때)로 떨어지면 스테이지당 1회 `SURGE INCOMING!`/`코어 폭주 예고!` 경고 1.2초(적색 가장자리 림·경고음·콜아웃) → `CORE SURGE!`/`코어 폭주!` 발동. 남은 일반/장갑 블록 중 2~3개(남은 블록 6+ = 3, 3~5 = 2, 2 = 1)가 과충전(핑크 마젠타·흰 테두리 펄스·번개 글리프, HP +1)로 변한다 — 블록 수는 늘지 않고, 이미 1개만 남았으면 미발동, 경고 1.2초 중 1개 이하로 떨어지면 취소. 과충전 블록 격파 시 **점수 2.5배 + 오버드라이브 +12 + 전용 저음+고음 차임(`sfx.surgeBreak`) + 스파크·링·파편 + 플로팅 `+SURGE`**, HUD `Surge n` 칩. `__CB.state.surgeActive/surgeCount/surgeUsed/surgeArmed/surgeBroken/surgeTriggered/surgeScore`, `__CB.board[].surge`, `__CB.triggerSurge({immediate})`, `__CB.version==7`. 리사이즈(회전) 시 `bricksAll` 동기화로 깨진 블록·과충전·피해 상태 유지 |
| 툴 | `playtest.py` `play_core`에 CORE SURGE 검사 추가 — 17스테이지 자연 임계 경고→발동→과충전 2~3개→격파 보상→실마우스 클리어, 22스테이지 실마우스 자연 플레이 중 발동·격파·클리어, `prefers-reduced-motion` 스모크(발동하되 히트스톱 0·슬로모션 0). `static_stage_audit` S-08에 `surge stages=5` 및 보스 코어와 겹치지 않음 검사 |
| 검증 (v13) | 로컬 `qc_audit.py` 85/85 · `verify.py` 66/66 · `playtest.py --games core-breaker` 0 blocker/0 major/0 minor · 라이브 `qc_audit.py` 85/85 · `verify.py --live` 66/66 · `playtest.py --url --games core-breaker,orbit-snap` 0 blocker/0 major/0 minor · `verify_crazygames.py` 12해상도 PROBLEMS 0 · 단일 파일 574.8KB(588,593B) |
| 배포 (v13) | `dpl_Fugg5L84sGaFU6KeAfNSFZPjoA7R` READY · https://popply-arcade.vercel.app · 미니앱 `49baeb78-9f5b-4de5-bac3-a821bee1eef8` 갱신 |

## v14 델타 (2026-12-24 · Orbit Snap v2 아트 패스 + 충전 0.8초 + Core Breaker 라벨·패들 색 다듬기)

| 항목 | 현재 기준 |
|---|---|
| Orbit Snap v2 아트 패스 | `work/claude-migration/outputs/orbit-snap-art-pass/index.html`(92,580B)을 `site/games/orbit-snap/index.html`에 반영 — 밤하늘 관측소 팔레트, 별·성운·궤도 눈금 배경 1회 캐시, 달 노드·볼트 장갑(2회)·맥동 붉은 별+별자리 선, 코어 황금 꼬리·SNAP 링·라벨 회피, 콤보 `×N`을 코어 옆에, HUD 충전 3개를 실제 충전량과 동기화(원본은 3개가 다 차도 2개만 켜지던 불일치), 결과 화면 별자리. 계약(`__OS`·`os.*` 키·postMessage·`nextAnchor`·`autoPlay`·`forceOver`) 유지, `shadowBlur` 0·외부 요청 0 |
| 충전 회복 | `CHARGE_TIME = 0.8` (원본 코드 1.05초 → README·요청서의 0.8초로 정정). A/B 실측(12스테이지+서지 20초, 사람 탭 간격 300ms 2회전): 스테이지 무충전 대기 합계 13.12s→1.12s, 서지 20초 평균 점수 19,675→27,288·웨이브 5.0→6.5, 스테이지 클리어 합 78.8s→78.3s(동일). 즉사·과속 없이 '충전 없음' 정지 구간만 사라짐. 가변 스텝 유지(dt 0.05s 상한 + 코어 2서브스텝 — 모든 이동이 dt 비례라 60/120Hz 동일, 선행 v2 추적 5,922프레임 원본과 일치) |
| v2 약점 보정 | 잠긴 스테이지 잠금 아이콘 대비 `#4A609F→#647CC0`, 12스테이지(최종) 잠금 상태에도 coral 테두리(`.stile.final.locked`), 홈의 돔 실루엣을 390px 카드 오른쪽 바깥으로 이동하고 좁은 화면(w<560)에서는 생략 — 안내문 아랫줄과 겹침 제거 |
| Core Breaker 패들 색 | `drawPaddle`의 `padGrad` 캐시가 모드 전환을 따라가도록 `padGradKey` 추가 — 오버드라이브 진입 시 주황, 패들 확장 시 연보라, 종료 후 기본/확장 색으로 복귀(캔버스 중앙 픽셀 실측: 기본 `[145,117,255]` → 확장 `[196,175,255]` → OD `[255,157,93]` → OD 종료 후 확장 색 `[196,175,255]`) |
| Core Breaker 연쇄 라벨 | `.chain`/`.chainbar`를 블록 그리드 아래 빈 레인(`BR.y + gh + max(12, 14·U)`)에 배치 — 1·14·22·24스테이지 × 1440×960·1280×720·390×844에서 격자 겹침 0(기존 top:20%는 블록과 겹침) |
| 검증 (v14) | 로컬 `qc_audit.py` 85/85 · `verify.py` 66/66 · `playtest.py` Orbit Snap 데스크톱 0/0/0·모바일 0/0/0(스테이지1 2.7s·실탭 3회·78% 잔여) · Core Breaker 0/0/0 · CrazyGames `verify_crazygames.py` 12해상도 PROBLEMS 0 · 단일 파일 582.0KB(595,986B) |
| 배포 (v14) | `dpl_HQcjL9F3yQeskLVitTGg2osMn6Vt` READY · https://popply-arcade.vercel.app · 미니앱 `49baeb78-9f5b-4de5-bac3-a821bee1eef8` 갱신 |

## v15 델타 (2026-12-24 · 10호 SLAMLANE 정식 통합·라이브 배포)

| 항목 | 현재 기준 |
|---|---|
| 카탈로그 10종 | `site/games/slamlane/index.html` — 원본 `work/claude-migration/outputs/popply-3d-new/slamlane-index.html`(181,381B, SHA-256 `ce5585f5…9ae916a`) 그대로 배치 후 `tools/add_seo.py` 표준 SEO 블록(og:image·twitter:card·og:locale·ld+json)만 추가 → 라이브 183,774B. `GAMES`에 `slamlane`(genre arcade·mode stage·diff 2·badge `new`·bestKey `sl.best`·muteKey `sl.mute`·langKey `sl.lang`·time `30–90s`·frame wide). `NEW` 배지는 slamlane에만, beat-drop·merge-meadow·sky-hopper·orbit-snap의 `new`는 정리(stack-pulse·berry-perfect `hot`은 유지). game11 `hero_is_newest`(Core Breaker 히어로) 유지 |
| 썸네일 | `THUMBS['slamlane']` — 야간 네온 도로·노란 머슬카 400×250 SVG(스카이라인·노을·도로·차량·속도선·트윙클, 도형 70여 개). 카드 NEW/STAGE 배지와 겹치지 않게 썸네일 안 문구 없음 |
| 진행 저장·복원 | slamlane은 `progress` 대신 `stage` 메시지를 보냄(`{stage, stars, cleared, progress:{unlocked, stars, endless}}`) → 포털이 `popply.slprogress`에 `{game:'slamlane', unlocked, stars, endless}`로 저장(CB `popply.cbprogress`·Sky Hopper `popply.shprogress`·Orbit Snap `popply.osprogress`는 덮지 않음). iframe 로드 때 저장값이 있으면 `{type:'restore', game:'slamlane', progress}` 전송(게임 수신 코드 그대로 동작). 최고점은 `sl.best`→`popply.best.slamlane`(기존 `score` 핸들러 경유) |
| 문구·수치 | 로비 meta description·og·twitter·WebSite JSON-LD·ItemList(position 10)·about(영/한)·sitemap.xml(`games/slamlane/`)을 10종으로 갱신. 업적 `all5`(아케이드 탐험가) goal 9→10, 'ten games'/'열 게임'. `aboutP1` '여덟 개'→'열 개' |
| og 이미지 | `site/assets/og-slamlane.png` 1200×630 — 실제 게임 프레임(`shots/game-raw/slamlane-play.png`: `__SL.level(2)`·2스테이지 봇 2.8초 고정스텝 `advance` 뒤 라이브 프레임). `tools/og_cards.py` CARDS·PLAY_JS·WAIT에 slamlane 등록 |
| 툴 | `qc_audit.py` GAMES·OVER_HOOK `__SL`·OVER_FN `forceOver`·ready/start 제어(`[data-act="play"]`)·`__SL` 상태 훅·slamlane은 결과/재시작을 `wait_for_function`으로 대기(소프트웨어 GL ~6fps 대응) · `verify.py` 카드 10장(`lobby_10_cards_all_live`)·아케이드 5장(`arcade_filter_5`)·단일 10종(`single_10_games`)·데스크톱/모바일/단일/라이브 slamlane 검사 17개 추가 · `playtest.py` `play_slamlane`(실방향키 조향·실제 SPACE 슬램·P 일시정지·HUD 버튼 일시정지/재개·실클릭 Play·클리어 화면 탭→2스테이지·Night Run·게임오버 1탭 재시작·포털 음소거/진행 동기), 모바일 실드래그·실터치 슬램, `frame_ready`가 `[data-act="play"]` 인식 · `build_single.py` GAMES에 slamlane + HARD_CAP 1MB 검사 |
| 검증 (로컬) | `qc_audit.py --tag v15-local` **90/90 PASS (0 problems)** · `verify.py` **80/80 PASS (problems 0)** · `playtest.py` slamlane(데스크톱) + 분할 a(CB·SP·BP·BL·NO) / b(BD·MM·SH·OS) / m(모바일 390×844, slamlane 포함) **모두 0 blocker/0 major/0 minor** |
| 단일 파일·미니앱 | `build_single.py`(esbuild) **731.3KB(748,884B)** — 10종 인라인(slamlane 136.4KB). 600KB 목표 초과는 v15 예외(M-06), 1MB 절대 상한 이내. 미니앱 `49baeb78-9f5b-4de5-bac3-a821bee1eef8` 갱신·`mini-app pull` sha256 일치(`26df57b5…5d3f4c`) |
| 검증 (라이브) | `qc_audit.py --url … --tag v15-live` **90/90 PASS** · `verify.py --live` **85/85 PASS (problems 0)** · `playtest.py --url` slamlane **0/0/0**(스테이지1 3별 14,306점·20대 파괴, Night Run 1,897점) · a·b·m 분할 0/0/0 — b의 Sky Hopper 1회는 기존 간헐 플레이크(무변경 게임, `--games sky-hopper` 단독 재실행 라이브 0결함) |
| 배포 (v15) | `dpl_AgzwaHpU6pA7dheTTX22A3gnGp96` READY · https://popply-arcade.vercel.app · 라이브 `games/slamlane/index.html` 183,774B 로컬과 sha256 동일 · `assets/og-slamlane.png` 410,909B 동일 |
| 육안 확인 스크린샷 | `shots/v15-live-desktop-lobby.png` · `shots/v15-live-catalog-slamlane.png`(NEW·STAGE 배지 겹침 0) · `shots/v15-live-mobile-lobby.png` · `shots/v15-live-mobile-catalog.png` · `shots/v15-live-slamlane-title.png`(SLAMLANE 타이틀·12스테이지 그리드) · `…-slamlane-play.png`(Stage 3, ×3, 329km/h) · `…-slamlane-clear.png`(STAGE CLEAR 별 3) · `…-slamlane-gameover.png`(WRECKED·New best) · `…-slamlane-mobile-play.png` · `…-slamlane-mobile-title.png` |

## v16 델타 (2026-12-25 · 로비 첫 화면 히어로 «SLAMLANE(슬램레인)» 전환)

| 항목 | 현재 기준 |
|---|---|
| 히어로 전환 | `site/index.html` 첫 화면 `.hero` — `HERO_ID='slamlane'`(카탈로그 `GAMES` 순서는 그대로: core-breaker 1번). 타이틀 EN `Slam<em>lane</em>` / KO `슬램<em>레인</em>`, 설명 `g.desc`(3D night drive across 12 stages / 3D 야간 질주… 12스테이지와 무한 나이트 런), 지표 칩 `12 stages` · `★ 36 to collect` · `3D night drive`(KO `12 스테이지` · `★ 36 별 모으기` · `3D 야간 질주`), CTA `Play Slamlane`/`플레이 슬램레인`(`#heroPlay`·`.artplay` `data-play="slamlane"`), 미리보기 `THUMBS['slamlane']`, 아트 태그라인 `Free(무료) / 3D / 12 stages · Night Run(12스테이지 · 나이트 런)` |
| 히어로 진행 | `.hero-progress`가 Slamlane의 12스테이지 별(최대 36)을 읽는다 — `slStats()` = `popply.slprogress`(없으면 `sl.progress` 폴백) 합산, `slamlane`의 `stage` 메시지·로드·KO 전환마다 갱신. Core Breaker의 72별(`popply.stars`)과 섞지 않는다 |
| 제거·유지 | 히어로의 옛 `Stage map` 버튼(`#heroMap`) 제거(Slamlane은 `view:'map'` 미지원, 홈이 12스테이지 그리드). Core Breaker는 '모든 게임' 1번 카드 → 플레이, 모드 섹션 `Open stage map`(`#modeStageCta`) → 24타일 맵 그대로 |
| 다듬기 | `.hero p`에 `word-break:keep-all;text-wrap:pretty` — KO 문장이 '나이/트 런'처럼 단어 중간에서 끊기지 않음 |
| 툴 | `verify.py`: `hero_is_newest`(Core 기준) → `hero_is_slamlane`(EN 타이틀 `Slamlane`·heroPlay/artplay `slamlane`·label `Play Slamlane`·sub `3D`·`12 stages`·tagline `12 stages · Night Run`·facts `3D`·progress `/ 36`·첫 카드 `core-breaker`) + `hero_ko_is_slamlane`(`슬램레인`) |
| 검증 (로컬) | `qc_audit.py --tag v16-local` **90/90 PASS** · `verify.py` **81/81 PASS (problems 0)** · `playtest.py` slamlane+CB(a)·나머지 8종(b)·모바일(m) **0/0/0** (b 1회차 Merge Meadow `game over` MAJOR·Sky Hopper stars MINOR는 무변경 게임 간헐 플레이크 — 2회차 0/0/0) · 히어로 클릭→slamlane play, CB 카드→play, `#modeStageCta`→map 24타일 확인 · 별 2개 클리어 후 히어로 `2 / 36 · Stage 2` 즉시·새로고침 유지 확인 |
| 단일 파일·미니앱 | `build_single.py` **731.7KB(749,296B)** (10종, 1MB 이내) · 미니앱 `49baeb78-9f5b-4de5-bac3-a821bee1eef8` 갱신·`mini-app pull` sha256 일치(`18698e65…7b01f5`) · 단일 파일에서 히어로 탭→인라인 slamlane 플레이·KO·CB 맵 확인 |
| 검증 (라이브) | `qc_audit.py --url --tag v16-live` **90/90 PASS** · `verify.py --live` **86/86 PASS (problems 0)** · `playtest.py --url` a(slamlane·CB)·b(8종)·m(모바일 390×844) **0/0/0** · 라이브 `index.html` sha256 로컬과 동일(`f543e04f…fac066c8`) |
| 배포 (v16) | `dpl_8co9vEzmpKP2XG44kTXfhu6vGXiJ` READY · https://popply-arcade.vercel.app |
| 육안 확인 스크린샷 | `shots/v16-live-desktop-hero-en.png` · `shots/v16-live-desktop-hero-ko.png` · `shots/v16-live-mobile-hero-en.png` · `shots/v16-live-mobile-hero-ko.png` · `shots/v16-live-single-hero-mobile-en.png` · `shots/v16-live-single-hero-play.png` — 겹침·잘림·가로 스크롤 0 |

## v17 델타 (2026-12-25 · SLAMLANE v2 — 화질 영구 고정 + 재미 업그레이드(보스·램프·부스터·역주행·하이퍼))

| 항목 | 현재 기준 |
|---|---|
| 화질 고정 | `LEVELS` 7단: `0 soft`(sc .42, 소프트웨어 GL 전용·headless QC) / `1 lite`·`2 low`·`3 mid`·`4 good`·`5 high`·`6 ultra` — **GPU 단계 1~6은 sc 1.0·px ≥1.25(high 1.5·ultra 2) 고정**. `adapt()` 재작성: 첫 12프레임 제외, 30Hz 리미터 감지 시 강등 금지, 50fps 미만 1단계(28fps 미만 2)·하한 LV1, 변경 후 2창 셋틀 제외, 홀드 16창(2회 연속 실패 시 40창), 57fps 이상 10창(≈7.5s) 안정 시 1단계 자연 회복, `fps.start` 상한. 방어는 refl·msaa·bloom 패스(2~5)·far(320~500)·fx만 |
| 재미 요소 | ① 장갑 트럭 보스(`TYPES.boss`, `BOSSES` 2:72% 1칸·3:50% 2칸·6:50% 2칸·9:48% 3칸·12:46% 3칸, 나이트런 1,600m→2,200m+hp2/3; 정면 슬램 1칸씩·0.35s 재판정·`max(46,(P.v−vt)×.95)` 넉백·1,000 고정/최종 2,500×콤보·장갑+1 상한 초과분 +800·`slowPunch`·3연쇄 폭발; 직전 공백 차선 부스터 3연속·게이지 풀 또는 bossAt+260m 등장·머리 위 장갑 핍) ② 점프 램프(스테이지3+ 30%/74%, 나이트런 900m, 보스 ±220m 회피; vy 12.8·무적 1.25s·`BIG AIR!`·착지 `land()` 폭발만) ③ 부스터 레인(3연속 클러스터 500m마다·패드당 gain .10·+40×배율·속도 1.18·1.0s·청록 셰브런) ④ 역주행(스테이지4+ 480m부터 820m·나이트런 700→860m; 26m 간격 경고 셰브런 데칼·`ONCOMING!`·사이렌; 접근 차선 차량 선이탈; 스침 gain·점수 ×2) ⑤ 하이퍼 슬램(4.5s 내 연속 슬램 2회·종료 시 스트릭 리셋·상한 5.0s; `HYPER SLAM!`·줌·색수처·웜 그레이드·점수 ×2·슬램 3.7s·HUD 주황 점등) |
| 계약·훅 | `__SL.version=2` · 기존 state 키 전부 유지 + `hyper/slamStreak/hypers/jumps/bossHp/bossMax/bossDz/bossKills/bossCount/onc/oncSpawned/ramps/pads/slow` · `perf`에 `sc/px/msaa/bloom/far/dpr` · `quality`·`objects`·`adapt`·`resetAdapt` QC 훅 · `stages[].boss` · postMessage·`__SL` 기존 훅 그대로 · 모바일 `shadowBlur` 0 유지 |
| 툴 | `playtest.py` `play_slamlane`에 `v2 boss schedule`·`v2 hooks`·`v2 quality`(`__SL.level(4)`→sc 1·px ≥1.25) 3검사 추가. `verify.py` 81/81 · `qc_audit.py` 90/90 그대로 통과 |
| 검증 (로컬) | `qc_audit.py --tag v2-local` **90/90 PASS** · `verify.py` **81/81 PASS (problems 0)** · `playtest.py --games slamlane --tag v2-local` **0/0/0** (v2 검사 3종 PASS, 스테이지1 3별 10,746점·13대, Night Run 1,725점, 모바일 390 실드래그 x 0→6.81·슬램 3.0s) · 프로브(adapt 단위: 40fps→good sc1·25fps→low·60fps 60창→high 회복·30Hz 일정 유지·지터↓ / 하이퍼 streak2→hyper·slam 3.62 / 보스3 hp2→1→0 `bossKills=1` / 램프 maxY 5.55 / 역주행 스폰1·경고5 / 봇 12/12 스테이지 클리어) |
| 단일 파일·미니앱 | `build_single.py` **743.8KB(761,602B)** — slamlane 148.2KB(전 136.4KB, +11.8KB), 1MB 안(v15 M-06 예외) · 미니앱 `49baeb78-9f5b-4de5-bac3-a821bee1eef8` 갱신·`mini-app pull` sha256 일치(`b0f1d396…4b0935`) |
| 검증 (라이브) | `qc_audit.py --url --tag v2-live` **90/90 PASS** · `verify.py --live` **81/81 PASS (problems 0)** (1회차 sky-hopper 무변경 게임 2건 간헐 실패 → 재실행 81/81) · `playtest.py --url --games slamlane --tag v2-live` **0/0/0** |
| 배포 (v17) | `dpl_6xYonzuqVwiS4C8pWWHQA37TXiL9` READY · https://popply-arcade.vercel.app · 라이브 `games/slamlane/` sha256 로컬과 동일(`a8ce073c…d488a0`) · `index.html` 동일(`f543e04f…fac066c8`) |
| 육안 확인 스크린샷 | `shots/v2-live-boss-approach.png` · `v2-live-boss-close.png` · `v2-live-boss-hit.png` · `v2-live-boss-down.png` · `v2-live-hyper-slam.png` · `v2-live-jump-ramp.png` · `v2-live-oncoming-warn.png` · `v2-live-oncoming-near.png` · `v2-live-boost-lane.png` · `v2-live-boost-close.png` · `v2-live-home.png` · `v2-live-mobile-home.png` · `v2-live-mobile-play.png` (라이브 `?level=5`/`?level=4` 신경 프레임) + `shots/v2-local-*.png` |
| 교차검증 | 클로드 Opus 5.6(01:05~01:07, `work/reports/2026-12-25/slamlane-v2-crosscheck.md` 반영 판정표) · 단톡방 @닷츠 01:04 요청(`msg_my1r4mzmjx0ifl`) — 02:15 기준 회신 없음 |

## v18 델타 (2026-12-26 · SLAMLANE v3 — 그래픽 품질 선택 + 하이퍼 캡·보스 넉백·역주행 간격 + 폭발 가독성)

| 항목 | 현재 기준 |
|---|---|
| 그래픽 품질 선택 (①) | 홈(`#homeQuality`)·일시정지(`#pauseQuality`) 화면에 `Graphics [Auto][High][Lite]` 세그먼트 3버튼(`data-act="quality"`, `data-q="auto|high|lite"`, `aria-pressed`). 선택은 `sl.quality`(localStorage)에 저장되고 재실행 시 유지. `Auto`=기존 프레임 가드(소프트웨어 GL 0 soft / 터치 4 good / 데스크톱 5 high 시작, `adapt()` 그대로) · `High`=티어 5 고정(`fps.lock=true`, sc 1·px 1.5·msaa 4·refl .5·bloom 5·far 500) · `Lite`=티어 1 고정(sc 1·px 1.25·msaa 0·refl 0·bloom 2·far 320·fx .6·blur 0). `__SL.setQuality(q)`→`{mode,level,lv}`, `__SL.quality.mode`, `__SL.qualityModes=['auto','high','lite']` |
| 고DPR 안전장치 | `resize()`의 `d = Math.min(QL.px, devicePixelRatio, MAX_DPR=2) * QL.sc; if(d>2) d=2` — 백킹 사이즈 ≤ 2×CSS. 모바일 390×844 dpr 3 실측: High dpr 1.5(585×1266) · Lite 1.25(488×1055) · ultra(lv6) 2.0(780×1688) — 상한 2 초과 0 |
| 보스 넉백 (②) | `hitBoss` 장갑 1칸 타격 후 넉백 `clamp(24 + (P.v−G.st.vt)×.16, 26, 34)` m(기존 `max(46,(P.v−vt)×.95)` ≈ 68m) · 재판정 0.35s 유지. 3스테이지 실측: 첫 타격 후 dz 33.4m → 0.37초 뒤 다음 타격, `bossKills=1`·1,000점 고정·격파 2,500×콤보·장갑+1 규칙 그대로. 짧은 파손 연출(흰 스파크 20 + 흰 링 1.3) 추가, `ARMOR n` 콜아웃은 보스 첫 타격에만·팝은 매 타격 |
| 하이퍼 슬램 상한 (②) | 일반 슬램은 기존대로 스매시당 +0.20s(상한 4.6s). **HYPER만** 총 연장 예산 1.3s(3.7→최대 5.0s): `extSlam(add)`가 hyper일 때 `HYPER_EXT=1.3`·`HYPER_CAP=5.0`을 넘기지 못함(보스 타격 +.6·격파 +.5도 같은 예산). 하이퍼 종료 시 `hyperLock=G.time+6`으로 재발동 제한(그 안에는 스트릭 2라도 hyper=false), 종료 시 slamStreak 0. `__SL.state.slamExt`(0~1.3)·`hyperLock`(남은 초). 실측: 하이퍼 4.94s·연장 1.30 상한·스매시 9회에도 5.0s 초과 0, lock 0.8s 남은 시점 스트릭 2→hyper false |
| 역주행 간격 (②) | `spawnOncoming` 거리 `max((P.v+32)×2.1, (P.v+vt+30)×1.55)` — 경고 후 여유 ≥1.55s(실측 1.61s, 경고 셰브런 5개). 보스 교전 중 역주행 0: `bossNear`(보스 생존 또는 보스 등장 520m 전)에는 `oncAt` 240m 연기 + 보스 행 스폰도 역주행 생존 중엔 대기. 6스테이지 실측 bossFrames 152샘플 oncWhileBoss 0. `__SL.state.oncLead`(초) |
| 폭발·화재 가독성 (③) | `FLASH_CAP=.34`(setFlash 알파 상한) · 플래시 감쇠 2.6→3.6/s · 포스트 셰이더 플래시를 화면 가장자리 가중(`uFx.z×mix(.26,.96,m)`)으로 바꿔 중앙 대비 유지. `fxBlast`는 흰 코어 링 2.6 + 핫 링 3.0 + FIRE 링 + 흰 스파크 26·핫 스파크 40·파편 12, glow 3.0·α.22, FIRE 12개·α.66, 조명 r28·[1.8,.7,.22]. `fxBossBurst`도 같은 문법(흰 링 3장·흰 스파크 30·파편 18). 크래시·슬램·클리어 플래시도 낮춤 |
| 포털 히어로 (3) | `GAMES.slamlane.heroSub`(en/ko) 추가 — `paintHero`가 `(g.heroSub||g.desc)[LANG]`. EN `…A 3D night drive across 12 stages — jump ramps, oncoming cars, HYPER SLAM chains and armoured truck bosses.` / KO `…3D 야간 질주. 12스테이지 — 점프 램프, 역주행 차량, 하이퍼 슬램 연쇄, 장갑 트럭 보스가 기다립니다.` (카드 `desc`는 2줄 유지). 정적 `<p id="heroSub">`도 같은 EN 문구. `long` 설명 끝에 보스·램프·역주행·하이퍼 문단 추가. `Slam<em>lane</em>`/`슬램<em>레인</em>`·`12 stages`·`★ 36`·태그라인 구조 유지 |
| 계약·훅 | `__SL.version=3` · 기존 state 키 전부 유지 + `slamExt`·`hyperLock`·`oncLead` · `quality.mode`·`setQuality`·`qualityModes` · 기존 `adapt/resetAdapt/level/objects/stages` 그대로 |
| 툴 | `playtest.py` `play_slamlane`에 `v3 hooks`(version 3·quality modes·slamExt/oncLead)·`v3 quality`(High→high px1.5 dpr≤2 locked / Lite→lite / Auto→lock false·lv=start) 검사 추가. `qc_audit` 90·`verify` 81 그대로 |
| 검증 (로컬) | `qc_audit.py --tag night12-local` **90/90 PASS** · `verify.py` **81/81 PASS (problems 0)** · `playtest.py --games slamlane --tag night12-local` **0/0/0**(스테이지1 3별 10,763점·13대, Night Run 1,888점, 모바일 드래그 x 0→6.85·탭 슬램 2.95s) · 프로브: `adapt` v17과 동일(good→mid→lite→good·30Hz 유지·지터↓), 봇 12/12 스테이지 클리어, 하이퍼 4.94s·연장 1.30 상한, 보스 넉백 33.4m·0.37s 재타격·격파 1, 역주행 여유 1.61s, 보스 중 역주행 0 |
| 단일 파일·미니앱 | `build_single.py` **749.6KB(767,609B)** — slamlane 인라인 151.8KB(전 148.2KB), 1MB 안(v15 M-06 예외) · 미니앱 `49baeb78-9f5b-4de5-bac3-a821bee1eef8` 갱신·`mini-app pull` sha256 일치(`0dc39d63…ba31d`) |
| 검증 (라이브) | `qc_audit.py --url --tag night12-after` **90/90 PASS** · `verify.py --live` **81/81 PASS (problems 0)** · `playtest.py --url --games slamlane --tag night12-after` **0/0/0** |
| 배포 (v18) | `dpl_HHtgY4G7PHnXMSZHr1tbyCNEvteT` READY · https://popply-arcade.vercel.app · 라이브 `games/slamlane/` sha256 로컬과 동일(`9d1f1473…f47f4b`) · `index.html` 동일(`c65a6032…4f1ba`) |
| 육안 확인 스크린샷 | `shots/night12-after-desktop-lobby.png`·`night12-after-mobile-lobby.png`·`night12-after-mobile-ko.png`(히어로 EN/KO 5줄·4줄, 겹침·잘림 0) · `shots/playtest-night12-after-slam-home.png`(Graphics Auto/High/Lite 행) · `shots/playtest-night12-after-slam-pause.png` · `…-slam-play.png` · `…-mobile-slamlane.png` · 폭발 전후 비교 `shots/v3-before-v17-blast-1-b.png` vs `shots/v3-after2-blast-1-b.png`/`-c.png` |

## v19 델타 (2026-12-30 · 게임오버 광고 기회 훅 + 결과 화면 '점수 공유' + 목표 세션 3분 기준)

| 항목 | 현재 기준 |
|---|---|
| 광고 기회 훅 (P-11) | 대표작 3종에 `adOpportunity(when)` — Core Breaker·Orbit Snap은 `showScreen('over'|'clear')`, SLAMLANE은 `show(id)`에서 **결과 화면 진입 시 1회** 호출. 브리지: `window.CrazyGames.SDK.ad`가 있으면 `requestAd('midgame', {adStarted, adFinished, adError})`(+광고 동안 오디오 duck `adDuck`), 없으면 `notify('ad_opportunity', {when, score, stage})` → `{source:'popply-game', type:'ad_opportunity', game, when:'gameover'|'clear', score, stage}`. **세션당 60초 쿨다운**(`AD.cooldownMs=60000`) — 같은 세션의 다음 결과 화면은 요청하지 않음. 훅: `__CB/__SL/__OS.adInfo` → `{count,last,cooldownMs}`. 포털은 광고를 띄우지 않고 `localStorage['popply.adOpps']`에 횟수만 기록(`__PORTAL.adOpps()`), P-03 유지 |
| CrazyGames 빌드 | `crazygames/tools/build_crazygames.py`: `SHARE_URL` → `https://www.crazygames.com/game/core-breaker`, `notify` 비활성 유지, **호스트가 crazygames.com(또는 `?useLocalSdk=true`)일 때만** SDK v3 스크립트를 불러 `SDK.init()` — 로컬·다른 호스트는 외부 요청 0·콘솔 0. `leftover_portal_refs: 0`, 빌드 138.6KB·zip 39.7KB |
| 점수 공유 (P-12) | 결과 화면 버튼 `Share score`/`점수 공유` — CB `#btnShareClear`(Replay·Share·Map 3열 `.btn-row.three`)·`#btnShareOver`(Map·Share 2열 `.btn-row`), SL `[data-act="share"]`(over 2열·clear 3열 `.row.three`), OS `#btnShareClear`·`#btnShareOver`(2열 `.btn-row`). 클릭 → `navigator.share`(있으면) → 실패/부재 시 `navigator.clipboard.writeText` → `execCommand('copy')` 폴백 → 버튼 라벨 `Copied!`/`복사됨` 1.6초 + `.copied` 강조. 클립보드·공유 모두 막힌 미니앱 웹뷰에서는 `#shareBox`(선택 가능한 공유 문구, 9초) 표시. 문구 `… · Stage {n} · {score} pts — beat me: https://popply-arcade.vercel.app/#play=<id>&c=<score>`(KO 동일, SL 엔들리스 `Night Run`·OS 엔들리스 `Surge`). `__CB/__SL/__OS.shareInfo` → `{count,text}`. 포털 iframe `allow`에 `clipboard-write; web-share` 추가. 480px 이하 3열은 11.5px·padding 3px, CB `.clear-wrap{width:100%}`로 340px 폭 확보 |
| 툴 | `tools/qc_audit.py`: `AD_REC`(ad_opportunity 메시지 수집) + 대표작 3종 `game_<id>_ad_opportunity`·`game_<id>_share_button` 6검사 추가(**90→96**). `tools/share_ad_check.py` 신규: 1280×800·390×844(터치) × 3종 × 게임오버/클리어/쿨다운/복사 피드백/문구/오버플로/KO 라벨/클립보드 차단 폴백 **75검사** + 스크린샷 `shots/v19-<tag>-<vp>-<game>-{over,over-copied,clear}.png` |
| 검증 (v19) | 로컬 `qc_audit.py --tag v19-local` **96/96 PASS (0 problems)** · `share_ad_check.py --tag local` **75/75 PASS** · `verify.py --live` **86 passed / 0 failed / problems 0** · `verify_crazygames.py` 12해상도 **PROBLEMS 0**(external 0·console 0) · 단일 파일 **763.0KB(781,353B)** — v15 M-06 예외(1MB 이내) |
| 배포 (v19) | `dpl_6P1iVChJ6Smhaebn8uquxYwx423D` READY · https://popply-arcade.vercel.app · 라이브 `games/core-breaker/index.html` 142,307B·`index.html` 158,522B 로컬과 sha256 동일 · 미니앱 `49baeb78-9f5b-4de5-bac3-a821bee1eef8` 갱신(763.0KB) |
| 라이브 검증 (v19) | `qc_audit.py --url --tag v19-live` **96/96 PASS** · `verify.py --live https://popply-arcade.vercel.app` **86 passed / 0 failed / problems 0** · `playtest.py --url --games slamlane,core-breaker,orbit-snap --tag v19-live` **0 blocker / 0 major / 0 minor** · `share_ad_check.py --url https://popply-arcade.vercel.app --tag live` **75/75 PASS** |
| 육안 확인 스크린샷 (라이브) | `shots/v19-live-desktop1280-core-breaker-over.png` · `v19-live-desktop1280-core-breaker-clear.png` · `v19-live-mobile390-core-breaker-over-copied.png`(Copied!) · `v19-live-mobile390-core-breaker-clear.png` · `v19-live-desktop1280-slamlane-over.png` · `v19-live-desktop1280-slamlane-clear.png`(Restart·Home·Share score 3열) · `v19-live-mobile390-orbit-snap-over-copied.png` · `v19-live-fallback-noclipboard.png`(클립보드 차단 시 선택 상자) — 겹침·줄바꿈 깨짐·가로 스크롤 0 |

## v21 델타 (2026-12-31 · 7종 확산 — 게임오버 광고 기회 훅 + 결과 화면 '점수 공유' 전 10종 + CrazyGames 제출 문안 Ads: Yes)

| 항목 | 현재 기준 |
|---|---|
| 7종 확산 (P-11·P-12) | v19 대표작 3종과 같은 패턴을 나머지 7종에 적용 — `stack-pulse`·`2048-blitz`·`neon-orbit`·`berry-perfect`(종료 결과 1개: `endRun`)·`beat-drop`·`merge-meadow`·`sky-hopper`. 게임오버·클리어(종료) 화면 진입 시 `adOpportunity(when)` 1회 — CrazyGames SDK 있으면 `requestAd('midgame', {adStarted, adFinished, adError})`+`adDuck`, 없으면 포털 `postMessage({source:'popply-game', type:'ad_opportunity', game, when, score, stage})`. **세션당 60초 쿨다운** (`AD.cooldownMs=60000`) — 결과 화면이 연달아 열려도 두 번째는 요청 안 함. 훅 `__SP/__BP/__BL/__NO/__BD/__MM/__SH.adInfo` → `{count, last, cooldownMs}`, `shareInfo` → `{count, text}` |
| 공유 버튼 UI (P-12) | 오버 화면 2열 `.btn-row`: `stack-pulse`·`2048-blitz`·`neon-orbit` `#homeBtn`+`#btnShareOver`(직접 실행 시 home 숨김 → share가 2열 전체 차지), `beat-drop`·`merge-meadow`·`sky-hopper` `#btnOverList/#btnOverHome/#btnClearList`+`#btnShareOver`, 클리어 화면 `#btnShareClear`(`beat-drop`는 Replay와 2열·All tracks는 아래 전체, `merge-meadow`·`sky-hopper`는 Stages와 2열). `berry-perfect` 결과 시트는 Shop·Home 2열 아래 전체 폭 `#btnShareOver`. 모두 `white-space:nowrap`, 클릭 → `navigator.share` → `clipboard.writeText` → `execCommand('copy')` 폴백 → 라벨 `Copied!`/`복사됨` 1.6초 + `.copied` 강조, 클립보드·share 모두 막힌 미니앱 웹뷰는 `#shareBox` 선택 상자 9초 |
| 공유 문구 | 스테이지 게임: `… · Stage {n} · {score} pts — beat me: https://popply-arcade.vercel.app/#play=<id>&c=<score>`(KO `… {n}스테이지 · {score}점 — 이길 수 있어?`). `beat-drop`은 `Track {n}`, `sky-hopper`는 `{score}m`(엔들리스는 `Endless`/`엔들리스`), `merge-meadow`는 엔들리스 변형, 스테이지 없는 4종(`stack-pulse`·`berry-perfect`·`2048-blitz`·`neon-orbit`)은 `{score} pts`(2048은 `max tile {tile}` 추가) |
| 확인 지점 | `stack-pulse`=endGame, `2048-blitz`=over(), `neon-orbit`=endGame, `berry-perfect`=endRun(), `beat-drop`=showScreen('clear'\|'over'), `merge-meadow`=winStage()/fail(), `sky-hopper`=clearStage()/fallOut() |
| CrazyGames 제출 문안 | `crazygames/submission/CORE_BREAKER_CRAZYGAMES_SUBMISSION.md` — **Ads: No → Yes**. `midgame`(게임오버·클리어 결과 화면 1회, 세션당 60초 쿨다운) / `rewarded`(현재 미사용·향후 부활·보상형 예약) 구분 명시, SDK v3 로더는 crazygames.com 호스트에서만, Description의 'no ads' 문구 제거, 빌드 크기·해시 최신화(39.7KB ZIP · index.html 141,189B · `ec943f23723b3c69`). 외부 제출·업로드는 2027-01-10 예정 — 문서 갱신만 |
| 툴 | `tools/qc_audit.py` `AD_SHARE_GAMES` 3종→**10종**(`game_<id>_ad_opportunity`·`game_<id>_share_button` +14검사, **96→110**). `tools/share_ad_check.py` 10종 확장 — 1280×800·390×844(터치) × 10종 × 게임오버/쿨다운/공유/피드백/문구/오버플로 + 클리어 3종... 전체 **214검사**(6종 클리어 보유×12 + 4종×8 = 104/뷰포트 × 2 + KO 2 + 폴백 4) + 스크린샷 `shots/v21-<tag>-<vp>-<game>-{over,over-copied,clear}.png` |
| 검증 (로컬) | `qc_audit.py --tag v21-local` **110/110 PASS (0 problems)** · `share_ad_check.py --tag v21-local` **214/214 PASS** · `verify.py` **81/81 PASS (problems 0)** · `playtest.py` 나머지 7종 데스크톱 **0 blocker / 0 major / 0 minor** (v21-a 4종·v21-b 3종) · `verify_crazygames.py` 12해상도 **PROBLEMS 0** · 단일 파일 **784.0KB(802,817B)** — v15 M-06 예외(1MB 이내) |
| 배포 (v21) | `dpl_6jdygrcdMoqdEVtg6Kg2LM4gT7mF` READY · https://popply-arcade.vercel.app · 라이브 `games/<7종>/index.html`·`index.html` 로컬과 sha256 동일 · 미니앱 `49baeb78-9f5b-4de5-bac3-a821bee1eef8` 갱신·`mini-app pull` sha256 일치(`168b532c68effbe3`) |
| 라이브 검증 (v21) | `qc_audit.py --url https://popply-arcade.vercel.app --tag v21` **110/110 PASS (0 problem groups)** · `share_ad_check.py --url https://popply-arcade.vercel.app --tag v21` **214/214 PASS** |
| 육안 확인 스크린샷 (라이브) | `shots/v21-v21-desktop1280-stack-pulse-over-copied.png` · `v21-v21-mobile390-stack-pulse-over-copied.png`(2열 Back to Popply·Copied!) · `v21-v21-mobile390-2048-blitz-over.png`(Back to Popply·Share score 2열) · `v21-v21-mobile390-berry-perfect-over.png`(Shop·Home 아래 Share score 전체 폭) · `v21-v21-mobile390-merge-meadow-clear.png`(Stages·Share score 2열) · `v21-v21-mobile390-sky-hopper-over-copied.png`(Stages·Copied! 2열) · `v21-v21-desktop1280-beat-drop-clear.png`(Replay track·Share score 2열 + All tracks) · `v21-v21-desktop1280-neon-orbit-over.png` — 겹침·줄바꿈 깨짐·가로 스크롤 0 |

## v22 델타 (2026-12-31 · 'Your arcade' 전 아케이드 통합 밴드 + 오늘의 추천 칩 + 법적 페이지 토큰·README 10종 정리)

| 항목 | 현재 기준 |
|---|---|
| 전 아케이드 밴드 | `Your arcade` — 별 게임 5종 합산: **Stars ★ x/198**(Core Breaker 72 · Slamlane 36 · Orbit Snap 36 · Sky Hopper 36 · Merge Meadow 18), **Stages cleared x/66**(24·12·12·12·6), **Games played x/10**(최고 기록 있는 게임), Achievements x/8. 'Best records'(합계) 통계 삭제. `STAR_GAMES` 레지스트리 + `readProgressObj`(popply.slprogress/osprogress/shprogress → sl/os/sh.progress 폴백, merge-meadow는 `mm.progress`) + `starsFromProgress` + `arcadeStats()`. `paintStats`가 매 갱신마다 재계산 |
| 게임별 별 줄 | 통계 밑 `#starBreakdown` 한 줄 `Stars by game`/`게임별 별` — `Core Breaker 0/72 · Slamlane 0/36 · Orbit Snap 0/36 · Sky Hopper 0/36 · Merge Meadow 0/18`, 각 `.bd-game` 버튼(`data-play`)은 그 게임을 바로 연다(40px 타깃). 데스크톱 1줄, 390px 2줄 |
| 목표 문구 | `arcadeGoal()` 전 아케이드 기준 EN/KO — 첫 방문 `goalStart`(Play any game…/아무 게임이나…), 진행 중이면 가장 앞선(별 비율) 미완료 별 게임 `goalNextGame`(Next: clear stage {n} in {game}.), 전 스테이지 클리어·별 남음 `goalStarsIn`, 전 별 수집 `goalAll`. Core Breaker 모드 카드 바닥은 `cbAll` 별도 키 |
| 오늘의 추천 (P-14) | 밴드 헤더 오른쪽 `#dailyPick` 칩 — `dailyPick()` = `GAMES[로컬 날짜 일수 % 10]`(하루 동안 고정, 10일이면 전 10종 순환). 기록 있으면 `beat {best}`/`최고 {n} 넘기` + 클릭 시 `#play=<id>&c=<best>` 챌린지로 열림(플레이어 상단 `Beat {n}` 칩), 없으면 `first score today`/`첫 점수 남기기`. `__PORTAL.dailyPick()` → `{id, day, challenge, stars, maxStars, cleared, stages, played, games, goal}`, `__PORTAL.version` 3→4. `.dailypick` 42px(모바일 44px 전폭) |
| 법적 페이지 토큰 | `site/assets/legal.css` `--paper #FBFAF6→#F4F3EE`·`header rgba(251,250,246,.9)→rgba(244,243,238,.9)`, about/privacy/terms `theme-color #F4F3EE` 추가 — 라이브 실측 body rgb(244,243,238) |
| README·저장소 | `nine`→`ten`(요약문·게임 목록 10종 표에 Slamlane 10행 추가·'아홉'→'열'), 저장소 구조 게임 10종·단일 파일 785KB·verify 문구 9종→10종. `.gitignore`에 `crazygames/test-shots/`(22MB)·`crazygames/videos/`(186MB) 추가(디스크는 유지) |
| 툴 | `tools/qc_audit.py` band 프로브 확장 + `arcade_band_whole`·`daily_pick_chip`·`daily_pick_opens_with_challenge` 3검사 추가(**110→113**) — 오늘 추천 게임에 popply.best 4321 시드 → 칩 `data-challenge=4321`·`Beat 4,321`·hash `c=4321` 확인 |
| 검증 (로컬) | `qc_audit.py --tag v22-local` **113/113 PASS (0 problems)** · `share_ad_check.py --tag v22-local` **214/214 PASS** · `verify.py` **81/81 PASS (problems 0)** · 게임 파일 무수정(playtest 대상 0) · 단일 파일 **789.9KB(808,906B)** — v15 M-06 예외(1MB 이내) |
| 배포 (v22) | `dpl_5G2Go4hcT73PRN9VnuFSuwyxgi5p` READY · https://popply-arcade.vercel.app · 라이브 index/about/terms/privacy/legal.css sha256 로컬과 동일 · 미니앱 `49baeb78-9f5b-4de5-bac3-a821bee1eef8` 갱신(790KB)·`mini-app pull` sha256 일치(`f954dafb46a40d8b`) |
| 라이브 검증 (v22) | `qc_audit.py --url https://popply-arcade.vercel.app --tag v22` **113/113 PASS (0 problem groups)** · `share_ad_check.py --url https://popply-arcade.vercel.app --tag v22` **214/214 PASS** |
| 육안 확인 스크린샷 (라이브) | 전/후 비교 `shots/v22-before-desktop-band.png`·`v22-before-mobile-band.png`·`v22-before-about.png` → `v22-after-desktop-band.png`·`v22-after-mobile-band.png`·`v22-after-about.png` · `v22-after-desktop-band-seeded.png`(13/198·5/66·4/10·1/8, 게임별 별 줄, beat 980 칩) · `v22-after-mobile-band-ko.png`(오늘의 추천 오빗 스냅) · `v22-after-daily-pick-open.png`(오늘의 추천 → Orbit Snap 플레이어) — 겹침·가로 스크롤 0 |
