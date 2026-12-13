# QC_REPORT_002 — Popply v2 전면 개편 · 2차 전수 검수

| 항목 | 내용 |
|---|---|
| 검수일 | 2026-12-13 |
| 대상 | **https://popply-arcade.vercel.app** (v2 · 게임 4종) + 픽클 미니앱 `49baeb78-9f5b-4de5-bac3-a821bee1eef8` |
| 기준 | [`QC_CHECKLIST.md`](QC_CHECKLIST.md) v1.0 · 1차 결과 [`QC_REPORT_001.md`](QC_REPORT_001.md) |
| 증거 | 자동 `shots/qc-final.json`(라이브) · `shots/qc-v7.json`(로컬) · 스크린샷 `shots/v2-*.png`, `shots/live-*.png` |
| 결론 | **자동 53/53 PASS · Blocker 0 · Major 0 · 콘솔/페이지/요청 오류 0** → 1차의 FAIL 13건 전부 종결 |

---

## 1. 1차 → 2차 비교

| 항목 | v1.1 (1차) | v2 (2차) |
|---|---|---|
| 플레이 가능 게임 | 3종 | **4종** (+Neon Orbit) |
| 카드 썸네일 | 정지 일러스트 (neon-reflex는 요소 5개) | **4종 모두 실제 플레이 화면 재현 SVG + CSS 모션** |
| 첫 화면 | 파스텔 텍스트 히어로 (게임 화면 0) | **게임 아트가 먼저 보이는 히어로 + Play CTA** |
| 플레이 프레임 | 흰 상단바 + 흰 스테이지 | **다크 몰입 스테이지 + 6개 컨트롤 + 하단 Up next 3종** |
| 터치 타깃 40px 미만 | 10개 | **0개** |
| 푸터 명암비 | 2.74:1 | **7.48:1** |
| og/canonical | 없음 | **og 4종 + 1200×630 이미지 + canonical** |
| robots/sitemap/JSON-LD | 없음 | **3종 모두 배포** |
| 게임 소개 텍스트(HTML) | 없음(캔버스 안) | **게임별 4개 블록 + About 2문단** |
| 재시작 1탭(Berry Perfect) | 실패(버튼만 인식) | **PASS** |
| 미니앱 게임 수 | 3종 | **4종 인라인(232.8KB)** |

## 2. 자동 검수 (라이브 53/53)

| 영역 | 체크 | 결과 |
|---|---|---|
| 정책·SEO | HTTP 200, title 31자, description 132자, og:title/desc/image, canonical, h1 1개, lang/viewport, 법적 3페이지 200(2.4~3.2천 자), 푸터 링크 3종 | **전부 PASS** |
| 레이아웃 | 360·390·768·1440 가로 넘침 0, above-the-fold에 Play CTA 노출(390: y=518) | **PASS** |
| 카탈로그 | 플레이 카드 4 + '작업 중' 타일 3, 장르 필터 all=4/reflex=2/puzzle=1/arcade=1, 한·영 검색 1건씩, 썸네일 4종 모두 그래픽 요소 ≥6 | **PASS** |
| 접근성 | 버튼 라벨 누락 0, 40px 미만 0, `:focus-visible` 존재, reduced-motion 존재, 본문 대비 4.5:1 이상(본문 8.31, 카드 8.31, 푸터 7.48) | **PASS** |
| 성능 | 로비 HTML 68KB, DOM 519노드, 요청 1건(외부 요청 0) | **PASS** |
| 게임 4종 | 각 게임 로드 42~172ms, 시작 상태 `play`, 오디오 컨텍스트 생성 1, 재시작 1탭, iframe 가로 넘침 0 | **PASS** |
| 사운드 동기화 | 포털 토글 → 4게임 `*.mute` 키 `1` 기록 + `postMessage` 수신으로 게임 내부 `muted` 전환 확인(NO·SP·BL 훅 실측, BP는 키·코드 경로 확인) | **PASS** |
| 플레이어 | 홈/사운드/재시작/풀스크린/닫기 + Up next 3종 | **PASS** |
| 미니앱 단일 파일 | 4종 인라인, 390에서 넘침 0, 플레이 카드 4 | **PASS** |
| 오류 | 콘솔 error 0 · uncaught 0 · 실패 요청 0 | **PASS** |

전체 증거: `shots/qc-final.json`.

## 3. 육안 검수 (스크린샷 직접 확인)

| 화면 | 파일 | 판정 |
|---|---|---|
| 모바일 로비 | `shots/v2-mobile-lobby.png` | 게임 아트 → 제목 → CTA 순서로 읽히고, 4개 게임 칩으로 바로 진입 가능. 여백·정렬 안정적 |
| 데스크톱 로비 | `shots/v2-desktop-lobby.png` | 히어로 좌 텍스트/우 게임 화면, 4열 카탈로그. 카드마다 장르·시간·BEST 배지 노출 |
| 카탈로그/About | `shots/live-desktop-catalog.png`, `shots/live-desktop-about.png` | 썸네일이 게임 오브젝트를 그대로 보여줌, About에 게임별 조작·규칙 텍스트 |
| 플레이 프레임(데스크톱) | `shots/v2-desktop-player.png` | 다크 스테이지·상단 6컨트롤·하단 Up next. 게임이 떠 보이고 다음 게임 동선 있음 |
| 게임 4호 플레이 | `shots/v2-game4-play.png` | 궤도·암석·플레이어 트레일·+1 파티클이 실제 플레이 중으로 보임 |
| 게임 4호 결과 | `shots/live-game4-over.png` | 점수·BEST·회피·최고 연속 + "아무 곳이나 탭" 안내 |
| 한국어 로비 | `shots/v2-mobile-ko.png` | 카드·필터·히어로·통계 문구가 전부 한국어, 잘림 없음 |

**남은 시각적 판단**: 로비는 "밝은 놀이방 + 어두운 플레이 룸"의 의도된 대비로 읽힌다. 썸네일은 외부 이미지 0장 원칙 때문에 SVG 장면인데, 4종 모두 게임 고유 오브젝트(블록·베리·타일·행성)가 식별된다. 다만 Poki 수준의 캐릭터·연출 밀도는 아니므로, 5호 이후 캐릭터 IP를 넣는 것이 다음 시각적 도약 지점이다.

## 4. 이번에 바꾼 것

### 4-1. 로비 (전면 재작성)
- 브랜드 헤더: 로고·검색(`/` 단축키)·사운드 토글·EN/KO(각 42px 타깃).
- 히어로: **신작 Neon Orbit의 실제 플레이 화면**(행성·궤도·암석·플레이어) + Play pill + 4게임 바로가기 칩 + "1 tap · 30–60s · Free" 통계.
- 카탈로그: All/Reflex/Puzzle/Arcade 칩 + 카운트, 16:10 썸네일, NEW/HOT·BEST 배지, 장르·조작·소요시간, 호버 6px 부상 + 중앙 플레이 버튼.
- "작업 중" 3종은 점선 타일로 낮춰 플레이 4종과 위계를 분리.
- About: 게임별 규칙·조작·팁 4블록(AdSense 콘텐츠 두께 확보, HTML 크롤 가능).

### 4-2. 플레이 프레임
- 다크 스테이지 + 그리드/비네트, 중앙 1080px 프레임.
- 상단: 홈 · 제목/장르 · HOW 팁 · 챌린지 칩 · BEST · 사운드 · 재시작 · 전체화면 · 닫기.
- 하단: **Up next** 3종(썸네일+이름), 클릭 시 즉시 게임 전환.
- 사운드 토글은 포털 값(`popply.mute`)을 각 게임 키(`sp.mute` 등)에 미러링하고 `postMessage`로 실시간 전달 → 게임 안 사운드 버튼은 중복이라 임베드 시 숨김.

### 4-3. 게임 4호 `Neon Orbit` (신규 30KB)
- 규칙: 핵 주위 두 궤도, 탭으로 궤도 전환, 암석 회피. 회피 1회 1점, 5연속마다 배율, 10연속마다 화면 플래시·팡파르.
- 손맛: 전환 whoosh(사인 스윕+하이패스 노이즈), 회피음 반음 상승, 충돌 저역 붐+화면 흔들림+진동, 파티클·궤도 링 펄스·트레일.
- 저장: `no.best` / `no.mute` / `no.lang`, 포털 사본 `popply.best.neon-orbit`.
- 접근성: `startBtn`/`btnStart` 공통 시작 셀렉터, 결과 화면 아무 곳 1탭 재시작.

### 4-4. 기존 3종 보완
- **Berry Perfect**: 결과 화면 **아무 곳 1탭 재시작**(1차 Blocker 종결), 점수 부모 전달(`postMessage`) 추가, 포털 언어/음소거/최고점 메시지 수신, 결과 시트에 재시작 안내문 추가.
- **2048 Blitz**: 포털 음소거 메시지 수신.
- **Stack Pulse**: 포털 음소거 메시지 수신.
- 4종 모두: 포털 임베드 시 게임 내 사운드 버튼 숨김, 폰트 스택 정리(리눅스/데스크톱에서 세리프로 떨어지던 문제 제거).

### 4-5. 한국어/영어 문구 정리
- 히어로 킥커('이번 주 신작')를 i18n에 연결, 한국어 통계 문구('탭 한 번에 시작 · 30~60초 한 판 · 무료 · 설치 없음') 교정, 390px에서 CTA 두 개가 한 줄에 들어가도록 크기 조정.

### 4-6. 운영/정책
- `assets/og.png`(1200×630), `robots.txt`, `sitemap.xml`(게임 URL 포함), JSON-LD WebSite.
- canonical·og:url은 웹 빌드에만, 미니앱 단일 파일에서는 제거.

## 5. 검수 도구 (지속 운영용)

| 파일 | 용도 |
|---|---|
| `QC_CHECKLIST.md` | 8개 영역 70여 항목, 심각도·측정법·릴리스 게이트 |
| `tools/qc_audit.py` | 체크리스트 자동 측정(로컬/라이브), JSON 증거 + 스크린샷. `--url`로 배포본 검수 |
| `tools/shots.py` | 로비/플레이어/게임4/한국어 스크린샷 일괄 촬영(`--url`, `--prefix`) |
| `tools/verify.py` | 기존 기능 회귀 검증(로비·필터·검색·게임 3종·단일파일) |
| `tools/build_single.py` | `site/` → 미니앱 단일 파일(4종 인라인) |
| `tools/og_image.py` | OG 이미지 재생성 |

```
python3 tools/qc_audit.py                                        # 로컬
python3 tools/qc_audit.py --url https://popply-arcade.vercel.app --tag final
python3 tools/shots.py --url https://popply-arcade.vercel.app --prefix live
```

## 6. 남은 리스크 · 다음 단계

| 항목 | 상태 | 다음 |
|---|---|---|
| 애드센스 신청 | **미신청**(지호 님 승인 필요) | 게임 6종·업데이트 이력 쌓인 뒤 신청 |
| 도메인 | vercel.app 서브도메인 | `popply.games` 등 구매는 결제라 미실행 |
| 소리 실제 청취 | 코드/컨텍스트 생성만 검증 | 지호 님 폰에서 1회 청취 판정 필요 |
| iPhone 사운드 | `AudioContext` 없으면 무음(예외 0) | iOS에서는 무음 동작 확인 필요 |
| 5호 제작 | 미착수 | `Merge Meadow`(퍼즐) 또는 `Beat Drop`(리듬) |
| 미니앱 실기기 | 픽클 업데이트 완료(4종) | 폰에서 로비→4종 1회 확인 |

## 7. 배포·저장소 기록

| 단계 | 결과 |
|---|---|
| Vercel 프로덕션 | `https://popply-arcade.vercel.app` (배포 2회: 디자인 반영 → 사운드 버튼/토스트 보정) |
| 미니앱 | `49baeb78-9f5b-4de5-bac3-a821bee1eef8` 페이지 갱신(232.8KB, 4종 인라인) |
| Vercel 인증 | CLI 로그아웃 상태여서 device-flow 승인 + 프로젝트 팀 토큰(`pickle-horti-team-room`, 2027-11 만료)으로 배포. 새 토큰 생성·노출 없음 |
| 로컬 git | v2 커밋(아래 커밋 해시 참조) · GitHub 푸시는 403 권한 제한으로 미실행 |
