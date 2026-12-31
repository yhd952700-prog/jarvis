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
# 卸载：zip 面无卸载器，手动卸载请按 ISS/NSI 卸载器的同序做
#      （第七十二批 C），数据目录默认保留（删程序不会删数据）：
#      1) 先退出托盘里的贾维斯停服（第九十六批 C，同 ISS/NSI
#         卸载器停不干净中止口径）：托盘/网关停不干净时不要
#         继续删程序目录，锁文件残骸会留下能直接登录的残留；
#         先退出托盘确认停干净，再在程序目录里运行
#         runtime\python.exe -m src.desktop autostart disable
#         --root <程序目录> 关闭开机自启（HKCU Run 的 JarvisAIOS
#         值指向程序目录里的 pythonw.exe，不关则每次登录报错）；
#      2) 运行程序目录 signing\移除测试证书.cmd 移除自有测试证书
#         （只删工具自己装入的；工具与所有权记录都在程序目录里，
#         删掉程序目录后就无法再干净移除，证书会一直被信任）；
#         移除后请确认测试证书已移除（工具报告完成，第九十九批 C，
#         同 ISS/NSI 卸载器移除失败中止口径）：移除失败时不要删除
#         程序目录——证书仍被本机信任，先处理失败原因并重试移除
#         成功，再继续第 3 步；
#      3) 先记下程序目录 data-dir.txt 里的数据目录位置（第 6 步
#         要用），再直接删除程序目录；删完请确认程序目录已完全删除
#         （第九十八批 C，同 ISS 残留清单/NSI 删后复核）：目录仍在
#         说明有文件被锁、运行文件与签名工具可能残留，切勿以为
#         已卸载干净，请重启电脑后手动删除该目录（第一百一十九批 C，
#         同 ISS 卸载后程序目录顶层扫描/NSI 整树删后复核：
#         程序目录里清单外运行残留仍在即点名告知，只告知
#         不替用户删清单外文件）；
#      4) 删除桌面与开始菜单里指向已删程序目录的快捷方式：
#         桌面 Jarvis.lnk 与「Jarvis · 贾维斯.lnk」两名（用户
#         桌面与公共桌面）、开始菜单顶层 Jarvis.lnk 与 Jarvis
#         组已知链（用户开始菜单与公共开始菜单，第一百零
#         二批 C，同 ISS/NSI 已知链双位置同删）；删完请
#         确认快捷方式已完全删除（同 ISS 残留清单/NSI 删
#         后复核）：仍
#         有残留说明文件被锁或无权限、死链仍指向已删程序
#         目录，切勿以为已清除，请重启电脑后手动删除以上
#         快捷方式。快捷方式删净后，再删除开始菜单里空的
#         Jarvis 组文件夹（用户开始菜单与公共开始菜单，
#         第一百一十八批 C，同 ISS/NSI 卸载器空组目录复核）；
#         删完请确认空的 Jarvis 组文件夹已完全删除：仍有
#         残留说明文件夹被锁或无权限、空组仍留在开始菜单，
#         切勿以为已清除，请重启电脑后手动删除该空文件夹。
#         组文件夹非空（里面有你自己放的文件）时不要整组
#         删除，只删上面列出的已知快捷方式。再删除登记
#         HKCU\Software\LIUHAO GLOBAL\Jarvis（InstallDir/Version/
#         DataDir 三值）与 HKCU\Environment 的 JARVIS_UPGRADE_*
#         三个升级环境值（ISS/NSI 卸载器会自动删这些）；删完请
#         确认登记已完全删除（第一百零七批 C，同 ISS/NSI 卸载
#         登记残留汇总）：仍有残留说明注册表权限被拒、应用和
#         功能可能留指向已删目录的孤儿入口，切勿以为已清除，
#         请手动删除以上登记；
#         删完请确认升级环境值已完全删除（第一百一十批 C，同
#         ISS/NSI 卸载环境值复核）：仍有残留说明旧备份根与
#         旧信任锚仍生效、新进程仍会继承、重装可能静默指向
#         旧渠道，切勿以为已清除，请手动删除 HKCU\Environment
#         下 JARVIS_UPGRADE_* 三值；
#      5) 数据目录里的 desktop\auto-login.bin（DPAPI 加密的本机
#         免密登录口令）与 desktop\auto-login-consent.json（免密
#         同意记录，及同名 .tmp 残件）也请一并删除，否则保留数据
#         重装会静默恢复免密登录（ISS/NSI 卸载器无条件自动删
#         这一族，第七十一批 C）；删完请确认这一族已完全删除
#         （第一百批 C，同 ISS 残留清单/NSI 删后复核）：仍有
#         残留说明文件被锁、保留数据重装会静默恢复免密登录，
#         切勿以为已清除，请重启电脑后手动删除该族文件；
#         数据目录里的运行痕迹也请一并删除（第一百零一批 C，
#         ISS/NSI 卸载器无条件自动删）：run\instance.json
#         （含 pid 与地址）、config\current_url.txt（上次
#         控制台地址）、.jarvis-startup-probe-*（启动探针）；
#         数据目录就是 %LOCALAPPDATA%\Jarvis\data 时，再删
#         上一级的 logs\bootstrap.log 轮转族（本体/.1/.2/
#         .lock/.rolltmp-*，可能含堆栈与路径）与 desktop.json
#         （上次选中的数据目录）。删完请确认运行痕迹已完全删除
#         （同 ISS 残留清单/NSI 删后复核）：仍有残留说明
#         文件被锁、「上次怎么登录、数据在哪」仍写在磁盘上，
#         切勿以为已清除，请重启电脑后手动删除以上文件；
#      6) 是否同时删除数据目录由你决定（第九十五批 C，同
#         ISS/NSI 卸载询问）：默认保留、重装可继续使用；要
#         干净移除时，先核对第 3 步记下的数据目录确属这份
#         副本（里面有账号库、JWT 签名密钥、模型主密钥与
#         模型 Key 密文），连续两次确认后再整目录删除，
#         删后永久无法恢复。删完请确认数据目录已完全删除
#         （第九十七批 C，同 ISS/NSI 删后复核）：目录仍在说明
#         有文件被锁、密钥/Key 密文可能残留，切勿以为已清除，
#         请重启电脑后手动删除该目录。

[CmdletBinding()]
param(
  [string]$InstallDir = "",
  [string]$DataDir = "",
  # 显式备份根（第五十一批 C，同 ISS /BACKUPS= 最高优先级）：
  # 不给时认构建盖章的备份根，再不给才按数据盘推导。
  [string]$BackupRoot = "",
  [switch]$NoLaunch,
  # 不建桌面快捷方式（第五十五批 C，同 ISS desktopicon 任务取消 /
  # /TASKS=!desktopicon 与 NSI /NODESKTOP）：此前 zip/NSI 面桌面链
  # 无条件创建，用户删掉的桌面链每次升级都被重建、静默部署无从
  # 关闭；开始菜单顶层与 Jarvis 组链不受影响。
  [switch]$NoDesktopShortcut,
  # 不建开始菜单快捷方式（第五十六批 C，同 ISS AllowNoIcons 的
  # /NOICONS 与 NSI /NOSTARTMENU）：此前 zip/NSI 面开始菜单顶层链
  # 与 Jarvis 组链无条件重建，用户在 ISS 面取消开始菜单后换面
  # 覆盖升级即被重建、静默部署无从关闭；桌面链不受影响。
  [switch]$NoStartMenuShortcut,
  [switch]$SkipCopy,
  # NSIS 面已持有产品安装互斥时声明，避免收尾脚本与父安装器自撞。
  [switch]$SetupMutexHeld,
  # 只跑写盘前预检（目录护栏/数据目录解析/路径长/可写/空间/备份根）
  # 后零改动退出：NSIS 面在停服/清根/解压前以 -SkipCopy 调用本模式，
  # 数据目录解析与预检口径与收尾面单一权威，不在 NSIS 里重实现一份。
  [switch]$PreflightOnly
)
$ErrorActionPreference = "Stop"
# 注册表视图（第七十七批 C）：产品 x64-only，ISS 面以 64 位安装模式、
# zip 面以 64 位 PowerShell 登记原生 64 位视图；NSI 面拉起的
# powershell 经 System32 重定向是 32 位，其 HKLM 读写全落
# WOW6432Node，与另两面互相看不见。64 位 OS 上本进程是 32 位时
# 经 Sysnative 自重拉 64 位 PowerShell（转发已绑定参数与退出码），
# 在任何登记读写之前；32 位 OS 不重拉，由环境预检显性拒绝。
if ([Environment]::Is64BitOperatingSystem -and
    -not [Environment]::Is64BitProcess) {
  $sysnativePs = Join-Path $env:SystemRoot "Sysnative\WindowsPowerShell\v1.0\powershell.exe"
  if (Test-Path -LiteralPath $sysnativePs) {
    $forward = @()
    foreach ($bound in $PSBoundParameters.GetEnumerator()) {
      if ($bound.Value -is [System.Management.Automation.SwitchParameter]) {
        if ($bound.Value.IsPresent) { $forward += "-$($bound.Key)" }
      } else {
        $forward += "-$($bound.Key)"
        $forward += [string]$bound.Value
      }
    }
    & $sysnativePs -NoProfile -ExecutionPolicy Bypass -File $MyInvocation.MyCommand.Path @forward
    exit $LASTEXITCODE
  }
}
$SourceDir = Split-Path -LiteralPath $MyInvocation.MyCommand.Path -Parent
# 版本号唯一真源是随包 src/version.py 的 APP_VERSION；读不到就明确失败，
# 绝不静默用旧值装机（此前这里写死 "0.8.0"，与真源 0.6.0 已漂移）。
$VersionPy = Join-Path $SourceDir "src\version.py"
if (-not (Test-Path -LiteralPath $VersionPy)) { throw "找不到版本号唯一真源：$VersionPy" }
$VersionMatch = Select-String -LiteralPath $VersionPy -Pattern '^APP_VERSION\s*=\s*["'']([^"'']+)["'']' | Select-Object -First 1
if (-not $VersionMatch) { throw "无法从 $VersionPy 解析 APP_VERSION（版本号唯一真源缺失）" }
$Version = $VersionMatch.Matches[0].Groups[1].Value
# 备份根优先级（第五十一批 C，同 ISS GetBackupRoot）：显式
# -BackupRoot（/BACKUPS=）> 构建盖章值（-UpgradeBackupRoot 宏）
# > 数据盘推导。此前 zip/NSI 面无此两级，换面覆盖 ISS 自定义
# 备份根安装时会静默改回推导值并覆盖环境登记，旧备份成孤儿。
$script:BackupRootOverride = $BackupRoot
$script:StampedBackupRoot = "__UPGRADE_BACKUP_ROOT__"

# 通配字符字面化（第一百二十七批 C，同 ISS DirNameIssue / NSI 清根
# 登记口径）：[ ] 与反引号是合法 NTFS 目录名字符，ISS/NSI 面 Win32
# 调用字面处理、装成无碍；PowerShell -Path 却把 [1] 当字符类、
# 反引号当转义符，程序/数据/备份目录（或括号用户 profile 的开始
# 菜单组目录）含这些字符时，清根 Get-ChildItem 会匹配兄弟树删其
# config\*.lock 等、本树旧件残留混跑，New-Item 建目录/探写与停服
# Push-Location 解析到兄弟树或失败，安装仍报成功。文件系统 -Path
# 一律先经本助手转义（清根只转义程序目录段，*.lock 本身保留通配），
# Push-Location/Split-Path 用 -LiteralPath；合法括号名不拒绝，存量
# 括号目录安装升级照常。
function ConvertTo-EscapedPath([string]$Path) {
  return [System.Management.Automation.WildcardPattern]::Escape($Path)
}

function Test-WritableDir([string]$Path) {
  try {
    if (-not (Test-Path -LiteralPath $Path)) {
      New-Item -ItemType Directory -Path (ConvertTo-EscapedPath $Path) -Force | Out-Null
    }
    $probe = Join-Path $Path (".jarvis-write-test-" + [Guid]::NewGuid().ToString("N"))
    New-Item -ItemType File -Path (ConvertTo-EscapedPath $probe) -Force | Out-Null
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

# 程序目录危险根三面一致（第一百二十五批 C）：本面 24C 护栏与
# NSI JarvisGuardInstDir 同集，ISS 面此前向导目录页与
# PrepareToInstall 从无此拒绝（/DIR= 盘根/系统树/用户根/
# D:\JarvisData 树全放行、[InstallDelete] 整树清子目录、
# 登记后换面覆盖被本护栏挡死），125C ISS 补
# IsDangerousProgramDir 同集判定，三面同口径。
function Assert-SafeInstallDir([string]$Path) {
  # 相对/盘符相对路径三面一致（第一百二十六批 C，同 ISS 程序/
  # 数据/备份判定、NSI 护栏查第三字符）：此前先做全路径规范化
  # 把 -InstallDir Jarvis / D:Jarvis 按安装 cwd 掩盖成绝对
  # 路径放行，登记却原样相对值，后续升级/卸载按各自 cwd
  # 解析到另一棵树。原始路径须带盘符绝对，先于规范化查。
  if ($Path -notmatch '^[A-Za-z]:\\') {
    throw "不能把 Jarvis 装到这个目录：$Path。程序目录必须是带盘符的绝对路径（默认 D:\Jarvis）；相对路径会按每次运行的工作目录解析，升级/卸载会找到另一棵目录。未改动任何文件。"
  }
  $full = [System.IO.Path]::GetFullPath($Path).TrimEnd("\")
  $reject = "不能把 Jarvis 装到这个目录：$Path。它可能是数据目录（D:\JarvisData）、盘根、系统目录或用户目录根，卸载/覆盖时会递归删除整个目录。请选一个专用目录（默认 D:\Jarvis）；数据目录仍为 D:\JarvisData，不会被删除。"
  if ($full.Length -le 3 -or $full -notmatch '^[A-Za-z]:\\') { throw $reject }
  foreach ($tree in @("D:\JarvisData", $env:SystemRoot, (Join-Path $env:SystemRoot "System32"))) {
    if ($tree -and (Test-SameOrChildDir $full $tree)) { throw $reject }
  }
  # 共享系统根精确同拒（第一百三十八批 C，同 ISS
  # IsDangerousProgramDir、NSI JarvisGuardInstDir）：125C 精确
  # 根集只列 Program Files 与用户目录根，%ProgramData%、
  # profiles 根（USERPROFILE 父目录，通常 C:\Users）与
  # %PUBLIC%（C:\Users\Public）三面全漏——程序目录选共享根
  # 全放行，程序文件散落共享树、清根/卸载递归删其子目录
  # 连带整树。精确相等即拒；专用子目录（ProgramData\Jarvis、
  # Public\Jarvis）照常放行，存量目录不误伤。
  # 旧式 profile 别名根精确同拒（第一百三十九批 C，同 ISS
  # IsDangerousProgramDir、NSI JarvisRejectSharedRootExact）：
  # 138C 拒 profiles 根/Public/ProgramData 本身、125C 拒
  # profile/文档/桌面/APPDATA/LOCALAPPDATA 本身，但 Windows
  # 兼容 junction 别名三面零覆盖——系统盘 Documents and
  # Settings 即 profiles 根、其下 profile 叶名即 USERPROFILE
  # 本身、profiles 根下 Default 是模板 profile（程序文件落
  # 模板会被每个新建用户继承）、Default User 是其 junction
  # 别名、USERPROFILE 下 Application Data/Local Settings
  # （含其 Application Data）/My Documents 即 APPDATA/
  # LOCALAPPDATA/文档。别名根选作程序目录装进别名指向的
  # 共享/用户树，清根/卸载递归删连带整树。精确相等即拒；
  # 专用子目录（Application Data\Jarvis 等）照常放行。
  # 用户内容根精确同拒（第一百四十批 C，同 ISS 两危险根判定、
  # NSI JarvisRejectSharedRootExact）：124C/125C 拒 profile/文档/
  # 桌面/APPDATA/LOCALAPPDATA 本身、138C 拒共享根、139C 拒旧式
  # 别名根，但同类用户内容已知文件夹 Downloads/Pictures/Music/
  # Videos 本身三面零覆盖——选作程序/数据/备份目录，文件散落
  # 下载与媒体整树、账号库与 Key 混进用户内容，卸载删数据把
  # 整棵内容树摆到递归删确认前连带删全部下载与媒体。精确相
  # 等即拒；专用子目录（Downloads\JarvisData 等）照常放行。
  # AppData 容器根精确同拒（第一百四十一批 C，同 ISS 两危险根
  # 判定、NSI JarvisRejectSharedRootExact）：124C/125C 拒 APPDATA
  # （Roaming）/LOCALAPPDATA（Local）本身、138C 拒共享根、139C
  # 拒旧式别名根、140C 拒用户内容根，但二者父容器 USERPROFILE
  # 下 AppData 与其下 LocalLow 三面零覆盖——选作程序目录，程序
  # 文件散落全部应用数据容器、清根/卸载递归删连带全部应用
  # 数据。精确相等即拒；专用子目录（AppData\Jarvis 等）照常
  # 放行。
  # OneDrive 同步根精确同拒（第一百四十二批 C，同 ISS 两危险
  # 根判定、NSI JarvisRejectSharedRootExact）：141C 拒 AppData
  # 容器根、140C 拒用户内容根，但 OneDrive 同步根（OneDrive/
  # OneDriveConsumer/OneDriveCommercial 环境根与 USERPROFILE
  # 下 OneDrive）三面零覆盖——选作程序/数据/备份目录，文件
  # 散落同步根、账号库与 Key 同步上云，卸载递归删整棵同步树
  # 且删除经同步传播到云端与其余设备。环境根缺失为空值不误
  # 拒。精确相等即拒；专用子目录（OneDrive\JarvisData 等）
  # 照常放行。
  # 开始菜单/启动 shell 根与 All Users 别名根精确同拒（第一百四十三批 C，同 ISS 两
  # 危险根判定、NSI JarvisRejectSharedRootExact）：138C 拒 ProgramData 本身、
  # 139C 拒旧式 junction 别名、142C 拒 OneDrive 同步根，但 profiles 根下
  # All Users（junction 即 ProgramData 本身）与 Documents and Settings\All Users
  # 别名拼写、用户/全用户 Start Menu/Programs/Startup 已知文件夹根本身三面
  # 零覆盖——选作程序/数据/备份目录，文件散落开始菜单整树、Startup 下可
  # 执行件每次登录自动运行、账号库与 Key 混进 shell 树，卸载递归删整棵
  # 开始菜单连带全部快捷方式与启动项。精确相等即拒；专用子目录
  # （Programs\Jarvis、All Users\JarvisData 等）照常放行。
  # Public 公共内容根（全用户）精确同拒（第一百四十四批 C，同 ISS 两危险
  # 根判定、NSI JarvisRejectSharedRootExact）：138C 拒 %PUBLIC%
  # 本身、140C 拒用户内容根、143C 拒 common Start Menu，但
  # %PUBLIC% 下 Desktop（全用户桌面）/Documents/Downloads/
  # Pictures/Music/Videos 已知文件夹根本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落全用户共享内容树、账号库与
  # Key 对本机所有用户可读可写，卸载递归删连带删全用户桌面
  # 与共享媒体。精确相等即拒；专用子目录
  # （Public\Documents\JarvisData 等）照常放行。
  # 用户已知文件夹剩余根精确同拒（第一百四十五批 C，同 ISS 两危险
  # 根判定、NSI JarvisRejectSharedRootExact）：124C/125C 拒
  # profile/Documents/Desktop/AppData 根、140C 拒 Downloads/
  # Pictures/Music/Videos、144C 拒 Public 六子根，但 USERPROFILE
  # 下 Contacts/Favorites/Links/Saved Games/Searches/3D Objects
  # 已知文件夹剩余根本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落联系人/收藏夹/存档整树、账号库与 Key 混进用户内容，
  # 卸载递归删连带删全部联系人、收藏夹与游戏存档。精确相等即
  # 拒；专用子目录（Favorites\JarvisData 等）照常放行。
  # shell状态根精确同拒（第一百四十六批 C，同 ISS 两危险根
  # 判定、NSI JarvisRejectSharedRootExact）：143C 拒开始菜单/
  # 启动 shell 根、145C 拒已知文件夹剩余根，但漫游 shell 状态
  # 已知文件夹根 APPDATA\Microsoft\Windows 下 SendTo/Recent/
  # Templates/Network Shortcuts/Printer Shortcuts、APPDATA\
  # Microsoft\Internet Explorer\Quick Launch 与全用户
  # ProgramData\Microsoft\Windows\Templates 本身三面零覆盖
  # ——选作程序/数据/备份目录，文件散落发送到/最近文档/模板/
  # 网络与打印机快捷方式/快速启动整树、账号库与 Key 混进漫游
  # shell 状态，卸载递归删连带删全部最近文档快捷方式、模板、
  # 发送到目标与任务栏固定项。精确相等即拒；专用子目录
  # （SendTo\JarvisData 等）照常放行。
  # 本地shell缓存根精确同拒（第一百四十七批 C，同 ISS 两危险
  # 根判定、NSI JarvisRejectSharedRootExact）：146C 拒漫游 shell
  # 状态根、143C 拒开始菜单根，但本地 shell/浏览器缓存已知文件
  # 夹根 LOCALAPPDATA\Microsoft\Windows 下 INetCache/INetCookies/
  # History/WebCache/Explorer/Temporary Internet Files 与漫游
  # APPDATA\Microsoft\Windows\Cookies 本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落浏览器缓存/历史/cookies/缩略图
  # 缓存整树、账号库与 Key 落在磁盘清理与缓存清除例行清空的树
  # 里，卸载递归删连带删全部浏览历史、cookies 与缓存。精确相等
  # 即拒；专用子目录（INetCache\JarvisData 等）照常放行。
  # per-user应用容器根精确同拒（第一百五十批 C，同 ISS 两危险
  # 根判定、NSI JarvisRejectSharedRootExact）：147C 拒本地
  # shell 缓存根、124C/125C 拒 LOCALAPPDATA 本身，但其下
  # per-user 应用容器根 Programs（per-user 版 Program
  # Files、默认回退程序目录的父目录）/Packages（MSIX/UWP
  # per-user 包数据容器）/Microsoft\WindowsApps（应用执行
  # 别名根）本身三面零覆盖——选作程序/数据/备份目录，文件散
  # 落全部 per-user 应用与 Store 包数据整树，卸载递归删连带
  # 全部 per-user 程序与包数据。精确相等即拒；专用子目录
  # （Programs\Jarvis 默认回退、Packages\JarvisData 等）
  # 照常放行。LOCALAPPDATA 缺失为空值不误拒。
  # Microsoft厂商容器根精确同拒（第一百五十一批 C，同 ISS 两
  # 危险根判定、NSI JarvisRejectSharedRootExact）：历批拒厂商
  # 容器下的 shell 根（开始菜单143C、shell状态146C、本地
  # shell缓存147C、WindowsApps150C）与 AppData/ProgramData
  # 容器本身，但 Microsoft厂商容器根 %APPDATA%\Microsoft
  # （漫游）/%LOCALAPPDATA%\Microsoft（本地）/
  # %ProgramData%\Microsoft（全用户）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落 Office/Teams/Edge/shell
  # 状态等全部 Microsoft 应用数据整树，卸载递归删连带删
  # 全部。精确相等即拒；专用子目录（Microsoft\JarvisData）
  # 照常放行。环境变量缺失为空值不误拒。
  # Windows凭据密钥库根精确同拒（第一百五十二批 C，同 ISS 两
  # 危险根判定、NSI JarvisRejectSharedRootExact）：151C 拒
  # Microsoft厂商容器根本身，但其下凭据密钥库根
  # %APPDATA%\Microsoft\Credentials 与
  # %LOCALAPPDATA%\Microsoft\Credentials（凭据管理器）、
  # %APPDATA%\Microsoft\Protect（DPAPI 主密钥）、
  # %APPDATA%\Microsoft\Crypto 与
  # %ProgramData%\Microsoft\Crypto（RSA/DSS 用户与机器
  # 密钥）、%LOCALAPPDATA%\Microsoft\Vault 与
  # %ProgramData%\Microsoft\Vault（Windows Vault）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落凭据/
  # 密钥库，卸载递归删连带删全部保存凭据、DPAPI 主密钥与
  # 机器密钥，加密数据再无恢复路径。精确相等即拒；专用
  # 子目录（Credentials\JarvisData）照常放行。环境变量
  # 缺失为空值不误拒。
  # 证书/CNG密钥库根精确同拒（第一百五十三批 C，同 ISS 两
  # 危险根判定、NSI JarvisRejectSharedRootExact）：152C 拒
  # 凭据密钥库根七处，但证书库根
  # %APPDATA%\Microsoft\SystemCertificates、
  # %LOCALAPPDATA%\Microsoft\SystemCertificates、
  # %ProgramData%\Microsoft\SystemCertificates 与 CNG 用户
  # 密钥根 %LOCALAPPDATA%\Microsoft\Crypto（152C 只覆盖
  # Roaming/ProgramData Crypto，漏 Local 变体）本身三面
  # 零覆盖——选作程序/数据/备份目录，文件散落证书/CNG
  # 密钥库，卸载递归删连带删用户/机器证书与 CNG 私钥，
  # 签名/加密数据再无恢复。精确相等即拒；专用子目录
  # （SystemCertificates\JarvisData）照常放行。环境变量
  # 缺失为空值不误拒。
  # 安装包缓存根精确同拒（第一百五十四批 C，同 ISS 两危险
  # 根判定、NSI JarvisRejectSharedRootExact）：153C 拒证书/
  # CNG 密钥库根，但 Burn/WiX 安装包缓存根
  # %ProgramData%\Package Cache（全用户）与
  # %LOCALAPPDATA%\Package Cache（per-user）本身三面
  # 零覆盖——选作程序/数据/备份目录，文件散落缓存整树，
  # 卸载递归删连带删全部 Burn 应用修复/修改/卸载所需的
  # 缓存安装包，无关应用修复卸载随之断裂。精确相等即拒；
  # 专用子目录（Package Cache\JarvisData）照常放行。
  # 环境变量缺失为空值不误拒。
  # 崩溃转储根精确同拒（第一百五十五批 C，同 ISS 两危险
  # 根判定、NSI JarvisRejectSharedRootExact）：154C 拒安装
  # 包缓存根，但崩溃转储/错误报告根
  # %LOCALAPPDATA%\CrashDumps（per-user 应用崩溃转储）、
  # %LOCALAPPDATA%\Microsoft\Windows\WER（per-user 错误
  # 报告）与 %ProgramData%\Microsoft\Windows\WER（全用户
  # 错误报告）本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落进程内存转储与错误报告整树，磁盘清理/WER
  # 清理例行处置，卸载递归删连带删全部转储与报告。精确
  # 相等即拒；专用子目录（CrashDumps\JarvisData、
  # WER\JarvisData）与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 身份令牌缓存根精确同拒（第一百五十六批 C，同 ISS 两危险
  # 根判定、NSI JarvisRejectSharedRootExact）：155C 拒崩溃
  # 转储根、152C/153C 拒凭据/证书/CNG 密钥库根，但身份
  # 令牌缓存根 %LOCALAPPDATA%\Microsoft\TokenBroker（WAM
  # 令牌代理缓存）、%LOCALAPPDATA%\Microsoft\IdentityCache
  # （Azure AD 身份缓存）与 %LOCALAPPDATA%\Microsoft\OneAuth
  # （OneAuth 账号缓存）本身三面零覆盖——选作程序/数据/
  # 备份目录，文件散落登录令牌缓存整树，卸载递归删连带删
  # 全部 Microsoft/工作账号登录令牌与身份缓存，全应用被迫
  # 重新登录。精确相等即拒；专用子目录
  # （TokenBroker\JarvisData、OneAuth\JarvisData）与普通
  # 同名目录照常放行。环境变量缺失为空值不误拒。
  # 全用户系统服务数据根精确同拒（第一百五十七批 C，同 ISS
  # 两危险根判定、NSI JarvisRejectSharedRootExact）：156C
  # 拒身份令牌缓存根、152C/153C 拒凭据/证书/CNG 密钥库
  # 根，但全用户系统服务数据根 %ProgramData%\Microsoft\Ngc
  # （Windows Hello PIN 容器）、%ProgramData%\Microsoft\
  # Windows Defender（Defender 定义/隔离区）与
  # %ProgramData%\Microsoft\Search（Windows 搜索索引）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件散落
  # 系统服务数据整树，卸载递归删连带删 Hello PIN 容器、
  # Defender 隔离区与搜索索引，PIN 登录失效、隔离样本
  # 丢失。精确相等即拒；专用子目录
  # （Ngc\JarvisData、Search\JarvisData）与普通同名目录
  # 照常放行。环境变量缺失为空值不误拒。
  # Windows更新编排/下载队列根精确同拒（第一百五十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 157C 拒 Ngc/Defender/Search 全用户服务数据根，但
  # Windows更新编排/下载队列根 %ProgramData%\USOShared
  # （更新编排共享状态/日志）、%ProgramData%\USOPrivate
  # （更新存储 UpdateStore）与 %ProgramData%\Microsoft\
  # Network\Downloader（BITS 后台传输队列 qmgr）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落更新
  # 状态整树，卸载递归删连带删更新编排状态、已下载更新
  # 存储与 BITS 传输队列，Windows 更新与后台下载断裂。
  # 精确相等即拒；专用子目录（USOShared\JarvisData、
  # Downloader\JarvisData）与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 网络连接配置文件根精确同拒（第一百五十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 158C 拒更新编排/下载队列根，但网络连接配置文件根
  # %ProgramData%\Microsoft\Wlansvc（WLAN 自动配置保存的
  # Wi-Fi 配置文件）、%ProgramData%\Microsoft\WwanSvc
  # （移动宽带配置文件）、%ProgramData%\Microsoft\Network\
  # Connections（全用户 RAS/VPN 电话簿 Pbk）与 %APPDATA%\
  # Microsoft\Network\Connections（当前用户 RAS/VPN 电话簿）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件散落网络
  # 配置文件整树，卸载递归删连带删全部保存的 Wi-Fi/移动
  # 宽带配置文件与 RAS/VPN 电话簿，网络连接断裂。精确相等
  # 即拒；专用子目录（Wlansvc\JarvisData、Connections\
  # JarvisData）与普通同名目录照常放行。环境变量缺失为
  # 空值不误拒。
  # 系统状态数据库根精确同拒（第一百六十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 159C 拒网络连接配置文件根，但系统状态数据库根
  # %ProgramData%\Microsoft\Windows\AppRepository（应用
  # 部署 StateRepository）、%ProgramData%\Microsoft\Windows\
  # CapabilityAccessManager（隐私能力授权同意数据库）、
  # %LOCALAPPDATA%\Microsoft\Windows\CloudStore（shell/
  # 设置 CloudStore）与 %LOCALAPPDATA%\
  # ConnectedDevicesPlatform（活动历史/CDP 缓存）本身三面
  # 零覆盖——选作程序/数据/备份目录，文件散落系统状态
  # 数据库整树，卸载递归删连带删应用部署状态、能力授权
  # 记录、shell 设置状态与活动历史，Store/应用部署与隐私
  # 授权状态断裂。精确相等即拒；专用子目录
  # （AppRepository\JarvisData、CloudStore\JarvisData）与
  # 普通同名目录照常放行。环境变量缺失为空值不误拒。
  # 系统交付与安全状态根精确同拒（第一百六十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 160C 拒系统状态数据库根，但系统交付与安全状态根
  # %ProgramData%\Microsoft\Windows\DeliveryOptimization
  # （传递优化更新缓存）、%ProgramData%\Microsoft\
  # Provisioning（配置包）、%ProgramData%\Microsoft\
  # Diagnosis（诊断数据/DiagTrack ETL 日志）与
  # %ProgramData%\Microsoft\Windows Security（Windows
  # 安全中心状态）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落系统交付与安全状态整树，卸载递归删
  # 连带删更新交付缓存、已应用配置包、诊断数据与安全
  # 中心状态，更新交付、设备配置与安全状态断裂。精确
  # 相等即拒；专用子目录（DeliveryOptimization\
  # JarvisData、Windows Security\JarvisData）与普通同名
  # 目录照常放行。环境变量缺失为空值不误拒。
  # 系统策略与设备状态根精确同拒（第一百六十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 161C 拒系统交付与安全状态根，但系统策略与设备状态根
  # %ProgramData%\Microsoft\Group Policy（已应用组策略
  # 缓存）、%ProgramData%\Microsoft\Windows\Maps（离线
  # 地图）、%ProgramData%\Microsoft\Windows\
  # DeviceMetadataStore（设备元数据包）与 %ProgramData%\
  # Microsoft\Windows\Hyper-V（Hyper-V 虚拟机配置）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落系统
  # 策略与设备状态整树，卸载递归删连带删已应用策略、
  # 离线地图、设备元数据与虚拟机配置，策略应用、地图、
  # 设备呈现与虚拟化断裂。精确相等即拒；专用子目录
  # （Group Policy\JarvisData、Hyper-V\JarvisData）与普通
  # 同名目录照常放行。环境变量缺失为空值不误拒。
  # 系统容器与外壳内容根精确同拒（第一百六十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 162C 拒系统策略与设备状态根，但系统容器与外壳内容根
  # %ProgramData%\Microsoft\Windows\Containers（Windows
  # 容器与 Sandbox 基础镜像/状态）、%ProgramData%\Microsoft\
  # Windows\GameExplorer（游戏资源管理器元数据/封面）、
  # %ProgramData%\Microsoft\Windows\Ringtones（系统铃声）
  # 与 %ProgramData%\Microsoft\Windows\RetailDemo（零售
  # 演示内容/状态）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落系统容器与外壳内容整树，卸载递归删连带
  # 删容器镜像/状态、游戏元数据、系统铃声与零售演示内容，
  # 容器/Sandbox、游戏资源管理器、铃声与零售演示状态断裂。
  # 精确相等即拒；专用子目录（Containers\JarvisData、
  # Ringtones\JarvisData）与普通同名目录照常放行。环境变量
  # 缺失为空值不误拒。
  # 每用户外壳状态根精确同拒（第一百六十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 163C 拒系统容器与外壳内容根，但每用户外壳状态根
  # %LOCALAPPDATA%\Microsoft\Windows\Fonts（每用户字体）、
  # %LOCALAPPDATA%\Microsoft\Windows\Notifications（通知
  # 数据库）、%LOCALAPPDATA%\Microsoft\Windows\Clipboard
  # （剪贴板历史）与 %LOCALAPPDATA%\Microsoft\Windows\
  # Themes（每用户主题）本身三面零覆盖——选作程序/数据/
  # 备份目录，文件散落每用户外壳状态整树，卸载递归删连带
  # 删每用户字体、通知历史、剪贴板历史与主题，字体、通知、
  # 剪贴板与主题状态断裂。精确相等即拒；专用子目录
  # （Fonts\JarvisData、Themes\JarvisData）与普通同名目录
  # 照常放行。环境变量缺失为空值不误拒。
  # 每用户外壳库与账户同步根精确同拒（第一百六十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 164C 拒每用户外壳状态根，但每用户外壳库与账户同步根
  # %APPDATA%\Microsoft\Windows\Libraries（库定义）、
  # %APPDATA%\Microsoft\Windows\AccountPictures（账户
  # 头像）、%LOCALAPPDATA%\Microsoft\Windows\SettingSync
  # （设置同步状态）与 %LOCALAPPDATA%\Microsoft\Windows\
  # Application Shortcuts（应用快捷方式）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落每用户外壳库与账户
  # 同步整树，卸载递归删连带删库定义、账户头像、设置同步
  # 状态与应用快捷方式，库、头像、同步与快捷方式状态
  # 断裂。精确相等即拒；专用子目录（Libraries\JarvisData、
  # SettingSync\JarvisData）与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 浏览器配置文件根精确同拒（第一百六十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 165C 拒每用户外壳库与账户同步根，但浏览器配置文件根
  # %LOCALAPPDATA%\Microsoft\Edge\User Data（Edge 全部
  # 配置文件）、%LOCALAPPDATA%\Google\Chrome\User Data
  # （Chrome 全部配置文件）、%APPDATA%\Mozilla\Firefox\
  # Profiles（Firefox 漫游配置文件）与 %LOCALAPPDATA%\
  # Mozilla\Firefox\Profiles（Firefox 本地缓存配置文件）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件散落
  # 浏览器配置文件整树，卸载递归删连带删全部浏览器配置
  # 文件、保存的密码、历史与会话，浏览器状态断裂。
  # 精确相等即拒；专用子目录（User Data\JarvisData、
  # Profiles\JarvisData）与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 邮件客户端配置文件根精确同拒（第一百六十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 166C 拒浏览器配置文件根，但邮件客户端配置文件根
  # %APPDATA%\Microsoft\Outlook（Outlook 漫游配置文件与
  # 签名/规则）、%LOCALAPPDATA%\Microsoft\Outlook
  # （Outlook 本地 OST/PST 数据文件）、%APPDATA%\
  # Thunderbird\Profiles（Thunderbird 漫游配置文件）与
  # %LOCALAPPDATA%\Thunderbird\Profiles（Thunderbird
  # 本地缓存配置文件）本身三面零覆盖——选作程序/数据/
  # 备份目录，文件散落邮件配置文件整树，卸载递归删连带
  # 删全部邮件账户配置、本地邮件数据与地址簿，邮件状态
  # 断裂。精确相等即拒；专用子目录（Outlook\JarvisData、
  # Profiles\JarvisData）与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 即时通讯/协作客户端配置文件根精确同拒（第一百六十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 167C 拒邮件客户端配置文件根，但即时通讯/协作客户端
  # 配置文件根 %APPDATA%\Microsoft\Teams（Teams 经典版
  # 漫游配置文件与本地缓存）、%APPDATA%\Slack（Slack
  # 工作区配置与缓存）、%APPDATA%\discord（Discord 账户
  # 配置与缓存）与 %APPDATA%\Zoom（Zoom 会议配置与录制
  # 设置）本身三面零覆盖——选作程序/数据/备份目录，文件
  # 散落协作客户端配置文件整树，卸载递归删连带删全部协作
  # 账户配置、聊天缓存与会议设置，协作状态断裂。精确相等
  # 即拒；专用子目录（Teams\JarvisData、Slack\JarvisData）
  # 与普通同名目录照常放行。环境变量缺失为空值不误拒。
  # 开发工具/IDE 配置文件根精确同拒（第一百六十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 168C 拒即时通讯/协作客户端配置文件根，但开发工具/IDE
  # 配置文件根 %APPDATA%\Code（VS Code 用户设置、工作区
  # 存储与扩展状态）、%APPDATA%\Cursor（Cursor 编辑器
  # 配置文件与工作区状态）、%APPDATA%\JetBrains（JetBrains
  # IDE 漫游配置）与 %LOCALAPPDATA%\JetBrains（JetBrains
  # 本地缓存与索引）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落开发工具/IDE 配置文件整树，卸载递归删
  # 连带删全部编辑器/IDE 配置文件、工作区状态与索引，
  # 开发环境断裂。精确相等即拒；专用子目录（Code\JarvisData、
  # JetBrains\JarvisData）与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 密码管理器保险库根精确同拒（第一百七十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 169C 拒开发工具/IDE 配置文件根，但密码管理器保险库
  # 根 %LOCALAPPDATA%\1Password（1Password 本地保险库
  # 数据库）、%APPDATA%\1Password（1Password 应用
  # 设置）、%APPDATA%\Bitwarden（Bitwarden data.json
  # 保险库）与 %APPDATA%\KeePassXC（KeePassXC 配置与
  # 最近数据库/密钥文件引用）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落密码管理器保险库整树，
  # 卸载递归删连带删本地保险库与解锁配置，凭据再无
  # 恢复。精确相等即拒；专用子目录（1Password\JarvisData、
  # Bitwarden\JarvisData）与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 开发凭证根精确同拒（第一百七十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 170C 拒密码管理器保险库根，但开发/运维凭证根
  # %USERPROFILE%\.ssh（OpenSSH 私钥/config/known_hosts）、
  # %APPDATA%\gnupg（GnuPG/Gpg4win 私钥与信任库）、
  # %USERPROFILE%\.aws（AWS config/credentials）与
  # %USERPROFILE%\.kube（kubeconfig 集群凭证/token）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落凭证
  # 整树，卸载递归删连带删 SSH/GPG 私钥与云/集群凭证，
  # 再无恢复。精确相等即拒；专用子目录（.ssh\JarvisData、
  # gnupg\JarvisData）与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 云/容器凭证根精确同拒（第一百七十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 171C 拒开发凭证根，但云/容器凭证根
  # %USERPROFILE%\.azure（Azure CLI 账户配置/MSAL
  # token 缓存/服务主体条目）、%APPDATA%\gcloud
  # （Google Cloud CLI 配置/凭据/ADC）、
  # %USERPROFILE%\.docker（Docker config.json 镜像
  # 仓库认证与凭据助手设置）与 %APPDATA%\terraform.d
  # （Terraform credentials.tfrc.json HCP/Terraform
  # Enterprise token 与插件）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落凭证整树，卸载递归
  # 删连带删云/仓库/基础设施 token，再无恢复。精确
  # 相等即拒；专用子目录（.azure\JarvisData、
  # gcloud\JarvisData）与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 包注册表凭证根精确同拒（第一百七十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 172C 拒云/容器凭证根，但包注册表凭证根
  # %APPDATA%\GitHub CLI（gh hosts.yml/config.yml
  # 账户与 token 条目）、%USERPROFILE%\.cargo
  # （Cargo credentials.toml 注册表 token 与 bin）、
  # %USERPROFILE%\.m2（Maven settings.xml 服务器
  # 凭证/settings-security.xml 主密码/本地仓库）与
  # %APPDATA%\NuGet（NuGet.Config 包源凭证）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落
  # 凭证整树，卸载递归删连带删注册表/GitHub token，
  # 再无恢复。精确相等即拒；专用子目录
  # （GitHub CLI\JarvisData、.cargo\JarvisData）与
  # 普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 开发工具链家目录根精确同拒（第一百七十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 173C 拒包注册表凭证根，但开发工具链家目录根
  # %USERPROFILE%\.gradle（Gradle gradle.properties
  # 凭证/签名属性、wrapper 发行版、缓存与 daemon）、
  # %USERPROFILE%\.nuget（NuGet 全局包文件夹 packages/
  # http-cache，与 173C 的 %APPDATA%\NuGet 配置根不同）、
  # %USERPROFILE%\.rustup（rustup 工具链与
  # settings.toml，与 .cargo 不同）与
  # %USERPROFILE%\.android（adbkey 私钥、
  # debug.keystore 与 AVD）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落工具链整树，卸载递归
  # 删连带删工具链、签名/adb 密钥与凭证属性，再无
  # 恢复。精确相等即拒；专用子目录
  # （.gradle\JarvisData、.android\JarvisData）与
  # 普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 运行时版本管理根精确同拒（第一百七十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 174C 拒开发工具链家目录根，但运行时版本管理根
  # %USERPROFILE%\.bun（Bun bin 与 install/cache
  # 全局包）、%LOCALAPPDATA%\Volta（Volta Windows
  # 家目录：tools/image 的 Node/npm/yarn 工具链、
  # bin shims 与用户默认工具链，与 Unix 的 .volta
  # 不同）、%USERPROFILE%\.pyenv（pyenv-win 的
  # pyenv-win/versions Python 安装与 bin/shims）与
  # %USERPROFILE%\.dotnet（tools 全局工具与用户级
  # .NET 状态）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落运行时整树，卸载递归删连带删
  # 运行时、shims 与全局工具，再无恢复。精确相等
  # 即拒；专用子目录（.bun\JarvisData、
  # Volta\JarvisData）与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 包管理器全局家目录根精确同拒（第一百七十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 175C 拒运行时版本管理根，但包管理器全局家目录根
  # %APPDATA%\Composer（Composer Windows 家目录：
  # auth.json 仓库凭证、全局 config 与 vendor/bin）、
  # %APPDATA%\npm（npm Windows 全局 prefix：
  # node_modules 全局包与命令 shims）、
  # %LOCALAPPDATA%\pnpm（PNPM_HOME：pnpm 本体、
  # 全局包、shims 与 store）与 %USERPROFILE%\.gem
  # （RubyGems credentials API key 与用户 gems）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落
  # 全局包整树，卸载递归删连带删全局包、shims 与
  # 注册表凭证，再无恢复。精确相等即拒；专用子目录
  # （Composer\JarvisData、pnpm\JarvisData）与
  # 普通同名目录照常放行。
  # AI助手与本地模型家目录根精确同拒（第一百七十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 176C 拒包管理器全局家目录根，但 AI 助手与本地模型
  # 家目录根 %USERPROFILE%\.claude（Claude Code 家目录：
  # settings、会话历史、skills/plugins 与登录状态）、
  # %USERPROFILE%\.codex（Codex 家目录：config.toml、
  # auth.json 凭证、history 与 logs）、
  # %USERPROFILE%\.cursor（Cursor 用户家目录：扩展与
  # MCP 配置）与 %USERPROFILE%\.ollama（Ollama 家目录：
  # 已下载本地模型 blobs 与 manifests）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删登录状态、会话历史、扩展与数 GB 已下载模型，
  # 再无恢复。精确相等即拒；专用子目录
  # （.claude\JarvisData、.ollama\JarvisData）与
  # 普通同名目录照常放行。
  # 编辑器扩展家目录根精确同拒（第一百七十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 177C 拒 AI 助手与本地模型家目录根，但编辑器扩展
  # 家目录根 %USERPROFILE%\.vscode（VS Code 用户
  # 家目录：已装扩展）、%USERPROFILE%\.windsurf
  # （Windsurf 用户家目录：扩展）、
  # %USERPROFILE%\.trae（Trae 用户家目录：扩展）与
  # %USERPROFILE%\.eclipse（Eclipse 用户家目录：
  # p2 pool 与 plugins）本身三面零覆盖——选作程序/
  # 数据/备份目录，文件散落整树，卸载递归删连带删
  # 全部已装扩展与插件，再无恢复。精确相等即拒；
  # 专用子目录（.vscode\JarvisData、
  # .eclipse\JarvisData）与普通同名目录照常放行。
  # 跨平台工具家目录根精确同拒（第一百七十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 178C 拒编辑器扩展家目录根，但跨平台工具
  # 家目录根 %USERPROFILE%\.config（多款跨平台
  # CLI/终端工具的配置根）、%USERPROFILE%\.local
  # （本地数据/状态/bin 根）、
  # %USERPROFILE%\.cache（跨平台工具缓存根）与
  # %USERPROFILE%\.deno（Deno 家目录：bin 与
  # 模块缓存）本身三面零覆盖——选作程序/
  # 数据/备份目录，文件散落整树，卸载递归删连带删
  # 全部跨平台工具配置、本地数据、缓存与 Deno
  # 运行时/模块缓存，再无恢复。精确相等即拒；
  # 专用子目录（.config\JarvisData、
  # .deno\JarvisData）与普通同名目录照常放行。
  # 基础设施工具家目录根精确同拒（第一百八十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 179C 拒跨平台工具家目录根，但基础设施工具
  # 家目录根 %USERPROFILE%\.minikube（本地
  # Kubernetes 集群/证书/配置）、
  # %USERPROFILE%\.vagrant.d（Vagrant boxes/
  # 密钥/机器状态）、%USERPROFILE%\.ansible
  # （Ansible roles/collections/配置）与
  # %USERPROFILE%\.terraform.d（Terraform 插件
  # 缓存与凭证文件）本身三面零覆盖——选作程序/
  # 数据/备份目录，文件散落整树，卸载递归删连带删
  # 本地集群、虚拟机镜像与状态、自动化资产、插件
  # 缓存与凭证，再无恢复。精确相等即拒；
  # 专用子目录（.minikube\JarvisData、
  # .terraform.d\JarvisData）与普通同名目录照常放行。
  # 部署平台工具家目录根精确同拒（第一百八十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 180C 拒基础设施工具家目录根，但部署平台工具
  # 家目录根 %USERPROFILE%\.pulumi（Pulumi 凭证/
  # stack 状态/插件）、%USERPROFILE%\.fly（Fly.io
  # CLI 配置与登录态）、%USERPROFILE%\.wrangler
  # （Cloudflare Wrangler 配置/登录态/缓存）与
  # %USERPROFILE%\.supabase（Supabase CLI 配置与
  # 访问令牌）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删部署凭证、
  # stack 状态、平台配置与缓存，再无恢复。精确相等
  # 即拒；专用子目录（.pulumi\JarvisData、
  # .supabase\JarvisData）与普通同名目录照常放行。
  # 云厂商 CLI 凭证根精确同拒（第一百八十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 181C 拒部署平台工具家目录根，但云厂商 CLI 凭证根
  # %USERPROFILE%\.oci（Oracle Cloud CLI 配置与 API
  # 签名私钥）、%USERPROFILE%\.aliyun（Alibaba Cloud
  # CLI config.json AccessKey）、%USERPROFILE%\.tccli
  # （Tencent Cloud CLI default.credential
  # SecretId/SecretKey）与 %USERPROFILE%\.hcloud
  # （Huawei Cloud KooCLI config.json 加密 AK/SK）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删云厂商凭证与 CLI
  # 配置，再无恢复。精确相等即拒；专用子目录
  # （.oci\JarvisData、.hcloud\JarvisData）与普通
  # 同名目录照常放行。
  # AI 编程助手家目录根精确同拒（第一百八十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 182C 拒云厂商 CLI 凭证根，但 AI 编程助手家目录根
  # %USERPROFILE%\.gemini（Gemini CLI settings.json、
  # oauth_creds.json 与 .env API Key）、
  # %USERPROFILE%\.continue（Continue config.yaml 与
  # .env secrets）、%USERPROFILE%\.codeium（Codeium /
  # Windsurf windsurf\mcp_config.json 与登录状态）与
  # %USERPROFILE%\.augment（Augment Auggie CLI
  # settings.json 与 session.json 登录会话）本身三面
  # 零覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删 AI 助手凭证与配置，再无恢复。
  # 精确相等即拒；专用子目录（.gemini\JarvisData、
  # .augment\JarvisData）与普通同名目录照常放行。
  # 同步与远程接入配置根精确同拒（第一百八十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 183C 拒 AI 编程助手家目录根，但同步与远程接入配置根
  # %USERPROFILE%\OpenVPN（OpenVPN GUI 每用户
  # config\*.ovpn 与证书/密钥）、
  # %LOCALAPPDATA%\Syncthing（config.xml 与
  # cert.pem/key.pem 设备身份）、%APPDATA%\rclone
  # （rclone.conf 云存储令牌/密码）与 %APPDATA%\kopia
  # （repository.config 备份仓库连接配置）本身三面
  # 零覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删 VPN、同步、云存储与备份凭证
  # 与配置，再无恢复。精确相等即拒；专用子目录
  # （OpenVPN\JarvisData、kopia\JarvisData）与普通
  # 同名目录照常放行。
  # 笔记与学习数据根精确同拒（第一百八十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 184C 拒同步与远程接入配置根，但笔记与学习数据根
  # %APPDATA%\obsidian（Obsidian 全局设置与 vault
  # 清单 obsidian.json）、%USERPROFILE%\.config\
  # joplin-desktop（Joplin profile，database.sqlite
  # 全部笔记与 resources 附件）、%USERPROFILE%\.logseq
  # （Logseq 插件与设置）与 %APPDATA%\Anki2（Anki
  # collection 牌组、媒体与备份）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删笔记、学习牌组与应用配置，再无恢复。精确
  # 相等即拒；专用子目录（obsidian\JarvisData、
  # Anki2\JarvisData）与普通同名目录照常放行。
  # 设计与创作工具数据根精确同拒（第一百八十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 185C 拒笔记与学习数据根，但设计与创作工具数据根
  # %APPDATA%\GIMP（GIMP 各版本配置、笔刷、脚本与
  # 插件）、%APPDATA%\inkscape（Inkscape 偏好、扩展
  # 与模板）、%APPDATA%\krita（Krita 资源库：笔刷、
  # 预设与 resourcecache.sqlite）与 %APPDATA%\Blender
  # Foundation（Blender 各版本配置、脚本、预设与
  # startup/userpref blend 文件）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删创作工具配置、笔刷、预设与扩展，再无恢复。
  # 精确相等即拒；专用子目录（GIMP\JarvisData、
  # krita\JarvisData）与普通同名目录照常放行。
  # 音视频工具数据根精确同拒（第一百八十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 186C 拒设计与创作工具数据根，但音视频工具数据根
  # %APPDATA%\audacity（Audacity audacity.cfg、
  # pluginregistry/pluginsettings 与 Plug-Ins）、
  # %APPDATA%\obs-studio（OBS Studio 配置档、场景
  # 集合、plugin_config 与日志）、%APPDATA%\HandBrake
  # （HandBrake 配置数据与自定义预设）与
  # %APPDATA%\vlc（VLC vlcrc 偏好、热键与
  # vlc-qt-interface.ini）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删音视频工具配置、配置档、场景、预设与
  # 插件，再无恢复。精确相等即拒；专用子目录
  # （audacity\JarvisData、obs-studio\JarvisData）
  # 与普通同名目录照常放行。
  # 文档与阅读工具数据根精确同拒（第一百八十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 187C 拒音视频工具数据根，但文档与阅读工具数据根
  # %APPDATA%\LibreOffice（LibreOffice 4\user 配置档：
  # 扩展、自定义词典与模板）、%APPDATA%\Adobe（Adobe
  # 各产品偏好与 Acrobat DC 自定义图章）、
  # %LOCALAPPDATA%\SumatraPDF（SumatraPDF-settings.txt
  # 设置与缩略图缓存，亦为每用户默认安装目录）与
  # %APPDATA%\Zotero（Zotero\Profiles 配置档偏好与
  # 扩展）本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删文档与阅读工具
  # 配置档、偏好、图章与扩展，再无恢复。精确相等
  # 即拒；专用子目录（LibreOffice\JarvisData、
  # SumatraPDF\JarvisData）与普通同名目录照常放行。
  # 笔记与写作工具数据根精确同拒（第一百八十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 188C 拒文档与阅读工具数据根，但笔记与写作工具数据根
  # %APPDATA%\Notion（Notion 桌面版会话、离线缓存与
  # 偏好）、%APPDATA%\Evernote（Evernote 本地笔记
  # 数据库）、%APPDATA%\Typora（Typora settings.toml
  # 设置、themes 主题、templates 模板与 snippets）与
  # %APPDATA%\calibre（calibre 配置目录：
  # customize.py.json、gui.json 与 plugins 插件）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删笔记与写作工具本地数据库、
  # 会话、设置、主题、模板与插件，再无恢复。精确相等
  # 即拒；专用子目录（Notion\JarvisData、
  # calibre\JarvisData）与普通同名目录照常放行。
  # 通讯与媒体工具数据根精确同拒（第一百九十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 189C 拒笔记与写作工具数据根，但通讯与媒体工具数据根
  # %APPDATA%\Telegram Desktop（Telegram Desktop
  # tdata 会话、缓存与设置）、%APPDATA%\Signal
  # （Signal 本地消息数据库、附件与配置）、
  # %APPDATA%\Element（Element 会话、加密存储与
  # 偏好）与 %APPDATA%\Spotify（Spotify prefs、
  # 缓存与本地状态）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删通讯与媒体工具
  # 会话、本地数据库、附件、设置与缓存，再无恢复。精确
  # 相等即拒；专用子目录（Telegram Desktop\JarvisData、
  # Spotify\JarvisData）与普通同名目录照常放行。
  # 下载客户端数据根精确同拒（第一百九十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 190C 拒通讯与媒体工具数据根，但下载客户端数据根
  # %APPDATA%\qBittorrent（qBittorrent.ini 设置与
  # RSS）、%APPDATA%\uTorrent（settings.dat、
  # resume.dat、dht.dat、rss.dat 与已载 .torrent
  # 文件）、%APPDATA%\BitTorrent（settings.dat、
  # resume.dat、dht.dat 与 rss.dat）与
  # %APPDATA%\deluge（core.conf、auth、state 内
  # .torrent 文件与 plugins）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删连带
  # 删下载客户端设置、续传状态、种子元数据与插件，
  # 再无恢复。精确相等即拒；专用子目录
  # （qBittorrent\JarvisData、deluge\JarvisData）与
  # 普通同名目录照常放行。
  # 媒体播放器数据根精确同拒（第一百九十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 191C 拒下载客户端数据根，但媒体播放器数据根
  # %APPDATA%\foobar2000（配置、播放列表与媒体库）、
  # %APPDATA%\Kodi（userdata 设置、插件与数据库）、
  # %APPDATA%\mpv（mpv.conf 与续播记录）与
  # %APPDATA%\AIMP（设置与播放列表）本身三面零
  # 覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删媒体播放器设置、播放列表、
  # 媒体库数据与续播状态，再无恢复。精确相等即拒；
  # 专用子目录（foobar2000\JarvisData、Kodi\JarvisData）
  # 与普通同名目录照常放行。
  # 文件管理器数据根精确同拒（第一百九十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 192C 拒媒体播放器数据根，但文件管理器数据根
  # %APPDATA%\GHISLER（Total Commander 配置与插件设置）、
  # %APPDATA%\XYplorer（配置、目录与会话状态）、
  # %APPDATA%\doublecmd（Double Commander 配置与历史）与
  # %APPDATA%\GPSoftware（Directory Opus 配置树）本身三面零
  # 覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删文件管理器设置、目录、历史与
  # 会话状态，再无恢复。精确相等即拒；
  # 专用子目录（GHISLER\JarvisData、XYplorer\JarvisData）
  # 与普通同名目录照常放行。
  # 压缩工具数据根精确同拒（第一百九十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 193C 拒文件管理器数据根，但压缩工具数据根
  # %APPDATA%\WinRAR（配置、主题与注册密钥）、
  # %APPDATA%\PeaZip（配置与书签）、
  # %APPDATA%\Bandizip（配置与历史）与
  # %APPDATA%\IZArc（配置与收藏）本身三面零
  # 覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删压缩工具设置、书签、历史与
  # 注册数据，再无恢复。精确相等即拒；
  # 专用子目录（WinRAR\JarvisData、PeaZip\JarvisData）
  # 与普通同名目录照常放行。
  # 桌面效率工具数据根精确同拒（第一百九十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 194C 拒压缩工具数据根，但桌面效率工具数据根
  # %APPDATA%\Everything（搜索索引与配置）、
  # %APPDATA%\Listary（启动器配置与历史）、
  # %APPDATA%\Ditto（剪贴板历史数据库）与
  # %APPDATA%\Greenshot（截图配置与历史）本身三面零
  # 覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删搜索索引、启动器与截图历史及
  # 剪贴板历史数据库，再无恢复。精确相等即拒；
  # 专用子目录（Everything\JarvisData、Listary\JarvisData）
  # 与普通同名目录照常放行。
  # 远程连接工具数据根精确同拒（第一百九十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 195C 拒桌面效率工具数据根，但远程连接工具数据根
  # %APPDATA%\FileZilla（站点管理器条目、最近服务器
  # 与设置）、%APPDATA%\Cyberduck（书签、历史与连接
  # 配置）、%APPDATA%\mRemoteNG（连接树 confCons.xml
  # 与已存凭据）与 %APPDATA%\Termius（主机、密钥、
  # 身份与片段库）本身三面零覆盖——选作程序/数据/
  # 备份目录，文件散落整树，卸载递归删连带删已存
  # 站点、书签、连接树与主机密钥库，再无恢复。
  # 精确相等即拒；专用子目录（FileZilla\JarvisData、
  # Cyberduck\JarvisData）与普通同名目录照常放行。
  # 切片工具数据根精确同拒（第一百九十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 196C 拒远程连接工具数据根，但切片工具数据根
  # %APPDATA%\PrusaSlicer（打印机、耗材与打印预设
  # 及快照）、%APPDATA%\BambuStudio（用户预设与
  # BambuStudio.conf）、%APPDATA%\OrcaSlicer（用户
  # 预设与 OrcaSlicer.conf）与 %APPDATA%\cura
  # （UltiMaker Cura 按版本配置、材料与质量预设）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删调校好的打印机、耗材
  # 与工艺预设，再无恢复。精确相等即拒；专用子目录
  # （PrusaSlicer\JarvisData、BambuStudio\JarvisData）
  # 与普通同名目录照常放行。
  # 音频制作工具数据根精确同拒（第一百九十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 197C 拒切片工具数据根，但音频制作工具数据根
  # %APPDATA%\REAPER（配置、FX 链、键位与模板）、
  # %APPDATA%\Ableton（Live 各版本偏好、模板与撤销
  # 历史）、%APPDATA%\Steinberg（Cubase 等程序设置
  # 与预设）与 %APPDATA%\PreSonus（Studio One 各版本
  # 设置与许可）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删调校好的
  # 音频/MIDI 设置、预设与模板，再无恢复。精确相等
  # 即拒；专用子目录（REAPER\JarvisData、
  # Ableton\JarvisData）与普通同名目录照常放行。
  # 工程设计工具数据根精确同拒（第一百九十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 198C 拒音频制作工具数据根，但工程设计工具数据根
  # %APPDATA%\FreeCAD（user.cfg/system.cfg、宏与
  # 工作台）、%APPDATA%\QGIS（QGIS3 用户配置档、
  # 插件、模板与处理模型）、%APPDATA%\SketchUp
  # （各版本模板、材质、样式、组件与插件）与
  # %APPDATA%\kicad（各版本设置与全局符号/封装
  # 库表）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删调校好的
  # 设计设置、配置档、模板与库表，再无恢复。精确
  # 相等即拒；专用子目录（FreeCAD\JarvisData、
  # QGIS\JarvisData）与普通同名目录照常放行。
  # 数据库工具数据根精确同拒（第二百批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 199C 拒工程设计工具数据根，但数据库工具数据根
  # %APPDATA%\DBeaverData（DBeaver 工作区：项目连接
  # 配置、脚本、图与驱动）、%APPDATA%\pgAdmin
  # （pgadmin4.db 服务器登记/设置与日志）、
  # %APPDATA%\MongoDB Compass（收藏连接、查询历史
  # 与保存聚合）与 %APPDATA%\HeidiSQL（tabs.ini
  # 标签恢复、Backups 与 Sessionlogs）本身三面零
  # 覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删数据库连接配置、脚本与查询
  # 历史，再无恢复。精确相等即拒；专用子目录
  # （DBeaverData\JarvisData、pgAdmin\JarvisData）
  # 与普通同名目录照常放行。
  # API 测试工具数据根精确同拒（第二百零一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 200C 拒数据库工具数据根，但 API 测试工具数据根
  # %APPDATA%\Postman（集合、工作区与请求历史）、
  # %APPDATA%\Insomnia（工作区、请求集合与环境配置）、
  # %APPDATA%\Apifox（项目、接口集合与环境配置）与
  # %APPDATA%\Bruno（集合偏好、请求历史与环境配置）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删接口集合、环境配置与
  # 请求历史，再无恢复。精确相等即拒；专用子目录
  # （Postman\JarvisData、Insomnia\JarvisData）
  # 与普通同名目录照常放行。
  # 文本编辑器工具数据根精确同拒（第二百零二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 201C 拒 API 测试工具数据根，但文本编辑器工具数据根
  # %APPDATA%\Notepad++（配置、插件与未保存会话备份）、
  # %APPDATA%\Sublime Text（设置、包与会话状态）、
  # %APPDATA%\Atom（配置、包与项目状态）与
  # %APPDATA%\Brackets（扩展、偏好与项目状态）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删编辑器配置、插件扩展
  # 与未保存会话备份，再无恢复。精确相等即拒；专用
  # 子目录（Notepad++\JarvisData、Atom\JarvisData）
  # 与普通同名目录照常放行。
  # 远程桌面工具数据根精确同拒（第二百零三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 202C 拒文本编辑器工具数据根，但远程桌面工具数据根
  # %APPDATA%\AnyDesk（身份、地址簿与会话设置）、
  # %APPDATA%\TeamViewer（伙伴列表、连接日志与设置）、
  # %APPDATA%\RustDesk（配置、地址簿与会话状态）与
  # %APPDATA%\Splashtop（账号/设备与连接设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删远程身份、地址簿
  # 与会话设置，再无恢复。精确相等即拒；专用
  # 子目录（AnyDesk\JarvisData、RustDesk\JarvisData）
  # 与普通同名目录照常放行。
  # 密码保险库数据根精确同拒（第二百零四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 203C 拒远程桌面工具数据根，但密码保险库数据根
  # %APPDATA%\LastPass（保险库缓存、账号与会话状态）、
  # %APPDATA%\Dashlane（保险库数据、设备注册与设置）、
  # %APPDATA%\NordPass（保险库数据与账号设置）与
  # %APPDATA%\RoboForm（密码卡、身份与设置）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删保险库缓存、账号
  # 状态与设置，再无恢复。精确相等即拒；专用
  # 子目录（LastPass\JarvisData、NordPass\JarvisData）
  # 与普通同名目录照常放行。
  # 加密货币钱包数据根精确同拒（第二百零五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 204C 拒密码保险库数据根，但加密货币钱包数据根
  # %APPDATA%\Exodus（加密钱包、资产与账号状态）、
  # %APPDATA%\Electrum（钱包文件、密钥与设置）、
  # %APPDATA%\Ledger Live（账户、设备与设置）与
  # %APPDATA%\Sparrow（钱包、密钥库与设置）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删钱包文件、密钥
  # 与账户状态，再无恢复。精确相等即拒；专用
  # 子目录（Exodus\JarvisData、Electrum\JarvisData）
  # 与普通同名目录照常放行。
  # VPN客户端数据根精确同拒（第二百零六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 205C 拒加密货币钱包数据根，但 VPN 客户端数据根
  # %LOCALAPPDATA%\Mullvad VPN（守护进程设置与
  # gui_settings.json）、%LOCALAPPDATA%\NordVPN
  # （应用缓存、账号与设置状态）、
  # %LOCALAPPDATA%\ProtonVPN（应用日志、会话与
  # 设置）与 %LOCALAPPDATA%\ExpressVPN（应用
  # 日志、账号与设置状态）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载
  # 递归删连带删 VPN 账号、会话与设置状态，再无
  # 恢复。精确相等即拒；专用子目录
  # （Mullvad VPN\JarvisData、NordVPN\JarvisData）
  # 与普通同名目录照常放行。
  # 云同步客户端数据根精确同拒（第二百零七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 206C 拒 VPN 客户端数据根，但云同步客户端数据根
  # %LOCALAPPDATA%\Dropbox（info.json 账号/host
  # 与同步实例状态）、%LOCALAPPDATA%\Google\DriveFS
  # （账号缓存、离线文件与 lost_and_found）、
  # %LOCALAPPDATA%\Box\Box（data 同步库、cache
  # 离线缓存与 logs）与
  # %LOCALAPPDATA%\Mega Limited\MEGAsync（同步
  # 状态库与加密配置）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删同步账号、实例与离线文件状态，再无
  # 恢复。精确相等即拒；专用子目录
  # （Dropbox\JarvisData、Google\DriveFS\JarvisData）
  # 与普通同名目录照常放行。
  # 备份客户端数据根精确同拒（第二百零八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 207C 拒云同步客户端数据根，但备份客户端数据根
  # %ProgramData%\Backblaze（bzdata 设置、文件清单
  # 与恢复状态）、%ProgramData%\Acronis（各服务
  # 日志、镜像与 InstallationCache）、
  # %ProgramData%\Veeam（Endpoint 作业配置、日志
  # 与 CBT 状态）与 %ProgramData%\CrashPlan
  # （.identity 身份文件、cache 文件/版本清单与
  # 日志）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删备份
  # 作业、身份、目录清单与恢复状态，再无恢复。
  # 精确相等即拒；专用子目录
  # （Backblaze\JarvisData、Veeam\JarvisData）
  # 与普通同名目录照常放行。
  # 端点安全客户端数据根精确同拒（第二百零九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 208C 拒备份客户端数据根，但端点安全客户端数据根
  # %ProgramData%\Malwarebytes（MBAMService 与
  # MBAMInstallerService 全局应用数据）、
  # %ProgramData%\Kaspersky Lab（trace/dump、
  # 报告与 QB 隔离备份）、%ProgramData%\Sophos
  # （Endpoint Defense 取证快照与 AutoUpdate
  # 仓库）与 %ProgramData%\AVAST Software
  # （Avast 扫描报告与日志）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载
  # 递归删连带删防护状态、隔离、报告与更新
  # 数据，再无恢复。精确相等即拒；专用子目录
  # （Malwarebytes\JarvisData、Sophos\JarvisData）
  # 游戏存档与世界数据根精确同拒（第二百一十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 209C 拒端点安全客户端数据根，但游戏存档与世界
  # 数据根 %APPDATA%\.minecraft（Minecraft 世界
  # 存档、资源包与截图）、%APPDATA%\Factorio
  # （存档、模组与配置）、%APPDATA%\StardewValley
  # （农场存档）与 %APPDATA%\Ryujinx（模拟器
  # 存档、固件密钥与配置）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删世界、存档与模组，再无恢复。精确相等
  # 即拒；专用子目录（.minecraft\JarvisData、
  # Factorio\JarvisData）与普通同名目录照常放行。
  # 财务记账客户端数据根精确同拒（第二百一十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 210C 拒游戏存档与世界数据根，但财务记账客户端
  # 数据根 %APPDATA%\GnuCash（用户数据、已存报表与
  # 配置）、%APPDATA%\Quicken（应用数据）、
  # %ProgramData%\Intuit（QuickBooks 版本与公司文件
  # 目录）与 %ProgramData%\Sage（Sage 50 Accounts
  # 数据）本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删账本、公司文件与
  # 记账状态，再无恢复。精确相等即拒；专用子目录
  # （GnuCash\JarvisData、Intuit\JarvisData）与普通
  # 同名目录照常放行。
  # 图片查看与管理工具数据根精确同拒（第二百一十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 211C 拒财务记账客户端数据根，但图片查看与管理
  # 工具数据根 %APPDATA%\IrfanView（i_view32.ini
  # 设置与最近文件）、%APPDATA%\XnViewMP（xnview.ini
  # 设置、快捷键与目录数据库）、%APPDATA%\FastStone
  # （FSIV 设置与历史数据库）与 %APPDATA%\digikam
  # （内部配置与下载模型）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删查看器设置、目录与历史数据库，再无恢复。
  # 精确相等即拒；专用子目录（IrfanView\JarvisData、
  # XnViewMP\JarvisData）与普通同名目录照常放行。
  # 虚拟化与模拟器数据根精确同拒（第二百一十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 212C 拒图片查看与管理工具数据根，但虚拟化与
  # 模拟器数据根 %USERPROFILE%\.VirtualBox
  # （VirtualBox.xml 全局设置与已注册虚拟机清单）、
  # %APPDATA%\VMware（preferences.ini 偏好与清单）、
  # %ProgramData%\BlueStacks_nxt（Engine 实例
  # Data.vhdx 与 bluestacks.conf）与
  # %LOCALAPPDATA%\Genymobile（Genymotion 用户
  # 目录虚拟设备与日志）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删虚拟机与模拟器注册、偏好与实例磁盘，
  # 再无恢复。精确相等即拒；专用子目录
  # （.VirtualBox\JarvisData、VMware\JarvisData）与
  # 普通同名目录照常放行。
  # 与普通同名目录照常放行。
  # 截图工具数据根精确同拒（第二百一十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 213C 拒虚拟化与模拟器数据根，但截图工具数据根
  # %USERPROFILE%\Documents\ShareX
  # （ApplicationConfig/HotkeysConfig 设置与截图
  # 历史）、%APPDATA%\flameshot（flameshot.ini
  # 配置）、%LOCALAPPDATA%\TechSmith（Snagit
  # 用户设置与 DataStore 自动保存捕获）与
  # %APPDATA%\PicPick（picpick.ini 设置）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删截图设置、历史与自动
  # 保存捕获，再无恢复。精确相等即拒；专用子目录
  # （ShareX\JarvisData、flameshot\JarvisData）与
  # 普通同名目录照常放行。
  # PDF 阅读与编辑工具数据根精确同拒（第二百一十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 214C 拒截图工具数据根，但 PDF 阅读与编辑工具
  # 数据根 %APPDATA%\Foxit Software（Foxit PDF
  # Reader/Editor 预定义文本与设置）、
  # %APPDATA%\PDF-XChange（用户数据、印章与
  # 脚本）、%APPDATA%\Nitro（Nitro PDF Creator
  # 数据）与 %LOCALAPPDATA%\PDF24（Toolbox
  # WebView2 用户数据与崩溃转储）本身三面零覆盖
  # ——选作程序/数据/备份目录，文件散落整树，卸载
  # 递归删连带删 PDF 工具设置、印章、脚本与
  # Toolbox 数据，再无恢复。精确相等即拒；专用
  # 子目录（Foxit Software\JarvisData、
  # PDF-XChange\JarvisData）与普通同名目录照常
  # 放行。
  # 游戏启动器数据根精确同拒（第二百一十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 215C 拒 PDF 工具数据根，但游戏启动器数据根
  # %LOCALAPPDATA%\EpicGamesLauncher（Epic Games
  # Launcher 的 Saved 配置、日志与 webcache）、
  # %LOCALAPPDATA%\Battle.net（Battle.net 应用
  # 本地数据与缓存）、%LOCALAPPDATA%\Ubisoft Game
  # Launcher（Ubisoft Connect 缓存、设置与日志）
  # 与 %LOCALAPPDATA%\GOG.com（GOG Galaxy 的
  # storage、设置、数据库与 webcache）本身三面
  # 零覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删启动器设置、库状态与本地数据，
  # 再无恢复。精确相等即拒；专用子目录
  # （EpicGamesLauncher\JarvisData、Ubisoft Game
  # Launcher\JarvisData）与普通同名目录照常放行。
  # 科教创作工具数据根精确同拒（第二百一十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 216C 拒游戏启动器数据根，但科教创作工具数据根
  # %LOCALAPPDATA%\OpenSCAD（用户配置与模板、
  # 配色）、%LOCALAPPDATA%\MuseScore（MuseScore4
  # 工作区、扩展与本地乐谱副本）、
  # %APPDATA%\Stellarium（config.ini 与用户数据、
  # 脚本）与 %APPDATA%\GeoGebra（Classic 6 设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删工具设置、工作区与
  # 用户数据，再无恢复。精确相等即拒；专用子目录
  # （OpenSCAD\JarvisData、Stellarium\JarvisData）
  # 与普通同名目录照常放行。
  # 视频剪辑工具数据根精确同拒（第二百一十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 217C 拒科教创作工具数据根，但视频剪辑工具数据根
  # %LOCALAPPDATA%\kdenlive（素材库与特效模板）、
  # %APPDATA%\LosslessCut（设置、快捷键、日志与
  # 缓存）、%LOCALAPPDATA%\CapCut（User Data 草稿
  # 项目与缓存）与 %LOCALAPPDATA%\Meltytech
  # （Shotcut 日志、缓存与预设）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载递归
  # 删连带删编辑器设置、素材库、预设与草稿项目，
  # 再无恢复。精确相等即拒；专用子目录
  # （kdenlive\JarvisData、LosslessCut\JarvisData）
  # 与普通同名目录照常放行。
  # RAW 照片编辑工具数据根精确同拒（第二百一十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 218C 拒视频剪辑工具数据根，但 RAW 照片编辑工具
  # 数据根 %LOCALAPPDATA%\darktable（配置与图库
  # 数据库）、%LOCALAPPDATA%\RawTherapee（设置与
  # 自定义处理配置文件）、%LOCALAPPDATA%\CaptureOne
  # （预设、工作区与目录备份）与
  # %LOCALAPPDATA%\DxO（PhotoLab 预设、光学模块与
  # 用户配置）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删编辑器配置、
  # 图库数据库、预设与备份，再无恢复。精确相等即拒；
  # 专用子目录（darktable\JarvisData、
  # RawTherapee\JarvisData）与普通同名目录照常放行。
  # 思维导图与图表工具数据根精确同拒（第二百二十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 219C 拒 RAW 照片编辑工具数据根，但思维导图与图表
  # 工具数据根 %APPDATA%\draw.io（桌面版用户数据：
  # config.json、编辑器配置与设置、Local Storage、插件
  # 与备份）、%APPDATA%\Freeplane（按版本用户目录：
  # auto.properties 设置与快捷键、脚本与日志）、
  # %APPDATA%\yWorks\yEd（settings.xml、realizers.xml
  # 与用户调色板）与 %LOCALAPPDATA%\TheBrain
  # （MetaDB 元数据库、偏好与日志）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删图表与思维导图工具设置、脚本、调色板与元
  # 数据库，再无恢复。精确相等即拒；专用子目录
  # （draw.io\JarvisData、yWorks\yEd\JarvisData）与
  # 普通同名目录照常放行。
  # 翻译工具数据根精确同拒（第二百二十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 220C 拒思维导图与图表工具数据根，但翻译工具
  # 数据根 %APPDATA%\OmegaT（配置目录：omegat.prefs
  # 偏好、filters.xml、脚本与插件）、%APPDATA%\MemoQ
  # （偏好、停靠布局、忽略列表与 Log 日志）、
  # %APPDATA%\Trados（Trados Studio 用户设置、用户
  # 配置文件与插件）与 %APPDATA%\Virtaal（设置、
  # tm.db 翻译记忆库与未保存恢复副本）本身三面零
  # 覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删翻译工具设置、翻译记忆、配置
  # 文件与插件，再无恢复。精确相等即拒；专用子目录
  # （OmegaT\JarvisData、Trados\JarvisData）与
  # 普通同名目录照常放行。
  # 家谱工具数据根精确同拒（第二百二十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 221C 拒翻译工具数据根，但家谱工具数据根
  # %APPDATA%\RootsMagic（RootsMagicUser.xml 程序
  # 设置、文件夹设置与最近列表）、%APPDATA%\Calico Pie
  # （Family Historian 设置）、%APPDATA%\Incline
  # Software（Ancestral Quest ancquest.ini 设置）与
  # %LOCALAPPDATA%\gramps（Gramps 用户目录：
  # gramps.ini 偏好、grampsdb 家谱数据库与插件）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删家谱工具设置、数据库与
  # 插件，再无恢复。精确相等即拒；专用子目录
  # （RootsMagic\JarvisData、gramps\JarvisData）与
  # 普通同名目录照常放行。
  # 文献管理工具数据根精确同拒（第二百二十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 222C 拒家谱工具数据根，但文献管理工具数据根
  # %APPDATA%\EndNote（EndNote 偏好、Searches 保存
  # 检索与 Logs）、%APPDATA%\Swiss Academic Software
  # （Citavi StartupSettings 用户数据目录指针）、
  # %LOCALAPPDATA%\Mendeley Ltd（Mendeley Desktop
  # 文库数据库与 Downloaded PDF）与
  # %LOCALAPPDATA%\org.jabref（JabRef 备份、Lucene
  # 全文索引与 ssl 存储）本身三面零覆盖——选作程序/
  # 数据/备份目录，文件散落整树，卸载递归删连带删
  # 文献管理工具设置、文库与备份，再无恢复。精确
  # 相等即拒；专用子目录（EndNote\JarvisData、
  # org.jabref\JarvisData）与普通同名目录照常放行。
  # 任务项目管理工具数据根精确同拒（第二百二十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 223C 拒文献管理工具数据根，但任务项目管理工具
  # 数据根 %APPDATA%\Todoist（Todoist 桌面应用数据
  # 与离线缓存）、%APPDATA%\Asana（Asana 桌面
  # 配置文件与缓存）、%APPDATA%\ClickUp（ClickUp
  # 桌面 Preferences、剪贴板历史与缓存）与
  # %APPDATA%\Linear（Linear 桌面 Cache、Code
  # Cache 与 GPUCache）本身三面零覆盖——选作程序/
  # 数据/备份目录，文件散落整树，卸载递归删连带删
  # 任务项目管理工具设置、离线数据与缓存，再无
  # 恢复。精确相等即拒；专用子目录（Todoist\
  # JarvisData、Linear\JarvisData）与普通同名
  # 目录照常放行。
  # 音乐流媒体客户端数据根精确同拒（第二百二十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 224C 拒任务项目管理工具数据根，但音乐流媒体
  # 客户端数据根 %APPDATA%\TIDAL（TIDAL 桌面设置
  # 与 Cache）、%APPDATA%\deezer-desktop（Deezer
  # 桌面离线下载 Cache）、%LOCALAPPDATA%\Qobuz
  # （Qobuz 桌面程序与数据）与
  # %LOCALAPPDATA%\Amazon Music（Amazon Music
  # 本地 Data 缓存）本身三面零覆盖——选作程序/
  # 数据/备份目录，文件散落整树，卸载递归删连带删
  # 音乐流媒体客户端设置、离线数据与缓存，再无
  # 恢复。精确相等即拒；专用子目录（TIDAL\
  # JarvisData、Amazon Music\JarvisData）与普通
  # 同名目录照常放行。
  # 字幕编辑与转写工具数据根精确同拒（第二百二十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 225C 拒音乐流媒体客户端数据根，但字幕编辑与
  # 转写工具数据根 %APPDATA%\Subtitle Edit
  # （Subtitle Edit 安装版数据文件夹、设置与下载
  # 组件）、%APPDATA%\Aegisub（Aegisub 用户配置、
  # 自动备份与 automation 脚本）、%APPDATA%\Gaupol
  # （Gaupol Windows 配置档目录）与
  # %LOCALAPPDATA%\Buzz（Buzz 转写模型缓存）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删字幕编辑与转写工具
  # 设置、备份、脚本与模型缓存，再无恢复。精确
  # 相等即拒；专用子目录（Subtitle Edit\
  # JarvisData、Buzz\JarvisData）与普通同名目录
  # 照常放行。
  # 音乐库管理与标签工具数据根精确同拒（第二百二十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 226C 拒字幕编辑与转写工具数据根，但音乐库管理与
  # 标签工具数据根 %APPDATA%\MusicBee
  # （MusicBee 设置、库偏好与插件）、%APPDATA%\Mp3tag
  # （Mp3tag 标准安装配置文件夹）、
  # %APPDATA%\MusicBrainz（Picard.ini 设置）与
  # %LOCALAPPDATA%\Strawberry（Strawberry 收藏
  # 封面与库数据）本身三面零覆盖——选作程序/数据/
  # 备份目录，文件散落整树，卸载递归删连带删音乐库
  # 管理与标签工具设置、库数据、插件与封面，再无
  # 恢复。精确相等即拒；专用子目录（MusicBee\
  # JarvisData、Strawberry\JarvisData）与普通同名
  # 目录照常放行。
  # RSS订阅阅读器数据根精确同拒（第二百二十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 227C 拒音乐库管理与标签工具数据根，但 RSS 订阅
  # 阅读器数据根 %APPDATA%\Fluent Reader
  # （Fluent Reader 订阅与阅读状态）、
  # %LOCALAPPDATA%\RSS Guard 5（RSS Guard 用户
  # 数据、配置与数据库）、%LOCALAPPDATA%\QuiteRss
  # （QuiteRSS feeds.db 订阅数据库）与
  # %LOCALAPPDATA%\FeedDemon（FeedDemon 订阅与
  # Watches 数据）本身三面零覆盖——选作程序/数据/
  # 备份目录，文件散落整树，卸载递归删连带删 RSS
  # 订阅阅读器订阅、阅读状态、配置与数据库，再无
  # 恢复。精确相等即拒；专用子目录（Fluent Reader\
  # JarvisData、RSS Guard 5\JarvisData）与普通同名
  # 目录照常放行。
  # 终端模拟器数据根精确同拒（第二百二十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 228C 拒 RSS 订阅阅读器数据根，但终端模拟器
  # 数据根 %APPDATA%\alacritty（Alacritty
  # alacritty.toml 配置）、%APPDATA%\Tabby（Tabby
  # config.yaml 配置档与设置）、%APPDATA%\Hyper
  # （Hyper .hyper.js 配置与插件）与
  # %APPDATA%\electerm（electerm 已存连接、设置
  # 与数据库）本身三面零覆盖——选作程序/数据/
  # 备份目录，文件散落整树，卸载递归删连带删终端
  # 模拟器配置、配置档、插件、已存连接与数据库，
  # 再无恢复。精确相等即拒；专用子目录（alacritty\
  # JarvisData、Tabby\JarvisData）与普通同名
  # 目录照常放行。
  # DJ软件数据根精确同拒（第二百三十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 229C 拒终端模拟器数据根，但 DJ软件
  # 数据根 %LOCALAPPDATA%\VirtualDJ（VirtualDJ
  # database.xml 数据库、设置、播放列表与历史）、
  # %LOCALAPPDATA%\Serato（Serato 曲库数据库、
  # 历史与偏好）、%LOCALAPPDATA%\Native Instruments\
  # Traktor（Traktor 流媒体与分析数据）与
  # %APPDATA%\Pioneer\rekordbox6（rekordbox 曲库
  # 数据库、cue 点与播放列表）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载
  # 递归删连带删 DJ 曲库数据库、播放列表、cue 点、
  # 历史与设置，再无恢复。精确相等即拒；专用
  # 子目录（VirtualDJ\JarvisData、Serato\JarvisData）
  # 与普通同名目录照常放行。
  # 外设配置软件数据根精确同拒（第二百三十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 230C 拒 DJ软件数据根，但外设配置软件
  # 数据根 %LOCALAPPDATA%\LGHUB（Logitech G HUB
  # settings.db 设备配置与设置）、
  # %LOCALAPPDATA%\Razer（Razer Synapse 本地
  # 设备数据）、%APPDATA%\Corsair（CORSAIR iCUE
  # 配置文件与 CUE Backup）与
  # %APPDATA%\Elgato\StreamDeck（Stream Deck
  # 配置文件与配置备份）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载
  # 递归删连带删外设配置、宏、灯效与设置，
  # 再无恢复。精确相等即拒；专用
  # 子目录（LGHUB\JarvisData、Corsair\JarvisData）
  # 与普通同名目录照常放行。
  # 字体管理工具数据根精确同拒（第二百三十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 231C 拒外设配置软件数据根，但字体管理工具
  # 数据根 %APPDATA%\FontBase（FontBase 收藏、
  # 标签与设置）、%LOCALAPPDATA%\Extensis\
  # Connect Fonts（Connect Fonts 字体库）、
  # %LOCALAPPDATA%\Extensis\Suitcase Fusion
  # （Suitcase Fusion 字体库）与 %APPDATA%\
  # Proxima Software\FontExpert（FontExpert
  # 已知字体数据库与库数据）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载
  # 递归删连带删字体收藏、字体库、标签与设置，
  # 再无恢复。精确相等即拒；专用
  # 子目录（FontBase\JarvisData、
  # Extensis\Connect Fonts\JarvisData）
  # 与普通同名目录照常放行。
  # 家庭媒体服务器数据根精确同拒（第二百三十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 232C 拒字体管理工具数据根，但家庭媒体服务器
  # 数据根 %LOCALAPPDATA%\Plex Media Server（Plex
  # 媒体库数据库、元数据与设置）、%APPDATA%\
  # Emby-Server（Emby Server 配置、用户、数据库、
  # 插件与元数据）、%ProgramData%\Jellyfin\Server
  # （Jellyfin 媒体库数据库、配置与日志）与
  # %ProgramData%\UMS（Universal Media Server
  # 配置档与媒体数据库）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删媒体库数据库、元数据、用户与服务器设置，
  # 再无恢复。精确相等即拒；专用子目录
  # （Plex Media Server\JarvisData、
  # Jellyfin\Server\JarvisData）与普通同名目录
  # 照常放行。
  # 业余无线电工具数据根精确同拒（第二百三十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 233C 拒家庭媒体服务器数据根，但业余无线电工具
  # 数据根 %LOCALAPPDATA%\WSJT-X（WSJT-X 日志与
  # 可写文件）、%USERPROFILE%\fldigi.files（fldigi
  # 配置、宏与日志）、%APPDATA%\Log4OM2（Log4OM
  # 配置与数据结构）与 %APPDATA%\GridTracker2
  # （GridTracker2 设置、备份日志与呼号数据库）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删电台日志、配置、宏与
  # 设置，再无恢复。精确相等即拒；专用子目录
  # （WSJT-X\JarvisData、GridTracker2\JarvisData）
  # 与普通同名目录照常放行。
  # 天文摄影工具数据根精确同拒（第二百三十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 234C 拒业余无线电工具数据根，但天文摄影工具
  # 数据根 %LOCALAPPDATA%\NINA（N.I.N.A. 配置档、
  # 插件与日志）、%LOCALAPPDATA%\siril（Siril 配置
  # 与标注星表）、%APPDATA%\SharpCap（拍摄配置档与
  # 传感器分析数据）与 %LOCALAPPDATA%\PHD2（暗场
  # 库、坏点图与日志）本身三面零覆盖——选作程序/
  # 数据/备份目录，文件散落整树，卸载递归删连带删
  # 配置档、配置、星表与校准数据，再无恢复。精确
  # 相等即拒；专用子目录（NINA\JarvisData、
  # SharpCap\JarvisData）与普通同名目录照常放行。
  # 标签打印工具数据根精确同拒（第二百三十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 235C 拒天文摄影工具数据根，但标签打印工具
  # 数据根 %LOCALAPPDATA%\DYMO（DYMO Connect 设置
  # 与重置文件夹）、%PROGRAMDATA%\NiceLabel
  # （NiceLabel 系统文件夹与 product.config）、
  # %PROGRAMDATA%\Zebra Technologies
  # （ZebraDesigner 3 系统数据）与
  # %PROGRAMDATA%\Brady Corp（Brady Workstation
  # AddinsData、日志与 GHS 数据库）本身三面零
  # 覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删设置、系统配置、插件数据与
  # 数据库，再无恢复。精确相等即拒；专用子目录
  # （DYMO\JarvisData、NiceLabel\JarvisData）与
  # 普通同名目录照常放行。
  # 激光雕刻与CNC加工工具数据根精确同拒（第二百三十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 236C 拒标签打印工具数据根，但激光雕刻与CNC
  # 加工工具数据根 %LOCALAPPDATA%\LightBurn
  # （LightBurn 偏好与设备配置档）、
  # %APPDATA%\xTool Creative Space（XCS 缓存与
  # Local Storage）、%PROGRAMDATA%\Vectric
  # （VCarve 应用数据、刀具数据库与后处理器）与
  # %APPDATA%\gSender（gSender 配置与日志）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删偏好、设备配置档、刀具
  # 数据库、后处理器与机器配置，再无恢复。精确
  # 相等即拒；专用子目录（LightBurn\JarvisData、
  # Vectric\JarvisData）与普通同名目录照常放行。
  # 无人机地面站与飞控配置工具数据根精确同拒（第二百三十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 237C 拒激光雕刻与CNC加工工具数据根，但无人机
  # 地面站与飞控配置工具数据根
  # %APPDATA%\org.qgroundcontrol（QGroundControl.ini
  # 设置）、%PROGRAMDATA%\Mission Planner（跨用户
  # 地图/高程缓存与参数缓存）、
  # %LOCALAPPDATA%\betaflight-configurator（NW.js
  # User Data 配置）与 %APPDATA%\DJI Assistant 2
  # （升级日志）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删地面站
  # 设置、缓存与日志，再无恢复。精确相等即拒；专用
  # 子目录（org.qgroundcontrol\JarvisData、
  # Mission Planner\JarvisData）与普通同名目录
  # 照常放行。
  # 骑行训练与运动数据分析工具数据根精确同拒（第二百三十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 238C 拒无人机地面站与飞控配置工具数据根，但骑行
  # 训练与运动数据分析工具数据根
  # %LOCALAPPDATA%\Zwift（Activities/Logs/Workouts）、
  # %APPDATA%\TrainerRoad（本地应用数据）、
  # %APPDATA%\goldencheetah.org（GoldenCheetah.ini
  # 系统设置）与 %LOCALAPPDATA%\MyWhoosh（活动 FIT
  # 缓存）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删训练活动、
  # 训练课、设置与缓存，再无恢复。精确相等即拒；专用
  # 子目录（Zwift\JarvisData、TrainerRoad\JarvisData）
  # 与普通同名目录照常放行。
  # 航空飞行计划与飞行模拟辅助工具数据根精确同拒（第二百四十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 239C 拒骑行训练与运动数据分析工具数据根，但航空
  # 飞行计划与飞行模拟辅助工具数据根
  # %APPDATA%\ABarthel（Little Navmap 设置/数据库/
  # 日志簿）、%APPDATA%\Navigraph Charts（window-
  # state.json/logs）、%APPDATA%\Orbx\Volanta（logs/
  # plugins）与 %APPDATA%\HiFi（Active Sky AS_FS
  # 数据）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删飞行计划、
  # 日志簿、设置、插件与天气数据，再无恢复。精确相等
  # 即拒；专用子目录（ABarthel\JarvisData、
  # Navigraph Charts\JarvisData）与普通同名目录照常
  # 放行。
  # 棋类对弈与分析工具数据根精确同拒（第二百四十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 240C 拒航空飞行计划与飞行模拟辅助工具数据根，但棋类
  # 对弈与分析工具数据根
  # %APPDATA%\ChessBase（Engines.UCI 引擎设置）、
  # %APPDATA%\Sabaki（围棋 SGF 编辑器设置/引擎/日志）、
  # %APPDATA%\Ogatak（围棋 GUI 数据）与
  # %APPDATA%\HIARCS Chess（开局书/学习文件/自动保存
  # 棋局）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删引擎设置、棋谱、
  # 分析数据与开局书，再无恢复。精确相等
  # 即拒；专用子目录（ChessBase\JarvisData、
  # Sabaki\JarvisData）与普通同名目录照常
  # 放行。
  # 虚拟桌面跑团与地图制作工具数据根精确同拒（第二百四十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 241C 拒棋类对弈与分析工具数据根，但虚拟桌面跑团与
  # 地图制作工具数据根
  # %APPDATA%\SmiteWorks\Fantasy Grounds（战役/角色/
  # 扩展/模块/规则集/棋子）、
  # %LOCALAPPDATA%\FoundryVTT（世界/模块/系统/配置）、
  # %APPDATA%\Dungeondraft（配置/素材包）与
  # %APPDATA%\Wonderdraft（素材包/笔刷/主题）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删战役、世界、地图素材与设置，再无
  # 恢复。精确相等即拒；专用子目录
  # （SmiteWorks\Fantasy Grounds\JarvisData、
  # FoundryVTT\JarvisData）与普通同名目录照常放行。
  # 游戏模组管理器工具数据根精确同拒（第二百四十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 242C 拒虚拟桌面跑团与地图制作工具数据根，但游戏
  # 模组管理器工具数据根
  # %APPDATA%\Vortex（模组档案/暂存/下载/配置）、
  # %APPDATA%\r2modmanPlus-local（各游戏 profiles/
  # 缓存/配置）、%APPDATA%\Thunderstore Mod Manager
  # （DataFolder 各游戏 profiles/缓存）与
  # %APPDATA%\CurseForge（agent/logs/设置缓存）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删模组档案、profiles、缓存与设置，
  # 再无恢复。精确相等即拒；专用子目录
  # （Vortex\JarvisData、CurseForge\JarvisData）与
  # 普通同名目录照常放行。
  # 漫画阅读与管理工具数据根精确同拒（第二百四十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 243C 拒游戏模组管理器工具数据根，但漫画阅读与
  # 管理工具数据根
  # %LOCALAPPDATA%\YACReader（书库设置/阅读数据）、
  # %APPDATA%\cYo\ComicRack（书库数据库/脚本/设置）、
  # %APPDATA%\cYo\ComicRack Community Edition
  # （书库数据库/脚本/设置）与 %APPDATA%\OpenComic
  # （书库/书签/设置）本身三面零覆盖——选作程序/数据/
  # 备份目录，文件散落整树，卸载递归删连带删书库
  # 数据、脚本、书签与设置，再无恢复。精确相等即拒；
  # 专用子目录（YACReader\JarvisData、
  # OpenComic\JarvisData）与普通同名目录照常放行。
  # 电子书阅读与编辑工具数据根精确同拒（第二百四十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 244C 拒漫画阅读与管理工具数据根，但电子书阅读与
  # 编辑工具数据根
  # %LOCALAPPDATA%\sigil-ebook\sigil（偏好/词典/模板/
  # 工作区）、%APPDATA%\EDRLab.ThoriumReader（导入
  # 出版物/书库数据库/书签/批注）、%APPDATA%\koodo-reader
  # （书库图书/封面/配置数据库/笔记/进度）与
  # %LOCALAPPDATA%\Kobo\Kobo Desktop Edition（同步
  # kepub 图书/Kobo.sqlite）本身三面零覆盖——选作程序/
  # 数据/备份目录，文件散落整树，卸载递归删连带删
  # 偏好、出版物、书库数据、笔记与设置，再无恢复。
  # 精确相等即拒；专用子目录（sigil\JarvisData、
  # koodo-reader\JarvisData）与普通同名目录照常放行。
  # 食谱管理软件数据根精确同拒（第二百四十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 245C 拒电子书阅读与编辑工具数据根，但食谱管理软件
  # 数据根
  # %LOCALAPPDATA%\Paprika Recipe Manager 3（食谱数据库/
  # 照片/餐单/购物清单）、%LOCALAPPDATA%\DVO\Cook'n
  # （食谱数据库工作区/食谱集/设置）、
  # %LOCALAPPDATA%\Radium Technologies\Living Cookbook
  # （食谱数据库/食材/设置）与 %ProgramData%\MasterCook 20
  # （MC World 数据/食谱集/收藏状态）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删食谱、数据库、餐单与设置，再无恢复。精确
  # 相等即拒；专用子目录（Paprika Recipe Manager 3\
  # JarvisData、Cook'n\JarvisData）与普通同名目录照常放行。
  # 刺绣制版软件数据根精确同拒（第二百四十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 246C 拒食谱管理软件数据根，但刺绣制版软件数据根
  # %ProgramData%\Wilcom\Hatch Embroidery（自定义字体/
  # 资产/版本状态）、%ProgramData%\Wilcom\
  # EmbroideryStudio（设计模板/自定义资产）、
  # %ProgramData%\BERNINA\BERNINA Embroidery（边框/
  # 字体/纹样/印章/模板/默认设置）与 %APPDATA%\EMBIRD64
  # （用户数据/插件/设置）本身三面零覆盖——选作程序/
  # 数据/备份目录，文件散落整树，卸载递归删连带删
  # 刺绣资产、模板、字体与设置，再无恢复。精确相等
  # 即拒；专用子目录（Hatch Embroidery\JarvisData、
  # EMBIRD64\JarvisData）与普通同名目录照常放行。
  # 家装设计软件数据根精确同拒（第二百四十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 247C 拒刺绣制版软件数据根，但家装设计软件数据根
  # %APPDATA%\eTeks\Sweet Home 3D（偏好/导入家具/
  # 纹理/插件/恢复）、%APPDATA%\Chief Architect Inc
  # （程序偏好）、%APPDATA%\IMSI Design（FloorPlan
  # 用户数据/设置）与 %ProgramData%\IMSI Design
  # （共享 FloorPlan 数据）本身三面零覆盖——选作程序/
  # 数据/备份目录，文件散落整树，卸载递归删连带删
  # 家装资产、库、模板与设置，再无恢复。精确相等
  # 即拒；专用子目录（Sweet Home 3D\JarvisData、
  # IMSI Design\JarvisData）与普通同名目录照常放行。
  # 刻字裁切机软件数据根精确同拒（第二百四十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 248C 拒家装设计软件数据根，但刻字裁切机软件数据根
  # %APPDATA%\com.aspexsoftware.Silhouette_Studio
  # （Silhouette Studio 偏好/自定义材料设置）、
  # %ProgramData%\com.aspexsoftware.
  # Silhouette_Studio.8（本地设计库）、%APPDATA%\
  # SignCut（SignCut Pro 1 裁切机设置）与 %APPDATA%\
  # SignCut 2（SignCut Pro 2 裁切机设置）本身三面零
  # 覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删设计库、自定义材料、偏好与裁切
  # 机设置，再无恢复。精确相等即拒；专用子目录
  # （SignCut\JarvisData）与普通同名目录照常放行。
  # 积木建模软件数据根精确同拒（第二百五十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 249C 拒刻字裁切机软件数据根，但积木建模软件数据根
  # %LOCALAPPDATA%\Stud.io（BrickLink Studio 自定义
  # 零件/装饰/调色板）、%LOCALAPPDATA%\Stud.io Backup
  # （Studio 自定义零件与调色板备份）、%APPDATA%\LDCad
  # （LDCad 配置/零件箱/脚本）与 %LOCALAPPDATA%\
  # LPub3D Software\LPub3D（LPub3D 配置/零件库/渲染
  # 设置）本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删自定义零件、装饰、
  # 调色板、配置、脚本、零件库与渲染设置，再无恢复。
  # 精确相等即拒；专用子目录（Stud.io\JarvisData）与
  # 普通同名目录照常放行。
  # 剧本与长篇写作软件数据根精确同拒（第二百五十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 250C 拒积木建模软件数据根，但剧本与长篇写作软件
  # 数据根 %APPDATA%\Final Draft（Final Draft 数据/
  # 语言文件/剧本备份）、%APPDATA%\Fade In（Fade In
  # 词典/模板/自动保存备份/快捷键映射）、
  # %LOCALAPPDATA%\LiteratureAndLatte\Scrivener
  # （Scrivener 项目模板/布局/编译设置/剧本格式/个人
  # 词表/主题/自动备份）与 %LOCALAPPDATA%\Movie
  # Magic Screenwriter（Movie Magic Screenwriter 设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删剧本备份、模板、布局、编译
  # 与剧本格式设置、词典、词表、主题与设置，再无恢复。
  # 精确相等即拒；专用子目录（Final Draft\JarvisData）
  # 与普通同名目录照常放行。
  # 直播制作软件数据根精确同拒（第二百五十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 251C 拒剧本与长篇写作软件数据根，但直播制作软件
  # 数据根 %APPDATA%\slobs-client（Streamlabs Desktop
  # 用户数据/场景集合/设置/缓存）、%ProgramData%\
  # XSplit\Broadcaster（XSplit Broadcaster 演示文稿
  # 备份/崩溃转储）、%APPDATA%\Wirecast（Wirecast
  # 偏好设置）与 %APPDATA%\ManyCam（ManyCam 设置/
  # 日志）本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删场景集合、演示文稿
  # 备份、偏好设置、设置、日志与缓存，再无恢复。
  # 精确相等即拒；专用子目录（slobs-client\JarvisData）
  # 与普通同名目录照常放行。
  # 屏幕录制软件数据根精确同拒（第二百五十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 252C 拒直播制作软件数据根，但屏幕录制软件
  # 数据根 %LOCALAPPDATA%\TechSmith\Camtasia
  # （Camtasia 授权与应用数据）、%APPDATA%\Loom
  # （Loom 日志/设置）、%APPDATA%\Blueberry
  # （FlashBack 录制设置）与 %LOCALAPPDATA%\
  # Movavi\Screen Recorder（Movavi Screen Recorder
  # 缓存/应用数据）本身三面零覆盖——选作程序/数据/
  # 备份目录，文件散落整树，卸载递归删连带删授权与
  # 应用数据、日志、设置与缓存，再无恢复。
  # 精确相等即拒；专用子目录（Loom\JarvisData）
  # 与普通同名目录照常放行。
  # 词典翻译软件数据根精确同拒（第二百五十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 253C 拒屏幕录制软件数据根，但词典翻译软件
  # 数据根 %APPDATA%\GoldenDict（GoldenDict 配置
  # 与索引）、%APPDATA%\DeepL Voice（DeepL Voice
  # 设置、会议转写与日志）、%LOCALAPPDATA%\Yodao\
  # DeskDict（有道词典设置、生词本与离线词库）与
  # %LOCALAPPDATA%\Francochinois\eudic（欧路词典
  # 本地词典、学习数据与缓存）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删连带
  # 删配置、转写、生词本、词库与学习数据，再无恢复。
  # 精确相等即拒；专用子目录（GoldenDict\JarvisData）
  # 与普通同名目录照常放行。
  # 统计分析软件数据根精确同拒（第二百五十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 254C 拒词典翻译软件数据根，但统计分析软件
  # 数据根 %LOCALAPPDATA%\RStudio（RStudio 内部状态、
  # 打开文档、未保存源文件与日志）、%APPDATA%\IBM\
  # SPSS Statistics（SPSS Statistics 用户偏好与已装
  # 扩展）、%LOCALAPPDATA%\OriginLab（Origin 已装应用、
  # 模板与定制数据）与 %APPDATA%\GraphPad Software\
  # Prism（Prism 偏好、配色方案、自定义方程与日志）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删状态、未保存源文件、偏好、
  # 扩展、应用、模板、方程与日志，再无恢复。
  # 精确相等即拒；专用子目录（RStudio\JarvisData）
  # 与普通同名目录照常放行。
  # 模拟赛车伴随工具数据根精确同拒（第二百五十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 255C 拒统计分析软件数据根，但模拟赛车伴随
  # 工具数据根 %LOCALAPPDATA%\SimHubWpf（SimHub
  # 设置、许可证激活与启动偏好）、%LOCALAPPDATA%\
  # Britton_IT_Ltd（CrewChief 配置文件与全部设置）、
  # %LOCALAPPDATA%\Racelabapps（RaceLab 本地安装
  # 与设置数据）与 %APPDATA%\Kapps（Kapps 设置，
  # 官方 FAQ 指明备份此夹）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删设置、许可证激活、配置、布局与叠加层
  # 偏好，再无恢复。
  # 精确相等即拒；专用子目录（SimHubWpf\JarvisData）
  # 与普通同名目录照常放行。
  # 软件定义无线电接收与解码工具数据根精确同拒（第二百五十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 256C 拒模拟赛车伴随工具数据根，但软件定义无线电
  # 接收与解码工具数据根 %APPDATA%\SDR-RADIO.com (V3)
  # （SDR Console 收藏、滤波器定义与卫星 TLE 缓存）、
  # %APPDATA%\f4exb\SDRangel（SDRangel 配置与航空
  # 数据库等下载数据）、%APPDATA%\SDRplay（SDRuno
  # 设置 ini 与日志）与 %APPDATA%\UniTrunker
  # （UniTrunker.xml 电台系统数据与 Configure.xml
  # 接收机配置）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删收藏、滤波器
  # 定义、配置、设置与电台系统数据，再无恢复。
  # 精确相等即拒；专用子目录（SDRplay\JarvisData）
  # 与普通同名目录照常放行。
  # 像素画与精灵图编辑工具数据根精确同拒（第二百五十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 257C 拒软件定义无线电接收与解码工具数据根，但像素画
  # 与精灵图编辑工具数据根 %APPDATA%\Aseprite
  # （aseprite.ini 偏好、自定义画笔、快捷键与 sessions
  # 恢复备份）、%LOCALAPPDATA%\Piskel（User Data 本地
  # 数据与缓存）、%APPDATA%\PyxelEdit（local store
  # settings 快捷键与日志）与 %APPDATA%\Pixelorama
  # （config.ini 设置、logs 与 layouts）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删偏好、画笔、快捷键、恢复备份、设置与布局，
  # 再无恢复。
  # 精确相等即拒；专用子目录（Aseprite\JarvisData）
  # 与普通同名目录照常放行。
  # 扫描与OCR工具数据根精确同拒（第二百五十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 258C 拒像素画与精灵图编辑工具数据根，但扫描与
  # OCR工具数据根 %APPDATA%\ABBYY（FineReader
  # 设置与用户词典）、%APPDATA%\NAPS2
  # （profiles.xml/config.xml 扫描配置档与 OCR
  # 组件）、%APPDATA%\LaserSoft Imaging
  # （SilverFast 偏好与 NegaFix 配置档）与
  # %APPDATA%\ScanSoft\OmniPage18（OmniPage
  # 分区/增强模板、训练文件、用户词典与工作流）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删设置、配置档、
  # 模板、词典与工作流，再无恢复。
  # 精确相等即拒；专用子目录（ABBYY\JarvisData）
  # 与普通同名目录照常放行。
  # 桌面壁纸与桌面小部件工具数据根精确同拒（第二百六十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 259C 拒扫描与OCR工具数据根，但桌面壁纸与桌面
  # 小部件工具数据根 %APPDATA%\Rainmeter
  # （Rainmeter.ini 设置、布局与插件）、
  # %LOCALAPPDATA%\Lively Wallpaper（壁纸与
  # 设置）、%LOCALAPPDATA%\DisplayFusion
  # （壁纸历史、日志与生成壁纸文件）与 %APPDATA%\
  # Stardock\Fences（布局快照、备份与排障日志）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删设置、布局、
  # 壁纸、历史、快照与备份，再无恢复。
  # 精确相等即拒；专用子目录（Rainmeter\JarvisData）
  # 与普通同名目录照常放行。
  # BIM建筑信息模型工具数据根精确同拒（第二百六十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 260C 拒桌面壁纸与桌面小部件工具数据根，但 BIM
  # 建筑信息模型工具数据根 %APPDATA%\Autodesk\Revit
  # （各版本 Revit.ini、快捷键与插件）、
  # %APPDATA%\Graphisoft（Archicad 偏好、工作环境
  # 与 Teamwork 缓存）、%APPDATA%\Nemetschek\
  # Vectorworks（各版本库、插件、设置与工作区）与
  # %LOCALAPPDATA%\Trimble\Tekla Structures（各版本
  # user.ini、选项与功能区定制）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载
  # 递归删连带删设置、快捷键、插件、偏好、工作
  # 环境、库、工作区与定制，再无恢复。
  # 精确相等即拒；专用子目录（Graphisoft\JarvisData）
  # 与普通同名目录照常放行。
  # UI原型设计工具数据根精确同拒（第二百六十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 261C 拒 BIM 建筑信息模型工具数据根，但 UI
  # 原型设计工具数据根 %APPDATA%\Figma（桌面版
  # Desktop/DesktopProfile 缓存与会话）、
  # %LOCALAPPDATA%\Axure（本地设置与各版本自动
  # 保存项目备份）、%APPDATA%\Balsamiq\
  # Balsamiq Wireframes（Support Folder 项目备份
  # LocalFiles/UnsavedFiles）与 %LOCALAPPDATA%\
  # Justinmind（Default 日志与工作区配置）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删缓存、会话、设置、
  # 自动保存备份、项目备份与工作区配置，再无恢复。
  # 精确相等即拒；专用子目录（Figma\JarvisData）
  # 与普通同名目录照常放行。
  # 服装制版与3D试衣工具数据根精确同拒（第二百六十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 262C 拒 UI 原型设计工具数据根，但服装制版与
  # 3D试衣工具数据根 %LOCALAPPDATA%\CLO（CLO/
  # Marvelous Designer 应用数据）、
  # %LOCALAPPDATA%\Browzwear\VStitcher
  # （VStitcher 插件与日志）、%APPDATA%\
  # Seamly2DTeam（Seamly2D 设置 ini）与
  # %LOCALAPPDATA%\Seamly2D（Seamly2D 运行
  # 日志）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删应用
  # 数据、插件、日志与设置，再无恢复。
  # 精确相等即拒；专用子目录（CLO\JarvisData）
  # 与普通同名目录照常放行。
  # 航海导航软件数据根精确同拒（第二百六十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 263C 拒服装制版与3D试衣工具数据根，但航海
  # 导航软件数据根 %ProgramData%\opencpn（OpenCPN
  # 配置、航点/航线/航迹与日志）、%LOCALAPPDATA%\
  # Rose Point Navigation Systems（Coastal Explorer
  # 数据文件夹）、%ProgramData%\TimeZero（TimeZero
  # 偏好与记录数据）与 %ProgramData%\Expedition
  # （Expedition 日志/归档/配置与 marks 数据库）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删配置、航点、
  # 航线、航迹、偏好、日志与数据库，再无恢复。
  # 精确相等即拒；专用子目录（opencpn\JarvisData）
  # 与普通同名目录照常放行。
  # 语言学田野调查工具数据根精确同拒（第二百六十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 264C 拒航海导航软件数据根，但语言学田野
  # 调查工具数据根 %APPDATA%\Praat（Praat 偏好、
  # 按钮文件与插件）、%ProgramData%\SIL\FieldWorks
  # （FLEx 项目文件夹与 Linked Files）、
  # %LOCALAPPDATA%\SayMore（SayMore.settings 设置）
  # 与 %LOCALAPPDATA%\SIL\Bloom（Bloom ReaderTools
  # 设置、Collections 与 localizations）本身三面
  # 零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删偏好、项目、设置与
  # 收藏集，再无恢复。
  # 精确相等即拒；专用子目录（Praat\JarvisData）
  # 与普通同名目录照常放行。
  # 圣经研读工具数据根精确同拒（第二百六十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 265C 拒语言学田野调查工具数据根，但圣经研读
  # 工具数据根 %LOCALAPPDATA%\Logos（Logos 程序、
  # Data 资源库与索引）、%LOCALAPPDATA%\Verbum
  # （Verbum 程序、Data 资源库与索引）、
  # %LOCALAPPDATA%\Accordance（Accordance
  # Preferences 偏好与设置）与 %APPDATA%\The Word
  # （theWord 用户模块与 config 配置）本身三面
  # 零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删资源库、偏好与用户
  # 模块，再无恢复。
  # 精确相等即拒；专用子目录（Logos\JarvisData）
  # 与普通同名目录照常放行。
  # 2D动画与漫画绘画工具数据根精确同拒（第二百六十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 266C 拒圣经研读工具数据根，但2D动画与漫画
  # 绘画工具数据根 %APPDATA%\Toon Boom Animation
  # （Harmony 偏好与设置）、%APPDATA%\CELSYSUserData
  # （Clip Studio Paint 用户数据、素材与设置）、
  # %APPDATA%\Pencil2D（预设与笔刷）与
  # %LOCALAPPDATA%\FireAlpaca（配置、笔刷与预设）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删偏好、素材、
  # 预设与笔刷，再无恢复。
  # 精确相等即拒；专用子目录（Pencil2D\JarvisData）
  # 与普通同名目录照常放行。
  # 数学与数值计算软件数据根精确同拒（第二百六十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 267C 拒2D动画与漫画绘画工具数据根，但数学与
  # 数值计算软件数据根 %APPDATA%\Mathematica
  # （Wolfram 用户基目录：偏好、初始化与应用包）、
  # %APPDATA%\MathWorks（MATLAB 设置、布局与命令
  # 历史）、%APPDATA%\Scilab（SCIHOME 偏好与历史）与
  # %APPDATA%\octave（GNU Octave GUI 设置与历史）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删偏好、应用包、
  # 设置与历史，再无恢复。
  # 精确相等即拒；专用子目录（Scilab\JarvisData）
  # 与普通同名目录照常放行。
  # 乐谱制版软件数据根精确同拒（第二百六十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 268C 拒数学与数值计算软件数据根，但乐谱制版
  # 软件数据根 %APPDATA%\MakeMusic（Finale 偏好、
  # 模板与配置，位于 MakeMusic\Finale <version>）、
  # %APPDATA%\Avid\Sibelius（Sibelius 谱面样式、
  # 稿纸、播放配置与偏好）、%APPDATA%\tuxguitar
  # （TuxGuitar 配置、历史、调弦与模板）与
  # %APPDATA%\Steinberg\Dorico 6（Dorico 用户配置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删偏好、模板、
  # 样式、配置与历史，再无恢复。
  # 精确相等即拒；专用子目录（tuxguitar\JarvisData）
  # 与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  $exactRoots = @(
    $env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:USERPROFILE,
    (Join-Path $env:USERPROFILE "Documents"), (Join-Path $env:USERPROFILE "Desktop"),
    $env:LOCALAPPDATA, $env:APPDATA, $env:TEMP,
    $env:ProgramData, $env:PUBLIC,
    $(if ($env:USERPROFILE) { Split-Path -LiteralPath $env:USERPROFILE -Parent }),
    $(if ($env:USERPROFILE) { Join-Path (Split-Path -LiteralPath $env:USERPROFILE -Parent) "Default" }),
    $(if ($env:USERPROFILE) { Join-Path (Split-Path -LiteralPath $env:USERPROFILE -Parent) "Default User" }),
    (Join-Path $env:USERPROFILE "Application Data"),
    (Join-Path $env:USERPROFILE "Local Settings"),
    (Join-Path $env:USERPROFILE "Local Settings\Application Data"),
    (Join-Path $env:USERPROFILE "My Documents"),
    (Join-Path $env:USERPROFILE "Downloads"),
    (Join-Path $env:USERPROFILE "Pictures"),
    (Join-Path $env:USERPROFILE "Music"),
    (Join-Path $env:USERPROFILE "Videos"),
    (Join-Path $env:USERPROFILE "AppData"),
    (Join-Path $env:USERPROFILE "AppData\LocalLow"),
    $env:OneDrive, $env:OneDriveConsumer,
    $env:OneDriveCommercial,
    (Join-Path $env:USERPROFILE "OneDrive"),
    $(if ($env:SystemRoot) { Join-Path ([System.IO.Path]::GetPathRoot($env:SystemRoot)) "Documents and Settings" }),
    $(if ($env:USERPROFILE -and $env:SystemRoot) { Join-Path (Join-Path ([System.IO.Path]::GetPathRoot($env:SystemRoot)) "Documents and Settings") (Split-Path -LiteralPath $env:USERPROFILE -Leaf) }),
    $(if ($env:USERPROFILE) { Join-Path (Split-Path -LiteralPath $env:USERPROFILE -Parent) "All Users" }),
    $(if ($env:SystemRoot) { Join-Path (Join-Path ([System.IO.Path]::GetPathRoot($env:SystemRoot)) "Documents and Settings") "All Users" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\Start Menu" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Startup" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\Start Menu" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\Start Menu\Programs" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\Start Menu\Programs\Startup" }),
    $(if ($env:PUBLIC) { Join-Path $env:PUBLIC "Desktop" }),
    $(if ($env:PUBLIC) { Join-Path $env:PUBLIC "Documents" }),
    $(if ($env:PUBLIC) { Join-Path $env:PUBLIC "Downloads" }),
    $(if ($env:PUBLIC) { Join-Path $env:PUBLIC "Pictures" }),
    $(if ($env:PUBLIC) { Join-Path $env:PUBLIC "Music" }),
    $(if ($env:PUBLIC) { Join-Path $env:PUBLIC "Videos" }),
    (Join-Path $env:USERPROFILE "Contacts"),
    (Join-Path $env:USERPROFILE "Favorites"),
    (Join-Path $env:USERPROFILE "Links"),
    (Join-Path $env:USERPROFILE "Saved Games"),
    (Join-Path $env:USERPROFILE "Searches"),
    (Join-Path $env:USERPROFILE "3D Objects"),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\SendTo" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\Recent" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\Templates" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\Network Shortcuts" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\Printer Shortcuts" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Internet Explorer\Quick Launch" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\Templates" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\INetCache" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\INetCookies" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\History" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\WebCache" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\Explorer" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\Temporary Internet Files" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\Cookies" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Programs" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Packages" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\WindowsApps" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Credentials" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Credentials" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Protect" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Crypto" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Vault" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Vault" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Crypto" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\SystemCertificates" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\SystemCertificates" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\SystemCertificates" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Crypto" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Package Cache" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Package Cache" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "CrashDumps" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\WER" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\WER" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\TokenBroker" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\IdentityCache" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\OneAuth" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Ngc" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows Defender" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Search" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "USOShared" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "USOPrivate" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Network\Downloader" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Wlansvc" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\WwanSvc" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Network\Connections" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Network\Connections" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\AppRepository" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\CapabilityAccessManager" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\CloudStore" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "ConnectedDevicesPlatform" },
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\DeliveryOptimization" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Provisioning" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Diagnosis" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows Security" },
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Group Policy" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\Maps" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\DeviceMetadataStore" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\Hyper-V" },
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\Containers" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\GameExplorer" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\Ringtones" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\RetailDemo" },
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\Fonts" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\Notifications" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\Clipboard" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\Themes" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\Libraries" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\AccountPictures" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\SettingSync" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\Application Shortcuts" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Edge\User Data" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Google\Chrome\User Data" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Mozilla\Firefox\Profiles" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Mozilla\Firefox\Profiles" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Outlook" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Outlook" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Thunderbird\Profiles" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Thunderbird\Profiles" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Teams" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Slack" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "discord" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Zoom" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Code" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Cursor" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "JetBrains" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "JetBrains" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "1Password" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "1Password" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Bitwarden" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "KeePassXC" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".ssh" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "gnupg" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".aws" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".kube" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".azure" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "gcloud" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".docker" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "terraform.d" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GitHub CLI" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".cargo" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".m2" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "NuGet" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".gradle" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".nuget" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".rustup" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".android" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".bun" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Volta" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".pyenv" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".dotnet" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Composer" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "npm" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "pnpm" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".gem" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".claude" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".codex" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".cursor" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".ollama" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".vscode" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".windsurf" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".trae" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".eclipse" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".config" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".local" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".cache" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".deno" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".minikube" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".vagrant.d" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".ansible" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".terraform.d" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".pulumi" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".fly" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".wrangler" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".supabase" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".oci" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".aliyun" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".tccli" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".hcloud" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".gemini" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".continue" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".codeium" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".augment" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE "OpenVPN" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Syncthing" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "rclone" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "kopia" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "obsidian" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".config\joplin-desktop" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".logseq" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Anki2" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GIMP" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "inkscape" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "krita" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Blender Foundation" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "audacity" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "obs-studio" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "HandBrake" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "vlc" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "LibreOffice" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Adobe" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "SumatraPDF" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Zotero" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Notion" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Evernote" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Typora" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "calibre" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Telegram Desktop" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Signal" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Element" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Spotify" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "qBittorrent" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "uTorrent" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "BitTorrent" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "deluge" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "foobar2000" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Kodi" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "mpv" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "AIMP" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GHISLER" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "XYplorer" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "doublecmd" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GPSoftware" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "WinRAR" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PeaZip" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Bandizip" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "IZArc" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Everything" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Listary" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Ditto" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Greenshot" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "FileZilla" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Cyberduck" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "mRemoteNG" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Termius" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PrusaSlicer" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "BambuStudio" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "OrcaSlicer" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "cura" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "REAPER" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Ableton" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Steinberg" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PreSonus" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "FreeCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "QGIS" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SketchUp" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "kicad" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DBeaverData" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "pgAdmin" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MongoDB Compass" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "HeidiSQL" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Postman" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Insomnia" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Apifox" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Bruno" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Notepad++" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Sublime Text" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Atom" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Brackets" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "AnyDesk" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "TeamViewer" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "RustDesk" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Splashtop" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "LastPass" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Dashlane" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "NordPass" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "RoboForm" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Exodus" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Electrum" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Ledger Live" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Sparrow" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Mullvad VPN" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "NordVPN" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "ProtonVPN" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "ExpressVPN" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Dropbox" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Google\DriveFS" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Box\Box" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Mega Limited\MEGAsync" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Backblaze" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Acronis" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Veeam" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "CrashPlan" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Malwarebytes" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Kaspersky Lab" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Sophos" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "AVAST Software" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA ".minecraft" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Factorio" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "StardewValley" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Ryujinx" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GnuCash" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Quicken" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Intuit" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Sage" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "IrfanView" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "XnViewMP" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "FastStone" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "digikam" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".VirtualBox" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "VMware" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "BlueStacks_nxt" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Genymobile" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "ShareX" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "flameshot" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "TechSmith" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PicPick" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Foxit Software" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PDF-XChange" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Nitro" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "PDF24" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "EpicGamesLauncher" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Battle.net" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Ubisoft Game Launcher" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "GOG.com" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "OpenSCAD" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "MuseScore" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Stellarium" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GeoGebra" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "kdenlive" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "LosslessCut" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "CapCut" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Meltytech" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "darktable" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "RawTherapee" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "CaptureOne" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "DxO" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "draw.io" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Freeplane" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "yWorks\yEd" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "TheBrain" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "OmegaT" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MemoQ" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Trados" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Virtaal" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "RootsMagic" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Calico Pie" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Incline Software" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "gramps" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "EndNote" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Swiss Academic Software" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Mendeley Ltd" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "org.jabref" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Todoist" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Asana" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ClickUp" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Linear" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "TIDAL" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "deezer-desktop" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Qobuz" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Amazon Music" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Subtitle Edit" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Aegisub" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Gaupol" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Buzz" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MusicBee" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Mp3tag" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MusicBrainz" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Strawberry" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Fluent Reader" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "RSS Guard 5" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "QuiteRss" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "FeedDemon" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "alacritty" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Tabby" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Hyper" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "electerm" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "VirtualDJ" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Serato" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Native Instruments\Traktor" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Pioneer\rekordbox6" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "LGHUB" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Razer" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Corsair" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Elgato\StreamDeck" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "FontBase" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Extensis\Connect Fonts" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Extensis\Suitcase Fusion" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Proxima Software\FontExpert" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Plex Media Server" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Emby-Server" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Jellyfin\Server" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "UMS" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "WSJT-X" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE "fldigi.files" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Log4OM2" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GridTracker2" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "NINA" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "siril" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SharpCap" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "PHD2" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "DYMO" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "NiceLabel" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Zebra Technologies" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Brady Corp" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "LightBurn" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "xTool Creative Space" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Vectric" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "gSender" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "org.qgroundcontrol" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Mission Planner" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "betaflight-configurator" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DJI Assistant 2" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Zwift" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "TrainerRoad" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "goldencheetah.org" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "MyWhoosh" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ABarthel" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Navigraph Charts" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Orbx\Volanta" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "HiFi" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ChessBase" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Sabaki" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Ogatak" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "HIARCS Chess" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SmiteWorks\Fantasy Grounds" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "FoundryVTT" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Dungeondraft" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Wonderdraft" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Vortex" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "r2modmanPlus-local" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Thunderstore Mod Manager" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "CurseForge" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "YACReader" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "cYo\ComicRack" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "cYo\ComicRack Community Edition" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "OpenComic" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "sigil-ebook\sigil" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "EDRLab.ThoriumReader" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "koodo-reader" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Kobo\Kobo Desktop Edition" },
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Paprika Recipe Manager 3" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "DVO\Cook'n" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Radium Technologies\Living Cookbook" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "MasterCook 20" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Wilcom\Hatch Embroidery" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Wilcom\EmbroideryStudio" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "BERNINA\BERNINA Embroidery" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "EMBIRD64" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "eTeks\Sweet Home 3D" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Chief Architect Inc" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "IMSI Design" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "IMSI Design" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "com.aspexsoftware.Silhouette_Studio" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "com.aspexsoftware.Silhouette_Studio.8" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SignCut" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SignCut 2" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Stud.io" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Stud.io Backup" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "LDCad" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "LPub3D Software\LPub3D" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Final Draft" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Fade In" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "LiteratureAndLatte\Scrivener" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Movie Magic Screenwriter" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "slobs-client" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "XSplit\Broadcaster" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Wirecast" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ManyCam" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "TechSmith\Camtasia" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Loom" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Blueberry" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Movavi\Screen Recorder" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GoldenDict" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DeepL Voice" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Yodao\DeskDict" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Francochinois\eudic" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "RStudio" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "IBM\SPSS Statistics" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "OriginLab" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GraphPad Software\Prism" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "SimHubWpf" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Britton_IT_Ltd" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Racelabapps" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Kapps" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SDR-RADIO.com (V3)" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "f4exb\SDRangel" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SDRplay" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "UniTrunker" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Aseprite" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Piskel" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PyxelEdit" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Pixelorama" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ABBYY" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "NAPS2" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "LaserSoft Imaging" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ScanSoft\OmniPage18" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Rainmeter" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Lively Wallpaper" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "DisplayFusion" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Stardock\Fences" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Autodesk\Revit" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Graphisoft" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Nemetschek\Vectorworks" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Trimble\Tekla Structures" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Figma" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Axure" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Balsamiq\Balsamiq Wireframes" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Justinmind" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "CLO" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Browzwear\VStitcher" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Seamly2DTeam" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Seamly2D" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "opencpn" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Rose Point Navigation Systems" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "TimeZero" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Expedition" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Praat" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "SIL\FieldWorks" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "SayMore" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "SIL\Bloom" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Logos" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Verbum" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Accordance" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "The Word" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Toon Boom Animation" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "CELSYSUserData" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Pencil2D" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "FireAlpaca" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Mathematica" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MathWorks" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Scilab" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "octave" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MakeMusic" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Avid\Sibelius" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "tuxguitar" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Steinberg\Dorico 6" }),
  # 自酿与酒窖管理软件数据根精确同拒（第二百七十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 269C 拒乐谱制版软件数据根，但自酿与酒窖管理
  # 软件数据根 %APPDATA%\BeerSmith3（BeerSmith
  # 配方、设备档案、原料与自动备份）、
  # %APPDATA%\BeerTools Pro（BeerTools Pro
  # Library.rsd 自定义原料、设备、库存、水质档案
  # 与风格）、%APPDATA%\brewtarget（Brewtarget
  # database.sqlite 配方与选项）与
  # %APPDATA%\winelib（WineLib 酒窖、品酒日志与
  # 数据库）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删配方、
  # 档案、原料、库数据与酒窖记录，再无恢复。
  # 精确相等即拒；专用子目录（brewtarget\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "BeerSmith3" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "BeerTools Pro" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "brewtarget" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "winelib" }),
  # 交通仿真与行人疏散软件数据根精确同拒（第二百七十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 270C 拒自酿与酒窖管理软件数据根，但交通仿真与
  # 行人疏散软件数据根 %APPDATA%\Aimsun\Aimsun Next
  # （Aimsun Next 表格视图配置与日志）、
  # %APPDATA%\PTV Vision\PTV Vissim 2026（Vissim
  # defaults.inpx 与 defaults.layx 默认值）、
  # %APPDATA%\PTV Vision\PTV Visum 2023（Visum
  # licenses.data 许可缓存与用户数据）与
  # %APPDATA%\Pathfinder（Pathfinder.props 用户偏好）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删仿真设置、默认值、
  # 许可缓存与偏好，再无恢复。
  # 精确相等即拒；专用子目录（Pathfinder\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Aimsun\Aimsun Next" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PTV Vision\PTV Vissim 2026" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PTV Vision\PTV Visum 2023" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Pathfinder" }),
  # 摄影测量与实景三维重建软件数据根精确同拒（第二百七十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 271C 拒交通仿真与行人疏散软件数据根，但摄影测量与
  # 实景三维重建软件数据根
  # %LOCALAPPDATA%\Agisoft\Metashape Pro（Metashape
  # Pro 用户脚本与设置）、%LOCALAPPDATA%\pix4d
  # （PIX4Dmapper 用户数据与许可状态）、
  # %APPDATA%\DJI Terra（DJI Terra 重建缓存与日志）与
  # %LOCALAPPDATA%\Autodesk\Autodesk ReCap（ReCap
  # 用户数据、缓存与导入临时文件）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删脚本、设置、许可状态、缓存与日志，再无恢复。
  # 精确相等即拒；专用子目录（DJI Terra\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Agisoft\Metashape Pro" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "pix4d" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DJI Terra" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Autodesk\Autodesk ReCap" },
  # 测绘与大地测量数据处理软件数据根精确同拒（第二百七十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 272C 拒摄影测量与实景三维重建软件数据根，但测绘与
  # 大地测量数据处理软件数据根
  # %APPDATA%\Trimble\Trimble Business Center（TBC
  # 配置、项目模板与 User.options）、
  # %APPDATA%\Carlson Software（Carlson Survey 支持与
  # 用户文件）、%APPDATA%\MicroSurvey\MSCAD
  # （MicroSurvey CAD 工作区与系统设置）与
  # %APPDATA%\Blue Marble Geographics\Geographic
  # Calculator x64（单用户工作区、设置与自定义大地
  # 测量数据源）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删配置、模板、
  # 符号库、工作区设置与自定义坐标系数据，再无恢复。
  # 精确相等即拒；专用子目录（Carlson Software\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Trimble\Trimble Business Center" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Carlson Software" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MicroSurvey\MSCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Blue Marble Geographics\Geographic Calculator x64" }),
  # 显示器色彩校准与ICC特性文件软件数据根精确同拒（第二百七十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 273C 拒测绘与大地测量数据处理软件数据根，但显示器
  # 色彩校准与ICC特性文件软件数据根
  # %APPDATA%\DisplayCAL（配置、storage 与 logs）、
  # %LOCALAPPDATA%\Datacolor（Spyder Common 设置）、
  # %LOCALAPPDATA%\Calibrite\calibrite PROFILER
  # （profiles 与 presets）与 %PROGRAMDATA%\X-Rite\
  # i1Profiler（ColorSpaceRGB 工作流与测量参考）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删校准设置、ICC 特性文件、预设与
  # 测量工作流，再无恢复。
  # 精确相等即拒；专用子目录（DisplayCAL\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DisplayCAL" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Datacolor" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Calibrite\calibrite PROFILER" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "X-Rite\i1Profiler" }),
  # 文本扩展与片段管理软件数据根精确同拒（第二百七十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 274C 拒显示器色彩校准与ICC特性文件软件数据根，但文本
  # 扩展与片段管理软件数据根
  # %APPDATA%\PhraseExpress（phrases.pexdb 片段库与
  # config.xml）、%APPDATA%\espanso（config 与 match
  # YAML）、%APPDATA%\Beeftext（comboList.json 片段库）
  # 与 %PROGRAMDATA%\PhraseExpress（全用户默认
  # config.xml）本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删片段库、触发词与扩展
  # 设置，再无恢复。
  # 精确相等即拒；专用子目录（espanso\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PhraseExpress" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "espanso" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Beeftext" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "PhraseExpress" }),
  # 游戏开发引擎与编辑器软件数据根精确同拒（第二百七十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 275C 拒文本扩展与片段管理软件数据根，但游戏开发引擎
  # 与编辑器软件数据根
  # %APPDATA%\Godot（编辑器数据与设置、导出模板与
  # app_userdata）、%APPDATA%\Unity（Asset Store 下载
  # 包）、%APPDATA%\GameMakerStudio2（用户设置与偏好）
  # 与 %PROGRAMDATA%\GameMakerStudio2（系统设置、运行时
  # 与构建工具）本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删编辑器设置、导出模板、
  # 下载资产包、偏好与运行时，再无恢复。
  # 精确相等即拒；专用子目录（Godot\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Godot" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Unity" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GameMakerStudio2" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "GameMakerStudio2" }),
  # LaTeX 排版工具软件数据根精确同拒（第二百七十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 276C 拒游戏开发引擎与编辑器软件数据根，但 LaTeX
  # 排版工具软件数据根
  # %APPDATA%\MiKTeX（用户配置与安装树）、
  # %LOCALAPPDATA%\MiKTeX（用户数据树）、
  # %APPDATA%\texstudio（编辑器设置、会话与补全数据）
  # 与 %APPDATA%\TUG\TeXworks（资源目录：补全、配置、
  # 词典与模板）本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删 TeX 配置、已装宏包、
  # 编辑器设置与模板，再无恢复。
  # 精确相等即拒；专用子目录（MiKTeX\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MiKTeX" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "MiKTeX" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "texstudio" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "TUG\TeXworks" }),
  # 磁盘空间分析工具软件数据根精确同拒（第二百七十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 277C 拒 LaTeX 排版工具软件数据根，但磁盘空间
  # 分析工具软件数据根
  # %APPDATA%\WizTree3（WizTree 设置文件）、
  # %APPDATA%\JAM Software\TreeSize（扫描历史）、
  # %APPDATA%\JAM Software\TreeSize Professional
  # （XML 配置文件）与
  # %APPDATA%\JAM Software\TreeSize Free（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删分析器设置、扫描历史与
  # 配置文件，再无恢复。
  # 精确相等即拒；专用子目录（WizTree3\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "WizTree3" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "JAM Software\TreeSize" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "JAM Software\TreeSize Professional" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "JAM Software\TreeSize Free" }),
  # 卡拉OK软件数据根精确同拒（第二百七十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 278C 拒磁盘空间分析工具软件数据根，但卡拉OK
  # 软件数据根
  # %APPDATA%\Doblon\Siglos Karaoke Professional
  # （设置痕迹）、
  # %LOCALAPPDATA%\Doblon\Siglos Karaoke Professional
  # （siglos.db 歌曲库）、
  # %APPDATA%\Doblon\Siglos Karaoke Player
  # （Visualizations 可视化插件）与
  # %APPDATA%\Doblon\Karaoke Video Creator
  # （Backgrounds 背景）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删歌曲库、设置、插件与背景，再无恢复。
  # 精确相等即拒；专用子目录
  # （Siglos Karaoke Professional\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Doblon\Siglos Karaoke Professional" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Doblon\Siglos Karaoke Professional" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Doblon\Siglos Karaoke Player" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Doblon\Karaoke Video Creator" }),
  # 占星软件数据根精确同拒（第二百八十批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：279C 拒卡拉OK
  # 软件数据根，但占星软件数据根
  # %APPDATA%\Astrolabe\SolarFireX
  # （漫游星盘档案）、
  # %LOCALAPPDATA%\Astrolabe\SolarFireX
  # （本地星盘档案）、
  # %LOCALAPPDATA%\TimePassages
  # （日志与崩溃转储）与
  # %LOCALAPPDATA%\HorosaDesktop
  # （桌面运行时数据）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删星盘档案、设置、日志与运行时数据，
  # 再无恢复。精确相等即拒；专用子目录
  # （SolarFireX\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Astrolabe\SolarFireX" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Astrolabe\SolarFireX" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "TimePassages" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "HorosaDesktop" }),
  # 天文馆星图软件数据根精确同拒（第二百八十一批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：280C 拒占星
  # 软件数据根，但天文馆星图软件数据根
  # %LOCALAPPDATA%\Simulation Curriculum\Starry Night Prefs
  # （Starry Night 7 Sky Data 覆写与偏好）、
  # %LOCALAPPDATA%\Simulation Curriculum\Starry Night 8 Prefs
  # （Starry Night 8 Sky Data 覆写与偏好）、
  # %LOCALAPPDATA%\skychart
  # （Cartes du Ciel 配置与数据库）与
  # %APPDATA%\Knightware\Deep-Sky Planner 9
  # （应用数据与轨道根数）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删 Sky Data、偏好、配置、数据库与
  # 观测数据，再无恢复。精确相等即拒；专用子目录
  # （skychart\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Simulation Curriculum\Starry Night Prefs" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Simulation Curriculum\Starry Night 8 Prefs" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "skychart" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Knightware\Deep-Sky Planner 9" }),
  # 声学测量与房间校正软件数据根精确同拒（第二百八十二批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：281C 拒天文馆
  # 星图软件数据根，但声学测量与房间校正软件
  # 数据根 %USERPROFILE%\REW（REW 诊断日志、
  # 测量临时副本与 rewprefs.txt 偏好）、
  # %USERPROFILE%\Documents\Smaart Suite
  # （Smaart 配置与麦克风校正曲线）、
  # %LOCALAPPDATA%\Sonarworks\SoundID Reference
  # （扬声器/耳机校准档案、麦克风档案与
  # Systemwide 配置）与 %LOCALAPPDATA%\ARC Genesis
  # （ARC Genesis 麦克风校准文件）本身三面
  # 零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删测量日志、配置、
  # 校准档案与校正数据，再无恢复。精确相等即拒；
  # 专用子目录（REW\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE "REW" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Smaart Suite" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Sonarworks\SoundID Reference" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "ARC Genesis" }),
  # Git图形客户端软件数据根精确同拒（第二百八十三批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：282C 拒声学测量
  # 与房间校正软件数据根，但 Git图形客户端软件
  # 数据根 %APPDATA%\.gitkraken（GitKraken Desktop
  # profiles、偏好与集成状态）、
  # %LOCALAPPDATA%\Atlassian\SourceTree
  # （SourceTree 书签、打开标签页、托管账号、
  # 自定义动作与日志）、
  # %APPDATA%\GitHub Desktop（GitHub Desktop
  # 用户数据与日志）与 %APPDATA%\syntevo\SmartGit
  # （SmartGit 各主版本设置目录、许可证与日志）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删 profiles、偏好、
  # 书签、仓库列表、设置与日志，再无恢复。精确
  # 相等即拒；专用子目录（.gitkraken\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA ".gitkraken" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Atlassian\SourceTree" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GitHub Desktop" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "syntevo\SmartGit" },
  # 网络抓包与代理调试软件数据根精确同拒（第二百八十四批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：283C 拒 Git图形
  # 客户端软件数据根，但网络抓包与代理调试软件
  # 数据根 %APPDATA%\Wireshark（Wireshark 个人
  # 配置：profiles、偏好、过滤器与插件）、
  # Documents\Fiddler2（Fiddler Classic Captures
  # 历史、Scripts 与 Inspectors）、
  # %APPDATA%\Charles（Charles charles.config）与
  # %USERPROFILE%\.mitmproxy（mitmproxy
  # config.yaml 与 CA 证书文件）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载
  # 递归删连带删 profiles、抓包历史、脚本、配置
  # 与证书，再无恢复。精确相等即拒；专用子目录
  # （Wireshark\JarvisData）与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Wireshark" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Fiddler2" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Charles" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".mitmproxy" },
  # 电路仿真软件数据根精确同拒（第二百八十五批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：284C 拒网络抓包
  # 与代理调试软件数据根，但电路仿真软件数据根
  # %LOCALAPPDATA%\LTspice（LTspice 库、符号与
  # 示例）、%PROGRAMDATA%\National Instruments\
  # Circuit Design Suite（Multisim 主元件数据库）、
  # %PROGRAMDATA%\Labcenter Electronics\Proteus 9
  # Professional（Proteus 库、示例与 MCAD 模型）与
  # %APPDATA%\SIMetrix Technologies\SIMetrix800
  # （SIMetrix 用户器件目录与配置）本身三面零
  # 覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删库、符号、元件数据库、模型
  # 与配置，再无恢复。精确相等即拒；专用子目录
  # （LTspice\JarvisData）与普通同名目录照常放行。
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "LTspice" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "National Instruments\Circuit Design Suite" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Labcenter Electronics\Proteus 9 Professional" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SIMetrix Technologies\SIMetrix800" }),
  # 化学结构与分子建模软件数据根精确同拒
  # （第二百八十六批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：285C 拒电路仿真
  # 软件数据根，但化学结构与分子建模软件数据根
  # %LOCALAPPDATA%\OpenChemistry\Avogadro
  # （Avogadro 用户插件与数据）、%USERPROFILE%\
  # chemaxon（MarvinSketch 配置、模板与同源基团
  # 定义）、%PROGRAMDATA%\PerkinElmerInformatics
  # （ChemDraw Items 偏好、模板、昵称与热键）与
  # %LOCALAPPDATA%\UCSF\ChimeraX（ChimeraX
  # 偏好、历史与用户束）本身三面零覆盖——选作
  # 程序/数据/备份目录，卸载递归删连带删插件、
  # 模板、偏好、昵称与束，再无恢复。精确相等即
  # 拒；专用子目录（chemaxon\JarvisData）与普通
  # 同名目录照常放行。
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "OpenChemistry\Avogadro" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE "chemaxon" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "PerkinElmerInformatics" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "UCSF\ChimeraX" }),
  # 显微成像与生物图像分析软件数据根精确同拒
  # （第二百八十七批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：286C 拒化学结构
  # 与分子建模软件数据根，但显微成像与生物图像
  # 分析软件数据根 %USERPROFILE%\.imagej
  # （ImageJ/Fiji IJ_Prefs 偏好）、%APPDATA%\
  # QuPath（QuPath 按版本扩展与用户数据）、
  # %LOCALAPPDATA%\napari（napari 按环境
  # settings.yaml 设置）与 %LOCALAPPDATA%\
  # Micro-Manager（Micro-Manager 用户档案与采集
  # 设置）本身三面零覆盖——选作程序/数据/备份
  # 目录，卸载递归删连带删偏好、扩展、设置与
  # 档案，再无恢复。精确相等即拒；专用子目录
  # （.imagej\JarvisData）与普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".imagej" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "QuPath" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "napari" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Micro-Manager" }),
  # 遥感与地理空间影像处理软件数据根精确同拒
  # （第二百八十八批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：287C 拒显微成像
  # 与生物图像分析软件数据根，但遥感与地理空间
  # 影像处理软件数据根 %APPDATA%\SNAP
  # （ESA SNAP Desktop 配置、偏好与扩展模块）、
  # %USERPROFILE%\.idl（ENVI 偏好、扩展与
  # 自定义代码）、%LOCALAPPDATA%\GlobalMapper
  # （Global Mapper 自定义设置、着色器与在线源）
  # 与 %APPDATA%\ESRI\ArcGISPro（ArcGIS Pro
  # 漫游收藏与设置）本身三面零覆盖——选作程序/
  # 数据/备份目录，卸载递归删连带删配置、偏好、
  # 扩展与设置，再无恢复。精确相等即拒；专用
  # 子目录（SNAP\JarvisData）与普通同名目录
  # 照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SNAP" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".idl" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "GlobalMapper" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ESRI\ArcGISPro" }),
  # 动作捕捉与运动分析软件数据根精确同拒
  # （第二百八十九批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：288C 拒遥感与
  # 地理空间影像处理软件数据根，但动作捕捉与
  # 运动分析软件数据根 %APPDATA%\Kinovea
  # （Kinovea 偏好、插件与镜头标定）、
  # %APPDATA%\Vicon（Vicon Nexus 私有配置）、
  # %APPDATA%\Qualisys（Qualisys QTM 项目预设）
  # 与 %ProgramData%\OptiTrack\Motive
  # （OptiTrack Motive 预设与设备配置）本身三面
  # 零覆盖——选作程序/数据/备份目录，卸载递归
  # 删连带删偏好、配置、预设与设备配置，再无
  # 恢复。精确相等即拒；专用子目录
  # （Kinovea\JarvisData）与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Kinovea" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Vicon" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Qualisys" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "OptiTrack\Motive" }),
  # 医学影像 DICOM 查看与分割软件数据根精确同拒
  # （第二百九十批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：289C 拒动作捕捉
  # 与运动分析软件数据根，但医学影像 DICOM
  # 查看与分割软件数据根 %APPDATA%\RadiAnt
  # （RadiAnt DICOM 查看器设置与 PACS 节点）、
  # %APPDATA%\MicroDicom（MicroDicom 设置与
  # 影像缓存索引）、%APPDATA%\ITK-SNAP
  # （ITK-SNAP 分割预设与工作区）与
  # %APPDATA%\NA-MIC（3D Slicer 扩展与模块
  # 配置）本身三面零覆盖——选作程序/数据/备份
  # 目录，卸载递归删连带删设置、节点、索引、
  # 预设与配置，再无恢复。精确相等即拒；专用
  # 子目录（RadiAnt\JarvisData）与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "RadiAnt" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MicroDicom" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ITK-SNAP" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "NA-MIC" }),
  # 水文与水动力模拟软件数据根精确同拒
  # （第二百九十一批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：290C 拒医学影像
  # DICOM 查看与分割软件数据根，但水文与水动力
  # 模拟软件数据根 %APPDATA%\EPASWMM（EPA SWMM
  # 个人设置）、%APPDATA%\DHI\MIKE+（MIKE+ 用户
  # 偏好与背景地图缓存）、%LOCALAPPDATA%\HEC
  # （HEC-RAS Mapper 地图设置与网络地图定义）与
  # %APPDATA%\Deltares（Deltares CoDeS/Delft3D
  # 模型工作目录与设置）本身三面零覆盖——选作
  # 程序/数据/备份目录，卸载递归删连带删设置、
  # 偏好、缓存与模型工作目录，再无恢复。精确
  # 相等即拒；专用子目录（EPASWMM\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "EPASWMM" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DHI\MIKE+" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "HEC" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Deltares" }),
  # 工业自动化 PLC 编程软件数据根精确同拒
  # （第二百九十二批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：291C 拒水文与
  # 水动力模拟软件数据根，但工业自动化 PLC 编程
  # 软件数据根 %APPDATA%\CODESYS（CODESYS IDE
  # 设置、配置档案与编辑器布局）、
  # %APPDATA%\Siemens\Automation（TIA Portal
  # 用户设置与用户 Add-In）、
  # %LOCALAPPDATA%\Rockwell Automation（Studio
  # 5000 模板、启动器与激活数据）与
  # %APPDATA%\Beckhoff（TwinCAT 库仓库与
  # EtherCAT 缓存）本身三面零覆盖——选作程序/
  # 数据/备份目录，卸载递归删连带删设置、档案、
  # 库与激活数据，再无恢复。精确相等即拒；专用
  # 子目录（CODESYS\JarvisData）与普通同名目录
  # 照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "CODESYS" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Siemens\Automation" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Rockwell Automation" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Beckhoff" }),
  # CAE 工程仿真软件数据根精确同拒
  # （第二百九十三批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：292C 拒工业自动化
  # PLC 编程软件数据根，但 CAE 工程仿真软件数据根
  # %APPDATA%\Ansys（Ansys 各版用户设置与 HPC
  # 许可偏好，官方 Licensing Guide A 级）、
  # %USERPROFILE%\.comsol（COMSOL 各版偏好目录与
  # Model Manager 服务器设置/日志，官方文档 A 级）、
  # %LOCALAPPDATA%\CD-adapco（Simcenter STAR-CCM+
  # 各版用户设置与已存服务器配置，Siemens 官方社区
  # 支持文 B 级）与 %LOCALAPPDATA%\MSC\MSC_Apex
  # （MSC Apex 配置，用户设置/调色板/日志指向，
  # Cadence 厂商社区 B 级）本身三面零覆盖——选作
  # 程序/数据/备份目录，卸载递归删连带删设置、
  # 偏好与配置，再无恢复。精确相等即拒；专用
  # 子目录（Ansys\JarvisData）与普通同名目录
  # 照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Ansys" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".comsol" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "CD-adapco" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "MSC\MSC_Apex" }),
  # 结构工程分析设计软件数据根精确同拒
  # （第二百九十四批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：293C 拒 CAE 工程
  # 仿真软件数据根，但结构工程分析设计软件数据根
  # %LOCALAPPDATA%\Computers and Structures
  # （ETABS/SAP2000 各版用户设置子目录，CSI 官方
  # ReadMe A 级）、%LOCALAPPDATA%\Bentley\Engineering
  # （STAAD.Pro 各版 Default 界面定制/最近文件/
  # 截面映射，Bentley 官方 KB A 级）、
  # %LOCALAPPDATA%\Dlubal（RFEM 6/RSTAB 9 工作
  # 目录与 configs，Dlubal 官方 KB A 级）与
  # %LOCALAPPDATA%\SCIA（SCIAEngineer 各版
  # User.config 热键/布局，SCIA 官方 FAQ A 级）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删设置、定制与配置，再无
  # 恢复。精确相等即拒；专用子目录
  # （Dlubal\JarvisData）与普通同名目录照常放行。
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Computers and Structures" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Bentley\Engineering" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Dlubal" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "SCIA" }),
  # 机械CAD设计软件数据根精确同拒
  # （第二百九十五批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：294C 拒结构工程
  # 分析设计软件数据根，但机械CAD设计软件数据根
  # %APPDATA%\SOLIDWORKS（SOLIDWORKS 各版子目录
  # 日志与应用数据，SOLIDWORKS 官方站 A 级）、
  # %APPDATA%\PTC（Creo Parametric
  # ProENGINEER\Wildfire\.wf\.Settings 界面定制
  # 与 mapkeys，PTC 官方 Help A 级）、
  # %APPDATA%\DassaultSystemes（CATIA/
  # 3DEXPERIENCE CATSettings 用户偏好与定制，
  # Dassault 官方社区 A 级）与
  # %APPDATA%\Bricsys（BricsCAD 各版
  # RoamableRootFolder 定制/绘图样式/支持文件，
  # Bricsys 官方 Help A 级）本身三面零覆盖——
  # 选作程序/数据/备份目录，卸载递归删连带删
  # 设置、定制与支持文件，再无恢复。精确相等
  # 即拒；专用子目录（PTC\JarvisData）与普通
  # 同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SOLIDWORKS" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PTC" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DassaultSystemes" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Bricsys" }),
  # 3D动画与影视制作软件数据根精确同拒
  # （第二百九十六批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：295C 拒机械CAD
  # 设计软件数据根，但3D动画与影视制作软件数据根
  # %APPDATA%\Maxon（Cinema 4D 各版偏好/布局/
  # 快捷键/插件/userrepository 用户资产库，Maxon
  # 官方 support KB A 级）、
  # %LOCALAPPDATA%\Autodesk\3dsMax（3ds Max
  # 各年/语言版用户数据与启动脚本，Autodesk
  # 官方 Help A 级）、%LOCALAPPDATA%\Reallusion
  # （iClone/Character Creator 日志与
  # RLDownloads 下载件，Reallusion 官方论坛
  # A 级）与 %APPDATA%\Luxology（Modo 配置/
  # Configs/Scripts，Foundry 官方 support
  # A 级）本身三面零覆盖——选作程序/数据/备份
  # 目录，卸载递归删连带删设置、定制与用户
  # 资产，再无恢复。精确相等即拒；专用子目录
  # （Maxon\JarvisData）与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Maxon" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Autodesk\3dsMax" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Reallusion" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Luxology" }),
  # 音频插件与混音软件数据根精确同拒
  # （第二百九十七批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：296C 拒3D动画
  # 与影视制作软件数据根，但音频插件与混音软件
  # 数据根 %APPDATA%\FabFilter（Twin/Timeless/
  # Saturn 等各插件 Component Presets 分段
  # 预设，FabFilter 官方 help A 级）、
  # %APPDATA%\Universal Audio（UAD 偏好与
  # Console Sessions 会话，Universal Audio
  # 官方 help A 级）、%APPDATA%\Waves Audio
  # （Waves 插件 Preferences/Caches，Waves
  # 官方 support A 级）与
  # %APPDATA%\Valhalla DSP, LLC（ValhallaRoom/
  # ValhallaUberMod User Presets 用户预设，
  # Valhalla DSP 官方 support/FAQ A 级）本身
  # 三面零覆盖——选作程序/数据/备份目录，卸载
  # 递归删连带删预设、会话与设置，再无恢复。
  # 精确相等即拒；专用子目录
  # （FabFilter\JarvisData）与普通同名目录
  # 照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "FabFilter" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Universal Audio" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Waves Audio" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Valhalla DSP, LLC" }),
  # 母带效果与虚拟乐器软件数据根精确同拒
  # （第二百九十八批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：297C 拒音频插件
  # 与混音软件数据根，但母带效果与虚拟乐器软件
  # 数据根 %APPDATA%\IK Multimedia（TONEX 等各
  # 产品 Settings 设置与日志，IK Multimedia
  # 官方 forum/support A 级）、
  # %APPDATA%\iZotope（Ozone Matching EQ 快照等
  # 各产品数据，iZotope 官方 support A 级）、
  # %APPDATA%\Softube（Console 1 User Presets
  # 用户预设，Softube 官方 user manual A 级）与
  # %APPDATA%\MeldaProduction（各插件 .presets
  # 预设与设置/配置，MeldaProduction 官方
  # documentation A 级）本身三面零覆盖——选作
  # 程序/数据/备份目录，卸载递归删连带删预设与
  # 设置，再无恢复。精确相等即拒；专用子目录
  # （IK Multimedia\JarvisData）与普通同名目录
  # 照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "IK Multimedia" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "iZotope" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Softube" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MeldaProduction" }),
  # DAW与虚拟乐器软件数据根精确同拒
  # （第二百九十九批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：298C 拒母带效果
  # 与虚拟乐器软件数据根，但 DAW 与虚拟乐器软件
  # 数据根 %APPDATA%\Cakewalk（SONAR 各版用户
  # 数据文件夹，Cakewalk 官方 knowledge base
  # A 级）、%APPDATA%\Celemony Software GmbH
  # （Melodyne preferences 偏好文件，Celemony
  # 官方 helpcenter A 级）、%APPDATA%\Spitfire
  # Audio（Settings 设置与 spitfire.properties，
  # Spitfire Audio 官方 support/手册 A 级）与
  # %ProgramData%\Kilohearts（插件工厂内容与
  # 预设等必需文件，Kilohearts 官方 docs A 级）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删用户数据、偏好、设置与
  # 内容，再无恢复。精确相等即拒；专用子目录
  # （Cakewalk\JarvisData）与普通同名目录
  # 照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Cakewalk" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Celemony Software GmbH" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Spitfire Audio" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Kilohearts" }),
  # 虚拟乐器与插件预设软件数据根精确同拒
  # （第三百批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：299C 拒 DAW
  # 与虚拟乐器软件数据根，但虚拟乐器与插件
  # 预设软件数据根 %ProgramData%\Arturia
  # （Presets 工厂/用户预设与 db.db3 预设
  # 索引，Arturia 官方 support FAQ A 级）、
  # %ProgramData%\Spectrasonics（STEAM/SAGE
  # 音色库默认位置，Spectrasonics 官方
  # knowledgebase A 级）、%ProgramData%\Slate
  # Digital（各插件 Presets 预设文件，Slate
  # Digital 官方 support A 级）与
  # %APPDATA%\Toontrack（EZdrummer/Superior3
  # 的 MidiDB MIDI 数据库，Toontrack 官方
  # forum 技术顾问 A 级）本身三面零覆盖——
  # 选作程序/数据/备份目录，卸载递归删连带
  # 删预设、音色库与 MIDI 数据库，再无恢复。
  # 精确相等即拒；专用子目录
  # （Arturia\JarvisData）与普通同名目录
  # 照常放行。
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Arturia" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Spectrasonics" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Slate Digital" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Toontrack" }),
  # 吉他与插件预设软件数据根精确同拒
  # （第三百零一批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：300C 拒虚拟
  # 乐器与插件预设软件数据根，但吉他与插件
  # 预设软件数据根 %ProgramData%\Neural DSP
  # （各插件 Preset Files 预设文件，Neural
  # DSP 官方 user manual A 级）、
  # %APPDATA%\Overloud（TH-U 应用数据与
  # 预设库，Cakewalk 官方 help A 级）、
  # %ProgramData%\UnfilteredAudio（Battalion
  # 工厂预设与 Sample Library 采样库，
  # Unfiltered Audio 官方 FAQ A 级）与
  # %APPDATA%\Two notes Audio Engineering
  # （Torpedo 虚拟箱体 Cabinets，Two notes
  # 官方 wiki manual A 级）本身三面零覆盖——
  # 选作程序/数据/备份目录，卸载递归删连带
  # 删预设、采样库与虚拟箱体，再无恢复。
  # 精确相等即拒；专用子目录
  # （Neural DSP\JarvisData）与普通同名目录
  # 照常放行。
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Neural DSP" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Overloud" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "UnfilteredAudio" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Two notes Audio Engineering" }),
  # 音频插件预设软件数据根精确同拒
  # （第三百零二批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：301C 拒吉他
  # 与插件预设软件数据根，但音频插件预设
  # 软件数据根 %APPDATA%\PositiveGrid（BIAS
  # Amp2 设置文件，Positive Grid 官方 help
  # A 级）、%APPDATA%\Wavesfactory（Equalizer
  # 预设与手册，Wavesfactory 官方 user manual
  # A 级）、%APPDATA%\UnitedPlugins（插件
  # 预设，UnitedPlugins 官方 documentation
  # A 级）与 %APPDATA%\Audiaire（Zenith 预设，
  # Audiaire 官方 user manual A 级）本身三面
  # 零覆盖——选作程序/数据/备份目录，卸载
  # 递归删连带删设置与预设，再无恢复。
  # 精确相等即拒；专用子目录
  # （PositiveGrid\JarvisData）与普通同名目录
  # 照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PositiveGrid" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Wavesfactory" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "UnitedPlugins" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Audiaire" }),
  # 模块与插件预设软件数据根精确同拒
  # （第三百零三批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：301C/302C 拒
  # 吉他与音频插件预设软件数据根，但模块与
  # 插件预设软件数据根 %APPDATA%\Kuassa
  # （Amplifikation 设置文件，Kuassa 用户手册
  # A 级）、%APPDATA%\Voltage（Voltage Modular
  # 模块预设，Cherry Audio 官方 docs A 级）、
  # %APPDATA%\Cableguys（ShaperBox 预设，
  # 预设包指南 B 级）与 %APPDATA%\Sound
  # Particles（Space Controller 用户预设，
  # 用户手册 B 级）本身三面零覆盖——选作
  # 程序/数据/备份目录，卸载递归删连带删
  # 设置与预设，再无恢复。精确相等即拒；
  # 专用子目录（Kuassa\JarvisData）与普通
  # 同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Kuassa" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Voltage" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Cableguys" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Sound Particles" }),
  # 母带插件预设软件数据根精确同拒
  # （第三百零四批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：303C 拒模块与
  # 插件预设软件数据根，但母带插件预设软件
  # 数据根 %APPDATA%\Voxengo（插件设置与预设
  # 文件，Voxengo 官方用户指南 A 级）、
  # %APPDATA%\Klanghelm（DC8C3 用户预设，
  # Klanghelm 官方手册 A 级）、%APPDATA%\Acon
  # Digital（处理器用户预设，Acon Digital 官方
  # 指南 A 级）与 %APPDATA%\Tokyo Dawn Labs
  # （TDR SlickEQ M 配置文件，社区实测记录
  # B 级）本身三面零覆盖——选作程序/数据/
  # 备份目录，卸载递归删连带删设置与预设，
  # 再无恢复。精确相等即拒；专用子目录
  # （Voxengo\JarvisData）与普通同名目录照常
  # 放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Voxengo" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Klanghelm" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Acon Digital" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Tokyo Dawn Labs" }),
  # 音频插件预设与授权软件数据根精确同拒
  # （第三百零五批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：304C 拒母带
  # 插件预设软件数据根，但音频插件预设与授权
  # 软件数据根 %APPDATA%\Plugin Alliance
  # （PA 授权文件夹，Plugin Alliance 官方支持
  # A 级）、%APPDATA%\D16 Group（Sigmund/
  # LuSH-101 预设，D16 官方手册 A 级）、
  # %APPDATA%\Sonarworks（SoundID VoiceAI
  # 预设资产与设置，Sonarworks 官方支持 A 级；
  # LOCALAPPDATA 子目录已拒不覆盖此根）与
  # %APPDATA%\H9 Control（H9 用户预设与预设
  # 列表，Eventide 官方论坛记录 B 级）本身
  # 三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删授权、预设与设置，再无
  # 恢复。精确相等即拒；专用子目录
  # （Plugin Alliance\JarvisData）与普通同名
  # 目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Plugin Alliance" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "D16 Group" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Sonarworks" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "H9 Control" }),
  # 音频插件用户预设软件数据根精确同拒
  # （第三百零六批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：305C 拒音频
  # 插件预设与授权软件数据根，但音频插件用户
  # 预设软件数据根 %PUBLIC%\Documents\
  # Soundtoys（Soundtoys 5 工厂/用户预设，
  # Soundtoys 官方支持 A 级）、Documents\UVI
  # （Falcon User Presets 用户预设，UVI 官方
  # 手册 A 级）、Documents\Blue Cat Audio
  # （各插件 Presets 用户预设与 Skins，Blue
  # Cat Audio 官方手册 A 级）与 Documents\
  # PSPaudioware.com（User Presets 用户预设，
  # PSP 官方手册镜像记录 B 级）本身三面零
  # 覆盖——选作程序/数据/备份目录，卸载递归
  # 删连带删用户预设与皮肤，再无恢复。精确
  # 相等即拒；专用子目录（UVI\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:PUBLIC) { Join-Path (Join-Path $env:PUBLIC "Documents") "Soundtoys" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "UVI" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Blue Cat Audio" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "PSPaudioware.com" }),
  # 音频插件预设与偏好软件数据根精确同拒
  # （第三百零七批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：306C 拒音频
  # 插件用户预设软件数据根，但音频插件预设
  # 与偏好软件数据根 %APPDATA%\KORG
  # （wavestate/modwave/multi-poly native
  # 偏好文件，KORG 官方支持 A 级）、
  # %APPDATA%\SynchroArts（Revoice Pro
  # APT/Doubler 用户预设与会话模板，
  # Synchro Arts 官方手册 A 级）、
  # %APPDATA%\NUGEN Audio（Paragon 用户
  # 预设，NUGEN cookbook 记录 B 级）与
  # %APPDATA%\Modartt（Pianoteq 用户预设
  # 与 MIDI 映射，Modartt 官方论坛记录
  # B 级）本身三面零覆盖——选作程序/数据/
  # 备份目录，卸载递归删连带删用户预设、
  # 模板与偏好，再无恢复。精确相等即拒；
  # 专用子目录（KORG\JarvisData）与普通
  # 同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "KORG" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SynchroArts" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "NUGEN Audio" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Modartt" }),
  # 音频插件厂商预设软件数据根精确同拒
  # （第三百零八批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：307C 拒音频
  # 插件预设与偏好软件数据根，但音频插件
  # 厂商预设软件数据根 %APPDATA%\Cytomic
  # （The Glue/The Drop 预设与 Settings
  # 设置，卸载残留记录 B 级）、
  # %APPDATA%\LiquidSonics（Seventh Heaven
  # Professional User Presets 用户预设，
  # 评测记录 B 级）、Documents\Sugar Bytes
  # （各插件 Presets 工厂/用户预设，
  # Sugar Bytes 官方手册 A 级）与
  # Documents\Sonnox（Oxford 用户预设
  # Presets，Sonnox 官方支持 A 级）本身
  # 三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删用户预设与设置，再无
  # 恢复。精确相等即拒；专用子目录
  # （Cytomic\JarvisData）与普通同名目录
  # 照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Cytomic" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "LiquidSonics" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Sugar Bytes" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Sonnox" }),
  # 模拟器用户数据根精确同拒（第三百零九批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：Documents\iRacing
  # （setups/replays/paints，iRacing 官方支持
  # A 级）、Documents\Assetto Corsa
  # （setups/replays）、Documents\Automobilista 2
  # （setups）与 Saved Games\DCS
  # （config/missions）本身三面零覆盖——选作
  # 程序/数据/备份目录，卸载递归删连带删用户
  # 调校与设置，再无恢复。精确相等即拒；
  # 专用子目录与普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "iRacing" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Assetto Corsa" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Automobilista 2" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Saved Games") "DCS" }),
  # 影音创作用户数据根精确同拒（第三百一十批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Adobe\Premiere Pro（auto-save/
  # previews）、AppData\Roaming\Adobe\After
  # Effects（settings）、AppData\Roaming\
  # Blackmagic Design\DaVinci Resolve
  # （config/database）与 Documents\
  # Image-Line\FL Studio（projects/presets）
  # 本身三面零覆盖——选作程序/数据/备份
  # 目录，卸载递归删连带删用户工程与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents\Adobe") "Premiere Pro" }),
    $(if ($env:APPDATA) { Join-Path (Join-Path $env:APPDATA "Adobe") "After Effects" }),
    $(if ($env:APPDATA) { Join-Path (Join-Path $env:APPDATA "Blackmagic Design") "DaVinci Resolve" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents\Image-Line") "FL Studio" }),
  # 游戏开发书库用户数据根精确同拒（第三百一十一批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Unreal Projects（projects）、
  # %LOCALAPPDATA%\UnrealEngine（derived
  # data/config）、Documents\Calibre Library
  # （books/metadata）与 %APPDATA%\calibre
  # （settings/plugins）本身三面零覆盖——
  # 选作程序/数据/备份目录，卸载递归删连带
  # 删用户工程与书库，再无恢复。精确相等
  # 即拒；专用子目录与普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Unreal Projects" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "UnrealEngine" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Calibre Library" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "calibre" }),
  # Jupyterconda用户数据根精确同拒（第三百一十二批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # %USERPROFILE%\.jupyter（config/kernels）、
  # %APPDATA%\jupyter（runtime/config）、
  # %USERPROFILE%\miniconda3 与
  # %USERPROFILE%\anaconda3（envs/packages）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删配置与整套 Python 环境，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".jupyter" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "jupyter" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE "miniconda3" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE "anaconda3" }),
  # NavicatMobaXterm用户数据根精确同拒（第三百一十三批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Navicat（连接配置）、
  # %APPDATA%\PremiumSoft\Navicat（设置）、
  # Documents\MobaXterm（会话/宏）与
  # %APPDATA%\MobaXterm（配置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删数据库/远程会话与凭证，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Navicat" }),
    $(if ($env:APPDATA) { Join-Path (Join-Path $env:APPDATA "PremiumSoft") "Navicat" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "MobaXterm" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MobaXterm" }),
  # ResolumevMix用户数据根精确同拒（第三百一十四批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Resolume Arena（演出工程）、
  # %APPDATA%\Resolume Arena（偏好）、
  # Documents\vMix（预设）与
  # %APPDATA%\vMix（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删现场演出工程/预设与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Resolume Arena" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Resolume Arena" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "vMix" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "vMix" }),
  # TouchDesignerMadMapper用户数据根精确同拒（第三百一十五批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Derivative（工程）、
  # %APPDATA%\Derivative（偏好）、
  # Documents\MadMapper（演出）与
  # %APPDATA%\MadMapper（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删现场演出工程与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Derivative" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Derivative" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "MadMapper" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MadMapper" }),
  # BitwigReason用户数据根精确同拒（第三百一十六批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Bitwig Studio（工程）、
  # %APPDATA%\Bitwig Studio（设置）、
  # Documents\Reason（歌曲）与
  # %APPDATA%\Reason（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删音乐工程与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Bitwig Studio" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Bitwig Studio" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Reason" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Reason" }),
  # KiCadEAGLE用户数据根精确同拒（第三百一十七批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\KiCad（工程）、
  # %APPDATA%\kicad（设置）、
  # Documents\EAGLE（工程）与
  # %APPDATA%\Eagle（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删电路板工程与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "KiCad" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "kicad" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "EAGLE" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Eagle" }),
  # AltiumDipTrace用户数据根精确同拒（第三百一十八批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Altium（工程）、
  # %APPDATA%\Altium（设置）、
  # Documents\DipTrace（工程）与
  # %APPDATA%\DipTrace（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删电路板工程与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Altium" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Altium" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "DipTrace" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DipTrace" }),
  # OrCADEasyEDA用户数据根精确同拒（第三百一十九批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\OrCAD（工程）、
  # %APPDATA%\OrCAD（设置）、
  # Documents\EasyEDA（工程）与
  # %APPDATA%\EasyEDA（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删电路板工程与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "OrCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "OrCAD" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "EasyEDA" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "EasyEDA" }),
  # PADSZuken用户数据根精确同拒（第三百二十批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\PADS（工程）、
  # %APPDATA%\PADS（设置）、
  # Documents\Zuken（工程）与
  # %APPDATA%\Zuken（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删电路板工程与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "PADS" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PADS" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Zuken" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Zuken" }),
  # XpeditionDesignSpark用户数据根精确同拒（第三百二十一批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Xpedition（工程）、
  # %APPDATA%\Xpedition（设置）、
  # Documents\DesignSpark（工程）与
  # %APPDATA%\DesignSpark（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删电路板工程与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Xpedition" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Xpedition" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "DesignSpark" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DesignSpark" }),
  # AllegroPulsonix用户数据根精确同拒（第三百二十二批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Allegro（工程）、
  # %APPDATA%\Allegro（设置）、
  # Documents\Pulsonix（工程）与
  # %APPDATA%\Pulsonix（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删电路板工程与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Allegro" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Allegro" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Pulsonix" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Pulsonix" }),
  # CircuitMakerEPLAN用户数据根精确同拒（第三百二十三批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\CircuitMaker（工程）、
  # %APPDATA%\CircuitMaker（设置）、
  # Documents\EPLAN（工程）与
  # %APPDATA%\EPLAN（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删电路板/电气工程与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "CircuitMaker" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "CircuitMaker" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "EPLAN" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "EPLAN" }),
  # LibreCADQCAD用户数据根精确同拒（第三百二十四批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\LibreCAD（图纸）、
  # %APPDATA%\LibreCAD（设置）、
  # Documents\QCAD（图纸）与
  # %APPDATA%\QCAD（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 图纸与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "LibreCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "LibreCAD" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "QCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "QCAD" }),
  # DraftSightZWCAD用户数据根精确同拒（第三百二十五批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\DraftSight（图纸）、
  # %APPDATA%\DraftSight（设置）、
  # Documents\ZWCAD（图纸）与
  # %APPDATA%\ZWCAD（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 图纸与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "DraftSight" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DraftSight" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "ZWCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ZWCAD" }),
  # nanoCADSolidWorks用户数据根精确同拒（第三百二十六批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\nanoCAD（图纸）、
  # %APPDATA%\nanoCAD（设置）、
  # Documents\SolidWorks（图纸）与
  # %APPDATA%\SolidWorks（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 图纸与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "nanoCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "nanoCAD" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "SolidWorks" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SolidWorks" }),
  # GstarCADCAXA用户数据根精确同拒（第三百二十七批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\GstarCAD（图纸）、
  # %APPDATA%\GstarCAD（设置）、
  # Documents\CAXA（图纸）与
  # %APPDATA%\CAXA（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 图纸与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "GstarCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GstarCAD" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "CAXA" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "CAXA" }),
  # AutoCADArchiCAD用户数据根精确同拒（第三百二十八批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\AutoCAD（图纸）、
  # %APPDATA%\AutoCAD（设置）、
  # Documents\ArchiCAD（图纸）与
  # %APPDATA%\ArchiCAD（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 图纸与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "AutoCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "AutoCAD" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "ArchiCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ArchiCAD" }),
  # RhinoFusion360用户数据根精确同拒（第三百二十九批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Rhino（模型）、
  # %APPDATA%\Rhino（设置）、
  # Documents\Fusion360（模型）与
  # %APPDATA%\Fusion360（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 模型与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Rhino" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Rhino" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Fusion360" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Fusion360" }),
  # SolidEdgeInventor用户数据根精确同拒（第三百三十批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\SolidEdge（模型）、
  # %APPDATA%\SolidEdge（设置）、
  # Documents\Inventor（模型）与
  # %APPDATA%\Inventor（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 模型与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "SolidEdge" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SolidEdge" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Inventor" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Inventor" }),
  # CATIACreo用户数据根精确同拒（第三百三十一批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\CATIA（模型）、
  # %APPDATA%\CATIA（设置）、
  # Documents\Creo（模型）与
  # %APPDATA%\Creo（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 模型与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "CATIA" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "CATIA" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Creo" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Creo" }),
  # NXZW3D用户数据根精确同拒（第三百三十二批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\NX（模型）、
  # %APPDATA%\NX（设置）、
  # Documents\ZW3D（模型）与
  # %APPDATA%\ZW3D（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 模型与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "NX" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "NX" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "ZW3D" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ZW3D" }),
  # TurboCADIronCAD用户数据根精确同拒（第三百三十三批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\TurboCAD（图纸）、
  # %APPDATA%\TurboCAD（设置）、
  # Documents\IronCAD（模型）与
  # %APPDATA%\IronCAD（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 图纸、模型与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "TurboCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "TurboCAD" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "IronCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "IronCAD" }),
  # AlibreKeyCreator用户数据根精确同拒（第三百三十四批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Alibre（模型）、
  # %APPDATA%\Alibre（设置）、
  # Documents\KeyCreator（模型）与
  # %APPDATA%\KeyCreator（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 模型、图纸与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Alibre" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Alibre" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "KeyCreator" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "KeyCreator" }),
  # MastercamGibbsCAM用户数据根精确同拒（第三百三十五批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Mastercam（模型）、
  # %APPDATA%\Mastercam（设置）、
  # Documents\GibbsCAM（模型）与
  # %APPDATA%\GibbsCAM（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Mastercam" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Mastercam" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "GibbsCAM" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GibbsCAM" }),
  # PowerMillFeatureCAM用户数据根精确同拒（第三百三十六批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\PowerMill（模型）、
  # %APPDATA%\PowerMill（设置）、
  # Documents\FeatureCAM（模型）与
  # %APPDATA%\FeatureCAM（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "PowerMill" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PowerMill" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "FeatureCAM" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "FeatureCAM" }),
  # ESPRITEdgecam用户数据根精确同拒（第三百三十七批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\ESPRIT（模型）、
  # %APPDATA%\ESPRIT（设置）、
  # Documents\Edgecam（模型）与
  # %APPDATA%\Edgecam（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "ESPRIT" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ESPRIT" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Edgecam" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Edgecam" }),
  # SolidCAMCAMWorks用户数据根精确同拒（第三百三十八批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\SolidCAM（模型）、
  # %APPDATA%\SolidCAM（设置）、
  # Documents\CAMWorks（模型）与
  # %APPDATA%\CAMWorks（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "SolidCAM" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SolidCAM" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "CAMWorks" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "CAMWorks" }),
  # hyperMILLWorkNC用户数据根精确同拒（第三百三十九批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\hyperMILL（模型）、
  # %APPDATA%\hyperMILL（设置）、
  # Documents\WorkNC（模型）与
  # %APPDATA%\WorkNC（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "hyperMILL" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "hyperMILL" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "WorkNC" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "WorkNC" }),
  # TebisCimatron用户数据根精确同拒（第三百四十批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Tebis（模型）、
  # %APPDATA%\Tebis（设置）、
  # Documents\Cimatron（模型）与
  # %APPDATA%\Cimatron（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Tebis" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Tebis" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Cimatron" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Cimatron" }),
  # VISIAlphacam用户数据根精确同拒（第三百四十一批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\VISI（模型）、
  # %APPDATA%\VISI（设置）、
  # Documents\Alphacam（模型）与
  # %APPDATA%\Alphacam（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "VISI" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "VISI" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Alphacam" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Alphacam" },
  # TopSolidSURFCAM用户数据根精确同拒（第三百四十二批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\TopSolid（模型）、
  # %APPDATA%\TopSolid（设置）、
  # Documents\SURFCAM（模型）与
  # %APPDATA%\SURFCAM（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "TopSolid" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "TopSolid" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "SURFCAM" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SURFCAM" }),
  # SprutCAMDeskProto用户数据根精确同拒（第三百四十三批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\SprutCAM（模型）、
  # %APPDATA%\SprutCAM（设置）、
  # Documents\DeskProto（模型）与
  # %APPDATA%\DeskProto（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "SprutCAM" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SprutCAM" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "DeskProto" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DeskProto" }),
  # BobCADArtCAM用户数据根精确同拒（第三百四十四批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\BobCAD（模型）、
  # %APPDATA%\BobCAD（设置）、
  # Documents\ArtCAM（模型）与
  # %APPDATA%\ArtCAM（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "BobCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "BobCAD" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "ArtCAM" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ArtCAM" }),
  # CarvecoSheetCAM用户数据根精确同拒（第三百四十五批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Carveco（模型）、
  # %APPDATA%\Carveco（设置）、
  # Documents\SheetCAM（模型）与
  # %APPDATA%\SheetCAM（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Carveco" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Carveco" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "SheetCAM" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SheetCAM" })
  )
  foreach ($root in $exactRoots) {
    if ($root -and $full -ieq ([System.IO.Path]::GetFullPath($root).TrimEnd("\"))) { throw $reject }
  }
  # 盘根系统托管根精确同拒（第一百四十八批 C，同 ISS 两危险根
  # 判定、NSI JarvisRejectSharedRootExact）：147C 拒本地 shell
  # 缓存根、138C 至 146C 拒共享/别名/内容/容器/同步/shell 根，
  # 但盘根系统托管根三面零覆盖——任意盘直子的 $Recycle.Bin/
  # System Volume Information/Config.Msi/MSOCache 与系统盘
  # 直子的 PerfLogs/Recovery/Boot/EFI 本身可选作程序/数据/
  # 备份目录：账号库与 Key 落进回收站/还原点/MSI 缓存/恢复
  # 与引导树，清空回收站、磁盘清理与系统还原例行处置，卸载
  # 递归删连带整棵托管树。精确相等即拒；专用子目录
  # （$Recycle.Bin\JarvisData 等）与非系统盘同名普通目录
  # （D:\Recovery、D:\Boot）照常放行。
  # 系统盘升级暂存根精确同拒（第一百四十九批 C，同 ISS 两危险
  # 根判定、NSI JarvisRejectSharedRootExact）：148C 拒盘根系统
  # 托管根，但系统盘直子的 Windows.old/$WINDOWS.~BT/
  # $WINDOWS.~WS/$WinREAgent/$GetCurrent/$SysReset/ESD/
  # Windows10Upgrade 升级暂存与旧系统回滚根三面零覆盖——选作
  # 程序/数据/备份目录，账号库与 Key 落进磁盘清理/存储感知/
  # 升级完成例行整树删除的树（Windows.old 约十日后自动清），
  # 卸载递归删连带回滚与暂存整树。只认系统盘根直子精确相等
  # （$-名用单引号防插值）；专用子目录（Windows.old\JarvisData
  # 等）与非系统盘同名普通目录（D:\Windows.old、D:\ESD）放行。
  if ($full -match '^[A-Za-z]:\\(\$Recycle\.Bin|System Volume Information|Config\.Msi|MSOCache)$') { throw $reject }
  if ($env:SystemRoot) {
    $sysDriveRoot = [System.IO.Path]::GetPathRoot($env:SystemRoot)
    foreach ($managed in @("PerfLogs", "Recovery", "Boot", "EFI",
        "Windows.old", '$WINDOWS.~BT', '$WINDOWS.~WS', '$WinREAgent',
        '$GetCurrent', '$SysReset', "ESD", "Windows10Upgrade")) {
      if ($full -ieq ($sysDriveRoot + $managed)) { throw $reject }
    }
  }
}

# 8.3 短名别名段判定（第一百三十七批 C，同 ISS
# HasShortNameSegment、NSI JarvisGuardInstDir 与卸载删数据
# 护栏）：129C 至 136C 各别名拼写均已进护栏，NTFS 8.3 短名
# 是同一别名的另一拼写且三面零覆盖——PROGRA~1 是 Program
# Files 本身、用户 profile 短名是用户根、DOCUME~1 是文档
# 目录，GetFullPath 不展开短名，原始字符串前缀/精确根全认
# 不出，程序目录选短名根、数据/备份选 profile 短名根全放
# 行装进共享根，数据嵌程序长名目录的短名拼写亦绕嵌套判
# 定，登记/marker 指短名拼写时卸载删数据把别名树摆到递归
# 删确认前。段主干为别名形（1 至 6 字符加波浪号加数字、
# 主干总长不超过 8、可选不超过 3 字符扩展名）即拒；长主
# 干含波浪号数字（MyBackup~1）、波浪号后非数字、长扩展名
# 与段内点/空格合法名不是别名形，存量目录不误伤。
function Test-HasShortNameSegment([string]$Path) {
  foreach ($segment in $Path.Split("\")) {
    if (-not $segment) { continue }
    $stem = ($segment.Split("."))[0]
    if ($stem.Length -le 8 -and $segment -match '^[^. ~]{1,6}~[0-9]+(\.[^. ]{1,3})?$') {
      return $true
    }
  }
  return $false
}

# 写盘前预检（第二十六批 C，与 ISS PrepareToInstall 同口径）：保留名/
# 尾点尾空格、数据目录护栏、路径长、可写、空间、备份根推导全部在
# 停服/清根/复制之前判定，拒绝时零改动。此前 zip 面先停服清根、复制
# 中途才因空间/路径/源缺件失败，正在运行的旧版已被破坏。
function Assert-DirNameUsable([string]$Path, [string]$Label) {
  # 连续反斜杠三面一致（第一百二十九批 C，同 ISS DirNameIssue 与
  # 两危险根判定、NSI JarvisCheckDirName 与 JarvisGuardInstDir）：
  # 本面护栏经 GetFullPath 折叠空段后判定，双斜杠系统树路径折叠
  # 后被拒；ISS/NSI 原始字符串前缀判定被空段绕过（双斜杠
  # Windows/JarvisData 树、数据嵌程序目录全放行装进真实树，
  # 登记原样双斜杠后换面升级被本护栏挡死，卸载删树护栏同绕）。
  # 三面同拒空段零改动；跳过前两字符查，UNC 首双斜杠放行，
  # 合法存量目录名无空段不误伤。
  if ($Path.Length -gt 2 -and $Path.Substring(2) -match '\\\\') {
    throw "$Label 不可用：$Path（路径含连续反斜杠，中间有空目录段）。未改动任何文件；请改选普通目录名（默认 D:\Jarvis / D:\JarvisData）。"
  }
  # 正斜杠分隔符三面一致（第一百三十批 C，同 ISS DirNameIssue 与
  # 两危险根判定、NSI JarvisCheckDirName 与 JarvisGuardInstDir）：
  # 本面护栏经 GetFullPath 把 / 规范化为反斜杠后判定，混写系统
  # 树路径规范化后被拒；ISS/NSI 原始字符串前缀判定只认反斜杠
  # 为段界、名字分段只切反斜杠，C:\Windows/Jarvis 程序目录、
  # C:\Windows/JarvisData 数据目录、数据嵌程序目录 D:\Jarvis/data
  # 全绕过危险根/嵌套护栏装进真实树（Win32 建目录认 / 为分隔
  # 符），登记原样混写后换面升级被本护栏挡死，卸载删树护栏同
  # 绕。三面同拒正斜杠零改动；合法目录名本身不含 /（它是分隔
  # 符不是名字字符），规范存量登记不误伤。
  if ($Path -match '/') {
    throw "$Label 不可用：$Path（路径含正斜杠分隔符）。未改动任何文件；请改用反斜杠分隔的普通路径（默认 D:\Jarvis / D:\JarvisData）。"
  }
  # 8.3 短名别名段三面一致（第一百三十七批 C，同 ISS
  # DirNameIssue、NSI JarvisCheckDirName 程序目录+数据/备份
  # 经本预检同享）：短名是系统/用户根的别名拼写，护栏认不
  # 出，预检点名拒绝零改动，请改用完整长目录名。
  if (Test-HasShortNameSegment $Path) {
    throw "$Label 不可用：$Path（路径含 8.3 短名别名段，例如 PROGRA~1 是 Program Files 的短名，那是系统/用户目录的别名拼写）。未改动任何文件；请改用完整长目录名（默认 D:\Jarvis / D:\JarvisData）。"
  }
  # 用原始路径分段（GetFullPath 会规范化尾点/尾空格，查不出来）。
  $rest = $Path
  if ($rest -match '^[A-Za-z]:\\') { $rest = $rest.Substring(3) }
  # 保留设备名完整集三面一致（第一百三十二批 C，同 ISS DirNameIssue、
  # NSI JarvisCheckDirName 程序目录+数据/备份经本预检同享）：此前三面
  # 清单只到 CON/PRN/AUX/NUL + COM1-9/LPT1-9，漏了 Windows 同样保留
  # 的控制台设备名 CONIN$/CONOUT$ 与上标数字形 COM¹/COM²/COM³、
  # LPT¹/LPT²/LPT³（微软命名规则把上标数字读作数字，带扩展名同样
  # 保留）——段含这类名字的程序/数据/备份目录一路放行预检（可写
  # 探写只碰最近已存在祖先），停服/清根之后建目录才由 OS 报错中途
  # 失败。预检同集零改动拒绝；COM0/LPT0 是 Win32 可建的合法名（仅
  # OneDrive/SharePoint 拦截），不拒绝、不误伤存量目录。
  $reserved = @("CON", "PRN", "AUX", "NUL", 'CONIN$', 'CONOUT$',
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
    "COM¹", "COM²", "COM³", "LPT¹", "LPT²", "LPT³")
  foreach ($segment in $rest.Split("\")) {
    if (-not $segment) { continue }
    # . / .. 点段三面一致（第一百三十一批 C，同 ISS DirNameIssue 与
    # 两危险根判定、NSI JarvisCheckDirName 与 JarvisGuardInstDir）：
    # 本面此前显式跳过点段，-InstallDir D:\Foo\..\Jarvis 与同类
    # -DataDir/-BackupRoot 经 GetFullPath 护栏判定后装进解析树、
    # 原样登记 marker/注册表/HKCU Environment，换面 ISS/NSI 覆盖
    # 升级被名字预检（尾点判定）挡死无受支持升级路径，卸载期点
    # 段登记更绕 ISS/NSI 原始字符串前缀删树护栏。预检同拒点段零
    # 改动；合法目录名本身不是 . / ..，规范存量登记不误伤。
    if ($segment -eq "." -or $segment -eq "..") {
      throw "$Label 不可用：$Path（路径含 . / .. 点段）。未改动任何文件；请改用不带点段的普通路径（默认 D:\Jarvis / D:\JarvisData）。"
    }
    # 非法字符三面一致（第一百二十八批 C，同 ISS DirNameIssue、NSI
    # JarvisCheckDirName 程序目录+数据/备份经本预检同享）：此前只查
    # 保留名/尾点尾空格，段含 * ? 双引号 < > | 或段内冒号（ADS 流
    # 名）一路放行到停服/清根/复制阶段才由 OS 英文报错中途失败，
    # 冒号更可能建出数据流而非目录。写盘前预检同集零改动拒绝；
    # 合法 [ ]/反引号（127C 字面化）不拒绝。
    if ($segment -match '[*?"<>|:]') {
      throw "$Label 不可用：$Path（「$segment」含 Windows 目录名不允许的字符 * ? 双引号 < > | :，这样的目录建不出来）。未改动任何文件；请改选普通目录名（默认 D:\Jarvis / D:\JarvisData）。"
    }
    if ($segment.EndsWith(".") -or $segment.EndsWith(" ")) {
      throw "$Label 不可用：$Path（「$segment」以点或空格结尾，Windows 会自动去掉，记录的路径会对不上）。请改选普通目录名（默认 D:\Jarvis / D:\JarvisData）。"
    }
    $stem = ($segment.Split("."))[0].ToUpperInvariant()
    if ($reserved -contains $stem) {
      throw "$Label 不可用：$Path（「$segment」是 Windows 保留设备名，不能用作目录名）。请改选普通目录名（默认 D:\Jarvis / D:\JarvisData）。"
    }
  }
}

function Assert-SafeDataDir([string]$Path) {
  # 与 ISS IsProtectedProgramDir 同口径：数据不得落在 Program Files 树
  # （含非管理员 autopf 的 %LOCALAPPDATA%\Programs），卸载/升级会被连带清理。
  $protected = @(
    $env:ProgramFiles, ${env:ProgramFiles(x86)},
    (Join-Path $env:LOCALAPPDATA "Programs")
  )
  foreach ($tree in $protected) {
    if ($tree -and (Test-SameOrChildDir $Path $tree)) {
      throw "数据目录不能放在 Program Files 里：$Path。那里属于程序目录，卸载、升级或系统清理都可能删掉你的账号与记忆；请改选普通数据目录（默认 D:\JarvisData）。"
    }
  }
}

# 数据/备份危险根预检（第一百二十四批 C，同 ISS
# IsDangerousDedicatedDir、NSI 经本预检同享，卸载删数据护栏
# 同 NSI 95C 精确根集）：程序目录 24C 已拒盘根/系统树/用户
# 目录根，数据此前只拒 Program Files 树、备份只查名/可写/
# 嵌套——-DataDir D:\ / %USERPROFILE%（桌面/文档/
# LOCALAPPDATA/APPDATA/TEMP 本身）/ C:\Windows\... 与同类
# -BackupRoot 全放行装成，账号库与 Key 写进共享根；卸载删
# 数据时 NSI 95C 拒绝询问（秘密无受支持干净移除路径），ISS
# 此前却把整棵共享树摆到 DelTree 确认前。数据与备份必须是
# 专用目录：盘根/相对路径、Windows 与 System32 树、用户
# 目录根精确集一律在探写/停服/清根/复制之前零改动拒绝
# （子目录如桌面\JarvisData 放行）。
function Assert-SafeDedicatedDir([string]$Path, [string]$Label) {
  # 相对/盘符相对路径三面一致（第一百二十六批 C，同 ISS
  # IsDangerousDedicatedDir 盘符相对判定、NSI /DATA=、/BACKUPS=
  # 经本预检同享）：此前先做全路径规范化把 -DataDir JarvisData /
  # D:JarvisData 按安装 cwd 掩盖成绝对路径放行，marker/登记
  # 原样相对值，应用按启动 cwd 解析致数据分裂看似丢失、卸载
  # 删数据解析到另一棵树。原始路径须带盘符绝对（UNC 子目录
  # 同 ISS 口径仍放行），先于规范化查。
  if ($Path -notmatch '^[A-Za-z]:\\' -and $Path -notmatch '^\\\\') {
    throw "$Label 必须是带盘符的绝对路径：$Path。相对路径会按每次运行的工作目录解析，数据与备份会落到意想不到的位置。未改动任何文件；请改选专用目录（数据默认 D:\JarvisData、备份默认 D:\JarvisBackups）后重试。"
  }
  # 设备命名空间别名三面一致（第一百三十五批 C，同 ISS
  # IsDangerousDedicatedDir/IsDeviceNamespaceDir、NSI 卸载删数据
  # 护栏，/DATA=、/BACKUPS= 经本预检同享）：133C 拒共享根本身、
  # 134C 拒管理共享，但 Win32 设备命名空间前缀是同一别名的另一
  # 拼写——主机是本机时设备前缀加 UNC 加 localhost 加 C$ 加
  # Windows 即本地系统树、设备前缀加盘符加 Users 加用户即用户
  # 根、Volume GUID 形式同理，系统树前缀/精确根/共享段判定全
  # 认不出（共享段是问号或点段）。安装期此前只靠名字预检顺带
  # 拒绝（问号非法字符、点段），专用目录判定本身不认此别名，
  # 登记/marker 指设备前缀时卸载删数据把别名树摆到递归删确认
  # 前。设备命名空间前缀绝不是专用数据/备份目录，原始路径零
  # 改动拒绝；普通盘符目录与专用共享子目录照常放行，程序目录
  # 本就拒一切双反斜杠路径。
  if ($Path -match '^\\\\[?.]\\') {
    throw "$Label 不能用设备命名空间路径：$Path。那是系统/用户目录的别名拼写，账号、聊天记录与升级备份会落进别名指向的整棵目录，卸载删除数据时更会连带整树。未改动任何文件；请改选本机专用目录（数据默认 D:\JarvisData、备份默认 D:\JarvisBackups）或专用共享子目录（例如 \\nas\share\JarvisData）后重试。"
  }
  # 尾点/尾空格段三面一致（第一百三十六批 C，同 ISS
  # IsDangerousDedicatedDir/HasTrailingDotOrSpaceSegment、NSI
  # 卸载删数据护栏，/DATA=、/BACKUPS= 经本预检同享）：129C
  # 空段、130C 正斜杠、131C 点段拼写均已进判定，段尾点/尾
  # 空格（Win32 规范化静默剥除，用户根/Windows 加尾点或尾
  # 空格即整棵树的别名拼写）此前只靠名字预检顺带拒绝，专
  # 用目录判定本身不认，登记/marker 指此拼写时卸载删数据
  # 把别名树摆到递归删确认前。原始路径零改动拒绝
  # （GetFullPath 会规范化剥除，须查原始串）；段内点/空格
  # 合法名（My.Data、Jarvis Data）与专用共享子目录照常放行。
  if ($Path.TrimEnd("\") -match '[. ]\\|[. ]$') {
    throw "$Label 不能含尾点/尾空格目录段：$Path。Windows 会自动去掉段尾的点/空格，那是系统/用户目录的别名拼写，账号、聊天记录与升级备份会落进别名指向的整棵目录，卸载删除数据时更会连带整树。未改动任何文件；请改选本机专用目录（数据默认 D:\JarvisData、备份默认 D:\JarvisBackups）或专用共享子目录（例如 \\nas\share\JarvisData）后重试。"
  }
  # 8.3 短名别名段三面一致（第一百三十七批 C，同 ISS
  # IsDangerousDedicatedDir/HasShortNameSegment、NSI 卸载删
  # 数据护栏，/DATA=、/BACKUPS= 经本预检同享）：短名是系统/
  # 用户根的别名拼写，专用目录判定本身此前不认，登记/marker
  # 指短名拼写时卸载删数据把别名树摆到递归删确认前。原始
  # 路径零改动拒绝；长主干含波浪号数字等非别名形合法名与
  # 专用共享子目录照常放行。
  if (Test-HasShortNameSegment $Path) {
    throw "$Label 不能含 8.3 短名别名段：$Path。那是系统/用户目录的别名拼写（例如 PROGRA~1 是 Program Files 的短名），账号、聊天记录与升级备份会落进别名指向的整棵目录，卸载删除数据时更会连带整树。未改动任何文件；请改用完整长目录名的本机专用目录（数据默认 D:\JarvisData、备份默认 D:\JarvisBackups）或专用共享子目录（例如 \\nas\share\JarvisData）后重试。"
  }
  # UNC 共享根三面一致（第一百三十三批 C，同 ISS
  # IsDangerousDedicatedDir/IsUncShareRoot、NSI 卸载删数据
  # 护栏，/DATA=、/BACKUPS= 经本预检同享）：126C 放行 UNC
  # 子目录（网络盘数据警告后可用），但共享根本身
  # \\nas\share 是盘根 D:\ 的 UNC 等价物——124C 只拒盘根，
  # 本预检此前只查长度与 UNC 前缀，共享根作数据/备份目录
  # 全放行，账号库与 Key 散落整个共享文件夹，卸载删数据
  # 更把整共享摆到递归删确认前连带删无关文件。专用目录
  # 必须在共享根之下至少一层（\\nas\share\JarvisData
  # 放行）；裸 \\nas 与共享根本身在 GetFullPath 之前按
  # 原始路径零改动拒绝。
  if ($Path.TrimEnd("\") -match '^\\\\[^\\]+(\\[^\\]+)?$') {
    throw "$Label 不能是 UNC 共享根：$Path。账号、聊天记录与升级备份必须放在专用目录里；共享根本身是整个共享文件夹，卸载删除数据时会连带整共享。请改选共享根之下的专用目录（例如 \\nas\share\JarvisData）。未改动任何文件。"
  }
  # UNC 管理共享三面一致（第一百三十四批 C，同 ISS
  # IsDangerousDedicatedDir/IsUncAdminShare、NSI 卸载删数据
  # 护栏，/DATA=、/BACKUPS= 经本预检同享）：133C 拒共享根本身、
  # 124C 拒本地系统/用户根，但管理共享是整盘别名——主机是本机
  # （localhost/本机名/本机 IP）时 \\localhost\C$\Windows\
  # JarvisData 即本地系统树、\\localhost\C$\Users\<用户> 即
  # 用户根、\\localhost\D$\Jarvis\data 更嵌进程序目录，系统树
  # 前缀/精确根/程序数据嵌套判定全认不出别名，账号库与 Key
  # 装进系统树、卸载删数据把该树摆到递归删确认前。ADMIN$ 是
  # Windows 目录本身的同类别名。盘符$/ADMIN$ 在任何主机上都
  # 不是专用数据共享（整盘/系统根暴露、需管理员凭据），数据/
  # 备份目录在其下零改动拒绝；专用共享子目录
  # （\\nas\share\JarvisData，126C/133C）照常放行，程序目录
  # 本就拒一切 UNC 路径。
  if ($Path -match '^\\\\[^\\]+\\([A-Za-z]\$|ADMIN\$)(\\|$)') {
    throw "$Label 不能放在 UNC 管理共享（盘符`$ / ADMIN`$）下：$Path。那是整盘或 Windows 目录的别名，账号、聊天记录与升级备份会落进系统树，卸载删除数据时更会连带整棵目录。未改动任何文件；请改选本机专用目录（数据默认 D:\JarvisData、备份默认 D:\JarvisBackups）或专用共享子目录（例如 \\nas\share\JarvisData）后重试。"
  }
  $full = [System.IO.Path]::GetFullPath($Path).TrimEnd("\")
  $reject = "$Label 不能是盘根、系统目录或用户目录根：$Path。账号、聊天记录与升级备份必须放在专用目录里；放在共享根目录，卸载删除数据或备份保留清理时会连带整棵目录。未改动任何文件；请改选专用目录（数据默认 D:\JarvisData、备份默认 D:\JarvisBackups）后重试。"
  if ($full.Length -le 3 -or ($full -notmatch '^[A-Za-z]:\\' -and $full -notmatch '^\\\\')) { throw $reject }
  foreach ($tree in @($env:SystemRoot, (Join-Path $env:SystemRoot "System32"))) {
    if ($tree -and (Test-SameOrChildDir $full $tree)) { throw $reject }
  }
  # 共享系统根精确同拒（第一百三十八批 C，同 ISS
  # IsDangerousDedicatedDir、NSI 卸载删数据护栏，/DATA=、
  # /BACKUPS= 经本预检同享）：124C 精确根集只列用户目录根，
  # %ProgramData%、profiles 根（USERPROFILE 父目录，通常
  # C:\Users）与 %PUBLIC%（C:\Users\Public）三面全漏——
  # 数据/备份选共享根全放行，账号库与 Key 落进本机所有用户
  # 可读的共享树，卸载删数据把整棵共享树摆到递归删确认前。
  # 精确相等即拒；专用子目录（ProgramData\JarvisData、
  # Public\JarvisData）照常放行，存量目录不误伤。
  # 旧式 profile 别名根精确同拒（第一百三十九批 C，同 ISS
  # IsDangerousDedicatedDir、NSI 卸载删数据护栏，/DATA=、
  # /BACKUPS= 经本预检同享）：138C 拒 profiles 根/Public/
  # ProgramData 本身、124C 拒 profile/文档/桌面/APPDATA/
  # LOCALAPPDATA 本身，但 Windows 兼容 junction 别名三面零
  # 覆盖——系统盘 Documents and Settings 即 profiles 根、其
  # 下 profile 叶名即 USERPROFILE 本身、profiles 根下 Default
  # 是模板 profile（账号库与 Key 落模板会被每个新建用户
  # 继承）、Default User 是其 junction 别名、USERPROFILE 下
  # Application Data/Local Settings（含其 Application
  # Data）/My Documents 即 APPDATA/LOCALAPPDATA/文档。别名
  # 根选作数据/备份目录，账号库与 Key 落进别名指向的共享/
  # 用户树，卸载删数据把整棵别名树摆到递归删确认前。精确
  # 相等即拒；专用子目录（Application Data\JarvisData 等）
  # 照常放行，存量目录不误伤。
  # 用户内容根精确同拒（第一百四十批 C，同 ISS 两危险根判定、
  # NSI JarvisRejectSharedRootExact）：124C/125C 拒 profile/文档/
  # 桌面/APPDATA/LOCALAPPDATA 本身、138C 拒共享根、139C 拒旧式
  # 别名根，但同类用户内容已知文件夹 Downloads/Pictures/Music/
  # Videos 本身三面零覆盖——选作程序/数据/备份目录，文件散落
  # 下载与媒体整树、账号库与 Key 混进用户内容，卸载删数据把
  # 整棵内容树摆到递归删确认前连带删全部下载与媒体。精确相
  # 等即拒；专用子目录（Downloads\JarvisData 等）照常放行。
  # AppData 容器根精确同拒（第一百四十一批 C，同 ISS 两危险根
  # 判定、NSI JarvisRejectSharedRootExact）：124C/125C 拒 APPDATA
  # （Roaming）/LOCALAPPDATA（Local）本身、138C 拒共享根、139C
  # 拒旧式别名根、140C 拒用户内容根，但二者父容器 USERPROFILE
  # 下 AppData 与其下 LocalLow 三面零覆盖——选作数据/备份目录，
  # 账号库与 Key 混进全部应用设置树，卸载删数据把整棵 AppData
  # 摆到递归删确认前连带删全部应用数据。精确相等即拒；专用子
  # 目录（AppData\JarvisData 等）照常放行。
  # OneDrive 同步根精确同拒（第一百四十二批 C，同 ISS 两危险
  # 根判定、NSI JarvisRejectSharedRootExact）：141C 拒 AppData
  # 容器根、140C 拒用户内容根，但 OneDrive 同步根（OneDrive/
  # OneDriveConsumer/OneDriveCommercial 环境根与 USERPROFILE
  # 下 OneDrive）三面零覆盖——选作程序/数据/备份目录，文件
  # 散落同步根、账号库与 Key 同步上云，卸载递归删整棵同步树
  # 且删除经同步传播到云端与其余设备。环境根缺失为空值不误
  # 拒。精确相等即拒；专用子目录（OneDrive\JarvisData 等）
  # 照常放行。
  # 开始菜单/启动 shell 根与 All Users 别名根精确同拒（第一百四十三批 C，同 ISS 两
  # 危险根判定、NSI JarvisRejectSharedRootExact）：138C 拒 ProgramData 本身、
  # 139C 拒旧式 junction 别名、142C 拒 OneDrive 同步根，但 profiles 根下
  # All Users（junction 即 ProgramData 本身）与 Documents and Settings\All Users
  # 别名拼写、用户/全用户 Start Menu/Programs/Startup 已知文件夹根本身三面
  # 零覆盖——选作程序/数据/备份目录，文件散落开始菜单整树、Startup 下可
  # 执行件每次登录自动运行、账号库与 Key 混进 shell 树，卸载递归删整棵
  # 开始菜单连带全部快捷方式与启动项。精确相等即拒；专用子目录
  # （Programs\Jarvis、All Users\JarvisData 等）照常放行。
  # Public 公共内容根（全用户）精确同拒（第一百四十四批 C，同 ISS 两危险
  # 根判定、NSI JarvisRejectSharedRootExact）：138C 拒 %PUBLIC%
  # 本身、140C 拒用户内容根、143C 拒 common Start Menu，但
  # %PUBLIC% 下 Desktop（全用户桌面）/Documents/Downloads/
  # Pictures/Music/Videos 已知文件夹根本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落全用户共享内容树、账号库与
  # Key 对本机所有用户可读可写，卸载递归删连带删全用户桌面
  # 与共享媒体。精确相等即拒；专用子目录
  # （Public\Documents\JarvisData 等）照常放行。
  # 用户已知文件夹剩余根精确同拒（第一百四十五批 C，同 ISS 两危险
  # 根判定、NSI JarvisRejectSharedRootExact）：124C/125C 拒
  # profile/Documents/Desktop/AppData 根、140C 拒 Downloads/
  # Pictures/Music/Videos、144C 拒 Public 六子根，但 USERPROFILE
  # 下 Contacts/Favorites/Links/Saved Games/Searches/3D Objects
  # 已知文件夹剩余根本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落联系人/收藏夹/存档整树、账号库与 Key 混进用户内容，
  # 卸载递归删连带删全部联系人、收藏夹与游戏存档。精确相等即
  # 拒；专用子目录（Favorites\JarvisData 等）照常放行。
  # shell状态根精确同拒（第一百四十六批 C，同 ISS 两危险根
  # 判定、NSI JarvisRejectSharedRootExact）：143C 拒开始菜单/
  # 启动 shell 根、145C 拒已知文件夹剩余根，但漫游 shell 状态
  # 已知文件夹根 APPDATA\Microsoft\Windows 下 SendTo/Recent/
  # Templates/Network Shortcuts/Printer Shortcuts、APPDATA\
  # Microsoft\Internet Explorer\Quick Launch 与全用户
  # ProgramData\Microsoft\Windows\Templates 本身三面零覆盖
  # ——选作程序/数据/备份目录，文件散落发送到/最近文档/模板/
  # 网络与打印机快捷方式/快速启动整树、账号库与 Key 混进漫游
  # shell 状态，卸载递归删连带删全部最近文档快捷方式、模板、
  # 发送到目标与任务栏固定项。精确相等即拒；专用子目录
  # （SendTo\JarvisData 等）照常放行。
  # 本地shell缓存根精确同拒（第一百四十七批 C，同 ISS 两危险
  # 根判定、NSI JarvisRejectSharedRootExact）：146C 拒漫游 shell
  # 状态根、143C 拒开始菜单根，但本地 shell/浏览器缓存已知文件
  # 夹根 LOCALAPPDATA\Microsoft\Windows 下 INetCache/INetCookies/
  # History/WebCache/Explorer/Temporary Internet Files 与漫游
  # APPDATA\Microsoft\Windows\Cookies 本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落浏览器缓存/历史/cookies/缩略图
  # 缓存整树、账号库与 Key 落在磁盘清理与缓存清除例行清空的树
  # 里，卸载递归删连带删全部浏览历史、cookies 与缓存。精确相等
  # 即拒；专用子目录（INetCache\JarvisData 等）照常放行。
  # per-user应用容器根精确同拒（第一百五十批 C，同 ISS 两危险
  # 根判定、NSI JarvisRejectSharedRootExact）：147C 拒本地
  # shell 缓存根、124C/125C 拒 LOCALAPPDATA 本身，但其下
  # per-user 应用容器根 Programs（per-user 版 Program
  # Files、默认回退程序目录的父目录）/Packages（MSIX/UWP
  # per-user 包数据容器）/Microsoft\WindowsApps（应用执行
  # 别名根）本身三面零覆盖——选作程序/数据/备份目录，文件散
  # 落全部 per-user 应用与 Store 包数据整树，卸载递归删连带
  # 全部 per-user 程序与包数据。精确相等即拒；专用子目录
  # （Programs\Jarvis 默认回退、Packages\JarvisData 等）
  # 照常放行。LOCALAPPDATA 缺失为空值不误拒。
  # Microsoft厂商容器根精确同拒（第一百五十一批 C，同 ISS 两
  # 危险根判定、NSI JarvisRejectSharedRootExact）：历批拒厂商
  # 容器下的 shell 根（开始菜单143C、shell状态146C、本地
  # shell缓存147C、WindowsApps150C）与 AppData/ProgramData
  # 容器本身，但 Microsoft厂商容器根 %APPDATA%\Microsoft
  # （漫游）/%LOCALAPPDATA%\Microsoft（本地）/
  # %ProgramData%\Microsoft（全用户）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落 Office/Teams/Edge/shell
  # 状态等全部 Microsoft 应用数据整树，卸载递归删连带删
  # 全部。精确相等即拒；专用子目录（Microsoft\JarvisData）
  # 照常放行。环境变量缺失为空值不误拒。
  # Windows凭据密钥库根精确同拒（第一百五十二批 C，同 ISS 两
  # 危险根判定、NSI JarvisRejectSharedRootExact）：151C 拒
  # Microsoft厂商容器根本身，但其下凭据密钥库根
  # %APPDATA%\Microsoft\Credentials 与
  # %LOCALAPPDATA%\Microsoft\Credentials（凭据管理器）、
  # %APPDATA%\Microsoft\Protect（DPAPI 主密钥）、
  # %APPDATA%\Microsoft\Crypto 与
  # %ProgramData%\Microsoft\Crypto（RSA/DSS 用户与机器
  # 密钥）、%LOCALAPPDATA%\Microsoft\Vault 与
  # %ProgramData%\Microsoft\Vault（Windows Vault）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落凭据/
  # 密钥库，卸载递归删连带删全部保存凭据、DPAPI 主密钥与
  # 机器密钥，加密数据再无恢复路径。精确相等即拒；专用
  # 子目录（Credentials\JarvisData）照常放行。环境变量
  # 缺失为空值不误拒。
  # 证书/CNG密钥库根精确同拒（第一百五十三批 C，同 ISS 两
  # 危险根判定、NSI JarvisRejectSharedRootExact）：152C 拒
  # 凭据密钥库根七处，但证书库根
  # %APPDATA%\Microsoft\SystemCertificates、
  # %LOCALAPPDATA%\Microsoft\SystemCertificates、
  # %ProgramData%\Microsoft\SystemCertificates 与 CNG 用户
  # 密钥根 %LOCALAPPDATA%\Microsoft\Crypto（152C 只覆盖
  # Roaming/ProgramData Crypto，漏 Local 变体）本身三面
  # 零覆盖——选作程序/数据/备份目录，文件散落证书/CNG
  # 密钥库，卸载递归删连带删用户/机器证书与 CNG 私钥，
  # 签名/加密数据再无恢复。精确相等即拒；专用子目录
  # （SystemCertificates\JarvisData）照常放行。环境变量
  # 缺失为空值不误拒。
  # 安装包缓存根精确同拒（第一百五十四批 C，同 ISS 两危险
  # 根判定、NSI JarvisRejectSharedRootExact）：153C 拒证书/
  # CNG 密钥库根，但 Burn/WiX 安装包缓存根
  # %ProgramData%\Package Cache（全用户）与
  # %LOCALAPPDATA%\Package Cache（per-user）本身三面
  # 零覆盖——选作程序/数据/备份目录，文件散落缓存整树，
  # 卸载递归删连带删全部 Burn 应用修复/修改/卸载所需的
  # 缓存安装包，无关应用修复卸载随之断裂。精确相等即拒；
  # 专用子目录（Package Cache\JarvisData）照常放行。
  # 环境变量缺失为空值不误拒。
  # 崩溃转储根精确同拒（第一百五十五批 C，同 ISS 两危险
  # 根判定、NSI JarvisRejectSharedRootExact）：154C 拒安装
  # 包缓存根，但崩溃转储/错误报告根
  # %LOCALAPPDATA%\CrashDumps（per-user 应用崩溃转储）、
  # %LOCALAPPDATA%\Microsoft\Windows\WER（per-user 错误
  # 报告）与 %ProgramData%\Microsoft\Windows\WER（全用户
  # 错误报告）本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落进程内存转储与错误报告整树，磁盘清理/WER
  # 清理例行处置，卸载递归删连带删全部转储与报告。精确
  # 相等即拒；专用子目录（CrashDumps\JarvisData、
  # WER\JarvisData）与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 身份令牌缓存根精确同拒（第一百五十六批 C，同 ISS 两危险
  # 根判定、NSI JarvisRejectSharedRootExact）：155C 拒崩溃
  # 转储根、152C/153C 拒凭据/证书/CNG 密钥库根，但身份
  # 令牌缓存根 %LOCALAPPDATA%\Microsoft\TokenBroker（WAM
  # 令牌代理缓存）、%LOCALAPPDATA%\Microsoft\IdentityCache
  # （Azure AD 身份缓存）与 %LOCALAPPDATA%\Microsoft\OneAuth
  # （OneAuth 账号缓存）本身三面零覆盖——选作程序/数据/
  # 备份目录，文件散落登录令牌缓存整树，卸载递归删连带删
  # 全部 Microsoft/工作账号登录令牌与身份缓存，全应用被迫
  # 重新登录。精确相等即拒；专用子目录
  # （TokenBroker\JarvisData、OneAuth\JarvisData）与普通
  # 同名目录照常放行。环境变量缺失为空值不误拒。
  # 全用户系统服务数据根精确同拒（第一百五十七批 C，同 ISS
  # 两危险根判定、NSI JarvisRejectSharedRootExact）：156C
  # 拒身份令牌缓存根、152C/153C 拒凭据/证书/CNG 密钥库
  # 根，但全用户系统服务数据根 %ProgramData%\Microsoft\Ngc
  # （Windows Hello PIN 容器）、%ProgramData%\Microsoft\
  # Windows Defender（Defender 定义/隔离区）与
  # %ProgramData%\Microsoft\Search（Windows 搜索索引）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件散落
  # 系统服务数据整树，卸载递归删连带删 Hello PIN 容器、
  # Defender 隔离区与搜索索引，PIN 登录失效、隔离样本
  # 丢失。精确相等即拒；专用子目录
  # （Ngc\JarvisData、Search\JarvisData）与普通同名目录
  # 照常放行。环境变量缺失为空值不误拒。
  # Windows更新编排/下载队列根精确同拒（第一百五十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 157C 拒 Ngc/Defender/Search 全用户服务数据根，但
  # Windows更新编排/下载队列根 %ProgramData%\USOShared
  # （更新编排共享状态/日志）、%ProgramData%\USOPrivate
  # （更新存储 UpdateStore）与 %ProgramData%\Microsoft\
  # Network\Downloader（BITS 后台传输队列 qmgr）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落更新
  # 状态整树，卸载递归删连带删更新编排状态、已下载更新
  # 存储与 BITS 传输队列，Windows 更新与后台下载断裂。
  # 精确相等即拒；专用子目录（USOShared\JarvisData、
  # Downloader\JarvisData）与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 网络连接配置文件根精确同拒（第一百五十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 158C 拒更新编排/下载队列根，但网络连接配置文件根
  # %ProgramData%\Microsoft\Wlansvc（WLAN 自动配置保存的
  # Wi-Fi 配置文件）、%ProgramData%\Microsoft\WwanSvc
  # （移动宽带配置文件）、%ProgramData%\Microsoft\Network\
  # Connections（全用户 RAS/VPN 电话簿 Pbk）与 %APPDATA%\
  # Microsoft\Network\Connections（当前用户 RAS/VPN 电话簿）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件散落网络
  # 配置文件整树，卸载递归删连带删全部保存的 Wi-Fi/移动
  # 宽带配置文件与 RAS/VPN 电话簿，网络连接断裂。精确相等
  # 即拒；专用子目录（Wlansvc\JarvisData、Connections\
  # JarvisData）与普通同名目录照常放行。环境变量缺失为
  # 空值不误拒。
  # 系统状态数据库根精确同拒（第一百六十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 159C 拒网络连接配置文件根，但系统状态数据库根
  # %ProgramData%\Microsoft\Windows\AppRepository（应用
  # 部署 StateRepository）、%ProgramData%\Microsoft\Windows\
  # CapabilityAccessManager（隐私能力授权同意数据库）、
  # %LOCALAPPDATA%\Microsoft\Windows\CloudStore（shell/
  # 设置 CloudStore）与 %LOCALAPPDATA%\
  # ConnectedDevicesPlatform（活动历史/CDP 缓存）本身三面
  # 零覆盖——选作程序/数据/备份目录，文件散落系统状态
  # 数据库整树，卸载递归删连带删应用部署状态、能力授权
  # 记录、shell 设置状态与活动历史，Store/应用部署与隐私
  # 授权状态断裂。精确相等即拒；专用子目录
  # （AppRepository\JarvisData、CloudStore\JarvisData）与
  # 普通同名目录照常放行。环境变量缺失为空值不误拒。
  # 系统交付与安全状态根精确同拒（第一百六十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 160C 拒系统状态数据库根，但系统交付与安全状态根
  # %ProgramData%\Microsoft\Windows\DeliveryOptimization
  # （传递优化更新缓存）、%ProgramData%\Microsoft\
  # Provisioning（配置包）、%ProgramData%\Microsoft\
  # Diagnosis（诊断数据/DiagTrack ETL 日志）与
  # %ProgramData%\Microsoft\Windows Security（Windows
  # 安全中心状态）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落系统交付与安全状态整树，卸载递归删
  # 连带删更新交付缓存、已应用配置包、诊断数据与安全
  # 中心状态，更新交付、设备配置与安全状态断裂。精确
  # 相等即拒；专用子目录（DeliveryOptimization\
  # JarvisData、Windows Security\JarvisData）与普通同名
  # 目录照常放行。环境变量缺失为空值不误拒。
  # 系统策略与设备状态根精确同拒（第一百六十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 161C 拒系统交付与安全状态根，但系统策略与设备状态根
  # %ProgramData%\Microsoft\Group Policy（已应用组策略
  # 缓存）、%ProgramData%\Microsoft\Windows\Maps（离线
  # 地图）、%ProgramData%\Microsoft\Windows\
  # DeviceMetadataStore（设备元数据包）与 %ProgramData%\
  # Microsoft\Windows\Hyper-V（Hyper-V 虚拟机配置）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落系统
  # 策略与设备状态整树，卸载递归删连带删已应用策略、
  # 离线地图、设备元数据与虚拟机配置，策略应用、地图、
  # 设备呈现与虚拟化断裂。精确相等即拒；专用子目录
  # （Group Policy\JarvisData、Hyper-V\JarvisData）与普通
  # 同名目录照常放行。环境变量缺失为空值不误拒。
  # 系统容器与外壳内容根精确同拒（第一百六十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 162C 拒系统策略与设备状态根，但系统容器与外壳内容根
  # %ProgramData%\Microsoft\Windows\Containers（Windows
  # 容器与 Sandbox 基础镜像/状态）、%ProgramData%\Microsoft\
  # Windows\GameExplorer（游戏资源管理器元数据/封面）、
  # %ProgramData%\Microsoft\Windows\Ringtones（系统铃声）
  # 与 %ProgramData%\Microsoft\Windows\RetailDemo（零售
  # 演示内容/状态）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落系统容器与外壳内容整树，卸载递归删连带
  # 删容器镜像/状态、游戏元数据、系统铃声与零售演示内容，
  # 容器/Sandbox、游戏资源管理器、铃声与零售演示状态断裂。
  # 精确相等即拒；专用子目录（Containers\JarvisData、
  # Ringtones\JarvisData）与普通同名目录照常放行。环境变量
  # 缺失为空值不误拒。
  # 每用户外壳状态根精确同拒（第一百六十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 163C 拒系统容器与外壳内容根，但每用户外壳状态根
  # %LOCALAPPDATA%\Microsoft\Windows\Fonts（每用户字体）、
  # %LOCALAPPDATA%\Microsoft\Windows\Notifications（通知
  # 数据库）、%LOCALAPPDATA%\Microsoft\Windows\Clipboard
  # （剪贴板历史）与 %LOCALAPPDATA%\Microsoft\Windows\
  # Themes（每用户主题）本身三面零覆盖——选作程序/数据/
  # 备份目录，文件散落每用户外壳状态整树，卸载递归删连带
  # 删每用户字体、通知历史、剪贴板历史与主题，字体、通知、
  # 剪贴板与主题状态断裂。精确相等即拒；专用子目录
  # （Fonts\JarvisData、Themes\JarvisData）与普通同名目录
  # 照常放行。环境变量缺失为空值不误拒。
  # 每用户外壳库与账户同步根精确同拒（第一百六十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 164C 拒每用户外壳状态根，但每用户外壳库与账户同步根
  # %APPDATA%\Microsoft\Windows\Libraries（库定义）、
  # %APPDATA%\Microsoft\Windows\AccountPictures（账户
  # 头像）、%LOCALAPPDATA%\Microsoft\Windows\SettingSync
  # （设置同步状态）与 %LOCALAPPDATA%\Microsoft\Windows\
  # Application Shortcuts（应用快捷方式）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落每用户外壳库与账户
  # 同步整树，卸载递归删连带删库定义、账户头像、设置同步
  # 状态与应用快捷方式，库、头像、同步与快捷方式状态
  # 断裂。精确相等即拒；专用子目录（Libraries\JarvisData、
  # SettingSync\JarvisData）与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 浏览器配置文件根精确同拒（第一百六十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 165C 拒每用户外壳库与账户同步根，但浏览器配置文件根
  # %LOCALAPPDATA%\Microsoft\Edge\User Data（Edge 全部
  # 配置文件）、%LOCALAPPDATA%\Google\Chrome\User Data
  # （Chrome 全部配置文件）、%APPDATA%\Mozilla\Firefox\
  # Profiles（Firefox 漫游配置文件）与 %LOCALAPPDATA%\
  # Mozilla\Firefox\Profiles（Firefox 本地缓存配置文件）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件散落
  # 浏览器配置文件整树，卸载递归删连带删全部浏览器配置
  # 文件、保存的密码、历史与会话，浏览器状态断裂。
  # 精确相等即拒；专用子目录（User Data\JarvisData、
  # Profiles\JarvisData）与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 邮件客户端配置文件根精确同拒（第一百六十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 166C 拒浏览器配置文件根，但邮件客户端配置文件根
  # %APPDATA%\Microsoft\Outlook（Outlook 漫游配置文件与
  # 签名/规则）、%LOCALAPPDATA%\Microsoft\Outlook
  # （Outlook 本地 OST/PST 数据文件）、%APPDATA%\
  # Thunderbird\Profiles（Thunderbird 漫游配置文件）与
  # %LOCALAPPDATA%\Thunderbird\Profiles（Thunderbird
  # 本地缓存配置文件）本身三面零覆盖——选作程序/数据/
  # 备份目录，文件散落邮件配置文件整树，卸载递归删连带
  # 删全部邮件账户配置、本地邮件数据与地址簿，邮件状态
  # 断裂。精确相等即拒；专用子目录（Outlook\JarvisData、
  # Profiles\JarvisData）与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 即时通讯/协作客户端配置文件根精确同拒（第一百六十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 167C 拒邮件客户端配置文件根，但即时通讯/协作客户端
  # 配置文件根 %APPDATA%\Microsoft\Teams（Teams 经典版
  # 漫游配置文件与本地缓存）、%APPDATA%\Slack（Slack
  # 工作区配置与缓存）、%APPDATA%\discord（Discord 账户
  # 配置与缓存）与 %APPDATA%\Zoom（Zoom 会议配置与录制
  # 设置）本身三面零覆盖——选作程序/数据/备份目录，文件
  # 散落协作客户端配置文件整树，卸载递归删连带删全部协作
  # 账户配置、聊天缓存与会议设置，协作状态断裂。精确相等
  # 即拒；专用子目录（Teams\JarvisData、Slack\JarvisData）
  # 与普通同名目录照常放行。环境变量缺失为空值不误拒。
  # 开发工具/IDE 配置文件根精确同拒（第一百六十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 168C 拒即时通讯/协作客户端配置文件根，但开发工具/IDE
  # 配置文件根 %APPDATA%\Code（VS Code 用户设置、工作区
  # 存储与扩展状态）、%APPDATA%\Cursor（Cursor 编辑器
  # 配置文件与工作区状态）、%APPDATA%\JetBrains（JetBrains
  # IDE 漫游配置）与 %LOCALAPPDATA%\JetBrains（JetBrains
  # 本地缓存与索引）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落开发工具/IDE 配置文件整树，卸载递归删
  # 连带删全部编辑器/IDE 配置文件、工作区状态与索引，
  # 开发环境断裂。精确相等即拒；专用子目录（Code\JarvisData、
  # JetBrains\JarvisData）与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 密码管理器保险库根精确同拒（第一百七十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 169C 拒开发工具/IDE 配置文件根，但密码管理器保险库
  # 根 %LOCALAPPDATA%\1Password（1Password 本地保险库
  # 数据库）、%APPDATA%\1Password（1Password 应用
  # 设置）、%APPDATA%\Bitwarden（Bitwarden data.json
  # 保险库）与 %APPDATA%\KeePassXC（KeePassXC 配置与
  # 最近数据库/密钥文件引用）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落密码管理器保险库整树，
  # 卸载递归删连带删本地保险库与解锁配置，凭据再无
  # 恢复。精确相等即拒；专用子目录（1Password\JarvisData、
  # Bitwarden\JarvisData）与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 开发凭证根精确同拒（第一百七十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 170C 拒密码管理器保险库根，但开发/运维凭证根
  # %USERPROFILE%\.ssh（OpenSSH 私钥/config/known_hosts）、
  # %APPDATA%\gnupg（GnuPG/Gpg4win 私钥与信任库）、
  # %USERPROFILE%\.aws（AWS config/credentials）与
  # %USERPROFILE%\.kube（kubeconfig 集群凭证/token）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落凭证
  # 整树，卸载递归删连带删 SSH/GPG 私钥与云/集群凭证，
  # 再无恢复。精确相等即拒；专用子目录（.ssh\JarvisData、
  # gnupg\JarvisData）与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 云/容器凭证根精确同拒（第一百七十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 171C 拒开发凭证根，但云/容器凭证根
  # %USERPROFILE%\.azure（Azure CLI 账户配置/MSAL
  # token 缓存/服务主体条目）、%APPDATA%\gcloud
  # （Google Cloud CLI 配置/凭据/ADC）、
  # %USERPROFILE%\.docker（Docker config.json 镜像
  # 仓库认证与凭据助手设置）与 %APPDATA%\terraform.d
  # （Terraform credentials.tfrc.json HCP/Terraform
  # Enterprise token 与插件）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落凭证整树，卸载递归
  # 删连带删云/仓库/基础设施 token，再无恢复。精确
  # 相等即拒；专用子目录（.azure\JarvisData、
  # gcloud\JarvisData）与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 包注册表凭证根精确同拒（第一百七十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 172C 拒云/容器凭证根，但包注册表凭证根
  # %APPDATA%\GitHub CLI（gh hosts.yml/config.yml
  # 账户与 token 条目）、%USERPROFILE%\.cargo
  # （Cargo credentials.toml 注册表 token 与 bin）、
  # %USERPROFILE%\.m2（Maven settings.xml 服务器
  # 凭证/settings-security.xml 主密码/本地仓库）与
  # %APPDATA%\NuGet（NuGet.Config 包源凭证）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落
  # 凭证整树，卸载递归删连带删注册表/GitHub token，
  # 再无恢复。精确相等即拒；专用子目录
  # （GitHub CLI\JarvisData、.cargo\JarvisData）与
  # 普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 开发工具链家目录根精确同拒（第一百七十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 173C 拒包注册表凭证根，但开发工具链家目录根
  # %USERPROFILE%\.gradle（Gradle gradle.properties
  # 凭证/签名属性、wrapper 发行版、缓存与 daemon）、
  # %USERPROFILE%\.nuget（NuGet 全局包文件夹 packages/
  # http-cache，与 173C 的 %APPDATA%\NuGet 配置根不同）、
  # %USERPROFILE%\.rustup（rustup 工具链与
  # settings.toml，与 .cargo 不同）与
  # %USERPROFILE%\.android（adbkey 私钥、
  # debug.keystore 与 AVD）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落工具链整树，卸载递归
  # 删连带删工具链、签名/adb 密钥与凭证属性，再无
  # 恢复。精确相等即拒；专用子目录
  # （.gradle\JarvisData、.android\JarvisData）与
  # 普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 运行时版本管理根精确同拒（第一百七十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 174C 拒开发工具链家目录根，但运行时版本管理根
  # %USERPROFILE%\.bun（Bun bin 与 install/cache
  # 全局包）、%LOCALAPPDATA%\Volta（Volta Windows
  # 家目录：tools/image 的 Node/npm/yarn 工具链、
  # bin shims 与用户默认工具链，与 Unix 的 .volta
  # 不同）、%USERPROFILE%\.pyenv（pyenv-win 的
  # pyenv-win/versions Python 安装与 bin/shims）与
  # %USERPROFILE%\.dotnet（tools 全局工具与用户级
  # .NET 状态）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落运行时整树，卸载递归删连带删
  # 运行时、shims 与全局工具，再无恢复。精确相等
  # 即拒；专用子目录（.bun\JarvisData、
  # Volta\JarvisData）与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  # 包管理器全局家目录根精确同拒（第一百七十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 175C 拒运行时版本管理根，但包管理器全局家目录根
  # %APPDATA%\Composer（Composer Windows 家目录：
  # auth.json 仓库凭证、全局 config 与 vendor/bin）、
  # %APPDATA%\npm（npm Windows 全局 prefix：
  # node_modules 全局包与命令 shims）、
  # %LOCALAPPDATA%\pnpm（PNPM_HOME：pnpm 本体、
  # 全局包、shims 与 store）与 %USERPROFILE%\.gem
  # （RubyGems credentials API key 与用户 gems）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落
  # 全局包整树，卸载递归删连带删全局包、shims 与
  # 注册表凭证，再无恢复。精确相等即拒；专用子目录
  # （Composer\JarvisData、pnpm\JarvisData）与
  # 普通同名目录照常放行。
  # AI助手与本地模型家目录根精确同拒（第一百七十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 176C 拒包管理器全局家目录根，但 AI 助手与本地模型
  # 家目录根 %USERPROFILE%\.claude（Claude Code 家目录：
  # settings、会话历史、skills/plugins 与登录状态）、
  # %USERPROFILE%\.codex（Codex 家目录：config.toml、
  # auth.json 凭证、history 与 logs）、
  # %USERPROFILE%\.cursor（Cursor 用户家目录：扩展与
  # MCP 配置）与 %USERPROFILE%\.ollama（Ollama 家目录：
  # 已下载本地模型 blobs 与 manifests）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删登录状态、会话历史、扩展与数 GB 已下载模型，
  # 再无恢复。精确相等即拒；专用子目录
  # （.claude\JarvisData、.ollama\JarvisData）与
  # 普通同名目录照常放行。
  # 编辑器扩展家目录根精确同拒（第一百七十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 177C 拒 AI 助手与本地模型家目录根，但编辑器扩展
  # 家目录根 %USERPROFILE%\.vscode（VS Code 用户
  # 家目录：已装扩展）、%USERPROFILE%\.windsurf
  # （Windsurf 用户家目录：扩展）、
  # %USERPROFILE%\.trae（Trae 用户家目录：扩展）与
  # %USERPROFILE%\.eclipse（Eclipse 用户家目录：
  # p2 pool 与 plugins）本身三面零覆盖——选作程序/
  # 数据/备份目录，文件散落整树，卸载递归删连带删
  # 全部已装扩展与插件，再无恢复。精确相等即拒；
  # 专用子目录（.vscode\JarvisData、
  # .eclipse\JarvisData）与普通同名目录照常放行。
  # 跨平台工具家目录根精确同拒（第一百七十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 178C 拒编辑器扩展家目录根，但跨平台工具
  # 家目录根 %USERPROFILE%\.config（多款跨平台
  # CLI/终端工具的配置根）、%USERPROFILE%\.local
  # （本地数据/状态/bin 根）、
  # %USERPROFILE%\.cache（跨平台工具缓存根）与
  # %USERPROFILE%\.deno（Deno 家目录：bin 与
  # 模块缓存）本身三面零覆盖——选作程序/
  # 数据/备份目录，文件散落整树，卸载递归删连带删
  # 全部跨平台工具配置、本地数据、缓存与 Deno
  # 运行时/模块缓存，再无恢复。精确相等即拒；
  # 专用子目录（.config\JarvisData、
  # .deno\JarvisData）与普通同名目录照常放行。
  # 基础设施工具家目录根精确同拒（第一百八十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 179C 拒跨平台工具家目录根，但基础设施工具
  # 家目录根 %USERPROFILE%\.minikube（本地
  # Kubernetes 集群/证书/配置）、
  # %USERPROFILE%\.vagrant.d（Vagrant boxes/
  # 密钥/机器状态）、%USERPROFILE%\.ansible
  # （Ansible roles/collections/配置）与
  # %USERPROFILE%\.terraform.d（Terraform 插件
  # 缓存与凭证文件）本身三面零覆盖——选作程序/
  # 数据/备份目录，文件散落整树，卸载递归删连带删
  # 本地集群、虚拟机镜像与状态、自动化资产、插件
  # 缓存与凭证，再无恢复。精确相等即拒；
  # 专用子目录（.minikube\JarvisData、
  # .terraform.d\JarvisData）与普通同名目录照常放行。
  # 部署平台工具家目录根精确同拒（第一百八十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 180C 拒基础设施工具家目录根，但部署平台工具
  # 家目录根 %USERPROFILE%\.pulumi（Pulumi 凭证/
  # stack 状态/插件）、%USERPROFILE%\.fly（Fly.io
  # CLI 配置与登录态）、%USERPROFILE%\.wrangler
  # （Cloudflare Wrangler 配置/登录态/缓存）与
  # %USERPROFILE%\.supabase（Supabase CLI 配置与
  # 访问令牌）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删部署凭证、
  # stack 状态、平台配置与缓存，再无恢复。精确相等
  # 即拒；专用子目录（.pulumi\JarvisData、
  # .supabase\JarvisData）与普通同名目录照常放行。
  # 云厂商 CLI 凭证根精确同拒（第一百八十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 181C 拒部署平台工具家目录根，但云厂商 CLI 凭证根
  # %USERPROFILE%\.oci（Oracle Cloud CLI 配置与 API
  # 签名私钥）、%USERPROFILE%\.aliyun（Alibaba Cloud
  # CLI config.json AccessKey）、%USERPROFILE%\.tccli
  # （Tencent Cloud CLI default.credential
  # SecretId/SecretKey）与 %USERPROFILE%\.hcloud
  # （Huawei Cloud KooCLI config.json 加密 AK/SK）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删云厂商凭证与 CLI
  # 配置，再无恢复。精确相等即拒；专用子目录
  # （.oci\JarvisData、.hcloud\JarvisData）与普通
  # 同名目录照常放行。
  # AI 编程助手家目录根精确同拒（第一百八十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 182C 拒云厂商 CLI 凭证根，但 AI 编程助手家目录根
  # %USERPROFILE%\.gemini（Gemini CLI settings.json、
  # oauth_creds.json 与 .env API Key）、
  # %USERPROFILE%\.continue（Continue config.yaml 与
  # .env secrets）、%USERPROFILE%\.codeium（Codeium /
  # Windsurf windsurf\mcp_config.json 与登录状态）与
  # %USERPROFILE%\.augment（Augment Auggie CLI
  # settings.json 与 session.json 登录会话）本身三面
  # 零覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删 AI 助手凭证与配置，再无恢复。
  # 精确相等即拒；专用子目录（.gemini\JarvisData、
  # .augment\JarvisData）与普通同名目录照常放行。
  # 同步与远程接入配置根精确同拒（第一百八十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 183C 拒 AI 编程助手家目录根，但同步与远程接入配置根
  # %USERPROFILE%\OpenVPN（OpenVPN GUI 每用户
  # config\*.ovpn 与证书/密钥）、
  # %LOCALAPPDATA%\Syncthing（config.xml 与
  # cert.pem/key.pem 设备身份）、%APPDATA%\rclone
  # （rclone.conf 云存储令牌/密码）与 %APPDATA%\kopia
  # （repository.config 备份仓库连接配置）本身三面
  # 零覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删 VPN、同步、云存储与备份凭证
  # 与配置，再无恢复。精确相等即拒；专用子目录
  # （OpenVPN\JarvisData、kopia\JarvisData）与普通
  # 同名目录照常放行。
  # 笔记与学习数据根精确同拒（第一百八十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 184C 拒同步与远程接入配置根，但笔记与学习数据根
  # %APPDATA%\obsidian（Obsidian 全局设置与 vault
  # 清单 obsidian.json）、%USERPROFILE%\.config\
  # joplin-desktop（Joplin profile，database.sqlite
  # 全部笔记与 resources 附件）、%USERPROFILE%\.logseq
  # （Logseq 插件与设置）与 %APPDATA%\Anki2（Anki
  # collection 牌组、媒体与备份）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删笔记、学习牌组与应用配置，再无恢复。精确
  # 相等即拒；专用子目录（obsidian\JarvisData、
  # Anki2\JarvisData）与普通同名目录照常放行。
  # 设计与创作工具数据根精确同拒（第一百八十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 185C 拒笔记与学习数据根，但设计与创作工具数据根
  # %APPDATA%\GIMP（GIMP 各版本配置、笔刷、脚本与
  # 插件）、%APPDATA%\inkscape（Inkscape 偏好、扩展
  # 与模板）、%APPDATA%\krita（Krita 资源库：笔刷、
  # 预设与 resourcecache.sqlite）与 %APPDATA%\Blender
  # Foundation（Blender 各版本配置、脚本、预设与
  # startup/userpref blend 文件）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删创作工具配置、笔刷、预设与扩展，再无恢复。
  # 精确相等即拒；专用子目录（GIMP\JarvisData、
  # krita\JarvisData）与普通同名目录照常放行。
  # 音视频工具数据根精确同拒（第一百八十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 186C 拒设计与创作工具数据根，但音视频工具数据根
  # %APPDATA%\audacity（Audacity audacity.cfg、
  # pluginregistry/pluginsettings 与 Plug-Ins）、
  # %APPDATA%\obs-studio（OBS Studio 配置档、场景
  # 集合、plugin_config 与日志）、%APPDATA%\HandBrake
  # （HandBrake 配置数据与自定义预设）与
  # %APPDATA%\vlc（VLC vlcrc 偏好、热键与
  # vlc-qt-interface.ini）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删音视频工具配置、配置档、场景、预设与
  # 插件，再无恢复。精确相等即拒；专用子目录
  # （audacity\JarvisData、obs-studio\JarvisData）
  # 与普通同名目录照常放行。
  # 文档与阅读工具数据根精确同拒（第一百八十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 187C 拒音视频工具数据根，但文档与阅读工具数据根
  # %APPDATA%\LibreOffice（LibreOffice 4\user 配置档：
  # 扩展、自定义词典与模板）、%APPDATA%\Adobe（Adobe
  # 各产品偏好与 Acrobat DC 自定义图章）、
  # %LOCALAPPDATA%\SumatraPDF（SumatraPDF-settings.txt
  # 设置与缩略图缓存，亦为每用户默认安装目录）与
  # %APPDATA%\Zotero（Zotero\Profiles 配置档偏好与
  # 扩展）本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删文档与阅读工具
  # 配置档、偏好、图章与扩展，再无恢复。精确相等
  # 即拒；专用子目录（LibreOffice\JarvisData、
  # SumatraPDF\JarvisData）与普通同名目录照常放行。
  # 笔记与写作工具数据根精确同拒（第一百八十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 188C 拒文档与阅读工具数据根，但笔记与写作工具数据根
  # %APPDATA%\Notion（Notion 桌面版会话、离线缓存与
  # 偏好）、%APPDATA%\Evernote（Evernote 本地笔记
  # 数据库）、%APPDATA%\Typora（Typora settings.toml
  # 设置、themes 主题、templates 模板与 snippets）与
  # %APPDATA%\calibre（calibre 配置目录：
  # customize.py.json、gui.json 与 plugins 插件）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删笔记与写作工具本地数据库、
  # 会话、设置、主题、模板与插件，再无恢复。精确相等
  # 即拒；专用子目录（Notion\JarvisData、
  # calibre\JarvisData）与普通同名目录照常放行。
  # 通讯与媒体工具数据根精确同拒（第一百九十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 189C 拒笔记与写作工具数据根，但通讯与媒体工具数据根
  # %APPDATA%\Telegram Desktop（Telegram Desktop
  # tdata 会话、缓存与设置）、%APPDATA%\Signal
  # （Signal 本地消息数据库、附件与配置）、
  # %APPDATA%\Element（Element 会话、加密存储与
  # 偏好）与 %APPDATA%\Spotify（Spotify prefs、
  # 缓存与本地状态）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删通讯与媒体工具
  # 会话、本地数据库、附件、设置与缓存，再无恢复。精确
  # 相等即拒；专用子目录（Telegram Desktop\JarvisData、
  # Spotify\JarvisData）与普通同名目录照常放行。
  # 下载客户端数据根精确同拒（第一百九十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 190C 拒通讯与媒体工具数据根，但下载客户端数据根
  # %APPDATA%\qBittorrent（qBittorrent.ini 设置与
  # RSS）、%APPDATA%\uTorrent（settings.dat、
  # resume.dat、dht.dat、rss.dat 与已载 .torrent
  # 文件）、%APPDATA%\BitTorrent（settings.dat、
  # resume.dat、dht.dat 与 rss.dat）与
  # %APPDATA%\deluge（core.conf、auth、state 内
  # .torrent 文件与 plugins）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删连带
  # 删下载客户端设置、续传状态、种子元数据与插件，
  # 再无恢复。精确相等即拒；专用子目录
  # （qBittorrent\JarvisData、deluge\JarvisData）与
  # 普通同名目录照常放行。
  # 媒体播放器数据根精确同拒（第一百九十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 191C 拒下载客户端数据根，但媒体播放器数据根
  # %APPDATA%\foobar2000（配置、播放列表与媒体库）、
  # %APPDATA%\Kodi（userdata 设置、插件与数据库）、
  # %APPDATA%\mpv（mpv.conf 与续播记录）与
  # %APPDATA%\AIMP（设置与播放列表）本身三面零
  # 覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删媒体播放器设置、播放列表、
  # 媒体库数据与续播状态，再无恢复。精确相等即拒；
  # 专用子目录（foobar2000\JarvisData、Kodi\JarvisData）
  # 与普通同名目录照常放行。
  # 文件管理器数据根精确同拒（第一百九十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 192C 拒媒体播放器数据根，但文件管理器数据根
  # %APPDATA%\GHISLER（Total Commander 配置与插件设置）、
  # %APPDATA%\XYplorer（配置、目录与会话状态）、
  # %APPDATA%\doublecmd（Double Commander 配置与历史）与
  # %APPDATA%\GPSoftware（Directory Opus 配置树）本身三面零
  # 覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删文件管理器设置、目录、历史与
  # 会话状态，再无恢复。精确相等即拒；
  # 专用子目录（GHISLER\JarvisData、XYplorer\JarvisData）
  # 与普通同名目录照常放行。
  # 压缩工具数据根精确同拒（第一百九十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 193C 拒文件管理器数据根，但压缩工具数据根
  # %APPDATA%\WinRAR（配置、主题与注册密钥）、
  # %APPDATA%\PeaZip（配置与书签）、
  # %APPDATA%\Bandizip（配置与历史）与
  # %APPDATA%\IZArc（配置与收藏）本身三面零
  # 覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删压缩工具设置、书签、历史与
  # 注册数据，再无恢复。精确相等即拒；
  # 专用子目录（WinRAR\JarvisData、PeaZip\JarvisData）
  # 与普通同名目录照常放行。
  # 桌面效率工具数据根精确同拒（第一百九十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 194C 拒压缩工具数据根，但桌面效率工具数据根
  # %APPDATA%\Everything（搜索索引与配置）、
  # %APPDATA%\Listary（启动器配置与历史）、
  # %APPDATA%\Ditto（剪贴板历史数据库）与
  # %APPDATA%\Greenshot（截图配置与历史）本身三面零
  # 覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删搜索索引、启动器与截图历史及
  # 剪贴板历史数据库，再无恢复。精确相等即拒；
  # 专用子目录（Everything\JarvisData、Listary\JarvisData）
  # 与普通同名目录照常放行。
  # 远程连接工具数据根精确同拒（第一百九十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 195C 拒桌面效率工具数据根，但远程连接工具数据根
  # %APPDATA%\FileZilla（站点管理器条目、最近服务器
  # 与设置）、%APPDATA%\Cyberduck（书签、历史与连接
  # 配置）、%APPDATA%\mRemoteNG（连接树 confCons.xml
  # 与已存凭据）与 %APPDATA%\Termius（主机、密钥、
  # 身份与片段库）本身三面零覆盖——选作程序/数据/
  # 备份目录，文件散落整树，卸载递归删连带删已存
  # 站点、书签、连接树与主机密钥库，再无恢复。
  # 精确相等即拒；专用子目录（FileZilla\JarvisData、
  # Cyberduck\JarvisData）与普通同名目录照常放行。
  # 切片工具数据根精确同拒（第一百九十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 196C 拒远程连接工具数据根，但切片工具数据根
  # %APPDATA%\PrusaSlicer（打印机、耗材与打印预设
  # 及快照）、%APPDATA%\BambuStudio（用户预设与
  # BambuStudio.conf）、%APPDATA%\OrcaSlicer（用户
  # 预设与 OrcaSlicer.conf）与 %APPDATA%\cura
  # （UltiMaker Cura 按版本配置、材料与质量预设）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删调校好的打印机、耗材
  # 与工艺预设，再无恢复。精确相等即拒；专用子目录
  # （PrusaSlicer\JarvisData、BambuStudio\JarvisData）
  # 与普通同名目录照常放行。
  # 音频制作工具数据根精确同拒（第一百九十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 197C 拒切片工具数据根，但音频制作工具数据根
  # %APPDATA%\REAPER（配置、FX 链、键位与模板）、
  # %APPDATA%\Ableton（Live 各版本偏好、模板与撤销
  # 历史）、%APPDATA%\Steinberg（Cubase 等程序设置
  # 与预设）与 %APPDATA%\PreSonus（Studio One 各版本
  # 设置与许可）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删调校好的
  # 音频/MIDI 设置、预设与模板，再无恢复。精确相等
  # 即拒；专用子目录（REAPER\JarvisData、
  # Ableton\JarvisData）与普通同名目录照常放行。
  # 工程设计工具数据根精确同拒（第一百九十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 198C 拒音频制作工具数据根，但工程设计工具数据根
  # %APPDATA%\FreeCAD（user.cfg/system.cfg、宏与
  # 工作台）、%APPDATA%\QGIS（QGIS3 用户配置档、
  # 插件、模板与处理模型）、%APPDATA%\SketchUp
  # （各版本模板、材质、样式、组件与插件）与
  # %APPDATA%\kicad（各版本设置与全局符号/封装
  # 库表）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删调校好的
  # 设计设置、配置档、模板与库表，再无恢复。精确
  # 相等即拒；专用子目录（FreeCAD\JarvisData、
  # QGIS\JarvisData）与普通同名目录照常放行。
  # 数据库工具数据根精确同拒（第二百批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 199C 拒工程设计工具数据根，但数据库工具数据根
  # %APPDATA%\DBeaverData（DBeaver 工作区：项目连接
  # 配置、脚本、图与驱动）、%APPDATA%\pgAdmin
  # （pgadmin4.db 服务器登记/设置与日志）、
  # %APPDATA%\MongoDB Compass（收藏连接、查询历史
  # 与保存聚合）与 %APPDATA%\HeidiSQL（tabs.ini
  # 标签恢复、Backups 与 Sessionlogs）本身三面零
  # 覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删数据库连接配置、脚本与查询
  # 历史，再无恢复。精确相等即拒；专用子目录
  # （DBeaverData\JarvisData、pgAdmin\JarvisData）
  # 与普通同名目录照常放行。
  # API 测试工具数据根精确同拒（第二百零一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 200C 拒数据库工具数据根，但 API 测试工具数据根
  # %APPDATA%\Postman（集合、工作区与请求历史）、
  # %APPDATA%\Insomnia（工作区、请求集合与环境配置）、
  # %APPDATA%\Apifox（项目、接口集合与环境配置）与
  # %APPDATA%\Bruno（集合偏好、请求历史与环境配置）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删接口集合、环境配置与
  # 请求历史，再无恢复。精确相等即拒；专用子目录
  # （Postman\JarvisData、Insomnia\JarvisData）
  # 与普通同名目录照常放行。
  # 文本编辑器工具数据根精确同拒（第二百零二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 201C 拒 API 测试工具数据根，但文本编辑器工具数据根
  # %APPDATA%\Notepad++（配置、插件与未保存会话备份）、
  # %APPDATA%\Sublime Text（设置、包与会话状态）、
  # %APPDATA%\Atom（配置、包与项目状态）与
  # %APPDATA%\Brackets（扩展、偏好与项目状态）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删编辑器配置、插件扩展
  # 与未保存会话备份，再无恢复。精确相等即拒；专用
  # 子目录（Notepad++\JarvisData、Atom\JarvisData）
  # 与普通同名目录照常放行。
  # 远程桌面工具数据根精确同拒（第二百零三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 202C 拒文本编辑器工具数据根，但远程桌面工具数据根
  # %APPDATA%\AnyDesk（身份、地址簿与会话设置）、
  # %APPDATA%\TeamViewer（伙伴列表、连接日志与设置）、
  # %APPDATA%\RustDesk（配置、地址簿与会话状态）与
  # %APPDATA%\Splashtop（账号/设备与连接设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删远程身份、地址簿
  # 与会话设置，再无恢复。精确相等即拒；专用
  # 子目录（AnyDesk\JarvisData、RustDesk\JarvisData）
  # 与普通同名目录照常放行。
  # 密码保险库数据根精确同拒（第二百零四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 203C 拒远程桌面工具数据根，但密码保险库数据根
  # %APPDATA%\LastPass（保险库缓存、账号与会话状态）、
  # %APPDATA%\Dashlane（保险库数据、设备注册与设置）、
  # %APPDATA%\NordPass（保险库数据与账号设置）与
  # %APPDATA%\RoboForm（密码卡、身份与设置）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删保险库缓存、账号
  # 状态与设置，再无恢复。精确相等即拒；专用
  # 子目录（LastPass\JarvisData、NordPass\JarvisData）
  # 与普通同名目录照常放行。
  # 加密货币钱包数据根精确同拒（第二百零五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 204C 拒密码保险库数据根，但加密货币钱包数据根
  # %APPDATA%\Exodus（加密钱包、资产与账号状态）、
  # %APPDATA%\Electrum（钱包文件、密钥与设置）、
  # %APPDATA%\Ledger Live（账户、设备与设置）与
  # %APPDATA%\Sparrow（钱包、密钥库与设置）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删钱包文件、密钥
  # 与账户状态，再无恢复。精确相等即拒；专用
  # 子目录（Exodus\JarvisData、Electrum\JarvisData）
  # 与普通同名目录照常放行。
  # VPN客户端数据根精确同拒（第二百零六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 205C 拒加密货币钱包数据根，但 VPN 客户端数据根
  # %LOCALAPPDATA%\Mullvad VPN（守护进程设置与
  # gui_settings.json）、%LOCALAPPDATA%\NordVPN
  # （应用缓存、账号与设置状态）、
  # %LOCALAPPDATA%\ProtonVPN（应用日志、会话与
  # 设置）与 %LOCALAPPDATA%\ExpressVPN（应用
  # 日志、账号与设置状态）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载
  # 递归删连带删 VPN 账号、会话与设置状态，再无
  # 恢复。精确相等即拒；专用子目录
  # （Mullvad VPN\JarvisData、NordVPN\JarvisData）
  # 与普通同名目录照常放行。
  # 云同步客户端数据根精确同拒（第二百零七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 206C 拒 VPN 客户端数据根，但云同步客户端数据根
  # %LOCALAPPDATA%\Dropbox（info.json 账号/host
  # 与同步实例状态）、%LOCALAPPDATA%\Google\DriveFS
  # （账号缓存、离线文件与 lost_and_found）、
  # %LOCALAPPDATA%\Box\Box（data 同步库、cache
  # 离线缓存与 logs）与
  # %LOCALAPPDATA%\Mega Limited\MEGAsync（同步
  # 状态库与加密配置）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删同步账号、实例与离线文件状态，再无
  # 恢复。精确相等即拒；专用子目录
  # （Dropbox\JarvisData、Google\DriveFS\JarvisData）
  # 与普通同名目录照常放行。
  # 备份客户端数据根精确同拒（第二百零八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 207C 拒云同步客户端数据根，但备份客户端数据根
  # %ProgramData%\Backblaze（bzdata 设置、文件清单
  # 与恢复状态）、%ProgramData%\Acronis（各服务
  # 日志、镜像与 InstallationCache）、
  # %ProgramData%\Veeam（Endpoint 作业配置、日志
  # 与 CBT 状态）与 %ProgramData%\CrashPlan
  # （.identity 身份文件、cache 文件/版本清单与
  # 日志）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删备份
  # 作业、身份、目录清单与恢复状态，再无恢复。
  # 精确相等即拒；专用子目录
  # （Backblaze\JarvisData、Veeam\JarvisData）
  # 与普通同名目录照常放行。
  # 端点安全客户端数据根精确同拒（第二百零九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 208C 拒备份客户端数据根，但端点安全客户端数据根
  # %ProgramData%\Malwarebytes（MBAMService 与
  # MBAMInstallerService 全局应用数据）、
  # %ProgramData%\Kaspersky Lab（trace/dump、
  # 报告与 QB 隔离备份）、%ProgramData%\Sophos
  # （Endpoint Defense 取证快照与 AutoUpdate
  # 仓库）与 %ProgramData%\AVAST Software
  # （Avast 扫描报告与日志）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载
  # 递归删连带删防护状态、隔离、报告与更新
  # 数据，再无恢复。精确相等即拒；专用子目录
  # （Malwarebytes\JarvisData、Sophos\JarvisData）
  # 游戏存档与世界数据根精确同拒（第二百一十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 209C 拒端点安全客户端数据根，但游戏存档与世界
  # 数据根 %APPDATA%\.minecraft（Minecraft 世界
  # 存档、资源包与截图）、%APPDATA%\Factorio
  # （存档、模组与配置）、%APPDATA%\StardewValley
  # （农场存档）与 %APPDATA%\Ryujinx（模拟器
  # 存档、固件密钥与配置）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删世界、存档与模组，再无恢复。精确相等
  # 即拒；专用子目录（.minecraft\JarvisData、
  # Factorio\JarvisData）与普通同名目录照常放行。
  # 财务记账客户端数据根精确同拒（第二百一十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 210C 拒游戏存档与世界数据根，但财务记账客户端
  # 数据根 %APPDATA%\GnuCash（用户数据、已存报表与
  # 配置）、%APPDATA%\Quicken（应用数据）、
  # %ProgramData%\Intuit（QuickBooks 版本与公司文件
  # 目录）与 %ProgramData%\Sage（Sage 50 Accounts
  # 数据）本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删账本、公司文件与
  # 记账状态，再无恢复。精确相等即拒；专用子目录
  # （GnuCash\JarvisData、Intuit\JarvisData）与普通
  # 同名目录照常放行。
  # 图片查看与管理工具数据根精确同拒（第二百一十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 211C 拒财务记账客户端数据根，但图片查看与管理
  # 工具数据根 %APPDATA%\IrfanView（i_view32.ini
  # 设置与最近文件）、%APPDATA%\XnViewMP（xnview.ini
  # 设置、快捷键与目录数据库）、%APPDATA%\FastStone
  # （FSIV 设置与历史数据库）与 %APPDATA%\digikam
  # （内部配置与下载模型）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删查看器设置、目录与历史数据库，再无恢复。
  # 精确相等即拒；专用子目录（IrfanView\JarvisData、
  # XnViewMP\JarvisData）与普通同名目录照常放行。
  # 虚拟化与模拟器数据根精确同拒（第二百一十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 212C 拒图片查看与管理工具数据根，但虚拟化与
  # 模拟器数据根 %USERPROFILE%\.VirtualBox
  # （VirtualBox.xml 全局设置与已注册虚拟机清单）、
  # %APPDATA%\VMware（preferences.ini 偏好与清单）、
  # %ProgramData%\BlueStacks_nxt（Engine 实例
  # Data.vhdx 与 bluestacks.conf）与
  # %LOCALAPPDATA%\Genymobile（Genymotion 用户
  # 目录虚拟设备与日志）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删虚拟机与模拟器注册、偏好与实例磁盘，
  # 再无恢复。精确相等即拒；专用子目录
  # （.VirtualBox\JarvisData、VMware\JarvisData）与
  # 普通同名目录照常放行。
  # 与普通同名目录照常放行。
  # 截图工具数据根精确同拒（第二百一十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 213C 拒虚拟化与模拟器数据根，但截图工具数据根
  # %USERPROFILE%\Documents\ShareX
  # （ApplicationConfig/HotkeysConfig 设置与截图
  # 历史）、%APPDATA%\flameshot（flameshot.ini
  # 配置）、%LOCALAPPDATA%\TechSmith（Snagit
  # 用户设置与 DataStore 自动保存捕获）与
  # %APPDATA%\PicPick（picpick.ini 设置）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删截图设置、历史与自动
  # 保存捕获，再无恢复。精确相等即拒；专用子目录
  # （ShareX\JarvisData、flameshot\JarvisData）与
  # 普通同名目录照常放行。
  # PDF 阅读与编辑工具数据根精确同拒（第二百一十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 214C 拒截图工具数据根，但 PDF 阅读与编辑工具
  # 数据根 %APPDATA%\Foxit Software（Foxit PDF
  # Reader/Editor 预定义文本与设置）、
  # %APPDATA%\PDF-XChange（用户数据、印章与
  # 脚本）、%APPDATA%\Nitro（Nitro PDF Creator
  # 数据）与 %LOCALAPPDATA%\PDF24（Toolbox
  # WebView2 用户数据与崩溃转储）本身三面零覆盖
  # ——选作程序/数据/备份目录，文件散落整树，卸载
  # 递归删连带删 PDF 工具设置、印章、脚本与
  # Toolbox 数据，再无恢复。精确相等即拒；专用
  # 子目录（Foxit Software\JarvisData、
  # PDF-XChange\JarvisData）与普通同名目录照常
  # 放行。
  # 游戏启动器数据根精确同拒（第二百一十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 215C 拒 PDF 工具数据根，但游戏启动器数据根
  # %LOCALAPPDATA%\EpicGamesLauncher（Epic Games
  # Launcher 的 Saved 配置、日志与 webcache）、
  # %LOCALAPPDATA%\Battle.net（Battle.net 应用
  # 本地数据与缓存）、%LOCALAPPDATA%\Ubisoft Game
  # Launcher（Ubisoft Connect 缓存、设置与日志）
  # 与 %LOCALAPPDATA%\GOG.com（GOG Galaxy 的
  # storage、设置、数据库与 webcache）本身三面
  # 零覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删启动器设置、库状态与本地数据，
  # 再无恢复。精确相等即拒；专用子目录
  # （EpicGamesLauncher\JarvisData、Ubisoft Game
  # Launcher\JarvisData）与普通同名目录照常放行。
  # 科教创作工具数据根精确同拒（第二百一十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 216C 拒游戏启动器数据根，但科教创作工具数据根
  # %LOCALAPPDATA%\OpenSCAD（用户配置与模板、
  # 配色）、%LOCALAPPDATA%\MuseScore（MuseScore4
  # 工作区、扩展与本地乐谱副本）、
  # %APPDATA%\Stellarium（config.ini 与用户数据、
  # 脚本）与 %APPDATA%\GeoGebra（Classic 6 设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删工具设置、工作区与
  # 用户数据，再无恢复。精确相等即拒；专用子目录
  # （OpenSCAD\JarvisData、Stellarium\JarvisData）
  # 与普通同名目录照常放行。
  # 视频剪辑工具数据根精确同拒（第二百一十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 217C 拒科教创作工具数据根，但视频剪辑工具数据根
  # %LOCALAPPDATA%\kdenlive（素材库与特效模板）、
  # %APPDATA%\LosslessCut（设置、快捷键、日志与
  # 缓存）、%LOCALAPPDATA%\CapCut（User Data 草稿
  # 项目与缓存）与 %LOCALAPPDATA%\Meltytech
  # （Shotcut 日志、缓存与预设）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载递归
  # 删连带删编辑器设置、素材库、预设与草稿项目，
  # 再无恢复。精确相等即拒；专用子目录
  # （kdenlive\JarvisData、LosslessCut\JarvisData）
  # 与普通同名目录照常放行。
  # RAW 照片编辑工具数据根精确同拒（第二百一十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 218C 拒视频剪辑工具数据根，但 RAW 照片编辑工具
  # 数据根 %LOCALAPPDATA%\darktable（配置与图库
  # 数据库）、%LOCALAPPDATA%\RawTherapee（设置与
  # 自定义处理配置文件）、%LOCALAPPDATA%\CaptureOne
  # （预设、工作区与目录备份）与
  # %LOCALAPPDATA%\DxO（PhotoLab 预设、光学模块与
  # 用户配置）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删编辑器配置、
  # 图库数据库、预设与备份，再无恢复。精确相等即拒；
  # 专用子目录（darktable\JarvisData、
  # RawTherapee\JarvisData）与普通同名目录照常放行。
  # 思维导图与图表工具数据根精确同拒（第二百二十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 219C 拒 RAW 照片编辑工具数据根，但思维导图与图表
  # 工具数据根 %APPDATA%\draw.io（桌面版用户数据：
  # config.json、编辑器配置与设置、Local Storage、插件
  # 与备份）、%APPDATA%\Freeplane（按版本用户目录：
  # auto.properties 设置与快捷键、脚本与日志）、
  # %APPDATA%\yWorks\yEd（settings.xml、realizers.xml
  # 与用户调色板）与 %LOCALAPPDATA%\TheBrain
  # （MetaDB 元数据库、偏好与日志）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删图表与思维导图工具设置、脚本、调色板与元
  # 数据库，再无恢复。精确相等即拒；专用子目录
  # （draw.io\JarvisData、yWorks\yEd\JarvisData）与
  # 普通同名目录照常放行。
  # 翻译工具数据根精确同拒（第二百二十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 220C 拒思维导图与图表工具数据根，但翻译工具
  # 数据根 %APPDATA%\OmegaT（配置目录：omegat.prefs
  # 偏好、filters.xml、脚本与插件）、%APPDATA%\MemoQ
  # （偏好、停靠布局、忽略列表与 Log 日志）、
  # %APPDATA%\Trados（Trados Studio 用户设置、用户
  # 配置文件与插件）与 %APPDATA%\Virtaal（设置、
  # tm.db 翻译记忆库与未保存恢复副本）本身三面零
  # 覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删翻译工具设置、翻译记忆、配置
  # 文件与插件，再无恢复。精确相等即拒；专用子目录
  # （OmegaT\JarvisData、Trados\JarvisData）与
  # 普通同名目录照常放行。
  # 家谱工具数据根精确同拒（第二百二十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 221C 拒翻译工具数据根，但家谱工具数据根
  # %APPDATA%\RootsMagic（RootsMagicUser.xml 程序
  # 设置、文件夹设置与最近列表）、%APPDATA%\Calico Pie
  # （Family Historian 设置）、%APPDATA%\Incline
  # Software（Ancestral Quest ancquest.ini 设置）与
  # %LOCALAPPDATA%\gramps（Gramps 用户目录：
  # gramps.ini 偏好、grampsdb 家谱数据库与插件）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删家谱工具设置、数据库与
  # 插件，再无恢复。精确相等即拒；专用子目录
  # （RootsMagic\JarvisData、gramps\JarvisData）与
  # 普通同名目录照常放行。
  # 文献管理工具数据根精确同拒（第二百二十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 222C 拒家谱工具数据根，但文献管理工具数据根
  # %APPDATA%\EndNote（EndNote 偏好、Searches 保存
  # 检索与 Logs）、%APPDATA%\Swiss Academic Software
  # （Citavi StartupSettings 用户数据目录指针）、
  # %LOCALAPPDATA%\Mendeley Ltd（Mendeley Desktop
  # 文库数据库与 Downloaded PDF）与
  # %LOCALAPPDATA%\org.jabref（JabRef 备份、Lucene
  # 全文索引与 ssl 存储）本身三面零覆盖——选作程序/
  # 数据/备份目录，文件散落整树，卸载递归删连带删
  # 文献管理工具设置、文库与备份，再无恢复。精确
  # 相等即拒；专用子目录（EndNote\JarvisData、
  # org.jabref\JarvisData）与普通同名目录照常放行。
  # 任务项目管理工具数据根精确同拒（第二百二十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 223C 拒文献管理工具数据根，但任务项目管理工具
  # 数据根 %APPDATA%\Todoist（Todoist 桌面应用数据
  # 与离线缓存）、%APPDATA%\Asana（Asana 桌面
  # 配置文件与缓存）、%APPDATA%\ClickUp（ClickUp
  # 桌面 Preferences、剪贴板历史与缓存）与
  # %APPDATA%\Linear（Linear 桌面 Cache、Code
  # Cache 与 GPUCache）本身三面零覆盖——选作程序/
  # 数据/备份目录，文件散落整树，卸载递归删连带删
  # 任务项目管理工具设置、离线数据与缓存，再无
  # 恢复。精确相等即拒；专用子目录（Todoist\
  # JarvisData、Linear\JarvisData）与普通同名
  # 目录照常放行。
  # 音乐流媒体客户端数据根精确同拒（第二百二十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 224C 拒任务项目管理工具数据根，但音乐流媒体
  # 客户端数据根 %APPDATA%\TIDAL（TIDAL 桌面设置
  # 与 Cache）、%APPDATA%\deezer-desktop（Deezer
  # 桌面离线下载 Cache）、%LOCALAPPDATA%\Qobuz
  # （Qobuz 桌面程序与数据）与
  # %LOCALAPPDATA%\Amazon Music（Amazon Music
  # 本地 Data 缓存）本身三面零覆盖——选作程序/
  # 数据/备份目录，文件散落整树，卸载递归删连带删
  # 音乐流媒体客户端设置、离线数据与缓存，再无
  # 恢复。精确相等即拒；专用子目录（TIDAL\
  # JarvisData、Amazon Music\JarvisData）与普通
  # 同名目录照常放行。
  # 字幕编辑与转写工具数据根精确同拒（第二百二十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 225C 拒音乐流媒体客户端数据根，但字幕编辑与
  # 转写工具数据根 %APPDATA%\Subtitle Edit
  # （Subtitle Edit 安装版数据文件夹、设置与下载
  # 组件）、%APPDATA%\Aegisub（Aegisub 用户配置、
  # 自动备份与 automation 脚本）、%APPDATA%\Gaupol
  # （Gaupol Windows 配置档目录）与
  # %LOCALAPPDATA%\Buzz（Buzz 转写模型缓存）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删字幕编辑与转写工具
  # 设置、备份、脚本与模型缓存，再无恢复。精确
  # 相等即拒；专用子目录（Subtitle Edit\
  # JarvisData、Buzz\JarvisData）与普通同名目录
  # 照常放行。
  # 音乐库管理与标签工具数据根精确同拒（第二百二十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 226C 拒字幕编辑与转写工具数据根，但音乐库管理与
  # 标签工具数据根 %APPDATA%\MusicBee
  # （MusicBee 设置、库偏好与插件）、%APPDATA%\Mp3tag
  # （Mp3tag 标准安装配置文件夹）、
  # %APPDATA%\MusicBrainz（Picard.ini 设置）与
  # %LOCALAPPDATA%\Strawberry（Strawberry 收藏
  # 封面与库数据）本身三面零覆盖——选作程序/数据/
  # 备份目录，文件散落整树，卸载递归删连带删音乐库
  # 管理与标签工具设置、库数据、插件与封面，再无
  # 恢复。精确相等即拒；专用子目录（MusicBee\
  # JarvisData、Strawberry\JarvisData）与普通同名
  # 目录照常放行。
  # RSS订阅阅读器数据根精确同拒（第二百二十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 227C 拒音乐库管理与标签工具数据根，但 RSS 订阅
  # 阅读器数据根 %APPDATA%\Fluent Reader
  # （Fluent Reader 订阅与阅读状态）、
  # %LOCALAPPDATA%\RSS Guard 5（RSS Guard 用户
  # 数据、配置与数据库）、%LOCALAPPDATA%\QuiteRss
  # （QuiteRSS feeds.db 订阅数据库）与
  # %LOCALAPPDATA%\FeedDemon（FeedDemon 订阅与
  # Watches 数据）本身三面零覆盖——选作程序/数据/
  # 备份目录，文件散落整树，卸载递归删连带删 RSS
  # 订阅阅读器订阅、阅读状态、配置与数据库，再无
  # 恢复。精确相等即拒；专用子目录（Fluent Reader\
  # JarvisData、RSS Guard 5\JarvisData）与普通同名
  # 目录照常放行。
  # 终端模拟器数据根精确同拒（第二百二十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 228C 拒 RSS 订阅阅读器数据根，但终端模拟器
  # 数据根 %APPDATA%\alacritty（Alacritty
  # alacritty.toml 配置）、%APPDATA%\Tabby（Tabby
  # config.yaml 配置档与设置）、%APPDATA%\Hyper
  # （Hyper .hyper.js 配置与插件）与
  # %APPDATA%\electerm（electerm 已存连接、设置
  # 与数据库）本身三面零覆盖——选作程序/数据/
  # 备份目录，文件散落整树，卸载递归删连带删终端
  # 模拟器配置、配置档、插件、已存连接与数据库，
  # 再无恢复。精确相等即拒；专用子目录（alacritty\
  # JarvisData、Tabby\JarvisData）与普通同名
  # 目录照常放行。
  # DJ软件数据根精确同拒（第二百三十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 229C 拒终端模拟器数据根，但 DJ软件
  # 数据根 %LOCALAPPDATA%\VirtualDJ（VirtualDJ
  # database.xml 数据库、设置、播放列表与历史）、
  # %LOCALAPPDATA%\Serato（Serato 曲库数据库、
  # 历史与偏好）、%LOCALAPPDATA%\Native Instruments\
  # Traktor（Traktor 流媒体与分析数据）与
  # %APPDATA%\Pioneer\rekordbox6（rekordbox 曲库
  # 数据库、cue 点与播放列表）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载
  # 递归删连带删 DJ 曲库数据库、播放列表、cue 点、
  # 历史与设置，再无恢复。精确相等即拒；专用
  # 子目录（VirtualDJ\JarvisData、Serato\JarvisData）
  # 与普通同名目录照常放行。
  # 外设配置软件数据根精确同拒（第二百三十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 230C 拒 DJ软件数据根，但外设配置软件
  # 数据根 %LOCALAPPDATA%\LGHUB（Logitech G HUB
  # settings.db 设备配置与设置）、
  # %LOCALAPPDATA%\Razer（Razer Synapse 本地
  # 设备数据）、%APPDATA%\Corsair（CORSAIR iCUE
  # 配置文件与 CUE Backup）与
  # %APPDATA%\Elgato\StreamDeck（Stream Deck
  # 配置文件与配置备份）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载
  # 递归删连带删外设配置、宏、灯效与设置，
  # 再无恢复。精确相等即拒；专用
  # 子目录（LGHUB\JarvisData、Corsair\JarvisData）
  # 与普通同名目录照常放行。
  # 字体管理工具数据根精确同拒（第二百三十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 231C 拒外设配置软件数据根，但字体管理工具
  # 数据根 %APPDATA%\FontBase（FontBase 收藏、
  # 标签与设置）、%LOCALAPPDATA%\Extensis\
  # Connect Fonts（Connect Fonts 字体库）、
  # %LOCALAPPDATA%\Extensis\Suitcase Fusion
  # （Suitcase Fusion 字体库）与 %APPDATA%\
  # Proxima Software\FontExpert（FontExpert
  # 已知字体数据库与库数据）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载
  # 递归删连带删字体收藏、字体库、标签与设置，
  # 再无恢复。精确相等即拒；专用
  # 子目录（FontBase\JarvisData、
  # Extensis\Connect Fonts\JarvisData）
  # 与普通同名目录照常放行。
  # 家庭媒体服务器数据根精确同拒（第二百三十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 232C 拒字体管理工具数据根，但家庭媒体服务器
  # 数据根 %LOCALAPPDATA%\Plex Media Server（Plex
  # 媒体库数据库、元数据与设置）、%APPDATA%\
  # Emby-Server（Emby Server 配置、用户、数据库、
  # 插件与元数据）、%ProgramData%\Jellyfin\Server
  # （Jellyfin 媒体库数据库、配置与日志）与
  # %ProgramData%\UMS（Universal Media Server
  # 配置档与媒体数据库）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删媒体库数据库、元数据、用户与服务器设置，
  # 再无恢复。精确相等即拒；专用子目录
  # （Plex Media Server\JarvisData、
  # Jellyfin\Server\JarvisData）与普通同名目录
  # 照常放行。
  # 业余无线电工具数据根精确同拒（第二百三十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 233C 拒家庭媒体服务器数据根，但业余无线电工具
  # 数据根 %LOCALAPPDATA%\WSJT-X（WSJT-X 日志与
  # 可写文件）、%USERPROFILE%\fldigi.files（fldigi
  # 配置、宏与日志）、%APPDATA%\Log4OM2（Log4OM
  # 配置与数据结构）与 %APPDATA%\GridTracker2
  # （GridTracker2 设置、备份日志与呼号数据库）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删电台日志、配置、宏与
  # 设置，再无恢复。精确相等即拒；专用子目录
  # （WSJT-X\JarvisData、GridTracker2\JarvisData）
  # 与普通同名目录照常放行。
  # 天文摄影工具数据根精确同拒（第二百三十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 234C 拒业余无线电工具数据根，但天文摄影工具
  # 数据根 %LOCALAPPDATA%\NINA（N.I.N.A. 配置档、
  # 插件与日志）、%LOCALAPPDATA%\siril（Siril 配置
  # 与标注星表）、%APPDATA%\SharpCap（拍摄配置档与
  # 传感器分析数据）与 %LOCALAPPDATA%\PHD2（暗场
  # 库、坏点图与日志）本身三面零覆盖——选作程序/
  # 数据/备份目录，文件散落整树，卸载递归删连带删
  # 配置档、配置、星表与校准数据，再无恢复。精确
  # 相等即拒；专用子目录（NINA\JarvisData、
  # SharpCap\JarvisData）与普通同名目录照常放行。
  # 标签打印工具数据根精确同拒（第二百三十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 235C 拒天文摄影工具数据根，但标签打印工具
  # 数据根 %LOCALAPPDATA%\DYMO（DYMO Connect 设置
  # 与重置文件夹）、%PROGRAMDATA%\NiceLabel
  # （NiceLabel 系统文件夹与 product.config）、
  # %PROGRAMDATA%\Zebra Technologies
  # （ZebraDesigner 3 系统数据）与
  # %PROGRAMDATA%\Brady Corp（Brady Workstation
  # AddinsData、日志与 GHS 数据库）本身三面零
  # 覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删设置、系统配置、插件数据与
  # 数据库，再无恢复。精确相等即拒；专用子目录
  # （DYMO\JarvisData、NiceLabel\JarvisData）与
  # 普通同名目录照常放行。
  # 激光雕刻与CNC加工工具数据根精确同拒（第二百三十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 236C 拒标签打印工具数据根，但激光雕刻与CNC
  # 加工工具数据根 %LOCALAPPDATA%\LightBurn
  # （LightBurn 偏好与设备配置档）、
  # %APPDATA%\xTool Creative Space（XCS 缓存与
  # Local Storage）、%PROGRAMDATA%\Vectric
  # （VCarve 应用数据、刀具数据库与后处理器）与
  # %APPDATA%\gSender（gSender 配置与日志）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删偏好、设备配置档、刀具
  # 数据库、后处理器与机器配置，再无恢复。精确
  # 相等即拒；专用子目录（LightBurn\JarvisData、
  # Vectric\JarvisData）与普通同名目录照常放行。
  # 无人机地面站与飞控配置工具数据根精确同拒（第二百三十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 237C 拒激光雕刻与CNC加工工具数据根，但无人机
  # 地面站与飞控配置工具数据根
  # %APPDATA%\org.qgroundcontrol（QGroundControl.ini
  # 设置）、%PROGRAMDATA%\Mission Planner（跨用户
  # 地图/高程缓存与参数缓存）、
  # %LOCALAPPDATA%\betaflight-configurator（NW.js
  # User Data 配置）与 %APPDATA%\DJI Assistant 2
  # （升级日志）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删地面站
  # 设置、缓存与日志，再无恢复。精确相等即拒；专用
  # 子目录（org.qgroundcontrol\JarvisData、
  # Mission Planner\JarvisData）与普通同名目录
  # 照常放行。
  # 骑行训练与运动数据分析工具数据根精确同拒（第二百三十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 238C 拒无人机地面站与飞控配置工具数据根，但骑行
  # 训练与运动数据分析工具数据根
  # %LOCALAPPDATA%\Zwift（Activities/Logs/Workouts）、
  # %APPDATA%\TrainerRoad（本地应用数据）、
  # %APPDATA%\goldencheetah.org（GoldenCheetah.ini
  # 系统设置）与 %LOCALAPPDATA%\MyWhoosh（活动 FIT
  # 缓存）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删训练活动、
  # 训练课、设置与缓存，再无恢复。精确相等即拒；专用
  # 子目录（Zwift\JarvisData、TrainerRoad\JarvisData）
  # 与普通同名目录照常放行。
  # 航空飞行计划与飞行模拟辅助工具数据根精确同拒（第二百四十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 239C 拒骑行训练与运动数据分析工具数据根，但航空
  # 飞行计划与飞行模拟辅助工具数据根
  # %APPDATA%\ABarthel（Little Navmap 设置/数据库/
  # 日志簿）、%APPDATA%\Navigraph Charts（window-
  # state.json/logs）、%APPDATA%\Orbx\Volanta（logs/
  # plugins）与 %APPDATA%\HiFi（Active Sky AS_FS
  # 数据）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删飞行计划、
  # 日志簿、设置、插件与天气数据，再无恢复。精确相等
  # 即拒；专用子目录（ABarthel\JarvisData、
  # Navigraph Charts\JarvisData）与普通同名目录照常
  # 放行。
  # 棋类对弈与分析工具数据根精确同拒（第二百四十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 240C 拒航空飞行计划与飞行模拟辅助工具数据根，但棋类
  # 对弈与分析工具数据根
  # %APPDATA%\ChessBase（Engines.UCI 引擎设置）、
  # %APPDATA%\Sabaki（围棋 SGF 编辑器设置/引擎/日志）、
  # %APPDATA%\Ogatak（围棋 GUI 数据）与
  # %APPDATA%\HIARCS Chess（开局书/学习文件/自动保存
  # 棋局）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删引擎设置、棋谱、
  # 分析数据与开局书，再无恢复。精确相等
  # 即拒；专用子目录（ChessBase\JarvisData、
  # Sabaki\JarvisData）与普通同名目录照常
  # 放行。
  # 虚拟桌面跑团与地图制作工具数据根精确同拒（第二百四十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 241C 拒棋类对弈与分析工具数据根，但虚拟桌面跑团与
  # 地图制作工具数据根
  # %APPDATA%\SmiteWorks\Fantasy Grounds（战役/角色/
  # 扩展/模块/规则集/棋子）、
  # %LOCALAPPDATA%\FoundryVTT（世界/模块/系统/配置）、
  # %APPDATA%\Dungeondraft（配置/素材包）与
  # %APPDATA%\Wonderdraft（素材包/笔刷/主题）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删战役、世界、地图素材与设置，再无
  # 恢复。精确相等即拒；专用子目录
  # （SmiteWorks\Fantasy Grounds\JarvisData、
  # FoundryVTT\JarvisData）与普通同名目录照常放行。
  # 游戏模组管理器工具数据根精确同拒（第二百四十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 242C 拒虚拟桌面跑团与地图制作工具数据根，但游戏
  # 模组管理器工具数据根
  # %APPDATA%\Vortex（模组档案/暂存/下载/配置）、
  # %APPDATA%\r2modmanPlus-local（各游戏 profiles/
  # 缓存/配置）、%APPDATA%\Thunderstore Mod Manager
  # （DataFolder 各游戏 profiles/缓存）与
  # %APPDATA%\CurseForge（agent/logs/设置缓存）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删模组档案、profiles、缓存与设置，
  # 再无恢复。精确相等即拒；专用子目录
  # （Vortex\JarvisData、CurseForge\JarvisData）与
  # 普通同名目录照常放行。
  # 漫画阅读与管理工具数据根精确同拒（第二百四十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 243C 拒游戏模组管理器工具数据根，但漫画阅读与
  # 管理工具数据根
  # %LOCALAPPDATA%\YACReader（书库设置/阅读数据）、
  # %APPDATA%\cYo\ComicRack（书库数据库/脚本/设置）、
  # %APPDATA%\cYo\ComicRack Community Edition
  # （书库数据库/脚本/设置）与 %APPDATA%\OpenComic
  # （书库/书签/设置）本身三面零覆盖——选作程序/数据/
  # 备份目录，文件散落整树，卸载递归删连带删书库
  # 数据、脚本、书签与设置，再无恢复。精确相等即拒；
  # 专用子目录（YACReader\JarvisData、
  # OpenComic\JarvisData）与普通同名目录照常放行。
  # 电子书阅读与编辑工具数据根精确同拒（第二百四十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 244C 拒漫画阅读与管理工具数据根，但电子书阅读与
  # 编辑工具数据根
  # %LOCALAPPDATA%\sigil-ebook\sigil（偏好/词典/模板/
  # 工作区）、%APPDATA%\EDRLab.ThoriumReader（导入
  # 出版物/书库数据库/书签/批注）、%APPDATA%\koodo-reader
  # （书库图书/封面/配置数据库/笔记/进度）与
  # %LOCALAPPDATA%\Kobo\Kobo Desktop Edition（同步
  # kepub 图书/Kobo.sqlite）本身三面零覆盖——选作程序/
  # 数据/备份目录，文件散落整树，卸载递归删连带删
  # 偏好、出版物、书库数据、笔记与设置，再无恢复。
  # 精确相等即拒；专用子目录（sigil\JarvisData、
  # koodo-reader\JarvisData）与普通同名目录照常放行。
  # 食谱管理软件数据根精确同拒（第二百四十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 245C 拒电子书阅读与编辑工具数据根，但食谱管理软件
  # 数据根
  # %LOCALAPPDATA%\Paprika Recipe Manager 3（食谱数据库/
  # 照片/餐单/购物清单）、%LOCALAPPDATA%\DVO\Cook'n
  # （食谱数据库工作区/食谱集/设置）、
  # %LOCALAPPDATA%\Radium Technologies\Living Cookbook
  # （食谱数据库/食材/设置）与 %ProgramData%\MasterCook 20
  # （MC World 数据/食谱集/收藏状态）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删食谱、数据库、餐单与设置，再无恢复。精确
  # 相等即拒；专用子目录（Paprika Recipe Manager 3\
  # JarvisData、Cook'n\JarvisData）与普通同名目录照常放行。
  # 刺绣制版软件数据根精确同拒（第二百四十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 246C 拒食谱管理软件数据根，但刺绣制版软件数据根
  # %ProgramData%\Wilcom\Hatch Embroidery（自定义字体/
  # 资产/版本状态）、%ProgramData%\Wilcom\
  # EmbroideryStudio（设计模板/自定义资产）、
  # %ProgramData%\BERNINA\BERNINA Embroidery（边框/
  # 字体/纹样/印章/模板/默认设置）与 %APPDATA%\EMBIRD64
  # （用户数据/插件/设置）本身三面零覆盖——选作程序/
  # 数据/备份目录，文件散落整树，卸载递归删连带删
  # 刺绣资产、模板、字体与设置，再无恢复。精确相等
  # 即拒；专用子目录（Hatch Embroidery\JarvisData、
  # EMBIRD64\JarvisData）与普通同名目录照常放行。
  # 家装设计软件数据根精确同拒（第二百四十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 247C 拒刺绣制版软件数据根，但家装设计软件数据根
  # %APPDATA%\eTeks\Sweet Home 3D（偏好/导入家具/
  # 纹理/插件/恢复）、%APPDATA%\Chief Architect Inc
  # （程序偏好）、%APPDATA%\IMSI Design（FloorPlan
  # 用户数据/设置）与 %ProgramData%\IMSI Design
  # （共享 FloorPlan 数据）本身三面零覆盖——选作程序/
  # 数据/备份目录，文件散落整树，卸载递归删连带删
  # 家装资产、库、模板与设置，再无恢复。精确相等
  # 即拒；专用子目录（Sweet Home 3D\JarvisData、
  # IMSI Design\JarvisData）与普通同名目录照常放行。
  # 刻字裁切机软件数据根精确同拒（第二百四十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 248C 拒家装设计软件数据根，但刻字裁切机软件数据根
  # %APPDATA%\com.aspexsoftware.Silhouette_Studio
  # （Silhouette Studio 偏好/自定义材料设置）、
  # %ProgramData%\com.aspexsoftware.
  # Silhouette_Studio.8（本地设计库）、%APPDATA%\
  # SignCut（SignCut Pro 1 裁切机设置）与 %APPDATA%\
  # SignCut 2（SignCut Pro 2 裁切机设置）本身三面零
  # 覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删设计库、自定义材料、偏好与裁切
  # 机设置，再无恢复。精确相等即拒；专用子目录
  # （SignCut\JarvisData）与普通同名目录照常放行。
  # 积木建模软件数据根精确同拒（第二百五十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 249C 拒刻字裁切机软件数据根，但积木建模软件数据根
  # %LOCALAPPDATA%\Stud.io（BrickLink Studio 自定义
  # 零件/装饰/调色板）、%LOCALAPPDATA%\Stud.io Backup
  # （Studio 自定义零件与调色板备份）、%APPDATA%\LDCad
  # （LDCad 配置/零件箱/脚本）与 %LOCALAPPDATA%\
  # LPub3D Software\LPub3D（LPub3D 配置/零件库/渲染
  # 设置）本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删自定义零件、装饰、
  # 调色板、配置、脚本、零件库与渲染设置，再无恢复。
  # 精确相等即拒；专用子目录（Stud.io\JarvisData）与
  # 普通同名目录照常放行。
  # 剧本与长篇写作软件数据根精确同拒（第二百五十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 250C 拒积木建模软件数据根，但剧本与长篇写作软件
  # 数据根 %APPDATA%\Final Draft（Final Draft 数据/
  # 语言文件/剧本备份）、%APPDATA%\Fade In（Fade In
  # 词典/模板/自动保存备份/快捷键映射）、
  # %LOCALAPPDATA%\LiteratureAndLatte\Scrivener
  # （Scrivener 项目模板/布局/编译设置/剧本格式/个人
  # 词表/主题/自动备份）与 %LOCALAPPDATA%\Movie
  # Magic Screenwriter（Movie Magic Screenwriter 设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删剧本备份、模板、布局、编译
  # 与剧本格式设置、词典、词表、主题与设置，再无恢复。
  # 精确相等即拒；专用子目录（Final Draft\JarvisData）
  # 与普通同名目录照常放行。
  # 直播制作软件数据根精确同拒（第二百五十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 251C 拒剧本与长篇写作软件数据根，但直播制作软件
  # 数据根 %APPDATA%\slobs-client（Streamlabs Desktop
  # 用户数据/场景集合/设置/缓存）、%ProgramData%\
  # XSplit\Broadcaster（XSplit Broadcaster 演示文稿
  # 备份/崩溃转储）、%APPDATA%\Wirecast（Wirecast
  # 偏好设置）与 %APPDATA%\ManyCam（ManyCam 设置/
  # 日志）本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删场景集合、演示文稿
  # 备份、偏好设置、设置、日志与缓存，再无恢复。
  # 精确相等即拒；专用子目录（slobs-client\JarvisData）
  # 与普通同名目录照常放行。
  # 屏幕录制软件数据根精确同拒（第二百五十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 252C 拒直播制作软件数据根，但屏幕录制软件
  # 数据根 %LOCALAPPDATA%\TechSmith\Camtasia
  # （Camtasia 授权与应用数据）、%APPDATA%\Loom
  # （Loom 日志/设置）、%APPDATA%\Blueberry
  # （FlashBack 录制设置）与 %LOCALAPPDATA%\
  # Movavi\Screen Recorder（Movavi Screen Recorder
  # 缓存/应用数据）本身三面零覆盖——选作程序/数据/
  # 备份目录，文件散落整树，卸载递归删连带删授权与
  # 应用数据、日志、设置与缓存，再无恢复。
  # 精确相等即拒；专用子目录（Loom\JarvisData）
  # 与普通同名目录照常放行。
  # 词典翻译软件数据根精确同拒（第二百五十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 253C 拒屏幕录制软件数据根，但词典翻译软件
  # 数据根 %APPDATA%\GoldenDict（GoldenDict 配置
  # 与索引）、%APPDATA%\DeepL Voice（DeepL Voice
  # 设置、会议转写与日志）、%LOCALAPPDATA%\Yodao\
  # DeskDict（有道词典设置、生词本与离线词库）与
  # %LOCALAPPDATA%\Francochinois\eudic（欧路词典
  # 本地词典、学习数据与缓存）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删连带
  # 删配置、转写、生词本、词库与学习数据，再无恢复。
  # 精确相等即拒；专用子目录（GoldenDict\JarvisData）
  # 与普通同名目录照常放行。
  # 统计分析软件数据根精确同拒（第二百五十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 254C 拒词典翻译软件数据根，但统计分析软件
  # 数据根 %LOCALAPPDATA%\RStudio（RStudio 内部状态、
  # 打开文档、未保存源文件与日志）、%APPDATA%\IBM\
  # SPSS Statistics（SPSS Statistics 用户偏好与已装
  # 扩展）、%LOCALAPPDATA%\OriginLab（Origin 已装应用、
  # 模板与定制数据）与 %APPDATA%\GraphPad Software\
  # Prism（Prism 偏好、配色方案、自定义方程与日志）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删状态、未保存源文件、偏好、
  # 扩展、应用、模板、方程与日志，再无恢复。
  # 精确相等即拒；专用子目录（RStudio\JarvisData）
  # 与普通同名目录照常放行。
  # 模拟赛车伴随工具数据根精确同拒（第二百五十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 255C 拒统计分析软件数据根，但模拟赛车伴随
  # 工具数据根 %LOCALAPPDATA%\SimHubWpf（SimHub
  # 设置、许可证激活与启动偏好）、%LOCALAPPDATA%\
  # Britton_IT_Ltd（CrewChief 配置文件与全部设置）、
  # %LOCALAPPDATA%\Racelabapps（RaceLab 本地安装
  # 与设置数据）与 %APPDATA%\Kapps（Kapps 设置，
  # 官方 FAQ 指明备份此夹）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删设置、许可证激活、配置、布局与叠加层
  # 偏好，再无恢复。
  # 精确相等即拒；专用子目录（SimHubWpf\JarvisData）
  # 与普通同名目录照常放行。
  # 软件定义无线电接收与解码工具数据根精确同拒（第二百五十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 256C 拒模拟赛车伴随工具数据根，但软件定义无线电
  # 接收与解码工具数据根 %APPDATA%\SDR-RADIO.com (V3)
  # （SDR Console 收藏、滤波器定义与卫星 TLE 缓存）、
  # %APPDATA%\f4exb\SDRangel（SDRangel 配置与航空
  # 数据库等下载数据）、%APPDATA%\SDRplay（SDRuno
  # 设置 ini 与日志）与 %APPDATA%\UniTrunker
  # （UniTrunker.xml 电台系统数据与 Configure.xml
  # 接收机配置）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删收藏、滤波器
  # 定义、配置、设置与电台系统数据，再无恢复。
  # 精确相等即拒；专用子目录（SDRplay\JarvisData）
  # 与普通同名目录照常放行。
  # 像素画与精灵图编辑工具数据根精确同拒（第二百五十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 257C 拒软件定义无线电接收与解码工具数据根，但像素画
  # 与精灵图编辑工具数据根 %APPDATA%\Aseprite
  # （aseprite.ini 偏好、自定义画笔、快捷键与 sessions
  # 恢复备份）、%LOCALAPPDATA%\Piskel（User Data 本地
  # 数据与缓存）、%APPDATA%\PyxelEdit（local store
  # settings 快捷键与日志）与 %APPDATA%\Pixelorama
  # （config.ini 设置、logs 与 layouts）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删偏好、画笔、快捷键、恢复备份、设置与布局，
  # 再无恢复。
  # 精确相等即拒；专用子目录（Aseprite\JarvisData）
  # 与普通同名目录照常放行。
  # 扫描与OCR工具数据根精确同拒（第二百五十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 258C 拒像素画与精灵图编辑工具数据根，但扫描与
  # OCR工具数据根 %APPDATA%\ABBYY（FineReader
  # 设置与用户词典）、%APPDATA%\NAPS2
  # （profiles.xml/config.xml 扫描配置档与 OCR
  # 组件）、%APPDATA%\LaserSoft Imaging
  # （SilverFast 偏好与 NegaFix 配置档）与
  # %APPDATA%\ScanSoft\OmniPage18（OmniPage
  # 分区/增强模板、训练文件、用户词典与工作流）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删设置、配置档、
  # 模板、词典与工作流，再无恢复。
  # 精确相等即拒；专用子目录（ABBYY\JarvisData）
  # 与普通同名目录照常放行。
  # 桌面壁纸与桌面小部件工具数据根精确同拒（第二百六十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 259C 拒扫描与OCR工具数据根，但桌面壁纸与桌面
  # 小部件工具数据根 %APPDATA%\Rainmeter
  # （Rainmeter.ini 设置、布局与插件）、
  # %LOCALAPPDATA%\Lively Wallpaper（壁纸与
  # 设置）、%LOCALAPPDATA%\DisplayFusion
  # （壁纸历史、日志与生成壁纸文件）与 %APPDATA%\
  # Stardock\Fences（布局快照、备份与排障日志）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删设置、布局、
  # 壁纸、历史、快照与备份，再无恢复。
  # 精确相等即拒；专用子目录（Rainmeter\JarvisData）
  # 与普通同名目录照常放行。
  # BIM建筑信息模型工具数据根精确同拒（第二百六十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 260C 拒桌面壁纸与桌面小部件工具数据根，但 BIM
  # 建筑信息模型工具数据根 %APPDATA%\Autodesk\Revit
  # （各版本 Revit.ini、快捷键与插件）、
  # %APPDATA%\Graphisoft（Archicad 偏好、工作环境
  # 与 Teamwork 缓存）、%APPDATA%\Nemetschek\
  # Vectorworks（各版本库、插件、设置与工作区）与
  # %LOCALAPPDATA%\Trimble\Tekla Structures（各版本
  # user.ini、选项与功能区定制）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载
  # 递归删连带删设置、快捷键、插件、偏好、工作
  # 环境、库、工作区与定制，再无恢复。
  # 精确相等即拒；专用子目录（Graphisoft\JarvisData）
  # 与普通同名目录照常放行。
  # UI原型设计工具数据根精确同拒（第二百六十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 261C 拒 BIM 建筑信息模型工具数据根，但 UI
  # 原型设计工具数据根 %APPDATA%\Figma（桌面版
  # Desktop/DesktopProfile 缓存与会话）、
  # %LOCALAPPDATA%\Axure（本地设置与各版本自动
  # 保存项目备份）、%APPDATA%\Balsamiq\
  # Balsamiq Wireframes（Support Folder 项目备份
  # LocalFiles/UnsavedFiles）与 %LOCALAPPDATA%\
  # Justinmind（Default 日志与工作区配置）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删缓存、会话、设置、
  # 自动保存备份、项目备份与工作区配置，再无恢复。
  # 精确相等即拒；专用子目录（Figma\JarvisData）
  # 与普通同名目录照常放行。
  # 服装制版与3D试衣工具数据根精确同拒（第二百六十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 262C 拒 UI 原型设计工具数据根，但服装制版与
  # 3D试衣工具数据根 %LOCALAPPDATA%\CLO（CLO/
  # Marvelous Designer 应用数据）、
  # %LOCALAPPDATA%\Browzwear\VStitcher
  # （VStitcher 插件与日志）、%APPDATA%\
  # Seamly2DTeam（Seamly2D 设置 ini）与
  # %LOCALAPPDATA%\Seamly2D（Seamly2D 运行
  # 日志）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删应用
  # 数据、插件、日志与设置，再无恢复。
  # 精确相等即拒；专用子目录（CLO\JarvisData）
  # 与普通同名目录照常放行。
  # 航海导航软件数据根精确同拒（第二百六十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 263C 拒服装制版与3D试衣工具数据根，但航海
  # 导航软件数据根 %ProgramData%\opencpn（OpenCPN
  # 配置、航点/航线/航迹与日志）、%LOCALAPPDATA%\
  # Rose Point Navigation Systems（Coastal Explorer
  # 数据文件夹）、%ProgramData%\TimeZero（TimeZero
  # 偏好与记录数据）与 %ProgramData%\Expedition
  # （Expedition 日志/归档/配置与 marks 数据库）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删配置、航点、
  # 航线、航迹、偏好、日志与数据库，再无恢复。
  # 精确相等即拒；专用子目录（opencpn\JarvisData）
  # 与普通同名目录照常放行。
  # 语言学田野调查工具数据根精确同拒（第二百六十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 264C 拒航海导航软件数据根，但语言学田野
  # 调查工具数据根 %APPDATA%\Praat（Praat 偏好、
  # 按钮文件与插件）、%ProgramData%\SIL\FieldWorks
  # （FLEx 项目文件夹与 Linked Files）、
  # %LOCALAPPDATA%\SayMore（SayMore.settings 设置）
  # 与 %LOCALAPPDATA%\SIL\Bloom（Bloom ReaderTools
  # 设置、Collections 与 localizations）本身三面
  # 零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删偏好、项目、设置与
  # 收藏集，再无恢复。
  # 精确相等即拒；专用子目录（Praat\JarvisData）
  # 与普通同名目录照常放行。
  # 圣经研读工具数据根精确同拒（第二百六十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 265C 拒语言学田野调查工具数据根，但圣经研读
  # 工具数据根 %LOCALAPPDATA%\Logos（Logos 程序、
  # Data 资源库与索引）、%LOCALAPPDATA%\Verbum
  # （Verbum 程序、Data 资源库与索引）、
  # %LOCALAPPDATA%\Accordance（Accordance
  # Preferences 偏好与设置）与 %APPDATA%\The Word
  # （theWord 用户模块与 config 配置）本身三面
  # 零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删资源库、偏好与用户
  # 模块，再无恢复。
  # 精确相等即拒；专用子目录（Logos\JarvisData）
  # 与普通同名目录照常放行。
  # 2D动画与漫画绘画工具数据根精确同拒（第二百六十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 266C 拒圣经研读工具数据根，但2D动画与漫画
  # 绘画工具数据根 %APPDATA%\Toon Boom Animation
  # （Harmony 偏好与设置）、%APPDATA%\CELSYSUserData
  # （Clip Studio Paint 用户数据、素材与设置）、
  # %APPDATA%\Pencil2D（预设与笔刷）与
  # %LOCALAPPDATA%\FireAlpaca（配置、笔刷与预设）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删偏好、素材、
  # 预设与笔刷，再无恢复。
  # 精确相等即拒；专用子目录（Pencil2D\JarvisData）
  # 与普通同名目录照常放行。
  # 数学与数值计算软件数据根精确同拒（第二百六十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 267C 拒2D动画与漫画绘画工具数据根，但数学与
  # 数值计算软件数据根 %APPDATA%\Mathematica
  # （Wolfram 用户基目录：偏好、初始化与应用包）、
  # %APPDATA%\MathWorks（MATLAB 设置、布局与命令
  # 历史）、%APPDATA%\Scilab（SCIHOME 偏好与历史）与
  # %APPDATA%\octave（GNU Octave GUI 设置与历史）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删偏好、应用包、
  # 设置与历史，再无恢复。
  # 精确相等即拒；专用子目录（Scilab\JarvisData）
  # 与普通同名目录照常放行。
  # 乐谱制版软件数据根精确同拒（第二百六十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 268C 拒数学与数值计算软件数据根，但乐谱制版
  # 软件数据根 %APPDATA%\MakeMusic（Finale 偏好、
  # 模板与配置，位于 MakeMusic\Finale <version>）、
  # %APPDATA%\Avid\Sibelius（Sibelius 谱面样式、
  # 稿纸、播放配置与偏好）、%APPDATA%\tuxguitar
  # （TuxGuitar 配置、历史、调弦与模板）与
  # %APPDATA%\Steinberg\Dorico 6（Dorico 用户配置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删偏好、模板、
  # 样式、配置与历史，再无恢复。
  # 精确相等即拒；专用子目录（tuxguitar\JarvisData）
  # 与普通同名目录照常放行。
  # 环境变量缺失为空值不误拒。
  $exactRoots = @(
    $env:USERPROFILE,
    (Join-Path $env:USERPROFILE "Documents"), (Join-Path $env:USERPROFILE "Desktop"),
    $env:LOCALAPPDATA, $env:APPDATA, $env:TEMP,
    $env:ProgramData, $env:PUBLIC,
    $(if ($env:USERPROFILE) { Split-Path -LiteralPath $env:USERPROFILE -Parent }),
    $(if ($env:USERPROFILE) { Join-Path (Split-Path -LiteralPath $env:USERPROFILE -Parent) "Default" }),
    $(if ($env:USERPROFILE) { Join-Path (Split-Path -LiteralPath $env:USERPROFILE -Parent) "Default User" }),
    (Join-Path $env:USERPROFILE "Application Data"),
    (Join-Path $env:USERPROFILE "Local Settings"),
    (Join-Path $env:USERPROFILE "Local Settings\Application Data"),
    (Join-Path $env:USERPROFILE "My Documents"),
    (Join-Path $env:USERPROFILE "Downloads"),
    (Join-Path $env:USERPROFILE "Pictures"),
    (Join-Path $env:USERPROFILE "Music"),
    (Join-Path $env:USERPROFILE "Videos"),
    (Join-Path $env:USERPROFILE "AppData"),
    (Join-Path $env:USERPROFILE "AppData\LocalLow"),
    $env:OneDrive, $env:OneDriveConsumer,
    $env:OneDriveCommercial,
    (Join-Path $env:USERPROFILE "OneDrive"),
    $(if ($env:SystemRoot) { Join-Path ([System.IO.Path]::GetPathRoot($env:SystemRoot)) "Documents and Settings" }),
    $(if ($env:USERPROFILE -and $env:SystemRoot) { Join-Path (Join-Path ([System.IO.Path]::GetPathRoot($env:SystemRoot)) "Documents and Settings") (Split-Path -LiteralPath $env:USERPROFILE -Leaf) }),
    $(if ($env:USERPROFILE) { Join-Path (Split-Path -LiteralPath $env:USERPROFILE -Parent) "All Users" }),
    $(if ($env:SystemRoot) { Join-Path (Join-Path ([System.IO.Path]::GetPathRoot($env:SystemRoot)) "Documents and Settings") "All Users" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\Start Menu" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Startup" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\Start Menu" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\Start Menu\Programs" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\Start Menu\Programs\Startup" }),
    $(if ($env:PUBLIC) { Join-Path $env:PUBLIC "Desktop" }),
    $(if ($env:PUBLIC) { Join-Path $env:PUBLIC "Documents" }),
    $(if ($env:PUBLIC) { Join-Path $env:PUBLIC "Downloads" }),
    $(if ($env:PUBLIC) { Join-Path $env:PUBLIC "Pictures" }),
    $(if ($env:PUBLIC) { Join-Path $env:PUBLIC "Music" }),
    $(if ($env:PUBLIC) { Join-Path $env:PUBLIC "Videos" }),
    (Join-Path $env:USERPROFILE "Contacts"),
    (Join-Path $env:USERPROFILE "Favorites"),
    (Join-Path $env:USERPROFILE "Links"),
    (Join-Path $env:USERPROFILE "Saved Games"),
    (Join-Path $env:USERPROFILE "Searches"),
    (Join-Path $env:USERPROFILE "3D Objects"),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\SendTo" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\Recent" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\Templates" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\Network Shortcuts" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\Printer Shortcuts" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Internet Explorer\Quick Launch" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\Templates" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\INetCache" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\INetCookies" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\History" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\WebCache" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\Explorer" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\Temporary Internet Files" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\Cookies" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Programs" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Packages" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\WindowsApps" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Credentials" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Credentials" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Protect" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Crypto" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Vault" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Vault" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Crypto" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\SystemCertificates" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\SystemCertificates" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\SystemCertificates" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Crypto" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Package Cache" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Package Cache" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "CrashDumps" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\WER" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\WER" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\TokenBroker" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\IdentityCache" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\OneAuth" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Ngc" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows Defender" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Search" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "USOShared" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "USOPrivate" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Network\Downloader" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Wlansvc" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\WwanSvc" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Network\Connections" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Network\Connections" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\AppRepository" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\CapabilityAccessManager" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\CloudStore" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "ConnectedDevicesPlatform" },
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\DeliveryOptimization" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Provisioning" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Diagnosis" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows Security" },
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Group Policy" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\Maps" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\DeviceMetadataStore" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\Hyper-V" },
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\Containers" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\GameExplorer" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\Ringtones" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Microsoft\Windows\RetailDemo" },
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\Fonts" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\Notifications" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\Clipboard" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\Themes" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\Libraries" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Windows\AccountPictures" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\SettingSync" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Windows\Application Shortcuts" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Edge\User Data" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Google\Chrome\User Data" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Mozilla\Firefox\Profiles" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Mozilla\Firefox\Profiles" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Outlook" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Microsoft\Outlook" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Thunderbird\Profiles" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Thunderbird\Profiles" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Microsoft\Teams" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Slack" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "discord" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Zoom" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Code" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Cursor" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "JetBrains" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "JetBrains" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "1Password" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "1Password" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Bitwarden" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "KeePassXC" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".ssh" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "gnupg" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".aws" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".kube" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".azure" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "gcloud" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".docker" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "terraform.d" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GitHub CLI" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".cargo" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".m2" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "NuGet" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".gradle" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".nuget" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".rustup" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".android" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".bun" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Volta" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".pyenv" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".dotnet" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Composer" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "npm" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "pnpm" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".gem" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".claude" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".codex" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".cursor" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".ollama" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".vscode" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".windsurf" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".trae" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".eclipse" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".config" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".local" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".cache" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".deno" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".minikube" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".vagrant.d" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".ansible" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".terraform.d" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".pulumi" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".fly" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".wrangler" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".supabase" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".oci" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".aliyun" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".tccli" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".hcloud" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".gemini" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".continue" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".codeium" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".augment" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE "OpenVPN" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Syncthing" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "rclone" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "kopia" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "obsidian" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".config\joplin-desktop" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".logseq" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Anki2" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GIMP" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "inkscape" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "krita" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Blender Foundation" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "audacity" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "obs-studio" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "HandBrake" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "vlc" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "LibreOffice" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Adobe" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "SumatraPDF" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Zotero" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Notion" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Evernote" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Typora" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "calibre" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Telegram Desktop" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Signal" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Element" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Spotify" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "qBittorrent" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "uTorrent" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "BitTorrent" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "deluge" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "foobar2000" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Kodi" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "mpv" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "AIMP" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GHISLER" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "XYplorer" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "doublecmd" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GPSoftware" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "WinRAR" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PeaZip" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Bandizip" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "IZArc" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Everything" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Listary" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Ditto" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Greenshot" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "FileZilla" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Cyberduck" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "mRemoteNG" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Termius" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PrusaSlicer" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "BambuStudio" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "OrcaSlicer" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "cura" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "REAPER" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Ableton" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Steinberg" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PreSonus" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "FreeCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "QGIS" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SketchUp" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "kicad" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DBeaverData" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "pgAdmin" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MongoDB Compass" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "HeidiSQL" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Postman" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Insomnia" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Apifox" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Bruno" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Notepad++" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Sublime Text" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Atom" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Brackets" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "AnyDesk" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "TeamViewer" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "RustDesk" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Splashtop" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "LastPass" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Dashlane" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "NordPass" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "RoboForm" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Exodus" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Electrum" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Ledger Live" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Sparrow" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Mullvad VPN" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "NordVPN" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "ProtonVPN" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "ExpressVPN" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Dropbox" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Google\DriveFS" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Box\Box" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Mega Limited\MEGAsync" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Backblaze" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Acronis" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Veeam" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "CrashPlan" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Malwarebytes" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Kaspersky Lab" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Sophos" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "AVAST Software" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA ".minecraft" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Factorio" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "StardewValley" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Ryujinx" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GnuCash" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Quicken" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Intuit" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Sage" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "IrfanView" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "XnViewMP" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "FastStone" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "digikam" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".VirtualBox" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "VMware" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "BlueStacks_nxt" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Genymobile" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "ShareX" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "flameshot" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "TechSmith" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PicPick" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Foxit Software" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PDF-XChange" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Nitro" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "PDF24" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "EpicGamesLauncher" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Battle.net" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Ubisoft Game Launcher" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "GOG.com" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "OpenSCAD" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "MuseScore" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Stellarium" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GeoGebra" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "kdenlive" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "LosslessCut" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "CapCut" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Meltytech" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "darktable" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "RawTherapee" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "CaptureOne" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "DxO" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "draw.io" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Freeplane" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "yWorks\yEd" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "TheBrain" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "OmegaT" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MemoQ" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Trados" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Virtaal" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "RootsMagic" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Calico Pie" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Incline Software" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "gramps" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "EndNote" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Swiss Academic Software" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Mendeley Ltd" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "org.jabref" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Todoist" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Asana" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ClickUp" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Linear" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "TIDAL" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "deezer-desktop" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Qobuz" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Amazon Music" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Subtitle Edit" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Aegisub" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Gaupol" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Buzz" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MusicBee" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Mp3tag" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MusicBrainz" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Strawberry" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Fluent Reader" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "RSS Guard 5" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "QuiteRss" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "FeedDemon" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "alacritty" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Tabby" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Hyper" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "electerm" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "VirtualDJ" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Serato" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Native Instruments\Traktor" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Pioneer\rekordbox6" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "LGHUB" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Razer" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Corsair" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Elgato\StreamDeck" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "FontBase" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Extensis\Connect Fonts" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Extensis\Suitcase Fusion" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Proxima Software\FontExpert" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Plex Media Server" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Emby-Server" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Jellyfin\Server" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "UMS" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "WSJT-X" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE "fldigi.files" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Log4OM2" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GridTracker2" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "NINA" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "siril" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SharpCap" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "PHD2" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "DYMO" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "NiceLabel" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Zebra Technologies" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Brady Corp" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "LightBurn" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "xTool Creative Space" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Vectric" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "gSender" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "org.qgroundcontrol" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Mission Planner" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "betaflight-configurator" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DJI Assistant 2" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Zwift" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "TrainerRoad" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "goldencheetah.org" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "MyWhoosh" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ABarthel" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Navigraph Charts" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Orbx\Volanta" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "HiFi" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ChessBase" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Sabaki" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Ogatak" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "HIARCS Chess" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SmiteWorks\Fantasy Grounds" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "FoundryVTT" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Dungeondraft" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Wonderdraft" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Vortex" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "r2modmanPlus-local" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Thunderstore Mod Manager" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "CurseForge" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "YACReader" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "cYo\ComicRack" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "cYo\ComicRack Community Edition" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "OpenComic" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "sigil-ebook\sigil" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "EDRLab.ThoriumReader" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "koodo-reader" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Kobo\Kobo Desktop Edition" },
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Paprika Recipe Manager 3" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "DVO\Cook'n" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Radium Technologies\Living Cookbook" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "MasterCook 20" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Wilcom\Hatch Embroidery" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Wilcom\EmbroideryStudio" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "BERNINA\BERNINA Embroidery" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "EMBIRD64" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "eTeks\Sweet Home 3D" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Chief Architect Inc" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "IMSI Design" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "IMSI Design" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "com.aspexsoftware.Silhouette_Studio" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "com.aspexsoftware.Silhouette_Studio.8" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SignCut" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SignCut 2" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Stud.io" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Stud.io Backup" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "LDCad" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "LPub3D Software\LPub3D" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Final Draft" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Fade In" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "LiteratureAndLatte\Scrivener" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Movie Magic Screenwriter" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "slobs-client" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "XSplit\Broadcaster" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Wirecast" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ManyCam" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "TechSmith\Camtasia" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Loom" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Blueberry" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Movavi\Screen Recorder" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GoldenDict" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DeepL Voice" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Yodao\DeskDict" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Francochinois\eudic" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "RStudio" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "IBM\SPSS Statistics" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "OriginLab" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GraphPad Software\Prism" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "SimHubWpf" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Britton_IT_Ltd" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Racelabapps" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Kapps" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SDR-RADIO.com (V3)" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "f4exb\SDRangel" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SDRplay" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "UniTrunker" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Aseprite" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Piskel" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PyxelEdit" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Pixelorama" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ABBYY" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "NAPS2" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "LaserSoft Imaging" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ScanSoft\OmniPage18" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Rainmeter" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Lively Wallpaper" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "DisplayFusion" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Stardock\Fences" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Autodesk\Revit" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Graphisoft" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Nemetschek\Vectorworks" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Trimble\Tekla Structures" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Figma" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Axure" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Balsamiq\Balsamiq Wireframes" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Justinmind" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "CLO" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Browzwear\VStitcher" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Seamly2DTeam" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Seamly2D" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "opencpn" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Rose Point Navigation Systems" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "TimeZero" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Expedition" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Praat" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "SIL\FieldWorks" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "SayMore" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "SIL\Bloom" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Logos" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Verbum" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Accordance" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "The Word" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Toon Boom Animation" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "CELSYSUserData" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Pencil2D" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "FireAlpaca" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Mathematica" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MathWorks" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Scilab" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "octave" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MakeMusic" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Avid\Sibelius" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "tuxguitar" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Steinberg\Dorico 6" }),
  # 自酿与酒窖管理软件数据根精确同拒（第二百七十批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 269C 拒乐谱制版软件数据根，但自酿与酒窖管理
  # 软件数据根 %APPDATA%\BeerSmith3（BeerSmith
  # 配方、设备档案、原料与自动备份）、
  # %APPDATA%\BeerTools Pro（BeerTools Pro
  # Library.rsd 自定义原料、设备、库存、水质档案
  # 与风格）、%APPDATA%\brewtarget（Brewtarget
  # database.sqlite 配方与选项）与
  # %APPDATA%\winelib（WineLib 酒窖、品酒日志与
  # 数据库）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删配方、
  # 档案、原料、库数据与酒窖记录，再无恢复。
  # 精确相等即拒；专用子目录（brewtarget\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "BeerSmith3" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "BeerTools Pro" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "brewtarget" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "winelib" }),
  # 交通仿真与行人疏散软件数据根精确同拒（第二百七十一批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 270C 拒自酿与酒窖管理软件数据根，但交通仿真与
  # 行人疏散软件数据根 %APPDATA%\Aimsun\Aimsun Next
  # （Aimsun Next 表格视图配置与日志）、
  # %APPDATA%\PTV Vision\PTV Vissim 2026（Vissim
  # defaults.inpx 与 defaults.layx 默认值）、
  # %APPDATA%\PTV Vision\PTV Visum 2023（Visum
  # licenses.data 许可缓存与用户数据）与
  # %APPDATA%\Pathfinder（Pathfinder.props 用户偏好）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删仿真设置、默认值、
  # 许可缓存与偏好，再无恢复。
  # 精确相等即拒；专用子目录（Pathfinder\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Aimsun\Aimsun Next" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PTV Vision\PTV Vissim 2026" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PTV Vision\PTV Visum 2023" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Pathfinder" }),
  # 摄影测量与实景三维重建软件数据根精确同拒（第二百七十二批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 271C 拒交通仿真与行人疏散软件数据根，但摄影测量与
  # 实景三维重建软件数据根
  # %LOCALAPPDATA%\Agisoft\Metashape Pro（Metashape
  # Pro 用户脚本与设置）、%LOCALAPPDATA%\pix4d
  # （PIX4Dmapper 用户数据与许可状态）、
  # %APPDATA%\DJI Terra（DJI Terra 重建缓存与日志）与
  # %LOCALAPPDATA%\Autodesk\Autodesk ReCap（ReCap
  # 用户数据、缓存与导入临时文件）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删脚本、设置、许可状态、缓存与日志，再无恢复。
  # 精确相等即拒；专用子目录（DJI Terra\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Agisoft\Metashape Pro" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "pix4d" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DJI Terra" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Autodesk\Autodesk ReCap" },
  # 测绘与大地测量数据处理软件数据根精确同拒（第二百七十三批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 272C 拒摄影测量与实景三维重建软件数据根，但测绘与
  # 大地测量数据处理软件数据根
  # %APPDATA%\Trimble\Trimble Business Center（TBC
  # 配置、项目模板与 User.options）、
  # %APPDATA%\Carlson Software（Carlson Survey 支持与
  # 用户文件）、%APPDATA%\MicroSurvey\MSCAD
  # （MicroSurvey CAD 工作区与系统设置）与
  # %APPDATA%\Blue Marble Geographics\Geographic
  # Calculator x64（单用户工作区、设置与自定义大地
  # 测量数据源）本身三面零覆盖——选作程序/数据/备份
  # 目录，文件散落整树，卸载递归删连带删配置、模板、
  # 符号库、工作区设置与自定义坐标系数据，再无恢复。
  # 精确相等即拒；专用子目录（Carlson Software\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Trimble\Trimble Business Center" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Carlson Software" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MicroSurvey\MSCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Blue Marble Geographics\Geographic Calculator x64" }),
  # 显示器色彩校准与ICC特性文件软件数据根精确同拒（第二百七十四批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 273C 拒测绘与大地测量数据处理软件数据根，但显示器
  # 色彩校准与ICC特性文件软件数据根
  # %APPDATA%\DisplayCAL（配置、storage 与 logs）、
  # %LOCALAPPDATA%\Datacolor（Spyder Common 设置）、
  # %LOCALAPPDATA%\Calibrite\calibrite PROFILER
  # （profiles 与 presets）与 %PROGRAMDATA%\X-Rite\
  # i1Profiler（ColorSpaceRGB 工作流与测量参考）本身
  # 三面零覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删校准设置、ICC 特性文件、预设与
  # 测量工作流，再无恢复。
  # 精确相等即拒；专用子目录（DisplayCAL\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DisplayCAL" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Datacolor" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Calibrite\calibrite PROFILER" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "X-Rite\i1Profiler" }),
  # 文本扩展与片段管理软件数据根精确同拒（第二百七十五批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 274C 拒显示器色彩校准与ICC特性文件软件数据根，但文本
  # 扩展与片段管理软件数据根
  # %APPDATA%\PhraseExpress（phrases.pexdb 片段库与
  # config.xml）、%APPDATA%\espanso（config 与 match
  # YAML）、%APPDATA%\Beeftext（comboList.json 片段库）
  # 与 %PROGRAMDATA%\PhraseExpress（全用户默认
  # config.xml）本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删片段库、触发词与扩展
  # 设置，再无恢复。
  # 精确相等即拒；专用子目录（espanso\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PhraseExpress" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "espanso" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Beeftext" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "PhraseExpress" }),
  # 游戏开发引擎与编辑器软件数据根精确同拒（第二百七十六批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 275C 拒文本扩展与片段管理软件数据根，但游戏开发引擎
  # 与编辑器软件数据根
  # %APPDATA%\Godot（编辑器数据与设置、导出模板与
  # app_userdata）、%APPDATA%\Unity（Asset Store 下载
  # 包）、%APPDATA%\GameMakerStudio2（用户设置与偏好）
  # 与 %PROGRAMDATA%\GameMakerStudio2（系统设置、运行时
  # 与构建工具）本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删编辑器设置、导出模板、
  # 下载资产包、偏好与运行时，再无恢复。
  # 精确相等即拒；专用子目录（Godot\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Godot" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Unity" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GameMakerStudio2" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "GameMakerStudio2" }),
  # LaTeX 排版工具软件数据根精确同拒（第二百七十七批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 276C 拒游戏开发引擎与编辑器软件数据根，但 LaTeX
  # 排版工具软件数据根
  # %APPDATA%\MiKTeX（用户配置与安装树）、
  # %LOCALAPPDATA%\MiKTeX（用户数据树）、
  # %APPDATA%\texstudio（编辑器设置、会话与补全数据）
  # 与 %APPDATA%\TUG\TeXworks（资源目录：补全、配置、
  # 词典与模板）本身三面零覆盖——选作程序/数据/备份目录，
  # 文件散落整树，卸载递归删连带删 TeX 配置、已装宏包、
  # 编辑器设置与模板，再无恢复。
  # 精确相等即拒；专用子目录（MiKTeX\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MiKTeX" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "MiKTeX" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "texstudio" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "TUG\TeXworks" }),
  # 磁盘空间分析工具软件数据根精确同拒（第二百七十八批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 277C 拒 LaTeX 排版工具软件数据根，但磁盘空间
  # 分析工具软件数据根
  # %APPDATA%\WizTree3（WizTree 设置文件）、
  # %APPDATA%\JAM Software\TreeSize（扫描历史）、
  # %APPDATA%\JAM Software\TreeSize Professional
  # （XML 配置文件）与
  # %APPDATA%\JAM Software\TreeSize Free（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删分析器设置、扫描历史与
  # 配置文件，再无恢复。
  # 精确相等即拒；专用子目录（WizTree3\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "WizTree3" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "JAM Software\TreeSize" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "JAM Software\TreeSize Professional" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "JAM Software\TreeSize Free" }),
  # 卡拉OK软件数据根精确同拒（第二百七十九批 C，
  # 同 ISS 两危险根判定、NSI JarvisRejectSharedRootExact）：
  # 278C 拒磁盘空间分析工具软件数据根，但卡拉OK
  # 软件数据根
  # %APPDATA%\Doblon\Siglos Karaoke Professional
  # （设置痕迹）、
  # %LOCALAPPDATA%\Doblon\Siglos Karaoke Professional
  # （siglos.db 歌曲库）、
  # %APPDATA%\Doblon\Siglos Karaoke Player
  # （Visualizations 可视化插件）与
  # %APPDATA%\Doblon\Karaoke Video Creator
  # （Backgrounds 背景）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删歌曲库、设置、插件与背景，再无恢复。
  # 精确相等即拒；专用子目录
  # （Siglos Karaoke Professional\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Doblon\Siglos Karaoke Professional" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Doblon\Siglos Karaoke Professional" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Doblon\Siglos Karaoke Player" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Doblon\Karaoke Video Creator" }),
  # 占星软件数据根精确同拒（第二百八十批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：279C 拒卡拉OK
  # 软件数据根，但占星软件数据根
  # %APPDATA%\Astrolabe\SolarFireX
  # （漫游星盘档案）、
  # %LOCALAPPDATA%\Astrolabe\SolarFireX
  # （本地星盘档案）、
  # %LOCALAPPDATA%\TimePassages
  # （日志与崩溃转储）与
  # %LOCALAPPDATA%\HorosaDesktop
  # （桌面运行时数据）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删星盘档案、设置、日志与运行时数据，
  # 再无恢复。精确相等即拒；专用子目录
  # （SolarFireX\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Astrolabe\SolarFireX" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Astrolabe\SolarFireX" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "TimePassages" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "HorosaDesktop" }),
  # 天文馆星图软件数据根精确同拒（第二百八十一批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：280C 拒占星
  # 软件数据根，但天文馆星图软件数据根
  # %LOCALAPPDATA%\Simulation Curriculum\Starry Night Prefs
  # （Starry Night 7 Sky Data 覆写与偏好）、
  # %LOCALAPPDATA%\Simulation Curriculum\Starry Night 8 Prefs
  # （Starry Night 8 Sky Data 覆写与偏好）、
  # %LOCALAPPDATA%\skychart
  # （Cartes du Ciel 配置与数据库）与
  # %APPDATA%\Knightware\Deep-Sky Planner 9
  # （应用数据与轨道根数）本身三面零覆盖——选作
  # 程序/数据/备份目录，文件散落整树，卸载递归删
  # 连带删 Sky Data、偏好、配置、数据库与
  # 观测数据，再无恢复。精确相等即拒；专用子目录
  # （skychart\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Simulation Curriculum\Starry Night Prefs" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Simulation Curriculum\Starry Night 8 Prefs" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "skychart" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Knightware\Deep-Sky Planner 9" }),
  # 声学测量与房间校正软件数据根精确同拒（第二百八十二批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：281C 拒天文馆
  # 星图软件数据根，但声学测量与房间校正软件
  # 数据根 %USERPROFILE%\REW（REW 诊断日志、
  # 测量临时副本与 rewprefs.txt 偏好）、
  # %USERPROFILE%\Documents\Smaart Suite
  # （Smaart 配置与麦克风校正曲线）、
  # %LOCALAPPDATA%\Sonarworks\SoundID Reference
  # （扬声器/耳机校准档案、麦克风档案与
  # Systemwide 配置）与 %LOCALAPPDATA%\ARC Genesis
  # （ARC Genesis 麦克风校准文件）本身三面
  # 零覆盖——选作程序/数据/备份目录，文件散落
  # 整树，卸载递归删连带删测量日志、配置、
  # 校准档案与校正数据，再无恢复。精确相等即拒；
  # 专用子目录（REW\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE "REW" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Smaart Suite" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Sonarworks\SoundID Reference" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "ARC Genesis" }),
  # Git图形客户端软件数据根精确同拒（第二百八十三批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：282C 拒声学测量
  # 与房间校正软件数据根，但 Git图形客户端软件
  # 数据根 %APPDATA%\.gitkraken（GitKraken Desktop
  # profiles、偏好与集成状态）、
  # %LOCALAPPDATA%\Atlassian\SourceTree
  # （SourceTree 书签、打开标签页、托管账号、
  # 自定义动作与日志）、
  # %APPDATA%\GitHub Desktop（GitHub Desktop
  # 用户数据与日志）与 %APPDATA%\syntevo\SmartGit
  # （SmartGit 各主版本设置目录、许可证与日志）
  # 本身三面零覆盖——选作程序/数据/备份目录，文件
  # 散落整树，卸载递归删连带删 profiles、偏好、
  # 书签、仓库列表、设置与日志，再无恢复。精确
  # 相等即拒；专用子目录（.gitkraken\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA ".gitkraken" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Atlassian\SourceTree" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GitHub Desktop" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "syntevo\SmartGit" },
  # 网络抓包与代理调试软件数据根精确同拒（第二百八十四批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：283C 拒 Git图形
  # 客户端软件数据根，但网络抓包与代理调试软件
  # 数据根 %APPDATA%\Wireshark（Wireshark 个人
  # 配置：profiles、偏好、过滤器与插件）、
  # Documents\Fiddler2（Fiddler Classic Captures
  # 历史、Scripts 与 Inspectors）、
  # %APPDATA%\Charles（Charles charles.config）与
  # %USERPROFILE%\.mitmproxy（mitmproxy
  # config.yaml 与 CA 证书文件）本身三面零覆盖——
  # 选作程序/数据/备份目录，文件散落整树，卸载
  # 递归删连带删 profiles、抓包历史、脚本、配置
  # 与证书，再无恢复。精确相等即拒；专用子目录
  # （Wireshark\JarvisData）与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Wireshark" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Fiddler2" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Charles" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".mitmproxy" },
  # 电路仿真软件数据根精确同拒（第二百八十五批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：284C 拒网络抓包
  # 与代理调试软件数据根，但电路仿真软件数据根
  # %LOCALAPPDATA%\LTspice（LTspice 库、符号与
  # 示例）、%PROGRAMDATA%\National Instruments\
  # Circuit Design Suite（Multisim 主元件数据库）、
  # %PROGRAMDATA%\Labcenter Electronics\Proteus 9
  # Professional（Proteus 库、示例与 MCAD 模型）与
  # %APPDATA%\SIMetrix Technologies\SIMetrix800
  # （SIMetrix 用户器件目录与配置）本身三面零
  # 覆盖——选作程序/数据/备份目录，文件散落整树，
  # 卸载递归删连带删库、符号、元件数据库、模型
  # 与配置，再无恢复。精确相等即拒；专用子目录
  # （LTspice\JarvisData）与普通同名目录照常放行。
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "LTspice" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "National Instruments\Circuit Design Suite" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Labcenter Electronics\Proteus 9 Professional" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SIMetrix Technologies\SIMetrix800" }),
  # 化学结构与分子建模软件数据根精确同拒
  # （第二百八十六批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：285C 拒电路仿真
  # 软件数据根，但化学结构与分子建模软件数据根
  # %LOCALAPPDATA%\OpenChemistry\Avogadro
  # （Avogadro 用户插件与数据）、%USERPROFILE%\
  # chemaxon（MarvinSketch 配置、模板与同源基团
  # 定义）、%PROGRAMDATA%\PerkinElmerInformatics
  # （ChemDraw Items 偏好、模板、昵称与热键）与
  # %LOCALAPPDATA%\UCSF\ChimeraX（ChimeraX
  # 偏好、历史与用户束）本身三面零覆盖——选作
  # 程序/数据/备份目录，卸载递归删连带删插件、
  # 模板、偏好、昵称与束，再无恢复。精确相等即
  # 拒；专用子目录（chemaxon\JarvisData）与普通
  # 同名目录照常放行。
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "OpenChemistry\Avogadro" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE "chemaxon" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "PerkinElmerInformatics" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "UCSF\ChimeraX" }),
  # 显微成像与生物图像分析软件数据根精确同拒
  # （第二百八十七批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：286C 拒化学结构
  # 与分子建模软件数据根，但显微成像与生物图像
  # 分析软件数据根 %USERPROFILE%\.imagej
  # （ImageJ/Fiji IJ_Prefs 偏好）、%APPDATA%\
  # QuPath（QuPath 按版本扩展与用户数据）、
  # %LOCALAPPDATA%\napari（napari 按环境
  # settings.yaml 设置）与 %LOCALAPPDATA%\
  # Micro-Manager（Micro-Manager 用户档案与采集
  # 设置）本身三面零覆盖——选作程序/数据/备份
  # 目录，卸载递归删连带删偏好、扩展、设置与
  # 档案，再无恢复。精确相等即拒；专用子目录
  # （.imagej\JarvisData）与普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".imagej" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "QuPath" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "napari" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Micro-Manager" }),
  # 遥感与地理空间影像处理软件数据根精确同拒
  # （第二百八十八批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：287C 拒显微成像
  # 与生物图像分析软件数据根，但遥感与地理空间
  # 影像处理软件数据根 %APPDATA%\SNAP
  # （ESA SNAP Desktop 配置、偏好与扩展模块）、
  # %USERPROFILE%\.idl（ENVI 偏好、扩展与
  # 自定义代码）、%LOCALAPPDATA%\GlobalMapper
  # （Global Mapper 自定义设置、着色器与在线源）
  # 与 %APPDATA%\ESRI\ArcGISPro（ArcGIS Pro
  # 漫游收藏与设置）本身三面零覆盖——选作程序/
  # 数据/备份目录，卸载递归删连带删配置、偏好、
  # 扩展与设置，再无恢复。精确相等即拒；专用
  # 子目录（SNAP\JarvisData）与普通同名目录
  # 照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SNAP" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".idl" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "GlobalMapper" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ESRI\ArcGISPro" }),
  # 动作捕捉与运动分析软件数据根精确同拒
  # （第二百八十九批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：288C 拒遥感与
  # 地理空间影像处理软件数据根，但动作捕捉与
  # 运动分析软件数据根 %APPDATA%\Kinovea
  # （Kinovea 偏好、插件与镜头标定）、
  # %APPDATA%\Vicon（Vicon Nexus 私有配置）、
  # %APPDATA%\Qualisys（Qualisys QTM 项目预设）
  # 与 %ProgramData%\OptiTrack\Motive
  # （OptiTrack Motive 预设与设备配置）本身三面
  # 零覆盖——选作程序/数据/备份目录，卸载递归
  # 删连带删偏好、配置、预设与设备配置，再无
  # 恢复。精确相等即拒；专用子目录
  # （Kinovea\JarvisData）与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Kinovea" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Vicon" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Qualisys" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "OptiTrack\Motive" }),
  # 医学影像 DICOM 查看与分割软件数据根精确同拒
  # （第二百九十批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：289C 拒动作捕捉
  # 与运动分析软件数据根，但医学影像 DICOM
  # 查看与分割软件数据根 %APPDATA%\RadiAnt
  # （RadiAnt DICOM 查看器设置与 PACS 节点）、
  # %APPDATA%\MicroDicom（MicroDicom 设置与
  # 影像缓存索引）、%APPDATA%\ITK-SNAP
  # （ITK-SNAP 分割预设与工作区）与
  # %APPDATA%\NA-MIC（3D Slicer 扩展与模块
  # 配置）本身三面零覆盖——选作程序/数据/备份
  # 目录，卸载递归删连带删设置、节点、索引、
  # 预设与配置，再无恢复。精确相等即拒；专用
  # 子目录（RadiAnt\JarvisData）与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "RadiAnt" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MicroDicom" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ITK-SNAP" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "NA-MIC" }),
  # 水文与水动力模拟软件数据根精确同拒
  # （第二百九十一批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：290C 拒医学影像
  # DICOM 查看与分割软件数据根，但水文与水动力
  # 模拟软件数据根 %APPDATA%\EPASWMM（EPA SWMM
  # 个人设置）、%APPDATA%\DHI\MIKE+（MIKE+ 用户
  # 偏好与背景地图缓存）、%LOCALAPPDATA%\HEC
  # （HEC-RAS Mapper 地图设置与网络地图定义）与
  # %APPDATA%\Deltares（Deltares CoDeS/Delft3D
  # 模型工作目录与设置）本身三面零覆盖——选作
  # 程序/数据/备份目录，卸载递归删连带删设置、
  # 偏好、缓存与模型工作目录，再无恢复。精确
  # 相等即拒；专用子目录（EPASWMM\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "EPASWMM" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DHI\MIKE+" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "HEC" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Deltares" }),
  # 工业自动化 PLC 编程软件数据根精确同拒
  # （第二百九十二批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：291C 拒水文与
  # 水动力模拟软件数据根，但工业自动化 PLC 编程
  # 软件数据根 %APPDATA%\CODESYS（CODESYS IDE
  # 设置、配置档案与编辑器布局）、
  # %APPDATA%\Siemens\Automation（TIA Portal
  # 用户设置与用户 Add-In）、
  # %LOCALAPPDATA%\Rockwell Automation（Studio
  # 5000 模板、启动器与激活数据）与
  # %APPDATA%\Beckhoff（TwinCAT 库仓库与
  # EtherCAT 缓存）本身三面零覆盖——选作程序/
  # 数据/备份目录，卸载递归删连带删设置、档案、
  # 库与激活数据，再无恢复。精确相等即拒；专用
  # 子目录（CODESYS\JarvisData）与普通同名目录
  # 照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "CODESYS" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Siemens\Automation" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Rockwell Automation" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Beckhoff" }),
  # CAE 工程仿真软件数据根精确同拒
  # （第二百九十三批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：292C 拒工业自动化
  # PLC 编程软件数据根，但 CAE 工程仿真软件数据根
  # %APPDATA%\Ansys（Ansys 各版用户设置与 HPC
  # 许可偏好，官方 Licensing Guide A 级）、
  # %USERPROFILE%\.comsol（COMSOL 各版偏好目录与
  # Model Manager 服务器设置/日志，官方文档 A 级）、
  # %LOCALAPPDATA%\CD-adapco（Simcenter STAR-CCM+
  # 各版用户设置与已存服务器配置，Siemens 官方社区
  # 支持文 B 级）与 %LOCALAPPDATA%\MSC\MSC_Apex
  # （MSC Apex 配置，用户设置/调色板/日志指向，
  # Cadence 厂商社区 B 级）本身三面零覆盖——选作
  # 程序/数据/备份目录，卸载递归删连带删设置、
  # 偏好与配置，再无恢复。精确相等即拒；专用
  # 子目录（Ansys\JarvisData）与普通同名目录
  # 照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Ansys" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".comsol" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "CD-adapco" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "MSC\MSC_Apex" }),
  # 结构工程分析设计软件数据根精确同拒
  # （第二百九十四批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：293C 拒 CAE 工程
  # 仿真软件数据根，但结构工程分析设计软件数据根
  # %LOCALAPPDATA%\Computers and Structures
  # （ETABS/SAP2000 各版用户设置子目录，CSI 官方
  # ReadMe A 级）、%LOCALAPPDATA%\Bentley\Engineering
  # （STAAD.Pro 各版 Default 界面定制/最近文件/
  # 截面映射，Bentley 官方 KB A 级）、
  # %LOCALAPPDATA%\Dlubal（RFEM 6/RSTAB 9 工作
  # 目录与 configs，Dlubal 官方 KB A 级）与
  # %LOCALAPPDATA%\SCIA（SCIAEngineer 各版
  # User.config 热键/布局，SCIA 官方 FAQ A 级）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删设置、定制与配置，再无
  # 恢复。精确相等即拒；专用子目录
  # （Dlubal\JarvisData）与普通同名目录照常放行。
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Computers and Structures" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Bentley\Engineering" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Dlubal" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "SCIA" }),
  # 机械CAD设计软件数据根精确同拒
  # （第二百九十五批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：294C 拒结构工程
  # 分析设计软件数据根，但机械CAD设计软件数据根
  # %APPDATA%\SOLIDWORKS（SOLIDWORKS 各版子目录
  # 日志与应用数据，SOLIDWORKS 官方站 A 级）、
  # %APPDATA%\PTC（Creo Parametric
  # ProENGINEER\Wildfire\.wf\.Settings 界面定制
  # 与 mapkeys，PTC 官方 Help A 级）、
  # %APPDATA%\DassaultSystemes（CATIA/
  # 3DEXPERIENCE CATSettings 用户偏好与定制，
  # Dassault 官方社区 A 级）与
  # %APPDATA%\Bricsys（BricsCAD 各版
  # RoamableRootFolder 定制/绘图样式/支持文件，
  # Bricsys 官方 Help A 级）本身三面零覆盖——
  # 选作程序/数据/备份目录，卸载递归删连带删
  # 设置、定制与支持文件，再无恢复。精确相等
  # 即拒；专用子目录（PTC\JarvisData）与普通
  # 同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SOLIDWORKS" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PTC" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DassaultSystemes" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Bricsys" }),
  # 3D动画与影视制作软件数据根精确同拒
  # （第二百九十六批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：295C 拒机械CAD
  # 设计软件数据根，但3D动画与影视制作软件数据根
  # %APPDATA%\Maxon（Cinema 4D 各版偏好/布局/
  # 快捷键/插件/userrepository 用户资产库，Maxon
  # 官方 support KB A 级）、
  # %LOCALAPPDATA%\Autodesk\3dsMax（3ds Max
  # 各年/语言版用户数据与启动脚本，Autodesk
  # 官方 Help A 级）、%LOCALAPPDATA%\Reallusion
  # （iClone/Character Creator 日志与
  # RLDownloads 下载件，Reallusion 官方论坛
  # A 级）与 %APPDATA%\Luxology（Modo 配置/
  # Configs/Scripts，Foundry 官方 support
  # A 级）本身三面零覆盖——选作程序/数据/备份
  # 目录，卸载递归删连带删设置、定制与用户
  # 资产，再无恢复。精确相等即拒；专用子目录
  # （Maxon\JarvisData）与普通同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Maxon" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Autodesk\3dsMax" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "Reallusion" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Luxology" }),
  # 音频插件与混音软件数据根精确同拒
  # （第二百九十七批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：296C 拒3D动画
  # 与影视制作软件数据根，但音频插件与混音软件
  # 数据根 %APPDATA%\FabFilter（Twin/Timeless/
  # Saturn 等各插件 Component Presets 分段
  # 预设，FabFilter 官方 help A 级）、
  # %APPDATA%\Universal Audio（UAD 偏好与
  # Console Sessions 会话，Universal Audio
  # 官方 help A 级）、%APPDATA%\Waves Audio
  # （Waves 插件 Preferences/Caches，Waves
  # 官方 support A 级）与
  # %APPDATA%\Valhalla DSP, LLC（ValhallaRoom/
  # ValhallaUberMod User Presets 用户预设，
  # Valhalla DSP 官方 support/FAQ A 级）本身
  # 三面零覆盖——选作程序/数据/备份目录，卸载
  # 递归删连带删预设、会话与设置，再无恢复。
  # 精确相等即拒；专用子目录
  # （FabFilter\JarvisData）与普通同名目录
  # 照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "FabFilter" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Universal Audio" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Waves Audio" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Valhalla DSP, LLC" }),
  # 母带效果与虚拟乐器软件数据根精确同拒
  # （第二百九十八批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：297C 拒音频插件
  # 与混音软件数据根，但母带效果与虚拟乐器软件
  # 数据根 %APPDATA%\IK Multimedia（TONEX 等各
  # 产品 Settings 设置与日志，IK Multimedia
  # 官方 forum/support A 级）、
  # %APPDATA%\iZotope（Ozone Matching EQ 快照等
  # 各产品数据，iZotope 官方 support A 级）、
  # %APPDATA%\Softube（Console 1 User Presets
  # 用户预设，Softube 官方 user manual A 级）与
  # %APPDATA%\MeldaProduction（各插件 .presets
  # 预设与设置/配置，MeldaProduction 官方
  # documentation A 级）本身三面零覆盖——选作
  # 程序/数据/备份目录，卸载递归删连带删预设与
  # 设置，再无恢复。精确相等即拒；专用子目录
  # （IK Multimedia\JarvisData）与普通同名目录
  # 照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "IK Multimedia" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "iZotope" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Softube" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MeldaProduction" }),
  # DAW与虚拟乐器软件数据根精确同拒
  # （第二百九十九批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：298C 拒母带效果
  # 与虚拟乐器软件数据根，但 DAW 与虚拟乐器软件
  # 数据根 %APPDATA%\Cakewalk（SONAR 各版用户
  # 数据文件夹，Cakewalk 官方 knowledge base
  # A 级）、%APPDATA%\Celemony Software GmbH
  # （Melodyne preferences 偏好文件，Celemony
  # 官方 helpcenter A 级）、%APPDATA%\Spitfire
  # Audio（Settings 设置与 spitfire.properties，
  # Spitfire Audio 官方 support/手册 A 级）与
  # %ProgramData%\Kilohearts（插件工厂内容与
  # 预设等必需文件，Kilohearts 官方 docs A 级）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删用户数据、偏好、设置与
  # 内容，再无恢复。精确相等即拒；专用子目录
  # （Cakewalk\JarvisData）与普通同名目录
  # 照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Cakewalk" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Celemony Software GmbH" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Spitfire Audio" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Kilohearts" }),
  # 虚拟乐器与插件预设软件数据根精确同拒
  # （第三百批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：299C 拒 DAW
  # 与虚拟乐器软件数据根，但虚拟乐器与插件
  # 预设软件数据根 %ProgramData%\Arturia
  # （Presets 工厂/用户预设与 db.db3 预设
  # 索引，Arturia 官方 support FAQ A 级）、
  # %ProgramData%\Spectrasonics（STEAM/SAGE
  # 音色库默认位置，Spectrasonics 官方
  # knowledgebase A 级）、%ProgramData%\Slate
  # Digital（各插件 Presets 预设文件，Slate
  # Digital 官方 support A 级）与
  # %APPDATA%\Toontrack（EZdrummer/Superior3
  # 的 MidiDB MIDI 数据库，Toontrack 官方
  # forum 技术顾问 A 级）本身三面零覆盖——
  # 选作程序/数据/备份目录，卸载递归删连带
  # 删预设、音色库与 MIDI 数据库，再无恢复。
  # 精确相等即拒；专用子目录
  # （Arturia\JarvisData）与普通同名目录
  # 照常放行。
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Arturia" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Spectrasonics" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Slate Digital" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Toontrack" }),
  # 吉他与插件预设软件数据根精确同拒
  # （第三百零一批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：300C 拒虚拟
  # 乐器与插件预设软件数据根，但吉他与插件
  # 预设软件数据根 %ProgramData%\Neural DSP
  # （各插件 Preset Files 预设文件，Neural
  # DSP 官方 user manual A 级）、
  # %APPDATA%\Overloud（TH-U 应用数据与
  # 预设库，Cakewalk 官方 help A 级）、
  # %ProgramData%\UnfilteredAudio（Battalion
  # 工厂预设与 Sample Library 采样库，
  # Unfiltered Audio 官方 FAQ A 级）与
  # %APPDATA%\Two notes Audio Engineering
  # （Torpedo 虚拟箱体 Cabinets，Two notes
  # 官方 wiki manual A 级）本身三面零覆盖——
  # 选作程序/数据/备份目录，卸载递归删连带
  # 删预设、采样库与虚拟箱体，再无恢复。
  # 精确相等即拒；专用子目录
  # （Neural DSP\JarvisData）与普通同名目录
  # 照常放行。
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "Neural DSP" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Overloud" }),
    $(if ($env:ProgramData) { Join-Path $env:ProgramData "UnfilteredAudio" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Two notes Audio Engineering" }),
  # 音频插件预设软件数据根精确同拒
  # （第三百零二批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：301C 拒吉他
  # 与插件预设软件数据根，但音频插件预设
  # 软件数据根 %APPDATA%\PositiveGrid（BIAS
  # Amp2 设置文件，Positive Grid 官方 help
  # A 级）、%APPDATA%\Wavesfactory（Equalizer
  # 预设与手册，Wavesfactory 官方 user manual
  # A 级）、%APPDATA%\UnitedPlugins（插件
  # 预设，UnitedPlugins 官方 documentation
  # A 级）与 %APPDATA%\Audiaire（Zenith 预设，
  # Audiaire 官方 user manual A 级）本身三面
  # 零覆盖——选作程序/数据/备份目录，卸载
  # 递归删连带删设置与预设，再无恢复。
  # 精确相等即拒；专用子目录
  # （PositiveGrid\JarvisData）与普通同名目录
  # 照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PositiveGrid" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Wavesfactory" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "UnitedPlugins" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Audiaire" }),
  # 模块与插件预设软件数据根精确同拒
  # （第三百零三批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：301C/302C 拒
  # 吉他与音频插件预设软件数据根，但模块与
  # 插件预设软件数据根 %APPDATA%\Kuassa
  # （Amplifikation 设置文件，Kuassa 用户手册
  # A 级）、%APPDATA%\Voltage（Voltage Modular
  # 模块预设，Cherry Audio 官方 docs A 级）、
  # %APPDATA%\Cableguys（ShaperBox 预设，
  # 预设包指南 B 级）与 %APPDATA%\Sound
  # Particles（Space Controller 用户预设，
  # 用户手册 B 级）本身三面零覆盖——选作
  # 程序/数据/备份目录，卸载递归删连带删
  # 设置与预设，再无恢复。精确相等即拒；
  # 专用子目录（Kuassa\JarvisData）与普通
  # 同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Kuassa" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Voltage" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Cableguys" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Sound Particles" }),
  # 母带插件预设软件数据根精确同拒
  # （第三百零四批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：303C 拒模块与
  # 插件预设软件数据根，但母带插件预设软件
  # 数据根 %APPDATA%\Voxengo（插件设置与预设
  # 文件，Voxengo 官方用户指南 A 级）、
  # %APPDATA%\Klanghelm（DC8C3 用户预设，
  # Klanghelm 官方手册 A 级）、%APPDATA%\Acon
  # Digital（处理器用户预设，Acon Digital 官方
  # 指南 A 级）与 %APPDATA%\Tokyo Dawn Labs
  # （TDR SlickEQ M 配置文件，社区实测记录
  # B 级）本身三面零覆盖——选作程序/数据/
  # 备份目录，卸载递归删连带删设置与预设，
  # 再无恢复。精确相等即拒；专用子目录
  # （Voxengo\JarvisData）与普通同名目录照常
  # 放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Voxengo" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Klanghelm" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Acon Digital" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Tokyo Dawn Labs" }),
  # 音频插件预设与授权软件数据根精确同拒
  # （第三百零五批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：304C 拒母带
  # 插件预设软件数据根，但音频插件预设与授权
  # 软件数据根 %APPDATA%\Plugin Alliance
  # （PA 授权文件夹，Plugin Alliance 官方支持
  # A 级）、%APPDATA%\D16 Group（Sigmund/
  # LuSH-101 预设，D16 官方手册 A 级）、
  # %APPDATA%\Sonarworks（SoundID VoiceAI
  # 预设资产与设置，Sonarworks 官方支持 A 级；
  # LOCALAPPDATA 子目录已拒不覆盖此根）与
  # %APPDATA%\H9 Control（H9 用户预设与预设
  # 列表，Eventide 官方论坛记录 B 级）本身
  # 三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删授权、预设与设置，再无
  # 恢复。精确相等即拒；专用子目录
  # （Plugin Alliance\JarvisData）与普通同名
  # 目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Plugin Alliance" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "D16 Group" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Sonarworks" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "H9 Control" }),
  # 音频插件用户预设软件数据根精确同拒
  # （第三百零六批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：305C 拒音频
  # 插件预设与授权软件数据根，但音频插件用户
  # 预设软件数据根 %PUBLIC%\Documents\
  # Soundtoys（Soundtoys 5 工厂/用户预设，
  # Soundtoys 官方支持 A 级）、Documents\UVI
  # （Falcon User Presets 用户预设，UVI 官方
  # 手册 A 级）、Documents\Blue Cat Audio
  # （各插件 Presets 用户预设与 Skins，Blue
  # Cat Audio 官方手册 A 级）与 Documents\
  # PSPaudioware.com（User Presets 用户预设，
  # PSP 官方手册镜像记录 B 级）本身三面零
  # 覆盖——选作程序/数据/备份目录，卸载递归
  # 删连带删用户预设与皮肤，再无恢复。精确
  # 相等即拒；专用子目录（UVI\JarvisData）
  # 与普通同名目录照常放行。
    $(if ($env:PUBLIC) { Join-Path (Join-Path $env:PUBLIC "Documents") "Soundtoys" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "UVI" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Blue Cat Audio" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "PSPaudioware.com" }),
  # 音频插件预设与偏好软件数据根精确同拒
  # （第三百零七批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：306C 拒音频
  # 插件用户预设软件数据根，但音频插件预设
  # 与偏好软件数据根 %APPDATA%\KORG
  # （wavestate/modwave/multi-poly native
  # 偏好文件，KORG 官方支持 A 级）、
  # %APPDATA%\SynchroArts（Revoice Pro
  # APT/Doubler 用户预设与会话模板，
  # Synchro Arts 官方手册 A 级）、
  # %APPDATA%\NUGEN Audio（Paragon 用户
  # 预设，NUGEN cookbook 记录 B 级）与
  # %APPDATA%\Modartt（Pianoteq 用户预设
  # 与 MIDI 映射，Modartt 官方论坛记录
  # B 级）本身三面零覆盖——选作程序/数据/
  # 备份目录，卸载递归删连带删用户预设、
  # 模板与偏好，再无恢复。精确相等即拒；
  # 专用子目录（KORG\JarvisData）与普通
  # 同名目录照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "KORG" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SynchroArts" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "NUGEN Audio" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Modartt" }),
  # 音频插件厂商预设软件数据根精确同拒
  # （第三百零八批 C，同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：307C 拒音频
  # 插件预设与偏好软件数据根，但音频插件
  # 厂商预设软件数据根 %APPDATA%\Cytomic
  # （The Glue/The Drop 预设与 Settings
  # 设置，卸载残留记录 B 级）、
  # %APPDATA%\LiquidSonics（Seventh Heaven
  # Professional User Presets 用户预设，
  # 评测记录 B 级）、Documents\Sugar Bytes
  # （各插件 Presets 工厂/用户预设，
  # Sugar Bytes 官方手册 A 级）与
  # Documents\Sonnox（Oxford 用户预设
  # Presets，Sonnox 官方支持 A 级）本身
  # 三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删用户预设与设置，再无
  # 恢复。精确相等即拒；专用子目录
  # （Cytomic\JarvisData）与普通同名目录
  # 照常放行。
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Cytomic" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "LiquidSonics" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Sugar Bytes" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Sonnox" }),
  # 模拟器用户数据根精确同拒（第三百零九批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：Documents\iRacing
  # （setups/replays/paints，iRacing 官方支持
  # A 级）、Documents\Assetto Corsa
  # （setups/replays）、Documents\Automobilista 2
  # （setups）与 Saved Games\DCS
  # （config/missions）本身三面零覆盖——选作
  # 程序/数据/备份目录，卸载递归删连带删用户
  # 调校与设置，再无恢复。精确相等即拒；
  # 专用子目录与普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "iRacing" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Assetto Corsa" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Automobilista 2" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Saved Games") "DCS" }),
  # 影音创作用户数据根精确同拒（第三百一十批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Adobe\Premiere Pro（auto-save/
  # previews）、AppData\Roaming\Adobe\After
  # Effects（settings）、AppData\Roaming\
  # Blackmagic Design\DaVinci Resolve
  # （config/database）与 Documents\
  # Image-Line\FL Studio（projects/presets）
  # 本身三面零覆盖——选作程序/数据/备份
  # 目录，卸载递归删连带删用户工程与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents\Adobe") "Premiere Pro" }),
    $(if ($env:APPDATA) { Join-Path (Join-Path $env:APPDATA "Adobe") "After Effects" }),
    $(if ($env:APPDATA) { Join-Path (Join-Path $env:APPDATA "Blackmagic Design") "DaVinci Resolve" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents\Image-Line") "FL Studio" }),
  # 游戏开发书库用户数据根精确同拒（第三百一十一批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Unreal Projects（projects）、
  # %LOCALAPPDATA%\UnrealEngine（derived
  # data/config）、Documents\Calibre Library
  # （books/metadata）与 %APPDATA%\calibre
  # （settings/plugins）本身三面零覆盖——
  # 选作程序/数据/备份目录，卸载递归删连带
  # 删用户工程与书库，再无恢复。精确相等
  # 即拒；专用子目录与普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Unreal Projects" }),
    $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA "UnrealEngine" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Calibre Library" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "calibre" }),
  # Jupyterconda用户数据根精确同拒（第三百一十二批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # %USERPROFILE%\.jupyter（config/kernels）、
  # %APPDATA%\jupyter（runtime/config）、
  # %USERPROFILE%\miniconda3 与
  # %USERPROFILE%\anaconda3（envs/packages）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删配置与整套 Python 环境，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE ".jupyter" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "jupyter" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE "miniconda3" }),
    $(if ($env:USERPROFILE) { Join-Path $env:USERPROFILE "anaconda3" }),
  # NavicatMobaXterm用户数据根精确同拒（第三百一十三批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Navicat（连接配置）、
  # %APPDATA%\PremiumSoft\Navicat（设置）、
  # Documents\MobaXterm（会话/宏）与
  # %APPDATA%\MobaXterm（配置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删数据库/远程会话与凭证，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Navicat" }),
    $(if ($env:APPDATA) { Join-Path (Join-Path $env:APPDATA "PremiumSoft") "Navicat" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "MobaXterm" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MobaXterm" }),
  # ResolumevMix用户数据根精确同拒（第三百一十四批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Resolume Arena（演出工程）、
  # %APPDATA%\Resolume Arena（偏好）、
  # Documents\vMix（预设）与
  # %APPDATA%\vMix（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删现场演出工程/预设与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Resolume Arena" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Resolume Arena" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "vMix" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "vMix" }),
  # TouchDesignerMadMapper用户数据根精确同拒（第三百一十五批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Derivative（工程）、
  # %APPDATA%\Derivative（偏好）、
  # Documents\MadMapper（演出）与
  # %APPDATA%\MadMapper（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删现场演出工程与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Derivative" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Derivative" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "MadMapper" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "MadMapper" }),
  # BitwigReason用户数据根精确同拒（第三百一十六批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Bitwig Studio（工程）、
  # %APPDATA%\Bitwig Studio（设置）、
  # Documents\Reason（歌曲）与
  # %APPDATA%\Reason（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删音乐工程与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Bitwig Studio" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Bitwig Studio" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Reason" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Reason" }),
  # KiCadEAGLE用户数据根精确同拒（第三百一十七批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\KiCad（工程）、
  # %APPDATA%\kicad（设置）、
  # Documents\EAGLE（工程）与
  # %APPDATA%\Eagle（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删电路板工程与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "KiCad" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "kicad" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "EAGLE" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Eagle" }),
  # AltiumDipTrace用户数据根精确同拒（第三百一十八批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Altium（工程）、
  # %APPDATA%\Altium（设置）、
  # Documents\DipTrace（工程）与
  # %APPDATA%\DipTrace（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删电路板工程与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Altium" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Altium" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "DipTrace" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DipTrace" }),
  # OrCADEasyEDA用户数据根精确同拒（第三百一十九批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\OrCAD（工程）、
  # %APPDATA%\OrCAD（设置）、
  # Documents\EasyEDA（工程）与
  # %APPDATA%\EasyEDA（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删电路板工程与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "OrCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "OrCAD" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "EasyEDA" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "EasyEDA" }),
  # PADSZuken用户数据根精确同拒（第三百二十批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\PADS（工程）、
  # %APPDATA%\PADS（设置）、
  # Documents\Zuken（工程）与
  # %APPDATA%\Zuken（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删电路板工程与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "PADS" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PADS" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Zuken" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Zuken" }),
  # XpeditionDesignSpark用户数据根精确同拒（第三百二十一批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Xpedition（工程）、
  # %APPDATA%\Xpedition（设置）、
  # Documents\DesignSpark（工程）与
  # %APPDATA%\DesignSpark（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删电路板工程与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Xpedition" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Xpedition" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "DesignSpark" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DesignSpark" }),
  # AllegroPulsonix用户数据根精确同拒（第三百二十二批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Allegro（工程）、
  # %APPDATA%\Allegro（设置）、
  # Documents\Pulsonix（工程）与
  # %APPDATA%\Pulsonix（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删电路板工程与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Allegro" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Allegro" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Pulsonix" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Pulsonix" }),
  # CircuitMakerEPLAN用户数据根精确同拒（第三百二十三批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\CircuitMaker（工程）、
  # %APPDATA%\CircuitMaker（设置）、
  # Documents\EPLAN（工程）与
  # %APPDATA%\EPLAN（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删电路板/电气工程与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "CircuitMaker" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "CircuitMaker" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "EPLAN" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "EPLAN" }),
  # LibreCADQCAD用户数据根精确同拒（第三百二十四批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\LibreCAD（图纸）、
  # %APPDATA%\LibreCAD（设置）、
  # Documents\QCAD（图纸）与
  # %APPDATA%\QCAD（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 图纸与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "LibreCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "LibreCAD" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "QCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "QCAD" }),
  # DraftSightZWCAD用户数据根精确同拒（第三百二十五批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\DraftSight（图纸）、
  # %APPDATA%\DraftSight（设置）、
  # Documents\ZWCAD（图纸）与
  # %APPDATA%\ZWCAD（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 图纸与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "DraftSight" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DraftSight" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "ZWCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ZWCAD" }),
  # nanoCADSolidWorks用户数据根精确同拒（第三百二十六批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\nanoCAD（图纸）、
  # %APPDATA%\nanoCAD（设置）、
  # Documents\SolidWorks（图纸）与
  # %APPDATA%\SolidWorks（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 图纸与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "nanoCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "nanoCAD" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "SolidWorks" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SolidWorks" }),
  # GstarCADCAXA用户数据根精确同拒（第三百二十七批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\GstarCAD（图纸）、
  # %APPDATA%\GstarCAD（设置）、
  # Documents\CAXA（图纸）与
  # %APPDATA%\CAXA（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 图纸与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "GstarCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GstarCAD" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "CAXA" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "CAXA" }),
  # AutoCADArchiCAD用户数据根精确同拒（第三百二十八批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\AutoCAD（图纸）、
  # %APPDATA%\AutoCAD（设置）、
  # Documents\ArchiCAD（图纸）与
  # %APPDATA%\ArchiCAD（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 图纸与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "AutoCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "AutoCAD" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "ArchiCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ArchiCAD" }),
  # RhinoFusion360用户数据根精确同拒（第三百二十九批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Rhino（模型）、
  # %APPDATA%\Rhino（设置）、
  # Documents\Fusion360（模型）与
  # %APPDATA%\Fusion360（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 模型与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Rhino" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Rhino" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Fusion360" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Fusion360" }),
  # SolidEdgeInventor用户数据根精确同拒（第三百三十批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\SolidEdge（模型）、
  # %APPDATA%\SolidEdge（设置）、
  # Documents\Inventor（模型）与
  # %APPDATA%\Inventor（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 模型与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "SolidEdge" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SolidEdge" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Inventor" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Inventor" }),
  # CATIACreo用户数据根精确同拒（第三百三十一批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\CATIA（模型）、
  # %APPDATA%\CATIA（设置）、
  # Documents\Creo（模型）与
  # %APPDATA%\Creo（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 模型与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "CATIA" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "CATIA" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Creo" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Creo" }),
  # NXZW3D用户数据根精确同拒（第三百三十二批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\NX（模型）、
  # %APPDATA%\NX（设置）、
  # Documents\ZW3D（模型）与
  # %APPDATA%\ZW3D（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 模型与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "NX" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "NX" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "ZW3D" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ZW3D" }),
  # TurboCADIronCAD用户数据根精确同拒（第三百三十三批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\TurboCAD（图纸）、
  # %APPDATA%\TurboCAD（设置）、
  # Documents\IronCAD（模型）与
  # %APPDATA%\IronCAD（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 图纸、模型与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "TurboCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "TurboCAD" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "IronCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "IronCAD" }),
  # AlibreKeyCreator用户数据根精确同拒（第三百三十四批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Alibre（模型）、
  # %APPDATA%\Alibre（设置）、
  # Documents\KeyCreator（模型）与
  # %APPDATA%\KeyCreator（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAD 模型、图纸与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Alibre" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Alibre" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "KeyCreator" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "KeyCreator" }),
  # MastercamGibbsCAM用户数据根精确同拒（第三百三十五批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Mastercam（模型）、
  # %APPDATA%\Mastercam（设置）、
  # Documents\GibbsCAM（模型）与
  # %APPDATA%\GibbsCAM（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Mastercam" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Mastercam" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "GibbsCAM" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "GibbsCAM" }),
  # PowerMillFeatureCAM用户数据根精确同拒（第三百三十六批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\PowerMill（模型）、
  # %APPDATA%\PowerMill（设置）、
  # Documents\FeatureCAM（模型）与
  # %APPDATA%\FeatureCAM（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "PowerMill" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "PowerMill" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "FeatureCAM" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "FeatureCAM" }),
  # ESPRITEdgecam用户数据根精确同拒（第三百三十七批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\ESPRIT（模型）、
  # %APPDATA%\ESPRIT（设置）、
  # Documents\Edgecam（模型）与
  # %APPDATA%\Edgecam（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "ESPRIT" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ESPRIT" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Edgecam" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Edgecam" }),
  # SolidCAMCAMWorks用户数据根精确同拒（第三百三十八批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\SolidCAM（模型）、
  # %APPDATA%\SolidCAM（设置）、
  # Documents\CAMWorks（模型）与
  # %APPDATA%\CAMWorks（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "SolidCAM" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SolidCAM" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "CAMWorks" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "CAMWorks" }),
  # hyperMILLWorkNC用户数据根精确同拒（第三百三十九批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\hyperMILL（模型）、
  # %APPDATA%\hyperMILL（设置）、
  # Documents\WorkNC（模型）与
  # %APPDATA%\WorkNC（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "hyperMILL" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "hyperMILL" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "WorkNC" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "WorkNC" }),
  # TebisCimatron用户数据根精确同拒（第三百四十批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Tebis（模型）、
  # %APPDATA%\Tebis（设置）、
  # Documents\Cimatron（模型）与
  # %APPDATA%\Cimatron（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Tebis" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Tebis" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Cimatron" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Cimatron" }),
  # VISIAlphacam用户数据根精确同拒（第三百四十一批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\VISI（模型）、
  # %APPDATA%\VISI（设置）、
  # Documents\Alphacam（模型）与
  # %APPDATA%\Alphacam（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "VISI" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "VISI" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Alphacam" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Alphacam" },
  # TopSolidSURFCAM用户数据根精确同拒（第三百四十二批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\TopSolid（模型）、
  # %APPDATA%\TopSolid（设置）、
  # Documents\SURFCAM（模型）与
  # %APPDATA%\SURFCAM（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "TopSolid" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "TopSolid" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "SURFCAM" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SURFCAM" }),
  # SprutCAMDeskProto用户数据根精确同拒（第三百四十三批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\SprutCAM（模型）、
  # %APPDATA%\SprutCAM（设置）、
  # Documents\DeskProto（模型）与
  # %APPDATA%\DeskProto（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "SprutCAM" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SprutCAM" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "DeskProto" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "DeskProto" }),
  # BobCADArtCAM用户数据根精确同拒（第三百四十四批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\BobCAD（模型）、
  # %APPDATA%\BobCAD（设置）、
  # Documents\ArtCAM（模型）与
  # %APPDATA%\ArtCAM（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "BobCAD" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "BobCAD" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "ArtCAM" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "ArtCAM" }),
  # CarvecoSheetCAM用户数据根精确同拒（第三百四十五批 C，
  # 同 ISS 两危险根判定、NSI
  # JarvisRejectSharedRootExact）：
  # Documents\Carveco（模型）、
  # %APPDATA%\Carveco（设置）、
  # Documents\SheetCAM（模型）与
  # %APPDATA%\SheetCAM（设置）
  # 本身三面零覆盖——选作程序/数据/备份目录，
  # 卸载递归删连带删 CAM 模型、刀路与设置，
  # 再无恢复。精确相等即拒；专用子目录与
  # 普通同名目录照常放行。
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "Carveco" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "Carveco" }),
    $(if ($env:USERPROFILE) { Join-Path (Join-Path $env:USERPROFILE "Documents") "SheetCAM" }),
    $(if ($env:APPDATA) { Join-Path $env:APPDATA "SheetCAM" })
  )
  foreach ($root in $exactRoots) {
    if ($root -and $full -ieq ([System.IO.Path]::GetFullPath($root).TrimEnd("\"))) { throw $reject }
  }
  # 盘根系统托管根精确同拒（第一百四十八批 C，同 ISS 两危险根
  # 判定、NSI JarvisRejectSharedRootExact）：147C 拒本地 shell
  # 缓存根、138C 至 146C 拒共享/别名/内容/容器/同步/shell 根，
  # 但盘根系统托管根三面零覆盖——任意盘直子的 $Recycle.Bin/
  # System Volume Information/Config.Msi/MSOCache 与系统盘
  # 直子的 PerfLogs/Recovery/Boot/EFI 本身可选作程序/数据/
  # 备份目录：账号库与 Key 落进回收站/还原点/MSI 缓存/恢复
  # 与引导树，清空回收站、磁盘清理与系统还原例行处置，卸载
  # 递归删连带整棵托管树。精确相等即拒；专用子目录
  # （$Recycle.Bin\JarvisData 等）与非系统盘同名普通目录
  # （D:\Recovery、D:\Boot）照常放行。
  # 系统盘升级暂存根精确同拒（第一百四十九批 C，同 ISS 两危险
  # 根判定、NSI JarvisRejectSharedRootExact）：148C 拒盘根系统
  # 托管根，但系统盘直子的 Windows.old/$WINDOWS.~BT/
  # $WINDOWS.~WS/$WinREAgent/$GetCurrent/$SysReset/ESD/
  # Windows10Upgrade 升级暂存与旧系统回滚根三面零覆盖——选作
  # 程序/数据/备份目录，账号库与 Key 落进磁盘清理/存储感知/
  # 升级完成例行整树删除的树（Windows.old 约十日后自动清），
  # 卸载递归删连带回滚与暂存整树。只认系统盘根直子精确相等
  # （$-名用单引号防插值）；专用子目录（Windows.old\JarvisData
  # 等）与非系统盘同名普通目录（D:\Windows.old、D:\ESD）放行。
  if ($full -match '^[A-Za-z]:\\(\$Recycle\.Bin|System Volume Information|Config\.Msi|MSOCache)$') { throw $reject }
  if ($env:SystemRoot) {
    $sysDriveRoot = [System.IO.Path]::GetPathRoot($env:SystemRoot)
    foreach ($managed in @("PerfLogs", "Recovery", "Boot", "EFI",
        "Windows.old", '$WINDOWS.~BT', '$WINDOWS.~WS', '$WinREAgent',
        '$GetCurrent', '$SysReset', "ESD", "Windows10Upgrade")) {
      if ($full -ieq ($sysDriveRoot + $managed)) { throw $reject }
    }
  }
}

function Assert-FreeSpaceMB([string]$Path, [int]$NeededMB) {
  # 与 ISS NEEDED_MB=400 / NEEDED_DATA_MB=100 同口径；盘不可读时不误拦
  # （ISS DriveFreeMB 返回 -1 同样跳过），真写失败仍有后续显性报错。
  $freeMB = -1
  try {
    $root = [System.IO.Path]::GetPathRoot([System.IO.Path]::GetFullPath($Path))
    $drive = [System.IO.DriveInfo]::new($root)
    if ($drive.IsReady) { $freeMB = [math]::Floor($drive.AvailableFreeSpace / 1MB) }
  } catch { $freeMB = -1 }
  if ($freeMB -ge 0 -and $freeMB -lt $NeededMB) {
    throw "磁盘空间不足：$Path 所在盘只剩 $freeMB MB，安装至少需要 $NeededMB MB。未改动任何文件；请清理空间或改选其他目录后重试。"
  }
}

function Assert-DirWritablePreflight([string]$Path) {
  # 只在最近的已存在祖先目录里探写（不预先创建目标目录，拒绝时零改动）。
  $probeDir = [System.IO.Path]::GetFullPath($Path).TrimEnd("\")
  while ($probeDir -and -not (Test-Path -LiteralPath $probeDir -PathType Container)) {
    $parent = Split-Path -LiteralPath $probeDir -Parent
    if (-not $parent -or $parent -eq $probeDir) { $probeDir = ""; break }
    $probeDir = $parent.TrimEnd("\")
  }
  if (-not $probeDir) {
    throw "目录不可写：$Path（所在盘或父目录不存在）。未改动任何文件；请改选可写目录（默认 D:\Jarvis / D:\JarvisData）。"
  }
  $probe = Join-Path $probeDir (".jarvis-write-test-" + [Guid]::NewGuid().ToString("N"))
  try {
    New-Item -ItemType File -Path (ConvertTo-EscapedPath $probe) -Force | Out-Null
    Remove-Item -LiteralPath $probe -Force
  } catch {
    throw "目录不可写：$Path（$($_.Exception.Message)）。未改动任何文件；请改选你有写权限的目录，或右键以管理员身份运行后重试。"
  }
}

function Test-UsableNonSystemDrive {
  $systemRoot = [System.IO.Path]::GetPathRoot($env:SystemRoot)
  foreach ($drive in [System.IO.DriveInfo]::GetDrives()) {
    if ($drive.DriveType -ne [System.IO.DriveType]::Fixed) { continue }
    if (-not $drive.IsReady) { continue }
    if ($drive.RootDirectory.FullName -ieq $systemRoot) { continue }
    $probe = Join-Path $drive.RootDirectory.FullName (".jarvis-write-test-" + [Guid]::NewGuid().ToString("N"))
    try {
      New-Item -ItemType File -Path (ConvertTo-EscapedPath $probe) -Force | Out-Null
      Remove-Item -LiteralPath $probe -Force
      return $true
    } catch { continue }
  }
  return $false
}

function Get-UpgradeBackupRoot([string]$DataDirPath) {
  # 显式/盖章备份根先行（第五十一批 C，同 ISS 优先级）：两者都须是
  # 绝对盘符路径且不是盘根，写盘前预检阶段判定，拒绝时零改动。
  # 显式值同 ISS /BACKUPS= 可落系统盘；盖章值同 ISS 宏，落系统盘
  # 且本机有可用非系统盘时拒绝（NSI 收尾已解压时只警告不半装，
  # 预检面仍拒绝）。
  foreach ($candidate in @($script:BackupRootOverride, $script:StampedBackupRoot)) {
    if (-not $candidate -or $candidate -like "__*__") { continue }
    if ($candidate -notmatch '^[A-Za-z]:\\' -or $candidate.TrimEnd("\").Length -le 3) {
      throw "备份目录不可用：$candidate（必须是绝对路径且不能是盘根，例如 D:\JarvisBackups）。未改动任何文件。"
    }
    $isOverride = ($candidate -eq $script:BackupRootOverride)
    if (-not $isOverride) {
      $candidateRoot = [System.IO.Path]::GetPathRoot([System.IO.Path]::GetFullPath($candidate))
      $systemRoot = [System.IO.Path]::GetPathRoot($env:SystemRoot)
      if (($candidateRoot -ieq $systemRoot) -and (Test-UsableNonSystemDrive)) {
        if ($PreflightOnly -or -not $SkipCopy) {
          throw "备份目录默认会落在系统盘，安装已停止（未改动任何文件）：构建盖章的备份根是 $candidate。本产品要求备份不占系统盘；请用 -BackupRoot 指定非系统盘目录（例如 D:\JarvisBackups）后重试。"
        }
        Write-Host "警告：构建盖章的备份根在系统盘（$candidate）且本机有可用非系统盘，本次照用；建议用 -BackupRoot 改到非系统盘后重跑安装。" -ForegroundColor Yellow
      }
    }
    return $candidate.TrimEnd("\")
  }
  # 与 ISS GetBackupRoot/PrepareToInstall 同口径：数据盘 \JarvisBackups；
  # 数据在系统盘且有可用非系统盘时拒绝（备份不占系统盘）；整机无可用
  # 非系统盘时与数据一起放 %LOCALAPPDATA%\Jarvis\backups。
  $dataRoot = [System.IO.Path]::GetPathRoot([System.IO.Path]::GetFullPath($DataDirPath))
  if (-not $dataRoot) { throw "备份目录无法确定：数据目录 $DataDirPath 没有可用盘符。未改动任何文件。" }
  $systemRoot = [System.IO.Path]::GetPathRoot($env:SystemRoot)
  if ($dataRoot -ine $systemRoot) { return (Join-Path $dataRoot "JarvisBackups") }
  if (Test-UsableNonSystemDrive) {
    if ($SkipCopy) {
      # NSIS 面文件已解压，此时拒绝只会半装；显性警告并回退
      # %LOCALAPPDATA%\Jarvis\backups，用户可改数据目录后重跑补正。
      Write-Host "警告：数据目录在系统盘且本机有可用非系统盘，备份目录本次回退到 %LOCALAPPDATA%\Jarvis\backups；建议把数据目录改到非系统盘（例如 D:\JarvisData）后重跑安装。" -ForegroundColor Yellow
      return (Join-Path $env:LOCALAPPDATA "Jarvis\backups")
    }
    throw "备份目录默认会落在系统盘，安装已停止（未改动任何文件）：数据目录在 $DataDirPath。本产品要求备份不占系统盘；请把数据目录改到非系统盘（例如 D:\JarvisData，用 -DataDir 指定）后重试。"
  }
  return (Join-Path $env:LOCALAPPDATA "Jarvis\backups")
}

# 互斥创建全失败 fail-closed（第一百二十批 C，同 ISS AcquireSetupMutex 创建失败中止与 NSI 零句柄 Abort）：Global/Local 皆拿不到即 throw 中止零改动，绝不无并发保护继续装/卸竞态清根删树。
function Enter-SetupMutex {
  # 与 ISS SETUP_MUTEX_GLOBAL/LOCAL 同名互斥（第二十六批 C）：并发双装
  # 只有第一个能继续，第二个零改动拒绝，避免两份安装竞态清根/写登记。
  foreach ($name in @(
    "Global\JarvisSetup-{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}",
    "Local\JarvisSetup-{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}"
  )) {
    try {
      $created = $false
      $mutex = [System.Threading.Mutex]::new($false, $name, [ref]$created)
      if (-not $created) {
        $mutex.Dispose()
        throw "另一个安装/升级正在进行，请稍候。未改动任何文件。"
      }
      return $mutex
    } catch [System.UnauthorizedAccessException] { continue }
  }
  throw "无法取得安装互斥对象，安装已停止。未改动任何文件；请稍候重试。"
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
    @("HKCU:\Software\LIUHAO GLOBAL\Jarvis", "InstallDir"),
    # NSIS 面 HKLM Uninstall\Jarvis 登记同查（第四十三批 C）：
    # LIUHAO 登记已失而卸载键仍指向另一份现存副本时，第二份
    # 安装会覆盖其卸载入口致孤儿。
    @("HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis", "InstallLocation")
  )
  foreach ($source in $sources) {
    $value = (Get-ItemProperty -Path $source[0] -Name $source[1] -ErrorAction SilentlyContinue).($source[1])
    if ($value) { $dirs += [string]$value }
  }
  # 旧 32 位视图登记同查（第七十七批 C）：旧 NSI 装的 HKLM 登记
  # 只在 WOW6432Node，本进程已重拉 64 位、HKLM: 读原生视图查不
  # 到那份现存副本，第二份守卫会放行装出第二份。显式 Registry32
  # 视图读 LIUHAO InstallDir 与 Uninstall\Jarvis InstallLocation。
  try {
    $legacyBase = [Microsoft.Win32.RegistryKey]::OpenBaseKey(
      [Microsoft.Win32.RegistryHive]::LocalMachine,
      [Microsoft.Win32.RegistryView]::Registry32)
    try {
      foreach ($legacy in @(
          @("Software\LIUHAO GLOBAL\Jarvis", "InstallDir"),
          @("Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis", "InstallLocation"))) {
        $legacyKey = $legacyBase.OpenSubKey($legacy[0])
        if ($legacyKey) {
          try {
            $legacyValue = $legacyKey.GetValue($legacy[1])
            if ($legacyValue) { $dirs += [string]$legacyValue }
          } finally { $legacyKey.Dispose() }
        }
      }
    } finally { $legacyBase.Dispose() }
  } catch { }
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
  # 跨面登记 DataDir（第二十九批 C）：zip/NSI 面此前只把数据目录记在
  # 程序目录 data-dir.txt marker，marker 缺失时换面升级沿用不到、默认
  # 目录冒充。LIUHAO 登记集扩到 DataDir 后在此回落，InstallDir 须
  # 指向本目标才认，防读到另一份副本的数据目录。
  foreach ($hive in @("HKCU:", "HKLM:")) {
    $props = Get-ItemProperty -Path "$hive\Software\LIUHAO GLOBAL\Jarvis" -ErrorAction SilentlyContinue
    if ($props -and $props.InstallDir -and $props.DataDir -and
        (Test-SameDir ([string]$props.InstallDir) $ForInstallDir)) {
      return [string]$props.DataDir
    }
  }
  return ""
}

# 数据目录确有用户数据的标记集（第五十三批 C，与 ISS
# DataDirHasUserData 逐项同集）：显式 -DataDir//DATA= 指向空/新目录
# 时靠它判定要不要沿用本程序目录记录的老数据目录，标记集漂移即
# 三面「什么算用户数据」不一致。
function Test-DataDirHasUserData([string]$Path) {
  if (-not $Path -or -not (Test-Path -LiteralPath $Path -PathType Container)) {
    return $false
  }
  foreach ($marker in @(
      "config\human_identities.json",
      "config\auth_secrets.json",
      "workspace\jarvis_employees.json",
      "memory_store.db",
      "conversation_store.db",
      "audit_store.db")) {
    if (Test-Path -LiteralPath (Join-Path $Path $marker) -PathType Leaf) {
      return $true
    }
  }
  return $false
}

function Assert-NoSecondCopy([string]$Target) {
  foreach ($existing in (Get-RegisteredInstallDirs)) {
    if ((Test-Path -LiteralPath $existing -PathType Container) -and
        -not (Test-SameDir $existing $Target)) {
      throw "这台机器上已经安装了贾维斯：$existing。同一台机器只能有一份副本，再装到 $Target 会覆盖快捷方式/自启/卸载登记，另一份会失去卸载入口。未改动任何文件。请二选一：1) 升级/修复：把程序目录改回上面的路径（默认即沿用）；2) 换位置：先卸载现有副本，再安装到 $Target。"
    }
  }
}

# 降级守卫（第二十八批 C，与 ISS PrepareToInstall 同口径）：升级管理器
# 降级须显式 --allow-same-or-downgrade 并做数据形态兼容降级
# （src/upgrade/compat.py），安装包覆盖却不查版本——拿旧 Setup/zip
# 覆盖新版会静默把程序降回去、数据形态留在新版，旧代码读新形态可能
# 损坏或首启失败。已装版本以程序目录 src/version.py 的 APP_VERSION
# 为准（与 src/upgrade/versioning.py 同一真源）；树残缺读不到时回退
# 登记 Version/DisplayVersion（登记目录须指向本目标才认）。已装更新
# 即在停服/清根/复制前拒绝零改动；同版修复与升级放行；版本串无法
# 解析时不误拦修复重装（只拦确证的降级）。
function Compare-AppVersion([string]$Left, [string]$Right) {
  $parse = {
    param([string]$Text)
    # 严格全匹配（第四十六批 C，同 ISS CompareAppVersion）：此前
    # 前缀解析把 '2.0.3rc1' 当 2.0.3、五段版截前四段，同一已装树
    # zip/NSI 面拦降级、ISS 面放行；尾随杂质一律无法解析不误拦。
    if ($Text -notmatch '^(\d+(?:\.\d+){0,3})\z') { return $null }
    # 尾换行严格拒绝（第四十八批 C）：.NET $ 亦匹配尾换行前，
    # '2.0\n' 此前 zip 面可解析、ISS 面 -2；改 \z 全串锚定。
    # 段溢出守卫（第四十七批 C，同 ISS CompareAppVersion）：超
    # 32 位段此前 [int] 转换抛错崩安装器，一律无法解析不误拦。
    $segments = @()
    foreach ($part in $Matches[1].Split(".")) {
      $value = [long]0
      if (-not [long]::TryParse($part, [ref]$value) -or
          $value -gt 2147483647) { return $null }
      $segments += [int]$value
    }
    return ,$segments
  }
  $l = & $parse $Left
  $r = & $parse $Right
  if ($null -eq $l -or $null -eq $r) { return $null }
  for ($i = 0; $i -lt 4; $i++) {
    $lv = if ($i -lt $l.Count) { $l[$i] } else { 0 }
    $rv = if ($i -lt $r.Count) { $r[$i] } else { 0 }
    if ($lv -gt $rv) { return 1 }
    if ($lv -lt $rv) { return -1 }
  }
  return 0
}

function Assert-NotDowngrade([string]$Target) {
  $installed = ""
  $versionPy = Join-Path $Target "src\version.py"
  if (Test-Path -LiteralPath $versionPy -PathType Leaf) {
    $match = Select-String -LiteralPath $versionPy -Pattern '^APP_VERSION\s*=\s*["'']([^"'']+)["'']' |
      Select-Object -First 1
    if ($match) { $installed = $match.Matches[0].Groups[1].Value }
  }
  if (-not $installed) {
    $sources = @(
      @("HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1", "InstallLocation", "DisplayVersion"),
      @("HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1", "InstallLocation", "DisplayVersion"),
      @("HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis", "InstallLocation", "DisplayVersion"),
      @("HKLM:\Software\LIUHAO GLOBAL\Jarvis", "InstallDir", "Version"),
      @("HKCU:\Software\LIUHAO GLOBAL\Jarvis", "InstallDir", "Version")
    )
    foreach ($source in $sources) {
      $props = Get-ItemProperty -Path $source[0] -ErrorAction SilentlyContinue
      if ($props -and $props.($source[1]) -and $props.($source[2]) -and
          (Test-SameDir ([string]$props.($source[1])) $Target)) {
        $installed = [string]$props.($source[2])
        break
      }
    }
  }
  if (-not $installed) { return }
  $cmp = Compare-AppVersion $installed $Version
  if ($null -ne $cmp -and $cmp -gt 0) {
    throw "不能降级安装：这台机器上已装的贾维斯是 $installed，比本安装包的 $Version 更新。直接用旧安装包覆盖会把程序降回去、数据形态却留在新版，旧代码读新数据可能损坏或无法启动。未改动任何文件。请改用 $installed 或更新的安装包升级/修复；确需回退旧版，请在控制台里用升级回滚（带数据兼容降级），不要直接覆盖旧安装包。"
  }
}

# 环境预检（第二十八批 C，与 ISS ArchitecturesAllowed/MinVersion 同
# 口径）：payload 为 win-x64（ARM64 靠 x64 模拟），Node 24 与
# Python 3.12 要求 Windows 10 / Server 2016（build 10240）起。此前
# zip/NSI 面不查，32 位/Win8 机器装完才发现 runtime 跑不起来。
# NSI 面经 -PreflightOnly 在解压前同享本守卫。32 位 PowerShell 在
# x64 上 PROCESSOR_ARCHITECTURE=x86，须认 PROCESSOR_ARCHITEW6432。
function Assert-SupportedEnvironment {
  $arch = $env:PROCESSOR_ARCHITEW6432
  if (-not $arch) { $arch = $env:PROCESSOR_ARCHITECTURE }
  if ($arch -notin @("AMD64", "ARM64")) {
    throw "这台机器的处理器架构不受支持：$arch。贾维斯需要 64 位 Windows（x64，或 ARM64 的 x64 模拟）；32 位 Windows 无法运行随包的 runtime。未改动任何文件。"
  }
  $build = 0
  $currentBuild = (Get-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion" -Name "CurrentBuildNumber" -ErrorAction SilentlyContinue).CurrentBuildNumber
  if ($currentBuild -and [int]::TryParse([string]$currentBuild, [ref]$build)) {
    if ($build -lt 10240) {
      throw "Windows 版本过旧：当前 build $build，贾维斯需要 Windows 10 / Server 2016（build 10240）或更新版本（随包 Node 24 与 Python 3.12 的运行下限）。未改动任何文件；请升级 Windows 后重试。"
    }
    return
  }
  if ([System.Environment]::OSVersion.Version.Major -lt 10) {
    throw "Windows 版本过旧：贾维斯需要 Windows 10 / Server 2016（build 10240）或更新版本（随包 Node 24 与 Python 3.12 的运行下限）。未改动任何文件；请升级 Windows 后重试。"
  }
}

# 并发互斥最先取得（同 ISS InitializeSetup）：第二份并发安装零改动拒绝。
if (-not $SetupMutexHeld) { $script:SetupMutex = Enter-SetupMutex }

Write-Host ""
# 横幅产品名三面统一（第八十九批 C，同 ISS/NSI 安装器版本资源与窗口标题）。
Write-Host "Jarvis · 贾维斯 $Version 安装程序" -ForegroundColor Cyan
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
if ($DataDir) {
  # 显式 -DataDir（NSI /DATA= 同走此面）指向空/新目录、而本程序目录
  # 记录的数据目录（data-dir.txt marker → 注册表 DataDir，须指向本
  # 程序目录）确有用户数据时，沿用老目录（第五十三批 C，同 ISS
  # CmdData 规则）：此前 zip/NSI 面显式值无条件胜出，升级时误传空
  # 目录即新开空库、老账号/聊天成孤儿（「升级完东西全没了」）。
  # 显式目录本身确有用户数据、或无老数据可保护时尊重显式选择。
  if (-not (Test-DataDirHasUserData $DataDir)) {
    $recordedData = ""
    $markerPath = Join-Path $InstallDir "data-dir.txt"
    if (Test-Path -LiteralPath $markerPath -PathType Leaf) {
      $recordedData = (Get-Content -LiteralPath $markerPath -Raw -Encoding UTF8).Trim()
    }
    if (-not $recordedData -or -not (Test-DataDirHasUserData $recordedData)) {
      $registeredData = Get-RegisteredDataDir $InstallDir
      if ($registeredData -and (Test-DataDirHasUserData $registeredData)) {
        $recordedData = $registeredData
      }
    }
    if ($recordedData -and (Test-DataDirHasUserData $recordedData) -and
        -not (Test-SameDir $recordedData $DataDir)) {
      Write-Host "沿用已有数据目录：$recordedData（显式指定的 $DataDir 没有已有用户数据）" -ForegroundColor Yellow
      $DataDir = $recordedData
    }
  }
}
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
# 环境与降级守卫（第二十八批 C）：与目录护栏同在停服/清根/复制之前，
# 且在 -PreflightOnly 退出之前，NSI 面解压前同享，拒绝时零改动。
Assert-SupportedEnvironment
Assert-NotDowngrade $InstallDir
# 写盘前预检（第二十六批 C，同 ISS PrepareToInstall 顺序在停服之前）：
# 保留名/尾点尾空格、数据护栏、数据路径长、备份根推导、可写、空间、
# 程序路径长（按源树最深相对路径实测）全部先判定，拒绝时零改动。
Assert-DirNameUsable $InstallDir "程序目录"
Assert-DirNameUsable $DataDir "数据目录"
Assert-SafeDataDir $DataDir
Assert-SafeDedicatedDir $DataDir "数据目录"
if ($DataDir.Length + 1 + 30 -gt 259) {
  throw "数据目录路径过长：$DataDir（数据目录里最深文件还要占用 30 个字符，总长超过 Windows 的 260 个字符上限，首次启动就无法写入）。未改动任何文件；请改选更短的数据目录（默认 D:\JarvisData）。"
}
$BackupRoot = Get-UpgradeBackupRoot $DataDir
# 备份根预检（第一百二十一批 C，同 ISS PrepareToInstall、NSI 经
# 本预检同享）：此前本面只查备份根可写，保留设备名/尾点尾空格与
# 相对路径不查——相对值原样写进 HKCU\Environment，自动升级时按
# 当时 cwd 解析，备份落到意想不到的位置；保留名建目录才失败。
# 显式/盖章/推导三来源同查绝对路径+目录名可用，在可写探写与
# 停服/清根/复制之前，拒绝时零改动。
if (-not [System.IO.Path]::IsPathRooted($BackupRoot)) {
  throw "备份目录不可用：$BackupRoot（必须是带盘符的绝对路径，例如 D:\JarvisBackups；相对路径会在自动升级时按当时的工作目录解析）。未改动任何文件；请用 -BackupRoot 指定绝对路径后重试。"
}
Assert-DirNameUsable $BackupRoot "备份目录"
Assert-SafeDedicatedDir $BackupRoot "备份目录"
# 备份根与程序/数据双向嵌套预检（第一百二十三批 C，同 ISS
# PrepareToInstall 四向查、NSI 经本预检同享）：此前只查程序/数据
# 互嵌（122C），备份根在程序/数据树内放行装成——卸载删程序树/
# 删数据 DelTree 连升级备份一起删，数据快照还会递归含备份根；
# 程序/数据在备份根内（如数据 D:\JarvisBackups\data + 推导根
# D:\JarvisBackups）则活树落在备份保留管理树内。四向都在可写
# 探写与停服/清根/复制之前零改动拒绝。
if (Test-SameOrChildDir $BackupRoot $InstallDir) { throw "备份目录不能放在程序目录里：$BackupRoot（程序目录 $InstallDir）。卸载或升级清理程序目录时会连备份一起删掉；请用 -BackupRoot 指定程序目录以外的位置（默认 D:\JarvisBackups）。未改动任何文件。" }
if (Test-SameOrChildDir $BackupRoot $DataDir) { throw "备份目录不能放在数据目录里：$BackupRoot（数据目录 $DataDir）。卸载删除数据时会连备份一起删掉；请用 -BackupRoot 指定数据目录以外的位置（默认 D:\JarvisBackups）。未改动任何文件。" }
if (Test-SameOrChildDir $InstallDir $BackupRoot) { throw "程序目录不能放在备份目录里：$InstallDir（备份目录 $BackupRoot）。请选一个专用程序目录（默认 D:\Jarvis），或用 -BackupRoot 把备份目录改选到程序目录以外。未改动任何文件。" }
if (Test-SameOrChildDir $DataDir $BackupRoot) { throw "数据目录不能放在备份目录里：$DataDir（备份目录 $BackupRoot）。请用 -DataDir 指定备份目录以外的位置（默认 D:\JarvisData），或用 -BackupRoot 把备份目录改选到数据目录以外。未改动任何文件。" }
Assert-DirWritablePreflight $InstallDir
Assert-DirWritablePreflight $DataDir
Assert-DirWritablePreflight $BackupRoot
# 数据盘空间全程查（第二十七批 C）：此前在 -SkipCopy 守卫内，NSI 面
# 连收尾都不查数据盘，数据盘满时解压清根后首启才失败。程序盘 400
# 只在复制面查（NSI 面由 DriveSpace 在解压前预检同口径）。
Assert-FreeSpaceMB $DataDir 100
if (-not $SkipCopy) {
  Assert-FreeSpaceMB $InstallDir 400
  $deepestRel = 0
  foreach ($srcFile in (Get-ChildItem -LiteralPath $SourceDir -Recurse -Force -File -ErrorAction SilentlyContinue)) {
    $relLen = $srcFile.FullName.Length - $SourceDir.TrimEnd("\").Length - 1
    if ($relLen -gt $deepestRel) { $deepestRel = $relLen }
  }
  if ($deepestRel -gt 0 -and $InstallDir.TrimEnd("\").Length + 1 + $deepestRel -gt 259) {
    throw "安装路径过长：$InstallDir（包内最深文件相对路径 $deepestRel 个字符，总长超过 Windows 的 260 个字符上限，安装会在中途失败）。未改动任何文件；请改选更短的目录（例如 D:\Jarvis）。"
  }
}
# 程序/数据双向嵌套预检（第一百二十二批 C，同 ISS 向导数据页与
# PrepareToInstall 双向查）：程序在数据内时卸载删数据连程序一起删，
# 两向都在预检退出之前零改动拒绝，NSI 经本预检同享。
if (Test-SameOrChildDir $DataDir $InstallDir) { throw "数据目录不能放在程序目录里：$DataDir（程序目录 $InstallDir）。卸载或升级程序目录时会连带影响数据；请用 -DataDir 指定程序目录以外的位置（默认 D:\JarvisData）。" }
if (Test-SameOrChildDir $InstallDir $DataDir) { throw "程序目录不能放在数据目录里：$InstallDir（数据目录 $DataDir）。请选一个专用程序目录（默认 D:\Jarvis）。" }
Write-Host "程序目录：$InstallDir"
Write-Host "数据目录：$DataDir"
if ($PreflightOnly) {
  Write-Host "写盘前预检通过（PreflightOnly，未改动任何文件）。"
  return
}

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
  "ui2-workbench/index.html",
  "START-HERE.txt",
  "sidecar/src/server.ts",
  "go-engine/bin/jarvis-go-engine.exe",
  "runtime-node/node.exe",
  "runtime-node/LICENSE",
  "packaging/dual-engine-manifest.json",
  "compliance/DUAL-ENGINE-SBOM.json",
  "runtime-restic/restic.exe",
  "runtime-restic/LICENSE",
  "packaging/restic-manifest.json",
  "src/integrations/activepieces/runtime/node_modules/@activepieces/piece-http/package.json",
  "src/integrations/activepieces/runtime/runner.cjs",
  "packaging/activepieces-manifest.json",
  "runtime-agent-desktop/agent-desktop.exe",
  "runtime-agent-desktop/LICENSE",
  "packaging/agent-desktop-manifest.json",
  "assets/jarvis.ico",
  "ui2-workbench/manifest.webmanifest",
  "ui2-workbench/icons/icon-192.png",
  "ui2-workbench/icons/icon-512.png",
  "src/desktop/assets/xiaotie.ico",
  "src/desktop/assets/tray/idle.ico",
  "src/desktop/assets/tray/working.ico",
  "src/desktop/assets/tray/waiting.ico",
  "src/desktop/assets/tray/error.ico",
  "src/desktop/assets/tray/stopped.ico"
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
  # 源文件预检（第二十六批 C）：必备文件+哈希先在来源目录核完，
  # 源缺件/损坏（解压不完整、杀毒隔离）时零改动拒绝——绝不先停服
  # 清根毁掉正在运行的旧版，复制完才发现源本身不完整。
  Write-Host "源文件预检：核对来源目录必备文件与哈希…"
  $sourceMissing = @(Test-RequiredFiles $SourceDir)
  if ($sourceMissing.Count -gt 0) {
    throw "安装来源不完整：缺少 $($sourceMissing.Count) 个必备文件（$($sourceMissing -join '；')）。未改动任何文件，现有安装不受影响；请重新解压完整的安装包（检查杀毒软件隔离区）后重试。"
  }
  $sourceMismatched = @(Test-RequiredFileHashes $SourceDir)
  if ($sourceMismatched.Count -gt 0) {
    $sourceDetails = @($sourceMismatched | ForEach-Object { "$($_.Path)（清单 $($_.Expected)…，实测 $($_.Actual)…）" })
    throw "安装来源文件哈希不符（共 $($sourceMismatched.Count) 个）：$($sourceDetails -join '；')。未改动任何文件，现有安装不受影响；文件可能损坏或被旧文件顶替，请重新解压完整的安装包后重试。"
  }
  # 覆盖复制前先停服（第二十三批 C，同 NSI/ISS 口径）：Jarvis 运行时
  # 钉版 node.exe/go 二进制被锁，清双引擎根/复制撞锁会新旧混跑或半装。
  # 用已装 runtime 调 src.desktop stop（幂等，精确匹配本安装根进程）；
  # 首装无旧 runtime 跳过；停不干净 fail-closed 中止（尚未改动文件）。
  # SkipCopy 面不走这里（NSIS 已在解压前停服）。
  $installedPython = Join-Path $InstallDir "runtime\python.exe"
  if (Test-Path -LiteralPath $installedPython) {
    Write-Host "检测到已有安装，先停止正在运行的贾维斯…"
    Push-Location -LiteralPath $InstallDir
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
  New-Item -ItemType Directory -Path (ConvertTo-EscapedPath $InstallDir) -Force | Out-Null
  # 清根失败三面告知（第一百一十二批 C）：本面 Remove-Item 在 Stop 下
  # 删失败抛错中止（显性）；NSI 清根删后逐项复核残留汇总警告继续，
  # ISS 走 [InstallDelete] 原生段，三面同口径不静默混跑。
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
      "config\external_anchor", "sidecar", "go-engine", "runtime-node", "runtime-restic"
    )) {
      $clearPath = Join-Path $InstallDir $clearDir
      if (Test-Path -LiteralPath $clearPath) {
        Remove-Item -LiteralPath $clearPath -Recurse -Force
      }
    }
    foreach ($clearFile in @(
      "config\production.yaml", "config\docker.env", "config\*.lock"
    )) {
      Get-ChildItem -Path (Join-Path (ConvertTo-EscapedPath $InstallDir) $clearFile) -Force -ErrorAction SilentlyContinue |
        Remove-Item -Force
    }
  }
  # OVERLAY-CLEAR-END
  # 同目录重跑修复（第六十七批 C，同 ISS/NSI 同目录重装口径）：
  # NSI 收尾失败提示让用户在程序目录里双击 Install-Jarvis.bat
  # 重试、zip 直接解压进程序目录运行，来源即程序目录且没带
  # -SkipCopy。此前复制循环无守卫，Copy-Item 把每项拷到自己
  # 身上报错，ErrorActionPreference=Stop 下停服后当场中止、
  # 收尾永不完成。文件已在位，跳过复制；停服已在上方执行，
  # 装后必备+哈希核对与收尾照常。
  if (Test-SameDir $SourceDir $InstallDir) {
    Write-Host "来源目录即程序目录，跳过复制（同目录修复，文件已在位）。"
  } else {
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
        New-Item -ItemType Directory -Path (ConvertTo-EscapedPath (Split-Path -LiteralPath $destFile -Parent)) -Force | Out-Null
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
# 同目录重跑时源文件即目标文件，哈希不符重拷是自拷报错，
# 跳过重拷直接走下方显性哈希不符抛出（第六十七批 C）。
if ($mismatchedFiles.Count -gt 0 -and -not $SkipCopy -and -not (Test-SameDir $SourceDir $InstallDir)) {
  $mismatchPaths = @($mismatchedFiles | ForEach-Object { $_.Path })
  Write-Host "哈希不符 $($mismatchedFiles.Count) 个文件，正在从来源目录重拷一次：$($mismatchPaths -join ', ')" -ForegroundColor Yellow
  foreach ($rel in $mismatchPaths) {
    $srcFile = Join-Path $SourceDir $rel
    if (Test-Path -LiteralPath $srcFile) {
      $destFile = Join-Path $InstallDir $rel
      New-Item -ItemType Directory -Path (ConvertTo-EscapedPath (Split-Path -LiteralPath $destFile -Parent)) -Force | Out-Null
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

# 覆盖残留清理（第二十四批 C，同 ISS ssPostInstall）：按新包 prune-manifest.json
# 删已剪枝旧件 + config 旧配置。zip 复制面与 NSI -SkipCopy 收尾面共用
# 本段，两面都清；静态清根集已在复制/解压前清过，这里失败不阻断安装
# （同 ISS 第一百零三批 C 校验退出码），显性警告不静默，可重跑脚本补清。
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
# 对 ISS/NSI 的第二份检测不可见。写 InstallDir/Version/DataDir
# （DataDir 第二十九批 C 扩入，marker 缺失时换面升级/卸载仍认得
# 本副本数据目录），不伪造
# 卸载入口（zip 面无卸载器，卸载仍是删程序目录；登记指向已删目录
# 时各面检测按目录不存在忽略）。写失败显性警告，不阻断安装
# （第一百零四批 C：ISS 核心七写汇总警告、NSI HKLM 两写查错误
# 标志警告，三面同口径）。
try {
  New-Item -Path "HKCU:\Software\LIUHAO GLOBAL\Jarvis" -Force | Out-Null
  Set-ItemProperty -Path "HKCU:\Software\LIUHAO GLOBAL\Jarvis" -Name "InstallDir" -Value $InstallDir
  Set-ItemProperty -Path "HKCU:\Software\LIUHAO GLOBAL\Jarvis" -Name "Version" -Value $Version
  Set-ItemProperty -Path "HKCU:\Software\LIUHAO GLOBAL\Jarvis" -Name "DataDir" -Value $DataDir
} catch {
  Write-Host "警告：写入安装登记失败（$($_.Exception.Message)），安装继续；其它安装包可能检测不到这份副本。" -ForegroundColor Yellow
}

# NSI 面 HKLM 登记补 DataDir（第三十六批 C）：NSI 收尾前写 HKLM
# InstallDir/Version、卸载按 HKLM DataDir 清本副本数据痕迹，但
# 此前无人写 HKLM DataDir（PS1/ISS 只写 HKCU），该分支是死的，
# 跨用户卸载（管理员 HKCU 是另一蜂巢）会留 instance.json 等
# 痕迹。仅当 HKLM 登记已指向本安装目录时补写，绝不劫持另一份
# 副本的登记；写失败显性警告，不阻断安装（zip 面无 HKLM 登记
# 时整段跳过）。
try {
  $hklmReg = Get-ItemProperty -Path "HKLM:\Software\LIUHAO GLOBAL\Jarvis" -ErrorAction SilentlyContinue
  if ($hklmReg -and ($hklmReg.InstallDir -eq $InstallDir -or $hklmReg.InstallDir -eq "$InstallDir\")) {
    Set-ItemProperty -Path "HKLM:\Software\LIUHAO GLOBAL\Jarvis" -Name "DataDir" -Value $DataDir
    # HKLM 版本登记同目录同步刷新（第六十三批 C，同 ISS ssPostInstall）：
    # NSI 装后 zip/ISS 覆盖同目录此前只刷新 HKCU Version，HKLM Version
    # 陈旧——version.py 缺失时降级守卫 fallback 会读到旧版放行降级。
    Set-ItemProperty -Path "HKLM:\Software\LIUHAO GLOBAL\Jarvis" -Name "Version" -Value $Version
  }
} catch {
  Write-Host "警告：写入 HKLM 数据目录登记失败（$($_.Exception.Message)），安装继续；跨用户卸载可能清不到数据痕迹。" -ForegroundColor Yellow
}

# 跨面卸载项版本同步（第六十三批 C，同 ISS ssPostInstall）：NSI 的
# HKLM Uninstall\Jarvis 与 ISS 的两蜂巢 _is1 卸载项在换面覆盖同目录
# 后此前无人刷新 DisplayVersion（NSI 项连 DisplayName 一起），应用和
# 功能显旧版，version.py 缺失时降级守卫 fallback 先读 HKLM
# Uninstall\Jarvis 陈旧值、先于 HKCU 新版，可放行降到中间版。只刷
# 新已存在且 InstallLocation 指向本目录的登记，绝不新建别面的卸载
# 入口、绝不劫持另一份副本；写失败显性警告，不阻断安装
# （第一百零五批 C：ISS 回填 58 写逐个跟踪汇总警告、NSI 自有
# 卸载入口写分段查错误标志警告，三面同口径）。
try {
  # 大小/日期回填值（第七十五批 C，同 ISS 面 Inno 自动写的
  # EstimatedSize/InstallDate 与 NSI 面新登记）：旧 NSI 登记两值
  # 皆无、旧 ISS 登记换面覆盖后陈旧，应用和功能/winget 清单
  # 大小与安装日期空白或过期。日期取本次安装日 yyyyMMdd，
  # 大小实测程序树 KB（DWORD）；只写下方同目录守卫内的已存在
  # 登记，绝不新建别面入口。
  $installDate = Get-Date -Format "yyyyMMdd"
  $installSizeSum = (Get-ChildItem -LiteralPath $InstallDir -Recurse -File -ErrorAction SilentlyContinue |
    Measure-Object -Property Length -Sum).Sum
  if (-not $installSizeSum) { $installSizeSum = 0 }
  $estimatedSizeKb = [int][Math]::Ceiling($installSizeSum / 1KB)
  # 数字版号回填值（第八十六批 C，同 NSI 面新登记）：三面
  # 卸载登记此前只有文字 DisplayVersion，都不写数字
  # VersionMajor/VersionMinor，winget/Intune/SCCM 按数字
  # 版号做清单检测读不到；63C 同步只刷 DisplayVersion，
  # 换面覆盖升级还会留数字版号陈旧。主/次号从 $Version
  # （version.py 真源）派生，TryParse 防大段溢出抛错
  # （47C 口径），解析不了就不写、绝不写假数字；只写下方
  # 同目录守卫内的已存在登记，绝不新建别面入口。
  $versionParts = $Version -split '\.'
  $versionMajor = 0
  $versionMinor = 0
  $hasVersionMajorMinor = ($versionParts.Count -ge 2 -and
    $versionParts[0] -match '^\d+$' -and $versionParts[1] -match '^\d+$' -and
    [int]::TryParse($versionParts[0], [ref]$versionMajor) -and
    [int]::TryParse($versionParts[1], [ref]$versionMinor))
  $nsiUninstall = Get-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -ErrorAction SilentlyContinue
  if ($nsiUninstall -and ($nsiUninstall.InstallLocation -eq $InstallDir -or $nsiUninstall.InstallLocation -eq "$InstallDir\")) {
    Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -Name "DisplayVersion" -Value $Version
    # 显示名回填（第八十一批 C，同 NSI 面新登记与 ISS 面
    # UninstallDisplayName 声明）：此前 NSI 登记显示名无品牌
    # 后缀、ISS 登记无版本号，同一产品在应用和功能里两个
    # 名字；统一为 AppVerName 式「Jarvis · 贾维斯 版本号」。
    # 同目录守卫同上，绝不新建别面入口。
    Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -Name "DisplayName" -Value "Jarvis · 贾维斯 $Version"
    # 发布者回填（第七十四批 C，同 ISS AppPublisher 与 NSI 登记）：
    # 三面发布者统一 LIUHAO GLOBAL（同签名证书 CN），旧登记的
    # 陈旧 Publisher 换面覆盖时一并刷正；同目录守卫同上。
    Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -Name "Publisher" -Value "LIUHAO GLOBAL"
    Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -Name "InstallDate" -Value $installDate
    Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -Name "EstimatedSize" -Value $estimatedSizeKb
    # 无修改/修复入口回填（第七十六批 C，同 NSI 面新登记）：三面
    # 都没有 ModifyPath 修改程序，旧 NSI 登记不写 NoModify/
    # NoRepair，应用和功能留一个无处可去的「修改」按钮（回退到
    # UninstallString 可能拉起卸载器）；同目录守卫同上。
    Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -Name "NoModify" -Value 1
    Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -Name "NoRepair" -Value 1
    # 静默卸载登记回填（第七十三批 C，同 NSI 面新登记与 ISS 面
    # Inno 自动写的 QuietUninstallString）：旧 NSI 登记只有
    # UninstallString，换面覆盖只刷版本/名称的话 winget/Intune
    # 仍找不到静默命令。卸载器本体还在才写，绝不指向缺失 exe；
    # 同目录守卫同上，绝不新建别面入口。
    if (Test-Path -LiteralPath (Join-Path $InstallDir "Uninstall-Jarvis.exe")) {
      Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -Name "QuietUninstallString" -Value "`"$InstallDir\Uninstall-Jarvis.exe`" /S"
    }
    # 使用说明登记回填（第七十八批 C，同 NSI 面新登记）：三面
    # 卸载登记此前都不写 Readme，应用和功能详情里使用说明无
    # 入口。START-HERE.txt 是三面必需文件，在位才写、绝不指向
    # 缺失文件；同目录守卫同上，绝不新建别面入口。
    if (Test-Path -LiteralPath (Join-Path $InstallDir "START-HERE.txt")) {
      Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -Name "Readme" -Value (Join-Path $InstallDir "START-HERE.txt")
    }
    # 发布者/更新链接回填（第七十九批 C，同 NSI 面新登记与 ISS 面
    # AppPublisherURL/AppUpdatesURL 声明）：三面卸载登记此前都不写
    # URLInfoAbout/URLUpdateInfo，应用和功能详情里发布者网站与
    # 更新信息无链接；公网发布页是 README 声明的获取与安装唯一
    # 入口。同目录守卫同上，绝不新建别面入口。
    Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -Name "URLInfoAbout" -Value "https://yhd952700-prog.github.io/liuhao-release/"
    Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -Name "URLUpdateInfo" -Value "https://yhd952700-prog.github.io/liuhao-release/"
    # 支持链接回填（第八十批 C，同 NSI 面新登记与 ISS 面
    # AppSupportURL 声明）：三面卸载登记此前都不写 HelpLink，
    # 应用和功能详情里支持/帮助无链接；指向公网发布页。
    # 同目录守卫同上，绝不新建别面入口。
    Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -Name "HelpLink" -Value "https://yhd952700-prog.github.io/liuhao-release/"
    # 产品说明回填（第八十二批 C，同 NSI 面新登记与 ISS 面
    # AppComments 声明）：三面卸载登记此前都不写 Comments，
    # 应用和功能详情里无产品说明；三面同一产品一句话。
    # 同目录守卫同上，绝不新建别面入口。
    Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -Name "Comments" -Value "Jarvis · 贾维斯 AI 员工平台"
    # 联系方式回填（第八十三批 C，同 NSI 面新登记与 ISS 面
    # AppContact 声明）：三面卸载登记此前都不写 Contact，
    # 应用和功能详情里无联系方式；三面同一联系方式（公司
    # 邮箱 + WhatsApp）。同目录守卫同上，绝不新建别面入口。
    Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -Name "Contact" -Value "info@liuhaoglobal.com · WhatsApp +852 9871 8421"
    # 支持电话回填（第八十四批 C，同 NSI 面新登记与 ISS 面
    # AppSupportPhone 声明）：三面卸载登记此前都不写
    # HelpTelephone，应用和功能支持信息里支持电话一栏空白；
    # 三面同一支持电话（明示 WhatsApp，不冒充语音电话）。
    # 同目录守卫同上，绝不新建别面入口。
    Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -Name "HelpTelephone" -Value "WhatsApp +852 9871 8421"
    # 卸载图标回填（第八十五批 C，同 NSI 面新登记与 ISS 面
    # UninstallDisplayIcon 声明）：DisplayIcon 是两面自有登记都
    # 写、63C 同步却从不回填的唯一字段，换面覆盖后旧登记图标
    # 缺失/陈旧、应用和功能显默认空白图标。随包图标在位才写、
    # 绝不指向缺失文件；同目录守卫同上，绝不新建别面入口。
    if (Test-Path -LiteralPath (Join-Path $InstallDir "assets\jarvis.ico")) {
      Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -Name "DisplayIcon" -Value (Join-Path $InstallDir "assets\jarvis.ico")
    }
    # 数字版号回填（第八十六批 C）：旧 NSI 登记无
    # VersionMajor/VersionMinor 或换面覆盖后陈旧，与
    # DisplayVersion 同步刷正；同目录守卫同上。
    if ($hasVersionMajorMinor) {
      Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -Name "VersionMajor" -Value $versionMajor
      Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -Name "VersionMinor" -Value $versionMinor
    }
    # 产品语言回填（第八十七批 C，同 NSI 面新登记）：产品界面
    # 中文，但三面此前都不显式写 Language DWORD，旧 NSI 登记
    # 缺失、清单语言检测读不到；写 zh-CN 2052。同目录守卫同
    # 上，绝不新建别面入口。
    Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -Name "Language" -Value 2052
    # 安装来源回填（第八十八批 C，同 NSI 面新登记）：三面
    # 卸载登记此前都不写 InstallSource，清单/支持工具读不
    # 到这份副本从哪装的。zip 面本脚本在解压源目录运行，
    # $PSScriptRoot 即真源；-SkipCopy 是 NSI 收尾面、本脚本
    # 在安装目录运行，$PSScriptRoot 是安装目录本身，回填会
    # 覆盖 NSI 刚写的 $EXEDIR 真源，故该面绝不回填。同目录
    # 守卫同上，绝不新建别面入口。
    if (-not $SkipCopy -and $PSScriptRoot) {
      Set-ItemProperty -Path "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis" -Name "InstallSource" -Value $PSScriptRoot
    }
  }
  foreach ($is1Path in @(
      "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1",
      "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}_is1")) {
    $is1Reg = Get-ItemProperty -Path $is1Path -ErrorAction SilentlyContinue
    if ($is1Reg -and ($is1Reg.InstallLocation -eq $InstallDir -or $is1Reg.InstallLocation -eq "$InstallDir\")) {
      Set-ItemProperty -Path $is1Path -Name "DisplayVersion" -Value $Version
      # 显示名回填（第八十一批 C）：旧 _is1 登记显示名无版本
      # 号，与 NSI 面又不一致；同理统一为 AppVerName 式。
      Set-ItemProperty -Path $is1Path -Name "DisplayName" -Value "Jarvis · 贾维斯 $Version"
      # 发布者回填（第七十四批 C）：旧 ISS 登记 Publisher 为
      # "Jarvis"，与 NSI 面/签名证书的 LIUHAO GLOBAL 不一致，
      # zip/NSI 覆盖此前只刷版本、陈旧发布者永存；同目录守卫同上。
      Set-ItemProperty -Path $is1Path -Name "Publisher" -Value "LIUHAO GLOBAL"
      Set-ItemProperty -Path $is1Path -Name "InstallDate" -Value $installDate
      Set-ItemProperty -Path $is1Path -Name "EstimatedSize" -Value $estimatedSizeKb
      # 无修改/修复入口回填（第七十六批 C）：_is1 登记同理不留
      # 死「修改」按钮；同目录守卫同上。
      Set-ItemProperty -Path $is1Path -Name "NoModify" -Value 1
      Set-ItemProperty -Path $is1Path -Name "NoRepair" -Value 1
      # 使用说明登记回填（第七十八批 C）：_is1 登记同理补
      # Readme 指向随包 START-HERE.txt，在位才写。
      if (Test-Path -LiteralPath (Join-Path $InstallDir "START-HERE.txt")) {
        Set-ItemProperty -Path $is1Path -Name "Readme" -Value (Join-Path $InstallDir "START-HERE.txt")
      }
      # 发布者/更新链接回填（第七十九批 C）：_is1 登记同理补
      # URLInfoAbout/URLUpdateInfo 指向公网发布页。
      Set-ItemProperty -Path $is1Path -Name "URLInfoAbout" -Value "https://yhd952700-prog.github.io/liuhao-release/"
      Set-ItemProperty -Path $is1Path -Name "URLUpdateInfo" -Value "https://yhd952700-prog.github.io/liuhao-release/"
      # 支持链接回填（第八十批 C）：_is1 登记同理补 HelpLink
      # 指向公网发布页。
      Set-ItemProperty -Path $is1Path -Name "HelpLink" -Value "https://yhd952700-prog.github.io/liuhao-release/"
      # 产品说明回填（第八十二批 C）：_is1 登记同理补 Comments
      # 产品一句话。
      Set-ItemProperty -Path $is1Path -Name "Comments" -Value "Jarvis · 贾维斯 AI 员工平台"
      # 联系方式回填（第八十三批 C）：_is1 登记同理补 Contact
      # 联系方式。
      Set-ItemProperty -Path $is1Path -Name "Contact" -Value "info@liuhaoglobal.com · WhatsApp +852 9871 8421"
      # 支持电话回填（第八十四批 C）：_is1 登记同理补
      # HelpTelephone 支持电话。
      Set-ItemProperty -Path $is1Path -Name "HelpTelephone" -Value "WhatsApp +852 9871 8421"
      # 卸载图标回填（第八十五批 C）：_is1 登记同理补
      # DisplayIcon 指向随包图标，在位才写。
      if (Test-Path -LiteralPath (Join-Path $InstallDir "assets\jarvis.ico")) {
        Set-ItemProperty -Path $is1Path -Name "DisplayIcon" -Value (Join-Path $InstallDir "assets\jarvis.ico")
      }
      # 数字版号回填（第八十六批 C）：_is1 登记同理补
      # VersionMajor/VersionMinor，与 DisplayVersion 同步。
      if ($hasVersionMajorMinor) {
        Set-ItemProperty -Path $is1Path -Name "VersionMajor" -Value $versionMajor
        Set-ItemProperty -Path $is1Path -Name "VersionMinor" -Value $versionMinor
      }
      # 产品语言回填（第八十七批 C）：_is1 登记同理补 Language
      # zh-CN 2052，未被 Inno 本次写入的蜂巢亦经此补齐。
      Set-ItemProperty -Path $is1Path -Name "Language" -Value 2052
      # 安装来源回填（第八十八批 C）：_is1 登记同理补
      # InstallSource 为 zip 源目录；-SkipCopy 收尾面同理
      # 不回填（$PSScriptRoot 为安装目录本身，非真源）。
      if (-not $SkipCopy -and $PSScriptRoot) {
        Set-ItemProperty -Path $is1Path -Name "InstallSource" -Value $PSScriptRoot
      }
    }
  }
  # 旧 32 位视图登记清理（第七十七批 C）：旧 NSI 装的卸载项与
  # HKLM LIUHAO 登记在 WOW6432Node，覆盖同目录后不清，应用和
  # 功能留两个入口、旧项版本陈旧。显式 Registry32 视图只删指向
  # 本目录的，指向别处绝不动；无管理员权限删不掉时由外层 catch
  # 显性警告，不阻断安装（第一百零六批 C：ISS/NSI 两面同口径
  # 跟踪哨兵删除失败汇总警告，三面一致）。
  $legacyBase = [Microsoft.Win32.RegistryKey]::OpenBaseKey(
    [Microsoft.Win32.RegistryHive]::LocalMachine,
    [Microsoft.Win32.RegistryView]::Registry32)
  try {
    $legacyUninstall = $legacyBase.OpenSubKey(
      "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis")
    if ($legacyUninstall) {
      try {
        $legacyLoc = [string]$legacyUninstall.GetValue("InstallLocation")
      } finally { $legacyUninstall.Dispose() }
      if ($legacyLoc -eq $InstallDir -or $legacyLoc -eq "$InstallDir\") {
        $legacyBase.DeleteSubKeyTree(
          "Software\Microsoft\Windows\CurrentVersion\Uninstall\Jarvis", $false)
      }
    }
    $legacyLiuhao = $legacyBase.OpenSubKey(
      "Software\LIUHAO GLOBAL\Jarvis")
    if ($legacyLiuhao) {
      try {
        $legacyDir = [string]$legacyLiuhao.GetValue("InstallDir")
      } finally { $legacyLiuhao.Dispose() }
      if ($legacyDir -eq $InstallDir -or $legacyDir -eq "$InstallDir\") {
        $legacyLiuhao = $legacyBase.OpenSubKey(
          "Software\LIUHAO GLOBAL\Jarvis", $true)
        try {
          $legacyLiuhao.DeleteValue("InstallDir", $false)
          $legacyLiuhao.DeleteValue("Version", $false)
          $legacyLiuhao.DeleteValue("DataDir", $false)
        } finally { $legacyLiuhao.Dispose() }
      }
    }
  } finally { $legacyBase.Dispose() }
} catch {
  Write-Host "警告：同步跨面卸载项版本登记失败（$($_.Exception.Message)），安装继续；应用和功能可能仍显示旧版本或重复入口。" -ForegroundColor Yellow
}

# 升级环境下发（第二十六批 C，同 ISS [Registry]）：备份根始终写入
# HKCU\Environment，装完不需要用户手工设环境变量；公钥/清单地址只认
# 打包盖章值（packaging/inject_installer_version.py 注入），未盖章
# 不写占位、自动升级如实未配置（同 ISS 无注入宏）。SetEnvironmentVariable
# 的 User 目标会广播环境变更，新启动进程（含本次拉起的托盘壳）可读到。
$UpgradePublicKey = "__UPGRADE_PUBLIC_KEY__"
$UpgradeManifestUrl = "__UPGRADE_MANIFEST_URL__"
try {
  New-Item -ItemType Directory -Path (ConvertTo-EscapedPath $BackupRoot) -Force | Out-Null
  [System.Environment]::SetEnvironmentVariable("JARVIS_UPGRADE_BACKUP_ROOT", $BackupRoot, "User")
  $env:JARVIS_UPGRADE_BACKUP_ROOT = $BackupRoot
  $keyStamped = $UpgradePublicKey -and $UpgradePublicKey -notlike "__*__"
  $urlStamped = $UpgradeManifestUrl -and $UpgradeManifestUrl -notlike "__*__"
  if ($keyStamped -and $urlStamped) {
    [System.Environment]::SetEnvironmentVariable("JARVIS_UPGRADE_PUBLIC_KEY", $UpgradePublicKey, "User")
    [System.Environment]::SetEnvironmentVariable("JARVIS_UPGRADE_MANIFEST_URL", $UpgradeManifestUrl, "User")
    $env:JARVIS_UPGRADE_PUBLIC_KEY = $UpgradePublicKey
    $env:JARVIS_UPGRADE_MANIFEST_URL = $UpgradeManifestUrl
  } else {
    # 未盖章/半盖章覆盖升级清陈旧信任锚（第五十七批 C，同 ISS
    # 无注入宏 ssPostInstall 删值）：只不写新值会让上次带信任锚
    # 安装留下的旧公钥/旧清单地址继续生效，自动升级仍指向旧
    # 渠道，与「未盖章如实未配置」矛盾。两值归安装器所有
    # （ISS uninsdeletevalue/NSI 卸载同删），此处成对删除；
    # SetEnvironmentVariable $null 与写入同通道广播环境变更，
    # 进程副本一并清，本次拉起的托盘壳不继承陈旧对。
    [System.Environment]::SetEnvironmentVariable("JARVIS_UPGRADE_PUBLIC_KEY", $null, "User")
    [System.Environment]::SetEnvironmentVariable("JARVIS_UPGRADE_MANIFEST_URL", $null, "User")
    Remove-Item Env:JARVIS_UPGRADE_PUBLIC_KEY -ErrorAction SilentlyContinue
    Remove-Item Env:JARVIS_UPGRADE_MANIFEST_URL -ErrorAction SilentlyContinue
    # 清除失败显性化（第一百零八批 C，同 ISS 跟踪删值汇总警告）：
    # 注册表 ACL/策略拒绝时旧公钥/旧清单地址可能仍生效、自动
    # 升级仍指向旧渠道，此前只有通用 catch 且文案称可能未配置
    # （与残留实情相反）。删后回读 User 值，仍在即按名警告
    # 继续，不阻断安装。
    $staleAnchor = @("JARVIS_UPGRADE_PUBLIC_KEY", "JARVIS_UPGRADE_MANIFEST_URL") |
      Where-Object { [System.Environment]::GetEnvironmentVariable($_, "User") }
    if ($staleAnchor) {
      Write-Host "警告：清除旧升级信任锚失败（$($staleAnchor -join '、') 仍在），安装继续；旧公钥/清单地址可能仍生效，自动升级可能仍指向旧渠道，请手动删除 HKCU\Environment 下以上值。" -ForegroundColor Yellow
    } elseif ($keyStamped -or $urlStamped) {
      Write-Host "警告：升级公钥/清单地址盖章不完整（须成对注入），本次不写入自动升级配置，旧信任锚已清除。" -ForegroundColor Yellow
    }
  }
  Write-Host "已写入升级环境：备份目录 $BackupRoot"
} catch {
  Write-Host "警告：写入升级环境失败（$($_.Exception.Message)），安装继续；自动升级/备份根可能未配置，旧升级信任锚可能仍生效，可重跑安装脚本补写。" -ForegroundColor Yellow
}

# 数据目录骨架（第六十二批 C，同 ISS [Dirs]）：数据目录本体 +
# config/workspace/data/logs 四子目录每次安装建齐（已存在不动内容，
# 卸载默认保留同 ISS uninsneveruninstall）。此前 zip/NSI 面只建备份
# 根，数据目录本体从不建，data-dir.txt/install-info.json/安装位置
# 说明.txt 指向不存在的目录，首启前与 ISS 装后形态不一致。本段在
# -PreflightOnly 退出之后，预检零改动口径不变；建失败显性抛错，
# 不带着不存在的数据目录报安装完成。
New-Item -ItemType Directory -Path (ConvertTo-EscapedPath $DataDir) -Force | Out-Null
foreach ($dataSub in @("config", "workspace", "data", "logs")) {
  New-Item -ItemType Directory -Path (ConvertTo-EscapedPath (Join-Path $DataDir $dataSub)) -Force | Out-Null
}

# 5. 写 data-dir.txt（UTF-8 带 BOM，供启动器读取）与安装回执
# marker/回执/说明三写失败显性化（第一百一十一批 C，同 ISS
# 跟踪 SaveStringsToUTF8File 返回值汇总警告、NSI 经本收尾
# 非零 Abort）：本面 WriteAllText/Out-File 在
# ErrorActionPreference=Stop 下写失败直接抛错中止，绝不留
# 旧 data-dir.txt 指旧数据目录而报安装完成。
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
  built_at = $BuiltAt; install_dir = $InstallDir; data_dir = $DataDir; backup_root = $BackupRoot
}
($info | ConvertTo-Json) | Out-File -LiteralPath (Join-Path $InstallDir "install-info.json") -Encoding utf8
Write-Host "已写入安装信息：data-dir.txt、install-info.json"
# 安装位置说明与 ISS 面同形恒刷新（第六十一批 C）：此前只有 ISS 回退装
# 才写此说明，zip/NSI 面从不写——回退装无说明可查，ISS 装后换面覆盖
# 又留陈旧说明指错目录。每次安装按当前目录重写（UTF-8 带 BOM，同
# data-dir.txt）；卸载 ISS [UninstallDelete]/NSI 整树删/zip 删整目录。
$locationNote = @(
  "本次安装的程序目录：",
  $InstallDir,
  "数据目录：$DataDir",
  "数据目录已按上面的位置写入。",
  "数据目录还记录在程序目录下的 data-dir.txt。"
) -join "`r`n"
[System.IO.File]::WriteAllText((Join-Path $InstallDir "安装位置说明.txt"), $locationNote + "`r`n", (New-Object System.Text.UTF8Encoding($true)))

# 6. 快捷方式：目标 runtime\pythonw.exe "scripts\jarvis_desktop.py" app（托盘壳，关窗驻留托盘）
Write-Host "正在创建快捷方式…"
# 旧快捷方式残留收集（第一百零九批 C，同 ISS 跟踪删链汇总
# 警告）：opt-out/去重/公共位置删链此前 SilentlyContinue 只
# 报成功不报残留，链被锁或公共位置无权限时用户明确取消的
# 快捷方式仍残留而安装报成功。删后复核仍在即收集，报完成
# 前按路径警告继续不阻断。
$staleLinkResidue = @()
# 快捷方式创建失败收集（第一百一十四批 C，同 ISS [Icons] 原生
# 创建失败显性、109C 删链失败收集警告继续口径）：顶层+组链
# Save() 此前无 try、无保存后复核、恒报「已创建」，已有链被
# 锁/只读、桌面或开始菜单目录无权限时抛错中止整装（NSI 面
# 收尾非零 Abort、zip 面抛错），而程序文件/登记/marker 已全
# 部完成、重试同锁必再败。逐链 try+保存后复核在位，失败收
# 集汇总警告继续不阻断；NSI 经本收尾同口径。
$shortcutCreateFailed = @()
$shell = New-Object -ComObject WScript.Shell
$target = Join-Path $InstallDir "runtime\pythonw.exe"
$args = "`"$InstallDir\scripts\jarvis_desktop.py`" app"
$icon = Join-Path $InstallDir "assets\jarvis.ico"
$desktopLink = Join-Path ([Environment]::GetFolderPath("Desktop")) "Jarvis.lnk"
$programsLink = Join-Path ([Environment]::GetFolderPath("Programs")) "Jarvis.lnk"
$topLinks = @()
if ($NoStartMenuShortcut) {
  # opt-out 同步删旧顶层链（已知链名同各面卸载删除集）：只不建
  # 新链会让上次装的开始菜单链继续留着，取消选择等于没取消。
  if (Test-Path -LiteralPath $programsLink) {
    Remove-Item -LiteralPath $programsLink -Force -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath $programsLink) {
      $staleLinkResidue += $programsLink
    } else {
      Write-Host "已按 -NoStartMenuShortcut 移除开始菜单快捷方式：$programsLink"
    }
  }
} else {
  $topLinks += $programsLink
}
if ($NoDesktopShortcut) {
  # opt-out 同步删旧桌面链（已知链名与各面卸载删除集一致）：只不建
  # 新链会让上次装的桌面链继续留着，取消选择等于没取消。桌面已知
  # 链两名同删（第五十九批 C）：PS1 名 Jarvis.lnk 与 ISS 自有
  # AppName 名「Jarvis · 贾维斯.lnk」，ISS 装后换面 opt-out 不留残。
  # 双位置同删（第七十批 C，同 ISS/NSI 口径）：ISS 全机装的桌面
  # 链在公共桌面，只删用户桌面时全机装后换面 opt-out 原样留着。
  # 公共位置可能需管理员权限，删不掉不阻断安装（SilentlyContinue）。
  foreach ($staleDesktopDir in @([Environment]::GetFolderPath("Desktop"), [Environment]::GetFolderPath("CommonDesktopDirectory"))) {
    foreach ($staleDesktopName in @("Jarvis.lnk", "Jarvis · 贾维斯.lnk")) {
      $staleDesktopLink = Join-Path $staleDesktopDir $staleDesktopName
      if (Test-Path -LiteralPath $staleDesktopLink) {
        Remove-Item -LiteralPath $staleDesktopLink -Force -ErrorAction SilentlyContinue
        if (Test-Path -LiteralPath $staleDesktopLink) {
          $staleLinkResidue += $staleDesktopLink
        } else {
          Write-Host "已按 -NoDesktopShortcut 移除桌面快捷方式：$staleDesktopLink"
        }
      }
    }
  }
} else {
  # 桌面链单名去重（第九十三批 C）：本面建 Jarvis.lnk、ISS 面
  # 建 AppName 名「Jarvis · 贾维斯.lnk」，两名此前只在 opt-out
  # 时互删，正常换面覆盖后两条同目标图标并存。组链已有同类
  # 去重（建组前清已知集含 AppName 两名），桌面同理：启用
  # 桌面链时删 ISS 名（用户+公共双位置，公共位置可能需管理
  # 员权限，删不掉不阻断安装，同 opt-out 口径），只留本面
  # 一条；ISS 面启用时对称删本面名。NSI 经本收尾同口径。
  foreach ($staleDesktopDir in @([Environment]::GetFolderPath("Desktop"), [Environment]::GetFolderPath("CommonDesktopDirectory"))) {
    $staleAppNameLink = Join-Path $staleDesktopDir "Jarvis · 贾维斯.lnk"
    if (Test-Path -LiteralPath $staleAppNameLink) {
      Remove-Item -LiteralPath $staleAppNameLink -Force -ErrorAction SilentlyContinue
      if (Test-Path -LiteralPath $staleAppNameLink) {
        $staleLinkResidue += $staleAppNameLink
      }
    }
  }
  $topLinks += $desktopLink
}
foreach ($link in $topLinks) {
  try {
    $sc = $shell.CreateShortcut($link)
    $sc.TargetPath = $target; $sc.Arguments = $args; $sc.WorkingDirectory = $InstallDir
    $sc.IconLocation = $icon; $sc.Description = "启动贾维斯（关窗后驻留托盘，服务继续运行）"
    $sc.Save()
    if (-not (Test-Path -LiteralPath $link)) { throw "快捷方式保存后不存在" }
    Write-Host "已创建快捷方式：$link"
  } catch {
    $shortcutCreateFailed += $link
  }
}
# 开始菜单 Jarvis 组（第三十批 C，与 ISS [Icons] {group} 集对齐；
# 此前 PS1/NSI 收尾只建桌面+Programs 顶层两链，离线说明/合规/诊断/
# 证书工具入口缺位，而 NSI 卸载却按组集删除）。目标缺失不建坏链：
# zip 源树可能无 signing/，卸载链只在卸载器实存时建（NSI 收尾前
# 已 WriteUninstaller，ISS 跨面覆盖时 unins000.exe 在位）。
$groupDir = Join-Path ([Environment]::GetFolderPath("Programs")) "Jarvis"
$groupDirReady = $true
if (-not $NoStartMenuShortcut) {
  try {
    New-Item -ItemType Directory -Force -Path (ConvertTo-EscapedPath $groupDir) | Out-Null
  } catch {
    # 组目录建失败（第一百一十四批 C）：收集汇总警告、跳过组
    # 链创建，不中止整装（同上方建链失败口径）。
    $groupDirReady = $false
    $shortcutCreateFailed += $groupDir
  }
}
$groupLinks = @(
  @{ Name = "Jarvis.lnk"; Target = $target; Args = $args; Work = $InstallDir; Icon = $icon; Desc = "启动贾维斯（关窗后驻留托盘，服务继续运行）" },
  @{ Name = "使用说明.lnk"; Target = (Join-Path $InstallDir "START-HERE.txt"); Args = ""; Work = $InstallDir; Icon = $icon; Desc = "首次使用说明" },
  @{ Name = "许可证与合规材料（离线）.lnk"; Target = (Join-Path $env:SystemRoot "explorer.exe"); Args = "`"$InstallDir`""; Work = $InstallDir; Icon = $icon; Desc = "断网查看 licenses、THIRD-PARTY-NOTICES.txt、sbom-cyclonedx.json 与 LICENSE" },
  @{ Name = "收集诊断信息（离线）.lnk"; Target = (Join-Path $InstallDir "scripts\collect_diagnostics.bat"); Args = ""; Work = $InstallDir; Icon = $icon; Desc = "服务未启动也能采集脱敏诊断包到桌面" },
  @{ Name = "测试证书工具（安装信任）.lnk"; Target = (Join-Path $InstallDir "signing\信任签名证书.cmd"); Args = ""; Work = (Join-Path $InstallDir "signing"); Icon = $icon; Desc = "内部验证版自签名证书：查看指纹并确认后导入当前用户存储" },
  @{ Name = "测试证书工具（移除信任）.lnk"; Target = (Join-Path $InstallDir "signing\移除测试证书.cmd"); Args = ""; Work = (Join-Path $InstallDir "signing"); Icon = $icon; Desc = "只移除测试证书工具自己装入的证书，不动此前已存在的同一证书" }
)
# 卸载器本体写失败三面告知（第一百一十三批 C）：zip 面不生成
# 卸载器，只在卸载器实存时建卸载链（下方守卫）/写静默卸载串
# （上方回填守卫），绝不指向缺失 exe；NSI 面 WriteUninstaller
# 写后查错误标志+复核在位警告继续，ISS 面 Inno 原生写失败不
# 静默报成功，三面同口径。
foreach ($uninstaller in @("Uninstall-Jarvis.exe", "unins000.exe")) {
  $uninstallerPath = Join-Path $InstallDir $uninstaller
  if (Test-Path -LiteralPath $uninstallerPath) {
    $groupLinks += @{ Name = "卸载 Jarvis.lnk"; Target = $uninstallerPath; Args = ""; Work = $InstallDir; Icon = $icon; Desc = "卸载贾维斯" }
    break
  }
}
# 建组前先删已知组链集（第三十一批 C，与 ISS [InstallDelete] 整组清
# 同口径、与 NSI 卸载删除集一致）：新版不再随包的目标（如 zip 源无
# signing/ 时跳过建的证书链）旧链不留坏孤儿；只删已知链名，不递归
# 清组目录，用户自放文件不动。
# 组链清旧失败三面告知（第一百一十六批 C，同 ISS [InstallDelete]
# {group} 整组清原生失败显性、109C 删链残留收集口径）：此处与下方
# opt-out 空组目录删此前裸 Remove-Item，ErrorActionPreference=Stop
# 下已有组链被锁/只读、空组目录被占用时抛错中止整装——zip 面非零
# 退出、NSI 面收尾非零报「安装收尾失败」，而程序文件/登记/marker
# 已全部完成、重试同锁必再败，且中止在建链失败收集与残留汇总警告
# 之前。改 SilentlyContinue+删后复核收集残留汇总警告继续不阻断；
# 将重建的组链不入残留集（Save 失败由 114C 建链收集告知、重建成
# 功不误报），opt-out/目标缺失/AppName 变体等不重建者才收集。
$staleGroupLinks = @(
  "Jarvis.lnk", "使用说明.lnk", "许可证与合规材料（离线）.lnk",
  "收集诊断信息（离线）.lnk", "测试证书工具（安装信任）.lnk",
  "测试证书工具（移除信任）.lnk", "卸载 Jarvis.lnk",
  # ISS 自有组链 AppName 两名同集清（第五十九批 C）：-NoStartMenuShortcut
  # 时删净、正常重建前亦清旧, 不与新建 Jarvis.lnk 并存成双链;
  # 组目录仍空才删, 不递归清用户自加件。
  "Jarvis · 贾维斯.lnk", "卸载 Jarvis · 贾维斯.lnk"
)
foreach ($staleName in $staleGroupLinks) {
  $staleLink = Join-Path $groupDir $staleName
  if (Test-Path -LiteralPath $staleLink) {
    Remove-Item -LiteralPath $staleLink -Force -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath $staleLink) {
      $willRecreate = $false
      if (-not $NoStartMenuShortcut -and $groupDirReady) {
        foreach ($entry in $groupLinks) {
          if ($entry.Name -eq $staleName -and
              (Test-Path -LiteralPath $entry.Target)) {
            $willRecreate = $true
            break
          }
        }
      }
      if (-not $willRecreate) { $staleLinkResidue += $staleLink }
    }
  }
}
foreach ($entry in $groupLinks) {
  # opt-out 时上方已知组链集已删净（与建组前清旧链同一步），
  # 这里一律不重建；组目录只在空了时删，用户自放文件保留。
  if ($NoStartMenuShortcut) { break }
  if (-not $groupDirReady) { break }
  if (-not (Test-Path -LiteralPath $entry.Target)) { continue }
  $link = Join-Path $groupDir $entry.Name
  try {
    $sc = $shell.CreateShortcut($link)
    $sc.TargetPath = $entry.Target; $sc.Arguments = $entry.Args
    $sc.WorkingDirectory = $entry.Work; $sc.IconLocation = $entry.Icon
    $sc.Description = $entry.Desc
    $sc.Save()
    if (-not (Test-Path -LiteralPath $link)) { throw "快捷方式保存后不存在" }
    Write-Host "已创建快捷方式：$link"
  } catch {
    $shortcutCreateFailed += $link
  }
}
if ($NoStartMenuShortcut -and (Test-Path -LiteralPath $groupDir) -and
    -not (Get-ChildItem -LiteralPath $groupDir -Force)) {
  # 空组目录删失败入残留集（第一百一十六批 C，同公共空组目录
  # 114C 口径）：删后仍在且仍空即被占用残留，不静默、确已删
  # 才报已移除；已被用户放入文件则非空、不误报。
  Remove-Item -LiteralPath $groupDir -Force -ErrorAction SilentlyContinue
  if ((Test-Path -LiteralPath $groupDir) -and
      -not (Get-ChildItem -LiteralPath $groupDir -Force -ErrorAction SilentlyContinue)) {
    $staleLinkResidue += $groupDir
  } elseif (-not (Test-Path -LiteralPath $groupDir)) {
    Write-Host "已按 -NoStartMenuShortcut 移除空的开始菜单组：$groupDir"
  }
}
# 公共开始菜单同集删（第七十批 C opt-out、第九十四批 C 扩到
# 正常路径，同 ISS 双位置口径）：ISS 全机装的顶层/组链在公共
# Programs，本面恒建用户位置一套（opt-out 时一套不建），公共
# 集两种模式下都是外来重复——此前只在 opt-out 时删，正常换面
# 覆盖后顶层双链、组内两名变体并存。已知链名逐个删、组目录
# 空才删，不递归；公共位置可能需管理员权限，删不掉不阻断安装。
$commonProgramsDir = [Environment]::GetFolderPath("CommonPrograms")
$commonTopLink = Join-Path $commonProgramsDir "Jarvis.lnk"
if (Test-Path -LiteralPath $commonTopLink) {
  Remove-Item -LiteralPath $commonTopLink -Force -ErrorAction SilentlyContinue
  if (Test-Path -LiteralPath $commonTopLink) {
    $staleLinkResidue += $commonTopLink
  }
}
$commonGroupDir = Join-Path $commonProgramsDir "Jarvis"
foreach ($staleName in $staleGroupLinks) {
  $staleCommonLink = Join-Path $commonGroupDir $staleName
  if (Test-Path -LiteralPath $staleCommonLink) {
    Remove-Item -LiteralPath $staleCommonLink -Force -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath $staleCommonLink) {
      $staleLinkResidue += $staleCommonLink
    }
  }
}
if ((Test-Path -LiteralPath $commonGroupDir) -and
    -not (Get-ChildItem -LiteralPath $commonGroupDir -Force -ErrorAction SilentlyContinue)) {
  Remove-Item -LiteralPath $commonGroupDir -Force -ErrorAction SilentlyContinue
  # 公共空组目录删失败入残留集（第一百一十四批 C，同 109C
  # 删链残留收集）：删后仍在且仍空即无权限残留，不静默；
  # 已被用户放入文件则非空、不误报。用户空组目录同口径
  # （第一百一十六批 C）；ISS 四处空组目录删改走跟踪
  # helper 汇总警告（第一百一十七批 C），三面同口径：
  # 空组目录删不掉只警告点名残留、不判整装失败。
  if ((Test-Path -LiteralPath $commonGroupDir) -and
      -not (Get-ChildItem -LiteralPath $commonGroupDir -Force -ErrorAction SilentlyContinue)) {
    $staleLinkResidue += $commonGroupDir
  }
}

if ($shortcutCreateFailed) {
  Write-Host "警告：快捷方式未能创建（$($shortcutCreateFailed -join '、')），安装继续；程序已装好，只是以上桌面/开始菜单入口缺失（已有快捷方式被锁或目录无权限），可从程序目录启动贾维斯，或处理权限后重跑安装脚本补建。" -ForegroundColor Yellow
}
if ($staleLinkResidue) {
  Write-Host "警告：旧快捷方式未能删除（$($staleLinkResidue -join '、') 仍残留），安装继续；已取消或去重的快捷方式仍残留（文件被锁或公共位置无权限），请手动删除以上快捷方式。" -ForegroundColor Yellow
}
Write-Host ""
Write-Host "安装完成。" -ForegroundColor Green
Write-Host "程序：$InstallDir"
Write-Host "数据：$DataDir（卸载默认保留）"
Write-Host "首次启动会弹出设置向导：数据目录 → 管理员账号 → 模型（可跳过，稍后在控制台设置里配）。"
Write-Host "检查更新：控制台设置里可查；升级包用 src\upgrade（检查 / 下载 / 校验 / 备份 / 应用 / 回滚）。"
if ($NoStartMenuShortcut) {
  Write-Host "证书：安装不会自动导入签名证书、也不静默写信任存储；如需本机信任，主动运行安装目录 signing 下的「信任签名证书.cmd」，核对 SHA-256 指纹并明确确认后才导入当前用户存储。"
} else {
  Write-Host "证书：安装不会自动导入签名证书、也不静默写信任存储；如需本机信任，主动运行开始菜单「测试证书工具（安装信任）」，核对 SHA-256 指纹并明确确认后才导入当前用户存储。"
}
# 装后自动启动失败三面告知（第一百一十五批 C，同 ISS [Run]
# postinstall nowait 不以启动成败判安装）：此前裸 Start-Process
# 在「安装完成。」横幅后、ErrorActionPreference=Stop 下，杀毒
# 隔离 pythonw.exe/应用控制策略拦截时抛错非零退出——zip 面
# 自动化判整装失败、NSI 面收尾非零 Abort「安装收尾失败」，
# 而程序文件/登记/marker/快捷方式已全部完成、重试同因必再败。
# try 包裹启动，失败警告点名程序已装好与手动启动入口，警告
# 继续不阻断、脚本成功退出；NSI 经本收尾同口径。
if (-not $NoLaunch) {
  Write-Host "正在启动贾维斯…"
  try {
    Start-Process -FilePath $target -ArgumentList $args -WorkingDirectory $InstallDir
  } catch {
    Write-Host "警告：贾维斯未能自动启动（$($_.Exception.Message)），程序已装好、安装完成；请手动双击桌面/开始菜单的 Jarvis 快捷方式启动，或检查杀毒软件隔离区与应用控制策略后手动启动。" -ForegroundColor Yellow
  }
}
