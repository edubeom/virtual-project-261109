# 내부망(같은 공유기)에서 접속하기

같은 공유기에 연결된 휴대폰이나 다른 PC에서 `http://(이 PC 주소):8000`으로 화면을 열 수 있게 합니다.

![내부망 접속 경로](images/lan_access_path.png)

WSL은 Windows 안의 작은 가상 PC라서 주소가 따로 있습니다(NAT 모드, 기본값). 그래서 세 가지가 필요합니다.

| 어디 | 무엇 | 왜 |
| --- | --- | --- |
| WSL | 서버를 `0.0.0.0:8000`으로 열기 | `127.0.0.1`로만 열면 WSL 밖에서는 들어올 수 없음 |
| Windows | 포트포워딩: Windows `0.0.0.0:8000` → WSL 주소`:8000` | 휴대폰은 Windows 주소만 알기 때문 |
| Windows | 방화벽: 8000 들어오기 허용 | Windows 방화벽은 기본으로 막음 |

WSL 주소는 재부팅할 때마다 바뀔 수 있어, 로그인할 때 포트포워딩을 다시 맞추는 예약 작업도 함께 만듭니다.

## 1. WSL: 웹 서버를 서비스로 등록

```bash
cd ~/virtual-project-261109
git pull
bash scripts/install_service.sh
```

- `0.0.0.0:8000`으로 서버를 엽니다.
- systemd 서비스(`virtual-project`)로 등록해 WSL이 켜질 때 자동 시작, 서버가 죽으면 3초 뒤 다시 시작합니다.
- 마지막에 `/api/health`로 동작을 확인합니다.
- `systemd가 꺼져 있습니다`가 나오면 스크립트가 알려 주는 두 줄을 실행한 뒤 다시 실행합니다.

## 2. Windows: 포트포워딩·방화벽·자동 실행 (관리자 PowerShell)

시작 메뉴에서 PowerShell을 오른쪽 클릭 → **관리자로 실행**. 저장소 폴더로 이동한 뒤 실행합니다.

```powershell
cd \\wsl.localhost\Ubuntu-24.04\home\linux_admin\virtual-project-261109
powershell -ExecutionPolicy Bypass -File .\scripts\windows\setup_lan_access.ps1
```

배포판 이름(`Ubuntu-24.04`)과 사용자 이름(`linux_admin`)은 자기 환경에 맞게 바꿉니다. `wsl -l -v`로 배포판 이름을 확인할 수 있습니다.
`\\wsl.localhost` 경로에서 실행이 막히면 스크립트 파일을 Windows 폴더(예: 바탕 화면)에 복사해 실행해도 됩니다.

스크립트가 하는 일:

1. 지금 포트포워딩과 방화벽 규칙을 보여 줍니다.
2. 포트포워딩 `0.0.0.0:8000 → WSL 주소:8000`을 만듭니다. (mirrored 모드면 건너뜀)
3. 방화벽에 TCP 8000 허용 규칙을 만듭니다. **같은 서브넷(내부망)에서만, 개인·도메인 네트워크에서만** 허용합니다.
4. 로그인할 때마다 WSL을 켜 두고 포트포워딩을 다시 맞추는 예약 작업(`virtual-project-lan`)을 등록합니다.
5. `localhost`와 이 PC 내부망 주소로 `/api/health`를 호출해 확인하고, 휴대폰에서 열 주소를 알려 줍니다.

| 옵션 | 뜻 |
| --- | --- |
| `-Ports 8000,8080` | 여러 포트를 함께 엽니다 |
| `-Distro Ubuntu-24.04` | 기본 배포판이 아닌 곳에 연결합니다 |
| `-NoStartupTask` | 예약 작업을 만들지 않습니다 (재부팅 뒤 다시 실행 필요) |
| `-Remove` | 이 스크립트가 만든 포트포워딩·방화벽·예약 작업을 모두 지웁니다 |

## 3. 다른 기기에서 접속

휴대폰을 **같은 공유기 Wi-Fi**에 연결하고, 스크립트 마지막에 나온 `http://192.168.x.x:8000` 주소를 엽니다.

| 증상 | 확인할 것 |
| --- | --- |
| PC 브라우저 `http://localhost:8000`도 안 열림 | WSL에서 `systemctl status virtual-project` |
| PC에서는 되는데 휴대폰에서 안 열림 | 스크립트의 [주의] 문구(네트워크가 '공용'이면 '개인'으로), 휴대폰이 같은 Wi-Fi인지(게스트 Wi-Fi는 막힘) |
| 재부팅 뒤 안 열림 | Windows에 로그인했는지, `C:\ProgramData\virtual-project\refresh.log` 마지막 줄 |

자주 쓰는 명령:

```bash
systemctl status virtual-project               # WSL: 서버 상태
journalctl -u virtual-project -f               # WSL: 로그
sudo systemctl restart virtual-project         # WSL: 코드를 바꾼 뒤 다시 시작
```

```powershell
netsh interface portproxy show v4tov4          # Windows: 포트포워딩 목록
```

## 주의

- **내부망 전용**입니다. 공유기 포트포워딩으로 인터넷에 열지 않습니다. 이 서버에는 로그인 기능이 없습니다.
- WslRemoteSetup으로 같은 포트를 이미 관리하고 있다면 이 스크립트를 쓰지 않습니다. 두 곳에서 같은 규칙을 관리하면 서로 덮어씁니다.
- 휴대폰에서 잰 응답 시간은 서버 안에서 잰 I3 값과 다릅니다. 테스트 가이드 5-4절처럼 따로 적습니다.
