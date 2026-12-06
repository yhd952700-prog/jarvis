# Jarvis 0.8.0 安装器（Windows）
#
# 用法：解压 Jarvis-0.8.0-win.zip 后，双击 Install-Jarvis.bat（或右键用 PowerShell 运行本文件）。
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
$Version = "0.8.0"
$SourceDir = Split-Path -Parent $MyInvocation.MyCommand.Path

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
if ($SkipCopy) {
  Write-Host "安装器已解压，跳过复制。"
} else {
Write-Host "正在复制程序文件…"
New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
Get-ChildItem -LiteralPath $SourceDir -Force | Where-Object {
  $_.Name -notin @("Install-Jarvis.ps1", "Install-Jarvis.bat") -and $_.Extension -ne ".zip"
} | ForEach-Object {
  Copy-Item -LiteralPath $_.FullName -Destination $InstallDir -Recurse -Force
}
}
foreach ($need in @("runtime\pythonw.exe", "scripts\jarvis_desktop.py", "console\index.html", "START-HERE.txt")) {
  if (-not (Test-Path -LiteralPath (Join-Path $InstallDir $need))) { throw "安装后缺失关键文件：$need" }
}

# 4. 写 data-dir.txt（UTF-8 带 BOM，供启动器读取）与安装回执
[System.IO.File]::WriteAllText((Join-Path $InstallDir "data-dir.txt"), $DataDir, (New-Object System.Text.UTF8Encoding($true)))
$info = [ordered]@{
  version = $Version; rebuild_head = "2ae9707a"; packaging_head = "02b068fb"
  built_at = "2026-12-04"; install_dir = $InstallDir; data_dir = $DataDir
}
($info | ConvertTo-Json) | Out-File -LiteralPath (Join-Path $InstallDir "install-info.json") -Encoding utf8

# 5. 快捷方式：目标 runtime\pythonw.exe "scripts\jarvis_desktop.py" app（托盘壳，关窗驻留托盘）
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
