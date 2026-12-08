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
# REQUIRED-FILES-LIST-BEGIN（与 src/desktop/diagnostics.py 的 _INSTALL_REQUIRED_ENTRIES 逐项一致；改动须同步三处，见 tests/test_installer_required_files.py）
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
  "START-HERE.txt"
)
# REQUIRED-FILES-LIST-END

function Test-RequiredFiles([string]$Root) {
  $missing = @()
  foreach ($rel in $RequiredFiles) {
    if (-not (Test-Path -LiteralPath (Join-Path $Root $rel))) { $missing += $rel }
  }
  return ,$missing
}

if ($SkipCopy) {
  Write-Host "安装器已解压，跳过复制。"
} else {
  $copyItems = @(Get-ChildItem -LiteralPath $SourceDir -Force | Where-Object {
    $_.Name -notin @("Install-Jarvis.ps1", "Install-Jarvis.bat") -and $_.Extension -ne ".zip"
  })
  Write-Host "正在复制程序文件…（共 $($copyItems.Count) 项）"
  New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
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

# 4. 装后自检：按必备文件清单逐项核对；缺失时先重拷一次，仍缺则报错退出。
#    缺文件绝不等到启动时才暴露（0.8.0 真机首装失败的教训）。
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
Write-Host "文件核对通过：$($RequiredFiles.Count) 项齐全。"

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
