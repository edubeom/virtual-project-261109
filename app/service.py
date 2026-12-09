"""웹 서비스가 쓰는 판단 기능.

화면(index.html)과 API(main.py)는 입력과 결과를 주고받는 창구일 뿐이고,
실제 판단은 가상 프로젝트 09절에서 검증한 src/model.py의 predict 함수가 합니다.
노트북(Colab)과 웹의 결과가 같으려면 이 함수와 전처리 규칙을 그대로 써야 합니다.
"""
import io
import json
import os
import time
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from src.model import LABELS, load_bundle, predict

MODEL_DIR = Path(__file__).resolve().parent.parent / "model"   # 모델 폴더 위치
MAX_BYTES = 2 * 1024 * 1024                                     # 업로드 최대 크기: 2MB
ALLOWED_FORMATS = {"PNG", "JPEG"}                               # 받는 그림 형식

# 서버가 켜질 때 모델을 한 번만 읽어 둡니다. (요청마다 읽으면 느려집니다)
KIND, PARAMS = load_bundle(MODEL_DIR)
LABELS_KO = json.loads((MODEL_DIR / "labels_ko.json").read_text("utf8"))
MODEL_VERSION = json.loads((MODEL_DIR / "model_manifest.json").read_text("utf8"))["version"]

# 결함 D-01 재현용 스위치. 1이면 고치기 전(v1) 방식으로 그림을 처리합니다.
# v1은 그림을 128×128로 강제로 늘였습니다. 학습은 비율을 유지하고 흰 여백을 넣었습니다.
USE_V1_BUG = os.environ.get("USE_V1_BUG") == "1"


def check_upload(data: bytes):
    """올라온 파일을 점검합니다. 문제가 있으면 이유(문자열), 없으면 None을 돌려줍니다."""
    if len(data) == 0:
        return "빈 파일입니다"
    if len(data) > MAX_BYTES:
        return f"파일이 너무 큽니다 ({len(data):,}바이트, 최대 {MAX_BYTES:,}바이트)"
    try:
        with Image.open(io.BytesIO(data)) as image:
            fmt = image.format          # 파일 이름이 아니라 내용으로 형식을 확인합니다
            image.load()                # 끝까지 읽어 봐야 깨진 파일을 잡을 수 있습니다
    except (UnidentifiedImageError, OSError):
        return "그림 파일로 읽을 수 없습니다"
    if fmt not in ALLOWED_FORMATS:
        return f"PNG와 JPEG만 받습니다 (받은 형식: {fmt})"
    return None


def _v1_stretch_input(data: bytes):
    """[v1 · 결함 D-01] 비율을 무시하고 128×128로 늘린 그림을 만듭니다. 재현용으로만 남겨 둡니다."""
    with Image.open(io.BytesIO(data)) as image:
        stretched = image.convert("RGB").resize((128, 128), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    stretched.save(buf, format="PNG")
    buf.seek(0)
    return buf


def judge(data: bytes) -> dict:
    """그림 바이트를 받아 판단 결과를 돌려줍니다. 화면과 API가 이 함수 하나만 부릅니다."""
    started = time.perf_counter()
    problem = check_upload(data)
    if problem:
        return {"status": "invalid_input", "reason": problem}

    source = _v1_stretch_input(data) if USE_V1_BUG else io.BytesIO(data)
    result = predict(KIND, PARAMS, source)          # 가상 프로젝트 09절의 predict 그대로
    top = result["top_candidate"]
    return {
        "status": result["status"],                 # candidate_only: 세 캐릭터 중 가장 비슷한 후보
        "top_candidate": top,
        "label_ko": LABELS_KO[top],
        "scores": result["scores"],
        "labels": LABELS,
        "model_version": MODEL_VERSION,
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
    }
