# 화면 손 시험 · 2026-12-09

브라우저에서 사람이 직접 확인한 결과입니다. 캡처는 `docs/images/`에 있습니다.

| ID | 할 일 | 기대 결과 | 결과 | 캡처 |
| --- | --- | --- | --- | --- |
| M1 | `http://localhost:8000` 열기 | 제목, 파일 선택, 판별하기(비활성) | 통과 | `web_01_start.png` |
| M2 | `hachiware_0245.jpg` 고르기 | 미리보기, 판별하기 켜짐 | 통과 | `web_02_selected.png` |
| M3 | 판별하기 | 하치와레 92.0% · 치이카와 7.4% · 우사기 0.7% | 통과 | `web_03_result.png` |
| M4 | `usagi_0270.png` 판별 | 학습 기록과 같은 후보 치이카와(65.4%) | 통과 (모델이 틀리는 그림을 화면이 그대로 보여 줌) | `web_04_wrong_candidate.png` |
| M5 | `memo.txt` 판별 | 미리보기 없음, "그림 파일로 읽을 수 없습니다" | 통과 | `web_05_invalid.png` |
| M6 | `samples/test_wide_3x1_hachiware.jpg` 판별 | 오류 없이 결과 | 통과 · 치이카와 62.0% (모델이 틀림) | `web_07_wide.png` |
| M7 | `samples/test_tall_transparent_usagi.png` 판별 | 투명 부분 흰색 처리 | 통과 · 우사기 64.3% | `web_08_tall.png` |
| M8 | `samples/test_apple_not_character.png` 판별 | 결과와 안내 문구 | 통과 · 우사기 100.0% | `web_09_apple.png` |

M4는 **서비스 결함이 아니라 모델의 한계**입니다. 가상 프로젝트 07절 독립 테스트에서도 이 그림은 치이카와로 예측됐습니다(우사기 66장 중 10장을 치이카와로 예측).

M6과 M8도 서비스는 만든 대로 동작했습니다. M6은 캐릭터가 작고 배경이 넓어 학습 그림과 조건이 다르고, M8은 대상이 아닌 그림에도 셋 중 하나를 고르는 모델 구조 때문입니다. 두 건은 결과 보고서의 "남은 위험"에 적었습니다. 세 그림의 목적, 서비스 기대와 모델 기대, 판정은 [`scenario_cards.md`](scenario_cards.md)에 시나리오 카드로 정리했습니다.

![M3 결과](images/web_03_result.png)

![M5 오류](images/web_05_invalid.png)
