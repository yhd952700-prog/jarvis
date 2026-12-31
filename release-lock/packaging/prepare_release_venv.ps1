# 创建/更新一个严格按 requirements.txt 安装的独立发布 venv。
# requirements.txt 为发行锁，已正式包含 google extra（google-genai，
# 版本与 uv.lock 对齐，见 packaging/google-extra-constraints.txt）与
# codegraph/context-compression extra（graphifyy/tree-sitter*/headroom
# 9 最小依赖，见 packaging/codegraph-context-extra-constraints.txt）；
# 构建现场禁止再临时 pip install 补装任何包——实装集合必须等于锁，
# 否则 THIRD-PARTY-NOTICES 与现场不一致、合规门禁失败。
# 唯一例外：headroom-ai 本体按裁剪设计不进声明面/发行锁（声明即拉
# litellm 全家桶），本脚本在按锁安装 + pip check 后 --no-deps 钉版
# 0.46.0 装入（钉版真相 packaging/headroom-minimal-requirements.txt，
# SBOM trimmed 登记）；除此之外不得补装。
#
# 目的：随包依赖必须等于受审锁。仓库里的 .venv 同时被开发/测试使用，版本
# 常与锁漂移（例如 protobuf 5.x vs 6.x），不能直接拿它组装 payload。
#
# 用法：
#   powershell -File packaging\prepare_release_venv.ps1
#   powershell -File packaging\prepare_release_venv.ps1 -EnvDir D:\cache\venvs\jarvis-release
#
# 之后构建：
#   powershell -File packaging\build_windows_installer.ps1 `
#       -PythonExe <EnvDir>\Scripts\python.exe
#
# 注意：本脚本只建环境，不构建安装包，也不改动 dist\。

[CmdletBinding()]
param(
    [string]$EnvDir = "",
    [switch]$Recreate
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Requirements = Join-Path $Root "requirements.txt"

if (-not (Test-Path $Requirements)) {
    throw "缺少 requirements.txt：$Requirements"
}
if (-not $EnvDir) {
    $EnvDir = Join-Path $env:LOCALAPPDATA "Jarvis\release-venv"
}

# 与仓库 .venv 使用同一个基础解释器，保证离线运行时版本一致。
function Resolve-BasePython {
    $pyvenv = Join-Path $Root ".venv\pyvenv.cfg"
    if (Test-Path $pyvenv) {
        $match = Select-String -Path $pyvenv -Pattern '^home\s*=\s*(.+)$' | Select-Object -First 1
        if ($match) {
            $candidate = Join-Path $match.Matches[0].Groups[1].Value.Trim() "python.exe"
            if (Test-Path $candidate) { return $candidate }
        }
    }
    $cmd = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    throw "找不到 Python 3.12：请先准备仓库 .venv 或在 PATH 中提供 python.exe。"
}

$BasePython = Resolve-BasePython
$EnvPython = Join-Path $EnvDir "Scripts\python.exe"

if ($Recreate -and (Test-Path $EnvDir)) {
    Write-Host "==> 删除旧环境 $EnvDir" -ForegroundColor Yellow
    Remove-Item -Recurse -Force $EnvDir
}
if (-not (Test-Path $EnvPython)) {
    Write-Host "==> 创建 venv：$EnvDir" -ForegroundColor Cyan
    New-Item -ItemType Directory -Force (Split-Path -Parent $EnvDir) | Out-Null
    & $BasePython -m venv $EnvDir
    if ($LASTEXITCODE -ne 0) { throw "创建 venv 失败（exit $LASTEXITCODE）" }
}

Write-Host "==> 按 requirements.txt 安装（严格等于锁）" -ForegroundColor Cyan
& $EnvPython -m pip install --disable-pip-version-check --no-cache-dir -r $Requirements
if ($LASTEXITCODE -ne 0) {
    throw "按锁安装失败（exit $LASTEXITCODE）。不要降级绕过：先检查冲突链。"
}

Write-Host "==> pip check" -ForegroundColor Cyan
& $EnvPython -m pip check
if ($LASTEXITCODE -ne 0) {
    throw "依赖冲突（见上面的 pip check 输出）。不要降级绕过：先检查冲突链。"
}

# headroom-ai 本体 --no-deps 钉版装入（默认随包，2026-12-22）。
# 必须在 pip check 之后：本体声明硬依赖 litellm 等裁剪掉的包，
# pip check 会把裁剪面报成冲突；锁内集合的完整性已由上面的
# pip check 验完。9 个最小依赖已在发行锁内，此处只装本体。
Write-Host "==> headroom-ai==0.46.0 本体（--no-deps 裁剪式随包）" -ForegroundColor Cyan
& $EnvPython -m pip install --disable-pip-version-check --no-cache-dir --no-deps "headroom-ai==0.46.0"
if ($LASTEXITCODE -ne 0) {
    throw "headroom-ai 本体安装失败（exit $LASTEXITCODE）。"
}

Write-Host ""
Write-Host "发布用 Python：$EnvPython" -ForegroundColor Green
Write-Host "构建时传：-PythonExe `"$EnvPython`""
