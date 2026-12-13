# QC_REPORT_003 — Popply v3 · 실제 플레이(Playtest) 전수 검수

| 항목 | 내용 |
|---|---|
| 검수일 | 2026-12-13~14 (v3 빌드) |
| 대상 | 로컬 `work/arcade-portal/site` · 라이브 **https://popply-arcade.vercel.app** · 픽클 미니앱 `49baeb78-9f5b-4de5-bac3-a821bee1eef8` |
| 기준 | [`QC_CHECKLIST.md`](QC_CHECKLIST.md) v1.1 — 기존 A~G + **PT(실제 플레이테스트) 10항목** + **S(스테이지 진행/곡선) 10항목** |
| 도구 | `tools/playtest.py`(실제 입력) · `tools/qc_audit.py` · `tools/verify.py` · `playtest.py --static` |
| 증거 | `shots/playtest-base-*.json`(수정 전) · `shots/playtest-final-a/b/d.json`, `shots/playtest-live4.json`(수정 후) · `shots/qc-final4.json`, `qc-live4.json` · `shots/v3-*.png` |
| 결론 | **실제 플레이 blocker 0 · major 0 · minor 0** (5종, 데스크톱 1440×960 + 모바일 390×844) · QC 63/63 · verify 37/37(라이브) · 스테이지 1→2→3 실제 클리어 |

---

## 0. 요약 — 이번 검수에서 실제로 바뀐 것

| # | 발견 (실제 플레이에서) | 심각도 | 조치 |
|---|---|---|---|
| H-01 | Stack Pulse **PERFECT 판정이 사실상 맞출 수 없음** — 이동 640px 중 ±4.2px(약 24ms) 창, 화면에 표시도 없음. 예측 타이밍 40회 시도에 PERFECT 0회 | Major | 창을 블록 폭 비례(`최대 16px`, 약 35~80ms)로 넓히고, 목표 줄에 **노란 PERFECT 밴드**를 그려 조준 가능하게. 수정 후 실제 입력 12/12 PERFECT |
| H-02 | Neon Orbit **보이지 않는 충돌 꼬리** — 암석이 지나간 뒤 0.42rad(24°, 약 311ms)까지 같은 레인에 있으면 사망. 암석 크기(0.057rad)의 7배 히트박스 | Major | 충돌 창을 암석 크기 기반(`0.045 + size/R`, 약 0.13rad≈90ms)으로. 화면에 보이는 접촉과 일치 |
| H-03 | Berry Perfect: 점수 526을 넘고 있는데도 포털 **BEST가 0**으로 남음(러너 종료 시에만 저장) | Minor | 수확할 때마다 `bp.best`를 즉시 갱신, 신기록 판정은 런 시작 시점 값과 비교 |
| H-04 | 모바일에서 Berry 일시정지·2048 언어 버튼이 **38px** (터치 타깃 40px 미달) | Minor | 40px로 확대 |
| H-05 | 플레이 중 **포털 토스트가 패들 위**에 떠서 조작을 가림(신기록/업적 토스트) | Major | 플레이어가 열려 있을 때 토스트를 상단(탑바 아래)으로 이동 |
| H-06 | 데스크톱에서 Berry의 560px 세로 캔버스가 1120px 프레임 안에 흰 여백으로 떠 보임 | Minor | 포털 플레이어에 게임별 프레임 폭(`narrow=560px`) 적용 |
| H-07 | Core Breaker 클리어 직후 **0.7초 빈 화면**(장면을 숨기고 오버레이를 늦게 표시) | Minor | 클리어/결과 화면에서도 장면을 얼려 그대로 보여주고, 비네트를 얹어 전환을 연속으로 |
| H-08 | 3별 클리어 화면에서 **세 번째 별이 안 보임**(오버레이 표시 후 애니메이션 지연이 누적, 1.1초 시점 opacity 0) | Minor | 별 등장 지연을 .12/.24초로 줄이고, 1.9초 시점 스크린샷으로 3별 확인 |
| H-09 | 모바일 플레이어 상단바에서 **STAGE 칩·부제가 버튼과 겹쳐 잘림**(390px) | Major | 700px 이하에서 STAGE 칩/부제 숨김 — 스테이지는 게임 HUD가 이미 표시. 상단바 `scrollWidth=390` 확인 |
| H-10 | 게임오버 결과 화면이 0.56~0.7초 늦게 뜨는데 그 사이 입력이 먹히지 않는 것처럼 보임 | Minor | (설계 유지) 오버레이 대기 후 1탭 재시작을 하네스가 기다리도록 수정 — 실제 결함 아님 |

> 하네스 자체 결함 3건도 기록한다(제품 결함과 구분): ① Berry의 560px 캔버스 오프셋을 빼먹어 엉뚱한 좌표를 클릭 ② 결과 오버레이 표시 전에 재시작 클릭 ③ iframe과 상위 프레임의 `performance.now()` 시계 차이로 입력 지연이 600ms로 오측정. 셋 다 `playtest.py`에서 수정했고, 수정 후 지연은 **6~20ms**로 측정됐다.

---

## 1. 실제로 어떻게 플레이했나

`tools/playtest.py`는 페이지 요소를 읽는 대신 **Playwright의 실제 마우스·키보드·터치 이벤트**를 iframe 안 게임에 보낸다.

- 데스크톱: 1440×960, 실제 `mouse.move/down/up`, `keyboard.press`, 게임 캔버스 좌표로 클릭.
- 모바일: 390×844, `device_scale_factor=3`, `has_touch`, `touchscreen.tap`, 실제 드래그.
- 게임별 플레이:
  - **Stack Pulse** — 블록 이동을 예측해 중앙에 떨어뜨리는 타이밍 클릭 12회 → 일부러 블록이 모서리에 있을 때 클릭해 게임오버 → 결과 화면 1탭 재시작 → 사운드 토글.
  - **Berry Perfect** — 3초 카운트다운을 실제로 기다린 뒤, 링이 찬 베드를 실제 좌표로 클릭(최대 10회) → 빈 곳 탭 → 일시정지/재개 → 60초 시계를 실제로 소진해 결과 화면 → 1탭 재시작.
  - **2048 Blitz** — 보드 위 실제 드래그 12회 → 방향키 6회 → 60초+ 시계 소진 → 1탭 재시작 → 빠른 연속 스와이프 2회.
  - **Neon Orbit** — 암석을 읽고 두 레인 중 안전한 쪽으로 실제 탭 전환, 25초 플레이 → 전환을 멈추고 충돌까지 대기 → 1탭 재시작.
  - **Core Breaker** — 실제 `Continue` 클릭 → 공 발사 클릭 → **공을 따라가며 남은 블록을 조준하는 실제 마우스 드래그**로 1→2→3스테이지 클리어 → `Next stage` 실제 클릭 → 클리어 화면 `Stage map` → 맵에서 1스테이지 실제 클릭 → 일시정지/재개.
- 포털: 실제 카드 클릭으로 5종 진입, 상세 시트(`i`), 사운드 토글, `/` 키 포커스, 1탭 재시작.

> 훅(`__SP`, `__BP` 등)은 **상태 관측**에만 사용했다. 게임오버·클리어는 실제 입력으로 만들었고, 예외는 Berry/Blitz의 60초 시계를 기다리는 시간뿐이다. Core Breaker의 `forceClear`는 스크린샷·정적 검사 보조에만 쓰고, 실제 클리어 검증(1→3)은 실제 조작으로 했다.

---

## 2. 실제 플레이 결과 (수정 후)

| 게임 | 실제 입력 결과 | 측정 |
|---|---|---|
| Stack Pulse | 점수 384 · **PERFECT 12/12** · 콤보 12 · 레벨 12 · 실제 미스로 게임오버 | 입력→DOM 6~9ms, 61fps |
| Berry Perfect | 점수 238~526 · PERFECT 2~4 · 콤보 2~4 · 일시정지/재개 정상 · 60초 소진 후 결과 | 입력→DOM 18~20ms |
| 2048 Blitz | 드래그 12회=이동 12·합체 7 · 방향키 6회 추가 이동 · Time's up 결과 · 재시작 1탭 | 125ms 애니메이션 중 연속 스와이프 2/2 반영 |
| Neon Orbit | 회피 13 · 점수 26 · 연속 13 · 실제 충돌(da≈0.0)로 종료 · 1탭 재시작 | 탭→레인 전환 즉시 |
| Core Breaker | 1→2→3스테이지 전부 클리어 · **전부 3별** · 점수 1,330/1,552/1,642 · 맵에서 재도전 · 일시정지/재개 | 1: 8.6~18.4초, 2: 12.7~18.2초, 3: 8.7~14.8초(실행 변동) |

- 5종 모두 **콘솔 오류 0 · 페이지 오류 0**.
- 포털 사운드 토글 1탭 → 게임 내부 `muted` + `*.mute` 키 동시 반영(Stack 실측).
- 포털 `BEST`가 플레이 중 실시간 갱신(Berry 수정 후 526 표시).

### 2-1. 스테이지 난이도 곡선 (실측)

| 스테이지 | 블록 수 | 공 속도(1120px 프레임) | 클리어 | 별 |
|---|---|---|---|---|
| 1 First Spark | 3 | 492 px/s | 8.6~18.4초 | ★★★ |
| 2 Two Lines | 4 | 526 px/s | 12.7~18.2초 | ★★★ |
| 3 Wide Bar | 5 | 561 px/s | 8.7~14.8초 | ★★★ |
| 13 Steel Cage | 8+강철 8 | 621 px/s | 45초 이내 클리어 | ★★★ |
| 17 Drift Wall | 16(흐르는 2줄) | 649 px/s | 45초 이내 클리어 | ★★★ |
| 24 The Core | 22+강철 8, 제한 80초 | 1,112 px/s(0.99화면/s) | 48초(31.6초 남김) | ★★★ |

→ 스테이지가 올라갈수록 **블록 수·공 속도·기믹**이 함께 오르고, 1~3스테이지는 10~20초 컷으로 진입 장벽을 낮췄다. 21스테이지(미로)는 조준 봇 기준 45초 안에 4블록이 남아, 사람 기준 난도가 높은 편 — 다음 튜닝 후보(Minor, 실패 아님).

---

## 3. 모바일 390×844 실제 터치 결과

| 항목 | 결과 |
|---|---|
| 로비·5게임 가로 넘침 | `scrollWidth = innerWidth = 390` (전부) |
| 게임 문서 세로 | 731px(플레이어 프레임과 일치), 하단 잘림 0 |
| 더블탭 확대 | 5종 모두 `visualViewport.scale = 1` |
| 터치 타깃 40px 미만 | **0** (Berry 38→40, 2048 38→40 수정) |
| Core Breaker 패들 드래그 | 실제 터치 드래그로 `paddle.x 208 → 248` 이동 |
| 콘솔 오류 | 0 |
| 플레이어 상단바 | `scrollWidth = 390` (STAGE 칩/부제 숨김 후) |

---

## 4. 수정 후 전체 게이트

| 게이트 | 명령 | 결과 |
|---|---|---|
| QC (로컬) | `python3 tools/qc_audit.py --tag final` | **63/63 PASS**, 문제 0 (`shots/qc-final.json`) |
| QC (라이브) | `python3 tools/qc_audit.py --url https://popply-arcade.vercel.app --tag live` | **63/63 PASS**, 문제 0 (`shots/qc-live4.json`) |
| 회귀 (로컬) | `python3 tools/verify.py` | **32/32** |
| 회귀 (라이브) | `python3 tools/verify.py --live ...` | **37/37** (`live_lobby_5_live`, `live_4_games_run`, `core_*` 포함) |
| 실제 플레이 | `python3 tools/playtest.py --tag final` (분할 실행) | **blocker 0 / major 0 / minor 0** (`shots/playtest-final-a/b/d.json`) |
| 실제 플레이 (라이브) | `python3 tools/playtest.py --url ... --tag live --games core-breaker` | **0 / 0 / 0** (`shots/playtest-live4.json`) |
| 스테이지 정적 | `python3 tools/playtest.py --static` | 24스테이지, 강철에 가려진 블록 0, 기믹 5종 존재 |

---

## 5. 스크린샷 육안 검수

| 화면 | 파일 | 판정 |
|---|---|---|
| 데스크톱 v3 로비 | `shots/v3-desktop-lobby.png` | 히어로(코어 브레이커 실제 장면) → 나의 아케이드 4지표 → 모드 → 5게임 그리드. 카드 5장이 한 줄에 들어가고 모드/난이도/BEST가 읽힌다 |
| 모바일 v3 로비 | `shots/v3-mobile-lobby.png` | 히어로 아트 → 제목 → CTA 순서, 390에서 가로 넘침 0. 태그라인 겹침 수정 확인 |
| 게임 5 플레이 | `shots/v3-game5-stage.png` | 상단 STAGE/HOW/미션/키캡/BEST, 하단 Up next. 공 궤적·블록·패들 식별 |
| 게임 5 클리어 | `shots/v3-game5-clear.png` | 3별·1,330점·3목숨·8초, Next/Replay/Map. 업적 토스트는 상단으로 이동해 패들을 가리지 않음 |
| 스테이지 맵 | `shots/v3-game5-map.png` | 24타일·잠금·별·현재 스테이지 강조 |
| 상세 시트 | `shots/v3-detail.png` | 게임 장면·모드/장르/시간/난이도·긴 설명·기록/별/클리어·키캡·Play |
| 모바일 게임 5 | `shots/v3-mobile-game5-stage.png`, `v3-mobile-game5-clear.png` | 상단바 잘림 0, 3별·버튼·토스트 정상 |

---

## 6. 남은 한계 / 다음 튜닝

| 항목 | 상태 | 다음 |
|---|---|---|
| 소리 실제 청취 | 코드·AudioContext 생성·톤 합성 경로만 검증 | 지호 님 폰에서 1회 청취 판정 필요 |
| 실기기(iPhone) | `AudioContext` 없으면 무음, 레이아웃은 390 헤드리스 동일 | Safari 1회 확인 |
| 21스테이지 난도 | 조준 봇 45초에 4블록 잔여 | 사람 기준 1~2판 플레이 후 블록/강철 배치 미세 조정 |
| 후반 스테이지 사람 손맛 | 24스테이지까지 구조·물리·클리어 가능성 검증 | 지호 님 "손맛 OK" 게이트 |
| 미니앱 저장 | 단일 파일에서 1→2 해금·별 유지, 포털 `restore`로 웹뷰 저장 소실 대비 | 실기기 픽클에서 1회 확인 |
| 광고 | 미탑재 유지(AdSense 미신청) | 승인 후 인터스티셜 "게임오버 1회"만 |

---

## 7. 재현

```bash
cd work/arcade-portal
python3 tools/playtest.py --tag final            # 5종 실제 입력 (분할: --games ...)
python3 tools/playtest.py --static               # 24스테이지 정적 검사
python3 tools/playtest.py --url https://popply-arcade.vercel.app --tag live --games core-breaker
python3 tools/qc_audit.py --url https://popply-arcade.vercel.app --tag live
python3 tools/verify.py --live https://popply-arcade.vercel.app
```
