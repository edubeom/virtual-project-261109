# virtual-project-261109 · 치이카와 캐릭터 판별 웹 서비스

[가상 프로젝트 진행](https://lecture.edubeom.com/2026-11-09/shared/virtual-project/) 11절 「나중에는 웹에서 올리고 결과를 확인해요」를 실제로 만든 저장소입니다.
가상 프로젝트에서 저장한 **작은 CNN 모델(split_700_100_200_v1)과 같은 predict 함수**를 그대로 웹 화면에 연결하고,
단위 테스트 5개와 통합 테스트 3개로 "노트북 결과 = 웹 결과"를 확인합니다.

![웹 화면](docs/images/web_03_result.png)

## 무엇이 들어 있나

| 위치 | 내용 |
| --- | --- |
| `model/` | 가상 프로젝트 08절의 모델 묶음 (가중치, 라벨, 전처리 명세, 예시 그림) |
| `src/model.py`, `src/predict.py` | 가상 프로젝트 09절의 전처리·추론 코드 (고치지 않고 그대로) |
| `app/service.py` | 업로드 점검과 판단. 화면과 API가 이 함수 하나만 부름 |
| `app/main.py` | FastAPI 서버: `GET /` 화면, `GET /api/health`, `POST /api/predict` |
| `app/static/index.html` | 빌드 없는 화면 한 장 (고르기 → 미리보기 → 결과 카드) |
| `reference/` | Colab 최종 평가 기록 (`test_predictions.csv`), 테스트 분할, 모델 선택 기록 |
| `tests/unit/` | 단위 테스트 5개 (U1~U5) |
| `tests/integration/` | 통합 테스트 3개 (I1~I3) |
| `tests/fixtures/images/` | 테스트 200장 중 15장 (캐릭터별 맞힌 4장 + 틀린 1장) |
| `docs/` | 테스트 계획서, 케이스 표, 결과 보고서, 화면 손 시험, 포트폴리오 요약 |
| `results/` | 실행 출력 원본 (고치기 전 1 failed, 고친 뒤 8 passed) |

## WSL에서 실행하기

WSL Ubuntu 터미널에서 순서대로 실행합니다.

```bash
cd ~
git clone https://github.com/edubeom/virtual-project-261109.git
cd virtual-project-261109

sudo apt update && sudo apt install -y python3-venv   # 처음 한 번 (가상환경 도구)
python3 -m venv .venv          # 이 프로젝트 전용 파이썬 환경
source .venv/bin/activate      # 터미널을 새로 열 때마다 한 번
pip install -r requirements.txt
```

`ensurepip is not available` 오류가 나면 가상환경 도구가 없는 것입니다. `rm -rf .venv`로 반쯤 만들어진 폴더를 지우고, 오류 문구에 나온 패키지(예: `sudo apt install -y python3.12-venv`)를 설치한 뒤 `python3 -m venv .venv`부터 다시 실행합니다.

### 서버 켜기

```bash
uvicorn app.main:app --reload --port 8000
```

Windows 브라우저에서 `http://localhost:8000`을 열고, `tests/fixtures/images/`의 그림을 올려 보세요.
WSL 폴더는 Windows 탐색기 주소창에 `\\wsl.localhost\Ubuntu\home\(사용자 이름)\virtual-project-261109`를 넣으면 열립니다.

### 테스트 실행

```bash
python -m pytest -v -s tests        # 8개 모두 통과해야 함
bash scripts/run_tests.sh           # 같은 실행 + results/ 에 출력 저장
```

### 같은 공유기의 다른 기기에서 접속

1. WSL: `bash scripts/install_service.sh` — 서버를 0.0.0.0:8000 서비스로 등록(자동 시작)
2. Windows 관리자 PowerShell: `scripts\windows\setup_lan_access.ps1` — 포트포워딩, 방화벽(내부망만), 로그인 때 자동 재설정

자세한 순서와 문제 해결은 [`docs/lan_access.md`](docs/lan_access.md).

## 결함 D-01 다시 보기

처음 만든 웹(v1)은 그림을 128×128로 **강제로 늘였습니다.** 학습은 비율을 유지하고 흰 여백을 넣었습니다.
후보 이름은 같았지만 점수가 최대 18.4%p 달랐고, 통합 테스트 I2가 이것을 잡았습니다.

```bash
USE_V1_BUG=1 python -m pytest -v -s tests/integration   # I2 실패 재현
USE_V1_BUG=1 uvicorn app.main:app --port 8001            # v1 화면 직접 보기
```

![결함 D-01](docs/images/defect_D01_stretch_vs_pad.png)

## 전체 200장으로 I2 돌리기

가상 프로젝트의 이미지 1,000장 ZIP을 풀고 폴더 위치를 알려 주면 테스트 200장 전체를 비교합니다.

```bash
DATASET_DIR=/path/to/final_dataset_v1_1000 python -m pytest -v -s tests/integration
```

## 범위와 한계

- 결과는 세 캐릭터 중 **가장 비슷한 후보(candidate_only)** 입니다. '셋 다 아님'과 '판단 보류'는 판단하지 않습니다 (가상 프로젝트 10절).
- 학습 그림은 합성 일러스트입니다. 실제 사진이나 다른 그림체에서의 성능은 확인하지 않았습니다.
- 응답 시간은 서버 안(TestClient)에서 잰 값입니다. 외부 주소를 거치면 더 걸립니다.
