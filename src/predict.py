"""저장한 모델에 이미지 한 장을 넣습니다. 파일 오류와 모델이 낸 후보를 구분합니다."""
import argparse, json
from PIL import UnidentifiedImageError
from .model import load_bundle, predict

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model-dir',required=True,help='모델 명세와 가중치가 있는 폴더')
    parser.add_argument('--image',required=True,help='판단할 그림 파일 경로')
    args=parser.parse_args()
    kind,params=load_bundle(args.model_dir)
    try:
        result=predict(kind,params,args.image)
    except (OSError,UnidentifiedImageError,ValueError) as error:
        result=dict(status='invalid_input',reason=str(error))
    print(json.dumps(result,ensure_ascii=True))
    return int(result['status']=='invalid_input')

if __name__=='__main__':
    raise SystemExit(main())
