#!/usr/bin/env bash
# 테스트를 실행하고 출력 원본을 results/ 에 날짜와 함께 남깁니다.
# 사용: bash scripts/run_tests.sh
set -u
cd "$(dirname "$0")/.."
mkdir -p results
stamp=$(date +%Y%m%d-%H%M)
python -m pytest -v -s tests | tee "results/run_${stamp}.txt"
echo "저장: results/run_${stamp}.txt"
