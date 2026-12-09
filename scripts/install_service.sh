#!/usr/bin/env bash
# WSL 안에서 웹 서버를 systemd 서비스로 등록합니다.
#  - 0.0.0.0:8000 으로 열어 Windows와 내부망에서 접속할 수 있게 합니다.
#  - WSL이 켜질 때 자동으로 시작하고, 서버가 죽으면 다시 띄웁니다.
#
# 사용: 저장소 폴더에서  bash scripts/install_service.sh  [포트, 기본 8000]
# 확인: systemctl status virtual-project     로그: journalctl -u virtual-project -f
set -euo pipefail

PORT="${1:-8000}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"     # 저장소 폴더 (이 스크립트 기준)
USER_NAME="$(id -un)"
SERVICE=virtual-project

echo "== 1. systemd 확인"
if [ "$(ps -p 1 -o comm=)" != "systemd" ]; then
  echo "WSL에서 systemd가 꺼져 있습니다. 아래를 실행한 뒤 다시 시도하세요."
  echo "  printf '[boot]\nsystemd=true\n' | sudo tee -a /etc/wsl.conf"
  echo "  (Windows PowerShell에서) wsl --shutdown   → 다시 WSL 열기"
  exit 1
fi
echo "   systemd 사용 중"

echo "== 2. 파이썬 환경 확인"
if [ ! -x "$REPO/.venv/bin/uvicorn" ]; then
  echo "   .venv 가 없어 새로 만듭니다"
  python3 -m venv "$REPO/.venv"
  "$REPO/.venv/bin/pip" install -q -r "$REPO/requirements.txt"
fi
echo "   $REPO/.venv 준비됨"

echo "== 3. 서비스 파일 쓰기 (/etc/systemd/system/$SERVICE.service)"
sudo tee "/etc/systemd/system/$SERVICE.service" > /dev/null <<EOF
[Unit]
Description=virtual-project-261109 (치이카와 캐릭터 판별 웹)
After=network-online.target

[Service]
User=$USER_NAME
WorkingDirectory=$REPO
ExecStart=$REPO/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port $PORT
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

echo "== 4. 서비스 켜기"
sudo systemctl daemon-reload
sudo systemctl enable --now "$SERVICE"
sleep 2

echo "== 5. 동작 확인"
if curl -fsS "http://127.0.0.1:$PORT/api/health"; then
  echo
  echo "   WSL 안에서 정상 응답. 이어서 Windows 관리자 PowerShell에서"
  echo "   scripts\\windows\\setup_lan_access.ps1 을 실행하세요."
else
  echo "   응답이 없습니다. journalctl -u $SERVICE -n 50 으로 로그를 확인하세요."
  exit 1
fi
