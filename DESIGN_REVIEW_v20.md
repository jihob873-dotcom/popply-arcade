# Popply 포털 웹 디자인 감사·개선 (v20 · 2026-12-30)

기준: `work/claude-migration/projects/mengto-web-design-skills-protocol.md` (MengTo/Skills `ui/no-ai-design-slop` · `ui/audit-ai-design-slop` · `web-design/image-to-code` · `animation-systems`)
대상: `site/index.html` (포털 셸만. 게임 파일 10종·플레이어 iframe·localStorage 키·postMessage 계약은 손대지 않음)
검증 뷰포트: 1280×800, 1440×900, 390×844, 360×740, 768×1024 (+ KO·기록이 있는 상태)

디자인 계약(5줄)
1. 화면·제품: Popply 포털 홈 — 라이트 페이퍼 셸 + 게임 아트·플레이어만 딥 다크.
2. 독자·상황: 처음 온 모바일(390) 또는 데스크톱(1280) 방문자. 1초 안에 게임 하나를 골라 바로 플레이해야 함.
3. 주 행동 1개: 히어로/카드의 "Play" → 즉시 플레이.
4. 한 줄 메시지: "Slamlane" + 한 줄 부제(3D 야간 질주, 12스테이지).
5. 비주얼 thesis: "종이 위 아케이드 카탈로그 — 큰 게임 표지, 얇은 규칙선, 단일 액센트(잉크+바이올렛)".

> 참고: 과제 브리프의 "다크 아케이드 포털" 전제와 실제 파일은 다릅니다. 실측 토큰은 `--paper #F4F3EE` 라이트 페이퍼이고, 프로토콜 §3-4도 "포털은 라이트, 다크는 게임 안에서만"이라고 못박습니다. 그래서 라이트 셸은 유지하고 게임 아트·플레이어의 딥 다크는 그대로 두었습니다.

## Verdict (개선 전)

첫 화면이 "제품 + 주 행동"이 아니라 장식층(방사광·eyebrow pill·점멸 점·그라디언트·그림자)과 중첩 카드로 덮여 있었고, 모바일에서는 주 버튼이 첫 화면 아래로 밀렸습니다. 페이지의 절반(계속하기·통계·업적·소개)은 같은 내용을 반복하는 카드·그라디언트 슬래브·색 경쟁으로 밀도만 높이고 위계는 낮췄습니다. 가장 먼저 뺄 것은 히어로의 eyebrow pill·방사광·배지 더미입니다.

## Checked scope
- 데스크톱 1280×800 첫 화면·전체(5,234px), 모바일 390×844 첫 화면·전체(6,708px), 상세 시트, KO/EN, 기록 0 상태와 기록이 쌓인 상태.
- 개선 전 캡처: `shots/design/before-*.png`, 개선 후: `shots/design/after-*.png`, `shots/design/data-ko-*.png`

## Findings (개선 전 → 처리)

| Priority | Class | Pattern | Evidence (개선 전) | Harm | Remove or fix (v20) |
|---|---|---|---|---|---|
| P1 | Slop pattern | Generic AI SaaS eyebrow | `.kicker` "● NEW · STAGE CHALLENGE" — tracked uppercase pill + 점멸 `pulse` 점이 "라이브" 흉내. h1·아트 태그라인과 같은 말 반복 | 첫 화면 위계를 장식이 먼저 가져감 | **삭제** (헤드라인·아트 태그라인이 그대로 말함) |
| P1 | Slop pattern | Decorative radial lights | `body::before` 방사광 3겹(바이올렛·코랄·민트) + `.hero-card::after` 방사광, `.hero-card::before` 유리 하이라이트, 카드 28px 라운드+그림자 | "어디서나 붙는" 템플릿 인상 | **전부 삭제** → 히어로는 종이 캔버스 위 열린 레이아웃, 왼쪽 타이포·오른쪽 딥 다크 아트 패널 |
| P1 | Quality defect | 주 행동이 첫 화면 밖(모바일) | 390px: 아트가 먼저(order 1)라 "Play Slamlane" 버튼이 y≈650 | 첫 방문자가 바로 시작 못 함 | 모바일에서 **카피 먼저 → 아트** 순서. CTA가 y≈374, 첫 화면 안. 아트는 바로 아래에 이어짐 |
| P1 | Quality defect | 스티키 헤더가 화면 21% 점유(모바일) | ≤700px에서 헤더 3줄(브랜드·검색·내비)이 sticky | 스크롤 내내 콘텐츠를 가림 | 모바일 헤더는 `position:static`(스크롤되면 사라짐). 데스크톱만 sticky |
| P1 | Quality defect | 상세 시트 상단이 잘림 | `.detail{display:grid;place-items:center}` + 패널 높이>뷰포트 → 아트와 닫기 버튼이 화면 위로 밀려 올라감 | 닫기 버튼·커버가 보이지 않음 | flex + `margin:auto 0`(짧으면 중앙, 길면 위에서 시작), 아트 16:9, 하단 버튼 한 줄(Play+Close) |
| P2 | Slop pattern | Accent 경쟁·그라디언트 남발 | 마크·진행바·배지·버튼 광택 스윕·상세 상단 띠·상세 Play 버튼·통계 바 4색(violet/mint/coral/sun)·`.mode::before` 방사광·`.achGlow` 애니메이션 | 액센트가 의미 없이 4개 이상 | **액센트 1색(바이올렛)+잉크**. 그라디언트 텍스트·광택 스윕·방사광·글로우·애니메이션 배경 모두 제거. NEW/HOT만 상태색 |
| P2 | Slop pattern | Card apocalypse·중첩 박스 | 히어로 흰 카드 + 통계 카드 4장(그림자) + 모드 다크 슬래브 2장(방사광·고스트 60s) + 업적 카드 8장 + 카탈로그 카드 10장, `.goal` 점선 박스 | 같은 정보 타입이 전부 "박스" | 통계·계속하기는 **얇은 규칙선 밴드**(카드 아님). 목표 문구는 점선 박스 대신 한 줄 텍스트. "고스트 60s" 삭제 |
| P2 | Slop pattern | 배지·라벨 남발 | 카드 하나에 NEW/HOT, 모드 배지(우상단), 장르+시간 칩 2개(아트 위), i 버튼, 아래 메타에 모드·장르·특징 태그 3개 = 7겹 | 아트가 라벨에 가림(특히 390px) | 아트 위: 배지(있을 때만)+i 버튼만. 메타: 제목·한 줄 설명·`모드 · 특징` 한 줄. 장르 중복 제거, `.modebadge`·`.thumb-foot` **삭제** |
| P2 | Slop pattern | 타이포 잡음 | 10px 대문자 자간 .14~.2em 라벨(`stat-top`, `mode-tag`, `badge`, `tag`, `detail-kicker`), 11.5~12.5px 본문 | 읽기 어렵고 시선이 분산 | 라벨 12.5px 보통 글자, 자간 0. 설명 13.5px(모바일 12.5px, 3줄까지), 제목 17px |
| P2 | Quality defect | 조작된 진행 표시 | `barBest`가 0일 때도 `Math.max(3,…)`로 3% 채워짐. 분모 없는 "Best records"에 진행 바 | 0인데 기록이 있는 것처럼 보임 | 분모 있는 별/클리어/업적 3개만 바 유지, Best records 바 **삭제**, JS 가드 |
| P2 | Slop pattern | 위치·성격 안 맞는 섹션 | "Pick your mode"가 카탈로그의 Core Breaker·2048 Blitz를 다크 슬래브로 다시 보여줌 | 같은 게임이 한 화면에 두 번, 시각 언어도 다름 | "**Continue playing**"(이어서 하기) 2열 밴드: 스테이지 맵(24칸 진행)과 타임어택 바로가기만, 라이트 표면·규칙선 |
| P2 | Quality defect | 업적 8장이 전부 같은 흐린 카드 + 🔒 이모지, 모바일 1열 8장 | `.ach-card{opacity:.62}` + 🔒 | 스캔이 느리고 페이지가 길어짐 | 아이콘은 각 배지 글리프(잠김=회색, 달성=금색 타일), 모바일 2열, 카드 배경은 달성만 따뜻한 톤 |
| P2 | Quality defect | 소개 섹션 좌측 공백 | 2열 그리드의 왼쪽 글은 200px, 오른쪽 게임별 설명 10개는 1,400px | 데스크톱에서 절반이 빈 종이 | 소개는 전폭, 게임별 설명은 2열 컬럼 레이아웃(모바일 1열). `border-left` 띠 제거, 제목 옆 장르 라벨 중복 제거 |
| P2 | Quality defect | 오래된 카피(제품 진실) | HTML 기본값 "Popply is **six** small browser games" | 실제 10종과 불일치 | **ten**으로 수정 |
| P3 | Quality defect | KO에서 영어 버튼 | 2048 CTA "Play now"에 `data-i18n` 없음 | 한국어 화면에 영어 | `data-i18n="play"` |
| P3 | Polish | 호버 과장·장식 모션 | hover scale 1.05 + 썸네일 위 광택 스윕 + hover 리프트 6px | 저해상 아트가 흔들림 | scale 1.02, 리프트 −4px, 스윕 삭제. 터치(@media hover:none)에서는 호버 리프트 없음 |

## Unknowns
- 실기기(iOS Safari·Android Chrome) 렌더는 이 컨테이너에서 확인하지 못함 — Chromium 헤드리스 390×844(dpr 2·3)만 실측.
- Pretendard·ui-rounded 폰트는 컨테이너에 없어 대체 폰트로 캡처됨(토큰은 유지).

## 가장 큰 개선 하나
히어로에서 장식층(eyebrow pill·방사광·그라디언트)을 걷어내고, 모바일에서 "제목 → 설명 → Play 버튼 → 게임 아트" 순으로 바꿔 **첫 화면 안에 주 행동을 넣은 것**.
