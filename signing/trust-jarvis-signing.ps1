# Jarvis · 贾维斯 —— 独立测试证书工具（内部验证版自签名证书）
#
# 政策（2026-12-15 Hughes 令）：
#   * 普通安装 JARVIS 不再自动/静默向 Trusted Root 导入自签名根证书。
#   * 本工具是唯一导入入口：先显示证书主体/颁发者/用途/有效期/SHA-256 指纹，
#     用户明确确认后，才导入「当前用户」存储（不需要管理员）。
#   * 安装与移除可单独操作：-Action Install / Remove / Status。
#   * 所有权记录：只记录本工具实际新装入的存储；导入前已存在的同一证书
#     记为 preExisting，移除/卸载时绝不删除它。
#   * 包内只有公钥 .cer，签名私钥永不进安装包或仓库。
#
# 用法：
#   powershell -ExecutionPolicy Bypass -File trust-jarvis-signing.ps1 -Action Status
#   powershell -ExecutionPolicy Bypass -File trust-jarvis-signing.ps1 -Action Install
#   powershell -ExecutionPolicy Bypass -File trust-jarvis-signing.ps1 -Action Remove
#   -Yes 跳过交互确认（仅供卸载器清理本工具自己装的证书时使用）。

[CmdletBinding()]
param(
    [ValidateSet("Install", "Remove", "Status")]
    [string]$Action = "Status",
    [string]$CerPath = "",
    [switch]$Yes
)

$ErrorActionPreference = "Stop"
$script:Stores = @("Cert:\CurrentUser\Root", "Cert:\CurrentUser\TrustedPublisher")
$script:StateDir = Join-Path $env:LOCALAPPDATA "Jarvis"
$script:StatePath = Join-Path $script:StateDir "signing-trust-state.json"

function Say([string]$Message, [string]$Color = "Gray") {
    Write-Host $Message -ForegroundColor $Color
}

function Test-Store([string]$StorePath, [string]$Thumbprint) {
    return [bool](Get-ChildItem $StorePath -ErrorAction SilentlyContinue |
        Where-Object { ($_.Thumbprint -replace '\s', '') -eq $Thumbprint })
}

function Read-State {
    if (Test-Path -LiteralPath $script:StatePath) {
        try { return (Get-Content -LiteralPath $script:StatePath -Raw | ConvertFrom-Json) } catch { return $null }
    }
    return $null
}

function Write-State($State) {
    New-Item -ItemType Directory -Path $script:StateDir -Force | Out-Null
    $State | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $script:StatePath -Encoding UTF8
}

function Confirm-Action([string]$Prompt) {
    if ($Yes) { return $true }
    $answer = Read-Host "$Prompt 输入 YES 确认，其它任意输入取消"
    return ($answer -ceq "YES")
}

# ---------------------------------------------------------------- 找证书
if (-not $CerPath) {
    $candidate = Join-Path $PSScriptRoot "Jarvis-CodeSigning.cer"
    if (Test-Path $candidate) { $CerPath = $candidate }
}
if (-not $CerPath -or -not (Test-Path -LiteralPath $CerPath)) {
    Say "找不到公钥证书 Jarvis-CodeSigning.cer（查找位置：$PSScriptRoot）。" "Red"
    exit 1
}
$script:CerPath = (Resolve-Path -LiteralPath $CerPath).Path
try {
    $cert = New-Object System.Security.Cryptography.X509Certificates.X509Certificate2($script:CerPath)
} catch {
    Say "无法读取证书：$($_.Exception.Message)" "Red"
    exit 1
}
if ($cert.HasPrivateKey) {
    Say "拒绝：该文件含私钥。测试证书工具只接受公钥 .cer，私钥不得分发。" "Red"
    exit 1
}
$thumbprint = ($cert.Thumbprint -replace '\s', '').ToUpperInvariant()
$sha256 = [BitConverter]::ToString(
    [System.Security.Cryptography.SHA256]::Create().ComputeHash($cert.RawData)).Replace("-", "")
$eku = @($cert.Extensions | Where-Object { $_.Oid.Value -eq "2.5.29.37" } |
    ForEach-Object { $_.EnhancedKeyUsages | ForEach-Object { "$($_.FriendlyName) ($($_.Value))" } })
$ku = @($cert.Extensions | Where-Object { $_.Oid.Value -eq "2.5.29.15" } |
    ForEach-Object { $_.KeyUsages.ToString() })
$bc = @($cert.Extensions | Where-Object { $_.Oid.Value -eq "2.5.29.19" } |
    ForEach-Object { "CA=$($_.CertificateAuthority)" })

Say ""
Say "==> Jarvis 内部测试证书（自签名，非公开权威 CA）" "Cyan"
Say "  主体        $($cert.Subject)"
Say "  颁发者      $($cert.Issuer)"
Say "  用途 EKU    $($eku -join ', ')"
Say "  用途 KU     $($ku -join ', ')"
Say "  基本约束    $($bc -join ', ')"
Say "  有效期      $($cert.NotBefore.ToString('yyyy-MM-dd HH:mm:ss')) 至 $($cert.NotAfter.ToString('yyyy-MM-dd HH:mm:ss'))"
Say "  SHA-256     $sha256"
Say "  SHA-1 指纹  $thumbprint"
Say "  作用范围    当前 Windows 用户（不需要管理员）"
Say "  目标存储    $($script:Stores -join ' ; ')"
foreach ($store in $script:Stores) {
    Say "  现状 $store  $(if (Test-Store $store $thumbprint) { '已存在' } else { '未安装' })"
}
$state = Read-State
if ($state -and $state.thumbprint -eq $thumbprint) {
    Say "  所有权记录  本工具装入: $(@($state.installedByTool) -join ', ')；此前已存在: $(@($state.preExisting) -join ', ')"
} else {
    Say "  所有权记录  无（本工具未装过，或记录已清理）"
}

if ($Action -eq "Status") { exit 0 }

if ($Action -eq "Install") {
    $preExisting = @($script:Stores | Where-Object { Test-Store $_ $thumbprint })
    $toInstall = @($script:Stores | Where-Object { -not (Test-Store $_ $thumbprint) })
    if ($toInstall.Count -eq 0) {
        Say "证书已在两个存储中存在，不重复导入；所有权不变（不认领既有证书）。" "Yellow"
        exit 0
    }
    if (-not (Confirm-Action "确认把上述自签名测试证书导入当前用户信任存储？")) {
        Say "已取消，未导入任何证书。" "Yellow"
        exit 3
    }
    $installed = @()
    if ($state -and $state.thumbprint -eq $thumbprint) { $installed = @($state.installedByTool) }
    foreach ($store in $toInstall) {
        Import-Certificate -FilePath $script:CerPath -CertStoreLocation $store | Out-Null
        if (-not (Test-Store $store $thumbprint)) { throw "导入 $store 后仍查不到证书。" }
        $installed += $store
        Say "  [已导入] $store" "Green"
    }
    Write-State ([ordered]@{
        thumbprint      = $thumbprint
        sha256          = $sha256
        installedByTool = @($installed | Select-Object -Unique)
        preExisting     = @($preExisting)
        updatedAt       = (Get-Date).ToString("o")
    })
    Say "完成。移除请运行本工具 -Action Remove（只移除本工具装入的存储）。" "Green"
    Say "提醒：自签名无公开信誉，SmartScreen 仍可能提示；请先核对安装包 SHA256。" "Yellow"
    exit 0
}

if ($Action -eq "Remove") {
    if (-not $state -or $state.thumbprint -ne $thumbprint -or @($state.installedByTool).Count -eq 0) {
        Say "没有本工具的所有权记录：不删除任何证书（此前已存在的同一证书受保护）。" "Yellow"
        exit 0
    }
    $owned = @($state.installedByTool | Where-Object { $script:Stores -contains $_ })
    if (-not (Confirm-Action "确认移除本工具装入的测试证书（$($owned -join ', ')）？")) {
        Say "已取消，未移除任何证书。" "Yellow"
        exit 3
    }
    foreach ($store in $owned) {
        Get-ChildItem $store | Where-Object { ($_.Thumbprint -replace '\s', '') -eq $thumbprint } |
            Remove-Item -Force
        Say "  [已移除] $store" "Green"
    }
    if (@($state.preExisting).Count -gt 0) {
        Say "此前已存在的存储未动：$(@($state.preExisting) -join ', ')" "Yellow"
    }
    Remove-Item -LiteralPath $script:StatePath -Force -ErrorAction SilentlyContinue
    Say "完成。" "Green"
    exit 0
}
