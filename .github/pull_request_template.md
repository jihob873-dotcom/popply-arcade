## 변경 요약

<!-- 무엇을 바꿨는지 2~4줄로. 왜 바꾸는지도 함께. -->

-

## 관련 이슈

<!-- 예: Closes #12 · Related #7 (없으면 "없음") -->

-

## 영향 범위

- [ ] 포털 (`site/index.html` — 로비·플레이어·카탈로그·i18n)
- [ ] 게임 (`site/games/<id>/index.html` — 어느 게임: )
- [ ] 광고 훅 · 점수 공유 (결과 화면 `adOpportunity` / `Share score` / `adInfo`·`shareInfo`)
- [ ] 문서 (`README.md` · `QC_CHECKLIST.md` · `CONTRIBUTING.md` · 기타)
- [ ] 도구 · 빌드 (`tools/` · `build_single.py` · `crazygames/`)
- [ ] 미니앱 단일 파일 재빌드 필요 (`python3 tools/build_single.py`)

## 테스트 결과

실제로 실행한 명령과 결과를 그대로 적어 주세요.

| 검사 | 명령 | 결과 |
|---|---|---|
| QC | `python3 tools/qc_audit.py --tag <tag>` | <!-- 예: 110/110 PASS, 0 problems --> |
| 광고·공유 | `python3 tools/share_ad_check.py --tag <tag>` | <!-- 예: 214/214 PASS, 0 failed --> |
| 스모크(선택) | `python3 tools/verify.py` | <!-- 예: 81/81 PASS --> |
| 플레이테스트(선택) | `python3 tools/playtest.py --games <id>` | <!-- 예: 0 blocker / 0 major / 0 minor --> |

- [ ] `qc_audit` 0 failed
- [ ] `share_ad_check` 0 failed (결과 화면을 건드렸다면 필수)
- [ ] 모바일 390px 확인 (결과 화면 버튼 1줄·겹침·가로 스크롤 0)
- [ ] 데스크톱 1280px 확인
- [ ] 콘솔 오류 0 · 외부 요청 0

## 스크린샷

<!-- 변경 전/후 스크린샷을 붙여 주세요. 경로만으로도 좋습니다: shots/… -->

| 변경 전 | 변경 후 |
|---|---|
|  |  |

## 참고 / 남은 일

<!-- 리뷰어가 알아야 할 위험·미확인 사항·후속 작업 -->

-
