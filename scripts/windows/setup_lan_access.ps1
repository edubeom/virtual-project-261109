<#
같은 공유기(내부망)의 다른 기기에서 WSL 웹 서버에 접속할 수 있게 합니다.

  휴대폰 → Windows (이 PC 주소):8000 → [포트포워딩] → WSL:8000 → uvicorn

하는 일
  1. 지금 상태 보여 주기 (포트포워딩, 방화벽 규칙)
  2. 포트포워딩: Windows 0.0.0.0:8000 → WSL 주소:8000   (mirrored 모드면 필요 없음)
  3. 방화벽: 8000 들어오기 허용 (같은 내부망에서만, 개인·도메인 네트워크만)
  4. 로그인할 때마다 WSL을 켜 두고 바뀐 WSL 주소로 포트포워딩을 다시 맞추는 예약 작업
  5. 동작 확인과 접속 주소 안내

사용 (관리자 PowerShell, 저장소 폴더에서)
  powershell -ExecutionPolicy Bypass -File .\scripts\windows\setup_lan_access.ps1
  powershell -ExecutionPolicy Bypass -File .\scripts\windows\setup_lan_access.ps1 -Ports 8000,8080
  powershell -ExecutionPolicy Bypass -File .\scripts\windows\setup_lan_access.ps1 -Remove     # 되돌리기

먼저 WSL에서  bash scripts/install_service.sh  로 웹 서버를 0.0.0.0:8000 서비스로 등록해 두어야 합니다.
#>
param(
    [int[]]$Ports = @(8000),        # 열 포트 (Windows와 WSL에서 같은 번호)
    [string]$Distro = "",           # WSL 배포판 이름. 비우면 기본 배포판
    [switch]$Remove,                # 이 스크립트가 만든 설정을 모두 지움
    [switch]$NoStartupTask          # 로그인 예약 작업을 만들지 않음
)

$ErrorActionPreference = "Continue"
$env:WSL_UTF8 = "1"                                  # wsl.exe 출력을 UTF-8로 (이름 읽기용)
$TaskName  = "virtual-project-lan"                   # 예약 작업 이름
$RuleName  = "virtual-project LAN TCP"               # 방화벽 규칙 이름 앞부분
$AppDir    = Join-Path $env:ProgramData "virtual-project"
$Refresh   = Join-Path $AppDir "refresh.ps1"         # 로그인 때 실행할 스크립트
$WslVmId   = "{40E0AC32-46A5-438A-A0B2-2B479E8F2E90}"  # WSL의 Hyper-V 방화벽 ID (mirrored 모드용)

function Say($text, $color = "Gray") { Write-Host $text -ForegroundColor $color }
function Title($text) { Write-Host ""; Write-Host "== $text" -ForegroundColor Cyan }

# ---------------------------------------------------------------- 0. 관리자 확인
$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Say "관리자 PowerShell에서 실행해 주세요. (시작 메뉴 → PowerShell 오른쪽 클릭 → 관리자로 실행)" Red
    exit 1
}

# ---------------------------------------------------------------- 1. 지금 상태
Title "1. 지금 상태"
Say "[포트포워딩]"
netsh interface portproxy show v4tov4
Say "[이 스크립트가 만든 방화벽 규칙]"
Get-NetFirewallRule -DisplayName "$RuleName*" -ErrorAction SilentlyContinue |
    Format-Table DisplayName, Enabled, Profile -AutoSize

# ---------------------------------------------------------------- 되돌리기
if ($Remove) {
    Title "설정 지우기"
    foreach ($p in $Ports) {
        netsh interface portproxy delete v4tov4 listenport=$p listenaddress=0.0.0.0 | Out-Null
        Get-NetFirewallRule -DisplayName "$RuleName $p" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
        if (Get-Command Get-NetFirewallHyperVRule -ErrorAction SilentlyContinue) {
            Get-NetFirewallHyperVRule -Name "virtual-project-lan-$p" -ErrorAction SilentlyContinue | Remove-NetFirewallHyperVRule
        }
        Say "   포트 $p 포워딩·방화벽 규칙 삭제"
    }
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
    Get-CimInstance Win32_Process -Filter "Name='wsl.exe'" |
        Where-Object { $_.CommandLine -like "*--exec sleep infinity*" } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
    if (Test-Path $AppDir) { Remove-Item $AppDir -Recurse -Force }
    Say "   예약 작업과 $AppDir 삭제. WSL 안의 서비스는 그대로 둡니다 (sudo systemctl disable --now virtual-project)." Green
    exit 0
}

# ---------------------------------------------------------------- 2. WSL 정보
Title "2. WSL 확인"
if (-not $Distro) {
    $lines = (wsl.exe -l -v) -replace "`0", ""
    foreach ($line in $lines) { if ($line -match '^\s*\*\s+(\S+)') { $Distro = $Matches[1] } }
}
if (-not $Distro) { Say "WSL 기본 배포판을 찾지 못했습니다. -Distro Ubuntu-24.04 처럼 이름을 넣어 주세요." Red; exit 1 }
Say "   배포판: $Distro"

$wslConfig = Join-Path $env:USERPROFILE ".wslconfig"
$mirrored = (Test-Path $wslConfig) -and ((Get-Content $wslConfig -Raw) -match '(?im)^\s*networkingMode\s*=\s*mirrored')
if ($mirrored) { Say "   네트워크 모드: mirrored (포트포워딩 없이 Windows 주소를 같이 씀)" }
else           { Say "   네트워크 모드: NAT (기본, WSL 주소가 따로 있어 포트포워딩이 필요함)" }

function Get-WslIp([string]$name) {
    $out = (wsl.exe -d $name -- hostname -I) -replace "`0", ""
    return ($out -split '\s+' | Where-Object { $_ -match '^\d+\.\d+\.\d+\.\d+$' } | Select-Object -First 1)
}
$wslIp = Get-WslIp $Distro          # 이 호출이 WSL도 깨웁니다
Say "   WSL 주소: $wslIp"

# ---------------------------------------------------------------- 3. 포트포워딩
Title "3. 포트포워딩"
if ($mirrored) {
    Say "   mirrored 모드라 건너뜁니다."
} elseif (-not $wslIp) {
    Say "   WSL 주소를 읽지 못했습니다. WSL을 한 번 열고 다시 실행해 주세요." Red; exit 1
} else {
    Set-Service iphlpsvc -StartupType Automatic       # 포트포워딩을 처리하는 Windows 서비스
    Start-Service iphlpsvc
    foreach ($p in $Ports) {
        netsh interface portproxy delete v4tov4 listenport=$p listenaddress=0.0.0.0 | Out-Null
        netsh interface portproxy add v4tov4 listenport=$p listenaddress=0.0.0.0 connectport=$p connectaddress=$wslIp | Out-Null
        Say "   0.0.0.0:$p → ${wslIp}:$p"
    }
}

# ---------------------------------------------------------------- 4. 방화벽
Title "4. 방화벽 (같은 내부망에서만 허용)"
foreach ($p in $Ports) {
    Get-NetFirewallRule -DisplayName "$RuleName $p" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
    New-NetFirewallRule -DisplayName "$RuleName $p" -Direction Inbound -Protocol TCP -LocalPort $p `
        -Action Allow -Profile Private,Domain -RemoteAddress LocalSubnet | Out-Null
    Say "   TCP $p 허용 (개인·도메인 네트워크, 같은 서브넷만)"
    if ($mirrored -and (Get-Command New-NetFirewallHyperVRule -ErrorAction SilentlyContinue)) {
        Get-NetFirewallHyperVRule -Name "virtual-project-lan-$p" -ErrorAction SilentlyContinue | Remove-NetFirewallHyperVRule
        try {
            New-NetFirewallHyperVRule -Name "virtual-project-lan-$p" -DisplayName "$RuleName $p (WSL)" -Direction Inbound `
                -VMCreatorId $WslVmId -Protocol TCP -LocalPorts $p | Out-Null
            Say "   WSL Hyper-V 방화벽 TCP $p 허용"
        } catch { Say "   Hyper-V 방화벽 규칙을 만들지 못했습니다(이 Windows에서 지원하지 않음). 무시해도 되는 경우가 많습니다." Yellow }
    }
}
Get-NetConnectionProfile | ForEach-Object {
    if ($_.NetworkCategory -eq "Public") {
        Say "   [주의] '$($_.Name)' 네트워크가 '공용'이라 위 규칙이 적용되지 않습니다. 집·강의장 공유기라면 개인으로 바꿉니다:" Yellow
        Say "          Set-NetConnectionProfile -InterfaceIndex $($_.InterfaceIndex) -NetworkCategory Private" Yellow
    }
}

# ---------------------------------------------------------------- 5. 로그인 예약 작업
Title "5. 로그인할 때 자동으로 다시 맞추기"
New-Item -ItemType Directory -Force -Path $AppDir | Out-Null
$portList = ($Ports -join ",")
$mirroredText = if ($mirrored) { '$true' } else { '$false' }
$refreshBody = @"
# virtual-project-261109: 로그인 때 실행. WSL을 켜 두고, NAT 모드면 바뀐 WSL 주소로 포트포워딩을 다시 맞춥니다.
`$env:WSL_UTF8 = "1"
`$Distro = "$Distro"; `$Ports = @($portList); `$Mirrored = $mirroredText
`$log = Join-Path "$AppDir" "refresh.log"
function Log(`$t) { Add-Content -Path `$log -Value ("{0:yyyy-MM-dd HH:mm:ss} {1}" -f (Get-Date), `$t) -Encoding UTF8 }

# WSL이 꺼지지 않게 아무것도 안 하는 프로세스를 하나 띄워 둡니다 (WSL 안 systemd가 웹 서버를 켬)
`$alive = Get-CimInstance Win32_Process -Filter "Name='wsl.exe'" | Where-Object { `$_.CommandLine -like "*--exec sleep infinity*" }
if (-not `$alive) {
    Start-Process wsl.exe -WindowStyle Hidden -ArgumentList "-d `$Distro --exec sleep infinity"
    Log "WSL 유지 프로세스 시작"
}
if (`$Mirrored) { Log "mirrored 모드: 포트포워딩 생략"; exit 0 }

`$ip = `$null
for (`$i = 0; `$i -lt 30 -and -not `$ip; `$i++) {
    `$out = (wsl.exe -d `$Distro -- hostname -I) -replace "``0", ""
    `$ip = (`$out -split '\s+' | Where-Object { `$_ -match '^\d+\.\d+\.\d+\.\d+$' } | Select-Object -First 1)
    if (-not `$ip) { Start-Sleep -Seconds 2 }
}
if (-not `$ip) { Log "WSL 주소를 읽지 못함"; exit 1 }
foreach (`$p in `$Ports) {
    netsh interface portproxy delete v4tov4 listenport=`$p listenaddress=0.0.0.0 | Out-Null
    netsh interface portproxy add v4tov4 listenport=`$p listenaddress=0.0.0.0 connectport=`$p connectaddress=`$ip | Out-Null
}
Log "포트포워딩 `$(`$Ports -join ',') → `$ip"
"@
# UTF-8(BOM 포함)으로 저장해야 Windows PowerShell 5.1이 한글을 바르게 읽습니다
[IO.File]::WriteAllText($Refresh, $refreshBody, (New-Object Text.UTF8Encoding($true)))

if ($NoStartupTask) {
    Say "   -NoStartupTask: 예약 작업을 만들지 않습니다. 재부팅 뒤에는 이 스크립트를 다시 실행하세요."
} else {
    $user = "$env:USERDOMAIN\$env:USERNAME"
    $action    = New-ScheduledTaskAction -Execute "powershell.exe" `
                   -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$Refresh`""
    $trigger   = New-ScheduledTaskTrigger -AtLogOn -User $user
    $taskUser  = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Highest
    $settings  = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
                   -ExecutionTimeLimit ([TimeSpan]::Zero)
    Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Principal $taskUser `
        -Settings $settings -Force | Out-Null
    Say "   예약 작업 '$TaskName' 등록 ($user 로그인 때 실행)"
}
& $Refresh                                           # 지금도 한 번 실행
Say "   기록: $(Join-Path $AppDir 'refresh.log')"

# ---------------------------------------------------------------- 6. 확인
Title "6. 동작 확인"
Start-Sleep -Seconds 2
$lanIps = Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway } | ForEach-Object { $_.IPv4Address.IPAddress }
foreach ($p in $Ports) {
    foreach ($target in @("localhost") + $lanIps) {
        $url = "http://${target}:$p/api/health"
        try {
            $r = Invoke-WebRequest $url -UseBasicParsing -TimeoutSec 5
            Say "   [성공] $url → $($r.Content)" Green
        } catch {
            Say "   [실패] $url → WSL에서 'systemctl status virtual-project' 확인" Yellow
        }
    }
}
Write-Host ""
Say "같은 공유기에 연결한 휴대폰 브라우저에서 아래 주소를 열어 보세요:" Cyan
foreach ($ip in $lanIps) { foreach ($p in $Ports) { Say "   http://${ip}:$p" Cyan } }
