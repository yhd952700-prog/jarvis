#requires -Version 5.1
<#
.SYNOPSIS
    Jarvis Windows 安装生命周期 E2E（P0 线4）：在真 Windows 上对已编译的
    Jarvis-Setup-*.exe 做全新安装 → 快捷方式实启 → 覆盖升级 → 异常恢复 →
    卸载 → 重装 的完整生命周期验证。

.DESCRIPTION
    与既有两条冒烟的分工：
    * packaging/smoke_payload.py（13 步）测 dist/payload，未经安装器；
    * scripts/acceptance/install_smoke_e2e.ps1（S-01~S-14）测全新装/直启/卸载；
    * 本脚本补生命周期：升级保留用户数据、卸载重装、端口占用、旧服务残留、
      DB 迁移失败回滚、缓存旧 HTML、装后版本/Commit、经快捷方式目标实启、
      卸载残留逐项核。Windows CI（windows-installer.yml）在真编译后跑本脚本。

    安全护栏（不清用户数据）：
    * 默认装到隔离目录（$env:RUNNER_TEMP 或 %TEMP% 下 jarvis-lifecycle\）；
    * InstallDir/DataDir 指向真实 D:\Jarvis / D:\JarvisData 时直接拒绝（退出 2），
      除非显式 -AllowRealDirs（Hughes 真机验收专用）；
    * 开始菜单组固定 JarvisLifecycle，不碰真实 Jarvis 组；
    * 静默卸载默认保留数据目录（与产品口径一致），脚本只核保留、不删数据；
      -CleanupData 才会删隔离数据目录，且只删本脚本的隔离根之下。

    阶段 L01~L13，每阶段 PASS/FAIL/SKIP + 证据，JSON 报告落 -ReportPath。
    退出码：0=无 FAIL；1=有 FAIL；2=前置条件不成立（参数/护栏/包缺失）。

.PARAMETER InstallerPath
    Jarvis-Setup-*.exe 路径（必填）。
.PARAMETER UpgradeInstallerPath
    覆盖升级用的第二个安装包；留空则用同一个包覆盖重装（同版本升级路径）。
.PARAMETER ExpectedVersion
    期望版本（如 2.0.0）；留空则从安装树 src\version.py 读并只核各处一致。
.PARAMETER ExpectedCommit
    期望构建 Commit（CI 传 github.sha）。给出时硬验：about --json /
    build-info.json / install-manifest.json 任一来源的 commit 必须与之相等
    （全长或前缀互为前缀）；三处皆无 commit 即 FAIL 并点名——安装树无 .git，
    没有构建 stamp 就无法证明装的是哪一版。
.PARAMETER InstallDir / DataDir / BackupDir
    隔离安装/数据/备份目录。静默装显式传 /DIR= /DATA= /BACKUPS=：
    数据在 C 盘而机器有 D 盘时，不传 /BACKUPS= 会被安装器按「备份不占
    系统盘」拒绝（PrepareToInstall），这是 CI 上的真实陷阱。
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$InstallerPath,
    [string]$UpgradeInstallerPath = '',
    [string]$ExpectedVersion = '',
    [string]$ExpectedUpgradeVersion = '',
    [string]$ExpectedCommit = '',
    [string]$InstallDir = '',
    [string]$DataDir = '',
    [string]$BackupDir = '',
    [string]$StartMenuGroup = 'JarvisLifecycle',
    [string]$ReportPath = '',
    [switch]$AllowRealDirs,
    [switch]$KeepInstalled,
    [switch]$CleanupData,
    [int]$InstallTimeoutSec = 600,
    [int]$UninstallTimeoutSec = 300,
    # 必须 > 桌面壳健康等待 DEFAULT_TIMEOUT（src/desktop/service.py，300s）
    # 并留余量：壳还在等网关就绪时生命周期先判死会误报 health 未就绪
    # （Run 50841878226 L07/L09/L12，240s < 300s）。360 = 300 + 60 余量
    # （快捷方式拉起/托盘初始化/health 轮询）。
    [int]$StartupTimeoutSec = 360
)

$ErrorActionPreference = 'Stop'
# 下限抬升：调用方传小了也自动抬到 360，不靠调用方自觉对齐桌面壳超时。
if ($StartupTimeoutSec -lt 360) {
    Write-Host "StartupTimeoutSec=$StartupTimeoutSec 小于桌面壳健康超时+余量，抬升为 360"
    $StartupTimeoutSec = 360
}
$script:Results = New-Object System.Collections.ArrayList
$script:AppIdGuid = '8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90'
$script:UninstallKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{$script:AppIdGuid}_is1"
$script:Principal = 'lifecycle-smoke'
# 仅隔离测试账号口令，运行时生成，不落报告。
$script:Secret = [guid]::NewGuid().ToString('N').Substring(0, 20)
$script:SentinelName = 'lifecycle-sentinel.txt'
$script:SentinelText = 'jarvis-lifecycle-sentinel-' + [guid]::NewGuid().ToString('N')

function Add-Result {
    param([string]$Id, [string]$Status, [string]$Note)
    [void]$script:Results.Add([ordered]@{ id = $Id; status = $Status; note = $Note })
    Write-Host ("[{0}] {1} {2}" -f $Status, $Id, $Note)
}

function Normalize-Dir([string]$Path) {
    if (-not $Path) { return '' }
    return ([System.IO.Path]::GetFullPath($Path)).TrimEnd('\')
}

# ---- 隔离目录与护栏 -------------------------------------------------------
$isoBase = $env:RUNNER_TEMP
if (-not $isoBase) { $isoBase = $env:TEMP }
$isoRoot = Join-Path $isoBase 'jarvis-lifecycle'
if (-not $InstallDir) { $InstallDir = Join-Path $isoRoot 'Jarvis' }
if (-not $DataDir) { $DataDir = Join-Path $isoRoot 'JarvisData' }
if (-not $BackupDir) { $BackupDir = Join-Path $isoRoot 'JarvisBackups' }
$InstallDir = Normalize-Dir $InstallDir
$DataDir = Normalize-Dir $DataDir
$BackupDir = Normalize-Dir $BackupDir
if (-not $ReportPath) { $ReportPath = Join-Path $isoRoot 'lifecycle-report.json' }

foreach ($pair in @(@('InstallDir', $InstallDir, 'D:\Jarvis'), @('DataDir', $DataDir, 'D:\JarvisData'))) {
    if (-not $AllowRealDirs -and $pair[1] -ieq $pair[2]) {
        Write-Host "拒绝：$($pair[0]) 指向真实目录 $($pair[2])，生命周期测试不清用户数据。真机验收请显式 -AllowRealDirs。"
        exit 2
    }
}
if (-not (Test-Path -LiteralPath $InstallerPath)) {
    Write-Host "拒绝：安装包不存在 $InstallerPath"; exit 2
}
$InstallerPath = (Resolve-Path -LiteralPath $InstallerPath).Path
if (-not $UpgradeInstallerPath) { $UpgradeInstallerPath = $InstallerPath }
if (-not (Test-Path -LiteralPath $UpgradeInstallerPath)) {
    Write-Host "拒绝：升级包不存在 $UpgradeInstallerPath"; exit 2
}
$UpgradeInstallerPath = (Resolve-Path -LiteralPath $UpgradeInstallerPath).Path
New-Item -ItemType Directory -Path $isoRoot -Force | Out-Null

# ---- 基础工具 -------------------------------------------------------------
function Invoke-WithTimeout {
    param([string]$File, [string[]]$Arguments, [int]$TimeoutSec, [string]$WorkingDir = '')
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $File
    $psi.Arguments = ($Arguments | ForEach-Object {
        if ($_ -match '[\s"]') { '"' + ($_ -replace '"', '\"') + '"' } else { $_ }
    }) -join ' '
    $psi.UseShellExecute = $false
    if ($WorkingDir) { $psi.WorkingDirectory = $WorkingDir }
    $proc = [System.Diagnostics.Process]::Start($psi)
    if (-not $proc.WaitForExit($TimeoutSec * 1000)) {
        try { & taskkill.exe /T /F /PID $proc.Id | Out-Null } catch { }
        return [ordered]@{ exit = -1; timedOut = $true; pid = $proc.Id }
    }
    return [ordered]@{ exit = $proc.ExitCode; timedOut = $false; pid = $proc.Id }
}

function Invoke-Installer([string]$Exe) {
    # /MERGETASKS 只勾桌面快捷方式，关掉装后自动启动（启动由 L04 经快捷方式验）。
    $args = @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART',
              "/DIR=$InstallDir", "/DATA=$DataDir", "/BACKUPS=$BackupDir",
              "/GROUP=$StartMenuGroup", '/MERGETASKS=desktopicon,!launchnow')
    return Invoke-WithTimeout -File $Exe -Arguments $args -TimeoutSec $InstallTimeoutSec
}

function Get-FreePort {
    $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, 0)
    $listener.Start()
    $port = $listener.LocalEndpoint.Port
    $listener.Stop()
    return $port
}

function Invoke-Http {
    param([string]$Url, [string]$Method = 'GET', $Body = $null, [string]$Token = '',
          [hashtable]$Headers = @{}, [int]$TimeoutSec = 10)
    $params = @{ Uri = $Url; Method = $Method; TimeoutSec = $TimeoutSec
                 UseBasicParsing = $true; ErrorAction = 'Stop' }
    $allHeaders = @{}
    foreach ($k in $Headers.Keys) { $allHeaders[$k] = $Headers[$k] }
    if ($Token) { $allHeaders['Authorization'] = "Bearer $Token" }
    if ($allHeaders.Count -gt 0) { $params.Headers = $allHeaders }
    if ($null -ne $Body) {
        $params.Body = ($Body | ConvertTo-Json -Compress)
        $params.ContentType = 'application/json'
    }
    try {
        $resp = Invoke-WebRequest @params
        return [ordered]@{ status = [int]$resp.StatusCode; content = [string]$resp.Content
                           headers = $resp.Headers }
    } catch {
        $status = 0; $content = ''; $respHeaders = @{}
        if ($_.Exception.Response) {
            $status = [int]$_.Exception.Response.StatusCode
            try { $respHeaders = $_.Exception.Response.Headers } catch { }
        }
        return [ordered]@{ status = $status; content = $content; headers = $respHeaders }
    }
}

function Dump-BootLogs([string]$Tag) {
    # health 未就绪时把桌面/网关日志尾部打进 CI 日志（pythonw 无控制台，
    # 不打日志无从定位快捷方式实启失败）。
    $roots = @($DataDir, (Join-Path $env:LOCALAPPDATA 'Jarvis\data'), $InstallDir)
    foreach ($root in $roots) {
        if (-not $root) { continue }
        $logDir = Join-Path $root 'logs'
        if (-not (Test-Path -LiteralPath $logDir)) { continue }
        foreach ($f in Get-ChildItem -LiteralPath $logDir -Filter '*.log' -File -ErrorAction SilentlyContinue) {
            Write-Host "--- [$Tag] $($f.FullName) tail ---"
            # Tail 800：watchdog 全线程栈约 232 行/次，旧 120 行把忙线程段
            # 截掉（run 50909924529 只剩 identity lane 空闲栈）；800 行覆盖
            # 线程栈 + request.arrived/slow 计时行，失败时一次取全。
            try { Get-Content -LiteralPath $f.FullName -Tail 800 -Encoding UTF8 | ForEach-Object { Write-Host $_ } } catch { }
        }
    }
    $procs = Get-Process python,pythonw -ErrorAction SilentlyContinue
    Write-Host "--- [$Tag] python processes: $(@($procs).Count) ---"
    foreach ($pr in @($procs)) {
        $cmd = ''
        try {
            $cmd = (Get-CimInstance Win32_Process -Filter "ProcessId=$($pr.Id)").CommandLine
        } catch { }
        Write-Host "  pid=$($pr.Id) path=$($pr.Path) cpu=$($pr.CPU) cmd=$cmd"
    }
    Write-Host "--- [$Tag] listening ports (python pids) ---"
    try {
        $pids = @($procs | ForEach-Object { [string]$_.Id })
        netstat -ano | Select-String 'LISTENING' | ForEach-Object {
            $line = $_.Line.Trim()
            foreach ($pp in $pids) { if ($line -match "\s$pp$") { Write-Host "  $line" } }
        }
    } catch { }
    $inst = Join-Path $DataDir 'run\instance.json'
    if (Test-Path -LiteralPath $inst) {
        Write-Host "--- [$Tag] instance.json ---"
        try { Get-Content -LiteralPath $inst -Raw -Encoding UTF8 | Write-Host } catch { }
    }
}

function Wait-Health([string]$Base, [int]$TimeoutSec) {
    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    while ((Get-Date) -lt $deadline) {
        $r = Invoke-Http -Url "$Base/v1/health" -TimeoutSec 3
        if ($r.status -eq 200) {
            try {
                $doc = $r.content | ConvertFrom-Json
                if ($doc.service -eq 'jarvis-gateway') { return $doc }
            } catch { }
        }
        Start-Sleep -Seconds 1
    }
    return $null
}

function Get-LnkInfo([string]$Path) {
    # WScript.Shell 对含 '·'/中文的 .lnk 路径可能打开失败返回空目标
    # （2026-12-18 CI 实证：桌面/菜单 lnk 全空）；先复制到 ASCII 临时名再读。
    $readPath = $Path
    $tmpCopy = Join-Path $env:TEMP ('jarvis-lnk-read-' + [guid]::NewGuid().ToString('N') + '.lnk')
    try {
        Copy-Item -LiteralPath $Path -Destination $tmpCopy -Force
        $readPath = $tmpCopy
    } catch { }
    $shell = New-Object -ComObject WScript.Shell
    $lnk = $shell.CreateShortcut($readPath)
    return [ordered]@{ target = $lnk.TargetPath; arguments = $lnk.Arguments
                       workingDir = $lnk.WorkingDirectory; icon = $lnk.IconLocation }
}

function Find-Shortcut {
    # 枚举桌面+开始菜单组全部 .lnk，优先目标/参数正确的启动器
    # （桌面可能残留空目标旧 lnk，首命中即空目标会误判，2026-12-18 CI 实证）。
    $paths = @()
    $desktopDir = [Environment]::GetFolderPath('Desktop')
    if ($desktopDir) {
        $p = Join-Path $desktopDir 'Jarvis · 贾维斯.lnk'
        if (Test-Path -LiteralPath $p) { $paths += $p }
    }
    if ($env:APPDATA) {
        $groupDir = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\$StartMenuGroup"
        if (Test-Path -LiteralPath $groupDir) {
            foreach ($f in Get-ChildItem -LiteralPath $groupDir -Filter '*.lnk' -Recurse -File) {
                $paths += $f.FullName
            }
        }
    }
    foreach ($p in $paths) {
        try {
            $info = Get-LnkInfo $p
            if ($info.target -like '*\runtime\pythonw.exe' -and
                $info.arguments -match 'jarvis_desktop\.py') { return $p }
        } catch { }
    }
    if ($paths.Count -gt 0) { return $paths[0] }
    return ''
}

function Start-ViaShortcut([int]$Port) {
    # 真经快捷方式目标实启：读 .lnk 的 TargetPath+Arguments+WorkingDirectory
    # 原样拉起（CI 无交互桌面时 Start-Process .lnk 本身不可靠，目标命令等价）。
    # 只注入端口隔离；数据目录不注入，走 data-dir.txt marker 的真实解析路径。
    $lnkPath = Find-Shortcut
    if (-not $lnkPath) { throw '找不到快捷方式，无法实启' }
    $info = Get-LnkInfo $lnkPath
    if (-not $info.target) { throw "快捷方式目标为空：$lnkPath" }
    $savedPort = $env:JARVIS_API_PORT
    $savedData = $env:JARVIS_DATA_DIR
    try {
        $env:JARVIS_API_PORT = [string]$Port
        # 网关启动挂死时每 30s 转储线程栈到 desktop-gateway.log（Dump-BootLogs 读）。
        $env:JARVIS_BOOT_TRACEBACK_SEC = '30'
        Remove-Item Env:JARVIS_DATA_DIR -ErrorAction SilentlyContinue
        $proc = Start-Process -FilePath $info.target -ArgumentList $info.arguments `
            -WorkingDirectory $info.workingDir -PassThru
    } finally {
        if ($null -eq $savedPort) { Remove-Item Env:JARVIS_API_PORT -ErrorAction SilentlyContinue }
        else { $env:JARVIS_API_PORT = $savedPort }
        if ($null -ne $savedData) { $env:JARVIS_DATA_DIR = $savedData }
    }
    return $proc
}

function Stop-Jarvis([int]$LauncherPid = 0) {
    $python = Join-Path $InstallDir 'runtime\python.exe'
    if (Test-Path -LiteralPath $python) {
        $savedData = $env:JARVIS_DATA_DIR
        try {
            $env:JARVIS_DATA_DIR = $DataDir
            & $python -m src.desktop stop --root $InstallDir --timeout 10 | Out-Null
        } catch { } finally {
            if ($null -eq $savedData) { Remove-Item Env:JARVIS_DATA_DIR -ErrorAction SilentlyContinue }
            else { $env:JARVIS_DATA_DIR = $savedData }
        }
    }
    Start-Sleep -Seconds 2
    if ($LauncherPid -gt 0) {
        $alive = Get-Process -Id $LauncherPid -ErrorAction SilentlyContinue
        if ($alive) { & taskkill.exe /T /F /PID $LauncherPid | Out-Null; Start-Sleep -Seconds 1 }
    }
}

$script:LastLoginDetail = ''
function Test-Login([string]$Base) {
    # health 200 后登录仍可能瞬时连接失败（HTTP 0：网关后台启动期
    # 连接重置，Run 50852468395 L09 实证）；只对连接失败重试 30s，
    # 认证类失败（401/403 等）立即返回不掩盖。
    $deadline = (Get-Date).AddSeconds(30)
    while ($true) {
        $r = Invoke-Http -Url "$Base/v1/auth/local-session" -Method 'POST' `
            -Body @{ client = "desktop" }
        if ($r.status -ne 0 -or (Get-Date) -ge $deadline) { break }
        Start-Sleep -Seconds 2
    }
    if ($r.status -eq 404) {
        # 旧版（升级前 2.0.1）无 local-session，走旧登录端点。
        $r = Invoke-Http -Url "$Base/v1/auth/login" -Method 'POST' `
            -Body @{ principal = $script:Principal; secret = $script:Secret }
    }
    # 只记状态与响应体（不含口令）：登录失败无证据等于无法定位。
    $body = [string]$r.content
    if ($body.Length -gt 300) { $body = $body.Substring(0, 300) }
    $script:LastLoginDetail = "HTTP $($r.status) $body"
    if ($r.status -ne 200) { return '' }
    try {
        $doc = $r.content | ConvertFrom-Json
        # 登录端点返回 access_token（CI 50347871465 实证 HTTP 200）；
        # 旧脚本读 .token 恒空，把成功登录误判失败。
        if ($doc.access_token) { return [string]$doc.access_token }
        return [string]$doc.token
    } catch { return '' }
}

$script:LastHttpAttempts = 0
function Invoke-HttpRetryZero {
    # 只对 HTTP 0（连接失败/超时，无任何响应）做有界重试，与
    # Test-Login 同口径：首屏发出去后网关后台预热（对话链导入+
    # 排程器导入链）占 GIL，冷装机上入口请求可被饿过单次 10s
    # 超时（Run 50874833176 L06 实证：L04 登录+/ui2/ 正常，
    # 约 1s 后 L06 两请求各耗满 10s 超时 HTTP 0；上一轮同段
    # 4 请求耗时 3.2s）。拿到任何真实响应（200/304/4xx/5xx）
    # 立即返回由调用方判定，绝不重试掩盖缓存/状态错误；网关
    # 真死则窗口耗尽仍 HTTP 0，调用方照样 FAIL 并 Dump-BootLogs。
    param([string]$Url, [hashtable]$Headers = @{},
          [int]$WindowSec = 60)
    $deadline = (Get-Date).AddSeconds($WindowSec)
    $script:LastHttpAttempts = 0
    while ($true) {
        $script:LastHttpAttempts++
        $r = Invoke-Http -Url $Url -Headers $Headers
        if ($r.status -ne 0 -or (Get-Date) -ge $deadline) { return $r }
        Start-Sleep -Seconds 2
    }
}

function Get-FileSha([string]$Path) {
    if (-not $Path -or -not (Test-Path -LiteralPath $Path)) { return '' }
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

# ==========================================================================
# L01 全新安装
# ==========================================================================
$install = Invoke-Installer $InstallerPath
$problems = @()
if ($install.timedOut) { $problems += "静默安装超时 >${InstallTimeoutSec}s" }
elseif ($install.exit -ne 0) { $problems += "静默安装退出码 $($install.exit)" }
foreach ($rel in @('runtime\python.exe', 'runtime\pythonw.exe', 'scripts\jarvis_desktop.py',
                   'scripts\launch_installed.py', 'ui2-workbench\index.html',
                   'install-manifest.json', 'data-dir.txt', 'unins000.exe')) {
    if (-not (Test-Path -LiteralPath (Join-Path $InstallDir $rel))) { $problems += "缺 $rel" }
}
# 双引擎随包六件（第二十批 C）：manifest payload_paths 六项在安装树
# 里的代表件，真安装后逐项核对——此前 L01 不验，Inno 漏装/隔离
# 双引擎文件时生命周期 E2E 仍报 PASS。
# DUAL-ENGINE-REQUIRED-BEGIN
# Old-version install (upgrade lifecycle) predates dual-engine pieces;
# they are verified after upgrade in L07 instead.
if (-not $UpgradeInstallerPath) {
foreach ($rel in @('sidecar\src\server.ts',
                   'go-engine\bin\jarvis-go-engine.exe',
                   'runtime-node\node.exe',
                   'runtime-node\LICENSE',
                   'packaging\dual-engine-manifest.json',
                   'compliance\DUAL-ENGINE-SBOM.json')) {
    if (-not (Test-Path -LiteralPath (Join-Path $InstallDir $rel))) { $problems += "缺双引擎件 $rel" }
}
}
# DUAL-ENGINE-REQUIRED-END
$marker = ''
$markerPath = Join-Path $InstallDir 'data-dir.txt'
if (Test-Path -LiteralPath $markerPath) {
    $marker = (Get-Content -LiteralPath $markerPath -Raw -Encoding UTF8).Trim()
    if ((Normalize-Dir $marker) -ine $DataDir) { $problems += "data-dir.txt 指向 $marker，期望 $DataDir" }
}
$reg = Get-ItemProperty -Path $script:UninstallKey -ErrorAction SilentlyContinue
if (-not $reg) { $problems += '卸载注册表键缺失' }
else {
    if ((Normalize-Dir ([string]$reg.InstallLocation)) -ine $InstallDir) {
        $problems += "注册表 InstallLocation=$($reg.InstallLocation)"
    }
    if ($reg.DataDir -and (Normalize-Dir ([string]$reg.DataDir)) -ine $DataDir) {
        $problems += "注册表 DataDir=$($reg.DataDir)"
    }
}
$envBackup = (Get-ItemProperty -Path 'HKCU:\Environment' -Name 'JARVIS_UPGRADE_BACKUP_ROOT' `
    -ErrorAction SilentlyContinue).JARVIS_UPGRADE_BACKUP_ROOT
if (-not $envBackup) { $problems += 'HKCU Environment 缺 JARVIS_UPGRADE_BACKUP_ROOT' }
elseif ((Normalize-Dir ([string]$envBackup)) -ine $BackupDir) {
    $problems += "JARVIS_UPGRADE_BACKUP_ROOT=$envBackup，期望 $BackupDir"
}
if ($problems.Count -eq 0) {
    Add-Result 'L01-fresh-install' 'PASS' "exit=0，程序/数据/备份三目录分离，marker+注册表+环境变量一致（$InstallDir / $DataDir）"
} else {
    Add-Result 'L01-fresh-install' 'FAIL' ($problems -join '；')
}

# ==========================================================================
# L02 快捷方式目标
# ==========================================================================
$lnkPath = Find-Shortcut
$problems = @()
if (-not $lnkPath) { $problems += '桌面与开始菜单均无 Jarvis 快捷方式' }
else {
    try {
        $info = Get-LnkInfo $lnkPath
        $wantTarget = Join-Path $InstallDir 'runtime\pythonw.exe'
        if (-not $info.target) { $problems += "TargetPath 为空（$lnkPath）" }
        elseif ($info.target -ine $wantTarget) { $problems += "TargetPath=$($info.target)，期望 $wantTarget" }
        if ($info.arguments -notmatch 'jarvis_desktop\.py') { $problems += "Arguments 缺 jarvis_desktop.py：$($info.arguments)" }
        if ($info.arguments -notmatch '\bapp\b') { $problems += "Arguments 缺 app：$($info.arguments)" }
        if ((Normalize-Dir $info.workingDir) -ine $InstallDir) { $problems += "WorkingDirectory=$($info.workingDir)" }
        if ($info.icon -notmatch 'jarvis\.ico') { $problems += "IconLocation=$($info.icon)" }
        if (-not $info.target -or -not (Test-Path -LiteralPath $info.target)) { $problems += '目标 pythonw.exe 不存在' }
    } catch { $problems += "读快捷方式失败：$($_.Exception.Message)" }
}
if ($problems.Count -eq 0) {
    Add-Result 'L02-shortcut-target' 'PASS' "$lnkPath -> runtime\pythonw.exe jarvis_desktop.py app，工作目录/图标正确"
} else {
    Add-Result 'L02-shortcut-target' 'FAIL' ($problems -join '；')
}

# ==========================================================================
# L03 播种用户数据（首启初始化 + 注册身份 + 哨兵文件）
# ==========================================================================
$script:IdentitySha = ''
$script:Port = Get-FreePort
$script:Base = "http://127.0.0.1:$($script:Port)"
$problems = @()
$seedProc = $null
try {
    $savedData = $env:JARVIS_DATA_DIR
    $env:JARVIS_DATA_DIR = $DataDir
    $env:PYTHONDONTWRITEBYTECODE = '1'
    $seedProc = Start-Process -FilePath (Join-Path $InstallDir 'runtime\python.exe') `
        -ArgumentList @((Join-Path $InstallDir 'scripts\launch_installed.py'),
                        '--skip-wizard', '--no-browser', '--host', '127.0.0.1',
                        '--api-port', [string]$script:Port) `
        -WorkingDirectory $InstallDir -PassThru -WindowStyle Hidden
    $health = Wait-Health $script:Base $StartupTimeoutSec
    if (-not $health) { $problems += '首启 health 未就绪，无法播种' }
    Stop-Jarvis $seedProc.Id
    $seedProc = $null
    if ($problems.Count -eq 0) {
        # 注册走产品同一条路径（与 smoke_payload._register 同口径：先解封
        # integrity.key 再注册，绝不把 DPAPI 密文当签名密钥）。
        $registerCode = @'
import os, subprocess, sys
from pathlib import Path
app = Path(sys.argv[1]); data = Path(sys.argv[2])
sys.path.insert(0, str(app))
from src.common.integrity_key import INTEGRITY_DPAPI_PURPOSE, INTEGRITY_KEY_ENV
from src.security.encryption import read_machine_bound_text
integrity, state = read_machine_bound_text(
    data / "config" / "integrity.key", purpose=INTEGRITY_DPAPI_PURPOSE)
if state not in ("ok", "legacy") or not integrity:
    print(f"integrity unseal failed: {state}"); raise SystemExit(3)
env = dict(os.environ); env[INTEGRITY_KEY_ENV] = integrity
env["JARVIS_DATA_DIR"] = str(data)
proc = subprocess.run(
    [sys.executable, str(app / "scripts" / "register_human_identity.py"),
     "--principal", sys.argv[3], "--display-name", "Lifecycle Smoke",
     "--permissions", "admin", "--password-stdin",
     "--file", str(data / "config" / "human_identities.json"),
     "--secrets-file", str(data / "config" / "auth_secrets.json")],
    cwd=str(app), env=env, input=sys.argv[4] + "\n", text=True)
raise SystemExit(proc.returncode)
'@
        $codePath = Join-Path $isoRoot 'lifecycle-register.py'
        Set-Content -LiteralPath $codePath -Value $registerCode -Encoding UTF8
        & (Join-Path $InstallDir 'runtime\python.exe') $codePath $InstallDir $DataDir `
            $script:Principal $script:Secret | Out-Null
        if ($LASTEXITCODE -ne 0) { $problems += "注册身份退出码 $LASTEXITCODE" }
    }
} catch {
    $problems += $_.Exception.Message
} finally {
    if ($seedProc) { Stop-Jarvis $seedProc.Id }
    if ($null -eq $savedData) { Remove-Item Env:JARVIS_DATA_DIR -ErrorAction SilentlyContinue }
    else { $env:JARVIS_DATA_DIR = $savedData }
}
$sentinelPath = Join-Path $DataDir "workspace\$script:SentinelName"
New-Item -ItemType Directory -Path (Split-Path $sentinelPath) -Force | Out-Null
Set-Content -LiteralPath $sentinelPath -Value $script:SentinelText -Encoding UTF8 -NoNewline
$script:IdentitySha = Get-FileSha (Join-Path $DataDir 'config\human_identities.json')
if (-not $script:IdentitySha) { $problems += 'human_identities.json 未落数据目录' }
if ($problems.Count -eq 0) {
    Add-Result 'L03-seed-user-data' 'PASS' "身份 $($script:Principal) 已注册进数据目录，哨兵文件已写入 workspace\"
} else {
    Add-Result 'L03-seed-user-data' 'FAIL' ($problems -join '；')
}

# ==========================================================================
# L04 经快捷方式实启 + 登录
# ==========================================================================
$problems = @()
$launcher = $null
try {
    $launcher = Start-ViaShortcut $script:Port
    $health = Wait-Health $script:Base $StartupTimeoutSec
    if (-not $health) { $problems += "快捷方式实启后 ${StartupTimeoutSec}s 内 health 未就绪"; Dump-BootLogs 'L04' }
    else {
        $script:HealthVersion = [string]$health.version
        $token = Test-Login $script:Base
        if (-not $token) { $problems += "快捷方式实启后登录失败（$script:LastLoginDetail）"; Dump-BootLogs 'L04-login' }
        $ui2 = Invoke-Http -Url "$($script:Base)/ui2/"
        if ($ui2.status -ne 200) { $problems += "/ui2/ HTTP $($ui2.status)" }
    }
} catch { $problems += $_.Exception.Message }
if ($problems.Count -eq 0) {
    Add-Result 'L04-shortcut-launch' 'PASS' "经 .lnk 目标实启，health version=$($script:HealthVersion)，登录+/ui2/ 正常"
} else {
    Add-Result 'L04-shortcut-launch' 'FAIL' ($problems -join '；')
}

# ==========================================================================
# L05 版本 / Commit（装后实启态核对）
# ==========================================================================
$problems = @()
$versionSources = @{}
$versionPy = Join-Path $InstallDir 'src\version.py'
if (Test-Path -LiteralPath $versionPy) {
    $m = Select-String -LiteralPath $versionPy -Pattern '^APP_VERSION\s*=\s*["'']([^"'']+)["'']' |
        Select-Object -First 1
    if ($m) { $versionSources['src/version.py'] = $m.Matches[0].Groups[1].Value }
}
$manifestPath = Join-Path $InstallDir 'install-manifest.json'
$commitSources = @{}
if (Test-Path -LiteralPath $manifestPath) {
    try {
        $manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($manifest.version) { $versionSources['install-manifest.json'] = [string]$manifest.version }
        if ($manifest.commit) { $commitSources['install-manifest.json'] = [string]$manifest.commit }
        if ($manifest.build_commit) { $commitSources['install-manifest.json'] = [string]$manifest.build_commit }
    } catch { $problems += "install-manifest.json 解析失败：$($_.Exception.Message)" }
}
foreach ($name in @('build-info.json', 'BUILD-INFO.json')) {
    $p = Join-Path $InstallDir $name
    if (Test-Path -LiteralPath $p) {
        try {
            $info = Get-Content -LiteralPath $p -Raw -Encoding UTF8 | ConvertFrom-Json
            if ($info.version) { $versionSources[$name] = [string]$info.version }
            foreach ($field in @('commit', 'build_commit', 'git_commit', 'sha')) {
                if ($info.$field) { $commitSources[$name] = [string]$info.$field }
            }
        } catch { $problems += "$name 解析失败" }
    }
}
try {
    $savedData = $env:JARVIS_DATA_DIR
    $env:JARVIS_DATA_DIR = $DataDir
    $aboutJson = & (Join-Path $InstallDir 'runtime\python.exe') -m src.desktop about --json 2>$null
    if ($LASTEXITCODE -eq 0 -and $aboutJson) {
        $about = ($aboutJson -join "`n") | ConvertFrom-Json
        if ($about.version) { $versionSources['about --json'] = [string]$about.version }
        if ($about.commit) { $commitSources['about --json'] = [string]$about.commit }
    }
} catch { } finally {
    if ($null -eq $savedData) { Remove-Item Env:JARVIS_DATA_DIR -ErrorAction SilentlyContinue }
    else { $env:JARVIS_DATA_DIR = $savedData }
}
if ($script:HealthVersion) { $versionSources['/v1/health'] = $script:HealthVersion }
$distinctVersions = @($versionSources.Values | Sort-Object -Unique)
if ($distinctVersions.Count -ne 1) {
    $problems += "版本各处不一致：$(($versionSources.GetEnumerator() | ForEach-Object { "$($_.Key)=$($_.Value)" }) -join ', ')"
}
if ($ExpectedVersion -and $distinctVersions.Count -eq 1 -and $distinctVersions[0] -ne $ExpectedVersion) {
    $problems += "版本 $($distinctVersions[0]) != 期望 $ExpectedVersion"
}
if ($ExpectedCommit) {
    if ($commitSources.Count -eq 0) {
        $problems += '装后无任何 Commit 来源（about/build-info/install-manifest 皆空）：安装树无 .git，构建未打 stamp，无法证明装的是哪一版'
    } else {
        $matched = $false
        foreach ($c in $commitSources.Values) {
            if ($ExpectedCommit.StartsWith($c) -or $c.StartsWith($ExpectedCommit)) { $matched = $true }
        }
        if (-not $matched) {
            $problems += "Commit 不符：期望 $ExpectedCommit，实得 $(($commitSources.GetEnumerator() | ForEach-Object { "$($_.Key)=$($_.Value)" }) -join ', ')"
        }
    }
}
if ($problems.Count -eq 0) {
    $commitNote = if ($commitSources.Count) { ($commitSources.Values | Select-Object -First 1) } else { '未要求' }
    Add-Result 'L05-version-commit' 'PASS' "版本 $($distinctVersions[0]) 各处一致，Commit=$commitNote"
} else {
    Add-Result 'L05-version-commit' 'FAIL' ($problems -join '；')
}

# ==========================================================================
# L06 缓存旧 HTML（入口 no-store，旧 ETag 不得换回 304 旧壳）
# ==========================================================================
$problems = @()
foreach ($path in @('/', '/ui2/')) {
    $r = Invoke-HttpRetryZero -Url "$($script:Base)$path"
    if ($r.status -ne 200) {
        $problems += "$path HTTP $($r.status)（尝试 $script:LastHttpAttempts 次）"
        continue
    }
    $cc = ''
    try { $cc = [string]$r.headers['Cache-Control'] } catch { }
    if ($cc -notmatch 'no-store') { $problems += "$path Cache-Control='$cc'，入口 HTML 必须 no-store" }
    $stale = Invoke-HttpRetryZero -Url "$($script:Base)$path" `
        -Headers @{ 'If-None-Match' = '"lifecycle-stale-etag"'; 'Cache-Control' = 'max-age=0' }
    if ($stale.status -eq 304) { $problems += "$path 对伪造旧 ETag 返回 304，浏览器会继续用旧 HTML" }
    elseif ($stale.status -ne 200) {
        # 旧版只查 304：旧 ETag 请求超时 HTTP 0 会静默 PASS，
        # 等于没验。必须拿到真实 200 才算旧壳没被换回。
        $problems += "$path 旧 ETag 请求 HTTP $($stale.status)（尝试 $script:LastHttpAttempts 次），未拿到真实响应不算验过"
    }
}
if ($problems.Count -gt 0) {
    # 失败证据进 note（注解可达）：网关还活着吗、health 还答吗。
    $hp = Invoke-Http -Url "$($script:Base)/v1/health" -TimeoutSec 10
    $procs = @(Get-Process python,pythonw -ErrorAction SilentlyContinue)
    $cpu = ($procs | ForEach-Object { "pid=$($_.Id),cpu=$([math]::Round($_.CPU,1))" }) -join ' '
    $problems += "health HTTP $($hp.status)；python 进程 $($procs.Count) 个 $cpu"
}
if ($problems.Count -eq 0) {
    Add-Result 'L06-stale-html-cache' 'PASS' '/ 与 /ui2/ 均 no-store，旧 ETag 不换 304'
} else {
    Add-Result 'L06-stale-html-cache' 'FAIL' ($problems -join '；')
    Dump-BootLogs 'L06'
}
if ($launcher) { Stop-Jarvis $launcher.Id; $launcher = $null }

# ==========================================================================
# L07 覆盖升级：保留用户数据 + 清旧版残留
# ==========================================================================
$oldAsset = Join-Path $InstallDir 'console\assets\index-LIFECYCLEOLDHASH.js'
New-Item -ItemType Directory -Path (Split-Path $oldAsset) -Force | Out-Null
Set-Content -LiteralPath $oldAsset -Value '// old build' -Encoding UTF8
$oldConfig = Join-Path $InstallDir 'config\production.yaml'
New-Item -ItemType Directory -Path (Split-Path $oldConfig) -Force | Out-Null
Set-Content -LiteralPath $oldConfig -Value 'lifecycle: old' -Encoding UTF8
# 双引擎旧件（第二十一批 C）：覆盖升级整根清后不得残留混跑。
$dualStale = @('sidecar\src\lifecycle-stale.ts',
               'go-engine\bin\lifecycle-stale.exe',
               'runtime-node\lifecycle-stale.dll')
foreach ($rel in $dualStale) {
    $stalePath = Join-Path $InstallDir $rel
    New-Item -ItemType Directory -Path (Split-Path $stalePath) -Force | Out-Null
    Set-Content -LiteralPath $stalePath -Value 'lifecycle stale' -Encoding UTF8
}

$upgrade = Invoke-Installer $UpgradeInstallerPath
$problems = @()
if ($upgrade.timedOut) { $problems += "覆盖升级超时 >${InstallTimeoutSec}s" }
elseif ($upgrade.exit -ne 0) { $problems += "覆盖升级退出码 $($upgrade.exit)" }
if (Test-Path -LiteralPath $oldAsset) { $problems += '旧哈希前端资产升级后残留（缓存旧 HTML 风险）' }
if (Test-Path -LiteralPath $oldConfig) { $problems += '旧 config\production.yaml 升级后残留' }
foreach ($rel in $dualStale) {
    if (Test-Path -LiteralPath (Join-Path $InstallDir $rel)) {
        $problems += "双引擎旧件升级后残留：$rel"
    }
}
foreach ($rel in @('sidecar\src\server.ts','go-engine\bin\jarvis-go-engine.exe',
                   'runtime-node\node.exe','runtime-node\LICENSE',
                   'packaging\dual-engine-manifest.json','compliance\DUAL-ENGINE-SBOM.json')) {
    if (-not (Test-Path -LiteralPath (Join-Path $InstallDir $rel))) { $problems += "升级后缺双引擎件 $rel" }
}
if (-not (Test-Path -LiteralPath $sentinelPath) -or
    (Get-Content -LiteralPath $sentinelPath -Raw -Encoding UTF8) -ne $script:SentinelText) {
    $problems += '哨兵用户文件升级后丢失/被改'
}
$identityAfter = Get-FileSha (Join-Path $DataDir 'config\human_identities.json')
if ($identityAfter -ne $script:IdentitySha) { $problems += 'human_identities.json 升级后哈希变化' }
$markerAfter = (Get-Content -LiteralPath $markerPath -Raw -Encoding UTF8).Trim()
if ((Normalize-Dir $markerAfter) -ine $DataDir) { $problems += "升级后 data-dir.txt=$markerAfter" }
if ($problems.Count -eq 0) {
    $launcher = Start-ViaShortcut $script:Port
    $health = Wait-Health $script:Base $StartupTimeoutSec
    if (-not $health) { $problems += '升级后 health 未就绪'; Dump-BootLogs 'L07' }
    elseif ($ExpectedUpgradeVersion -and [string]$health.version -ne $ExpectedUpgradeVersion) { $problems += "升级后版本 $($health.version) != 期望 $ExpectedUpgradeVersion" }
    elseif (-not (Test-Login $script:Base)) { $problems += "升级后原账号登录失败（$script:LastLoginDetail）" }
    Stop-Jarvis $launcher.Id; $launcher = $null
}
if ($problems.Count -eq 0) {
    Add-Result 'L07-upgrade-retains-data' 'PASS' '覆盖升级后哨兵/身份哈希不变、原账号可登录、旧资产与旧配置已清'
} else {
    Add-Result 'L07-upgrade-retains-data' 'FAIL' ($problems -join '；')
}

# ==========================================================================
# L08 端口占用：自动改端口或显式冲突，绝不挂死/半活
# ==========================================================================
$problems = @()
$outcome = ''
$blocker = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $script:Port)
$launcher = $null
try {
    $blocker.Start()
    $launcher = Start-ViaShortcut $script:Port
    # 观察窗与 StartupTimeoutSec 对齐：桌面壳换端口后等 health 最长
    # DEFAULT_TIMEOUT 300s，旧 90s 窗内看不到 instance.json/冲突标记
    # 不等于挂死（Run 50841878226 L08）。
    $deadline = (Get-Date).AddSeconds($StartupTimeoutSec)
    while ((Get-Date) -lt $deadline -and -not $outcome) {
        foreach ($metaPath in @((Join-Path $DataDir 'run\instance.json'),
                                (Join-Path $InstallDir 'run\instance.json'))) {
            if (Test-Path -LiteralPath $metaPath) {
                try {
                    $meta = Get-Content -LiteralPath $metaPath -Raw -Encoding UTF8 | ConvertFrom-Json
                    $url = [string]$meta.url
                    if ($url -and $url -notmatch ":$($script:Port)(/|$)") {
                        $h = Invoke-Http -Url ($url.TrimEnd('/') + '/v1/health') -TimeoutSec 3
                        if ($h.status -eq 200) { $outcome = "auto-fallback:$url" }
                    }
                } catch { }
            }
        }
        if (-not $outcome) {
            $logText = ''
            foreach ($logPath in @((Join-Path $DataDir 'logs\desktop-boot.log'),
                                   (Join-Path $InstallDir 'bootstrap.log'))) {
                if (Test-Path -LiteralPath $logPath) {
                    $logText += (Get-Content -LiteralPath $logPath -Tail 60 -Encoding UTF8 `
                        -ErrorAction SilentlyContinue) -join "`n"
                }
            }
            if ($logText -match '端口.*(占用|冲突)|port.*(in use|conflict)') {
                $outcome = 'explicit-conflict'
            }
        }
        if (-not $outcome) { Start-Sleep -Seconds 2 }
    }
    if (-not $outcome) { $problems += "端口被占 ${StartupTimeoutSec}s 内既未自动改端口也无显式冲突标记（挂死/半活）" }
} catch { $problems += $_.Exception.Message }
finally {
    if ($launcher) { Stop-Jarvis $launcher.Id; $launcher = $null }
    try { $blocker.Stop() } catch { }
}
if ($problems.Count -eq 0) {
    Add-Result 'L08-port-occupied' 'PASS' "端口占用处置=$outcome"
} else {
    Add-Result 'L08-port-occupied' 'FAIL' ($problems -join '；')
}

# ==========================================================================
# L09 旧服务残留：死 pid 的 instance.json 不得挡住启动
# ==========================================================================
$problems = @()
$runDir = Join-Path $DataDir 'run'
New-Item -ItemType Directory -Path $runDir -Force | Out-Null
$staleMeta = @{ pid = 999999; url = "http://127.0.0.1:$($script:Port)"; started_at = '2000-01-01T00:00:00' }
Set-Content -LiteralPath (Join-Path $runDir 'instance.json') `
    -Value ($staleMeta | ConvertTo-Json) -Encoding UTF8
$launcher = $null
try {
    $launcher = Start-ViaShortcut $script:Port
    $health = Wait-Health $script:Base $StartupTimeoutSec
    if (-not $health) { $problems += '埋入死 pid instance.json 后 health 未就绪' }
    elseif (-not (Test-Login $script:Base)) { $problems += "残留恢复后登录失败（$script:LastLoginDetail）"; Dump-BootLogs 'L09' }
} catch { $problems += $_.Exception.Message }
finally { if ($launcher) { Stop-Jarvis $launcher.Id; $launcher = $null } }
if ($problems.Count -eq 0) {
    Add-Result 'L09-stale-service-residue' 'PASS' '死 pid instance.json 不挡启动，恢复后登录正常'
} else {
    Add-Result 'L09-stale-service-residue' 'FAIL' ($problems -join '；')
}

# ==========================================================================
# L10 DB 迁移失败回滚（沙箱副本，未知 revision 阻断且字节不变）
# ==========================================================================
$problems = @()
$migrationSandbox = Join-Path $isoRoot 'migration-sandbox'
New-Item -ItemType Directory -Path $migrationSandbox -Force | Out-Null
$migrationCode = @'
import hashlib, json, sqlite3, sys
from pathlib import Path
app = Path(sys.argv[1]); sandbox = Path(sys.argv[2])
sys.path.insert(0, str(app))
db = sandbox / "jarvis_ai_os.db"
con = sqlite3.connect(str(db))
con.execute("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)")
con.execute("INSERT INTO alembic_version VALUES ('999_unknown')")
con.execute("CREATE TABLE sentinel (id TEXT)")
con.execute("INSERT INTO sentinel VALUES ('keep-me')")
con.commit(); con.close()
(sandbox / "settings.json").write_text('{"k": "v"}', encoding="utf-8")
def digest():
    h = hashlib.sha256()
    for p in sorted(sandbox.rglob("*")):
        if p.is_file():
            h.update(str(p.relative_to(sandbox)).encode()); h.update(p.read_bytes())
    return h.hexdigest()
before = digest()
from src.upgrade.startup_migration import StartupMigrationBlocked, ensure_data_migrated
blocked = False
try:
    ensure_data_migrated(sandbox)
except StartupMigrationBlocked:
    blocked = True
after = digest()
print("MIGRATION_JSON " + json.dumps(
    {"blocked": blocked, "hash_identical": before == after}))
raise SystemExit(0 if blocked and before == after else 1)
'@
$migrationCodePath = Join-Path $isoRoot 'lifecycle-migration.py'
Set-Content -LiteralPath $migrationCodePath -Value $migrationCode -Encoding UTF8
$migrationOut = & (Join-Path $InstallDir 'runtime\python.exe') $migrationCodePath `
    $InstallDir $migrationSandbox 2>&1
if ($LASTEXITCODE -ne 0) {
    $problems += "迁移沙箱退出码 $LASTEXITCODE：$(($migrationOut | Select-Object -Last 3) -join ' ')"
}
if ($problems.Count -eq 0) {
    Add-Result 'L10-db-migration-rollback' 'PASS' '未知 revision 迁移被阻断且沙箱数据哈希不变（失败回滚单测另见 test_startup_migration）'
} else {
    Add-Result 'L10-db-migration-rollback' 'FAIL' ($problems -join '；')
}

# ==========================================================================
# L11 卸载：程序/快捷方式/注册表/环境变量清净，数据保留
# ==========================================================================
function Invoke-Uninstall {
    $unins = Join-Path $InstallDir 'unins000.exe'
    if (-not (Test-Path -LiteralPath $unins)) { return $null }
    return Invoke-WithTimeout -File $unins `
        -Arguments @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART') `
        -TimeoutSec $UninstallTimeoutSec
}

# 双引擎运行期多余件（第二十一批 C）：不在安装清单内，卸载整根删后不得残留。
$dualStaleUninstall = @('sidecar\src\lifecycle-stale.ts',
                        'go-engine\bin\lifecycle-stale.exe',
                        'runtime-node\lifecycle-stale.dll')
foreach ($rel in $dualStaleUninstall) {
    $stalePath = Join-Path $InstallDir $rel
    New-Item -ItemType Directory -Path (Split-Path $stalePath) -Force | Out-Null
    Set-Content -LiteralPath $stalePath -Value 'lifecycle stale' -Encoding UTF8
}
$problems = @()
$uninstall = Invoke-Uninstall
if ($null -eq $uninstall) { $problems += '缺 unins000.exe' }
elseif ($uninstall.timedOut) { $problems += "静默卸载超时 >${UninstallTimeoutSec}s" }
elseif ($uninstall.exit -ne 0) { $problems += "静默卸载退出码 $($uninstall.exit)" }
Start-Sleep -Seconds 2
if (Test-Path -LiteralPath (Join-Path $InstallDir 'runtime\python.exe')) {
    $problems += '卸载后 runtime\python.exe 残留'
}
if (Test-Path -LiteralPath (Join-Path $InstallDir 'scripts\jarvis_desktop.py')) {
    $problems += '卸载后入口脚本残留'
}
if (Find-Shortcut) { $problems += '卸载后快捷方式残留' }
foreach ($rel in $dualStaleUninstall) {
    if (Test-Path -LiteralPath (Join-Path $InstallDir $rel)) {
        $problems += "卸载后双引擎多余件残留：$rel"
    }
}
$groupDir = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\$StartMenuGroup"
if ((Test-Path -LiteralPath $groupDir) -and
    (Get-ChildItem -LiteralPath $groupDir -Recurse -File -ErrorAction SilentlyContinue)) {
    $problems += '卸载后开始菜单组残留文件'
}
if (Test-Path -LiteralPath $script:UninstallKey) { $problems += '卸载后注册表卸载键残留' }
$envAfter = (Get-ItemProperty -Path 'HKCU:\Environment' -Name 'JARVIS_UPGRADE_BACKUP_ROOT' `
    -ErrorAction SilentlyContinue).JARVIS_UPGRADE_BACKUP_ROOT
if ($envAfter -and (Normalize-Dir ([string]$envAfter)) -ieq $BackupDir) {
    $problems += '卸载后 JARVIS_UPGRADE_BACKUP_ROOT 残留'
}
$runKey = Get-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' `
    -ErrorAction SilentlyContinue
if ($runKey) {
    foreach ($prop in $runKey.PSObject.Properties) {
        if ([string]$prop.Value -like "*$InstallDir*") {
            $problems += "卸载后自启项残留：$($prop.Name)"
        }
    }
}
if (-not (Test-Path -LiteralPath $sentinelPath)) { $problems += '卸载误删哨兵用户文件' }
if ((Get-FileSha (Join-Path $DataDir 'config\human_identities.json')) -ne $script:IdentitySha) {
    $problems += '卸载后身份文件丢失/被改'
}
if ($problems.Count -eq 0) {
    Add-Result 'L11-uninstall-residue' 'PASS' '程序/快捷方式/菜单组/注册表/环境变量/自启清净，数据目录完整保留'
} else {
    Add-Result 'L11-uninstall-residue' 'FAIL' ($problems -join '；')
}

# ==========================================================================
# L12 卸载重装：沿用保留数据，原账号可登录
# ==========================================================================
$problems = @()
$reinstall = Invoke-Installer $UpgradeInstallerPath
if ($reinstall.timedOut) { $problems += "重装超时 >${InstallTimeoutSec}s" }
elseif ($reinstall.exit -ne 0) { $problems += "重装退出码 $($reinstall.exit)" }
$markerRe = ''
if (Test-Path -LiteralPath $markerPath) {
    $markerRe = (Get-Content -LiteralPath $markerPath -Raw -Encoding UTF8).Trim()
}
if ((Normalize-Dir $markerRe) -ine $DataDir) { $problems += "重装后 data-dir.txt=$markerRe" }
if ($problems.Count -eq 0) {
    $launcher = Start-ViaShortcut $script:Port
    $health = Wait-Health $script:Base $StartupTimeoutSec
    if (-not $health) { $problems += '重装后 health 未就绪'; Dump-BootLogs 'L12' }
    elseif (-not (Test-Login $script:Base)) { $problems += "重装后原账号登录失败（数据未沿用，$script:LastLoginDetail）" }
    if (-not (Test-Path -LiteralPath $sentinelPath)) { $problems += '重装后哨兵文件丢失' }
    Stop-Jarvis $launcher.Id; $launcher = $null
}
if ($problems.Count -eq 0) {
    Add-Result 'L12-reinstall-retains-data' 'PASS' '卸载重装沿用保留数据，原账号可登录，哨兵在位'
} else {
    Add-Result 'L12-reinstall-retains-data' 'FAIL' ($problems -join '；')
}

# ==========================================================================
# L13 终卸载清理（CI 不留残留；-KeepInstalled 跳过）
# ==========================================================================
if ($KeepInstalled) {
    Add-Result 'L13-final-uninstall' 'SKIP' '-KeepInstalled'
} else {
    $final = Invoke-Uninstall
    if ($null -ne $final -and -not $final.timedOut -and $final.exit -eq 0 -and
        -not (Test-Path -LiteralPath (Join-Path $InstallDir 'runtime\python.exe'))) {
        Add-Result 'L13-final-uninstall' 'PASS' '终卸载完成，程序目录清净'
    } else {
        Add-Result 'L13-final-uninstall' 'FAIL' '终卸载未干净完成'
    }
}
if ($CleanupData) {
    foreach ($dir in @($DataDir, $BackupDir)) {
        if ((Normalize-Dir $dir).StartsWith((Normalize-Dir $isoRoot), [StringComparison]::OrdinalIgnoreCase) -and
            (Test-Path -LiteralPath $dir)) {
            Remove-Item -LiteralPath $dir -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
}

# ---- 报告 -----------------------------------------------------------------
$failCount = @($script:Results | Where-Object { $_.status -eq 'FAIL' }).Count
$osInfo = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue
$report = [ordered]@{
    installer = $InstallerPath
    installer_sha256 = (Get-FileHash -LiteralPath $InstallerPath -Algorithm SHA256).Hash.ToLower()
    upgrade_installer = $UpgradeInstallerPath
    upgrade_installer_sha256 = (Get-FileHash -LiteralPath $UpgradeInstallerPath -Algorithm SHA256).Hash.ToLower()
    expected_upgrade_version = $ExpectedUpgradeVersion
    os_caption = if ($osInfo) { $osInfo.Caption } else { '' }
    os_version = if ($osInfo) { $osInfo.Version } else { '' }
    os_build = if ($osInfo) { $osInfo.BuildNumber } else { '' }
    arch = $env:PROCESSOR_ARCHITECTURE
    finished_at = (Get-Date).ToUniversalTime().ToString('o')
    install_dir = $InstallDir
    data_dir = $DataDir
    expected_version = $ExpectedVersion
    expected_commit = $ExpectedCommit
    generated_at = (Get-Date).ToString('o')
    results = $script:Results
    fail_count = $failCount
}
$reportDir = Split-Path $ReportPath
if ($reportDir) { New-Item -ItemType Directory -Path $reportDir -Force | Out-Null }
$report | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $ReportPath -Encoding UTF8
Write-Host ""
Write-Host "生命周期矩阵：$($script:Results.Count) 阶段，FAIL=$failCount，报告 $ReportPath"
if ($failCount -gt 0) { exit 1 }
exit 0
