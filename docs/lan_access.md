# 내부망(같은 공유기)에서 접속하기

같은 공유기에 연결된 휴대폰이나 다른 PC에서 `http://(이 PC 주소):8000`으로 화면을 열 수 있게 합니다.
WSL 포트 연결과 방화벽은 **WslRemoteSetup**(edubeom/wsl-remote-setup)이 관리하므로, 직접 `netsh`나 방화벽 규칙을 만들지 않고 이 도구로 합니다.
같은 포트를 두 곳에서 관리하면 규칙이 서로 덮어써집니다.

```
휴대폰 ──▶ Windows (이 PC 주소):8000 ──[WslRemoteSetup 연결 통로]──▶ WSL :8000 ──▶ uvicorn (systemd 서비스)
```

## 1. 지금 열려 있는 포트 확인 (일반 PowerShell)

WslRemoteSetup은 PATH에 등록되지 않으므로 설치 위치(`C:\Program Files\WslRemoteSetup\`)를 붙여 실행합니다. 다른 곳에 두었다면 그 경로로 바꿉니다.

```powershell
& "C:\Program Files\WslRemoteSetup\WslRemoteSetup.exe" ports list
```

표에서 `외부 8000 → WSL 8000`이 있는지 봅니다. 8080이 있다면 그 줄이 WSL의 몇 번 포트로 연결되는지도 확인합니다.
도구 없이 보려면 `netsh interface portproxy show v4tov4`를 실행합니다.

| 확인 결과 | 할 일 |
| --- | --- |
| 외부 8000 → WSL 8000 이 이미 있음 | 2단계 건너뛰고 3단계 |
| 8000이 없음 | 2단계에서 추가 |
| 8000이 다른 WSL 포트로 연결되어 있음 | 그 서비스와 겹치지 않게 외부 8001 → WSL 8000 으로 추가하고 3단계의 포트는 8000 그대로 |

## 2. 포트 열기 (관리자 PowerShell)

```powershell
& "C:\Program Files\WslRemoteSetup\WslRemoteSetup.exe" forward add-service --service vproject:8000:8000
```

형식은 `이름:외부포트:WSL포트`입니다. 같은 내부망에서만 들어올 수 있는 방화벽 규칙도 함께 만들어지고,
재부팅 뒤에도 도구의 백그라운드 연결 관리가 유지합니다. 닫을 때는 `forward remove-service --name vproject`.

## 3. 웹 서버를 서비스로 등록 (WSL)

```bash
cd ~/virtual-project-261109
git pull
bash scripts/install_service.sh
```

이 스크립트가 하는 일:
- `0.0.0.0:8000`으로 서버를 엽니다. `127.0.0.1`로만 열면 WSL 밖에서는 들어올 수 없습니다.
- systemd 서비스(`virtual-project`)로 등록해 WSL이 켜질 때 자동 시작, 서버가 죽으면 3초 뒤 다시 시작합니다.
- 마지막에 `/api/health`로 동작을 확인합니다.

자주 쓰는 명령:

```bash
systemctl status virtual-project          # 상태
journalctl -u virtual-project -f          # 로그 보기
sudo systemctl restart virtual-project    # 코드를 바꾼 뒤 다시 시작
sudo systemctl disable --now virtual-project   # 끄고 자동 시작 해제
```

`systemd가 꺼져 있습니다`가 나오면 스크립트가 알려 주는 두 줄을 실행한 뒤 다시 실행합니다.

## 4. 다른 기기에서 접속

이 PC의 내부망 주소를 확인합니다(Windows PowerShell).

```powershell
ipconfig | findstr IPv4
```

휴대폰을 **같은 공유기 Wi-Fi**에 연결하고 브라우저에서 `http://(그 주소):8000`을 엽니다.

| 증상 | 확인할 것 |
| --- | --- |
| PC 브라우저 `http://localhost:8000`도 안 열림 | WSL에서 `systemctl status virtual-project` |
| PC에서는 되는데 휴대폰에서 안 열림 | `& "C:\Program Files\WslRemoteSetup\WslRemoteSetup.exe" status`, Windows 네트워크 프로필이 "개인"인지, 휴대폰이 같은 Wi-Fi인지(게스트 Wi-Fi는 막힘) |
| 재부팅 뒤 안 열림 | Windows에 로그인했는지 (WslRemoteSetup 기본은 로그인 후 접속), `WslRemoteSetup.exe status` |

## 주의

- 내부망 전용입니다. 공유기 포트포워딩으로 인터넷에 열지 않습니다. 이 서버에는 로그인이 없습니다.
- 응답 시간 테스트(I3)는 서버 안에서 잰 값입니다. 휴대폰에서 잰 시간은 따로 적습니다(테스트 가이드 5-4절).
