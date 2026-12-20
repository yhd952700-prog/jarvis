# Jarvis 安装器（Windows）
#
# 版本号唯一来源：随包 src/version.py 的 APP_VERSION（与 pyproject.toml 镜像一致，
# 见 tests/test_version_consistency.py）。本文件不写死任何版本号，安装时从真源读取。
#
# 用法：解压 Jarvis-<版本>-win.zip 后，双击 Install-Jarvis.bat（或右键用 PowerShell 运行本文件）。
# 作用：把程序装到 D:\Jarvis（无 D 盘时 %LOCALAPPDATA%\Programs\Jarvis），
#      数据放到 D:\JarvisData（无 D 盘时 %LOCALAPPDATA%\Jarvis\data），
#      建桌面 / 开始菜单快捷方式；首次启动弹出设置向导（数据目录、管理员账号、模型）。
# 不含任何模型 Key：Key 由你在首次向导里自己填，加密存在数据目录，安装器不写 Key。
# 卸载：直接删除程序目录即可，数据目录默认保留（删程序不会删数据）。

[CmdletBinding()]
param(
  [string]$InstallDir = "",
  [string]$DataDir = "",
  [switch]$NoLaunch,
  [switch]$SkipCopy
)
$ErrorActionPreference = "Stop"
$SourceDir = Split-Path -Parent $MyInvocation.MyCommand.Path
# 版本号唯一真源是随包 src/version.py 的 APP_VERSION；读不到就明确失败，
# 绝不静默用旧值装机（此前这里写死 "0.8.0"，与真源 0.6.0 已漂移）。
$VersionPy = Join-Path $SourceDir "src\version.py"
if (-not (Test-Path -LiteralPath $VersionPy)) { throw "找不到版本号唯一真源：$VersionPy" }
$VersionMatch = Select-String -LiteralPath $VersionPy -Pattern '^APP_VERSION\s*=\s*"([^"]+)"' | Select-Object -First 1
if (-not $VersionMatch) { throw "无法从 $VersionPy 解析 APP_VERSION（版本号唯一真源缺失）" }
$Version = $VersionMatch.Matches[0].Groups[1].Value

function Test-WritableDir([string]$Path) {
  try {
    if (-not (Test-Path -LiteralPath $Path)) {
      New-Item -ItemType Directory -Path $Path -Force | Out-Null
    }
    $probe = Join-Path $Path (".jarvis-write-test-" + [Guid]::NewGuid().ToString("N"))
    New-Item -ItemType File -Path $probe -Force | Out-Null
    Remove-Item -LiteralPath $probe -Force
    return $true
  } catch { return $false }
}

# 目录护栏（第二十四批 C，与 NSI JarvisGuardInstDir / ISS PrepareToInstall
# 同口径）：显式 -InstallDir/-DataDir 不得绕过。程序目录绝不能是盘根、
# 数据目录树（D:\JarvisData）、系统树，或程序文件/用户目录根（卸载与
# 覆盖清根是递归删，装进这些目录等于删整树）；数据与程序互为子目录
# 同样拒绝（卸载/清根会连带数据）。拒绝发生在停服/清根/复制之前，零改动。
function Test-SameOrChildDir([string]$Child, [string]$Parent) {
  $c = [System.IO.Path]::GetFullPath($Child).TrimEnd("\")
  $par = [System.IO.Path]::GetFullPath($Parent).TrimEnd("\")
  return ($c -ieq $par) -or $c.StartsWith($par + "\", [System.StringComparison]::OrdinalIgnoreCase)
}

function Assert-SafeInstallDir([string]$Path) {
  $full = [System.IO.Path]::GetFullPath($Path).TrimEnd("\")
  $reject = "不能把 Jarvis 装到这个目录：$Path。它可能是数据目录（D:\JarvisData）、盘根、系统目录或用户目录根，卸载/覆盖时会递归删除整个目录。请选一个专用目录（默认 D:\Jarvis）；数据目录仍为 D:\JarvisData，不会被删除。"
  if ($full.Length -le 3 -or $full -notmatch '^[A-Za-z]:\\') { throw $reject }
  foreach ($tree in @("D:\JarvisData", $env:SystemRoot, (Join-Path $env:SystemRoot "System32"))) {
    if ($tree -and (Test-SameOrChildDir $full $tree)) { throw $reject }
  }
  $exactRoots = @(
    $env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:USERPROFILE,
    (Join-Path $env:USERPROFILE "Documents"), (Join-Path $env:USERPROFILE "Desktop"),
    $env:LOCALAPPDATA, $env:APPDATA, $env:TEMP
  )
  foreach ($root in $exactRoots) {
    if ($root -and $full -ieq ([System.IO.Path]::GetFullPath($root).TrimEnd("\"))) { throw $reject }
  }
}

# 跨面第二份安装冲突（第二十五批 C，与 ISS ConflictingInstallDir /
# NSI JarvisRejectSecondCopy 同口径）：四安装面共用同一登记集——
# ISS 卸载键 {GUID}_is1 的 InstallLocation（HKCU/HKLM）+ LIUHAO
# GLOBAL\Jarvis 的 InstallDir（NSI 写 HKLM、zip/ISS 写 HKCU）。
# 登记目录存在且与目标不同（含互为子目录）即拒绝：再装一份会覆盖
# 快捷方式/自启/卸载登记，另一份变孤儿。拒绝在停服/清根/复制前，
# 零改动；同目录覆盖升级放行，默认目录先沿用登记位置。
function Test-SameDir([string]$Left, [string]$Right) {
  $l = [System.IO.Path]::GetFullPath($Left).TrimEnd("\")
  $r = [System.IO.Path]::GetFullPath($Right).TrimEnd("\")
  return $l -ieq $r
}

function Get-RegisteredInstallDirs {
  $dirs = @()
  $sources = @(
    @("HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1", "InstallLocation"),
    @("HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1", "InstallLocation"),
    @("HKLM:\Software\LIUHAO GLOBAL\Jarvis", "InstallDir"),
    @("HKCU:\Software\LIUHAO GLOBAL\Jarvis", "InstallDir")
  )
  foreach ($source in $sources) {
    $value = (Get-ItemProperty -Path $source[0] -Name $source[1] -ErrorAction SilentlyContinue).($source[1])
    if ($value) { $dirs += [string]$value }
  }
  return ,$dirs
}

function Get-RegisteredDataDir([string]$ForInstallDir) {
  foreach ($hive in @("HKCU:", "HKLM:")) {
    $key = "$hive\Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1"
    $props = Get-ItemProperty -Path $key -ErrorAction SilentlyContinue
    if ($props -and $props.InstallLocation -and $props.DataDir -and
        (Test-SameDir ([string]$props.InstallLocation) $ForInstallDir)) {
      return [string]$props.DataDir
    }
  }
  return ""
}

function Assert-NoSecondCopy([string]$Target) {
  foreach ($existing in (Get-RegisteredInstallDirs)) {
    if ((Test-Path -LiteralPath $existing -PathType Container) -and
        -not (Test-SameDir $existing $Target)) {
      throw "这台机器上已经安装了贾维斯：$existing。同一台机器只能有一份副本，再装到 $Target 会覆盖快捷方式/自启/卸载登记，另一份会失去卸载入口。未改动任何文件。请二选一：1) 升级/修复：把程序目录改回上面的路径（默认即沿用）；2) 换位置：先卸载现有副本，再安装到 $Target。"
    }
  }
}

Write-Host ""
Write-Host "Jarvis $Version 安装器" -ForegroundColor Cyan
Write-Host "来源目录：$SourceDir"

# -SkipCopy：NSIS 安装器已把文件解压到程序目录时用——跳过复制，
# 程序目录即脚本所在目录（除非显式传 -InstallDir）。
if ($SkipCopy -and -not $PSBoundParameters.ContainsKey('InstallDir')) { $InstallDir = $SourceDir }
# 1. 程序目录：默认 D:\Jarvis；无 D 盘（或不可写）时回退 %LOCALAPPDATA%\Programs\Jarvis
if (-not $InstallDir) {
  # 默认先沿用任一安装面登记的位置（换面升级同目录覆盖，不装第二份）；
  # 登记目录已不存在（卸载残留）不沿用。护栏与冲突检测随后照常执行，
  # 沿用不绕过 Assert-SafeInstallDir。
  foreach ($registered in (Get-RegisteredInstallDirs)) {
    if (Test-Path -LiteralPath $registered -PathType Container) {
      $InstallDir = $registered
      Write-Host "检测到已有安装，沿用程序目录：$InstallDir" -ForegroundColor Yellow
      break
    }
  }
}
if (-not $InstallDir) {
  $dRoot = "D:\Jarvis"
  if (Test-WritableDir "D:\") { $InstallDir = $dRoot }
  else { $InstallDir = Join-Path $env:LOCALAPPDATA "Programs\Jarvis" }
}
# 2. 数据目录：已有 D:\JarvisData 且内有文件时优先沿用（升级不丢数据）；否则默认 D:\JarvisData，无 D 盘时回退
if (-not $DataDir) {
  # 同目录换面升级先沿用已有数据目录：程序目录内 data-dir.txt 标记
  # 优先，其次 ISS 卸载键登记的 DataDir（须指向本程序目录）；都不
  # 存在才走默认。绝不用默认 D:\JarvisData 覆盖自定义数据目录。
  $markerPath = Join-Path $InstallDir "data-dir.txt"
  if (Test-Path -LiteralPath $markerPath -PathType Leaf) {
    $marker = (Get-Content -LiteralPath $markerPath -Raw -Encoding UTF8).Trim()
    if ($marker) {
      $DataDir = $marker
      Write-Host "沿用已有数据目录（data-dir.txt）：$DataDir" -ForegroundColor Yellow
    }
  }
  if (-not $DataDir) {
    $registeredData = Get-RegisteredDataDir $InstallDir
    if ($registeredData) {
      $DataDir = $registeredData
      Write-Host "沿用已有数据目录（注册表 DataDir）：$DataDir" -ForegroundColor Yellow
    }
  }
}
if (-not $DataDir) {
  $dData = "D:\JarvisData"
  if ((Test-Path -LiteralPath $dData) -and @(Get-ChildItem -LiteralPath $dData -Force).Count -gt 0) {
    $DataDir = $dData
    Write-Host "检测到已有数据目录，沿用：$DataDir" -ForegroundColor Yellow
  } elseif (Test-WritableDir "D:\") { $DataDir = $dData }
  else { $DataDir = Join-Path $env:LOCALAPPDATA "Jarvis\data" }
}
Assert-SafeInstallDir $InstallDir
Assert-NoSecondCopy $InstallDir
if (Test-SameOrChildDir $DataDir $InstallDir) { throw "数据目录不能放在程序目录里：$DataDir（程序目录 $InstallDir）。卸载或升级程序目录时会连带影响数据；请用 -DataDir 指定程序目录以外的位置（默认 D:\JarvisData）。" }
if (Test-SameOrChildDir $InstallDir $DataDir) { throw "程序目录不能放在数据目录里：$InstallDir（数据目录 $DataDir）。请选一个专用程序目录（默认 D:\Jarvis）。" }
Write-Host "程序目录：$InstallDir"
Write-Host "数据目录：$DataDir"

# 3. 复制程序文件（跳过安装脚本自身与 zip 包；数据目录绝不动）
# REQUIRED-FILES-LIST-BEGIN（与 src/desktop/diagnostics.py 的 _INSTALL_REQUIRED_ENTRIES 逐项一致；改动须同步四处，见 tests/test_installer_required_files.py）
$RequiredFiles = @(
  "src/__init__.py",
  "src/gateway/__init__.py",
  "src/desktop/__init__.py",
  "config/logging.yaml",
  "Jarvis.bat",
  "runtime/python.exe",
  "runtime/pythonw.exe",
  "scripts/jarvis_desktop.py",
  "console/index.html",
  "ui2-workbench/index.html",
  "START-HERE.txt",
  "sidecar/src/server.ts",
  "go-engine/bin/jarvis-go-engine.exe",
  "runtime-node/node.exe",
  "runtime-node/LICENSE",
  "packaging/dual-engine-manifest.json",
  "compliance/DUAL-ENGINE-SBOM.json"
)
# REQUIRED-FILES-LIST-END

function Test-RequiredFiles([string]$Root) {
  $missing = @()
  foreach ($rel in $RequiredFiles) {
    if (-not (Test-Path -LiteralPath (Join-Path $Root $rel))) { $missing += $rel }
  }
  return ,$missing
}

# 哈希自检：按随包 install-manifest.json（打包时生成，见 packaging/stage_payload.py）
# 逐项比对 $RequiredFiles 的 SHA256。只验"在不在"查不出损坏 / 错版 / 被旧文件
# 顶替；缺失的文件由 Test-RequiredFiles 负责，这里跳过（不重复报）。
# 返回不符项对象数组（.Path / .Expected / .Actual，哈希只打前 12 位）；
# 清单本身缺失 / 损坏 / 未覆盖全部必备项时直接 throw（显性失败，不静默跳过）。
function Test-RequiredFileHashes([string]$Root) {
  $manifestPath = Join-Path $Root "install-manifest.json"
  if (-not (Test-Path -LiteralPath $manifestPath)) {
    throw "安装哈希清单缺失：install-manifest.json 不在安装目录（$Root），无法校验文件哈希。请用同一个安装包重新安装。"
  }
  try {
    $manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
  } catch {
    throw "安装哈希清单损坏：install-manifest.json 无法解析（$($_.Exception.Message)），无法校验文件哈希。请用同一个安装包重新安装。"
  }
  if ($manifest.schema -ne "jarvis.install-manifest/1") {
    throw "安装哈希清单损坏：schema 不是 jarvis.install-manifest/1（实为 $($manifest.schema)），无法校验文件哈希。请用同一个安装包重新安装。"
  }
  if ($manifest.algorithm -ne "sha256") {
    throw "安装哈希清单损坏：算法不是 sha256（实为 $($manifest.algorithm)），无法校验文件哈希。请用同一个安装包重新安装。"
  }
  $expected = @{}
  foreach ($entry in $manifest.files) {
    if (-not $entry.path -or -not $entry.sha256 -or $entry.sha256 -notmatch '^[0-9a-f]{64}$') {
      throw "安装哈希清单损坏：条目非法（$($entry.path) 的 sha256 不是 64 位十六进制），无法校验文件哈希。请用同一个安装包重新安装。"
    }
    if ($expected.ContainsKey($entry.path)) {
      throw "安装哈希清单损坏：存在重复路径 $($entry.path)，无法校验文件哈希。请用同一个安装包重新安装。"
    }
    $expected[$entry.path] = $entry.sha256.ToLower()
  }
  foreach ($rel in $RequiredFiles) {
    if (-not $expected.ContainsKey($rel)) {
      throw "安装哈希清单损坏：未覆盖必备文件 $rel，无法校验文件哈希。请用同一个安装包重新安装。"
    }
  }
  $mismatched = @()
  foreach ($rel in $RequiredFiles) {
    $target = Join-Path $Root $rel
    if (-not (Test-Path -LiteralPath $target)) { continue }
    $actual = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLower()
    if ($actual -ne $expected[$rel]) {
      $mismatched += [pscustomobject]@{
        Path = $rel; Expected = $expected[$rel].Substring(0, 12); Actual = $actual.Substring(0, 12)
      }
    }
  }
  return ,$mismatched
}

if ($SkipCopy) {
  Write-Host "安装器已解压，跳过复制。"
} else {
  # 覆盖复制前先停服（第二十三批 C，同 NSI/ISS 口径）：Jarvis 运行时
  # 钉版 node.exe/go 二进制被锁，清双引擎根/复制撞锁会新旧混跑或半装。
  # 用已装 runtime 调 src.desktop stop（幂等，精确匹配本安装根进程）；
  # 首装无旧 runtime 跳过；停不干净 fail-closed 中止（尚未改动文件）。
  # SkipCopy 面不走这里（NSIS 已在解压前停服）。
  $installedPython = Join-Path $InstallDir "runtime\python.exe"
  if (Test-Path -LiteralPath $installedPython) {
    Write-Host "检测到已有安装，先停止正在运行的贾维斯…"
    Push-Location $InstallDir
    try {
      & $installedPython -m src.desktop stop --root $InstallDir --timeout 10 | Out-Null
      $stopCode = $LASTEXITCODE
    } finally { Pop-Location }
    if ($stopCode -ne 0) {
      throw "正在运行的贾维斯未能停干净（src.desktop stop 返回 $stopCode），继续覆盖会撞锁半装。未改动任何文件；请先退出托盘图标里的贾维斯，再重新运行安装。"
    }
  }
  $copyItems = @(Get-ChildItem -LiteralPath $SourceDir -Force | Where-Object {
    $_.Name -notin @("Install-Jarvis.ps1", "Install-Jarvis.bat") -and $_.Extension -ne ".zip"
  })
  Write-Host "正在复制程序文件…（共 $($copyItems.Count) 项）"
  New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
  # OVERLAY-CLEAR-BEGIN（第二十四批 C，清根集与 ISS [InstallDelete]/NSI 同集）
  # 覆盖复制只写新清单里的文件：新版已删除的旧 TS 核心/旧 Go 二进制/
  # runtime-node 多余件、旧 console\assets 哈希件、ui2-workbench 旧件与
  # config 旧配置不清就会残留与新版混跑，组装门精确集破功。
  # 只在复制面清（SkipCopy 时文件已由 NSIS 解压并清过根）；来源与程序
  # 目录互为子目录时绝不清（那会删掉正要复制的来源本身）。
  if (-not (Test-SameOrChildDir $SourceDir $InstallDir) -and
      -not (Test-SameOrChildDir $InstallDir $SourceDir)) {
    foreach ($clearDir in @(
      "console\assets", "ui2-workbench", "config\production",
      "config\external_anchor", "sidecar", "go-engine", "runtime-node"
    )) {
      $clearPath = Join-Path $InstallDir $clearDir
      if (Test-Path -LiteralPath $clearPath) {
        Remove-Item -LiteralPath $clearPath -Recurse -Force
      }
    }
    foreach ($clearFile in @(
      "config\production.yaml", "config\docker.env", "config\*.lock"
    )) {
      Get-ChildItem -Path (Join-Path $InstallDir $clearFile) -Force -ErrorAction SilentlyContinue |
        Remove-Item -Force
    }
  }
  # OVERLAY-CLEAR-END
  $copied = 0
  foreach ($item in $copyItems) {
    Copy-Item -LiteralPath $item.FullName -Destination $InstallDir -Recurse -Force
    $copied++
    if (($copied % 200 -eq 0) -and ($copied -lt $copyItems.Count)) {
      Write-Host "  已复制 $copied / $($copyItems.Count) 项…"
    }
  }
  Write-Host "复制完成：$copied 项 → $InstallDir"
}

# 4. 装后自检：按必备文件清单逐项核对（存在性 + 哈希）；缺失 / 哈希不符时
#    先重拷一次，仍有问题则报错退出。缺文件绝不等到启动时才暴露
#    （0.8.0 真机首装失败的教训）；只验存在性查不出损坏 / 错版 / 被旧文件
#    顶替，故再按随包 install-manifest.json 逐项比对 SHA256。
Write-Host "正在核对安装文件…（共 $($RequiredFiles.Count) 项）"
$missingFiles = @(Test-RequiredFiles $InstallDir)
if ($missingFiles.Count -gt 0) {
  if (-not $SkipCopy) {
    Write-Host "缺失 $($missingFiles.Count) 个文件，正在从来源目录重拷一次：$($missingFiles -join ', ')" -ForegroundColor Yellow
    foreach ($rel in $missingFiles) {
      $srcFile = Join-Path $SourceDir $rel
      if (Test-Path -LiteralPath $srcFile) {
        $destFile = Join-Path $InstallDir $rel
        New-Item -ItemType Directory -Path (Split-Path -Parent $destFile) -Force | Out-Null
        Copy-Item -LiteralPath $srcFile -Destination $destFile -Force
      }
    }
    $missingFiles = @(Test-RequiredFiles $InstallDir)
  }
}
if ($missingFiles.Count -gt 0) {
  throw "安装后缺失关键文件（共 $($missingFiles.Count) 个）：$($missingFiles -join '；')。请检查杀毒软件隔离区是否隔离了这些文件，恢复后重新安装；或用同一个安装包重新安装。"
}
Write-Host "正在校验文件哈希…（清单 install-manifest.json，共 $($RequiredFiles.Count) 项）"
$mismatchedFiles = @(Test-RequiredFileHashes $InstallDir)
if ($mismatchedFiles.Count -gt 0 -and -not $SkipCopy) {
  $mismatchPaths = @($mismatchedFiles | ForEach-Object { $_.Path })
  Write-Host "哈希不符 $($mismatchedFiles.Count) 个文件，正在从来源目录重拷一次：$($mismatchPaths -join ', ')" -ForegroundColor Yellow
  foreach ($rel in $mismatchPaths) {
    $srcFile = Join-Path $SourceDir $rel
    if (Test-Path -LiteralPath $srcFile) {
      $destFile = Join-Path $InstallDir $rel
      New-Item -ItemType Directory -Path (Split-Path -Parent $destFile) -Force | Out-Null
      Copy-Item -LiteralPath $srcFile -Destination $destFile -Force
    }
  }
  $mismatchedFiles = @(Test-RequiredFileHashes $InstallDir)
}
if ($mismatchedFiles.Count -gt 0) {
  $details = @($mismatchedFiles | ForEach-Object { "$($_.Path)（清单 $($_.Expected)…，实测 $($_.Actual)…）" })
  throw "安装后文件哈希不符（共 $($mismatchedFiles.Count) 个）：$($details -join '；')。文件可能损坏、错版或被旧文件顶替；请检查杀毒软件隔离区是否隔离过这些文件，恢复后用同一个安装包重新安装。"
}
Write-Host "文件核对通过：$($RequiredFiles.Count) 项齐全，哈希逐项比对通过。"

# 覆盖残留清理（第二十四批 C，同 ISS [Run]）：按新包 prune-manifest.json
# 删已剪枝旧件 + config 旧配置。zip 复制面与 NSI -SkipCopy 收尾面共用
# 本段，两面都清；静态清根集已在复制/解压前清过，这里失败不阻断安装
# （同 ISS 忽略退出码），但显性警告不静默，可重跑脚本补清。
$purgeScript = Join-Path $InstallDir "scripts\purge_upgrade_residue.py"
$purgePython = Join-Path $InstallDir "runtime\python.exe"
if ((Test-Path -LiteralPath $purgeScript) -and (Test-Path -LiteralPath $purgePython)) {
  & $purgePython $purgeScript --root $InstallDir | Out-Null
  if ($LASTEXITCODE -ne 0) {
    Write-Host "警告：覆盖残留清理未完全成功（purge_upgrade_residue.py 返回 $LASTEXITCODE），安装继续；可重跑该脚本补清。" -ForegroundColor Yellow
  }
} else {
  Write-Host "警告：覆盖残留清理未完全成功（缺 scripts\purge_upgrade_residue.py 或 runtime\python.exe），安装继续。" -ForegroundColor Yellow
}

# 登记本副本位置到 HKCU（第二十五批 C）：zip 面此前不写注册表，
# 对 ISS/NSI 的第二份检测不可见。只写 InstallDir/Version，不伪造
# 卸载入口（zip 面无卸载器，卸载仍是删程序目录；登记指向已删目录
# 时各面检测按目录不存在忽略）。写失败显性警告，不阻断安装。
try {
  New-Item -Path "HKCU:\Software\LIUHAO GLOBAL\Jarvis" -Force | Out-Null
  Set-ItemProperty -Path "HKCU:\Software\LIUHAO GLOBAL\Jarvis" -Name "InstallDir" -Value $InstallDir
  Set-ItemProperty -Path "HKCU:\Software\LIUHAO GLOBAL\Jarvis" -Name "Version" -Value $Version
} catch {
  Write-Host "警告：写入安装登记失败（$($_.Exception.Message)），安装继续；其它安装包可能检测不到这份副本。" -ForegroundColor Yellow
}

# 5. 写 data-dir.txt（UTF-8 带 BOM，供启动器读取）与安装回执
[System.IO.File]::WriteAllText((Join-Path $InstallDir "data-dir.txt"), $DataDir, (New-Object System.Text.UTF8Encoding($true)))
# 构建溯源三项是打包时参数，由 packaging/inject_installer_version.py 在 staging
# 副本上盖章（rebuild_head/packaging_head 取 git HEAD 短哈希，built_at 取打包日 UTC）。
# 未盖章的副本（如直接从仓库取用）如实记 "unstamped"，不伪造 SHA/日期。
$RebuildHead = "__REBUILD_HEAD__"
$PackagingHead = "__PACKAGING_HEAD__"
$BuiltAt = "__BUILT_AT__"
if ($RebuildHead -like "__*__") { $RebuildHead = "unstamped" }
if ($PackagingHead -like "__*__") { $PackagingHead = "unstamped" }
if ($BuiltAt -like "__*__") { $BuiltAt = "unstamped" }
$info = [ordered]@{
  version = $Version; rebuild_head = $RebuildHead; packaging_head = $PackagingHead
  built_at = $BuiltAt; install_dir = $InstallDir; data_dir = $DataDir
}
($info | ConvertTo-Json) | Out-File -LiteralPath (Join-Path $InstallDir "install-info.json") -Encoding utf8
Write-Host "已写入安装信息：data-dir.txt、install-info.json"

# 6. 快捷方式：目标 runtime\pythonw.exe "scripts\jarvis_desktop.py" app（托盘壳，关窗驻留托盘）
Write-Host "正在创建快捷方式…"
$shell = New-Object -ComObject WScript.Shell
$target = Join-Path $InstallDir "runtime\pythonw.exe"
$args = "`"$InstallDir\scripts\jarvis_desktop.py`" app"
$icon = Join-Path $InstallDir "assets\jarvis.ico"
foreach ($link in @(
  (Join-Path ([Environment]::GetFolderPath("Desktop")) "Jarvis.lnk"),
  (Join-Path ([Environment]::GetFolderPath("Programs")) "Jarvis.lnk")
)) {
  $sc = $shell.CreateShortcut($link)
  $sc.TargetPath = $target; $sc.Arguments = $args; $sc.WorkingDirectory = $InstallDir
  $sc.IconLocation = $icon; $sc.Description = "启动贾维斯（关窗后驻留托盘，服务继续运行）"
  $sc.Save()
  Write-Host "已创建快捷方式：$link"
}

Write-Host ""
Write-Host "安装完成。" -ForegroundColor Green
Write-Host "程序：$InstallDir"
Write-Host "数据：$DataDir（卸载默认保留）"
Write-Host "首次启动会弹出设置向导：数据目录 → 管理员账号 → 模型（可跳过，稍后在控制台设置里配）。"
Write-Host "检查更新：控制台设置里可查；升级包用 src\upgrade（检查 / 下载 / 校验 / 备份 / 应用 / 回滚）。"
if (-not $NoLaunch) {
  Write-Host "正在启动贾维斯…"
  Start-Process -FilePath $target -ArgumentList $args -WorkingDirectory $InstallDir
}
