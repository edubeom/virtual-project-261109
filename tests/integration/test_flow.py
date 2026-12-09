"""통합 테스트 3개 — docs/test_cases.md 의 I1~I3을 코드로 옮긴 것입니다.

실제 사용처럼 화면 주소와 API를 거쳐 처음부터 끝까지 확인합니다.
실행: 저장소 폴더에서  python -m pytest -v -s tests/integration

전체 테스트 200장으로 I2를 돌리려면, 가상 프로젝트의 이미지 ZIP을 풀고
DATASET_DIR=.../final_dataset_v1_1000 python -m pytest -v -s tests/integration
"""
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from app.main import app
from src.model import LABELS

ROOT = Path(__file__).resolve().parents[2]
client = TestClient(app)
FIXTURES = sorted((ROOT / "tests/fixtures/images").glob("*"))


def post_image(path):
    """그림 파일 하나를 화면과 같은 방식(multipart, 이름 image)으로 API에 보냅니다."""
    with open(path, "rb") as f:
        return client.post("/api/predict", files={"image": (Path(path).name, f, "application/octet-stream")})


# ---------------------------------------------------------------
# I1 화면 → API 흐름: 화면이 열리고, 정상 그림은 결과, 잘못된 파일은 400, 그 뒤에도 정상 동작
# ---------------------------------------------------------------
def test_I1_screen_to_api_flow():
    page = client.get("/")
    assert page.status_code == 200
    assert 'id="file"' in page.text and "/api/predict" in page.text   # 화면에 파일 선택과 API 주소가 있다
    assert client.get("/api/health").json()["status"] == "ok"

    r = post_image(FIXTURES[0])
    body = r.json()
    assert r.status_code == 200
    for key in ["status", "top_candidate", "label_ko", "scores", "model_version", "elapsed_ms"]:
        assert key in body                                              # 화면이 쓰는 칸이 모두 있다

    bad = client.post("/api/predict", files={"image": ("memo.txt", b"not an image", "text/plain")})
    assert bad.status_code == 400 and bad.json()["status"] == "invalid_input"

    again = post_image(FIXTURES[1])                                     # 잘못된 파일 뒤에도 서버가 멀쩡하다
    assert again.status_code == 200


# ---------------------------------------------------------------
# I2 학습 기록과 웹 결과 일치: Colab 최종 평가에서 저장한 점수와 웹 API 점수가 같아야 한다
# ---------------------------------------------------------------
def test_I2_web_matches_training_record():
    record = pd.read_csv(ROOT / "reference/test_predictions.csv", encoding="utf-8-sig")
    split = pd.read_csv(ROOT / "reference/test_split.csv", encoding="utf-8-sig")
    table = split.merge(record, on="source_id")                         # 파일 경로 ↔ 기록된 점수

    dataset = os.environ.get("DATASET_DIR")
    if dataset:                                                         # 전체 200장
        rows = [(Path(dataset) / p, r) for p, r in zip(table.relative_path, table.itertuples())]
    else:                                                               # 저장소에 넣어 둔 15장
        names = {p.name: p for p in FIXTURES}
        rows = [(names[Path(p).name], r) for p, r in zip(table.relative_path, table.itertuples())
                if Path(p).name in names]

    diffs, label_changed = [], 0
    for path, rec in rows:
        web = post_image(path).json()
        diffs.append(max(abs(web["scores"][k] - getattr(rec, k)) for k in LABELS))
        label_changed += web["top_candidate"] != rec.prediction
    diffs = np.array(diffs)
    n_diff = int((diffs > 1e-5).sum())
    print(f"\n[I2] {len(rows)}장 비교 · 점수가 다른 그림 {n_diff}장 · 후보가 바뀐 그림 {label_changed}장 · 최대 차이 {diffs.max():.4f}")
    assert n_diff == 0 and label_changed == 0


# ---------------------------------------------------------------
# I3 응답 시간과 안정성: 15장 × 20회 = 300회 요청, 오류 0건, p95 300ms 이하
# ---------------------------------------------------------------
def test_I3_latency():
    post_image(FIXTURES[0])                                             # 첫 요청(준비 시간)은 빼고 잼
    times, errors = [], 0
    for _ in range(20):
        for path in FIXTURES:
            t0 = time.perf_counter()
            r = post_image(path)
            times.append((time.perf_counter() - t0) * 1000)
            errors += r.status_code != 200
    p50, p95 = np.percentile(times, 50), np.percentile(times, 95)
    print(f"\n[I3] {len(times)}회 · 오류 {errors}건 · p50 {p50:.1f}ms · p95 {p95:.1f}ms")
    assert errors == 0 and p95 <= 300
