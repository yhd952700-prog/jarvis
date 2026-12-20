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

Write-Host ""
Write-Host "Jarvis $Version 安装器" -ForegroundColor Cyan
Write-Host "来源目录：$SourceDir"

# -SkipCopy：NSIS 安装器已把文件解压到程序目录时用——跳过复制，
# 程序目录即脚本所在目录（除非显式传 -InstallDir）。
if ($SkipCopy -and -not $PSBoundParameters.ContainsKey('InstallDir')) { $InstallDir = $SourceDir }
# 1. 程序目录：默认 D:\Jarvis；无 D 盘（或不可写）时回退 %LOCALAPPDATA%\Programs\Jarvis
if (-not $InstallDir) {
  $dRoot = "D:\Jarvis"
  if (Test-WritableDir "D:\") { $InstallDir = $dRoot }
  else { $InstallDir = Join-Path $env:LOCALAPPDATA "Programs\Jarvis" }
}
# 2. 数据目录：已有 D:\JarvisData 且内有文件时优先沿用（升级不丢数据）；否则默认 D:\JarvisData，无 D 盘时回退
if (-not $DataDir) {
  $dData = "D:\JarvisData"
  if ((Test-Path -LiteralPath $dData) -and @(Get-ChildItem -LiteralPath $dData -Force).Count -gt 0) {
    $DataDir = $dData
    Write-Host "检测到已有数据目录，沿用：$DataDir" -ForegroundColor Yellow
  } elseif (Test-WritableDir "D:\") { $DataDir = $dData }
  else { $DataDir = Join-Path $env:LOCALAPPDATA "Jarvis\data" }
}
if ($InstallDir.TrimEnd("\") -eq $DataDir.TrimEnd("\")) { throw "程序目录与数据目录不能相同：$InstallDir" }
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
  # DUAL-ENGINE-CLEAR-BEGIN（第二十一批 C，同 ISS [InstallDelete]/NSI 清根）
  # 覆盖复制只写新清单里的文件：新版已删除的旧 TS 核心/旧 Go 二进制/
  # runtime-node 多余件不清就会残留与新版混跑，组装门精确集破功。
  # 只在复制面清（SkipCopy 时文件已由 NSIS 解压并清过根）；来源目录
  # 与程序目录相同时绝不清（那会删掉正要复制的来源本身）。
  $sourceFull = [System.IO.Path]::GetFullPath($SourceDir).TrimEnd("\")
  $installFull = [System.IO.Path]::GetFullPath($InstallDir).TrimEnd("\")
  if ($sourceFull -ine $installFull) {
    foreach ($dualRoot in @("sidecar", "go-engine", "runtime-node")) {
      $dualPath = Join-Path $InstallDir $dualRoot
      if (Test-Path -LiteralPath $dualPath) {
        Remove-Item -LiteralPath $dualPath -Recurse -Force
      }
    }
  }
  # DUAL-ENGINE-CLEAR-END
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
