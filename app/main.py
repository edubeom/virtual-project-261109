"""웹 서버(FastAPI).

  GET  /             화면(app/static/index.html)
  GET  /api/health   서버와 모델 상태
  POST /api/predict  그림 한 장을 받아 판단 결과(JSON)를 돌려줌

실행:  uvicorn app.main:app --reload --port 8000
열기:  브라우저에서 http://localhost:8000
"""
from pathlib import Path

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse, JSONResponse

from app.service import MAX_BYTES, MODEL_VERSION, judge

STATIC = Path(__file__).resolve().parent / "static"

app = FastAPI(title="치이카와 캐릭터 판별 · 가상 프로젝트")


@app.get("/")
def index():
    """화면 파일을 그대로 보냅니다. 빌드 과정이 없는 HTML 한 장입니다."""
    return FileResponse(STATIC / "index.html")


@app.get("/api/health")
def health():
    """서버가 켜져 있고 어떤 모델을 쓰는지 알려 줍니다. 배포 뒤 가장 먼저 확인합니다."""
    return {"status": "ok", "model_version": MODEL_VERSION, "max_bytes": MAX_BYTES}


@app.post("/api/predict")
async def predict_api(image: UploadFile = File(...)):
    """그림 한 장을 받아 판단합니다. 잘못된 파일은 400과 이유를 돌려줍니다."""
    data = await image.read()
    result = judge(data)
    if result["status"] == "invalid_input":
        return JSONResponse(status_code=400, content=result)
    return result
