# Popply → CrazyGames Basic Launch 패키지 (Core Breaker)

작성 2026-12-17 · 실제 계정 가입·업로드는 **하지 않았습니다**. 업로드 직전 상태의 패키지입니다.

## 1. 결론

**Core Breaker(코어 브레이커) 1종**을 CrazyGames Basic Launch 후보로 선정했습니다.

- 라이브 7종 중 **데스크톱 16:9 프레임(907×510)을 꽉 채우는 캔버스 게임**이면서, 1클릭으로 시작하고, 24스테이지 진행이 저장되는 조건을 가장 잘 갖춘 게임입니다.
- Basic Launch 4지표(평균 플레이타임·D1 리텐션·게임플레이 전환·CTR) 중 **전환(1클릭)·리텐션(스테이지 저장)·플레이타임(24스테이지+별 재도전)** 을 구조적으로 만족합니다.
- 이미 itch.io 제출 패키지(커버·스크린샷·영문 소개)와 실플레이 검증 기록이 있어 재사용할 수 있습니다.

## 2. 왜 이 게임인가 — 7종 실측 비교

측정: 라이브 `https://popply-arcade.vercel.app/games/<id>/`를 907×510에서 직접 로드해 캔버스/카드 크기와 최소 폰트를 잰 값(2026-12-17). 스크린샷 `test-shots/compare-907-<id>-home.png`.

| 게임 | 장르·루프 | 907×510 프레임 사용 | 최소 폰트 | 진행 저장 | 한 판 길이 | 영어 UI | 제출 준비도 | 판정 |
|---|---|---|---|---|---|---|---|---|
| **Core Breaker** | 24스테이지 브레이크아웃, 별 1~3, 스테이지 맵 | **캔버스 907×510 전체** | 9.5px | `cb.progress` (해금·별) | 5~60초×24 | 영어 전용 | itch 패키지·검증 재사용 | **선정** |
| Merge Meadow | 6스테이지 그리드 합체+엔드리스 | 보드 332×337 (**폭 37%**), 카드형 | 8.5px | `mm.progress` | 봇 6.4초·11.7초(1·2스테이지) | 영어(한국어 사전 내장) | 데스크톱 프레임 재설계 필요 | **차순위** |
| Beat Drop | 4레인 리듬 3트랙(100/125/145 BPM) | 캔버스 907×510 전체 | 9.5px | 트랙 해금·별 | 트랙당 곡 길이 | 영어(한국어 사전) | 하단에 `POPPLY ↗` 링크·KO 제거 필요, **사운드 실기기 미검증** | 보류 |
| Neon Orbit | 무한 회피, 최고점 | 캔버스 907×510 전체 | 9.5px | 최고점만 | 무한(충돌까지) | 영어 | 가벼움 | 리텐션 약함 |
| Stack Pulse | 무한 스택, 콤보 | 캔버스 907×510 전체 | 10px | 최고점만 | 무한(미스까지) | 영어 | 가벼움 | 리텐션 약함 |
| Berry Perfect | 타이밍 수확 | 캔버스 560×510(중앙) | 10px | 최고점만 | 60초+업그레이드 가산 | 영어 | 가벼움 | 플레이타임 상한 |
| 2048 Blitz | 60초 머지 퍼즐 | DOM 카드 390px(중앙) | 8px | 최고점만 | 60초+합체 가산 | 영어 | 가벼움 | 플레이타임 상한 |

### 판단 근거

1. **프레임 적합성** — CrazyGames 데스크톱의 실제 iframe은 907×510·1216×684·1077×606 등 16:9입니다. Core Breaker는 캔버스가 프레임을 그대로 채웁니다. Merge Meadow는 같은 조건에서 보드가 332px(37%)로 줄어 작은 카드처럼 보이고, 8.5px 라벨은 판독성 심사에서 불리합니다.
2. **전환** — 홈에서 `Start · Stage 1` 한 번이면 플레이 상태, 다음 입력이 곧 발사입니다(추가 메뉴·튜토리얼 없음). CrazyGames Full Launch 기준 "1클릭 이내"를 이미 만족하는 구조입니다.
3. **리텐션** — 스테이지 해금과 별이 `localStorage`에 남습니다. 실측: 1스테이지 클리어 → 새로고침 → `unlocked: 2`, `stars: {1: 3}`. D1 리텐션을 노릴 수 있는 핵심 축입니다.
4. **플레이타임** — 24개 스테이지를 직접 배치했고, 별 3개 조건(목숨 손실 0)이 재도전을 만듭니다. QC 실측 1~3스테이지 8.6~18.4초, 24스테이지 48초(80초 제한). 한 세션에 여러 스테이지가 이어집니다.
5. **제작 리스크** — 이미 itch.io용 ZIP·커버·영문 소개·실플레이 검증(`shots/itch-zip-play.png`)이 있어 새로 만드는 것이 적습니다. 반면 Beat Drop은 리듬 판정·사운드가 지호 님 실기기에서 아직 확인되지 않았고, Merge Meadow는 데스크톱 레이아웃을 다시 짜야 합니다.

### 확인된 약점 (숨기지 않음)

- 원본 Core Breaker 홈은 **907×510에서 위로 53px 잘리고 아래로 51px 넘쳤습니다**(측정 `minTop=-53, bottom=561`). 이번 빌드에서 짧은 높이 레이아웃을 넣어 `32~476`으로 고쳤습니다. 라이브 포털에는 아직 반영하지 않았습니다.
- 21스테이지는 사람 기준 난도가 높다는 QC 메모가 있습니다(Minor, 실패 아님). Basic Launch 지표에는 영향이 적지만, 리텐션을 보려면 1~10스테이지 이탈률을 봐야 합니다.
- CTR은 커버가 결정합니다. 이번 커버 3종은 코드로 그린 첫 시안이며, 지호 님 검수를 거치지 않았습니다.

## 3. 폴더 구성

```
crazygames/
├─ README.md                              ← 이 문서
├─ submission/
│  └─ CORE_BREAKER_CRAZYGAMES_SUBMISSION.md  ← 제출 화면 필드값·요구사항 대조표
├─ build/
│  ├─ index.html                          ← 독립 실행 빌드 (71.7KB, 외부 요청 0)
│  └─ core-breaker-crazygames.zip         ← 업로드용 ZIP (20.5KB, index.html 1개)
├─ covers/
│  ├─ cover-1920x1080.png
│  ├─ cover-800x1200.png
│  └─ cover-800x800.png
├─ videos/
│  ├─ core-breaker-preview-1920x1080.mp4  ← 미리보기 영상 가로 (18.55초·무음·4.2MB)
│  ├─ core-breaker-preview-1080x1620.mp4  ← 미리보기 영상 세로 (18.53초·무음·2.4MB)
│  ├─ keyframes/                          ← 시작·중간·끝 확인용 정지 프레임
│  └─ README.md                           ← 영상 구성·재현 방법
├─ tools/
│  ├─ build_crazygames.py                 ← 원본 → 독립 빌드 변환(재현 가능)
│  ├─ verify_crazygames.py                ← 12개 크기·실플레이·영어·외부요청 검증
│  ├─ make_covers.py                      ← 커버 3종 생성
│  ├─ mm_probe.py / compare_sizes.py / measure_home.py / measure_play.py / cb_probe.py / clear_timing.py
│  └─ (측정·비교용 보조 스크립트)
└─ test-shots/
   ├─ verify_crazygames.json              ← 최종 검증 결과 (problems: [])
   ├─ cg-build-{크기}-home/play/clear.png
   └─ compare-907-<게임>-home.png         ← 7종 비교 스크린샷
```

## 4. 재현

```bash
cd work/arcade-portal
python3 crazygames/tools/build_crazygames.py          # 빌드 + ZIP
python3 crazygames/tools/make_covers.py               # 커버 3종
LD_LIBRARY_PATH=$PWD/tools/libs FONTCONFIG_FILE=$PWD/tools/fonts.conf \
  python3 crazygames/tools/verify_crazygames.py       # 12개 크기 검증
```

## 5. 남은 일 (지호 님 승인·계정 필요)

1. **CrazyGames 개발자 계정 생성** — `developer.crazygames.com`에서 계정을 만들고 게임을 제출해야 합니다(외부 계정 생성은 승인 항목).
2. **미리보기 영상 2종** — **제작 완료(2026-12-17)**: `videos/core-breaker-preview-1920x1080.mp4`(18.55초·무음) · `videos/core-breaker-preview-1080x1620.mp4`(18.53초·무음). 사본은 `downloads/`에도 있습니다. 상세는 `submission/CORE_BREAKER_CRAZYGAMES_SUBMISSION.md` §7.
3. **커버 시안 검수** — 표지 1장부터 확인하는 기존 규칙대로, 3종 중 가로 커버부터 지호 님 확인.
4. (선택) 포털 원본에도 짧은 높이 레이아웃 수정 반영 후 Vercel 재배포.
