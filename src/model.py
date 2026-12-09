"""한 장의 그림을 읽는 규칙과 두 후보의 계산. 학습과 호출이 같은 함수를 씁니다."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageOps

LABELS = ['chiikawa', 'hachiware', 'usagi']
PREP = dict(size=128, channels="RGB", padding="white, centered", interpolation="LANCZOS",
            rounding="nearest, ties to even", normalization="float32 / 255 once", version="1")
def prepare_image(file):
    """파일의 픽셀만 읽습니다. 작은 쪽은 비율대로 줄이거나 늘리고 빈 공간을 흰색으로 채웁니다."""
    with Image.open(file) as image:
        rgba = ImageOps.exif_transpose(image).convert('RGBA')
        base = Image.new('RGBA', rgba.size, 'white')
        rgb = Image.alpha_composite(base, rgba).convert('RGB')
        width, height = [max(1, round(n * 128 / max(rgb.size))) for n in rgb.size]
        canvas = Image.new('RGB', (128, 128), 'white')
        canvas.paste(rgb.resize((width, height), Image.Resampling.LANCZOS), ((128-width)//2, (128-height)//2))
        return np.asarray(canvas, dtype=np.float32) / 255

def features(x):
    """공통 그림을 4×4 구역으로 나눠 색 평균·표준편차와 밝기 경계 비율을 순서대로 펼칩니다."""
    tiles = x.reshape(-1,4,32,4,32,3)
    gray = x.mean(axis=-1)
    edges = (np.abs(np.diff(gray,axis=2,prepend=gray[:,:,:1])) > 0.08).reshape(-1,4,32,4,32)
    return np.concatenate([tiles.mean((2,4)).reshape(len(x),-1),
                           tiles.std((2,4)).reshape(len(x),-1),
                           edges.mean((2,4)).reshape(len(x),-1)],axis=1).astype('float32')

def patches(x):
    """블록 평균으로 16×16까지 축소 후 이웃 3×3 RGB 조각을 모읍니다."""
    small = x.reshape(-1,16,8,16,8,3).mean((2,4))
    windows = np.lib.stride_tricks.sliding_window_view(small,(3,3),axis=(1,2))
    return windows.reshape(len(x),14,14,27)

def forward(kind, p, inputs):
    if kind == 'linear':
        vector = (inputs-p['mean'])/p['scale']
        hidden = None
    else:
        hidden = np.maximum(inputs @ p['kernel'] + p['bias'],0)
        vector = hidden.reshape(len(inputs),7,2,7,2,8).mean((2,4)).reshape(len(inputs),-1)
    logits = vector @ p['weights'] + p['offset']
    exp = np.exp(logits - logits.max(axis=1, keepdims=True))
    return exp / exp.sum(axis=1,keepdims=True), vector, hidden

def adapter(kind,x):
    return features(x) if kind=='linear' else patches(x)

def load_bundle(folder):
    folder = Path(folder)
    info = json.loads((folder/'model_manifest.json').read_text('utf8'))
    assert info['model_type'] in ('linear','cnn') and info['labels']==LABELS
    assert json.loads((folder/'preprocessing.json').read_text('utf8'))==PREP
    with np.load(folder/info['file'],allow_pickle=False) as params:
        return info['model_type'], dict(params)

def predict(kind, params, image):
    x = prepare_image(image)[None]
    scores = forward(kind,params,adapter(kind,x))[0][0]
    return dict(status='candidate_only',top_candidate=LABELS[int(scores.argmax())],
                scores=dict(zip(LABELS,map(float,scores))),model_version="split_700_100_200_v1")
