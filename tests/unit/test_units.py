"""단위 테스트 5개 — docs/test_cases.md 의 U1~U5를 그대로 코드로 옮긴 것입니다.

실행: 저장소 폴더에서  python -m pytest -v tests/unit
"""
import io
import json
import shutil
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from app.service import MAX_BYTES, check_upload
from src.model import LABELS, load_bundle, predict, prepare_image

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "model"
IMAGES = sorted((ROOT / "tests/fixtures/images").glob("*"))


def png_bytes(image, fmt="PNG"):
    """PIL 그림을 파일 바이트로 바꿉니다. (테스트용 그림을 디스크에 저장하지 않으려고)"""
    buf = io.BytesIO()
    image.save(buf, format=fmt)
    return buf.getvalue()


# ---------------------------------------------------------------
# U1 전처리: 128×128 RGB, 0~1 실수, 비율 유지와 흰 여백, 투명 배경은 흰색
# ---------------------------------------------------------------
def test_U1_prepare_image_keeps_ratio_and_white_padding():
    wide = Image.new("RGB", (200, 100), (255, 0, 0))            # 가로가 2배인 빨간 그림
    x = prepare_image(io.BytesIO(png_bytes(wide)))
    assert x.shape == (128, 128, 3) and x.dtype == np.float32    # 크기와 형식
    assert 0.0 <= x.min() and x.max() <= 1.0                     # 255로 한 번 나눔
    assert np.allclose(x[0, 64], [1, 1, 1])                      # 맨 위 가운데 = 흰 여백 (늘이지 않음)
    assert np.allclose(x[64, 64], [1, 0, 0])                     # 한가운데 = 원래 빨강

    clear = Image.new("RGBA", (64, 64), (0, 0, 0, 0))           # 완전히 투명한 그림
    y = prepare_image(io.BytesIO(png_bytes(clear)))
    assert np.allclose(y, 1.0)                                   # 투명 부분은 검정이 아니라 흰색


# ---------------------------------------------------------------
# U2 모델 묶음: 라벨 순서와 전처리 명세가 코드와 다르면 불러오지 않는다
# ---------------------------------------------------------------
def test_U2_bundle_rejects_mismatched_labels(tmp_path):
    kind, params = load_bundle(MODEL_DIR)                        # 정상 묶음은 읽힘
    assert kind == "cnn" and params["weights"].shape[1] == len(LABELS)

    broken = tmp_path / "model"
    shutil.copytree(MODEL_DIR, broken)
    manifest = json.loads((broken / "model_manifest.json").read_text("utf8"))
    manifest["labels"] = ["hachiware", "chiikawa", "usagi"]     # 순서만 바꿈 → 이름이 뒤바뀌는 사고
    (broken / "model_manifest.json").write_text(json.dumps(manifest), "utf8")
    with pytest.raises(AssertionError):
        load_bundle(broken)


# ---------------------------------------------------------------
# U3 예측 결과 형식: 점수 3개가 0~1이고 합이 1, 최고점이 후보, 상태는 candidate_only
# ---------------------------------------------------------------
def test_U3_predict_output_format():
    kind, params = load_bundle(MODEL_DIR)
    for path in IMAGES:
        r = predict(kind, params, path)
        scores = np.array([r["scores"][k] for k in LABELS])
        assert ((scores >= 0) & (scores <= 1)).all()
        assert abs(scores.sum() - 1) < 1e-5
        assert r["top_candidate"] == LABELS[int(scores.argmax())]
        assert r["status"] == "candidate_only"


# ---------------------------------------------------------------
# U4 파일 이름과 무관: 같은 그림이면 이름이 달라도, 몇 번을 불러도 같은 점수
# ---------------------------------------------------------------
def test_U4_same_image_same_scores(tmp_path):
    kind, params = load_bundle(MODEL_DIR)
    original = IMAGES[0]                                         # chiikawa_0246.jpg
    renamed = tmp_path / "usagi_정답아님.jpg"                     # 이름에 다른 캐릭터를 적어 둠
    renamed.write_bytes(original.read_bytes())
    a = predict(kind, params, original)["scores"]
    b = predict(kind, params, renamed)["scores"]
    c = predict(kind, params, original)["scores"]
    for k in LABELS:
        assert a[k] == b[k] == c[k]


# ---------------------------------------------------------------
# U5 업로드 점검: 빈 파일, 그림 아님, 깨진 그림, 허용 안 된 형식, 너무 큰 파일을 이유와 함께 거절
# ---------------------------------------------------------------
def test_U5_check_upload_reasons():
    good = IMAGES[0].read_bytes()
    assert check_upload(good) is None                            # 정상 JPEG
    assert check_upload(IMAGES[1].read_bytes()) is None          # 정상 PNG

    assert "빈 파일" in check_upload(b"")
    assert "읽을 수 없" in check_upload("안녕하세요".encode())       # 글자 파일
    png = IMAGES[1].read_bytes()
    assert "읽을 수 없" in check_upload(png[: len(png) // 2])       # 절반에서 끊긴 PNG
    gif = png_bytes(Image.new("RGB", (32, 32), "white"), fmt="GIF")
    assert "PNG와 JPEG만" in check_upload(gif)
    assert "너무 큽니다" in check_upload(good + b"\0" * MAX_BYTES)  # 2MB 초과
